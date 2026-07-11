from __future__ import annotations

from datetime import date
import unittest

from smarttrip_agent.api.presenters import _map_presentation_from_result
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


if __name__ == "__main__":
    unittest.main()
