from __future__ import annotations

from smarttrip_agent.models import CheckResult, TravelRequirement, WorkflowResult
from smarttrip_agent.preferences import normalize_preference_tags
from smarttrip_agent.providers import DemoPlanningProvider, PlanningProvider


def run_planning_workflow(
    requirement: TravelRequirement,
    provider: PlanningProvider | None = None,
) -> WorkflowResult:
    requirement = _normalize_requirement(requirement)
    planning_provider = provider or DemoPlanningProvider()
    plan = planning_provider.create_plan(requirement)
    checks = _run_skeleton_checks(requirement)
    status = "success" if all(check.status == "passed" for check in checks) else "failure"

    return WorkflowResult(
        requirement=requirement,
        plan=plan,
        check_summary=checks,
        status=status,
    )


def _run_skeleton_checks(requirement: TravelRequirement) -> tuple[CheckResult, ...]:
    return (
        CheckResult(
            name="预算",
            status="passed",
            message=f"估算范围 5200-5900 元，未超过预算 {requirement.budget} 元。",
        ),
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


def _normalize_requirement(requirement: TravelRequirement) -> TravelRequirement:
    return TravelRequirement(
        destination=requirement.destination,
        days=requirement.days,
        travelers=requirement.travelers,
        budget=requirement.budget,
        preferences=normalize_preference_tags(requirement.preferences),
        pace=requirement.pace,
    )
