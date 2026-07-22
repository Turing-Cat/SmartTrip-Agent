import unittest
from datetime import date

from backend.domain.models import (
    Activity,
    CostEstimate,
    CostRange,
    DistanceEstimate,
    OpeningHoursFinding,
    StaySegment,
    StructuredTravelPlan,
    TimeBlock,
    TravelDataBundle,
    TravelDay,
    TravelRequirement,
    WeatherSnapshot,
)
from backend.agent.workflow import run_planning_workflow


def _requirement() -> TravelRequirement:
    return TravelRequirement(
        destination="成都",
        days=1,
        travelers=2,
        budget=3000,
        preferences=("本地体验",),
        pace="轻松",
        start_date=date(2026, 7, 15),
    )


def _plan(activity: Activity) -> StructuredTravelPlan:
    return StructuredTravelPlan(
        stay_segments=(
            StaySegment(
                travel_anchor="成都",
                lodging_base="春熙路周边",
                days=(
                    TravelDay(
                        number=1,
                        theme="测试行程",
                        time_blocks=(
                            TimeBlock(
                                name="上午",
                                main_activity=activity,
                            ),
                        ),
                    ),
                ),
            ),
        ),
        budget_estimate="约 1000-1500 元",
        cost_estimate=CostEstimate(
            categories=(
                CostRange(category="住宿", low=500, high=700),
                CostRange(category="餐饮", low=300, high=400),
                CostRange(category="门票活动", low=100, high=200),
            )
        ),
    )


class RevisingProvider:
    def __init__(
        self,
        first_plan: StructuredTravelPlan,
        revised_plan: StructuredTravelPlan,
    ) -> None:
        self.first_plan = first_plan
        self.revised_plan = revised_plan
        self.revision_calls = 0

    def create_plan(self, requirement: TravelRequirement, context=None) -> StructuredTravelPlan:
        return self.first_plan

    def revise_plan(
        self,
        requirement: TravelRequirement,
        plan: StructuredTravelPlan,
        check_messages: tuple[str, ...],
        attempt: int,
        context=None,
    ) -> StructuredTravelPlan:
        self.revision_calls += 1
        return self.revised_plan


class FixedTravelDataProvider:
    def __init__(self, data: TravelDataBundle) -> None:
        self.data = data
        self.collect_calls = 0

    def collect(
        self,
        requirement: TravelRequirement,
        plan: StructuredTravelPlan,
    ) -> TravelDataBundle:
        self.collect_calls += 1
        return self.data


class PlanAwareTravelDataProvider:
    def __init__(
        self,
        blocked_activity_name: str,
        failing_data: TravelDataBundle,
        passing_data: TravelDataBundle,
    ) -> None:
        self.blocked_activity_name = blocked_activity_name
        self.failing_data = failing_data
        self.passing_data = passing_data
        self.collect_calls = 0

    def collect(
        self,
        requirement: TravelRequirement,
        plan: StructuredTravelPlan,
    ) -> TravelDataBundle:
        self.collect_calls += 1
        activity_names = {
            block.main_activity.name
            for day in plan.current_segment.days
            for block in day.time_blocks
        }
        if self.blocked_activity_name in activity_names:
            return self.failing_data
        return self.passing_data


def _travel_data(
    weather: WeatherSnapshot | None = None,
    distances: tuple[DistanceEstimate, ...] = (),
    opening_hours: tuple[OpeningHoursFinding, ...] = (),
    opening_hours_gap: str | None = None,
) -> TravelDataBundle:
    return TravelDataBundle(
        city="成都",
        adcode="510100",
        weather=weather,
        activity_pois=(),
        restaurant_pois=(),
        hotel_candidates=(),
        distance_estimates=distances,
        opening_hours_findings=opening_hours,
        opening_hours_gap=opening_hours_gap,
    )


class TravelDataCheckTests(unittest.TestCase):
    def test_travel_data_summary_log_includes_all_collection_counts(self):
        provider = RevisingProvider(
            first_plan=_plan(Activity("成都博物馆", "历史文化", "室内参观。")),
            revised_plan=_plan(Activity("成都博物馆", "历史文化", "室内参观。")),
        )
        travel_data_provider = FixedTravelDataProvider(_travel_data())

        with self.assertLogs("backend.agent.workflow", level="INFO") as captured:
            run_planning_workflow(
                _requirement(),
                provider=provider,
                travel_data_provider=travel_data_provider,
            )

        self.assertTrue(
            any(
                "agent.travel_data.collected city=成都 activity_pois=0 restaurant_pois=0 distances=0"
                in message
                for message in captured.output
            )
        )

    def test_rainy_weather_revises_outdoor_activity_to_indoor_plan(self):
        provider = RevisingProvider(
            first_plan=_plan(
                Activity(
                    name="人民公园",
                    kind="本地体验",
                    rationale="户外喝茶散步。",
                )
            ),
            revised_plan=_plan(
                Activity(
                    name="成都博物馆",
                    kind="历史文化",
                    rationale="雨天改为室内参观。",
                )
            ),
        )
        travel_data_provider = FixedTravelDataProvider(
            _travel_data(
                weather=WeatherSnapshot(
                    city="成都",
                    weather="中雨",
                    temperature="26",
                    report_time="2026-07-08 10:00:00",
                )
            )
        )

        result = run_planning_workflow(
            _requirement(),
            provider=provider,
            travel_data_provider=travel_data_provider,
        )

        self.assertEqual(provider.revision_calls, 1)
        self.assertEqual(result.status, "success")
        self.assertEqual(
            result.plan.current_segment.days[0].time_blocks[0].main_activity.name,
            "抵达并入住酒店",
        )
        weather_check = next(
            check for check in result.check_summary if check.name == "天气"
        )
        self.assertEqual(weather_check.status, "passed")
        self.assertIn("中雨", weather_check.message)

    def test_shower_weather_is_advisory_instead_of_revision(self):
        provider = RevisingProvider(
            first_plan=_plan(
                Activity(
                    name="冈巴拉山口观景",
                    kind="自然风景",
                    rationale="短暂停留拍照，也可视天气调整为车览。",
                )
            ),
            revised_plan=_plan(
                Activity(
                    name="西藏博物馆",
                    kind="历史文化",
                    rationale="不应因为阵雨直接触发修订。",
                )
            ),
        )
        travel_data_provider = FixedTravelDataProvider(
            _travel_data(
                weather=WeatherSnapshot(
                    city="拉萨市",
                    weather="阵雨",
                    temperature="26",
                    report_time="2026-07-09 17:38:21",
                )
            )
        )

        result = run_planning_workflow(
            _requirement(),
            provider=provider,
            travel_data_provider=travel_data_provider,
        )

        self.assertEqual(provider.revision_calls, 0)
        self.assertEqual(result.status, "success")
        weather_check = next(
            check for check in result.check_summary if check.name == "天气"
        )
        self.assertEqual(weather_check.status, "advisory")
        self.assertIn("阵雨", weather_check.message)
        self.assertIn("备选", weather_check.message)

    def test_legacy_distance_estimates_no_longer_drive_revision(self):
        provider = RevisingProvider(
            first_plan=_plan(
                Activity(
                    name="跨区景点",
                    kind="历史文化",
                    rationale="移动较远。",
                )
            ),
            revised_plan=_plan(
                Activity(
                    name="近距离博物馆",
                    kind="历史文化",
                    rationale="减少移动。",
                )
            ),
        )
        travel_data_provider = PlanAwareTravelDataProvider(
            blocked_activity_name="跨区景点",
            failing_data=_travel_data(
                distances=(
                    DistanceEstimate(
                        origin="跨区景点",
                        destination="晚餐地点",
                        meters=26000,
                    ),
                )
            ),
            passing_data=_travel_data(
                distances=(
                    DistanceEstimate(
                        origin="近距离博物馆",
                        destination="晚餐地点",
                        meters=2500,
                    ),
                )
            ),
        )

        result = run_planning_workflow(
            _requirement(),
            provider=provider,
            travel_data_provider=travel_data_provider,
        )

        self.assertEqual(provider.revision_calls, 0)
        self.assertEqual(result.status, "success")
        self.assertFalse(any(check.name == "距离" for check in result.check_summary))

    def test_legacy_distance_estimates_do_not_create_a_route_check(self):
        provider = RevisingProvider(
            first_plan=_plan(
                Activity(
                    name="西藏博物馆",
                    kind="历史文化",
                    rationale="了解西藏历史文化。",
                )
            ),
            revised_plan=_plan(
                Activity(
                    name="室内备选",
                    kind="历史文化",
                    rationale="不应被错误距离触发。",
                )
            ),
        )
        travel_data_provider = FixedTravelDataProvider(
            _travel_data(
                distances=(
                    DistanceEstimate(
                        origin="抵达拉萨",
                        destination="西藏博物馆",
                        meters=378000,
                    ),
                )
            )
        )

        result = run_planning_workflow(
            _requirement(),
            provider=provider,
            travel_data_provider=travel_data_provider,
        )

        self.assertEqual(provider.revision_calls, 0)
        self.assertEqual(result.status, "success")
        self.assertFalse(any(check.name == "距离" for check in result.check_summary))

    def test_confirmed_closure_triggers_revision(self):
        provider = RevisingProvider(
            first_plan=_plan(
                Activity(
                    name="闭馆博物馆",
                    kind="历史文化",
                    rationale="测试闭馆。",
                )
            ),
            revised_plan=_plan(
                Activity(
                    name="开放博物馆",
                    kind="历史文化",
                    rationale="改为开放场馆。",
                )
            ),
        )
        travel_data_provider = PlanAwareTravelDataProvider(
            blocked_activity_name="闭馆博物馆",
            failing_data=_travel_data(
                opening_hours=(
                    OpeningHoursFinding(
                        activity_name="闭馆博物馆",
                        status="closed",
                        message="闭馆博物馆在计划时段确认闭馆。",
                    ),
                )
            ),
            passing_data=_travel_data(
                opening_hours=(
                    OpeningHoursFinding(
                        activity_name="开放博物馆",
                        status="open",
                        message="开放博物馆在计划时段开放。",
                    ),
                )
            ),
        )

        result = run_planning_workflow(
            _requirement(),
            provider=provider,
            travel_data_provider=travel_data_provider,
        )

        self.assertEqual(provider.revision_calls, 1)
        self.assertEqual(result.status, "success")
        opening_check = next(
            check for check in result.check_summary if check.name == "营业时间"
        )
        self.assertEqual(opening_check.status, "passed")
        self.assertIn("开放博物馆在计划时段开放", opening_check.message)

    def test_missing_opening_hours_data_is_advisory(self):
        provider = RevisingProvider(
            first_plan=_plan(
                Activity(
                    name="人民公园",
                    kind="本地体验",
                    rationale="测试营业时间缺口。",
                )
            ),
            revised_plan=_plan(
                Activity(
                    name="成都博物馆",
                    kind="历史文化",
                    rationale="不应被调用。",
                )
            ),
        )
        travel_data_provider = FixedTravelDataProvider(
            _travel_data(
                opening_hours=(
                    OpeningHoursFinding(
                        activity_name="人民公园",
                        status="unknown",
                        message="人民公园缺少可靠营业时间。",
                    ),
                ),
                opening_hours_gap="高德未返回稳定营业时间字段。",
            )
        )

        result = run_planning_workflow(
            _requirement(),
            provider=provider,
            travel_data_provider=travel_data_provider,
        )

        self.assertEqual(provider.revision_calls, 0)
        self.assertEqual(result.status, "success")
        opening_checks = [
            check for check in result.check_summary if check.name == "营业时间"
        ]
        self.assertTrue(opening_checks)
        self.assertTrue(all(check.status == "advisory" for check in opening_checks))


if __name__ == "__main__":
    unittest.main()
