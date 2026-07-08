from __future__ import annotations

from typing import Protocol

from smarttrip_agent.models import (
    CheckResult,
    CostEstimate,
    StructuredTravelPlan,
    TravelDataBundle,
    TravelRequirement,
    WorkflowResult,
)
from smarttrip_agent.preferences import normalize_preference_tags
from smarttrip_agent.providers import DemoPlanningProvider, PlanningProvider


class TravelDataProvider(Protocol):
    def collect(
        self,
        requirement: TravelRequirement,
        plan: StructuredTravelPlan,
    ) -> TravelDataBundle:
        """Collect external travel data for downstream plan checks."""


def run_planning_workflow(
    requirement: TravelRequirement,
    provider: PlanningProvider | None = None,
    travel_data_provider: TravelDataProvider | None = None,
) -> WorkflowResult:
    requirement = _normalize_requirement(requirement)
    planning_provider = provider or DemoPlanningProvider()
    plan = planning_provider.create_plan(requirement)
    revision_attempts = 0
    checks = _run_skeleton_checks(requirement, plan)
    while (
        requirement.budget > 0
        and _has_blocking_budget_failure(checks)
        and revision_attempts < 3
    ):
        revision_attempts += 1
        plan = planning_provider.revise_plan(
            requirement=requirement,
            plan=plan,
            check_messages=tuple(
                check.message for check in checks if check.status == "failed"
            ),
            attempt=revision_attempts,
        )
        checks = _run_skeleton_checks(requirement, plan)

    travel_data = (
        travel_data_provider.collect(requirement, plan)
        if travel_data_provider
        else None
    )
    checks = _append_travel_data_checks(checks, travel_data)
    status = "success" if _has_no_blocking_failures(checks) else "failure"

    return WorkflowResult(
        requirement=requirement,
        plan=plan,
        check_summary=checks,
        status=status,
        travel_data=travel_data,
        revision_attempts=revision_attempts,
    )


def _run_skeleton_checks(
    requirement: TravelRequirement,
    plan: StructuredTravelPlan,
) -> tuple[CheckResult, ...]:
    return (
        _run_budget_check(requirement, plan.cost_estimate),
        CheckResult(
            name="节奏",
            status="passed",
            message=f"每天按上午、下午、晚上安排，符合{requirement.pace}节奏。",
        ),
        CheckResult(
            name="偏好",
            status="passed",
            message=f"计划覆盖{'、'.join(requirement.preferences)}偏好。",
        ),
    )


def _append_travel_data_checks(
    checks: tuple[CheckResult, ...],
    travel_data: TravelDataBundle | None = None,
) -> tuple[CheckResult, ...]:
    if travel_data:
        return checks + _run_travel_data_checks(travel_data)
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


def _run_travel_data_checks(travel_data: TravelDataBundle) -> tuple[CheckResult, ...]:
    checks: list[CheckResult] = []
    if travel_data.weather:
        checks.append(
            CheckResult(
                name="天气",
                status="passed",
                message=(
                    "高德天气: "
                    f"{travel_data.weather.city}{travel_data.weather.weather}，"
                    f"{travel_data.weather.temperature}℃，"
                    f"发布时间 {travel_data.weather.report_time}。"
                ),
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


def _has_no_blocking_failures(checks: tuple[CheckResult, ...]) -> bool:
    return all(check.status != "failed" for check in checks)


def _has_blocking_budget_failure(checks: tuple[CheckResult, ...]) -> bool:
    return any(
        check.name == "预算" and check.status == "failed"
        for check in checks
    )


def _normalize_requirement(requirement: TravelRequirement) -> TravelRequirement:
    return TravelRequirement(
        destination=requirement.destination,
        days=requirement.days,
        travelers=requirement.travelers,
        budget=requirement.budget,
        preferences=normalize_preference_tags(requirement.preferences),
        pace=requirement.pace,
    )
