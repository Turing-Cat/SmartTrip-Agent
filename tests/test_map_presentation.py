from __future__ import annotations

from datetime import date
import unittest

from smarttrip_agent.api.presenters import (
    _map_presentation_from_result,
    planning_response_from_result,
)
from smarttrip_agent.models import Activity, PoiReference, StaySegment, StructuredTravelPlan, TimeBlock, TravelDataBundle, TravelDay, TravelRequirement, WorkflowResult


class MapPresentationTests(unittest.TestCase):
    def test_only_resolved_activities_become_display_places(self) -> None:
        result = WorkflowResult(
            requirement=TravelRequirement("成都", 1, 2, 3000, ("历史文化",), "轻松", date(2026, 7, 15)),
            plan=StructuredTravelPlan((StaySegment("成都", "春熙路", (TravelDay(1, "测试", (TimeBlock("上午", Activity("宽窄巷子", "历史文化", "测试")), TimeBlock("下午", Activity("未解析地点", "历史文化", "测试"))), date(2026, 7, 15)),)),), "约 3000 元"),
            check_summary=(), status="success",
            travel_data=TravelDataBundle("成都", "510100", None, (PoiReference("宽窄巷子", "地址", "104.08,30.66", "景点"),), (), (), ()),
        )

        presentation = _map_presentation_from_result(result)

        self.assertEqual([place.name for place in presentation.places], ["宽窄巷子"])
        self.assertEqual(presentation.omitted_activity_names, ["未解析地点"])

    def test_planning_response_map_is_a_trip_overview_of_major_places(self) -> None:
        activities = (
            (1, "上午", Activity("成都博物馆", "历史文化", "城市历史核心展馆。")),
            (1, "晚上", Activity("锦里小吃街", "美食", "品尝本地小吃。")),
            (2, "上午", Activity("成都大熊猫繁育研究基地", "自然风景", "主要自然体验。")),
            (2, "晚上", Activity("春熙路商圈", "购物", "自由购物。")),
        )
        days = tuple(
            TravelDay(
                number=day_number,
                theme=f"第 {day_number} 天",
                time_blocks=tuple(
                    TimeBlock(block_name, activity)
                    for item_day, block_name, activity in activities
                    if item_day == day_number
                ),
                calendar_date=date(2026, 7, 14 + day_number),
            )
            for day_number in (1, 2)
        )
        pois = tuple(
            PoiReference(activity.name, "地址", f"104.{index},30.6", "活动")
            for index, (_, _, activity) in enumerate(activities, start=1)
        )
        result = WorkflowResult(
            requirement=TravelRequirement(
                "成都", 2, 2, 3000, ("历史文化", "自然风景"), "轻松", date(2026, 7, 15)
            ),
            plan=StructuredTravelPlan(
                (StaySegment("成都", "春熙路", days),),
                "约 3000 元",
            ),
            check_summary=(),
            status="success",
            travel_data=TravelDataBundle(
                "成都", "510100", None, pois, (), (), ()
            ),
        )

        response = planning_response_from_result(result, "文化和自然")

        self.assertEqual(
            [place.name for place in response.map_presentation.places],
            ["成都博物馆", "成都大熊猫繁育研究基地"],
        )
        self.assertEqual(
            [place.order for place in response.map_presentation.places],
            [1, 2],
        )
        self.assertEqual(len(response.map_presentation.overlays), 1)
        self.assertEqual(
            response.map_presentation.overlays[0].origin_name,
            "成都博物馆",
        )
        self.assertEqual(
            response.map_presentation.overlays[0].destination_name,
            "成都大熊猫繁育研究基地",
        )


if __name__ == "__main__":
    unittest.main()
