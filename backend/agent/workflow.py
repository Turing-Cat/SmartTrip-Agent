from __future__ import annotations

import logging
from time import perf_counter
from functools import lru_cache
from dataclasses import asdict, replace
from typing import Any, Literal, Protocol, TypedDict

from langgraph.graph import END, START, StateGraph

from backend.domain.checks.core_checks import (
    blocking_failures,
    check_summary,
    has_blocking_budget_failure,
    has_revisable_blocking_failure,
    manual_adjustment_suggestions,
    run_skeleton_checks,
)
from backend.domain.checks.travel_data_checks import (
    append_travel_data_checks,
    run_route_review,
)
from backend.domain.plan_shaping import constrain_boundary_days, date_plan
from backend.domain.cost_estimation import estimate_costs
from backend.domain.models import (
    CheckResult,
    CostEstimate,
    DestinationKnowledgeResult,
    PlanningContext,
    PlaceReference,
    RouteEvidence,
    RetrievedKnowledgeChunk,
    StructuredTravelPlan,
    TravelDataBundle,
    TravelRequirement,
    WeatherCoverage,
    WebTravelIntelligenceResult,
    WorkflowResult,
)
from backend.domain.preferences import (
    normalize_preference_tags,
    validate_preference_tags,
)
from backend.integrations.planning import DemoPlanningProvider, PlanningProvider
from backend.integrations.route_tool import AmapRouteIntelligenceTool
from backend.integrations.travel_data import AmapTravelDataProvider
from backend.integrations.web_intelligence import DemoWebTravelIntelligence
from backend.domain.requirements import normalize_pace
from backend.runtime.logging import log_json


logger = logging.getLogger(__name__)


class TravelDataProvider(Protocol):
    def collect(
        self,
        requirement: TravelRequirement,
        plan: StructuredTravelPlan,
    ) -> TravelDataBundle:
        """Collect external travel data for downstream plan checks."""


class WebTravelIntelligence(Protocol):
    def collect(self, requirement: TravelRequirement) -> WebTravelIntelligenceResult:
        """Collect source-linked destination research and dated weather evidence."""


class DestinationKnowledgeRetriever(Protocol):
    def retrieve(
        self,
        requirement: TravelRequirement,
        region_key: str,
    ) -> DestinationKnowledgeResult:
        """Retrieve reviewed knowledge after a hard region filter."""


class KnowledgeRelevanceEvaluator(Protocol):
    def evaluate_knowledge_relevance(
        self,
        requirement: TravelRequirement,
        candidates: tuple[RetrievedKnowledgeChunk, ...],
    ) -> tuple[RetrievedKnowledgeChunk, ...]:
        """Keep only candidates relevant to this destination and travel intent."""


class RouteTool(Protocol):
    def route(self, origin: PlaceReference, destination: PlaceReference, mode: str) -> RouteEvidence: ...


class PlanningWorkflowState(TypedDict, total=False):
    requirement: TravelRequirement
    provider: PlanningProvider
    travel_data_provider: TravelDataProvider | None
    web_intelligence_provider: WebTravelIntelligence
    knowledge_retriever: DestinationKnowledgeRetriever | None
    knowledge_relevance_evaluator: KnowledgeRelevanceEvaluator | None
    route_tool: RouteTool | None
    plan: StructuredTravelPlan
    check_plan: StructuredTravelPlan
    weather_coverage: WeatherCoverage | None
    web_intelligence: WebTravelIntelligenceResult
    destination_knowledge_candidates: DestinationKnowledgeResult
    destination_knowledge: DestinationKnowledgeResult
    planning_context: PlanningContext
    checks: tuple[CheckResult, ...]
    travel_data: TravelDataBundle | None
    revision_attempts: int
    result: WorkflowResult


def run_planning_workflow(
    requirement: TravelRequirement,
    provider: PlanningProvider | None = None,
    travel_data_provider: TravelDataProvider | None = None,
    web_intelligence_provider: WebTravelIntelligence | None = None,
    knowledge_retriever: DestinationKnowledgeRetriever | None = None,
    knowledge_relevance_evaluator: KnowledgeRelevanceEvaluator | None = None,
    route_tool: RouteTool | None = None,
) -> WorkflowResult:
    active_provider = provider or DemoPlanningProvider()
    active_web_intelligence = web_intelligence_provider or DemoWebTravelIntelligence()
    active_route_tool = route_tool or (
        AmapRouteIntelligenceTool(travel_data_provider)
        if isinstance(travel_data_provider, AmapTravelDataProvider)
        else None
    )
    started_at = perf_counter()
    logger.info(
        "agent.state.initial destination=%s days=%s travelers=%s budget=%s provider=%s travel_data=%s",
        requirement.destination,
        requirement.days,
        requirement.travelers,
        requirement.budget,
        type(active_provider).__name__,
        type(travel_data_provider).__name__ if travel_data_provider else "none",
    )
    log_json(logger, "agent.state.initial_json", {"requirement": asdict(requirement)})
    graph = build_planning_graph()
    try:
        final_state = graph.invoke(
            {
                "requirement": requirement,
                "provider": active_provider,
                "travel_data_provider": travel_data_provider,
                "web_intelligence_provider": active_web_intelligence,
                "knowledge_retriever": knowledge_retriever,
                "knowledge_relevance_evaluator": (
                    knowledge_relevance_evaluator or active_provider
                ),
                "route_tool": active_route_tool,
            }
        )
    except Exception as exc:
        logger.error(
            "agent.run.failed destination=%s elapsed_ms=%d error_type=%s reason=%s",
            requirement.destination,
            (perf_counter() - started_at) * 1000,
            type(exc).__name__,
            exc,
        )
        raise
    return final_state["result"]


@lru_cache(maxsize=1)
def build_planning_graph() -> Any:
    graph = StateGraph(PlanningWorkflowState)
    nodes = (
        ("normalize_requirement", _normalize_requirement_node),
        ("retrieve_destination_knowledge", _retrieve_destination_knowledge_node),
        ("evaluate_knowledge_relevance", _evaluate_knowledge_relevance_node),
        ("collect_web_intelligence", _collect_web_intelligence_node),
        ("prepare_planning_context", _prepare_planning_context_node),
        ("generate_plan", _generate_plan_node),
        ("collect_travel_data", _collect_travel_data_node),
        ("estimate_costs", _estimate_costs_node),
        ("run_budget_checks", _run_budget_checks_node),
        ("run_travel_data_checks", _run_travel_data_checks_node),
        ("review_routes", _review_routes_node),
        ("revise_plan", _revise_plan_node),
        ("finalize", _finalize_node),
    )
    for name, node in nodes:
        graph.add_node(name, _timed_node(name, node))

    graph.add_edge(START, "normalize_requirement")
    graph.add_edge("normalize_requirement", "collect_web_intelligence")
    graph.add_edge("normalize_requirement", "retrieve_destination_knowledge")
    graph.add_edge("retrieve_destination_knowledge", "evaluate_knowledge_relevance")
    graph.add_edge(
        ["collect_web_intelligence", "evaluate_knowledge_relevance"],
        "prepare_planning_context",
    )
    graph.add_edge("prepare_planning_context", "generate_plan")
    graph.add_edge("generate_plan", "collect_travel_data")
    graph.add_edge("collect_travel_data", "estimate_costs")
    graph.add_edge("estimate_costs", "run_budget_checks")
    graph.add_conditional_edges(
        "run_budget_checks",
        _route_after_budget_checks,
        {
            "revise": "revise_plan",
            "continue": "run_travel_data_checks",
        },
    )
    graph.add_edge("run_travel_data_checks", "review_routes")
    graph.add_conditional_edges(
        "review_routes",
        _route_after_travel_data_checks,
        {
            "revise": "revise_plan",
            "finalize": "finalize",
        },
    )
    graph.add_edge("revise_plan", "collect_travel_data")
    graph.add_edge("finalize", END)
    return graph.compile()


def _timed_node(name: str, node):
    def wrapped(state: PlanningWorkflowState) -> PlanningWorkflowState:
        started_at = perf_counter()
        try:
            return node(state)
        finally:
            logger.info(
                "agent.stage.completed stage=%s elapsed_ms=%d",
                name,
                (perf_counter() - started_at) * 1000,
            )
    return wrapped


def _normalize_requirement_node(
    state: PlanningWorkflowState,
) -> PlanningWorkflowState:
    requirement = _normalize_requirement(state["requirement"], state.get("provider"))
    logger.info(
        "agent.state.requirement destination=%s pace=%s preference_tags=%s",
        requirement.destination,
        requirement.pace,
        ",".join(requirement.preferences) or "none",
    )
    log_json(logger, "agent.state.requirement_json", {"requirement": asdict(requirement)})
    return {"requirement": requirement}


def _generate_plan_node(state: PlanningWorkflowState) -> PlanningWorkflowState:
    provider = state["provider"]
    requirement = state["requirement"]
    logger.info("agent.plan.generation_started destination=%s", requirement.destination)
    check_plan = date_plan(
        requirement,
        provider.create_plan(requirement, state["planning_context"]),
    )
    plan = constrain_boundary_days(requirement, check_plan)
    segment = plan.current_segment
    logger.info(
        "agent.state.plan destination=%s days=%s lodging_area=%s",
        segment.travel_anchor,
        len(segment.days),
        segment.lodging_base,
    )
    log_json(logger, "agent.state.plan_json", {"plan": asdict(plan)})
    return {"plan": plan, "check_plan": check_plan, "revision_attempts": 0}


def _retrieve_destination_knowledge_node(
    state: PlanningWorkflowState,
) -> PlanningWorkflowState:
    retriever = state.get("knowledge_retriever")
    if retriever is None:
        return {
            "destination_knowledge_candidates": _knowledge_without_chunks(
                "not_covered"
            )
        }
    resolve_region = getattr(
        state.get("travel_data_provider"),
        "resolve_destination_region",
        None,
    )
    if not callable(resolve_region):
        raise RuntimeError(
            "Destination knowledge retrieval requires a destination region resolver."
        )
    region_key = resolve_region(state["requirement"].destination)
    result = retriever.retrieve(state["requirement"], region_key)
    logger.info(
        "agent.knowledge.retrieved status=%s region=%s candidates=%s",
        result.status,
        result.region_key,
        len(result.chunks),
    )
    return {"destination_knowledge_candidates": result}


def _evaluate_knowledge_relevance_node(
    state: PlanningWorkflowState,
) -> PlanningWorkflowState:
    candidates = state["destination_knowledge_candidates"]
    if not candidates.chunks:
        return {"destination_knowledge": candidates}
    evaluator = state.get("knowledge_relevance_evaluator")
    evaluate = getattr(evaluator, "evaluate_knowledge_relevance", None)
    if not callable(evaluate):
        return {
            "destination_knowledge": _knowledge_without_chunks(
                "evaluation_failed",
                candidates.region_key,
            )
        }
    try:
        relevant = tuple(evaluate(state["requirement"], candidates.chunks))
    except Exception as exc:
        logger.warning(
            "agent.knowledge.evaluation_failed error_type=%s",
            type(exc).__name__,
        )
        return {
            "destination_knowledge": _knowledge_without_chunks(
                "evaluation_failed",
                candidates.region_key,
            )
        }
    approved = _approved_candidate_chunks(candidates.chunks, relevant)
    result = DestinationKnowledgeResult(
        status="retrieved" if approved else "no_relevant_match",
        region_key=candidates.region_key,
        chunks=approved,
    )
    logger.info(
        "agent.knowledge.evaluated status=%s approved=%s",
        result.status,
        len(result.chunks),
    )
    return {"destination_knowledge": result}


def _knowledge_without_chunks(
    status: Literal["not_covered", "no_relevant_match", "evaluation_failed"],
    region_key: str = "",
) -> DestinationKnowledgeResult:
    return DestinationKnowledgeResult(
        status=status,
        region_key=region_key,
        chunks=(),
    )


def _approved_candidate_chunks(
    candidates: tuple[RetrievedKnowledgeChunk, ...],
    relevant: tuple[RetrievedKnowledgeChunk, ...],
) -> tuple[RetrievedKnowledgeChunk, ...]:
    candidate_by_id = {chunk.id: chunk for chunk in candidates}
    approved_ids = {chunk.id for chunk in relevant}
    return tuple(
        chunk
        for chunk_id, chunk in candidate_by_id.items()
        if chunk_id in approved_ids
    )


def _collect_web_intelligence_node(state: PlanningWorkflowState) -> PlanningWorkflowState:
    intelligence = state["web_intelligence_provider"].collect(state["requirement"])
    coverage = intelligence.weather_coverage
    logger.info(
        "agent.web_intelligence.collected city=%s recommendations=%s forecast_days=%s gaps=%s",
        coverage.city,
        len(intelligence.recommendations),
        len(coverage.forecasts),
        len(intelligence.weather_gaps),
    )
    log_json(logger, "agent.state.weather_json", {"weather": asdict(coverage)})
    return {
        "weather_coverage": coverage,
        "web_intelligence": intelligence,
    }


def _prepare_planning_context_node(
    state: PlanningWorkflowState,
) -> PlanningWorkflowState:
    intelligence = state["web_intelligence"]
    knowledge = state["destination_knowledge"]
    return {
        "planning_context": PlanningContext(
            destination_research=intelligence.recommendations,
            weather_coverage=intelligence.weather_coverage,
            weather_gaps=intelligence.weather_gaps,
            destination_knowledge=knowledge.chunks,
        )
    }


def _run_budget_checks_node(state: PlanningWorkflowState) -> PlanningWorkflowState:
    checks = run_skeleton_checks(state["requirement"], state["check_plan"])
    logger.info("agent.checks.completed stage=core checks=%s", check_summary(checks))
    log_json(
        logger,
        "agent.state.core_checks_json",
        {"checks": [asdict(check) for check in checks]},
    )
    return {"checks": checks}


def _collect_travel_data_node(state: PlanningWorkflowState) -> PlanningWorkflowState:
    travel_data_provider = state.get("travel_data_provider")
    if not travel_data_provider:
        logger.info("agent.travel_data.skipped reason=no_provider")
        coverage = state["planning_context"].weather_coverage
        return {
            "travel_data": TravelDataBundle(
                city=coverage.city,
                adcode=coverage.adcode,
                weather=None,
                activity_pois=(),
                restaurant_pois=(),
                hotel_candidates=(),
                distance_estimates=(),
                weather_forecasts=coverage.forecasts,
                weather_forecast_report_time=coverage.report_time,
            )
        }
    logger.info(
        "agent.travel_data.collection_started provider=%s destination=%s",
        type(travel_data_provider).__name__,
        state["requirement"].destination,
    )
    travel_data = travel_data_provider.collect(
        state["requirement"],
        state["check_plan"],
    )
    coverage = state["planning_context"].weather_coverage
    if coverage.forecasts or coverage.report_time or travel_data.weather is None:
        travel_data = replace(
            travel_data,
            weather=None,
            weather_forecasts=coverage.forecasts,
            weather_forecast_report_time=coverage.report_time,
        )
    logger.info(
        "agent.travel_data.collected city=%s activity_pois=%s restaurant_pois=%s distances=%s",
        travel_data.city,
        len(travel_data.activity_pois),
        len(travel_data.restaurant_pois),
        len(travel_data.distance_estimates),
    )
    return {"travel_data": travel_data}


def _estimate_costs_node(state: PlanningWorkflowState) -> PlanningWorkflowState:
    estimate = estimate_costs(
        state["requirement"],
        state["check_plan"],
        state.get("travel_data"),
    )
    budget_estimate = f"约 {estimate.total_low}-{estimate.total_high} 元"
    return {
        "check_plan": _replace_cost_estimate(state["check_plan"], estimate, budget_estimate),
        "plan": _replace_cost_estimate(state["plan"], estimate, budget_estimate),
    }


def _replace_cost_estimate(
    plan: StructuredTravelPlan,
    estimate: CostEstimate,
    budget_estimate: str,
) -> StructuredTravelPlan:
    return replace(
        plan,
        cost_estimate=estimate,
        budget_estimate=budget_estimate,
    )


def _run_travel_data_checks_node(
    state: PlanningWorkflowState,
) -> PlanningWorkflowState:
    checks = append_travel_data_checks(
        state["checks"],
        state["check_plan"],
        state.get("travel_data"),
    )
    logger.info("agent.checks.completed stage=travel_data checks=%s", check_summary(checks))
    return {"checks": checks}


def _review_routes_node(state: PlanningWorkflowState) -> PlanningWorkflowState:
    route_tool = state.get("route_tool")
    if route_tool is None:
        return {}
    route_check = run_route_review(state["check_plan"], state["requirement"], route_tool)
    checks = state["checks"] + ((route_check,) if route_check else ())
    return {"checks": checks}


def _revise_plan_node(state: PlanningWorkflowState) -> PlanningWorkflowState:
    attempt = state.get("revision_attempts", 0) + 1
    failed_messages = tuple(
        check.message for check in state["checks"] if check.status == "failed"
    )
    logger.warning(
        "agent.plan.revision_started attempt=%s failed_checks=%s",
        attempt,
        ",".join(check.name for check in state["checks"] if check.status == "failed"),
    )
    check_plan = date_plan(
        state["requirement"],
        state["provider"].revise_plan(
            state["requirement"],
            state["check_plan"],
            failed_messages,
            attempt,
            state["planning_context"],
        ),
    )
    return {
        "plan": constrain_boundary_days(state["requirement"], check_plan),
        "check_plan": check_plan,
        "revision_attempts": attempt,
    }


def _finalize_node(state: PlanningWorkflowState) -> PlanningWorkflowState:
    failures = blocking_failures(state["checks"])
    status = "success" if not failures else "planning_failure"
    logger.info(
        "agent.run.completed status=%s revisions=%s blocking_checks=%s",
        status,
        state.get("revision_attempts", 0),
        ",".join(check.name for check in failures) or "none",
    )
    return {
        "result": WorkflowResult(
            requirement=state["requirement"],
            plan=state["plan"],
            check_summary=state["checks"],
            status=status,
            travel_data=state.get("travel_data"),
            revision_attempts=state.get("revision_attempts", 0),
            risky_candidate=bool(failures),
            manual_adjustment_suggestions=manual_adjustment_suggestions(failures),
            web_intelligence=state.get("web_intelligence"),
            destination_knowledge=state.get("destination_knowledge"),
        )
    }


def _route_after_budget_checks(
    state: PlanningWorkflowState,
) -> Literal["revise", "continue"]:
    if (
        state["requirement"].budget > 0
        and has_blocking_budget_failure(state["checks"])
        and state.get("revision_attempts", 0) < 3
    ):
        return "revise"
    return "continue"


def _route_after_travel_data_checks(
    state: PlanningWorkflowState,
) -> Literal["revise", "finalize"]:
    if (
        has_revisable_blocking_failure(state["checks"], state["requirement"])
        and state.get("revision_attempts", 0) < 3
    ):
        return "revise"
    return "finalize"


def _normalize_requirement(
    requirement: TravelRequirement,
    preference_interpreter: object | None = None,
) -> TravelRequirement:
    return TravelRequirement(
        destination=requirement.destination,
        days=requirement.days,
        travelers=requirement.travelers,
        budget=requirement.budget,
        preferences=_interpret_preference_tags(
            requirement.preferences,
            preference_interpreter,
        ),
        pace=normalize_pace(requirement.pace),
        start_date=requirement.start_date,
        original_preferences=requirement.original_preferences or requirement.preferences,
        arrival_window=requirement.arrival_window,
        departure_window=requirement.departure_window,
    )


def _interpret_preference_tags(
    preferences: tuple[str, ...],
    preference_interpreter: object | None,
) -> tuple[str, ...]:
    interpret = getattr(preference_interpreter, "interpret_preferences", None)
    if callable(interpret):
        try:
            return validate_preference_tags(tuple(interpret(preferences)), preferences)
        except Exception:
            pass
    return normalize_preference_tags(preferences)
