from __future__ import annotations

import unittest

from backend.domain.models import PlaceReference
from backend.integrations.route_tool import AmapRouteIntelligenceTool
from backend.integrations.travel_data import AmapDataError, AmapTravelDataProvider


class RouteToolTests(unittest.TestCase):
    def test_resolves_contextual_places_and_returns_cached_driving_evidence(self) -> None:
        calls: list[str] = []

        def fake_http_get(url: str, params: dict[str, str]):
            calls.append(url)
            if url.endswith("/v3/place/text"):
                name = params["keywords"]
                return {
                    "status": "1",
                    "pois": [{
                        "name": name,
                        "address": f"{name}地址",
                        "location": "104.08,30.66" if name == "宽窄巷子" else "104.10,30.65",
                        "adcode": "510100",
                    }],
                }
            if url.endswith("/v3/direction/driving"):
                return {
                    "status": "1",
                    "route": {"paths": [{"distance": "3200", "duration": "900", "polyline": "a;b"}]},
                }
            raise AssertionError(f"unexpected endpoint: {url}")

        tool = AmapRouteIntelligenceTool(_provider(fake_http_get), max_route_queries=2)
        origin = PlaceReference(name="宽窄巷子", context="成都")
        destination = PlaceReference(name="人民公园", context="成都")

        first = tool.route(origin, destination, "driving")
        second = tool.route(origin, destination, "driving")

        self.assertTrue(first.available)
        self.assertEqual(first.distance_meters, 3200)
        self.assertEqual(first.duration_seconds, 900)
        self.assertEqual(first.polyline, "a;b")
        self.assertEqual(first.origin.adcode, "510100")
        self.assertIs(first, second)
        self.assertEqual(tool.queries_used, 1)
        self.assertEqual(calls.count("https://restapi.amap.com/v3/direction/driving"), 1)

    def test_ambiguous_place_returns_gap_without_route_call(self) -> None:
        calls: list[str] = []

        def fake_http_get(url: str, params: dict[str, str]):
            calls.append(url)
            return {
                "status": "1",
                "pois": [
                    {"name": "同名景点", "address": "甲", "location": "1,1", "adcode": "1"},
                    {"name": "同名景点", "address": "乙", "location": "2,2", "adcode": "2"},
                ],
            }

        evidence = AmapRouteIntelligenceTool(_provider(fake_http_get)).route(
            PlaceReference("同名景点", "成都"),
            PlaceReference("人民公园", "成都"),
            "transit",
        )

        self.assertFalse(evidence.available)
        self.assertIn("歧义", evidence.data_gap)
        self.assertFalse(any("direction" in call for call in calls))

    def test_prefers_one_exact_contextual_place_match(self) -> None:
        def fake_http_get(url: str, params: dict[str, str]):
            if url.endswith("/v3/place/text"):
                if params["keywords"] == "成都宽窄巷子":
                    return {
                        "status": "1",
                        "pois": [
                            {"name": "宽窄巷子", "address": "青羊区", "location": "104.05,30.67", "adcode": "510105"},
                            {"name": "宽窄巷子东广场", "address": "青羊区", "location": "104.06,30.67", "adcode": "510105"},
                        ],
                    }
                return {
                    "status": "1",
                    "pois": [{"name": "锦里古街", "address": "武侯区", "location": "104.05,30.64", "adcode": "510107"}],
                }
            if url.endswith("/v3/direction/driving"):
                return {
                    "status": "1",
                    "route": {"paths": [{"distance": "3600", "duration": "900"}]},
                }
            raise AssertionError(f"unexpected endpoint: {url}")

        evidence = AmapRouteIntelligenceTool(_provider(fake_http_get)).route(
            PlaceReference("成都宽窄巷子", "成都"),
            PlaceReference("成都锦里古街", "成都"),
            "driving",
        )

        self.assertTrue(evidence.available)
        self.assertEqual(evidence.origin.name, "宽窄巷子")

    def test_reuses_place_resolution_when_route_mode_changes(self) -> None:
        place_calls: list[str] = []

        def fake_http_get(url: str, params: dict[str, str]):
            if url.endswith("/v3/place/text"):
                place_calls.append(params["keywords"])
                return {
                    "status": "1",
                    "pois": [{"name": params["keywords"], "address": "地址", "location": "1,1", "adcode": "1"}],
                }
            if url.endswith("/v3/direction/transit/integrated"):
                return {"status": "1", "route": {"transits": []}}
            if url.endswith("/v3/direction/driving"):
                return {"status": "1", "route": {"paths": [{"distance": "1000", "duration": "600"}]}}
            raise AssertionError(f"unexpected endpoint: {url}")

        tool = AmapRouteIntelligenceTool(_provider(fake_http_get), max_route_queries=2)
        origin = PlaceReference("景点甲", "成都")
        destination = PlaceReference("景点乙", "成都")

        tool.route(origin, destination, "transit")
        tool.route(origin, destination, "driving")

        self.assertEqual(place_calls, ["景点甲", "景点乙"])

    def test_no_route_and_budget_exhaustion_are_honest_gaps(self) -> None:
        def fake_http_get(url: str, params: dict[str, str]):
            if url.endswith("/v3/place/text"):
                return {"status": "1", "pois": [{"name": params["keywords"], "address": "地址", "location": "1,1", "adcode": "1"}]}
            if url.endswith("/v3/direction/transit/integrated"):
                return {"status": "1", "route": {"transits": []}}
            raise AssertionError(f"unexpected endpoint: {url}")

        tool = AmapRouteIntelligenceTool(_provider(fake_http_get), max_route_queries=1)
        first = tool.route(PlaceReference("甲", "成都"), PlaceReference("乙", "成都"), "transit")
        second = tool.route(PlaceReference("丙", "成都"), PlaceReference("丁", "成都"), "transit")

        self.assertFalse(first.available)
        self.assertIn("未返回", first.data_gap)
        self.assertFalse(second.available)
        self.assertIn("额度", second.data_gap)

    def test_provider_failure_is_not_rewritten_as_a_gap(self) -> None:
        def fake_http_get(url: str, params: dict[str, str]):
            return {"status": "0", "info": "INVALID_USER_KEY"}

        with self.assertRaisesRegex(AmapDataError, "INVALID_USER_KEY"):
            AmapRouteIntelligenceTool(_provider(fake_http_get)).route(
                PlaceReference("宽窄巷子", "成都"),
                PlaceReference("人民公园", "成都"),
                "driving",
            )


def _provider(http_get):
    return AmapTravelDataProvider(api_key="test-key", http_get=http_get, request_interval_seconds=0)


if __name__ == "__main__":
    unittest.main()
