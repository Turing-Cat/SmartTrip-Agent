from __future__ import annotations

import unittest

from smarttrip_agent.models import (
    Activity,
    StaySegment,
    StructuredTravelPlan,
    TimeBlock,
    TravelDay,
)


class StaySegmentContractTests(unittest.TestCase):
    def test_plan_requires_exactly_one_stay_segment(self) -> None:
        segment = _stay_segment()

        with self.assertRaisesRegex(ValueError, "exactly one StaySegment"):
            StructuredTravelPlan(
                stay_segments=(),
                budget_estimate="约 1000 元",
            )

        with self.assertRaisesRegex(ValueError, "exactly one StaySegment"):
            StructuredTravelPlan(
                stay_segments=(segment, segment),
                budget_estimate="约 1000 元",
            )

    def test_plan_exposes_one_anchor_base_and_its_days_through_the_segment(self) -> None:
        plan = StructuredTravelPlan(
            stay_segments=(_stay_segment(),),
            budget_estimate="约 1000 元",
        )

        segment = plan.stay_segments[0]
        self.assertEqual(segment.travel_anchor, "成都")
        self.assertEqual(segment.lodging_base, "春熙路周边")
        self.assertEqual(segment.days[0].theme, "城市初识")


def _stay_segment() -> StaySegment:
    return StaySegment(
        travel_anchor="成都",
        lodging_base="春熙路周边",
        days=(
            TravelDay(
                number=1,
                theme="城市初识",
                time_blocks=(
                    TimeBlock(
                        name="上午",
                        main_activity=Activity(
                            name="宽窄巷子",
                            kind="历史文化",
                            rationale="用于验证驻留阶段结构。",
                        ),
                    ),
                ),
            ),
        ),
    )
