import json
import os
import subprocess
import sys
import unittest
from datetime import date

from smarttrip_agent.demo import chengdu_demo_requirement
from smarttrip_agent.models import TravelRequirement
from smarttrip_agent.providers import DeepSeekConfigurationError, DeepSeekPlanningProvider
from smarttrip_agent.workflow import run_planning_workflow


class DeepSeekGenerationTests(unittest.TestCase):
    def test_deepseek_provider_posts_openai_compatible_request_and_parses_plan(self):
        captured: dict[str, object] = {}

        def fake_http_post(url: str, headers: dict[str, str], payload: dict[str, object]):
            captured["url"] = url
            captured["headers"] = headers
            captured["payload"] = payload
            plan_json = {
                "destination": "成都",
                "lodging_area": "春熙路周边",
                "budget_estimate": "约 5200-5900 元",
                "cost_estimate": {
                    "categories": [
                        {"category": "住宿", "low": 2200, "high": 2500},
                        {"category": "餐饮", "low": 1200, "high": 1400},
                        {"category": "门票活动", "low": 600, "high": 700},
                        {"category": "市内交通", "low": 400, "high": 500},
                        {"category": "杂项缓冲", "low": 800, "high": 800},
                    ]
                },
                "days": [
                    {
                        "number": 1,
                        "theme": "美食与历史",
                        "time_blocks": [
                            {
                                "name": "上午",
                                "main_activity": {
                                    "name": "宽窄巷子",
                                    "kind": "历史文化",
                                    "rationale": "适合轻松了解老成都街区。",
                                },
                                "meal_suggestion": "担担面",
                            },
                            {
                                "name": "下午",
                                "main_activity": {
                                    "name": "人民公园",
                                    "kind": "本地体验",
                                    "rationale": "茶馆体验符合轻松节奏。",
                                },
                            },
                            {
                                "name": "晚上",
                                "main_activity": {
                                    "name": "奎星楼街",
                                    "kind": "美食",
                                    "rationale": "集中体验成都小吃。",
                                },
                                "meal_suggestion": "串串",
                            },
                        ],
                    }
                ],
            }
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(plan_json, ensure_ascii=False)
                        }
                    }
                ]
            }

        provider = DeepSeekPlanningProvider(
            api_key="test-key",
            base_url="https://api.deepseek.com",
            model="deepseek-v4-pro",
            http_post=fake_http_post,
        )

        plan = provider.create_plan(chengdu_demo_requirement())

        self.assertEqual(plan.current_segment.travel_anchor, "成都")
        self.assertEqual(plan.current_segment.lodging_base, "春熙路周边")
        self.assertEqual(plan.cost_estimate.total_low, 5200)
        self.assertEqual(plan.cost_estimate.total_high, 5900)
        self.assertEqual(plan.current_segment.days[0].time_blocks[0].name, "上午")
        self.assertEqual(captured["url"], "https://api.deepseek.com/chat/completions")
        self.assertEqual(captured["headers"]["Authorization"], "Bearer test-key")
        payload = captured["payload"]
        self.assertEqual(payload["model"], "deepseek-v4-pro")
        self.assertEqual(payload["response_format"], {"type": "json_object"})
        self.assertFalse(payload["stream"])
        self.assertIn("stay_segments", payload["messages"][0]["content"])
        self.assertIn("cost_estimate", payload["messages"][0]["content"])

    def test_missing_deepseek_api_key_has_clear_configuration_error(self):
        with self.assertRaisesRegex(DeepSeekConfigurationError, "DEEPSEEK_API_KEY"):
            DeepSeekPlanningProvider.from_env(env={})

    def test_deepseek_provider_interprets_free_text_preferences(self):
        captured: dict[str, object] = {}

        def fake_http_post(url: str, headers: dict[str, str], payload: dict[str, object]):
            captured["url"] = url
            captured["headers"] = headers
            captured["payload"] = payload
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {"preferences": ["历史文化", "自然风景"]},
                                ensure_ascii=False,
                            )
                        }
                    }
                ]
            }

        provider = DeepSeekPlanningProvider(
            api_key="test-key",
            base_url="https://api.deepseek.com",
            model="deepseek-v4-pro",
            http_post=fake_http_post,
        )

        preferences = provider.interpret_preferences(
            ("体验西藏的文化和路途中的美景",)
        )

        self.assertEqual(preferences, ("历史文化", "自然风景"))
        self.assertEqual(captured["url"], "https://api.deepseek.com/chat/completions")
        payload = captured["payload"]
        self.assertEqual(payload["max_tokens"], 600)
        self.assertEqual(payload["response_format"], {"type": "json_object"})
        self.assertIn("允许标签只有", payload["messages"][0]["content"])
        self.assertIn("路途中的美景", payload["messages"][1]["content"])

    def test_deepseek_provider_accepts_named_time_block_object(self):
        def fake_http_post(url: str, headers: dict[str, str], payload: dict[str, object]):
            plan_json = {
                "destination": "武汉",
                "lodging_area": "江汉路周边",
                "budget_estimate": "约 2600-3000 元",
                "cost_estimate": {
                    "categories": [
                        {"category": "住宿", "low": 900, "high": 1100},
                        {"category": "餐饮", "low": 700, "high": 800},
                        {"category": "门票活动", "low": 300, "high": 400},
                        {"category": "市内交通", "low": 200, "high": 300},
                        {"category": "杂项缓冲", "low": 500, "high": 500},
                    ]
                },
                "days": [
                    {
                        "number": 1,
                        "theme": "轻松抵达",
                        "time_blocks": {
                            "上午": {
                                "main_activity": {
                                    "name": "抵达武汉，入住酒店",
                                    "kind": "交通住宿",
                                    "rationale": "先放行李，降低第一天强度。",
                                }
                            },
                            "下午": {
                                "main_activity": {
                                    "name": "江汉路步行街",
                                    "kind": "本地体验",
                                    "rationale": "轻松熟悉城市。",
                                }
                            },
                        },
                    }
                ],
            }
            return {
                "choices": [
                    {"message": {"content": json.dumps(plan_json, ensure_ascii=False)}}
                ]
            }

        provider = DeepSeekPlanningProvider(
            api_key="test-key",
            http_post=fake_http_post,
        )

        plan = provider.create_plan(
            TravelRequirement(
                destination="武汉",
                days=3,
                travelers=3,
                budget=3000,
                preferences=("轻松",),
                pace="轻松",
                start_date=date(2026, 7, 15),
            )
        )

        self.assertEqual(plan.current_segment.days[0].time_blocks[0].name, "上午")
        self.assertEqual(
            plan.current_segment.days[0].time_blocks[0].main_activity.name,
            "抵达武汉，入住酒店",
        )

    def test_deepseek_provider_accepts_single_object_stay_segment(self):
        calls: list[dict[str, object]] = []
        plan_json = {
            "stay_segments": {
                "travel_anchor": "成都",
                "lodging_base": "春熙路周边",
            },
            "budget_estimate": "约 5200-5900 元",
            "cost_estimate": {
                "categories": [
                    {"category": "住宿", "low": 2200, "high": 2500},
                    {"category": "餐饮", "low": 1200, "high": 1400},
                    {"category": "门票活动", "low": 600, "high": 700},
                    {"category": "市内交通", "low": 400, "high": 500},
                    {"category": "杂项缓冲", "low": 800, "high": 800},
                ]
            },
            "days": [
                {
                    "number": 1,
                    "theme": "美食与历史",
                    "time_blocks": [
                        {
                            "name": "上午",
                            "main_activity": {
                                "name": "宽窄巷子",
                                "kind": "历史文化",
                                "rationale": "适合轻松了解老成都街区。",
                            },
                        }
                    ],
                }
            ],
        }

        def fake_http_post(url: str, headers: dict[str, str], payload: dict[str, object]):
            calls.append(payload)
            return {
                "choices": [
                    {"message": {"content": json.dumps(plan_json, ensure_ascii=False)}}
                ]
            }

        provider = DeepSeekPlanningProvider(api_key="test-key", http_post=fake_http_post)

        plan = provider.create_plan(chengdu_demo_requirement())

        self.assertEqual(plan.current_segment.travel_anchor, "成都")
        self.assertEqual(plan.current_segment.days[0].theme, "美食与历史")
        self.assertEqual(len(calls), 1)

    def test_deepseek_provider_accepts_segment_scoped_plan_metadata(self):
        calls: list[dict[str, object]] = []
        plan_json = {
            "stay_segments": [
                {
                    "travel_anchor": "成都",
                    "lodging_base": "春熙路周边",
                    "budget_estimate": "约 5200-5900 元",
                    "cost_estimate": {
                        "categories": [
                            {"category": "住宿", "low": 2200, "high": 2500},
                            {"category": "餐饮", "low": 1200, "high": 1400},
                            {"category": "门票活动", "low": 600, "high": 700},
                            {"category": "市内交通", "low": 400, "high": 500},
                            {"category": "杂项缓冲", "low": 800, "high": 800},
                        ]
                    },
                    "days": [
                        {
                            "number": 1,
                            "theme": "美食与历史",
                            "time_blocks": [
                                {
                                    "name": "上午",
                                    "main_activity": {
                                        "name": "宽窄巷子",
                                        "kind": "历史文化",
                                        "rationale": "适合轻松了解老成都街区。",
                                    },
                                }
                            ],
                        }
                    ],
                }
            ]
        }

        def fake_http_post(url: str, headers: dict[str, str], payload: dict[str, object]):
            calls.append(payload)
            return {
                "choices": [
                    {"message": {"content": json.dumps(plan_json, ensure_ascii=False)}}
                ]
            }

        provider = DeepSeekPlanningProvider(api_key="test-key", http_post=fake_http_post)

        plan = provider.create_plan(chengdu_demo_requirement())

        self.assertEqual(plan.budget_estimate, "约 5200-5900 元")
        self.assertEqual(plan.cost_estimate.total_high, 5900)
        self.assertEqual(len(calls), 1)

    def test_deepseek_provider_accepts_text_time_blocks(self):
        def fake_http_post(url: str, headers: dict[str, str], payload: dict[str, object]):
            plan_json = {
                "destination": "武汉",
                "lodging_area": "江汉路周边",
                "budget_estimate": "约 2600-3000 元",
                "cost_estimate": {
                    "categories": [
                        {"category": "住宿", "low": 900, "high": 1100},
                        {"category": "餐饮", "low": 700, "high": 800},
                        {"category": "门票活动", "low": 300, "high": 400},
                        {"category": "市内交通", "low": 200, "high": 300},
                        {"category": "杂项缓冲", "low": 500, "high": 500},
                    ]
                },
                "days": [
                    {
                        "number": 1,
                        "theme": "轻松抵达",
                        "time_blocks": [
                            "上午：抵达武汉，入住酒店",
                            "下午：江汉路步行街",
                            "晚上：户部巷小吃",
                        ],
                    }
                ],
            }
            return {
                "choices": [
                    {"message": {"content": json.dumps(plan_json, ensure_ascii=False)}}
                ]
            }

        provider = DeepSeekPlanningProvider(
            api_key="test-key",
            http_post=fake_http_post,
        )

        plan = provider.create_plan(
            TravelRequirement(
                destination="武汉",
                days=3,
                travelers=3,
                budget=3000,
                preferences=("轻松",),
                pace="轻松",
                start_date=date(2026, 7, 15),
            )
        )

        self.assertEqual(plan.current_segment.days[0].time_blocks[0].name, "上午")
        self.assertEqual(
            plan.current_segment.days[0].time_blocks[0].main_activity.name,
            "抵达武汉，入住酒店",
        )
        self.assertEqual(
            plan.current_segment.days[0].time_blocks[0].main_activity.kind,
            "本地体验",
        )

    def test_deepseek_provider_repairs_a_structurally_invalid_plan_once(self):
        calls: list[dict[str, object]] = []
        invalid_plan = {
            "destination": "成都",
            "lodging_area": "春熙路周边",
            "budget_estimate": "约 5200-5900 元",
            "cost_estimate": {
                "categories": [
                    {"category": "住宿", "low": 2200, "high": 2500},
                    {"category": "餐饮", "low": 1200, "high": 1400},
                    {"category": "门票活动", "low": 600, "high": 700},
                    {"category": "市内交通", "low": 400, "high": 500},
                    {"category": "杂项缓冲", "low": 800, "high": 800},
                ]
            },
            "days": [
                {
                    "number": 1,
                    "theme": "美食与历史",
                    "time_blocks": [
                        [
                            {
                                "name": "上午",
                                "main_activity": {
                                    "name": "宽窄巷子",
                                    "kind": "历史文化",
                                    "rationale": "适合轻松了解老成都街区。",
                                },
                            }
                        ]
                    ],
                }
            ],
        }
        repaired_plan = {
            **invalid_plan,
            "days": [
                {
                    **invalid_plan["days"][0],
                    "time_blocks": invalid_plan["days"][0]["time_blocks"][0],
                }
            ],
        }

        def fake_http_post(url: str, headers: dict[str, str], payload: dict[str, object]):
            calls.append(payload)
            content = invalid_plan if len(calls) == 1 else repaired_plan
            return {
                "choices": [
                    {"message": {"content": json.dumps(content, ensure_ascii=False)}}
                ]
            }

        provider = DeepSeekPlanningProvider(api_key="test-key", http_post=fake_http_post)

        plan = provider.create_plan(chengdu_demo_requirement())

        self.assertEqual(plan.current_segment.days[0].time_blocks[0].name, "上午")
        self.assertEqual(len(calls), 2)
        self.assertIn("修复", calls[1]["messages"][0]["content"])

    def test_cli_deepseek_provider_without_key_fails_without_traceback(self):
        env = os.environ.copy()
        env.pop("DEEPSEEK_API_KEY", None)
        env["SMARTTRIP_SKIP_DOTENV"] = "1"

        completed = subprocess.run(
            [sys.executable, "main.py", "--provider", "deepseek"],
            capture_output=True,
            text=True,
            env=env,
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("DEEPSEEK_API_KEY", completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)

    def test_workflow_normalizes_free_text_preferences_with_fake_provider(self):
        requirement = TravelRequirement(
            destination="成都",
            days=4,
            travelers=2,
            budget=6000,
            preferences=("想吃地道小吃，也想看历史文化",),
            pace="轻松",
            start_date=date(2026, 7, 15),
        )

        result = run_planning_workflow(requirement)

        self.assertEqual(result.requirement.preferences, ("美食", "历史文化"))
        self.assertIn("美食、历史文化", "\n".join(check.message for check in result.check_summary))


if __name__ == "__main__":
    unittest.main()
