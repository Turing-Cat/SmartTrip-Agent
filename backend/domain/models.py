from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal


TimeWindow = Literal["上午", "下午", "晚上"]
RouteMode = Literal["driving", "transit"]
PlaceMotif = Literal[
    "culture",
    "urban_landmark",
    "mountain",
    "water",
    "nature",
    "generic",
]


@dataclass(frozen=True)
class TravelRequirement:
    destination: str
    days: int
    travelers: int
    budget: int
    preferences: tuple[str, ...]
    pace: str
    start_date: date
    arrival_window: TimeWindow | None = None
    departure_window: TimeWindow | None = None
    original_preferences: tuple[str, ...] = ()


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
    calendar_date: date | None = None


@dataclass(frozen=True)
class CostRange:
    category: str
    low: int
    high: int
    calculation_basis: str = ""
    evidence_source: str = "unspecified"
    confidence: Literal["evidence_backed", "estimated", "fallback"] = "estimated"


@dataclass(frozen=True)
class CostEstimate:
    categories: tuple[CostRange, ...]

    @property
    def total_low(self) -> int:
        return sum(category.low for category in self.categories)

    @property
    def total_high(self) -> int:
        return sum(category.high for category in self.categories)


@dataclass(frozen=True)
class StaySegment:
    travel_anchor: str
    lodging_base: str
    days: tuple[TravelDay, ...]


@dataclass(frozen=True)
class StructuredTravelPlan:
    stay_segments: tuple[StaySegment, ...]
    budget_estimate: str
    cost_estimate: CostEstimate | None = None

    def __post_init__(self) -> None:
        if len(self.stay_segments) != 1:
            raise ValueError("Current planning requires exactly one StaySegment.")

    @property
    def current_segment(self) -> StaySegment:
        return self.stay_segments[0]


@dataclass(frozen=True)
class WeatherSnapshot:
    city: str
    weather: str
    temperature: str
    report_time: str


@dataclass(frozen=True)
class WeatherForecast:
    forecast_date: date
    day_weather: str
    night_weather: str
    day_temperature: str
    night_temperature: str
    report_time: str
    sources: tuple["SourceProvenance", ...] = ()


@dataclass(frozen=True)
class WeatherCoverage:
    city: str
    adcode: str
    report_time: str
    forecasts: tuple[WeatherForecast, ...]
    snapshot: WeatherSnapshot | None = None


@dataclass(frozen=True)
class SourceProvenance:
    title: str
    url: str
    excerpt: str
    retrieved_at: str
    relevance_score: float | None = None
    published_at: str | None = None
    source_type: Literal["official", "institution", "editorial", "other"] = "other"


@dataclass(frozen=True)
class DestinationRecommendation:
    name: str
    reason: str
    sources: tuple[SourceProvenance, ...]
    access_notice: str | None = None


@dataclass(frozen=True)
class WeatherEvidenceGap:
    forecast_date: date
    reason: str


@dataclass(frozen=True)
class WebTravelIntelligenceResult:
    recommendations: tuple[DestinationRecommendation, ...]
    weather_coverage: WeatherCoverage
    weather_gaps: tuple[WeatherEvidenceGap, ...]
    query_count: int
    elapsed_ms: int


@dataclass(frozen=True)
class RetrievedKnowledgeChunk:
    id: str
    title: str
    content: str
    source_path: str
    region: str
    region_key: str
    score: float


@dataclass(frozen=True)
class DestinationKnowledgeResult:
    status: Literal[
        "retrieved",
        "not_covered",
        "no_relevant_match",
        "evaluation_failed",
    ]
    region_key: str
    chunks: tuple[RetrievedKnowledgeChunk, ...]


@dataclass(frozen=True)
class PlanningContext:
    destination_research: tuple[DestinationRecommendation, ...]
    weather_coverage: WeatherCoverage
    weather_gaps: tuple[WeatherEvidenceGap, ...]
    destination_knowledge: tuple[RetrievedKnowledgeChunk, ...] = ()


@dataclass(frozen=True)
class PoiReference:
    name: str
    address: str
    location: str
    kind: str
    consumption: float | None = None
    rating: float | None = None
    provider: str = "amap"
    evidence_note: str | None = None
    city: str = ""


@dataclass(frozen=True)
class DistanceEstimate:
    origin: str
    destination: str
    meters: int


@dataclass(frozen=True)
class PlaceReference:
    name: str
    context: str


@dataclass(frozen=True)
class ResolvedPlace:
    name: str
    address: str
    location: str
    adcode: str


@dataclass(frozen=True)
class RouteEvidence:
    origin: ResolvedPlace | None
    destination: ResolvedPlace | None
    mode: RouteMode
    available: bool
    distance_meters: int | None = None
    duration_seconds: int | None = None
    polyline: str | None = None
    data_gap: str | None = None


@dataclass(frozen=True)
class MapPlace:
    day_number: int
    order: int
    name: str
    location: str
    motif: PlaceMotif


@dataclass(frozen=True)
class OpeningHoursFinding:
    activity_name: str
    status: str
    message: str


@dataclass(frozen=True)
class TravelDataBundle:
    city: str
    adcode: str
    weather: WeatherSnapshot | None
    activity_pois: tuple[PoiReference, ...]
    restaurant_pois: tuple[PoiReference, ...]
    hotel_candidates: tuple[PoiReference, ...]
    distance_estimates: tuple[DistanceEstimate, ...]
    weather_forecasts: tuple[WeatherForecast, ...] = ()
    weather_forecast_report_time: str | None = None
    opening_hours_findings: tuple[OpeningHoursFinding, ...] = ()
    opening_hours_gap: str | None = None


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
    travel_data: TravelDataBundle | None = None
    revision_attempts: int = 0
    risky_candidate: bool = False
    manual_adjustment_suggestions: tuple[str, ...] = ()
    web_intelligence: WebTravelIntelligenceResult | None = None
    destination_knowledge: DestinationKnowledgeResult | None = None
