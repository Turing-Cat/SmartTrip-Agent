from __future__ import annotations

import os
import logging
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from smarttrip_agent.config import load_dotenv
from smarttrip_agent.api.amap_proxy import (
    AmapJsProxyError,
    AmapJsProxyFetcher,
    fetch_amap_js_resource,
)
from smarttrip_agent.logging_config import configure_uvicorn_logging, log_json
from smarttrip_agent.api.presenters import planning_response_from_result
from smarttrip_agent.api.schemas import (
    ApiError,
    ApiErrorResponse,
    PlanningRequest,
    PlanningResponse,
)
from smarttrip_agent.models import TravelRequirement, WorkflowResult
from smarttrip_agent.providers import (
    DeepSeekConfigurationError,
    DeepSeekGenerationError,
    DeepSeekPlanningProvider,
    DemoPlanningProvider,
    DemoPlanningProviderError,
    PlanningProvider,
)
from smarttrip_agent.travel_data import (
    AmapConfigurationError,
    AmapDataError,
    AmapTravelDataProvider,
    DemoTravelDataProvider,
)
from smarttrip_agent.workflow import run_planning_workflow
from smarttrip_agent.requirements import validate_travel_date_range


logger = logging.getLogger(__name__)

RuntimeMode = Literal["demo", "real"]
WorkflowRunner = Callable[..., WorkflowResult]


_CONFIGURATION_MESSAGE = "真实旅行服务尚未完成配置，请联系管理员后重试。"
_PROVIDER_MESSAGE = "旅行服务暂时不可用，请稍后手动重试。"
_TIMEOUT_MESSAGE = "旅行服务响应超时，请稍后手动重试。"
_INTERNAL_MESSAGE = "服务暂时出现异常，请稍后手动重试。"


def create_app(
    runtime_mode: RuntimeMode | None = None,
    workflow_runner: WorkflowRunner = run_planning_workflow,
    today_provider: Callable[[], date] = date.today,
    amap_proxy_fetcher: AmapJsProxyFetcher = fetch_amap_js_resource,
) -> FastAPI:
    if os.environ.get("SMARTTRIP_SKIP_DOTENV") != "1":
        load_dotenv()
    configure_uvicorn_logging()
    mode = runtime_mode or _runtime_mode_from_env()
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
            provider, travel_data_provider = _providers_for_mode(mode)
            result = workflow_runner(
                requirement,
                provider=provider,
                travel_data_provider=travel_data_provider,
            )
        except (DeepSeekConfigurationError, AmapConfigurationError) as exc:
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
        except TimeoutError as exc:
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
        except (DeepSeekGenerationError, AmapDataError, DemoPlanningProviderError) as exc:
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

    @app.get("/_AMapService/{proxy_path:path}", include_in_schema=False)
    def amap_js_proxy(proxy_path: str, request: Request) -> Response:
        security_code = os.environ.get("AMAP_JS_SECURITY_CODE", "").strip()
        if not security_code:
            logger.warning("api.amap_js_proxy.unavailable reason=configuration_missing")
            return Response(status_code=503)
        try:
            return amap_proxy_fetcher(
                proxy_path,
                tuple(request.query_params.multi_items()),
                security_code,
            )
        except AmapJsProxyError as exc:
            logger.warning(
                "api.amap_js_proxy.failed path=%s reason=%s",
                proxy_path,
                exc,
            )
            return Response(status_code=502)

    _mount_web_client(app)
    return app


def _runtime_mode_from_env() -> RuntimeMode:
    value = os.environ.get("SMARTTRIP_MODE", "real")
    if value in {"demo", "real"}:
        return value
    raise RuntimeError("SMARTTRIP_MODE must be 'real' or 'demo'.")


def _providers_for_mode(
    mode: RuntimeMode,
) -> tuple[PlanningProvider, AmapTravelDataProvider | DemoTravelDataProvider]:
    if mode == "demo":
        return DemoPlanningProvider(), DemoTravelDataProvider()
    return DeepSeekPlanningProvider.from_env(), AmapTravelDataProvider.from_env()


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
