from datetime import date
import unittest

from backend.domain.cost_estimation import estimate_costs
from backend.domain.models import (
    Activity,
    PoiReference,
    StaySegment,
    StructuredTravelPlan,
    TimeBlock,
    TravelDataBundle,
    TravelDay,
    TravelRequirement,
)


class CostEstimationTests(unittest.TestCase):
    def test_estimate_explains_rooms_nights_and_local_meal_baseline(self) -> None:
        requirement = TravelRequirement(
            destination="成都",
            days=4,
            travelers=3,
            budget=8000,
            preferences=("美食",),
            pace="标准",
            start_date=date(2026, 8, 1),
        )
        estimate = estimate_costs(
            requirement,
            _plan(days=4),
            TravelDataBundle(
                city="成都",
                adcode="510100",
                weather=None,
                activity_pois=(),
                restaurant_pois=tuple(
                    _priced_poi(f"餐厅{index}", cost)
                    for index, cost in enumerate((40, 50, 60, 1000), start=1)
                ),
                hotel_candidates=tuple(
                    _priced_poi(f"酒店{index}", cost)
                    for index, cost in enumerate((300, 400, 500), start=1)
                ),
                distance_estimates=(),
            ),
        )

        lodging, meals, *_ = estimate.categories
        self.assertEqual((lodging.low, lodging.high), (1920, 2880))
        self.assertIn("3 晚 × 2 间", lodging.calculation_basis)
        self.assertEqual(lodging.evidence_source, "amap_reference")
        self.assertEqual(lodging.confidence, "evidence_backed")
        self.assertEqual((meals.low, meals.high), (960, 2160))
        self.assertIn("当地人均 50 元", meals.calculation_basis)
        self.assertNotIn("1000", meals.calculation_basis)
        self.assertEqual(
            (estimate.total_low, estimate.total_high),
            tuple(sum(values) for values in zip(*[(item.low, item.high) for item in estimate.categories])),
        )

    def test_missing_price_evidence_is_labeled_as_fallback(self) -> None:
        requirement = TravelRequirement(
            destination="成都",
            days=1,
            travelers=1,
            budget=1000,
            preferences=(),
            pace="轻松",
            start_date=date(2026, 8, 1),
        )
        estimate = estimate_costs(requirement, _plan(days=1), None)

        lodging, meals, *_ = estimate.categories
        self.assertEqual((lodging.low, lodging.high), (0, 0))
        self.assertEqual(lodging.confidence, "fallback")
        self.assertEqual(meals.evidence_source, "policy_fallback")
        self.assertIn("缺少可用餐厅消费样本", meals.calculation_basis)


def _priced_poi(name: str, cost: float) -> PoiReference:
    return PoiReference(
        name=name,
        address="测试地址",
        location="104.1,30.6",
        kind="参考",
        consumption=cost,
        rating=4.5,
        provider="amap",
    )


def _plan(days: int) -> StructuredTravelPlan:
    return StructuredTravelPlan(
        stay_segments=(
            StaySegment(
                travel_anchor="成都",
                lodging_base="春熙路",
                days=tuple(
                    TravelDay(
                        number=number,
                        theme="测试",
                        time_blocks=(
                            TimeBlock(
                                name="上午",
                                main_activity=Activity("地点", "文化体验", "测试"),
                            ),
                        ),
                    )
                    for number in range(1, days + 1)
                ),
            ),
        ),
        budget_estimate="由系统计算",
    )
