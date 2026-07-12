import subprocess
import sys
import unittest
from datetime import date

from smarttrip_agent.demo import chengdu_demo_requirement
from smarttrip_agent.models import (
    Activity,
    CostEstimate,
    CostRange,
    StaySegment,
    StructuredTravelPlan,
    TimeBlock,
    TravelDay,
    TravelRequirement,
)
from smarttrip_agent.providers import DemoPlanningProvider
from smarttrip_agent.travel_data import (
    AmapConfigurationError,
    AmapDataError,
    AmapTravelDataProvider,
)


class AmapTravelDataTests(unittest.TestCase):
    def test_amap_provider_fetches_weather_pois_hotels_and_distances(self):
        calls: list[tuple[str, dict[str, str]]] = []

        def fake_http_get(url: str, params: dict[str, str]):
            calls.append((url, params))
            if url.endswith("/v3/geocode/geo"):
                return {
                    "status": "1",
                    "geocodes": [
                        {
                            "city": "成都市",
                            "adcode": "510100",
                            "location": "104.066541,30.572269",
                        }
                    ],
                }
            if url.endswith("/v3/weather/weatherInfo"):
                return {
                    "status": "1",
                    "forecasts": [
                        {
                            "city": "成都市",
                            "adcode": "510100",
                            "reporttime": "2026-07-08 10:00:00",
                            "casts": [
                                {
                                    "dayweather": "多云",
                                    "daytemp": "28",
                                }
                            ],
                        }
                    ],
                }
            if url.endswith("/v3/place/text"):
                keyword = params["keywords"]
                return {
                    "status": "1",
                    "pois": [
                        {
                            "name": keyword,
                            "address": f"{keyword}地址",
                            "location": "104.080000,30.660000",
                            "type": "风景名胜",
                        }
                    ],
                }
            if url.endswith("/v3/distance"):
                return {
                    "status": "1",
                    "results": [
                        {
                            "origin_id": "1",
                            "dest_id": "1",
                            "distance": "1800",
                        }
                    ],
                }
            raise AssertionError(f"unexpected URL: {url}")

        requirement = chengdu_demo_requirement()
        plan = DemoPlanningProvider().create_plan(requirement)
        provider = AmapTravelDataProvider(
            api_key="test-key",
            http_get=fake_http_get,
            request_interval_seconds=0,
        )

        data = provider.collect(requirement, plan)

        self.assertEqual(data.city, "成都市")
        self.assertEqual(data.adcode, "510100")
        self.assertEqual(data.weather.weather, "多云")
        self.assertTrue(data.activity_pois)
        self.assertTrue(data.restaurant_pois)
        self.assertTrue(data.hotel_candidates)
        self.assertTrue(data.distance_estimates)
        self.assertIn("营业时间", data.opening_hours_gap)

        requested_urls = [url for url, _params in calls]
        self.assertIn("https://restapi.amap.com/v3/geocode/geo", requested_urls)
        self.assertIn("https://restapi.amap.com/v3/weather/weatherInfo", requested_urls)
        self.assertIn("https://restapi.amap.com/v3/place/text", requested_urls)
        self.assertIn("https://restapi.amap.com/v3/distance", requested_urls)
        for _url, params in calls:
            self.assertEqual(params["key"], "test-key")

    def test_amap_provider_skips_transport_and_rest_activities_for_poi_distance_chain(self):
        place_keywords: list[str] = []

        def fake_http_get(url: str, params: dict[str, str]):
            if url.endswith("/v3/geocode/geo"):
                return {
                    "status": "1",
                    "geocodes": [{"city": "拉萨市", "adcode": "540100"}],
                }
            if url.endswith("/v3/weather/weatherInfo"):
                return {
                    "status": "1",
                    "forecasts": [
                        {
                            "city": "拉萨市",
                            "reporttime": "2026-07-09 10:00:00",
                            "casts": [{"dayweather": "多云", "daytemp": "26"}],
                        }
                    ],
                }
            if url.endswith("/v3/place/text"):
                keyword = params["keywords"]
                place_keywords.append(keyword)
                return {
                    "status": "1",
                    "pois": [
                        {
                            "name": keyword,
                            "address": f"{keyword}地址",
                            "location": "91.130000,29.650000",
                            "type": "风景名胜",
                        }
                    ],
                }
            if url.endswith("/v3/distance"):
                raise AssertionError(
                    "only one real activity POI should avoid distance calls"
                )
            raise AssertionError(f"unexpected URL: {url}")

        plan = StructuredTravelPlan(
            stay_segments=(
                StaySegment(
                    travel_anchor="西藏",
                    lodging_base="八廓街周边",
                    days=(
                        TravelDay(
                            number=1,
                            theme="抵达与适应",
                            time_blocks=(
                                TimeBlock(
                                    name="上午",
                                    main_activity=Activity(
                                        name="抵达拉萨",
                                        kind="交通住宿",
                                        rationale="抵达后入住酒店，适应高原。",
                                    ),
                                ),
                                TimeBlock(
                                    name="下午",
                                    main_activity=Activity(
                                        name="西藏博物馆",
                                        kind="历史文化",
                                        rationale="了解西藏历史文化。",
                                    ),
                                ),
                                TimeBlock(
                                    name="晚上",
                                    main_activity=Activity(
                                        name="酒店休息",
                                        kind="交通住宿",
                                        rationale="避免高反，早点休息。",
                                    ),
                                ),
                            ),
                        ),
                    ),
                ),
            ),
            budget_estimate="约 6000-7000 元",
            cost_estimate=CostEstimate(
                categories=(
                    CostRange(category="住宿", low=2000, high=2400),
                    CostRange(category="餐饮", low=1200, high=1500),
                    CostRange(category="门票活动", low=1000, high=1200),
                )
            ),
        )
        provider = AmapTravelDataProvider(
            api_key="test-key",
            http_get=fake_http_get,
            request_interval_seconds=0,
        )
        requirement = TravelRequirement(
            destination="西藏",
            days=1,
            travelers=3,
            budget=7000,
            preferences=("历史文化", "自然风景"),
            pace="标准",
            start_date=date(2026, 7, 15),
        )

        data = provider.collect(requirement, plan)

        self.assertEqual(
            tuple(poi.name for poi in data.activity_pois),
            ("西藏博物馆",),
        )
        self.assertNotIn("抵达拉萨", place_keywords)
        self.assertNotIn("酒店休息", place_keywords)

    def test_amap_provider_prioritizes_major_overview_places_and_keeps_plan_names(self):
        activity_names = (
            "锦里小吃街",
            "春熙路商圈",
            "成都博物馆",
            "成都大熊猫繁育研究基地",
            "杜甫草堂博物馆",
            "人民公园",
            "儿童陶艺体验馆",
            "奎星楼夜市",
        )
        activity_kinds = (
            "美食",
            "购物",
            "历史文化",
            "自然风景",
            "历史文化",
            "本地体验",
            "亲子友好",
            "夜生活",
        )
        place_keywords: list[str] = []

        def fake_http_get(url: str, params: dict[str, str]):
            if url.endswith("/v3/geocode/geo"):
                return {"status": "1", "geocodes": [{"city": "成都市", "adcode": "510100"}]}
            if url.endswith("/v3/weather/weatherInfo"):
                return {
                    "status": "1",
                    "forecasts": [{"city": "成都市", "reporttime": "2026-07-11", "casts": []}],
                }
            if url.endswith("/v3/place/text"):
                keyword = params["keywords"]
                place_keywords.append(keyword)
                return {
                    "status": "1",
                    "pois": [{
                        "name": keyword.removeprefix("成都") + "（高德名称）",
                        "address": "地址",
                        "location": "104.08,30.66",
                        "type": "风景名胜",
                    }],
                }
            if url.endswith("/v3/distance"):
                return {"status": "1", "results": [{"distance": "1800"}]}
            raise AssertionError(f"unexpected URL: {url}")

        plan = StructuredTravelPlan(
            stay_segments=(
                StaySegment(
                    travel_anchor="成都",
                    lodging_base="春熙路周边",
                    days=(
                        TravelDay(
                            number=1,
                            theme="总览地点测试",
                            time_blocks=tuple(
                                TimeBlock(
                                    name=f"时段 {index}",
                                    main_activity=Activity(name, kind, "测试活动。"),
                                )
                                for index, (name, kind) in enumerate(
                                    zip(activity_names, activity_kinds), start=1
                                )
                            ),
                        ),
                    ),
                ),
            ),
            budget_estimate="约 3000 元",
        )
        provider = AmapTravelDataProvider(
            api_key="test-key",
            http_get=fake_http_get,
            request_interval_seconds=0,
        )
        requirement = TravelRequirement(
            destination="成都",
            days=1,
            travelers=2,
            budget=3000,
            preferences=("历史文化", "自然风景"),
            pace="轻松",
            start_date=date(2026, 7, 15),
        )

        data = provider.collect(requirement, plan)

        self.assertEqual(
            tuple(poi.name for poi in data.activity_pois),
            (
                "成都博物馆",
                "成都大熊猫繁育研究基地",
                "杜甫草堂博物馆",
                "人民公园",
            ),
        )
        self.assertNotIn("锦里小吃街", place_keywords)
        self.assertNotIn("春熙路商圈", place_keywords)
        self.assertNotIn("奎星楼夜市", place_keywords)
        self.assertNotIn("儿童陶艺体验馆", place_keywords)

    def test_missing_amap_key_has_clear_configuration_error(self):
        with self.assertRaisesRegex(AmapConfigurationError, "AMAP_KEY"):
            AmapTravelDataProvider.from_env(env={})

    def test_amap_error_status_becomes_data_error(self):
        def fake_http_get(url: str, params: dict[str, str]):
            return {
                "status": "0",
                "info": "INVALID_USER_KEY",
            }

        provider = AmapTravelDataProvider(
            api_key="bad-key",
            http_get=fake_http_get,
            request_interval_seconds=0,
        )
        plan = DemoPlanningProvider().create_plan(chengdu_demo_requirement())

        with self.assertRaisesRegex(AmapDataError, "INVALID_USER_KEY"):
            provider.collect(chengdu_demo_requirement(), plan)

    def test_amap_qps_limit_is_retried_before_failing(self):
        responses_by_url = {
            "/v3/geocode/geo": [
                {
                    "status": "0",
                    "info": "CUQPS_HAS_EXCEEDED_THE_LIMIT",
                },
                {
                    "status": "1",
                    "geocodes": [
                        {
                            "city": "成都市",
                            "adcode": "510100",
                        }
                    ],
                },
            ],
            "/v3/weather/weatherInfo": [
                {
                    "status": "1",
                    "forecasts": [
                        {
                            "city": "成都市",
                            "reporttime": "2026-07-08 10:00:00",
                            "casts": [
                                {
                                    "dayweather": "多云",
                                    "daytemp": "28",
                                }
                            ],
                        }
                    ],
                }
            ],
            "/v3/place/text": [
                {
                    "status": "1",
                    "pois": [
                        {
                            "name": "测试 POI",
                            "address": "测试地址",
                            "location": "104.080000,30.660000",
                            "type": "风景名胜",
                        }
                    ],
                }
            ],
            "/v3/distance": [
                {
                    "status": "1",
                    "results": [
                        {
                            "distance": "1800",
                        }
                    ],
                }
            ],
        }
        sleeps: list[float] = []

        def fake_http_get(url: str, params: dict[str, str]):
            for suffix, responses in responses_by_url.items():
                if url.endswith(suffix):
                    if len(responses) > 1:
                        return responses.pop(0)
                    return responses[0]
            raise AssertionError(f"unexpected URL: {url}")

        provider = AmapTravelDataProvider(
            api_key="test-key",
            http_get=fake_http_get,
            request_interval_seconds=0,
            retry_sleep_seconds=0.5,
            sleeper=sleeps.append,
        )
        plan = DemoPlanningProvider().create_plan(chengdu_demo_requirement())

        data = provider.collect(chengdu_demo_requirement(), plan)

        self.assertEqual(data.adcode, "510100")
        self.assertIn(0.5, sleeps)

    def test_cli_amap_travel_data_without_key_fails_without_traceback(self):
        completed = subprocess.run(
            [sys.executable, "main.py", "--travel-data", "amap"],
            capture_output=True,
            text=True,
            env={"SMARTTRIP_SKIP_DOTENV": "1"},
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("AMAP_KEY", completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)


if __name__ == "__main__":
    unittest.main()
