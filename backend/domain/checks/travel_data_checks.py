"""Checks that depend on collected external travel data.

Weather, route feasibility, and opening-hours checks all reason about data
fetched after a candidate plan exists (see `run_travel_data_checks_node`
and `run_route_review` in `backend.agent.workflow`).
"""

from __future__ import annotations

import logging
from datetime import date
from typing import Literal

from backend.domain.activity_filters import is_searchable_activity
from backend.domain.models import (
    Activity,
    CheckResult,
    PlaceReference,
    StructuredTravelPlan,
    TravelDataBundle,
    TravelRequirement,
    WeatherForecast,
    WeatherSnapshot,
)

logger = logging.getLogger(__name__)


def append_travel_data_checks(
    checks: tuple[CheckResult, ...],
    plan: StructuredTravelPlan,
    travel_data: TravelDataBundle | None = None,
) -> tuple[CheckResult, ...]:
    if travel_data:
        return checks + run_travel_data_checks(plan, travel_data)
    return checks


def run_travel_data_checks(
    plan: StructuredTravelPlan,
    travel_data: TravelDataBundle,
) -> tuple[CheckResult, ...]:
    checks: list[CheckResult] = []
    if travel_data.weather_forecast_report_time is not None:
        checks.append(_run_date_matched_weather_check(plan, travel_data.weather_forecasts))
    elif travel_data.weather:
        checks.append(_run_weather_check(plan, travel_data.weather))
    checks.extend(_run_opening_hours_checks(travel_data))
    return tuple(checks)


def _run_weather_check(
    plan: StructuredTravelPlan,
    weather: WeatherSnapshot,
) -> CheckResult:
    weather_risk = _weather_risk(weather)
    outdoor_activities = tuple(
        block.main_activity.name
        for day in plan.current_segment.days
        for block in day.time_blocks
        if _is_outdoor_activity(block.main_activity)
    )
    weather_message = _weather_message(weather)
    if weather_risk == "blocking" and outdoor_activities:
        return CheckResult(
            name="天气",
            status="failed",
            message=(
                f"{weather_message} 不适合户外活动："
                f"{'、'.join(outdoor_activities)}，需要改为室内或低暴露安排。"
            ),
        )
    if weather_risk == "advisory" and outdoor_activities:
        return CheckResult(
            name="天气",
            status="advisory",
            message=(
                f"{weather_message}，户外活动可能受影响："
                f"{'、'.join(outdoor_activities)}。建议准备室内、车览或短暂停留备选方案。"
            ),
        )
    return CheckResult(
        name="天气",
        status="passed",
        message=f"{weather_message}，当前计划未发现明确天气冲突。",
    )


def _run_date_matched_weather_check(
    plan: StructuredTravelPlan,
    forecasts: tuple[WeatherForecast, ...],
) -> CheckResult:
    forecasts_by_date = {forecast.forecast_date: forecast for forecast in forecasts}
    missing_dates: list[date] = []
    blocking: list[str] = []
    advisory: list[str] = []

    for day in plan.current_segment.days:
        if day.calendar_date is None:
            continue
        forecast = forecasts_by_date.get(day.calendar_date)
        if forecast is None:
            missing_dates.append(day.calendar_date)
            continue
        outdoor_activities = tuple(
            block.main_activity.name
            for block in day.time_blocks
            if _is_outdoor_activity(block.main_activity)
        )
        weather_risk = _forecast_risk(forecast)
        if weather_risk == "blocking" and outdoor_activities:
            blocking.append(
                f"{day.calendar_date.isoformat()} {forecast.day_weather}：{'、'.join(outdoor_activities)}"
            )
        elif weather_risk == "advisory" and outdoor_activities:
            advisory.append(
                f"{day.calendar_date.isoformat()} {forecast.day_weather}：{'、'.join(outdoor_activities)}"
            )

    coverage_message = _weather_coverage_message(forecasts)
    if blocking:
        return CheckResult(
            name="天气",
            status="failed",
            message=(
                f"{coverage_message}；以下日期不适合户外活动：{'；'.join(blocking)}，"
                "需要改为室内或低暴露安排。"
            ),
        )
    if advisory or missing_dates:
        details = list(advisory)
        if missing_dates:
            details.append(
                "暂无预报覆盖：" + "、".join(item.isoformat() for item in missing_dates)
            )
        return CheckResult(
            name="天气",
            status="advisory",
            message=(
                f"{coverage_message}；{'；'.join(details)}。"
                "建议临近出发时重新生成，以获得更完整的天气核验。"
            ),
        )
    return CheckResult(
        name="天气",
        status="passed",
        message=f"{coverage_message}，已按每个行程日完成天气核验。",
    )


def run_route_review(
    plan: StructuredTravelPlan,
    requirement: TravelRequirement,
    route_tool,
) -> CheckResult | None:
    """`route_tool` satisfies the `RouteTool` protocol in `backend.agent.workflow`."""
    advisories: list[str] = []
    failures: list[str] = []
    route_legs = _route_review_legs(plan)
    logger.info("agent.routes.selected legs=%s", len(route_legs))
    for origin, destination in route_legs:
        mode = "transit" if "自然风景" in {origin.kind, destination.kind} else "driving"
        evidence = route_tool.route(
            PlaceReference(origin.name, requirement.destination),
            PlaceReference(destination.name, requirement.destination),
            mode,
        )
        if not evidence.available and mode == "transit":
            evidence = route_tool.route(
                PlaceReference(origin.name, requirement.destination),
                PlaceReference(destination.name, requirement.destination),
                "driving",
            )
        label = f"{origin.name}到{destination.name}"
        if not evidence.available:
            advisories.append(f"{label}缺少路线证据：{evidence.data_gap}")
        elif evidence.duration_seconds is not None:
            hours = evidence.duration_seconds / 3600
            if hours > 4:
                failures.append(f"{label}预计车程约{hours:.1f}小时")
            elif hours > 2:
                assumption = "（驾车时间假设）" if evidence.mode == "driving" else ""
                advisories.append(f"{label}预计车程约{hours:.1f}小时{assumption}，可能压缩体验时间")
    if failures:
        return CheckResult("路线", "failed", "；".join(failures) + "，需要重排或预留更多时间。")
    if advisories:
        return CheckResult("路线", "advisory", "；".join(advisories) + "。")
    return None


_MAX_ROUTE_REVIEW_LEGS = 2
_ROUTE_REVIEW_SIGNALS = (
    "跨城",
    "跨区",
    "远郊",
    "市外",
    "当天往返",
    "一日游",
    "单程",
    "公里",
    "车程",
    "长途",
)


def _route_review_legs(
    plan: StructuredTravelPlan,
) -> tuple[tuple[Activity, Activity], ...]:
    legs: list[tuple[Activity, Activity]] = []
    for day in plan.current_segment.days:
        activities = tuple(
            block.main_activity
            for block in day.time_blocks
            if is_searchable_activity(block.main_activity)
            and block.main_activity.kind != "美食"
        )
        for origin, destination in zip(activities, activities[1:]):
            if _is_route_review_leg(origin, destination):
                legs.append((origin, destination))
                if len(legs) >= _MAX_ROUTE_REVIEW_LEGS:
                    return tuple(legs)
    return tuple(legs)


def _is_route_review_leg(origin: Activity, destination: Activity) -> bool:
    text = " ".join(
        (origin.name, origin.rationale, destination.name, destination.rationale)
    )
    return any(signal in text for signal in _ROUTE_REVIEW_SIGNALS)


def _run_opening_hours_checks(travel_data: TravelDataBundle) -> tuple[CheckResult, ...]:
    checks: list[CheckResult] = []
    open_findings = tuple(
        finding
        for finding in travel_data.opening_hours_findings
        if finding.status == "open"
    )
    closed = tuple(
        finding
        for finding in travel_data.opening_hours_findings
        if finding.status == "closed"
    )
    unknown = tuple(
        finding
        for finding in travel_data.opening_hours_findings
        if finding.status == "unknown"
    )
    if closed:
        checks.append(
            CheckResult(
                name="营业时间",
                status="failed",
                message="；".join(finding.message for finding in closed),
            )
        )
    if unknown:
        checks.append(
            CheckResult(
                name="营业时间",
                status="advisory",
                message="；".join(finding.message for finding in unknown),
            )
        )
    if open_findings and not closed and not unknown:
        checks.append(
            CheckResult(
                name="营业时间",
                status="passed",
                message="；".join(finding.message for finding in open_findings),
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


def _weather_risk(weather: WeatherSnapshot) -> Literal["blocking", "advisory", "clear"]:
    weather_text = weather.weather
    temperature_text = weather.temperature
    has_blocking_condition = any(
        keyword in weather_text
        for keyword in ("中雨", "大雨", "暴雨", "雷", "雪", "冰雹", "沙尘")
    )
    has_advisory_condition = any(
        keyword in weather_text
        for keyword in ("阵雨", "小雨", "雨")
    )
    try:
        high_temperature = int(temperature_text) >= 35
    except (TypeError, ValueError):
        high_temperature = False
    if has_blocking_condition or high_temperature:
        return "blocking"
    if has_advisory_condition:
        return "advisory"
    return "clear"


def _forecast_risk(forecast: WeatherForecast) -> Literal["blocking", "advisory", "clear"]:
    return _weather_risk(
        WeatherSnapshot(
            city="",
            weather=forecast.day_weather,
            temperature=forecast.day_temperature,
            report_time=forecast.report_time,
        )
    )


def _weather_coverage_message(forecasts: tuple[WeatherForecast, ...]) -> str:
    if not forecasts:
        return "Tavily 天气来源未提供可匹配行程日期的逐日证据"
    dates = "、".join(forecast.forecast_date.isoformat() for forecast in forecasts)
    report_time = forecasts[0].report_time if forecasts else "未知"
    return f"Tavily 天气证据已覆盖 {dates}，来源时间 {report_time}"


def _is_outdoor_activity(activity: Activity) -> bool:
    name = activity.name
    kind = activity.kind
    return kind in {"自然风景", "本地体验", "夜生活"} or any(
        keyword in name
        for keyword in ("公园", "街", "巷", "古街", "桥", "基地", "散步", "夜景")
    )


def _weather_message(weather: WeatherSnapshot) -> str:
    return (
        "天气证据: "
        f"{weather.city}{weather.weather}，"
        f"{weather.temperature}℃，"
        f"发布时间 {weather.report_time}"
    )
