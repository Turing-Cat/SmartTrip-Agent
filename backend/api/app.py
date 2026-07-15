from __future__ import annotations

import os
import logging
from collections.abc import Callable
from datetime import date
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.runtime.config import load_dotenv
from backend.runtime.logging import configure_uvicorn_logging, log_json
from backend.api.presenters import planning_response_from_result
from backend.api.schemas import (
    ApiError,
    ApiErrorResponse,
    PlanningRequest,
    PlanningResponse,
)
from backend.domain.models import TravelRequirement, WorkflowResult
from backend.runtime.planning_run import (
    PlanningRunConfigurationError,
    PlanningRunOptions,
    PlanningRunProviderError,
    PlanningRunTimeoutError,
    RuntimeMode,
    options_for_mode,
    run_planning,
    runtime_mode_from_env,
)
from backend.domain.requirements import validate_travel_date_range


logger = logging.getLogger(__name__)

PlanningRunner = Callable[[TravelRequirement, PlanningRunOptions], WorkflowResult]


_CONFIGURATION_MESSAGE = "真实旅行服务尚未完成配置，请联系管理员后重试。"
_PROVIDER_MESSAGE = "旅行服务暂时不可用，请稍后手动重试。"
_TIMEOUT_MESSAGE = "旅行服务响应超时，请稍后手动重试。"
_INTERNAL_MESSAGE = "服务暂时出现异常，请稍后手动重试。"


def create_app(
    runtime_mode: RuntimeMode | None = None,
    planning_runner: PlanningRunner = run_planning,
    today_provider: Callable[[], date] = date.today,
) -> FastAPI:
    if os.environ.get("SMARTTRIP_SKIP_DOTENV") != "1":
        load_dotenv()
    configure_uvicorn_logging()
    mode = runtime_mode or runtime_mode_from_env()
    logger.info("api.app.created mode=%s", mode)
    app = FastAPI(title="SmartTrip Planning API")

    @app.exception_handler(RequestValidationError)
    def handle_validation_error(_request, exc: RequestValidationError) -> JSONResponse:
        logger.info("api.request.rejected code=validation_error")
        return validation_error_response(exc.errors())

    @app.exception_handler(Exception)
    def handle_unexpected_error(_request, exc: Exception) -> JSONResponse:
        logger.error("api.request.failed code=internal_error error_type=%s", type(exc).__name__)
        return _error_response(
            status_code=500,
            code="internal_error",
            message=_INTERNAL_MESSAGE,
        )

    @app.post(
        "/api/plans",
        response_model=PlanningResponse,
        responses={
            422: {"model": ApiErrorResponse},
            502: {"model": ApiErrorResponse},
            503: {"model": ApiErrorResponse},
            504: {"model": ApiErrorResponse},
        },
    )
    def create_plan(request: PlanningRequest) -> PlanningResponse | JSONResponse:
        log_json(logger, "api.request.json", request.model_dump())
        logger.info(
            "api.request.started destination=%s days=%s start_date=%s travelers=%s budget=%s pace=%s",
            request.destination,
            request.days,
            request.start_date,
            request.travelers,
            request.budget,
            request.pace,
        )
        try:
            validate_travel_date_range(
                start_date=request.start_date,
                days=request.days,
                today=today_provider(),
            )
        except ValueError as exc:
            logger.info("api.request.rejected code=validation_error reason=date_range")
            return _error_response(
                status_code=422,
                code="validation_error",
                message=str(exc),
            )

        requirement = TravelRequirement(
            destination=request.destination,
            days=request.days,
            travelers=request.travelers,
            budget=request.budget,
            preferences=(request.preferences_text,),
            pace=request.pace,
            start_date=request.start_date,
            arrival_window=request.arrival_window,
            departure_window=request.departure_window,
        )
        try:
            result = planning_runner(requirement, options_for_mode(mode))
        except PlanningRunConfigurationError as exc:
            logger.warning(
                "api.request.failed code=configuration_error error_type=%s reason=%s",
                type(exc).__name__,
                exc,
            )
            return _error_response(
                status_code=503,
                code="configuration_error",
                message=_CONFIGURATION_MESSAGE,
            )
        except PlanningRunTimeoutError as exc:
            logger.warning(
                "api.request.failed code=timeout_error error_type=%s reason=%s",
                type(exc).__name__,
                exc,
            )
            return _error_response(
                status_code=504,
                code="timeout_error",
                message=_TIMEOUT_MESSAGE,
            )
        except PlanningRunProviderError as exc:
            logger.warning(
                "api.request.failed code=provider_error error_type=%s reason=%s",
                type(exc).__name__,
                exc,
            )
            return _error_response(
                status_code=502,
                code="provider_error",
                message=_PROVIDER_MESSAGE,
            )
        response = planning_response_from_result(
            result,
            preferences_text=request.preferences_text,
        )
        logger.info(
            "api.request.completed destination=%s status=%s revisions=%s",
            response.plan.stay_segments[0].travel_anchor,
            response.status,
            response.revision_attempts,
        )
        log_json(logger, "api.response.json", response.model_dump())
        return response

    _mount_web_client(app)
    return app


def validation_error_response(errors: list[dict[str, object]]) -> JSONResponse:
    return _error_response(
        status_code=422,
        code="validation_error",
        message=_validation_error_message(errors),
    )


def _validation_error_message(errors: list[dict[str, object]]) -> str:
    if not errors:
        return "请求参数不合法。"
    message = str(errors[0].get("msg", "请求参数不合法。"))
    return message.removeprefix("Value error, ")


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    body = ApiErrorResponse(error=ApiError(code=code, message=message))
    return JSONResponse(status_code=status_code, content=body.model_dump())


def _mount_web_client(app: FastAPI) -> None:
    dist_path = Path(os.environ.get("SMARTTRIP_WEB_DIST", "web/dist"))
    if not dist_path.is_dir():
        logger.info("api.web_client.skipped reason=build_missing path=%s", dist_path)
        return

    assets_path = dist_path / "assets"
    if assets_path.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_path), name="web-assets")

    @app.get("/{frontend_path:path}", include_in_schema=False)
    def web_client(frontend_path: str) -> FileResponse:
        return FileResponse(dist_path / "index.html")
