from datetime import date
import unittest

from backend.agent.workflow import run_planning_workflow
from backend.domain.models import (
    Activity,
    CostEstimate,
    CostRange,
    PlanningContext,
    PoiReference,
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


class TravelIntelligenceWorkflowTests(unittest.TestCase):
    def test_web_context_is_reused_while_plan_dependent_evidence_and_cost_are_refreshed(self) -> None:
        timeline: list[str] = []
        web = _FakeWebIntelligence(timeline)
        planner = _RevisingPlanner(timeline)
        geography = _PlanAwareGeography(timeline)

        result = run_planning_workflow(
            _requirement(),
            provider=planner,
            travel_data_provider=geography,
            web_intelligence_provider=web,
        )

        self.assertEqual(web.calls, 1)
        self.assertEqual(geography.lodging_bases, ["昂贵商圈", "平价商圈"])
        self.assertEqual(planner.context.weather_coverage.city, "成都")
        self.assertEqual(result.revision_attempts, 1)
        self.assertEqual(result.status, "success")
        self.assertEqual(result.plan.cost_estimate.categories[0].evidence_source, "amap_reference")
        self.assertNotEqual(result.plan.cost_estimate.total_low, 1)
        self.assertLess(result.plan.cost_estimate.total_high, _requirement().budget)
        self.assertEqual(
            timeline,
            ["web", "generate", "amap:昂贵商圈", "revise", "amap:平价商圈"],
        )


class _FakeWebIntelligence:
    def __init__(self, timeline: list[str]) -> None:
        self.timeline = timeline
        self.calls = 0

    def collect(self, requirement: TravelRequirement) -> WebTravelIntelligenceResult:
        self.calls += 1
        self.timeline.append("web")
        coverage = WeatherCoverage(
            city="成都",
            adcode="web",
            report_time="2026-07-31",
            forecasts=tuple(
                WeatherForecast(
                    forecast_date=requirement.start_date,
                    day_weather="晴",
                    night_weather="多云",
                    day_temperature="30",
                    night_temperature="24",
                    report_time="2026-07-31",
                )
                for _ in (0,)
            ),
        )
        return WebTravelIntelligenceResult((), coverage, (), 1, 1)


class _RevisingPlanner:
    def __init__(self, timeline: list[str]) -> None:
        self.timeline = timeline
        self.context: PlanningContext | None = None

    def create_plan(self, requirement: TravelRequirement, context: PlanningContext) -> StructuredTravelPlan:
        self.timeline.append("generate")
        self.context = context
        return _plan("昂贵商圈")

    def revise_plan(self, requirement, plan, check_messages, attempt, context):
        self.timeline.append("revise")
        self.context = context
        return _plan("平价商圈")


class _PlanAwareGeography:
    def __init__(self, timeline: list[str]) -> None:
        self.timeline = timeline
        self.lodging_bases: list[str] = []

    def collect(self, requirement, plan):
        lodging_base = plan.current_segment.lodging_base
        self.lodging_bases.append(lodging_base)
        self.timeline.append(f"amap:{lodging_base}")
        hotel_cost = 5000 if lodging_base == "昂贵商圈" else 300
        return TravelDataBundle(
            city="成都",
            adcode="510100",
            weather=None,
            activity_pois=(),
            restaurant_pois=tuple(_poi(f"餐厅{i}", cost) for i, cost in enumerate((40, 50, 60))),
            hotel_candidates=tuple(_poi(f"酒店{i}", hotel_cost) for i in range(3)),
            distance_estimates=(),
        )


def _poi(name: str, cost: float) -> PoiReference:
    return PoiReference(name, "地址", "104.1,30.6", "参考", consumption=cost)


def _requirement() -> TravelRequirement:
    return TravelRequirement("成都", 2, 2, 3500, ("历史文化",), "轻松", date(2026, 8, 1))


def _plan(lodging_base: str) -> StructuredTravelPlan:
    return StructuredTravelPlan(
        stay_segments=(
            StaySegment(
                "成都",
                lodging_base,
                (
                    TravelDay(
                        1,
                        "文化体验",
                        (TimeBlock("上午", Activity("成都博物馆", "历史文化", "室内参观")),),
                    ),
                    TravelDay(
                        2,
                        "返程",
                        (TimeBlock("上午", Activity("返程准备", "交通住宿", "整理行李")),),
                    ),
                ),
            ),
        ),
        budget_estimate="模型声称 1 元",
        cost_estimate=CostEstimate((CostRange("住宿", 1, 1),)),
    )
