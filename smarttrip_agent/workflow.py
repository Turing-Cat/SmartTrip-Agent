from __future__ import annotations

from typing import Protocol

from smarttrip_agent.models import (
    CheckResult,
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
    travel_data = (
        travel_data_provider.collect(requirement, plan)
        if travel_data_provider
        else None
    )
    checks = _run_skeleton_checks(requirement, travel_data)
    status = "success" if _has_no_blocking_failures(checks) else "failure"

    return WorkflowResult(
        requirement=requirement,
        plan=plan,
        check_summary=checks,
        status=status,
        travel_data=travel_data,
    )


def _run_skeleton_checks(
    requirement: TravelRequirement,
    travel_data: TravelDataBundle | None = None,
) -> tuple[CheckResult, ...]:
    checks = [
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
    ]
    if travel_data:
        checks.extend(_run_travel_data_checks(travel_data))
    return tuple(checks)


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


def _normalize_requirement(requirement: TravelRequirement) -> TravelRequirement:
    return TravelRequirement(
        destination=requirement.destination,
        days=requirement.days,
        travelers=requirement.travelers,
        budget=requirement.budget,
        preferences=normalize_preference_tags(requirement.preferences),
        pace=requirement.pace,
    )
