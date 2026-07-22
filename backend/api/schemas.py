from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator


_REGION_LEVEL_DESTINATIONS = frozenset(
    {
        "安徽",
        "安徽省",
        "福建",
        "福建省",
        "甘肃",
        "甘肃省",
        "广东",
        "广东省",
        "广西",
        "广西壮族自治区",
        "贵州",
        "贵州省",
        "海南",
        "海南省",
        "河北",
        "河北省",
        "河南",
        "河南省",
        "黑龙江",
        "黑龙江省",
        "湖北",
        "湖北省",
        "湖南",
        "湖南省",
        "吉林",
        "吉林省",
        "江苏",
        "江苏省",
        "江西",
        "江西省",
        "辽宁",
        "辽宁省",
        "内蒙古",
        "内蒙古自治区",
        "宁夏",
        "宁夏回族自治区",
        "青海",
        "青海省",
        "陕西",
        "陕西省",
        "山东",
        "山东省",
        "山西",
        "山西省",
        "四川",
        "四川省",
        "台湾",
        "台湾省",
        "西藏",
        "西藏自治区",
        "新疆",
        "新疆维吾尔自治区",
        "云南",
        "云南省",
        "浙江",
        "浙江省",
    }
)

class PlanningRequest(BaseModel):
    destination: str = Field(min_length=1)
    days: int = Field(ge=1)
    travelers: int = Field(ge=1)
    budget: int = Field(ge=1)
    preferences_text: str = Field(min_length=1)
    pace: Literal["轻松", "标准", "紧凑"]
    start_date: date
    arrival_window: Literal["上午", "下午", "晚上"] | None = None
    departure_window: Literal["上午", "下午", "晚上"] | None = None

    @field_validator("destination")
    @classmethod
    def destination_must_be_a_base_city(cls, destination: str) -> str:
        normalized_destination = destination.strip()
        if not normalized_destination:
            raise ValueError("目的地不能为空。")
        if normalized_destination in _REGION_LEVEL_DESTINATIONS:
            raise ValueError(
                "请输入具体基准城市，例如“拉萨”。第一版暂不支持按大区规划。"
            )
        return normalized_destination

    @field_validator("preferences_text")
    @classmethod
    def preferences_must_not_be_blank(cls, preferences_text: str) -> str:
        normalized_preferences = preferences_text.strip()
        if not normalized_preferences:
            raise ValueError("旅行偏好不能为空。")
        return normalized_preferences


class RequirementResponse(BaseModel):
    destination: str
    days: int
    travelers: int
    budget: int
    preferences_text: str
    preference_tags: list[str]
    pace: str
    start_date: date
    arrival_window: Literal["上午", "下午", "晚上"] | None
    departure_window: Literal["上午", "下午", "晚上"] | None


class ActivityResponse(BaseModel):
    name: str
    kind: str
    rationale: str


class TimeBlockResponse(BaseModel):
    name: str
    activity: ActivityResponse
    meal_suggestion: str | None


class TravelDayResponse(BaseModel):
    number: int
    theme: str
    calendar_date: date
    time_blocks: list[TimeBlockResponse]


class CostRangeResponse(BaseModel):
    category: str
    low: int
    high: int
    calculation_basis: str
    evidence_source: str
    confidence: Literal["evidence_backed", "estimated", "fallback"]


class CostEstimateResponse(BaseModel):
    total_low: int
    total_high: int
    categories: list[CostRangeResponse]


class StaySegmentResponse(BaseModel):
    travel_anchor: str
    lodging_base: str
    days: list[TravelDayResponse]


class PlanResponse(BaseModel):
    day_count: int
    budget_estimate: str
    cost_estimate: CostEstimateResponse | None
    stay_segments: list[StaySegmentResponse]


class CheckResponse(BaseModel):
    name: str
    status: str
    message: str


class MapPlaceResponse(BaseModel):
    day_number: int
    order: int
    name: str
    location: str
    motif: Literal[
        "culture",
        "urban_landmark",
        "mountain",
        "water",
        "nature",
        "generic",
    ]


class MapPresentationResponse(BaseModel):
    places: list[MapPlaceResponse]
    omitted_activity_names: list[str]


class SourceProvenanceResponse(BaseModel):
    title: str
    url: str
    excerpt: str
    retrieved_at: str
    published_at: str | None
    source_type: Literal["official", "institution", "editorial", "other"]


class DestinationRecommendationResponse(BaseModel):
    name: str
    reason: str
    access_notice: str | None
    sources: list[SourceProvenanceResponse]


class WeatherForecastResponse(BaseModel):
    forecast_date: date
    day_weather: str
    night_weather: str
    day_temperature: str
    night_temperature: str
    report_time: str
    sources: list[SourceProvenanceResponse]


class WeatherEvidenceGapResponse(BaseModel):
    forecast_date: date
    reason: str


class TravelIntelligenceResponse(BaseModel):
    recommendations: list[DestinationRecommendationResponse]
    weather_forecasts: list[WeatherForecastResponse]
    weather_gaps: list[WeatherEvidenceGapResponse]


class PlanningResponse(BaseModel):
    status: Literal["success", "planning_failure"]
    requirement: RequirementResponse
    plan: PlanResponse
    checks: list[CheckResponse]
    revision_attempts: int
    risky_candidate: bool
    manual_adjustment_suggestions: list[str]
    map_presentation: MapPresentationResponse | None
    travel_intelligence: TravelIntelligenceResponse | None
    markdown: str


class ApiError(BaseModel):
    code: str
    message: str


class ApiErrorResponse(BaseModel):
    error: ApiError
