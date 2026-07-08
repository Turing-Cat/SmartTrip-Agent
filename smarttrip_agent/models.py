from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TravelRequirement:
    destination: str
    days: int
    travelers: int
    budget: int
    preferences: tuple[str, ...]
    pace: str


@dataclass(frozen=True)
class Activity:
    name: str
    kind: str
    rationale: str


@dataclass(frozen=True)
class TimeBlock:
    name: str
    main_activity: Activity
    meal_suggestion: str | None = None


@dataclass(frozen=True)
class TravelDay:
    number: int
    theme: str
    time_blocks: tuple[TimeBlock, ...]


@dataclass(frozen=True)
class StructuredTravelPlan:
    destination: str
    days: tuple[TravelDay, ...]
    lodging_area: str
    budget_estimate: str


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: str
    message: str


@dataclass(frozen=True)
class WorkflowResult:
    requirement: TravelRequirement
    plan: StructuredTravelPlan
    check_summary: tuple[CheckResult, ...]
    status: str
