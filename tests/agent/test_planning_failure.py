import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from backend.agent.demo import chengdu_demo_requirement, difficult_demo_requirement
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
from backend.agent.rendering import render_cli_output, render_markdown
from backend.agent.workflow import run_planning_workflow


def _over_budget_plan() -> StructuredTravelPlan:
    return StructuredTravelPlan(
        stay_segments=(
            StaySegment(
                travel_anchor="成都",
                lodging_base="春熙路周边",
                days=(
                    TravelDay(
                        number=1,
                        theme="超预算测试",
                        time_blocks=(
                            TimeBlock(
                                name="上午",
                                main_activity=Activity(
                                    name="高价景点",
                                    kind="本地体验",
                                    rationale="用于测试失败路径。",
                                ),
                            ),
                        ),
                    ),
                ),
            ),
        ),
        budget_estimate="约 8000-9200 元",
        cost_estimate=CostEstimate(
            categories=(
                CostRange(category="住宿", low=7000, high=8000),
                CostRange(category="餐饮", low=1000, high=1200),
            )
        ),
    )


class AlwaysFailingProvider:
    def __init__(self) -> None:
        self.revision_calls = 0

    def create_plan(self, requirement: TravelRequirement, context=None) -> StructuredTravelPlan:
        return _over_budget_plan()

    def revise_plan(
        self,
        requirement: TravelRequirement,
        plan: StructuredTravelPlan,
        check_messages: tuple[str, ...],
        attempt: int,
        context=None,
    ) -> StructuredTravelPlan:
        self.revision_calls += 1
        return _over_budget_plan()


class PlanningFailureTests(unittest.TestCase):
    def test_unresolved_blocking_failure_becomes_planning_failure(self):
        provider = AlwaysFailingProvider()

        result = run_planning_workflow(
            difficult_demo_requirement(),
            provider=provider,
        )

        self.assertEqual(provider.revision_calls, 3)
        self.assertEqual(result.revision_attempts, 3)
        self.assertEqual(result.status, "planning_failure")
        self.assertTrue(result.risky_candidate)
        self.assertTrue(result.manual_adjustment_suggestions)
        self.assertIn("预算", "\n".join(result.manual_adjustment_suggestions))
        failed_checks = [
            check for check in result.check_summary if check.status == "failed"
        ]
        self.assertTrue(failed_checks)
        self.assertIn("确定超出预算", failed_checks[0].message)

    def test_failure_rendering_marks_risky_candidate_and_suggestions(self):
        result = run_planning_workflow(
            difficult_demo_requirement(),
            provider=AlwaysFailingProvider(),
        )

        output = render_cli_output(result)

        self.assertIn("规划未通过", output)
        self.assertIn("风险候选计划", output)
        self.assertIn("人工调整建议", output)
        self.assertIn("最终状态: planning_failure", output)
        self.assertNotIn("最终状态: success", output)

    def test_markdown_failure_export_marks_candidate_as_not_passing(self):
        result = run_planning_workflow(
            difficult_demo_requirement(),
            provider=AlwaysFailingProvider(),
        )

        markdown = render_markdown(result)

        self.assertIn("规划未通过", markdown)
        self.assertIn("风险候选计划", markdown)
        self.assertIn("未通过必需检查", markdown)
        self.assertIn("最终状态: planning_failure", markdown)

    def test_difficult_demo_cli_demonstrates_final_failure(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            export_path = Path(tmpdir) / "difficult-plan.md"

            completed = subprocess.run(
                [
                    sys.executable,
                    "-m", "backend.cli",
                    "--demo",
                    "difficult",
                    "--export",
                    str(export_path),
                ],
                check=True,
                capture_output=True,
                text=True,
                env={"SMARTTRIP_SKIP_DOTENV": "1"},
            )

            self.assertIn("规划未通过", completed.stdout)
            self.assertIn("最终状态: planning_failure", completed.stdout)
            exported = export_path.read_text(encoding="utf-8")
            self.assertIn("风险候选计划", exported)


if __name__ == "__main__":
    unittest.main()
