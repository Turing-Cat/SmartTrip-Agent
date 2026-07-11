import unittest

from smarttrip_agent.demo import chengdu_demo_requirement
from smarttrip_agent.workflow import run_planning_workflow


class ObservabilityTests(unittest.TestCase):
    def test_workflow_emits_high_signal_lifecycle_logs(self) -> None:
        with self.assertLogs("smarttrip_agent.workflow", level="INFO") as logs:
            run_planning_workflow(chengdu_demo_requirement())

        output = "\n".join(logs.output)
        self.assertIn("agent.state.initial", output)
        self.assertIn("agent.state.plan", output)
        self.assertIn("agent.checks.completed", output)
        self.assertIn("agent.run.completed", output)
        self.assertIn("destination=成都", output)


if __name__ == "__main__":
    unittest.main()
