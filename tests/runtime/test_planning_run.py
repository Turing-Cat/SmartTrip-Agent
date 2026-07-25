from __future__ import annotations

import unittest
from unittest.mock import patch
import urllib.error

from backend.agent.demo import chengdu_demo_requirement
from backend.integrations.planning import (
    DeepSeekConfigurationError,
    DeepSeekGenerationError,
)
from backend.integrations.destination_knowledge import (
    DestinationKnowledgeConfigurationError,
)
from backend.runtime.planning_run import (
    PlanningRunConfigurationError,
    PlanningRunOptions,
    PlanningRunProviderError,
    PlanningRunTimeoutError,
    options_for_mode,
    run_planning,
)


class PlanningRunTests(unittest.TestCase):
    def test_runtime_modes_select_complete_adapter_profiles(self) -> None:
        self.assertEqual(
            options_for_mode("demo"),
            PlanningRunOptions(
                planning_provider="demo",
                travel_data_provider="demo",
                web_intelligence_provider="demo",
                knowledge_provider="none",
            ),
        )
        self.assertEqual(
            options_for_mode("real"),
            PlanningRunOptions(
                planning_provider="deepseek",
                travel_data_provider="amap",
                web_intelligence_provider="tavily",
                knowledge_provider="qdrant",
            ),
        )

    def test_run_assembles_adapters_before_invoking_workflow(self) -> None:
        planning_provider = object()
        travel_data_provider = object()
        web_intelligence_provider = object()
        knowledge_retriever = object()
        captured: dict[str, object] = {}
        expected_result = object()

        def workflow_runner(
            requirement,
            provider,
            travel_data_provider,
            web_intelligence_provider,
            knowledge_retriever,
            knowledge_relevance_evaluator,
        ):
            captured.update(
                requirement=requirement,
                provider=provider,
                travel_data_provider=travel_data_provider,
                web_intelligence_provider=web_intelligence_provider,
                knowledge_retriever=knowledge_retriever,
                knowledge_relevance_evaluator=knowledge_relevance_evaluator,
            )
            return expected_result

        with (
            patch(
                "backend.runtime.planning_run.DeepSeekPlanningProvider.from_env",
                return_value=planning_provider,
            ),
            patch(
                "backend.runtime.planning_run.AmapTravelDataProvider.from_env",
                return_value=travel_data_provider,
            ),
            patch(
                "backend.runtime.planning_run.TavilyWebTravelIntelligence.from_env",
                return_value=web_intelligence_provider,
            ),
            patch(
                "backend.runtime.planning_run.QdrantDestinationKnowledgeRetriever.from_env",
                return_value=knowledge_retriever,
            ),
        ):
            result = run_planning(
                chengdu_demo_requirement(),
                options_for_mode("real"),
                workflow_runner=workflow_runner,
            )

        self.assertIs(result, expected_result)
        self.assertIs(captured["provider"], planning_provider)
        self.assertIs(captured["travel_data_provider"], travel_data_provider)
        self.assertIs(captured["web_intelligence_provider"], web_intelligence_provider)
        self.assertIs(captured["knowledge_retriever"], knowledge_retriever)
        self.assertIs(captured["knowledge_relevance_evaluator"], planning_provider)

    def test_configuration_errors_use_runtime_taxonomy(self) -> None:
        with patch(
            "backend.runtime.planning_run.DeepSeekPlanningProvider.from_env",
            side_effect=DeepSeekConfigurationError("missing key"),
        ):
            with self.assertRaises(PlanningRunConfigurationError):
                run_planning(chengdu_demo_requirement(), options_for_mode("real"))

        with patch(
            "backend.runtime.planning_run.QdrantDestinationKnowledgeRetriever.from_env",
            side_effect=DestinationKnowledgeConfigurationError("missing qdrant key"),
        ):
            with (
                patch(
                    "backend.runtime.planning_run.DeepSeekPlanningProvider.from_env",
                    return_value=object(),
                ),
                patch(
                    "backend.runtime.planning_run.AmapTravelDataProvider.from_env",
                    return_value=object(),
                ),
                patch(
                    "backend.runtime.planning_run.TavilyWebTravelIntelligence.from_env",
                    return_value=object(),
                ),
                self.assertRaises(PlanningRunConfigurationError),
            ):
                run_planning(chengdu_demo_requirement(), options_for_mode("real"))

    def test_provider_and_timeout_errors_use_runtime_taxonomy(self) -> None:
        cases = (
            (DeepSeekGenerationError("unavailable"), PlanningRunProviderError),
            (TimeoutError("slow"), PlanningRunTimeoutError),
        )
        for error, expected_type in cases:
            with self.subTest(expected_type=expected_type.__name__):
                def failing_workflow(*_args, **_kwargs):
                    raise error

                with self.assertRaises(expected_type):
                    run_planning(
                        chengdu_demo_requirement(),
                        options_for_mode("demo"),
                        workflow_runner=failing_workflow,
                    )

    def test_wrapped_network_timeout_uses_timeout_taxonomy(self) -> None:
        def failing_workflow(*_args, **_kwargs):
            try:
                raise urllib.error.URLError(TimeoutError("network timed out"))
            except urllib.error.URLError as exc:
                raise DeepSeekGenerationError("request failed") from exc

        with self.assertRaises(PlanningRunTimeoutError):
            run_planning(
                chengdu_demo_requirement(),
                options_for_mode("demo"),
                workflow_runner=failing_workflow,
            )


if __name__ == "__main__":
    unittest.main()
