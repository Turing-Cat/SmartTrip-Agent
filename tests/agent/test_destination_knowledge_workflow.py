from datetime import date
import unittest

from backend.agent.workflow import run_planning_workflow
from backend.domain.models import (
    RetrievedKnowledgeChunk,
    TravelDataBundle,
    TravelRequirement,
)
from backend.integrations.planning import DemoPlanningProvider


class DestinationKnowledgeWorkflowTests(unittest.TestCase):
    def test_region_filtered_and_llm_approved_knowledge_reaches_planning_context(self) -> None:
        retriever = _Retriever()
        evaluator = _Evaluator()
        planner = _CapturingPlanner()

        result = run_planning_workflow(
            _requirement(),
            provider=planner,
            travel_data_provider=_Geography(),
            knowledge_retriever=retriever,
            knowledge_relevance_evaluator=evaluator,
        )

        self.assertEqual(retriever.region_keys, ["四川"])
        self.assertEqual(evaluator.calls, 1)
        self.assertEqual(
            tuple(chunk.id for chunk in planner.context.destination_knowledge),
            ("sichuan:chengdu",),
        )
        self.assertEqual(result.destination_knowledge.status, "retrieved")

    def test_no_region_coverage_skips_llm_evaluation_and_continues(self) -> None:
        evaluator = _Evaluator()
        planner = _CapturingPlanner()

        run_planning_workflow(
            _requirement(),
            provider=planner,
            travel_data_provider=_Geography(),
            knowledge_retriever=_EmptyRetriever(),
            knowledge_relevance_evaluator=evaluator,
        )

        self.assertEqual(evaluator.calls, 0)
        self.assertEqual(planner.context.destination_knowledge, ())


class _Retriever:
    def __init__(self) -> None:
        self.region_keys: list[str] = []

    def retrieve(self, requirement, region_key):
        from backend.domain.models import DestinationKnowledgeResult

        self.region_keys.append(region_key)
        return DestinationKnowledgeResult(
            status="retrieved",
            region_key=region_key,
            chunks=(
                RetrievedKnowledgeChunk(
                    id="sichuan:chengdu",
                    title="成都街巷",
                    content="适合城市文化观察。",
                    source_path="data/knowledge/四川.md",
                    region="四川省",
                    region_key="四川",
                    score=0.8,
                ),
            ),
        )


class _Evaluator:
    def __init__(self) -> None:
        self.calls = 0

    def evaluate_knowledge_relevance(self, requirement, candidates):
        self.calls += 1
        return candidates


class _EmptyRetriever:
    def retrieve(self, requirement, region_key):
        from backend.domain.models import DestinationKnowledgeResult

        return DestinationKnowledgeResult(
            status="not_covered",
            region_key=region_key,
            chunks=(),
        )


class _CapturingPlanner(DemoPlanningProvider):
    def __init__(self) -> None:
        self.context = None

    def create_plan(self, requirement, context):
        self.context = context
        return super().create_plan(requirement, context)


class _Geography:
    def resolve_destination_region(self, destination):
        return "四川"

    def collect(self, requirement, plan):
        return TravelDataBundle(
            city="成都",
            adcode="510100",
            weather=None,
            activity_pois=(),
            restaurant_pois=(),
            hotel_candidates=(),
            distance_estimates=(),
        )


def _requirement() -> TravelRequirement:
    return TravelRequirement(
        "成都",
        2,
        2,
        5000,
        ("历史文化",),
        "轻松",
        date(2026, 8, 1),
    )


if __name__ == "__main__":
    unittest.main()
