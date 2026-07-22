from __future__ import annotations

from datetime import date
import unittest

from backend.domain.models import (
    Activity,
    CostEstimate,
    CostRange,
    PlaceReference,
    ResolvedPlace,
    RouteEvidence,
    StaySegment,
    StructuredTravelPlan,
    TimeBlock,
    TravelDay,
    TravelRequirement,
)
from backend.agent.workflow import run_planning_workflow


def _requirement() -> TravelRequirement:
    return TravelRequirement(
        destination="成都",
        days=1,
        travelers=2,
        budget=4000,
        preferences=("历史文化",),
        pace="标准",
        start_date=date(2026, 7, 15),
    )


def _plan(
    first: str,
    second: str,
    *,
    first_rationale: str = "第一处活动。",
    second_rationale: str = "第二处活动。",
) -> StructuredTravelPlan:
    return StructuredTravelPlan(
        stay_segments=(
            StaySegment(
                travel_anchor="成都",
                lodging_base="春熙路周边",
                days=(
                    TravelDay(
                        number=1,
                        theme="路线测试",
                        time_blocks=(
                            TimeBlock("上午", Activity(first, "历史文化", first_rationale)),
                            TimeBlock("下午", Activity(second, "历史文化", second_rationale)),
                        ),
                    ),
                ),
            ),
        ),
        budget_estimate="约 3000 元",
        cost_estimate=CostEstimate(
            categories=(CostRange("住宿", 1200, 1500), CostRange("餐饮", 600, 800))
        ),
    )


class RevisingProvider:
    def __init__(self, first: StructuredTravelPlan, revised: StructuredTravelPlan) -> None:
        self.first = first
        self.revised = revised
        self.revision_calls = 0

    def create_plan(self, requirement: TravelRequirement, context=None) -> StructuredTravelPlan:
        return self.first

    def revise_plan(self, *args) -> StructuredTravelPlan:
        self.revision_calls += 1
        return self.revised


class FakeRouteTool:
    def __init__(self, durations: dict[tuple[str, str], int | None]) -> None:
        self.durations = durations
        self.calls: list[tuple[str, str]] = []

    def route(self, origin: PlaceReference, destination: PlaceReference, mode: str) -> RouteEvidence:
        key = (origin.name, destination.name)
        self.calls.append(key)
        duration = self.durations[key]
        if duration is None:
            return RouteEvidence(None, None, "driving", False, data_gap="地点未能唯一解析")
        return RouteEvidence(
            ResolvedPlace(origin.name, "地址", "1,1", "510100"),
            ResolvedPlace(destination.name, "地址", "2,2", "510100"),
            "driving",
            True,
            distance_meters=100000,
            duration_seconds=duration,
        )


class RouteReviewTests(unittest.TestCase):
    def test_long_but_feasible_route_is_an_advisory_without_revision(self) -> None:
        provider = RevisingProvider(
            _plan("甲", "乙", second_rationale="跨区单程约3小时车程。"),
            _plan("近处甲", "近处乙"),
        )
        result = run_planning_workflow(_requirement(), provider, route_tool=FakeRouteTool({("甲", "乙"): 3 * 3600}))

        route_check = next(check for check in result.check_summary if check.name == "路线")
        self.assertEqual(route_check.status, "advisory")
        self.assertEqual(provider.revision_calls, 0)
        self.assertIn("压缩体验时间", route_check.message)

    def test_implausible_route_triggers_revision_then_passes(self) -> None:
        provider = RevisingProvider(
            _plan("远处甲", "远处乙", second_rationale="跨区单程约5小时车程。"),
            _plan("近处甲", "近处乙"),
        )
        result = run_planning_workflow(
            _requirement(),
            provider,
            route_tool=FakeRouteTool({("远处甲", "远处乙"): 5 * 3600, ("近处甲", "近处乙"): 1800}),
        )

        self.assertEqual(provider.revision_calls, 1)
        self.assertEqual(result.status, "success")
        self.assertFalse(any(check.name == "路线" and check.status == "failed" for check in result.check_summary))

    def test_ordinary_urban_activities_do_not_call_route_tool(self) -> None:
        provider = RevisingProvider(_plan("宽窄巷子", "锦里古街"), _plan("宽窄巷子", "锦里古街"))
        route_tool = FakeRouteTool({("宽窄巷子", "锦里古街"): None})

        result = run_planning_workflow(_requirement(), provider, route_tool=route_tool)

        self.assertEqual(provider.revision_calls, 0)
        self.assertEqual(result.status, "success")
        self.assertEqual(route_tool.calls, [])
        self.assertFalse(any(check.name == "路线" for check in result.check_summary))

    def test_missing_critical_route_evidence_is_advisory(self) -> None:
        critical_plan = _plan("成都", "远郊景区", second_rationale="跨区单程约100公里，当天往返。")
        provider = RevisingProvider(critical_plan, critical_plan)
        route_tool = FakeRouteTool({("成都", "远郊景区"): None})

        result = run_planning_workflow(_requirement(), provider, route_tool=route_tool)

        route_check = next(check for check in result.check_summary if check.name == "路线")
        self.assertEqual(provider.revision_calls, 0)
        self.assertEqual(result.status, "success")
        self.assertEqual(route_check.status, "advisory")
        self.assertIn("缺少路线证据", route_check.message)


if __name__ == "__main__":
    unittest.main()
