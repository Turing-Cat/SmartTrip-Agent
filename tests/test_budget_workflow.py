import unittest
from datetime import date

from smarttrip_agent.demo import chengdu_demo_requirement
from smarttrip_agent.models import (
    Activity,
    CostEstimate,
    CostRange,
    StaySegment,
    StructuredTravelPlan,
    TimeBlock,
    TravelDay,
    TravelRequirement,
)
from smarttrip_agent.rendering import render_cli_output
from smarttrip_agent.workflow import run_planning_workflow


def _one_day_plan(cost_estimate: CostEstimate | None) -> StructuredTravelPlan:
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
                                main_activity=Activity(
                                    name="人民公园",
                                    kind="本地体验",
                                    rationale="测试活动。",
                                ),
                            ),
                        ),
                    ),
                ),
            ),
        ),
        budget_estimate="测试预算",
        cost_estimate=cost_estimate,
    )


class FixedPlanProvider:
    def __init__(self, plan: StructuredTravelPlan) -> None:
        self.plan = plan
        self.revision_calls = 0

    def create_plan(self, requirement: TravelRequirement) -> StructuredTravelPlan:
        return self.plan

    def revise_plan(
        self,
        requirement: TravelRequirement,
        plan: StructuredTravelPlan,
        check_messages: tuple[str, ...],
        attempt: int,
    ) -> StructuredTravelPlan:
        self.revision_calls += 1
        return self.plan


class RevisingPlanProvider:
    def __init__(
        self,
        first_plan: StructuredTravelPlan,
        revised_plan: StructuredTravelPlan,
    ) -> None:
        self.first_plan = first_plan
        self.revised_plan = revised_plan
        self.revision_calls = 0

    def create_plan(self, requirement: TravelRequirement) -> StructuredTravelPlan:
        return self.first_plan

    def revise_plan(
        self,
        requirement: TravelRequirement,
        plan: StructuredTravelPlan,
        check_messages: tuple[str, ...],
        attempt: int,
    ) -> StructuredTravelPlan:
        self.revision_calls += 1
        return self.revised_plan


class BudgetWorkflowTests(unittest.TestCase):
    def test_demo_workflow_uses_structured_budget_range_for_budget_check(self):
        result = run_planning_workflow(chengdu_demo_requirement())

        self.assertIsNotNone(result.plan.cost_estimate)
        self.assertEqual(result.plan.cost_estimate.total_low, 5200)
        self.assertEqual(result.plan.cost_estimate.total_high, 5900)
        budget_check = next(
            check for check in result.check_summary if check.name == "预算"
        )
        self.assertEqual(budget_check.status, "passed")
        self.assertIn("预算 6000 元", budget_check.message)
        self.assertIn("估算总额 5200-5900 元", budget_check.message)
        self.assertIn("住宿", budget_check.message)

        output = render_cli_output(result)
        self.assertIn("费用估算", output)
        self.assertIn("住宿: 2200-2500 元", output)

    def test_over_budget_plan_triggers_revision_until_budget_passes(self):
        over_budget = _one_day_plan(
            CostEstimate(
                categories=(
                    CostRange(category="住宿", low=7000, high=8000),
                    CostRange(category="餐饮", low=1000, high=1200),
                )
            )
        )
        revised = _one_day_plan(
            CostEstimate(
                categories=(
                    CostRange(category="住宿", low=2500, high=3000),
                    CostRange(category="餐饮", low=1000, high=1200),
                )
            )
        )
        provider = RevisingPlanProvider(over_budget, revised)

        result = run_planning_workflow(
            chengdu_demo_requirement(),
            provider=provider,
        )

        self.assertEqual(provider.revision_calls, 1)
        self.assertEqual(result.status, "success")
        self.assertEqual(result.revision_attempts, 1)
        budget_check = next(
            check for check in result.check_summary if check.name == "预算"
        )
        self.assertEqual(budget_check.status, "passed")
        self.assertIn("估算总额 3500-4200 元", budget_check.message)

    def test_budget_revision_stops_after_three_attempts(self):
        over_budget = _one_day_plan(
            CostEstimate(
                categories=(
                    CostRange(category="住宿", low=7000, high=8000),
                    CostRange(category="餐饮", low=1000, high=1200),
                )
            )
        )
        provider = FixedPlanProvider(over_budget)

        result = run_planning_workflow(
            chengdu_demo_requirement(),
            provider=provider,
        )

        self.assertEqual(provider.revision_calls, 3)
        self.assertEqual(result.revision_attempts, 3)
        self.assertEqual(result.status, "planning_failure")
        budget_check = next(
            check for check in result.check_summary if check.name == "预算"
        )
        self.assertEqual(budget_check.status, "failed")

    def test_missing_budget_fails_without_revision(self):
        requirement = TravelRequirement(
            destination="成都",
            days=4,
            travelers=2,
            budget=0,
            preferences=("美食",),
            pace="轻松",
            start_date=date(2026, 7, 15),
        )
        provider = FixedPlanProvider(
            _one_day_plan(
                CostEstimate(
                    categories=(
                        CostRange(category="住宿", low=2000, high=2500),
                    )
                )
            )
        )

        result = run_planning_workflow(requirement, provider=provider)

        self.assertEqual(provider.revision_calls, 0)
        self.assertEqual(result.status, "planning_failure")
        budget_check = next(
            check for check in result.check_summary if check.name == "预算"
        )
        self.assertIn("缺少有效预算", budget_check.message)

    def test_missing_cost_estimate_fails_after_revision_limit(self):
        provider = FixedPlanProvider(_one_day_plan(cost_estimate=None))

        result = run_planning_workflow(
            chengdu_demo_requirement(),
            provider=provider,
        )

        self.assertEqual(provider.revision_calls, 3)
        self.assertEqual(result.status, "planning_failure")
        budget_check = next(
            check for check in result.check_summary if check.name == "预算"
        )
        self.assertIn("缺少可检查的费用分类范围", budget_check.message)

    def test_budget_range_crossing_budget_is_advisory_without_revision(self):
        provider = FixedPlanProvider(
            _one_day_plan(
                CostEstimate(
                    categories=(
                        CostRange(category="住宿", low=5000, high=6200),
                        CostRange(category="餐饮", low=300, high=300),
                    )
                )
            )
        )

        result = run_planning_workflow(
            chengdu_demo_requirement(),
            provider=provider,
        )

        self.assertEqual(provider.revision_calls, 0)
        self.assertEqual(result.status, "success")
        budget_check = next(
            check for check in result.check_summary if check.name == "预算"
        )
        self.assertEqual(budget_check.status, "advisory")
        self.assertIn("存在超支风险", budget_check.message)


if __name__ == "__main__":
    unittest.main()
