from __future__ import annotations

from datetime import date
import unittest

from backend.domain.models import (
    Activity,
    CostEstimate,
    CostRange,
    PlanningContext,
    StaySegment,
    StructuredTravelPlan,
    TimeBlock,
    TravelDataBundle,
    TravelDay,
    TravelRequirement,
    WeatherCoverage,
    WeatherForecast,
    WebTravelIntelligenceResult,
)
from backend.integrations.travel_data import AmapTravelDataProvider
from backend.agent.workflow import run_planning_workflow
from backend.domain.checks.travel_data_checks import _run_date_matched_weather_check
from backend.integrations.planning import _build_messages


def _requirement() -> TravelRequirement:
    return TravelRequirement(
        destination="成都",
        days=2,
        travelers=2,
        budget=4000,
        preferences=("自然风景",),
        pace="轻松",
        start_date=date(2026, 7, 15),
    )


def _plan() -> StructuredTravelPlan:
    return StructuredTravelPlan(
        stay_segments=(
            StaySegment(
                travel_anchor="成都",
                lodging_base="春熙路周边",
                days=(
                    TravelDay(
                        number=1,
                        theme="城市公园",
                        time_blocks=(
                            TimeBlock(
                                name="上午",
                                main_activity=Activity(
                                    name="人民公园",
                                    kind="自然风景",
                                    rationale="户外散步。",
                                ),
                            ),
                        ),
                    ),
                    TravelDay(
                        number=2,
                        theme="滨江漫步",
                        time_blocks=(
                            TimeBlock(
                                name="下午",
                                main_activity=Activity(
                                    name="锦江滨江步道",
                                    kind="自然风景",
                                    rationale="户外看江景。",
                                ),
                            ),
                        ),
                    ),
                ),
            ),
        ),
        budget_estimate="约 3000-3600 元",
        cost_estimate=CostEstimate(
            categories=(CostRange(category="住宿", low=2000, high=2500),)
        ),
    )


def _forecast(day: int, weather: str = "多云") -> WeatherForecast:
    return WeatherForecast(
        forecast_date=date(2026, 7, day),
        day_weather=weather,
        night_weather="多云",
        day_temperature="28",
        night_temperature="22",
        report_time="2026-07-11 09:00:00",
    )


class WeatherAwareProvider:
    def __init__(self, timeline: list[str]) -> None:
        self.timeline = timeline
        self.received_coverage: WeatherCoverage | None = None

    def create_plan(
        self,
        requirement: TravelRequirement,
        context: PlanningContext,
    ) -> StructuredTravelPlan:
        self.timeline.append("generate")
        self.received_coverage = context.weather_coverage
        return _plan()

    def revise_plan(self, *args) -> StructuredTravelPlan:
        return _plan()


class WeatherAwareDataProvider:
    def __init__(self, timeline: list[str], forecasts: tuple[WeatherForecast, ...]) -> None:
        self.timeline = timeline
        self.coverage = WeatherCoverage(
            city="成都",
            adcode="510100",
            report_time="2026-07-11 09:00:00",
            forecasts=forecasts,
        )

    def collect(self, requirement, plan) -> TravelDataBundle:
        self.timeline.append("details")
        return TravelDataBundle("成都", "510100", None, (), (), (), ())


class WeatherAwareWebProvider:
    def __init__(self, timeline: list[str], coverage: WeatherCoverage) -> None:
        self.timeline = timeline
        self.coverage = coverage

    def collect(self, requirement: TravelRequirement) -> WebTravelIntelligenceResult:
        self.timeline.append("weather")
        return WebTravelIntelligenceResult((), self.coverage, (), 1, 1)


class WeatherCoverageTests(unittest.TestCase):
    def test_weather_is_collected_before_generation_and_passes_when_all_days_match(self) -> None:
        timeline: list[str] = []
        provider = WeatherAwareProvider(timeline)
        data_provider = WeatherAwareDataProvider(timeline, (_forecast(15), _forecast(16)))

        result = run_planning_workflow(
            _requirement(), provider, data_provider, WeatherAwareWebProvider(timeline, data_provider.coverage)
        )

        self.assertEqual(timeline, ["weather", "generate", "details"])
        self.assertEqual(provider.received_coverage, data_provider.coverage)
        weather_check = next(check for check in result.check_summary if check.name == "天气")
        self.assertEqual(weather_check.status, "passed")
        self.assertIn("2026-07-15、2026-07-16", weather_check.message)

    def test_missing_forecast_dates_are_advisory_not_passed(self) -> None:
        timeline: list[str] = []
        result = run_planning_workflow(
            _requirement(),
            WeatherAwareProvider(timeline),
            WeatherAwareDataProvider(timeline, (_forecast(15),)),
            WeatherAwareWebProvider(
                timeline,
                WeatherAwareDataProvider(timeline, (_forecast(15),)).coverage,
            ),
        )

        weather_check = next(check for check in result.check_summary if check.name == "天气")
        self.assertEqual(weather_check.status, "advisory")
        self.assertIn("暂无预报覆盖：2026-07-16", weather_check.message)

    def test_empty_forecast_coverage_is_advisory(self) -> None:
        timeline: list[str] = []
        result = run_planning_workflow(
            _requirement(),
            WeatherAwareProvider(timeline),
            WeatherAwareDataProvider(timeline, ()),
            WeatherAwareWebProvider(
                timeline,
                WeatherAwareDataProvider(timeline, ()).coverage,
            ),
        )

        weather_check = next(check for check in result.check_summary if check.name == "天气")
        self.assertEqual(weather_check.status, "advisory")
        self.assertIn("未提供可匹配行程日期", weather_check.message)

    def test_deepseek_messages_include_facts_and_do_not_overstate_missing_coverage(self) -> None:
        coverage = WeatherCoverage(
            city="成都",
            adcode="510100",
            report_time="2026-07-11 09:00:00",
            forecasts=(_forecast(15),),
        )

        messages = _build_messages(
            _requirement(),
            PlanningContext((), coverage, ()),
        )

        self.assertIn("2026-07-15 白天多云 28℃", messages[1]["content"])
        self.assertIn("未覆盖日期保持可调整", messages[1]["content"])

    def test_hazard_only_applies_to_the_matching_travel_day(self) -> None:
        dated_plan = _plan()
        dated_plan = StructuredTravelPlan(
            stay_segments=(
                StaySegment(
                    travel_anchor=dated_plan.current_segment.travel_anchor,
                    lodging_base=dated_plan.current_segment.lodging_base,
                    days=tuple(
                        TravelDay(
                            number=day.number,
                            theme=day.theme,
                            time_blocks=day.time_blocks,
                            calendar_date=date(2026, 7, 14 + day.number),
                        )
                        for day in dated_plan.current_segment.days
                    ),
                ),
            ),
            budget_estimate=dated_plan.budget_estimate,
            cost_estimate=dated_plan.cost_estimate,
        )

        check = _run_date_matched_weather_check(
            dated_plan,
            (_forecast(15), _forecast(16, "暴雨")),
        )

        self.assertEqual(check.status, "failed")
        self.assertIn("2026-07-16 暴雨：锦江滨江步道", check.message)
        self.assertNotIn("人民公园", check.message)

    def test_amap_parses_every_dated_daily_cast(self) -> None:
        def fake_http_get(url: str, params: dict[str, str]):
            if url.endswith("/v3/geocode/geo"):
                return {"status": "1", "geocodes": [{"city": "成都市", "adcode": "510100"}]}
            if url.endswith("/v3/weather/weatherInfo"):
                return {
                    "status": "1",
                    "forecasts": [{
                        "city": "成都市",
                        "reporttime": "2026-07-11 09:00:00",
                        "casts": [
                            {"date": "2026-07-15", "dayweather": "晴", "nightweather": "多云", "daytemp": "30", "nighttemp": "23"},
                            {"date": "2026-07-16", "dayweather": "阵雨", "nightweather": "小雨", "daytemp": "28", "nighttemp": "22"},
                        ],
                    }],
                }
            raise AssertionError(f"unexpected Amap endpoint: {url}")

        coverage = AmapTravelDataProvider(
            api_key="test-key",
            http_get=fake_http_get,
            request_interval_seconds=0,
        ).collect_weather(_requirement())

        self.assertEqual(
            tuple(forecast.forecast_date for forecast in coverage.forecasts),
            (date(2026, 7, 15), date(2026, 7, 16)),
        )
        self.assertEqual(coverage.forecasts[1].night_weather, "小雨")


if __name__ == "__main__":
    unittest.main()
