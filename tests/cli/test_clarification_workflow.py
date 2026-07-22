import subprocess
import sys
import unittest
from datetime import date, timedelta

from backend.domain.models import TravelRequirement
from backend.domain.requirements import collect_travel_requirement
from backend.agent.workflow import run_planning_workflow


FUTURE_START = (date.today() + timedelta(days=2)).isoformat()


class ClarificationWorkflowTests(unittest.TestCase):
    def test_collects_all_missing_key_requirements(self):
        answers = iter(
            [
                "成都",
                "4",
                "2026-07-15",
                "2",
                "6000",
                "想吃地道小吃，也想看历史文化",
                "轻松",
                "",
                "",
            ]
        )
        prompts: list[str] = []

        requirement = collect_travel_requirement(
            today=date(2026, 7, 11),
            input_fn=lambda prompt: prompts.append(prompt) or next(answers),
        )

        self.assertEqual(requirement.destination, "成都")
        self.assertEqual(requirement.days, 4)
        self.assertEqual(requirement.travelers, 2)
        self.assertEqual(requirement.budget, 6000)
        self.assertEqual(requirement.preferences, ("想吃地道小吃，也想看历史文化",))
        self.assertEqual(requirement.pace, "轻松")
        self.assertEqual(requirement.start_date, date(2026, 7, 15))
        self.assertIn("目的地", "\n".join(prompts))
        self.assertIn("几天", "\n".join(prompts))
        self.assertIn("几个人", "\n".join(prompts))
        self.assertIn("预算", "\n".join(prompts))
        self.assertIn("偏好", "\n".join(prompts))
        self.assertIn("节奏", "\n".join(prompts))

    def test_collects_numeric_answers_with_chinese_units(self):
        answers = iter(
            [
                "武汉",
                "3天",
                "2026-07-15",
                "2人",
                "6000元",
                "想吃热干面，也想看历史文化",
                "标准",
                "下午",
                "晚上",
            ]
        )

        requirement = collect_travel_requirement(
            today=date(2026, 7, 11),
            input_fn=lambda prompt: next(answers),
        )

        self.assertEqual(requirement.destination, "武汉")
        self.assertEqual(requirement.days, 3)
        self.assertEqual(requirement.travelers, 2)
        self.assertEqual(requirement.budget, 6000)
        self.assertEqual(requirement.arrival_window, "下午")
        self.assertEqual(requirement.departure_window, "晚上")

    def test_complete_requirement_does_not_prompt(self):
        prompts: list[str] = []

        requirement = collect_travel_requirement(
            destination="成都",
            days=4,
            travelers=2,
            budget=6000,
            preferences=("美食", "历史文化"),
            pace="standard",
            start_date=date(2026, 7, 15),
            arrival_window="上午",
            departure_window="晚上",
            today=date(2026, 7, 11),
            input_fn=lambda prompt: prompts.append(prompt) or "",
        )

        self.assertEqual(requirement.pace, "标准")
        self.assertEqual(prompts, [])

    def test_cli_asks_for_missing_requirements_when_demo_is_none(self):
        completed = subprocess.run(
            [sys.executable, "-m", "backend.cli", "--demo", "none"],
            input="\n".join(
                [
                    "成都",
                    "4",
                    FUTURE_START,
                    "2",
                    "6000",
                    "想吃地道小吃，也想看历史文化",
                    "轻松",
                    "",
                    "",
                    "y",
                ]
            )
            + "\n",
            capture_output=True,
            text=True,
            env={"SMARTTRIP_SKIP_DOTENV": "1"},
            check=True,
        )

        output = completed.stdout
        self.assertIn("目的地", output)
        self.assertIn("几天", output)
        self.assertIn("几个人", output)
        self.assertIn("预算", output)
        self.assertIn("偏好", output)
        self.assertIn("节奏", output)
        self.assertIn("请确认旅行需求", output)
        self.assertIn("确认生成吗", output)
        self.assertIn("智慧旅行计划：成都 4 日", output)
        self.assertIn("偏好原文: 想吃地道小吃，也想看历史文化", output)
        self.assertIn("偏好初步识别: 美食、历史文化", output)

    def test_cli_accepts_numeric_answers_with_units(self):
        completed = subprocess.run(
            [sys.executable, "-m", "backend.cli", "--demo", "none"],
            input="\n".join(
                [
                    "成都",
                    "4天",
                    FUTURE_START,
                    "2人",
                    "6000元",
                    "想吃地道小吃，也想看历史文化",
                    "轻松",
                    "",
                    "",
                    "yes",
                ]
            )
            + "\n",
            capture_output=True,
            text=True,
            env={"SMARTTRIP_SKIP_DOTENV": "1"},
            check=True,
        )

        self.assertIn("智慧旅行计划：成都 4 日", completed.stdout)
        self.assertIn("人数: 2 人", completed.stdout)
        self.assertIn("预算: 6000 元", completed.stdout)

    def test_cli_non_chengdu_demo_provider_fails_without_traceback(self):
        completed = subprocess.run(
            [sys.executable, "-m", "backend.cli", "--demo", "none"],
            input="\n".join(
                [
                    "武汉",
                    "3天",
                    FUTURE_START,
                    "2人",
                    "6000元",
                    "想吃热干面，也想看历史文化",
                    "标准",
                    "",
                    "",
                    "y",
                ]
            )
            + "\n",
            capture_output=True,
            text=True,
            env={"SMARTTRIP_SKIP_DOTENV": "1"},
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("生成错误", completed.stderr)
        self.assertIn("成都和上海 demo", completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)

    def test_cli_confirmation_no_cancels_before_provider_setup(self):
        completed = subprocess.run(
            [
                sys.executable,
                "-m", "backend.cli",
                "--demo",
                "none",
                "--provider",
                "deepseek",
            ],
            input="\n".join(
                [
                    "武汉",
                    "3天",
                    FUTURE_START,
                    "2人",
                    "6000元",
                    "想吃热干面，也想看历史文化",
                    "标准",
                    "",
                    "",
                    "n",
                ]
            )
            + "\n",
            capture_output=True,
            text=True,
            env={"SMARTTRIP_SKIP_DOTENV": "1"},
            check=True,
        )

        self.assertIn("请确认旅行需求", completed.stdout)
        self.assertIn("已取消生成", completed.stdout)
        self.assertNotIn("DEEPSEEK_API_KEY", completed.stderr)
        self.assertNotIn("智慧旅行计划", completed.stdout)

    def test_cli_confirmation_eof_fails_without_traceback(self):
        completed = subprocess.run(
            [sys.executable, "-m", "backend.cli", "--demo", "none"],
            input="\n".join(
                [
                "成都",
                "4",
                FUTURE_START,
                "2",
                    "6000",
                    "想吃地道小吃，也想看历史文化",
                "轻松",
                ]
            )
            + "\n",
            capture_output=True,
            text=True,
            env={"SMARTTRIP_SKIP_DOTENV": "1"},
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("输入错误", completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)

    def test_cli_missing_interactive_input_fails_without_traceback(self):
        completed = subprocess.run(
            [sys.executable, "-m", "backend.cli", "--demo", "none"],
            input="",
            capture_output=True,
            text=True,
            env={"SMARTTRIP_SKIP_DOTENV": "1"},
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("输入错误", completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)

    def test_relaxed_standard_and_compact_pace_have_visible_density_difference(self):
        relaxed = run_planning_workflow(
            TravelRequirement(
                destination="成都",
                days=4,
                travelers=2,
                budget=6000,
                preferences=("美食", "历史文化"),
                pace="轻松",
                start_date=date(2026, 7, 15),
            )
        )
        standard = run_planning_workflow(
            TravelRequirement(
                destination="成都",
                days=4,
                travelers=2,
                budget=6000,
                preferences=("美食", "历史文化"),
                pace="标准",
                start_date=date(2026, 7, 15),
            )
        )
        compact = run_planning_workflow(
            TravelRequirement(
                destination="成都",
                days=4,
                travelers=2,
                budget=6000,
                preferences=("美食", "历史文化"),
                pace="紧凑",
                start_date=date(2026, 7, 15),
            )
        )

        relaxed_blocks = sum(
            len(day.time_blocks) for day in relaxed.plan.current_segment.days
        )
        standard_blocks = sum(
            len(day.time_blocks) for day in standard.plan.current_segment.days
        )
        compact_blocks = sum(
            len(day.time_blocks) for day in compact.plan.current_segment.days
        )
        self.assertLess(relaxed_blocks, standard_blocks)
        self.assertLess(standard_blocks, compact_blocks)
        compact_pace_check = next(
            check for check in compact.check_summary if check.name == "节奏"
        )
        self.assertIn("紧凑", compact_pace_check.message)


if __name__ == "__main__":
    unittest.main()
