import unittest
import logging
import os
from unittest.mock import patch

from backend.agent.demo import chengdu_demo_requirement
from backend.agent.workflow import run_planning_workflow
from backend.runtime.logging import log_json


class ObservabilityTests(unittest.TestCase):
    def test_workflow_emits_high_signal_lifecycle_logs(self) -> None:
        with self.assertLogs("backend.agent.workflow", level="INFO") as logs:
            run_planning_workflow(chengdu_demo_requirement())

        output = "\n".join(logs.output)
        self.assertIn("agent.state.initial", output)
        self.assertIn("agent.state.plan", output)
        self.assertIn("agent.checks.completed", output)
        self.assertIn("agent.run.completed", output)
        self.assertIn("destination=成都", output)

    def test_opt_in_json_logs_redact_credentials_and_private_preferences(self) -> None:
        logger = logging.getLogger("backend.tests.security")
        with patch.dict(os.environ, {"SMARTTRIP_LOG_PAYLOADS": "1"}):
            with self.assertLogs(logger, level="INFO") as captured:
                log_json(
                    logger,
                    "test.event",
                    {
                        "preferences_text": "只属于用户的偏好原文",
                        "original_preferences": ("不想公开的完整旅行意图",),
                        "Authorization": "Bearer secret",
                        "TAVILY_API_KEY": "tvly-secret",
                        "safe": "成都",
                    },
                )

        output = "\n".join(captured.output)
        self.assertIn("[REDACTED]", output)
        self.assertIn("成都", output)
        self.assertNotIn("只属于用户", output)
        self.assertNotIn("不想公开", output)
        self.assertNotIn("tvly-secret", output)
        self.assertNotIn("Bearer secret", output)


if __name__ == "__main__":
    unittest.main()
