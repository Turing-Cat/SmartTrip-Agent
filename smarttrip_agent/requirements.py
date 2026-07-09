from __future__ import annotations

from collections.abc import Callable

from smarttrip_agent.models import TravelRequirement


InputFn = Callable[[str], str]

_PACE_ALIASES = {
    "relaxed": "轻松",
    "slow": "轻松",
    "轻松": "轻松",
    "标准": "标准",
    "standard": "标准",
    "normal": "标准",
    "紧凑": "紧凑",
    "compact": "紧凑",
    "busy": "紧凑",
}


def collect_travel_requirement(
    destination: str | None = None,
    days: int | None = None,
    travelers: int | None = None,
    budget: int | None = None,
    preferences: tuple[str, ...] | None = None,
    pace: str | None = None,
    input_fn: InputFn = input,
) -> TravelRequirement:
    resolved_destination = destination or _ask_non_empty(
        input_fn,
        "目的地是哪里？",
    )
    resolved_days = days if days and days > 0 else _ask_positive_int(
        input_fn,
        "计划玩几天？",
    )
    resolved_travelers = travelers if travelers and travelers > 0 else _ask_positive_int(
        input_fn,
        "几个人出行？",
    )
    resolved_budget = budget if budget and budget > 0 else _ask_positive_int(
        input_fn,
        "总预算多少元？",
    )
    resolved_preferences = (
        preferences
        if preferences
        else (_ask_non_empty(input_fn, "有什么旅行偏好？"),)
    )
    resolved_pace = normalize_pace(
        pace or _ask_non_empty(input_fn, "想要什么节奏（轻松/标准/紧凑）？")
    )

    return TravelRequirement(
        destination=resolved_destination,
        days=resolved_days,
        travelers=resolved_travelers,
        budget=resolved_budget,
        preferences=resolved_preferences,
        pace=resolved_pace,
    )


def normalize_pace(pace: str) -> str:
    normalized = pace.strip().lower()
    return _PACE_ALIASES.get(normalized, pace.strip())


def _ask_non_empty(input_fn: InputFn, prompt: str) -> str:
    while True:
        answer = input_fn(f"{prompt} ")
        if answer.strip():
            return answer.strip()


def _ask_positive_int(input_fn: InputFn, prompt: str) -> int:
    while True:
        answer = input_fn(f"{prompt} ")
        try:
            value = int(answer.strip())
        except ValueError:
            continue
        if value > 0:
            return value
