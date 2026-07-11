from __future__ import annotations

from smarttrip_agent.api.schemas import (
    ActivityResponse,
    CheckResponse,
    CostEstimateResponse,
    CostRangeResponse,
    PlanResponse,
    PlanningResponse,
    RequirementResponse,
    StaySegmentResponse,
    TimeBlockResponse,
    TravelDayResponse,
)
from smarttrip_agent.models import WorkflowResult
from smarttrip_agent.rendering import render_markdown


def planning_response_from_result(
    result: WorkflowResult,
    preferences_text: str,
) -> PlanningResponse:
    estimate = result.plan.cost_estimate
    segment = result.plan.current_segment
    return PlanningResponse(
        status=result.status,
        requirement=RequirementResponse(
            destination=result.requirement.destination,
            days=result.requirement.days,
            travelers=result.requirement.travelers,
            budget=result.requirement.budget,
            preferences_text=preferences_text,
            preference_tags=list(result.requirement.preferences),
            pace=result.requirement.pace,
            start_date=result.requirement.start_date,
            arrival_window=result.requirement.arrival_window,
            departure_window=result.requirement.departure_window,
        ),
        plan=PlanResponse(
            day_count=len(segment.days),
            budget_estimate=result.plan.budget_estimate,
            cost_estimate=(
                CostEstimateResponse(
                    total_low=estimate.total_low,
                    total_high=estimate.total_high,
                    categories=[
                        CostRangeResponse(
                            category=category.category,
                            low=category.low,
                            high=category.high,
                        )
                        for category in estimate.categories
                    ],
                )
                if estimate
                else None
            ),
            stay_segments=[
                StaySegmentResponse(
                    travel_anchor=segment.travel_anchor,
                    lodging_base=segment.lodging_base,
                    days=[
                        TravelDayResponse(
                            number=day.number,
                            theme=day.theme,
                            calendar_date=day.calendar_date,
                            time_blocks=[
                                TimeBlockResponse(
                                    name=block.name,
                                    activity=ActivityResponse(
                                        name=block.main_activity.name,
                                        kind=block.main_activity.kind,
                                        rationale=block.main_activity.rationale,
                                    ),
                                    meal_suggestion=block.meal_suggestion,
                                )
                                for block in day.time_blocks
                            ],
                        )
                        for day in segment.days
                    ],
                )
            ],
        ),
        checks=[
            CheckResponse(
                name=check.name,
                status=check.status,
                message=check.message,
            )
            for check in result.check_summary
        ],
        revision_attempts=result.revision_attempts,
        risky_candidate=result.risky_candidate,
        manual_adjustment_suggestions=list(result.manual_adjustment_suggestions),
        markdown=render_markdown(result),
    )
