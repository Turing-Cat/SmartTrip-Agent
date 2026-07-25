import unittest

from backend.agent.demo import shanghai_demo_requirement
from backend.agent.workflow import build_planning_graph, run_planning_workflow


class LangGraphWorkflowTests(unittest.TestCase):
    def test_planning_graph_exposes_named_workflow_states(self):
        graph = build_planning_graph()
        graph_nodes = set(graph.get_graph().nodes)

        self.assertIn("normalize_requirement", graph_nodes)
        self.assertIn("retrieve_destination_knowledge", graph_nodes)
        self.assertIn("evaluate_knowledge_relevance", graph_nodes)
        self.assertIn("prepare_planning_context", graph_nodes)
        self.assertIn("generate_plan", graph_nodes)
        self.assertIn("run_budget_checks", graph_nodes)
        self.assertIn("collect_travel_data", graph_nodes)
        self.assertIn("run_travel_data_checks", graph_nodes)
        self.assertIn("review_routes", graph_nodes)
        self.assertIn("revise_plan", graph_nodes)
        self.assertIn("finalize", graph_nodes)

    def test_langgraph_workflow_preserves_public_result_behavior(self):
        result = run_planning_workflow(shanghai_demo_requirement())

        self.assertEqual(result.status, "success")
        self.assertEqual(result.plan.current_segment.travel_anchor, "上海")
        self.assertEqual(result.revision_attempts, 0)


if __name__ == "__main__":
    unittest.main()
