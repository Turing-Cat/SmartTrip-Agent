from __future__ import annotations

from datetime import date
import unittest

from smarttrip_agent.api.presenters import (
    _map_presentation_from_result,
    planning_response_from_result,
)
from smarttrip_agent.models import Activity, PoiReference, StaySegment, StructuredTravelPlan, TimeBlock, TravelDataBundle, TravelDay, TravelRequirement, WorkflowResult


class MapPresentationTests(unittest.TestCase):
    def test_api_assigns_the_complete_controlled_motif_vocabulary_from_structured_kinds(self) -> None:
        activities = (
            Activity("文化地标", "历史文化", "文化体验。"),
            Activity("城市观景台", "城市地标", "城市体验。"),
            Activity("山地景区", "山地", "山岳体验。"),
            Activity("湖泊景区", "湖泊", "水域体验。"),
            Activity("自然公园", "自然风景", "自然体验。"),
            Activity("中央艺术公园", "艺术体验", "未归入受控类别。"),
        )
        result = WorkflowResult(
            requirement=TravelRequirement("成都", 1, 2, 3000, ("历史文化",), "轻松", date(2026, 7, 15)),
            plan=StructuredTravelPlan((StaySegment("成都", "春熙路", (TravelDay(1, "六类地点", tuple(TimeBlock(f"时段 {index}", activity) for index, activity in enumerate(activities, start=1)), date(2026, 7, 15)),)),), "约 3000 元"),
            check_summary=(),
            status="success",
            travel_data=TravelDataBundle("成都", "510100", None, tuple(PoiReference(activity.name, "地址", f"104.{index},30.6", "景点") for index, activity in enumerate(activities, start=1)), (), (), ()),
        )

        response = planning_response_from_result(result, "文化")

        self.assertEqual(
            [place.motif for place in response.map_presentation.places],
            ["culture", "urban_landmark", "mountain", "water", "nature", "generic"],
        )

    def test_map_presentation_caps_major_places_and_assigns_controlled_motifs(self) -> None:
        activities = tuple(
            Activity(
                f"关键地点 {index}",
                "历史文化" if index % 2 else "自然风景",
                "代表全程的重要体验。",
            )
            for index in range(1, 12)
        )
        result = WorkflowResult(
            requirement=TravelRequirement(
                "成都", 4, 2, 6000, ("历史文化", "自然风景"), "轻松", date(2026, 7, 15)
            ),
            plan=StructuredTravelPlan(
                (
                    StaySegment(
                        "成都",
                        "春熙路",
                        tuple(
                            TravelDay(
                                day_number,
                                f"第 {day_number} 天",
                                tuple(
                                    TimeBlock(f"时段 {index}", activity)
                                    for index, activity in enumerate(
                                        activities[(day_number - 1) * 3:day_number * 3],
                                        start=1,
                                    )
                                ),
                                date(2026, 7, 14 + day_number),
                            )
                            for day_number in range(1, 5)
                        ),
                    ),
                ),
                "约 6000 元",
            ),
            check_summary=(),
            status="success",
            travel_data=TravelDataBundle(
                "成都",
                "510100",
                None,
                tuple(
                    PoiReference(activity.name, "地址", f"104.{index:02d},30.6", "活动")
                    for index, activity in enumerate(activities, start=1)
                    if index != 1
                ),
                (),
                (),
                (),
            ),
        )

        response = planning_response_from_result(result, "文化和自然")

        self.assertEqual(len(response.map_presentation.places), 9)
        self.assertEqual(
            [place.order for place in response.map_presentation.places],
            list(range(1, 10)),
        )
        self.assertEqual(
            [place.motif for place in response.map_presentation.places[:2]],
            ["nature", "culture"],
        )
        self.assertEqual(response.map_presentation.places[-1].name, "关键地点 10")
        place_fields = response.map_presentation.places[0].model_dump()
        self.assertNotIn("x", place_fields)
        self.assertNotIn("y", place_fields)

    def test_api_omits_major_places_without_reliable_provider_coordinates_but_keeps_daily_cards(self) -> None:
        result = WorkflowResult(
            requirement=TravelRequirement("成都", 1, 2, 3000, ("历史文化",), "轻松", date(2026, 7, 15)),
            plan=StructuredTravelPlan((StaySegment("成都", "春熙路", (TravelDay(1, "测试", (TimeBlock("上午", Activity("宽窄巷子", "历史文化", "测试")), TimeBlock("下午", Activity("未解析地点", "历史文化", "测试")), TimeBlock("晚上", Activity("坐标异常地点", "历史文化", "测试"))), date(2026, 7, 15)),)),), "约 3000 元"),
            check_summary=(), status="success",
            travel_data=TravelDataBundle("成都", "510100", None, (PoiReference("宽窄巷子", "地址", "104.08,30.66", "景点"), PoiReference("坐标异常地点", "地址", "不是经纬度", "景点")), (), (), ()),
        )

        response = planning_response_from_result(result, "历史文化")

        self.assertEqual([place.name for place in response.map_presentation.places], ["宽窄巷子"])
        self.assertEqual(response.map_presentation.places[0].location, "104.08,30.66")
        self.assertEqual(
            response.map_presentation.omitted_activity_names,
            ["未解析地点", "坐标异常地点"],
        )
        self.assertEqual(
            [block.activity.name for block in response.plan.stay_segments[0].days[0].time_blocks],
            ["宽窄巷子", "未解析地点", "坐标异常地点"],
        )

    def test_planning_response_map_is_a_trip_overview_of_major_places(self) -> None:
        activities = (
            (1, "上午", Activity("成都博物馆", "历史文化", "城市历史核心展馆。")),
            (1, "晚上", Activity("锦里小吃街", "美食", "品尝本地小吃。")),
            (2, "上午", Activity("成都大熊猫繁育研究基地", "自然风景", "主要自然体验。")),
            (2, "下午", Activity("儿童主题公园", "亲子活动", "普通亲子活动。")),
            (2, "傍晚", Activity("东方明珠广播电视塔", "城市地标", "代表城市天际线。")),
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
            ["成都博物馆", "成都大熊猫繁育研究基地", "东方明珠广播电视塔"],
        )
        self.assertEqual(
            [place.order for place in response.map_presentation.places],
            [1, 2, 3],
        )
        self.assertEqual(response.map_presentation.places[-1].motif, "urban_landmark")
        self.assertEqual(len(response.map_presentation.overlays), 2)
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
