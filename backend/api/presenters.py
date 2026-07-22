from __future__ import annotations

import math

from backend.api.schemas import (
    ActivityResponse,
    CheckResponse,
    CostEstimateResponse,
    CostRangeResponse,
    DestinationRecommendationResponse,
    MapPlaceResponse,
    MapPresentationResponse,
    PlanResponse,
    PlanningResponse,
    RequirementResponse,
    StaySegmentResponse,
    TimeBlockResponse,
    SourceProvenanceResponse,
    TravelIntelligenceResponse,
    TravelDayResponse,
    WeatherEvidenceGapResponse,
    WeatherForecastResponse,
)
from backend.domain.activity_filters import is_map_overview_activity
from backend.domain.models import Activity, MapPlace, PlaceMotif, WorkflowResult
from backend.agent.rendering import render_markdown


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
                            calculation_basis=category.calculation_basis,
                            evidence_source=category.evidence_source,
                            confidence=category.confidence,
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
        map_presentation=_map_presentation_from_result(result),
        travel_intelligence=_travel_intelligence_from_result(result),
        markdown=render_markdown(result),
    )


def _travel_intelligence_from_result(
    result: WorkflowResult,
) -> TravelIntelligenceResponse | None:
    intelligence = result.web_intelligence
    if intelligence is None:
        return None
    return TravelIntelligenceResponse(
        recommendations=[
            DestinationRecommendationResponse(
                name=item.name,
                reason=item.reason,
                access_notice=item.access_notice,
                sources=[_source_response(source) for source in item.sources],
            )
            for item in intelligence.recommendations
        ],
        weather_forecasts=[
            WeatherForecastResponse(
                forecast_date=forecast.forecast_date,
                day_weather=forecast.day_weather,
                night_weather=forecast.night_weather,
                day_temperature=forecast.day_temperature,
                night_temperature=forecast.night_temperature,
                report_time=forecast.report_time,
                sources=[_source_response(source) for source in forecast.sources],
            )
            for forecast in intelligence.weather_coverage.forecasts
        ],
        weather_gaps=[
            WeatherEvidenceGapResponse(
                forecast_date=gap.forecast_date,
                reason=gap.reason,
            )
            for gap in intelligence.weather_gaps
        ],
    )


def _source_response(source) -> SourceProvenanceResponse:
    return SourceProvenanceResponse(
        title=source.title,
        url=source.url,
        excerpt=source.excerpt,
        retrieved_at=source.retrieved_at,
        published_at=source.published_at,
        source_type=source.source_type,
    )


def _map_presentation_from_result(result: WorkflowResult) -> MapPresentationResponse | None:
    if result.travel_data is None:
        return None
    locations = {
        poi.name: poi.location
        for poi in result.travel_data.activity_pois
        if poi.location and _is_reliable_location(poi.location)
    }
    places: list[MapPlace] = []
    omitted: list[str] = []
    candidates = [
        (day.number, block.main_activity)
        for day in result.plan.current_segment.days
        for block in day.time_blocks
        if is_map_overview_activity(block.main_activity)
    ]
    for day_number, activity in candidates:
        if len(places) == 9:
            break
        location = locations.get(activity.name)
        if location is None:
            omitted.append(activity.name)
            continue
        places.append(
            MapPlace(
                day_number,
                len(places) + 1,
                activity.name,
                location,
                _place_motif(activity),
            )
        )
    return MapPresentationResponse(
        places=[MapPlaceResponse(**place.__dict__) for place in places],
        omitted_activity_names=list(dict.fromkeys(omitted)),
    )


def _is_reliable_location(location: str) -> bool:
    try:
        longitude_text, latitude_text = location.split(",")
        longitude = float(longitude_text)
        latitude = float(latitude_text)
    except (TypeError, ValueError):
        return False
    return (
        math.isfinite(longitude)
        and math.isfinite(latitude)
        and -180 <= longitude <= 180
        and -90 <= latitude <= 90
    )


def _place_motif(activity: Activity) -> PlaceMotif:
    return {
        "历史文化": "culture",
        "文化体验": "culture",
        "城市地标": "urban_landmark",
        "城市体验": "urban_landmark",
        "山地": "mountain",
        "山岳": "mountain",
        "水域": "water",
        "湖泊": "water",
        "海滨": "water",
        "自然风景": "nature",
        "自然体验": "nature",
    }.get(activity.kind, "generic")
