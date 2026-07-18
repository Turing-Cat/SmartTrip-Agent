"""Pure StructuredTravelPlan transforms shared by the planning workflow.

These functions attach calendar dates and reserve conservative arrival and
departure logistics. They do not judge a plan; they only reshape it before
checks or user-facing presentation use it.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

from backend.domain.models import (
    Activity,
    StructuredTravelPlan,
    TimeBlock,
    TravelDay,
    TravelRequirement,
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


def date_plan(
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


def constrain_boundary_days(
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
