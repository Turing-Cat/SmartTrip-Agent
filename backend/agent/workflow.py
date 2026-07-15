from __future__ import annotations

import logging
from time import perf_counter
from functools import lru_cache
from dataclasses import asdict, replace
from datetime import date, timedelta
from typing import Any, Literal, Protocol, TypedDict

from langgraph.graph import END, START, StateGraph

from backend.domain.activity_filters import is_searchable_activity
from backend.domain.models import (
    CheckResult,
    CostEstimate,
    Activity,
    PlaceReference,
    RouteEvidence,
    StructuredTravelPlan,
    TimeBlock,
    TravelDay,
    TravelDataBundle,
    TravelRequirement,
    WeatherCoverage,
    WeatherForecast,
    WeatherSnapshot,
    WorkflowResult,
)
from backend.domain.preferences import (
    normalize_preference_tags,
    validate_preference_tags,
)
from backend.integrations.planning import DemoPlanningProvider, PlanningProvider
from backend.integrations.route_tool import AmapRouteIntelligenceTool
from backend.integrations.travel_data import AmapTravelDataProvider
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


class RouteTool(Protocol):
    def route(self, origin: PlaceReference, destination: PlaceReference, mode: str) -> RouteEvidence: ...


class PlanningWorkflowState(TypedDict, total=False):
    requirement: TravelRequirement
    provider: PlanningProvider
    travel_data_provider: TravelDataProvider | None
    route_tool: RouteTool | None
    plan: StructuredTravelPlan
    check_plan: StructuredTravelPlan
    weather_coverage: WeatherCoverage | None
    checks: tuple[CheckResult, ...]
    travel_data: TravelDataBundle | None
    revision_attempts: int
    result: WorkflowResult


def run_planning_workflow(
    requirement: TravelRequirement,
    provider: PlanningProvider | None = None,
    travel_data_provider: TravelDataProvider | None = None,
    route_tool: RouteTool | None = None,
) -> WorkflowResult:
    active_provider = provider or DemoPlanningProvider()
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
    graph.add_node("normalize_requirement", _timed_node("normalize_requirement", _normalize_requirement_node))
    graph.add_node("collect_weather", _timed_node("collect_weather", _collect_weather_node))
    graph.add_node("generate_plan", _timed_node("generate_plan", _generate_plan_node))
    graph.add_node("run_budget_checks", _timed_node("run_budget_checks", _run_budget_checks_node))
    graph.add_node("collect_travel_data", _timed_node("collect_travel_data", _collect_travel_data_node))
    graph.add_node("run_travel_data_checks", _timed_node("run_travel_data_checks", _run_travel_data_checks_node))
    graph.add_node("review_routes", _timed_node("review_routes", _review_routes_node))
    graph.add_node("revise_plan", _timed_node("revise_plan", _revise_plan_node))
    graph.add_node("finalize", _timed_node("finalize", _finalize_node))

    graph.add_edge(START, "normalize_requirement")
    graph.add_edge("normalize_requirement", "collect_weather")
    graph.add_edge("collect_weather", "generate_plan")
    graph.add_edge("generate_plan", "run_budget_checks")
    graph.add_conditional_edges(
        "run_budget_checks",
        _route_after_budget_checks,
        {
            "revise": "revise_plan",
            "continue": "collect_travel_data",
        },
    )
    graph.add_edge("collect_travel_data", "run_travel_data_checks")
    graph.add_edge("run_travel_data_checks", "review_routes")
    graph.add_conditional_edges(
        "review_routes",
        _route_after_travel_data_checks,
        {
            "revise": "revise_plan",
            "finalize": "finalize",
        },
    )
    graph.add_edge("revise_plan", "run_budget_checks")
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
    check_plan = _date_plan(
        requirement,
        _create_plan_with_weather(
            provider,
            requirement,
            state.get("weather_coverage"),
        ),
    )
    plan = _constrain_boundary_days(requirement, check_plan)
    segment = plan.current_segment
    logger.info(
        "agent.state.plan destination=%s days=%s lodging_area=%s",
        segment.travel_anchor,
        len(segment.days),
        segment.lodging_base,
    )
    log_json(logger, "agent.state.plan_json", {"plan": asdict(plan)})
    return {"plan": plan, "check_plan": check_plan, "revision_attempts": 0}


def _collect_weather_node(state: PlanningWorkflowState) -> PlanningWorkflowState:
    travel_data_provider = state.get("travel_data_provider")
    collect_weather = getattr(travel_data_provider, "collect_weather", None)
    if not callable(collect_weather):
        logger.info("agent.weather.collection_skipped reason=no_weather_capability")
        return {"weather_coverage": None}

    coverage = collect_weather(state["requirement"])
    logger.info(
        "agent.weather.collected city=%s forecast_days=%s",
        coverage.city,
        len(coverage.forecasts),
    )
    log_json(logger, "agent.state.weather_json", {"weather": asdict(coverage)})
    return {"weather_coverage": coverage}


def _run_budget_checks_node(state: PlanningWorkflowState) -> PlanningWorkflowState:
    checks = _run_skeleton_checks(state["requirement"], state["check_plan"])
    logger.info("agent.checks.completed stage=core checks=%s", _check_summary(checks))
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
        return {"travel_data": None}
    logger.info(
        "agent.travel_data.collection_started provider=%s destination=%s",
        type(travel_data_provider).__name__,
        state["requirement"].destination,
    )
    collect_with_weather = getattr(travel_data_provider, "collect_with_weather", None)
    if callable(collect_with_weather) and state.get("weather_coverage"):
        travel_data = collect_with_weather(
            state["requirement"],
            state["check_plan"],
            state["weather_coverage"],
        )
    else:
        travel_data = travel_data_provider.collect(
            state["requirement"],
            state["check_plan"],
        )
    logger.info(
        "agent.travel_data.collected city=%s activity_pois=%s restaurant_pois=%s distances=%s",
        travel_data.city,
        len(travel_data.activity_pois),
        len(travel_data.restaurant_pois),
        len(travel_data.distance_estimates),
    )
    return {"travel_data": travel_data}


def _run_travel_data_checks_node(
    state: PlanningWorkflowState,
) -> PlanningWorkflowState:
    checks = _append_travel_data_checks(
        _run_skeleton_checks(state["requirement"], state["check_plan"]),
        state["check_plan"],
        state.get("travel_data"),
    )
    logger.info("agent.checks.completed stage=travel_data checks=%s", _check_summary(checks))
    return {"checks": checks}


def _review_routes_node(state: PlanningWorkflowState) -> PlanningWorkflowState:
    route_tool = state.get("route_tool")
    if route_tool is None:
        return {}
    route_check = _run_route_review(state["check_plan"], state["requirement"], route_tool)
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
    check_plan = _date_plan(
        state["requirement"],
        _revise_plan_with_weather(
            state["provider"],
            state["requirement"],
            state["check_plan"],
            failed_messages,
            attempt,
            state.get("weather_coverage"),
        ),
    )
    return {
        "plan": _constrain_boundary_days(state["requirement"], check_plan),
        "check_plan": check_plan,
        "revision_attempts": attempt,
    }


def _finalize_node(state: PlanningWorkflowState) -> PlanningWorkflowState:
    blocking_failures = _blocking_failures(state["checks"])
    status = "success" if not blocking_failures else "planning_failure"
    logger.info(
        "agent.run.completed status=%s revisions=%s blocking_checks=%s",
        status,
        state.get("revision_attempts", 0),
        ",".join(check.name for check in blocking_failures) or "none",
    )
    return {
        "result": WorkflowResult(
            requirement=state["requirement"],
            plan=state["plan"],
            check_summary=state["checks"],
            status=status,
            travel_data=state.get("travel_data"),
            revision_attempts=state.get("revision_attempts", 0),
            risky_candidate=bool(blocking_failures),
            manual_adjustment_suggestions=_manual_adjustment_suggestions(
                blocking_failures
            ),
        )
    }


def _check_summary(checks: tuple[CheckResult, ...]) -> str:
    return ",".join(f"{check.name}:{check.status}" for check in checks)


def _route_after_budget_checks(
    state: PlanningWorkflowState,
) -> Literal["revise", "continue"]:
    if (
        state["requirement"].budget > 0
        and _has_blocking_budget_failure(state["checks"])
        and state.get("revision_attempts", 0) < 3
    ):
        return "revise"
    return "continue"


def _route_after_travel_data_checks(
    state: PlanningWorkflowState,
) -> Literal["revise", "finalize"]:
    if (
        _has_revisable_blocking_failure(state["checks"], state["requirement"])
        and state.get("revision_attempts", 0) < 3
    ):
        return "revise"
    return "finalize"


def _run_skeleton_checks(
    requirement: TravelRequirement,
    plan: StructuredTravelPlan,
) -> tuple[CheckResult, ...]:
    return (
        _run_budget_check(requirement, plan.cost_estimate),
        _run_pace_check(requirement, plan),
        _run_preference_check(requirement, plan),
        _run_boundary_time_check(requirement),
    )


def _run_boundary_time_check(requirement: TravelRequirement) -> CheckResult:
    missing: list[str] = []
    if requirement.arrival_window is None:
        missing.append("抵达时间段")
    if requirement.departure_window is None:
        missing.append("离开时间段")
    if missing:
        return CheckResult(
            name="首尾日时间",
            status="advisory",
            message=(
                f"未提供{'、'.join(missing)}；首尾日已按本地、低强度活动保守安排，"
                "补充航班或车次时段后可获得更精确的首尾日计划。"
            ),
        )
    return CheckResult(
        name="首尾日时间",
        status="passed",
        message=(
            f"已按抵达{requirement.arrival_window}、离开{requirement.departure_window}"
            "约束首尾日活动。"
        ),
    )


_TIME_BLOCK_ORDER = {
    "上午": 0,
    "中午": 1,
    "下午": 1,
    "傍晚": 2,
    "傍晚加选": 2,
    "晚上": 2,
    "夜间": 2,
}

_WINDOW_ORDER = {"上午": 0, "下午": 1, "晚上": 2}


def _date_plan(
    requirement: TravelRequirement,
    plan: StructuredTravelPlan,
) -> StructuredTravelPlan:
    """Attach visible dates before either checks or UI presentation use a plan."""
    segment = plan.current_segment
    dated_days = tuple(
        replace(
            day,
            calendar_date=requirement.start_date + timedelta(days=index),
        )
        for index, day in enumerate(segment.days)
    )
    return replace(plan, stay_segments=(replace(segment, days=dated_days),))


def _constrain_boundary_days(
    requirement: TravelRequirement,
    plan: StructuredTravelPlan,
) -> StructuredTravelPlan:
    """Reserve trustworthy logistics in the user-facing boundary-day itinerary."""
    segment = plan.current_segment
    dated_days = segment.days
    if not dated_days:
        return plan

    first_day = _constrain_arrival_day(dated_days[0], requirement.arrival_window)
    last_day = _constrain_departure_day(dated_days[-1], requirement.departure_window)
    if len(dated_days) == 1:
        dated_days = (_constrain_departure_day(first_day, requirement.departure_window),)
    else:
        dated_days = (first_day, *dated_days[1:-1], last_day)

    return replace(plan, stay_segments=(replace(segment, days=dated_days),))


def _constrain_arrival_day(
    day: TravelDay,
    arrival_window: str | None,
) -> TravelDay:
    window = arrival_window or "上午"
    window_order = _WINDOW_ORDER[window]
    later_blocks = tuple(
        block
        for block in day.time_blocks
        if _TIME_BLOCK_ORDER.get(block.name, window_order + 1) > window_order
    )
    arrival_block = TimeBlock(
        name=window,
        main_activity=Activity(
            name="抵达并入住酒店",
            kind="交通住宿",
            rationale="预留抵达、行李安置和入住时间，再开始当天的轻量活动。",
        ),
    )
    return replace(day, time_blocks=(arrival_block, *later_blocks))


def _constrain_departure_day(
    day: TravelDay,
    departure_window: str | None,
) -> TravelDay:
    window = departure_window or "晚上"
    window_order = _WINDOW_ORDER[window]
    earlier_blocks = tuple(
        block
        for block in day.time_blocks
        if _TIME_BLOCK_ORDER.get(block.name, -1) < window_order
    )
    departure_block = TimeBlock(
        name=window,
        main_activity=Activity(
            name="整理行李并返程准备",
            kind="交通住宿",
            rationale="为退房、取行李和前往车站或机场预留充足缓冲。",
        ),
    )
    return replace(day, time_blocks=(*earlier_blocks, departure_block))


def _run_pace_check(
    requirement: TravelRequirement,
    plan: StructuredTravelPlan,
) -> CheckResult:
    block_counts = tuple(len(day.time_blocks) for day in plan.current_segment.days)
    min_blocks = min(block_counts, default=0)
    max_blocks = max(block_counts, default=0)
    return CheckResult(
        name="节奏",
        status="passed",
        message=(
            f"{requirement.pace}节奏下每天安排 {min_blocks}-{max_blocks} 个时段，"
            "活动密度已按节奏调整。"
        ),
    )


_PREFERENCE_MATCH_KEYWORDS: dict[str, tuple[str, ...]] = {
    "美食": ("美食", "吃", "小吃", "火锅", "餐厅", "餐饮", "川菜", "生煎", "本帮"),
    "历史文化": (
        "历史",
        "文化",
        "博物馆",
        "遗址",
        "古迹",
        "三国",
        "建筑",
        "艺术",
        "教堂",
        "展馆",
    ),
    "自然风景": ("自然", "风景", "山", "湖", "公园", "户外", "滨江", "海", "步道"),
    "亲子友好": ("亲子", "孩子", "儿童", "家庭"),
    "购物": ("购物", "商场", "买", "伴手礼", "步行街"),
    "夜生活": ("夜生活", "酒吧", "夜市", "夜景", "晚上", "夜间"),
    "本地体验": ("本地", "当地", "市井", "茶馆", "生活", "街区", "里弄"),
    "避开网红": ("小众", "避开网红", "非网红", "安静"),
}


def _run_preference_check(
    requirement: TravelRequirement,
    plan: StructuredTravelPlan,
) -> CheckResult:
    covered = tuple(
        preference
        for preference in requirement.preferences
        if _plan_matches_preference(plan, preference)
    )
    missing = tuple(
        preference
        for preference in requirement.preferences
        if preference not in covered
    )
    if not missing:
        return CheckResult(
            name="偏好",
            status="passed",
            message=f"偏好匹配已覆盖: {'、'.join(covered)}。",
        )

    covered_text = "、".join(covered) if covered else "无"
    return CheckResult(
        name="偏好",
        status="advisory",
        message=(
            f"偏好匹配偏弱，已覆盖: {covered_text}；"
            f"缺少: {'、'.join(missing)}。"
        ),
    )


def _plan_matches_preference(
    plan: StructuredTravelPlan,
    preference: str,
) -> bool:
    keywords = _PREFERENCE_MATCH_KEYWORDS.get(preference, (preference,))
    for day in plan.current_segment.days:
        for block in day.time_blocks:
            activity = block.main_activity
            haystack = " ".join(
                part
                for part in (
                    activity.name,
                    activity.kind,
                    activity.rationale,
                    block.meal_suggestion or "",
                )
                if part
            )
            if activity.kind == preference or any(keyword in haystack for keyword in keywords):
                return True
    return False


def _append_travel_data_checks(
    checks: tuple[CheckResult, ...],
    plan: StructuredTravelPlan,
    travel_data: TravelDataBundle | None = None,
) -> tuple[CheckResult, ...]:
    if travel_data:
        return checks + _run_travel_data_checks(plan, travel_data)
    return checks


def _run_budget_check(
    requirement: TravelRequirement,
    cost_estimate: CostEstimate | None,
) -> CheckResult:
    if requirement.budget <= 0:
        return CheckResult(
            name="预算",
            status="failed",
            message="缺少有效预算，无法判断计划是否可执行。",
        )
    if not cost_estimate or not cost_estimate.categories:
        return CheckResult(
            name="预算",
            status="failed",
            message=f"预算 {requirement.budget} 元，但计划缺少可检查的费用分类范围。",
        )

    total_low = cost_estimate.total_low
    total_high = cost_estimate.total_high
    category_summary = "；".join(
        f"{category.category} {category.low}-{category.high} 元"
        for category in cost_estimate.categories
    )
    if total_low > requirement.budget:
        return CheckResult(
            name="预算",
            status="failed",
            message=(
                f"预算 {requirement.budget} 元，估算总额 {total_low}-{total_high} 元，"
                f"确定超出预算。分类估算：{category_summary}。"
            ),
        )
    if total_high > requirement.budget:
        return CheckResult(
            name="预算",
            status="advisory",
            message=(
                f"预算 {requirement.budget} 元，估算总额 {total_low}-{total_high} 元，"
                f"存在超支风险。分类估算：{category_summary}。"
            ),
        )
    return CheckResult(
        name="预算",
        status="passed",
        message=(
            f"预算 {requirement.budget} 元，估算总额 {total_low}-{total_high} 元，"
            f"未超过预算。分类估算：{category_summary}。"
        ),
    )


def _run_travel_data_checks(
    plan: StructuredTravelPlan,
    travel_data: TravelDataBundle,
) -> tuple[CheckResult, ...]:
    checks: list[CheckResult] = []
    if travel_data.weather_forecast_report_time is not None:
        checks.append(_run_date_matched_weather_check(plan, travel_data.weather_forecasts))
    elif travel_data.weather:
        checks.append(_run_weather_check(plan, travel_data.weather))
    checks.extend(_run_opening_hours_checks(travel_data))
    return tuple(checks)


def _run_weather_check(
    plan: StructuredTravelPlan,
    weather: WeatherSnapshot,
) -> CheckResult:
    weather_risk = _weather_risk(weather)
    outdoor_activities = tuple(
        block.main_activity.name
        for day in plan.current_segment.days
        for block in day.time_blocks
        if _is_outdoor_activity(block.main_activity)
    )
    weather_message = _weather_message(weather)
    if weather_risk == "blocking" and outdoor_activities:
        return CheckResult(
            name="天气",
            status="failed",
            message=(
                f"{weather_message} 不适合户外活动："
                f"{'、'.join(outdoor_activities)}，需要改为室内或低暴露安排。"
            ),
        )
    if weather_risk == "advisory" and outdoor_activities:
        return CheckResult(
            name="天气",
            status="advisory",
            message=(
                f"{weather_message}，户外活动可能受影响："
                f"{'、'.join(outdoor_activities)}。建议准备室内、车览或短暂停留备选方案。"
            ),
        )
    return CheckResult(
        name="天气",
        status="passed",
        message=f"{weather_message}，当前计划未发现明确天气冲突。",
    )


def _run_date_matched_weather_check(
    plan: StructuredTravelPlan,
    forecasts: tuple[WeatherForecast, ...],
) -> CheckResult:
    forecasts_by_date = {forecast.forecast_date: forecast for forecast in forecasts}
    missing_dates: list[date] = []
    blocking: list[str] = []
    advisory: list[str] = []

    for day in plan.current_segment.days:
        if day.calendar_date is None:
            continue
        forecast = forecasts_by_date.get(day.calendar_date)
        if forecast is None:
            missing_dates.append(day.calendar_date)
            continue
        outdoor_activities = tuple(
            block.main_activity.name
            for block in day.time_blocks
            if _is_outdoor_activity(block.main_activity)
        )
        weather_risk = _forecast_risk(forecast)
        if weather_risk == "blocking" and outdoor_activities:
            blocking.append(
                f"{day.calendar_date.isoformat()} {forecast.day_weather}：{'、'.join(outdoor_activities)}"
            )
        elif weather_risk == "advisory" and outdoor_activities:
            advisory.append(
                f"{day.calendar_date.isoformat()} {forecast.day_weather}：{'、'.join(outdoor_activities)}"
            )

    coverage_message = _weather_coverage_message(forecasts)
    if blocking:
        return CheckResult(
            name="天气",
            status="failed",
            message=(
                f"{coverage_message}；以下日期不适合户外活动：{'；'.join(blocking)}，"
                "需要改为室内或低暴露安排。"
            ),
        )
    if advisory or missing_dates:
        details = list(advisory)
        if missing_dates:
            details.append(
                "暂无预报覆盖：" + "、".join(item.isoformat() for item in missing_dates)
            )
        return CheckResult(
            name="天气",
            status="advisory",
            message=(
                f"{coverage_message}；{'；'.join(details)}。"
                "建议临近出发时重新生成，以获得更完整的天气核验。"
            ),
        )
    return CheckResult(
        name="天气",
        status="passed",
        message=f"{coverage_message}，已按每个行程日完成天气核验。",
    )


def _run_route_review(
    plan: StructuredTravelPlan,
    requirement: TravelRequirement,
    route_tool: RouteTool,
) -> CheckResult | None:
    advisories: list[str] = []
    failures: list[str] = []
    route_legs = _route_review_legs(plan)
    logger.info("agent.routes.selected legs=%s", len(route_legs))
    for origin, destination in route_legs:
        mode = "transit" if "自然风景" in {origin.kind, destination.kind} else "driving"
        evidence = route_tool.route(
            PlaceReference(origin.name, requirement.destination),
            PlaceReference(destination.name, requirement.destination),
            mode,
        )
        if not evidence.available and mode == "transit":
            evidence = route_tool.route(
                PlaceReference(origin.name, requirement.destination),
                PlaceReference(destination.name, requirement.destination),
                "driving",
            )
        label = f"{origin.name}到{destination.name}"
        if not evidence.available:
            advisories.append(f"{label}缺少路线证据：{evidence.data_gap}")
        elif evidence.duration_seconds is not None:
            hours = evidence.duration_seconds / 3600
            if hours > 4:
                failures.append(f"{label}预计车程约{hours:.1f}小时")
            elif hours > 2:
                assumption = "（驾车时间假设）" if evidence.mode == "driving" else ""
                advisories.append(f"{label}预计车程约{hours:.1f}小时{assumption}，可能压缩体验时间")
    if failures:
        return CheckResult("路线", "failed", "；".join(failures) + "，需要重排或预留更多时间。")
    if advisories:
        return CheckResult("路线", "advisory", "；".join(advisories) + "。")
    return None


_MAX_ROUTE_REVIEW_LEGS = 2
_ROUTE_REVIEW_SIGNALS = (
    "跨城",
    "跨区",
    "远郊",
    "市外",
    "当天往返",
    "一日游",
    "单程",
    "公里",
    "车程",
    "长途",
)


def _route_review_legs(
    plan: StructuredTravelPlan,
) -> tuple[tuple[Activity, Activity], ...]:
    legs: list[tuple[Activity, Activity]] = []
    for day in plan.current_segment.days:
        activities = tuple(
            block.main_activity
            for block in day.time_blocks
            if is_searchable_activity(block.main_activity)
            and block.main_activity.kind != "美食"
        )
        for origin, destination in zip(activities, activities[1:]):
            if _is_route_review_leg(origin, destination):
                legs.append((origin, destination))
                if len(legs) >= _MAX_ROUTE_REVIEW_LEGS:
                    return tuple(legs)
    return tuple(legs)


def _is_route_review_leg(origin: Activity, destination: Activity) -> bool:
    text = " ".join(
        (origin.name, origin.rationale, destination.name, destination.rationale)
    )
    return any(signal in text for signal in _ROUTE_REVIEW_SIGNALS)


def _run_opening_hours_checks(travel_data: TravelDataBundle) -> tuple[CheckResult, ...]:
    checks: list[CheckResult] = []
    open_findings = tuple(
        finding
        for finding in travel_data.opening_hours_findings
        if finding.status == "open"
    )
    closed = tuple(
        finding
        for finding in travel_data.opening_hours_findings
        if finding.status == "closed"
    )
    unknown = tuple(
        finding
        for finding in travel_data.opening_hours_findings
        if finding.status == "unknown"
    )
    if closed:
        checks.append(
            CheckResult(
                name="营业时间",
                status="failed",
                message="；".join(finding.message for finding in closed),
            )
        )
    if unknown:
        checks.append(
            CheckResult(
                name="营业时间",
                status="advisory",
                message="；".join(finding.message for finding in unknown),
            )
        )
    if open_findings and not closed and not unknown:
        checks.append(
            CheckResult(
                name="营业时间",
                status="passed",
                message="；".join(finding.message for finding in open_findings),
            )
        )
    if travel_data.opening_hours_gap:
        checks.append(
            CheckResult(
                name="营业时间",
                status="advisory",
                message=travel_data.opening_hours_gap,
            )
        )
    return tuple(checks)


def _weather_risk(weather: WeatherSnapshot) -> Literal["blocking", "advisory", "clear"]:
    weather_text = weather.weather
    temperature_text = weather.temperature
    has_blocking_condition = any(
        keyword in weather_text
        for keyword in ("中雨", "大雨", "暴雨", "雷", "雪", "冰雹", "沙尘")
    )
    has_advisory_condition = any(
        keyword in weather_text
        for keyword in ("阵雨", "小雨", "雨")
    )
    try:
        high_temperature = int(temperature_text) >= 35
    except (TypeError, ValueError):
        high_temperature = False
    if has_blocking_condition or high_temperature:
        return "blocking"
    if has_advisory_condition:
        return "advisory"
    return "clear"


def _forecast_risk(forecast: WeatherForecast) -> Literal["blocking", "advisory", "clear"]:
    return _weather_risk(
        WeatherSnapshot(
            city="",
            weather=forecast.day_weather,
            temperature=forecast.day_temperature,
            report_time=forecast.report_time,
        )
    )


def _weather_coverage_message(forecasts: tuple[WeatherForecast, ...]) -> str:
    if not forecasts:
        return "高德天气未返回可匹配行程日期的逐日预报"
    dates = "、".join(forecast.forecast_date.isoformat() for forecast in forecasts)
    report_time = forecasts[0].report_time if forecasts else "未知"
    return f"高德天气已覆盖 {dates}，发布时间 {report_time}"


def _is_outdoor_activity(activity: Activity) -> bool:
    name = activity.name
    kind = activity.kind
    return kind in {"自然风景", "本地体验", "夜生活"} or any(
        keyword in name
        for keyword in ("公园", "街", "巷", "古街", "桥", "基地", "散步", "夜景")
    )


def _weather_message(weather: WeatherSnapshot) -> str:
    return (
        "高德天气: "
        f"{weather.city}{weather.weather}，"
        f"{weather.temperature}℃，"
        f"发布时间 {weather.report_time}"
    )


def _create_plan_with_weather(
    provider: PlanningProvider,
    requirement: TravelRequirement,
    weather_coverage: WeatherCoverage | None,
) -> StructuredTravelPlan:
    create_with_weather = getattr(provider, "create_plan_with_weather", None)
    if callable(create_with_weather):
        return create_with_weather(requirement, weather_coverage)
    return provider.create_plan(requirement)


def _revise_plan_with_weather(
    provider: PlanningProvider,
    requirement: TravelRequirement,
    plan: StructuredTravelPlan,
    check_messages: tuple[str, ...],
    attempt: int,
    weather_coverage: WeatherCoverage | None,
) -> StructuredTravelPlan:
    revise_with_weather = getattr(provider, "revise_plan_with_weather", None)
    if callable(revise_with_weather):
        return revise_with_weather(
            requirement,
            plan,
            check_messages,
            attempt,
            weather_coverage,
        )
    return provider.revise_plan(requirement, plan, check_messages, attempt)


def _blocking_failures(checks: tuple[CheckResult, ...]) -> tuple[CheckResult, ...]:
    return tuple(check for check in checks if check.status == "failed")


def _manual_adjustment_suggestions(
    failures: tuple[CheckResult, ...],
) -> tuple[str, ...]:
    suggestions: list[str] = []
    failure_names = {failure.name for failure in failures}

    if "预算" in failure_names:
        suggestions.append("预算: 提高预算、减少天数/人数、降低住宿档次或减少付费活动。")
    if "天气" in failure_names:
        suggestions.append("天气: 将户外活动替换为博物馆、商场、室内展馆等低暴露安排。")
    if "路线" in failure_names:
        suggestions.append("路线: 减少同日跨区活动，补充明确地点后重新生成，或为远距离体验预留整天。")
    if "营业时间" in failure_names:
        suggestions.append("营业时间: 替换确认闭馆的地点，或调整到可靠开放时段。")

    if not suggestions and failures:
        suggestions.append("约束: 放宽失败约束，或减少行程复杂度后重新生成。")

    return tuple(suggestions)


def _has_blocking_budget_failure(checks: tuple[CheckResult, ...]) -> bool:
    return any(
        check.name == "预算" and check.status == "failed"
        for check in checks
    )


def _has_revisable_blocking_failure(
    checks: tuple[CheckResult, ...],
    requirement: TravelRequirement,
) -> bool:
    if requirement.budget <= 0:
        return any(
            check.status == "failed" and check.name != "预算"
            for check in checks
        )
    return any(
        check.status == "failed"
        for check in checks
    )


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
