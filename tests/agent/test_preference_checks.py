import unittest
from datetime import date

from backend.domain.models import (
    Activity,
    CostEstimate,
    CostRange,
    StaySegment,
    StructuredTravelPlan,
    TimeBlock,
    TravelDay,
    TravelRequirement,
)
from backend.agent.workflow import run_planning_workflow


def _requirement(preferences: tuple[str, ...]) -> TravelRequirement:
    return TravelRequirement(
        destination="成都",
        days=1,
        travelers=1,
        budget=1000,
        preferences=preferences,
        pace="轻松",
        start_date=date(2026, 7, 15),
    )


def _plan(*activities: Activity) -> StructuredTravelPlan:
    return StructuredTravelPlan(
        stay_segments=(
            StaySegment(
                travel_anchor="成都",
                lodging_base="测试区域",
                days=(
                    TravelDay(
                        number=1,
                        theme="偏好测试",
                        time_blocks=tuple(
                            TimeBlock(name=f"时段 {index}", main_activity=activity)
                            for index, activity in enumerate(activities, start=1)
                        ),
                    ),
                ),
            ),
        ),
        budget_estimate="约 500-700 元",
        cost_estimate=CostEstimate(
            categories=(
                CostRange(category="住宿", low=300, high=400),
                CostRange(category="餐饮", low=100, high=150),
                CostRange(category="门票活动", low=100, high=150),
            )
        ),
    )


class FixedPlanProvider:
    def __init__(self, plan: StructuredTravelPlan) -> None:
        self.plan = plan
        self.revision_calls = 0

    def create_plan(self, requirement: TravelRequirement, context=None) -> StructuredTravelPlan:
        return self.plan

    def revise_plan(
        self,
        requirement: TravelRequirement,
        plan: StructuredTravelPlan,
        check_messages: tuple[str, ...],
        attempt: int,
        context=None,
    ) -> StructuredTravelPlan:
        self.revision_calls += 1
        return self.plan


class InterpretingPlanProvider(FixedPlanProvider):
    def __init__(
        self,
        plan: StructuredTravelPlan,
        interpreted_preferences: tuple[str, ...],
    ) -> None:
        super().__init__(plan)
        self.interpreted_preferences = interpreted_preferences
        self.interpret_calls = 0

    def interpret_preferences(self, preferences: tuple[str, ...]) -> tuple[str, ...]:
        self.interpret_calls += 1
        return self.interpreted_preferences


class BrokenPreferenceInterpreterProvider(FixedPlanProvider):
    def __init__(self, plan: StructuredTravelPlan) -> None:
        super().__init__(plan)
        self.interpret_calls = 0

    def interpret_preferences(self, preferences: tuple[str, ...]) -> tuple[str, ...]:
        self.interpret_calls += 1
        raise RuntimeError("preference model unavailable")


class PreferenceCheckTests(unittest.TestCase):
    def test_workflow_uses_provider_preference_interpreter_when_available(self):
        provider = InterpretingPlanProvider(
            _plan(
                Activity(
                    name="纳木错湖畔观景",
                    kind="自然风景",
                    rationale="适合沿途风光和高原景色体验。",
                )
            ),
            interpreted_preferences=("自然风景",),
        )

        result = run_planning_workflow(
            _requirement(("想要一些规则词库不容易识别的审美体验",)),
            provider=provider,
        )

        self.assertEqual(provider.interpret_calls, 1)
        self.assertEqual(result.requirement.preferences, ("自然风景",))
        self.assertEqual(
            result.requirement.original_preferences,
            ("想要一些规则词库不容易识别的审美体验",),
        )

    def test_workflow_falls_back_to_rule_preferences_when_interpreter_fails(self):
        provider = BrokenPreferenceInterpreterProvider(
            _plan(
                Activity(
                    name="西藏博物馆",
                    kind="历史文化",
                    rationale="了解西藏文化。",
                ),
                Activity(
                    name="羊卓雍措沿途观景",
                    kind="自然风景",
                    rationale="欣赏路途中的高原美景。",
                ),
            )
        )

        result = run_planning_workflow(
            _requirement(("体验西藏的文化和路途中的美景",)),
            provider=provider,
        )

        self.assertEqual(provider.interpret_calls, 1)
        self.assertEqual(result.requirement.preferences, ("历史文化", "自然风景"))

    def test_preference_check_passes_when_all_tags_are_covered(self):
        provider = FixedPlanProvider(
            _plan(
                Activity(
                    name="成都博物馆",
                    kind="历史文化",
                    rationale="了解城市历史。",
                ),
                Activity(
                    name="奎星楼街小吃",
                    kind="美食",
                    rationale="集中体验本地小吃。",
                ),
            )
        )

        result = run_planning_workflow(
            _requirement(("历史文化", "美食")),
            provider=provider,
        )

        preference_check = next(
            check for check in result.check_summary if check.name == "偏好"
        )
        self.assertEqual(preference_check.status, "passed")
        self.assertIn("已覆盖: 美食、历史文化", preference_check.message)

    def test_preference_check_is_advisory_when_some_tags_are_missing(self):
        provider = FixedPlanProvider(
            _plan(
                Activity(
                    name="成都博物馆",
                    kind="历史文化",
                    rationale="了解城市历史。",
                )
            )
        )

        result = run_planning_workflow(
            _requirement(("历史文化", "自然风景")),
            provider=provider,
        )

        self.assertEqual(result.status, "success")
        self.assertEqual(provider.revision_calls, 0)
        preference_check = next(
            check for check in result.check_summary if check.name == "偏好"
        )
        self.assertEqual(preference_check.status, "advisory")
        self.assertIn("已覆盖: 历史文化", preference_check.message)
        self.assertIn("缺少: 自然风景", preference_check.message)

    def test_preference_check_is_advisory_when_no_tags_are_covered(self):
        provider = FixedPlanProvider(
            _plan(
                Activity(
                    name="酒店休息",
                    kind="交通住宿",
                    rationale="保持低强度。",
                )
            )
        )

        result = run_planning_workflow(
            _requirement(("购物", "夜生活")),
            provider=provider,
        )

        self.assertEqual(result.status, "success")
        preference_check = next(
            check for check in result.check_summary if check.name == "偏好"
        )
        self.assertEqual(preference_check.status, "advisory")
        self.assertIn("缺少: 购物、夜生活", preference_check.message)


if __name__ == "__main__":
    unittest.main()
