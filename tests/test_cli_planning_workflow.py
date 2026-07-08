import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from smarttrip_agent.demo import chengdu_demo_requirement
from smarttrip_agent.models import TravelDataBundle, WeatherSnapshot
from smarttrip_agent.workflow import run_planning_workflow


class FakeTravelDataProvider:
    def collect(self, requirement, plan):
        return TravelDataBundle(
            city="成都",
            adcode="510100",
            weather=WeatherSnapshot(
                city="成都",
                weather="多云",
                temperature="26",
                report_time="2026-07-08 10:00:00",
            ),
            activity_pois=(),
            restaurant_pois=(),
            hotel_candidates=(),
            distance_estimates=(),
            opening_hours_gap="高德未返回稳定营业时间字段，营业时间检查先作为 advisory。",
        )


class CliPlanningWorkflowTests(unittest.TestCase):
    def test_chengdu_demo_cli_outputs_plan_summary_status_and_markdown(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            export_path = Path(tmpdir) / "chengdu-plan.md"

            completed = subprocess.run(
                [
                    sys.executable,
                    "main.py",
                    "--demo",
                    "chengdu",
                    "--export",
                    str(export_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            output = completed.stdout
            self.assertIn("智慧旅行计划", output)
            self.assertIn("成都", output)
            self.assertIn("第 1 天", output)
            self.assertIn("上午", output)
            self.assertIn("检查摘要", output)
            self.assertIn("最终状态: success", output)
            self.assertNotIn("DEBUG", output)
            self.assertNotIn("{", output)

            exported = export_path.read_text(encoding="utf-8")
            self.assertIn("# 成都 4 日智慧旅行计划", exported)
            self.assertIn("## 检查摘要", exported)
            self.assertIn("最终状态: success", exported)

    def test_workflow_returns_structured_time_block_plan(self):
        result = run_planning_workflow(chengdu_demo_requirement())

        self.assertEqual(result.status, "success")
        self.assertEqual(result.plan.destination, "成都")
        self.assertEqual(len(result.plan.days), 4)

        for day in result.plan.days:
            block_names = [block.name for block in day.time_blocks]
            self.assertEqual(block_names, ["上午", "下午", "晚上"])
            for block in day.time_blocks:
                self.assertTrue(block.main_activity.name)
                self.assertTrue(block.main_activity.rationale)

        self.assertTrue(result.check_summary)
        self.assertTrue(all(check.status == "passed" for check in result.check_summary))

    def test_workflow_can_include_external_travel_data_findings(self):
        result = run_planning_workflow(
            chengdu_demo_requirement(),
            travel_data_provider=FakeTravelDataProvider(),
        )

        self.assertIsNotNone(result.travel_data)
        self.assertEqual(result.travel_data.weather.city, "成都")
        messages = "\n".join(check.message for check in result.check_summary)
        self.assertIn("高德天气", messages)
        self.assertIn("营业时间", messages)


if __name__ == "__main__":
    unittest.main()
