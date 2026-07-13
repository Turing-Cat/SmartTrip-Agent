from unittest import TestCase
from unittest.mock import patch
from datetime import date

from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import ValidationError

from smarttrip_agent.api.app import create_app, validation_error_response
from smarttrip_agent.api.schemas import PlanningRequest, PlanningResponse
from smarttrip_agent.providers import (
    DeepSeekConfigurationError,
    DeepSeekGenerationError,
)


class PlanningApiTest(TestCase):
    _valid_request = {
        "destination": "成都",
        "days": 4,
        "travelers": 2,
        "budget": 6000,
        "preferences_text": "美食和历史文化",
        "pace": "轻松",
        "start_date": "2026-07-15",
        "arrival_window": None,
        "departure_window": None,
    }

    def _create_plan(self, app, payload: dict[str, object]) -> PlanningResponse | JSONResponse:
        route = next(
            route
            for route in app.routes
            if isinstance(route, APIRoute) and route.path == "/api/plans"
        )
        request = PlanningRequest.model_validate(payload)
        return route.endpoint(request)

    def _app(self, **kwargs):
        return create_app(today_provider=lambda: date(2026, 7, 11), **kwargs)

    def test_demo_request_returns_complete_web_planning_response(self) -> None:
        response = self._create_plan(self._app(runtime_mode="demo"), self._valid_request)

        self.assertIsInstance(response, PlanningResponse)
        self.assertEqual(response.status, "success")
        self.assertEqual(response.requirement.destination, "成都")
        self.assertEqual(response.requirement.preference_tags, ["美食", "历史文化"])
        self.assertEqual(response.requirement.start_date, date(2026, 7, 15))
        self.assertEqual(response.plan.stay_segments[0].days[0].calendar_date, date(2026, 7, 15))
        self.assertEqual(len(response.plan.stay_segments), 1)
        self.assertEqual(response.plan.stay_segments[0].travel_anchor, "成都")
        self.assertEqual(response.plan.stay_segments[0].lodging_base, "春熙路/太古里或宽窄巷子周边")
        self.assertEqual(response.plan.day_count, 4)
        self.assertEqual(response.plan.cost_estimate.total_low, 5200)
        self.assertEqual(response.plan.cost_estimate.total_high, 5900)
        self.assertEqual(response.checks[0].name, "预算")
        self.assertFalse(response.risky_candidate)
        self.assertGreater(len(response.map_presentation.places), 1)
        self.assertLess(len(response.map_presentation.places), 9)
        self.assertIn("culture", [place.motif for place in response.map_presentation.places])
        self.assertNotIn("overlays", response.map_presentation.model_dump())
        self.assertIn("# 成都 4 日智慧旅行计划", response.markdown)

    def test_browser_amap_proxy_is_not_an_api_route(self) -> None:
        paths = {
            route.path
            for route in self._app(runtime_mode="demo").routes
            if isinstance(route, APIRoute)
        }

        self.assertNotIn("/_AMapService/{proxy_path:path}", paths)

    def test_difficult_demo_returns_a_risky_candidate_as_a_domain_response(self) -> None:
        response = self._create_plan(
            self._app(runtime_mode="demo"),
            {**self._valid_request, "budget": 500},
        )

        self.assertIsInstance(response, PlanningResponse)
        self.assertEqual(response.status, "planning_failure")
        self.assertTrue(response.risky_candidate)
        self.assertTrue(response.manual_adjustment_suggestions)
        self.assertTrue(any(check.status == "failed" for check in response.checks))

    def test_region_level_destination_has_a_stable_validation_error_body(self) -> None:
        with self.assertRaises(ValidationError) as context:
            PlanningRequest.model_validate({**self._valid_request, "destination": "西藏"})

        response = validation_error_response(context.exception.errors())

        self.assertEqual(response.status_code, 422)
        self.assertEqual(_json_body(response)["error"]["code"], "validation_error")
        self.assertIn("具体基准城市", _json_body(response)["error"]["message"])

    def test_invalid_request_fields_are_rejected_before_planning(self) -> None:
        invalid_values = (
            ("destination", " "),
            ("days", 0),
            ("travelers", 0),
            ("budget", 0),
            ("preferences_text", " "),
            ("pace", "随意"),
            ("start_date", "not-a-date"),
        )
        for field, value in invalid_values:
            with self.subTest(field=field):
                with self.assertRaises(ValidationError):
                    PlanningRequest.model_validate({**self._valid_request, field: value})

    def test_default_mode_uses_real_provider_factories(self) -> None:
        deepseek_provider = object()
        amap_provider = object()
        captured: dict[str, object] = {}

        def fake_workflow(requirement, provider, travel_data_provider):
            captured["provider"] = provider
            captured["travel_data_provider"] = travel_data_provider
            from smarttrip_agent.workflow import run_planning_workflow

            return run_planning_workflow(requirement)

        with (
            patch(
                "smarttrip_agent.api.app.DeepSeekPlanningProvider.from_env",
                return_value=deepseek_provider,
            ) as deepseek_factory,
            patch(
                "smarttrip_agent.api.app.AmapTravelDataProvider.from_env",
                return_value=amap_provider,
            ) as amap_factory,
        ):
            response = self._create_plan(self._app(workflow_runner=fake_workflow), self._valid_request)

        self.assertIsInstance(response, PlanningResponse)
        deepseek_factory.assert_called_once_with()
        amap_factory.assert_called_once_with()
        self.assertIs(captured["provider"], deepseek_provider)
        self.assertIs(captured["travel_data_provider"], amap_provider)

    def test_configuration_error_has_a_stable_service_error_body(self) -> None:
        with patch(
            "smarttrip_agent.api.app.DeepSeekPlanningProvider.from_env",
            side_effect=DeepSeekConfigurationError("Missing DEEPSEEK_API_KEY"),
        ):
            response = self._create_plan(self._app(runtime_mode="real"), self._valid_request)

        self.assertIsInstance(response, JSONResponse)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            _json_body(response),
            {
                "error": {
                    "code": "configuration_error",
                    "message": "真实旅行服务尚未完成配置，请联系管理员后重试。",
                }
            },
        )

    def test_provider_timeout_and_unexpected_errors_have_stable_bodies(self) -> None:
        cases = (
            (DeepSeekGenerationError("provider unavailable"), 502, "provider_error"),
            (TimeoutError("provider timed out"), 504, "timeout_error"),
        )
        for error, status_code, code in cases:
            with self.subTest(code=code):
                def failing_workflow(*_args, **_kwargs):
                    raise error

                response = self._create_plan(
                    self._app(runtime_mode="demo", workflow_runner=failing_workflow),
                    self._valid_request,
                )

                self.assertIsInstance(response, JSONResponse)
                self.assertEqual(response.status_code, status_code)
                self.assertEqual(_json_body(response)["error"]["code"], code)

    def test_over_horizon_date_is_rejected_before_provider_or_workflow(self) -> None:
        workflow_calls = 0

        def unexpected_workflow(*_args, **_kwargs):
            nonlocal workflow_calls
            workflow_calls += 1
            raise AssertionError("workflow must not run for invalid date ranges")

        response = self._create_plan(
            create_app(
                runtime_mode="demo",
                workflow_runner=unexpected_workflow,
                today_provider=lambda: date(2026, 1, 30),
            ),
            {**self._valid_request, "start_date": "2026-03-01", "days": 2},
        )

        self.assertIsInstance(response, JSONResponse)
        self.assertEqual(response.status_code, 422)
        self.assertEqual(workflow_calls, 0)
        self.assertIn("2026-03-01", _json_body(response)["error"]["message"])

    def test_past_date_is_rejected_before_provider_or_workflow(self) -> None:
        response = self._create_plan(
            self._app(
                runtime_mode="demo",
                workflow_runner=lambda *_args, **_kwargs: (_ for _ in ()).throw(
                    AssertionError("workflow must not run for past dates")
                ),
            ),
            {**self._valid_request, "start_date": "2026-07-10"},
        )

        self.assertIsInstance(response, JSONResponse)
        self.assertEqual(response.status_code, 422)
        self.assertIn("不能早于今天", _json_body(response)["error"]["message"])


def _json_body(response: JSONResponse) -> dict[str, object]:
    import json

    return json.loads(response.body)
