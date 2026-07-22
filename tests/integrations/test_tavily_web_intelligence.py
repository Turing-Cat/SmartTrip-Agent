from datetime import date, datetime, timezone
import unittest
import urllib.error
from unittest.mock import patch

from backend.domain.models import TravelRequirement
from backend.integrations.web_intelligence import (
    TavilyConfigurationError,
    TavilyDataError,
    TavilyWebTravelIntelligence,
)


class TavilyWebTravelIntelligenceTests(unittest.TestCase):
    def test_malformed_results_fail_with_stable_data_error(self) -> None:
        adapter = TavilyWebTravelIntelligence(
            api_key="tvly-secret",
            http_post=lambda _url, _headers, _body: {"results": "not-a-list"},
            sleeper=lambda _seconds: None,
        )

        with self.assertRaisesRegex(TavilyDataError, "malformed results"):
            adapter.collect(_requirement())

    def test_timeout_retries_once_then_remains_a_timeout(self) -> None:
        attempts = 0
        sleeps: list[float] = []

        def timeout_post(_url, _headers, _body):
            nonlocal attempts
            attempts += 1
            raise TimeoutError("provider timeout")

        adapter = TavilyWebTravelIntelligence(
            api_key="tvly-secret",
            http_post=timeout_post,
            max_retries=1,
            sleeper=sleeps.append,
        )

        with self.assertRaises(TimeoutError):
            adapter.collect(_requirement())

        self.assertEqual(attempts, 2)
        self.assertEqual(sleeps, [0.5])

    def test_transient_request_failure_is_retried(self) -> None:
        calls = 0
        sleeps: list[float] = []

        def flaky_post(_url, _headers, _body):
            nonlocal calls
            calls += 1
            if calls == 1:
                raise OSError("temporary network failure")
            return {"results": []}

        TavilyWebTravelIntelligence(
            api_key="tvly-secret",
            http_post=flaky_post,
            max_retries=1,
            sleeper=sleeps.append,
        ).collect(_requirement())

        self.assertEqual(calls, 6)
        self.assertEqual(sleeps, [0.5])

    def test_http_quota_error_retains_status_after_retries_are_exhausted(self) -> None:
        quota_error = urllib.error.HTTPError(
            "https://api.tavily.com/search",
            429,
            "Too Many Requests",
            hdrs=None,
            fp=None,
        )
        adapter = TavilyWebTravelIntelligence(
            api_key="tvly-secret",
            max_retries=0,
            sleeper=lambda _seconds: None,
        )

        with patch("urllib.request.urlopen", side_effect=quota_error):
            with self.assertRaisesRegex(TavilyDataError, "429"):
                adapter.collect(_requirement())

    def test_collect_uses_focused_queries_retains_sources_and_exact_weather_dates(self) -> None:
        calls: list[tuple[str, dict[str, str], dict[str, object]]] = []

        def fake_post(url, headers, body):
            calls.append((url, headers, body))
            query = str(body["query"])
            if "天气预报" in query:
                return {
                    "results": [
                        {
                            "title": "成都天气预报",
                            "url": "https://www.nmc.cn/weather/chengdu",
                            "content": "2026-08-01 成都 小雨 24℃至30℃；2026-08-02 成都 多云 25℃至32℃",
                            "score": 0.91,
                            "published_date": "2026-07-31",
                        }
                    ]
                }
            return {
                "results": [
                    {
                        "title": "宽窄巷子 - 成都文旅",
                        "url": "https://cdwglj.chengdu.gov.cn/kuanzhai",
                        "content": "宽窄巷子保留清代街巷格局，适合历史文化步行体验。",
                        "score": 0.88,
                    }
                ],
                "answer": "这个模型生成字段不能作为证据",
            }

        adapter = TavilyWebTravelIntelligence(
            api_key="tvly-secret",
            http_post=fake_post,
            sleeper=lambda _seconds: None,
            clock=lambda: datetime(2026, 7, 31, tzinfo=timezone.utc),
        )
        requirement = _requirement()

        first = adapter.collect(requirement)
        second = adapter.collect(requirement)

        self.assertIs(first, second)
        self.assertEqual(len(calls), 5)
        self.assertTrue(all(call[1]["Authorization"] == "Bearer tvly-secret" for call in calls))
        self.assertTrue(all(call[2]["include_answer"] is False for call in calls))
        self.assertTrue(any("官方" in str(call[2]["query"]) for call in calls))
        self.assertTrue(any("美食" in str(call[2]["query"]) for call in calls))
        self.assertEqual(first.recommendations[0].name, "宽窄巷子")
        self.assertEqual(first.recommendations[0].sources[0].source_type, "official")
        self.assertEqual(
            [forecast.forecast_date for forecast in first.weather_coverage.forecasts],
            [date(2026, 8, 1), date(2026, 8, 2)],
        )
        self.assertEqual(first.weather_gaps, ())
        self.assertEqual(first.query_count, 5)

    def test_queries_keep_original_preference_text_and_normalized_tags(self) -> None:
        calls: list[str] = []

        def fake_post(_url, _headers, body):
            calls.append(str(body["query"]))
            return {"results": []}

        requirement = TravelRequirement(
            destination="成都",
            days=2,
            travelers=2,
            budget=5000,
            preferences=("美食",),
            original_preferences=("想吃苍蝇馆子，不要网红店",),
            pace="轻松",
            start_date=date(2026, 8, 1),
        )

        TavilyWebTravelIntelligence(
            api_key="tvly-secret",
            http_post=fake_post,
            sleeper=lambda _seconds: None,
        ).collect(requirement)

        self.assertTrue(any("想吃苍蝇馆子，不要网红店" in query for query in calls))
        self.assertTrue(any("美食" in query for query in calls))

    def test_undated_weather_does_not_create_coverage(self) -> None:
        def fake_post(_url, _headers, body):
            if "天气预报" in str(body["query"]):
                return {
                    "results": [
                        {
                            "title": "成都天气",
                            "url": "https://example.com/weather",
                            "content": "成都未来天气晴朗，适合出行。",
                            "score": 0.8,
                        }
                    ]
                }
            return {"results": []}

        result = TavilyWebTravelIntelligence(
            api_key="tvly-secret",
            http_post=fake_post,
            sleeper=lambda _seconds: None,
        ).collect(_requirement())

        self.assertEqual(result.weather_coverage.forecasts, ())
        self.assertEqual([gap.forecast_date for gap in result.weather_gaps], [date(2026, 8, 1), date(2026, 8, 2)])
        self.assertTrue(all("缺少精确日期" in gap.reason for gap in result.weather_gaps))

    def test_exact_date_weather_without_publication_context_is_ignored(self) -> None:
        def fake_post(_url, _headers, body):
            if "天气预报" not in str(body["query"]):
                return {"results": []}
            return {
                "results": [
                    {
                        "title": "成都天气",
                        "url": "https://www.nmc.cn/weather/chengdu",
                        "content": "2026-08-01 成都 晴 24℃至31℃",
                        "score": 0.9,
                    }
                ]
            }

        result = TavilyWebTravelIntelligence(
            api_key="tvly-secret",
            http_post=fake_post,
            sleeper=lambda _seconds: None,
        ).collect(_requirement())

        self.assertEqual(result.weather_coverage.forecasts, ())
        self.assertIn("发布时间", result.weather_gaps[0].reason)

    def test_stale_published_weather_is_ignored(self) -> None:
        def fake_post(_url, _headers, body):
            if "天气预报" not in str(body["query"]):
                return {"results": []}
            return {
                "results": [
                    {
                        "title": "成都天气",
                        "url": "https://www.nmc.cn/weather/chengdu",
                        "content": "2026-08-01 成都 晴 24℃至31℃",
                        "score": 0.9,
                        "published_date": "2026-06-01",
                    }
                ]
            }

        result = TavilyWebTravelIntelligence(
            api_key="tvly-secret",
            http_post=fake_post,
            sleeper=lambda _seconds: None,
            clock=lambda: datetime(2026, 7, 22, tzinfo=timezone.utc),
        ).collect(_requirement())

        self.assertEqual(result.weather_coverage.forecasts, ())
        self.assertIn("发布时间", result.weather_gaps[0].reason)

    def test_missing_key_has_clear_configuration_error(self) -> None:
        with self.assertRaisesRegex(TavilyConfigurationError, "TAVILY_API_KEY"):
            TavilyWebTravelIntelligence(api_key="")

    def test_equally_authoritative_conflicting_weather_becomes_a_gap(self) -> None:
        def fake_post(_url, _headers, body):
            if "天气预报" not in str(body["query"]):
                return {"results": []}
            return {
                "results": [
                    {
                        "title": "官方预报甲",
                        "url": "https://a.gov.cn/weather",
                        "content": "2026-08-01 成都 晴 24℃至31℃",
                        "score": 0.9,
                        "published_date": "2026-07-31",
                    },
                    {
                        "title": "官方预报乙",
                        "url": "https://b.gov.cn/weather",
                        "content": "2026-08-01 成都 暴雨 22℃至26℃",
                        "score": 0.8,
                        "published_date": "2026-07-31",
                    },
                ]
            }

        result = TavilyWebTravelIntelligence(
            api_key="tvly-secret",
            http_post=fake_post,
            sleeper=lambda _seconds: None,
            clock=lambda: datetime(2026, 7, 31, tzinfo=timezone.utc),
        ).collect(_requirement())

        self.assertNotIn(date(2026, 8, 1), [item.forecast_date for item in result.weather_coverage.forecasts])
        self.assertIn("互相冲突", result.weather_gaps[0].reason)


def _requirement() -> TravelRequirement:
    return TravelRequirement(
        destination="成都",
        days=2,
        travelers=2,
        budget=5000,
        preferences=("美食", "历史文化"),
        pace="轻松",
        start_date=date(2026, 8, 1),
    )
