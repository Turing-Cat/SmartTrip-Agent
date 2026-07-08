import subprocess
import sys
import unittest

from smarttrip_agent.demo import chengdu_demo_requirement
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
