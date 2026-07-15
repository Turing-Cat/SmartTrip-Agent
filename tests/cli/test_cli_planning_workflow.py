import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from backend.agent.demo import chengdu_demo_requirement, shanghai_demo_requirement
from backend.domain.models import TravelDataBundle, WeatherSnapshot
from backend.agent.workflow import run_planning_workflow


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
                    "-m",
                    "backend.cli",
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

    def test_shanghai_demo_cli_outputs_standard_history_local_plan(self):
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "backend.cli",
                "--demo",
                "shanghai",
            ],
            check=True,
            capture_output=True,
            text=True,
        )

        output = completed.stdout
        self.assertIn("智慧旅行计划：上海 3 日", output)
        self.assertIn("人数: 1 人", output)
        self.assertIn("预算: 3000 元", output)
        self.assertIn("节奏: 标准", output)
        self.assertIn("抵达并入住酒店", output)
        self.assertIn("本地体验", output)
        self.assertIn("最终状态: success", output)

    def test_workflow_returns_structured_time_block_plan(self):
        result = run_planning_workflow(chengdu_demo_requirement())
        segment = result.plan.current_segment

        self.assertEqual(result.status, "success")
        self.assertEqual(segment.travel_anchor, "成都")
        self.assertEqual(len(segment.days), 4)

        for day in segment.days:
            block_names = [block.name for block in day.time_blocks]
            self.assertEqual(block_names, ["上午", "下午", "晚上"])
            for block in day.time_blocks:
                self.assertTrue(block.main_activity.name)
                self.assertTrue(block.main_activity.rationale)

        self.assertTrue(result.check_summary)
        self.assertTrue(all(check.status != "failed" for check in result.check_summary))
        self.assertTrue(
            any(check.name == "首尾日时间" and check.status == "advisory" for check in result.check_summary)
        )

    def test_shanghai_demo_workflow_returns_structured_plan(self):
        result = run_planning_workflow(shanghai_demo_requirement())
        segment = result.plan.current_segment

        self.assertEqual(result.status, "success")
        self.assertEqual(segment.travel_anchor, "上海")
        self.assertEqual(len(segment.days), 3)
        self.assertEqual(result.requirement.pace, "标准")
        activity_names = {
            block.main_activity.name
            for day in segment.days
            for block in day.time_blocks
        }
        self.assertIn("抵达并入住酒店", activity_names)
        self.assertIn("武康路历史文化街区", activity_names)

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
