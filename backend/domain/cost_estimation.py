"""Pure, explainable cost estimation from requirements and provider evidence."""

from __future__ import annotations

from math import ceil
from statistics import median

from backend.domain.models import (
    CostEstimate,
    CostRange,
    PoiReference,
    StructuredTravelPlan,
    TravelDataBundle,
    TravelRequirement,
)


ROOM_OCCUPANCY = 2
MIN_PRICE_SAMPLES = 3
FALLBACK_HOTEL_NIGHTLY_RANGE = (300, 500)
FALLBACK_MEAL_PER_PERSON_RANGE = (35, 80)


def estimate_costs(
    requirement: TravelRequirement,
    plan: StructuredTravelPlan,
    travel_data: TravelDataBundle | None,
) -> CostEstimate:
    """Return five budget categories without trusting model-authored totals."""
    lodging = _estimate_lodging(requirement, travel_data)
    meals = _estimate_meals(requirement, travel_data)
    tickets = _policy_category(
        "门票活动",
        50 * requirement.travelers * requirement.days,
        140 * requirement.travelers * requirement.days,
        f"{requirement.travelers} 人 × {requirement.days} 天 × 每人每日 50–140 元活动额度",
    )
    transport = _policy_category(
        "市内交通",
        25 * requirement.travelers * requirement.days,
        60 * requirement.travelers * requirement.days,
        f"{requirement.travelers} 人 × {requirement.days} 天 × 每人每日 25–60 元市内交通额度",
    )
    subtotal_low = lodging.low + meals.low + tickets.low + transport.low
    subtotal_high = lodging.high + meals.high + tickets.high + transport.high
    miscellaneous = CostRange(
        category="杂项缓冲",
        low=_round_money(subtotal_low * 0.08),
        high=_round_money(subtotal_high * 0.12),
        calculation_basis="住宿、餐饮、门票活动和市内交通小计的 8%–12% 缓冲",
        evidence_source="calculation_policy",
        confidence="estimated",
    )
    return CostEstimate((lodging, meals, tickets, transport, miscellaneous))


def _estimate_lodging(
    requirement: TravelRequirement,
    travel_data: TravelDataBundle | None,
) -> CostRange:
    nights = max(requirement.days - 1, 0)
    rooms = ceil(requirement.travelers / ROOM_OCCUPANCY)
    samples = _usable_costs(travel_data.hotel_candidates if travel_data else ())
    if len(samples) >= MIN_PRICE_SAMPLES:
        reference = median(_filter_extremes(samples))
        nightly_low = reference * 0.8
        nightly_high = reference * 1.2
        source = "amap_reference"
        confidence = "evidence_backed"
        evidence_text = f"高德酒店参考消费中位数 {reference:g} 元（非实时房价）"
    else:
        nightly_low, nightly_high = FALLBACK_HOTEL_NIGHTLY_RANGE
        source = "policy_fallback"
        confidence = "fallback"
        evidence_text = "缺少足量酒店消费样本，采用每间每晚 300–500 元回退区间"
    return CostRange(
        category="住宿",
        low=_round_money(nights * rooms * nightly_low),
        high=_round_money(nights * rooms * nightly_high),
        calculation_basis=(
            f"{nights} 晚 × {rooms} 间（{ROOM_OCCUPANCY} 人/间，向上取整）；{evidence_text}"
        ),
        evidence_source=source,
        confidence=confidence,
    )


def _estimate_meals(
    requirement: TravelRequirement,
    travel_data: TravelDataBundle | None,
) -> CostRange:
    samples = _usable_costs(travel_data.restaurant_pois if travel_data else ())
    filtered = _filter_extremes(samples)
    if len(filtered) >= MIN_PRICE_SAMPLES:
        baseline = median(filtered)
        low_per_meal = baseline * 0.8
        high_per_meal = baseline * 1.2
        source = "amap_reference"
        confidence = "evidence_backed"
        evidence_text = f"当地人均 {baseline:g} 元（异常样本已过滤）"
    else:
        low_per_meal, high_per_meal = FALLBACK_MEAL_PER_PERSON_RANGE
        source = "policy_fallback"
        confidence = "fallback"
        evidence_text = "缺少可用餐厅消费样本，采用每人每餐 35–80 元回退区间"
    return CostRange(
        category="餐饮",
        low=_round_money(requirement.travelers * requirement.days * 2 * low_per_meal),
        high=_round_money(requirement.travelers * requirement.days * 3 * high_per_meal),
        calculation_basis=(
            f"{requirement.travelers} 人 × {requirement.days} 天 × 每日 2–3 餐；{evidence_text}"
        ),
        evidence_source=source,
        confidence=confidence,
    )


def _policy_category(category: str, low: float, high: float, basis: str) -> CostRange:
    return CostRange(
        category=category,
        low=_round_money(low),
        high=_round_money(high),
        calculation_basis=basis,
        evidence_source="calculation_policy",
        confidence="estimated",
    )


def _usable_costs(pois: tuple[PoiReference, ...]) -> list[float]:
    return [float(poi.consumption) for poi in pois if poi.consumption is not None and poi.consumption > 0]


def _filter_extremes(values: list[float]) -> list[float]:
    if len(values) < MIN_PRICE_SAMPLES:
        return values
    center = median(values)
    filtered = [value for value in values if center / 3 <= value <= center * 3]
    return filtered or values


def _round_money(value: float) -> int:
    return int(round(value / 10.0) * 10)
