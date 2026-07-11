from __future__ import annotations

import re
from collections.abc import Callable
from datetime import date, timedelta

from smarttrip_agent.models import TimeWindow, TravelRequirement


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

_TIME_WINDOWS: tuple[TimeWindow, ...] = ("上午", "下午", "晚上")


def collect_travel_requirement(
    destination: str | None = None,
    days: int | None = None,
    travelers: int | None = None,
    budget: int | None = None,
    preferences: tuple[str, ...] | None = None,
    pace: str | None = None,
    start_date: date | None = None,
    arrival_window: TimeWindow | None = None,
    departure_window: TimeWindow | None = None,
    today: date | None = None,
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
    resolved_start_date = start_date or _ask_date(
        input_fn,
        "行程第 1 天的日期（YYYY-MM-DD）？",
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
    resolved_arrival_window = (
        arrival_window
        if arrival_window is not None
        else _ask_optional_time_window(input_fn, "抵达时间段（可留空；上午/下午/晚上）？")
    )
    resolved_departure_window = (
        departure_window
        if departure_window is not None
        else _ask_optional_time_window(input_fn, "离开时间段（可留空；上午/下午/晚上）？")
    )
    validate_travel_date_range(
        start_date=resolved_start_date,
        days=resolved_days,
        today=today or date.today(),
    )

    return TravelRequirement(
        destination=resolved_destination,
        days=resolved_days,
        travelers=resolved_travelers,
        budget=resolved_budget,
        preferences=resolved_preferences,
        pace=resolved_pace,
        start_date=resolved_start_date,
        arrival_window=resolved_arrival_window,
        departure_window=resolved_departure_window,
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
        value = _parse_positive_int(answer)
        if value is None:
            continue
        return value


def _ask_date(input_fn: InputFn, prompt: str) -> date:
    while True:
        answer = input_fn(f"{prompt} ").strip()
        try:
            return date.fromisoformat(answer)
        except ValueError:
            continue


def _ask_optional_time_window(input_fn: InputFn, prompt: str) -> TimeWindow | None:
    while True:
        answer = input_fn(f"{prompt} ").strip()
        if not answer:
            return None
        if answer in _TIME_WINDOWS:
            return answer


def validate_travel_date_range(start_date: date, days: int, today: date) -> None:
    """Keep the complete activity-date range inside the supported rolling horizon."""
    if start_date < today:
        raise ValueError("行程第 1 天不能早于今天，请选择未来 30 天内的日期。")

    end_date = start_date + timedelta(days=days - 1)
    horizon_end = today + timedelta(days=30)
    if end_date > horizon_end:
        raise ValueError(
            f"完整行程需在 {today.isoformat()} 至 {horizon_end.isoformat()} 内结束。"
        )


def _parse_positive_int(answer: str) -> int | None:
    match = re.search(r"\d+", answer.replace(",", ""))
    if not match:
        return None
    value = int(match.group())
    if value <= 0:
        return None
    return value
