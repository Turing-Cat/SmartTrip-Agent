"""Source-linked destination and weather research backed by Tavily Search."""

from __future__ import annotations

import json
import logging
import os
import re
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlparse

from backend.domain.models import (
    DestinationRecommendation,
    SourceProvenance,
    TravelRequirement,
    WeatherCoverage,
    WeatherEvidenceGap,
    WeatherForecast,
    WebTravelIntelligenceResult,
)


logger = logging.getLogger(__name__)
HttpPost = Callable[[str, dict[str, str], dict[str, object]], dict[str, object]]
Sleeper = Callable[[float], None]
Clock = Callable[[], datetime]

_OFFICIAL_DOMAINS = (".gov.cn", "nmc.cn", "cma.gov.cn")
_INSTITUTION_HINTS = ("museum", "museums", "org.cn", "edu.cn")
_WEATHER_WORDS = ("暴雨", "大雨", "中雨", "小雨", "阵雨", "雷雨", "大雪", "中雪", "小雪", "多云", "阴", "晴")
_MAX_WEATHER_SOURCE_AGE_DAYS = 7


@dataclass(frozen=True)
class _ParsedWeather:
    condition: str
    low_temperature: str
    high_temperature: str

    @property
    def signature(self) -> tuple[str, str, str]:
        return self.condition, self.low_temperature, self.high_temperature


class TavilyConfigurationError(RuntimeError):
    pass


class TavilyDataError(RuntimeError):
    pass


class _TavilyRetryableError(RuntimeError):
    pass


class DemoWebTravelIntelligence:
    """Deterministic offline adapter used by Demo Mode and ordinary tests."""

    def collect(self, requirement: TravelRequirement) -> WebTravelIntelligenceResult:
        coverage = WeatherCoverage(
            city=requirement.destination,
            adcode="demo",
            report_time="",
            forecasts=(),
        )
        return WebTravelIntelligenceResult(
            recommendations=(),
            weather_coverage=coverage,
            weather_gaps=tuple(
                WeatherEvidenceGap(
                    requirement.start_date + timedelta(days=offset),
                    "演示模式不提供实时天气证据。",
                )
                for offset in range(requirement.days)
            ),
            query_count=0,
            elapsed_ms=0,
        )


class TavilyWebTravelIntelligence:
    """Bounded Tavily adapter; callers never depend on provider response fields."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.tavily.com",
        http_post: HttpPost | None = None,
        timeout_seconds: float = 12.0,
        max_results: int = 5,
        search_depth: str = "basic",
        max_retries: int = 1,
        sleeper: Sleeper | None = None,
        clock: Clock | None = None,
    ) -> None:
        if not api_key:
            raise TavilyConfigurationError(
                "Missing TAVILY_API_KEY. Set it for Real API Mode."
            )
        if max_results < 1:
            raise TavilyConfigurationError("TAVILY_MAX_RESULTS must be positive.")
        if search_depth not in {"basic", "advanced", "fast", "ultra-fast"}:
            raise TavilyConfigurationError("Unsupported Tavily search depth.")
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds
        self._max_results = max_results
        self._search_depth = search_depth
        self._max_retries = max_retries
        self._sleeper = sleeper or time.sleep
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._http_post = http_post or self._urllib_post
        self._cache: dict[tuple[object, ...], WebTravelIntelligenceResult] = {}

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> "TavilyWebTravelIntelligence":
        values = env if env is not None else os.environ
        return cls(
            api_key=values.get("TAVILY_API_KEY", ""),
            base_url=values.get("TAVILY_BASE_URL", "https://api.tavily.com"),
            timeout_seconds=float(values.get("TAVILY_TIMEOUT_SECONDS", "12")),
            max_results=int(values.get("TAVILY_MAX_RESULTS", "5")),
            search_depth=values.get("TAVILY_SEARCH_DEPTH", "basic"),
            max_retries=int(values.get("TAVILY_MAX_RETRIES", "1")),
        )

    def collect(self, requirement: TravelRequirement) -> WebTravelIntelligenceResult:
        key = (
            requirement.destination,
            requirement.start_date,
            requirement.days,
            requirement.preferences,
            requirement.original_preferences,
        )
        cached = self._cache.get(key)
        if cached is not None:
            logger.info("agent.provider.tavily.cache_hit destination=%s", requirement.destination)
            return cached

        started = time.perf_counter()
        retrieved_at = self._clock().isoformat()
        queries = _focused_queries(requirement)
        responses = [self._search(query) for query in queries]
        sources = [
            source
            for response in responses[:4]
            for source in _sources_from_response(response, retrieved_at)
        ]
        recommendations = _recommendations_from_sources(sources)
        weather_sources = _sources_from_response(responses[4], retrieved_at)
        coverage, gaps = _weather_from_sources(requirement, weather_sources)
        result = WebTravelIntelligenceResult(
            recommendations=recommendations,
            weather_coverage=coverage,
            weather_gaps=gaps,
            query_count=len(queries),
            elapsed_ms=int((time.perf_counter() - started) * 1000),
        )
        self._cache[key] = result
        logger.info(
            "agent.provider.tavily.collection_completed destination=%s queries=%s recommendations=%s forecast_days=%s gaps=%s elapsed_ms=%s",
            requirement.destination,
            result.query_count,
            len(result.recommendations),
            len(result.weather_coverage.forecasts),
            len(result.weather_gaps),
            result.elapsed_ms,
        )
        return result

    def _search(self, query: str) -> dict[str, object]:
        body: dict[str, object] = {
            "query": query,
            "search_depth": self._search_depth,
            "max_results": self._max_results,
            "include_answer": False,
            "include_raw_content": False,
            "country": "china",
        }
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        for attempt in range(self._max_retries + 1):
            try:
                response = self._http_post(f"{self._base_url}/search", headers, body)
                if not isinstance(response.get("results"), list):
                    raise TavilyDataError("Tavily Search returned malformed results.")
                return response
            except TimeoutError:
                if attempt >= self._max_retries:
                    raise
                self._sleeper(0.5 * (attempt + 1))
            except _TavilyRetryableError as exc:
                if attempt >= self._max_retries:
                    raise TavilyDataError(str(exc)) from exc
                self._sleeper(0.5 * (attempt + 1))
            except TavilyDataError:
                raise
            except Exception as exc:
                if attempt >= self._max_retries:
                    raise TavilyDataError("Tavily Search request failed.") from exc
                self._sleeper(0.5 * (attempt + 1))
        raise AssertionError("unreachable")

    def _urllib_post(
        self,
        url: str,
        headers: dict[str, str],
        body: dict[str, object],
    ) -> dict[str, object]:
        request = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self._timeout_seconds) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code in {429, 500, 502, 503, 504}:
                raise _TavilyRetryableError(
                    f"Tavily Search returned retryable HTTP {exc.code}."
                ) from exc
            raise TavilyDataError(f"Tavily Search returned HTTP {exc.code}.") from exc
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                raise TimeoutError("Tavily Search timed out.") from exc
            raise TavilyDataError("Tavily Search could not be reached.") from exc
        except json.JSONDecodeError as exc:
            raise TavilyDataError("Tavily Search returned invalid JSON.") from exc
        if not isinstance(payload, dict):
            raise TavilyDataError("Tavily Search returned a malformed payload.")
        return payload


def _focused_queries(requirement: TravelRequirement) -> tuple[str, ...]:
    destination = requirement.destination
    year = requirement.start_date.year
    tags = "、".join(requirement.preferences) or "经典旅行"
    preference_text = "、".join(requirement.original_preferences or requirement.preferences)
    end_date = requirement.start_date + timedelta(days=requirement.days - 1)
    return (
        f"{destination} {year} 官方文旅 最值得去的旅游景点 推荐 理由",
        f"{destination} {year} 原始旅行偏好 {preference_text} 偏好标签 {tags} 旅游地点 推荐 理由",
        f"{destination} {year} 当地人体验 美食 文化 自然 推荐",
        f"{destination} {year} 景点 闭馆 施工 预约 限流 最新通知",
        f"{destination} {requirement.start_date.isoformat()} 至 {end_date.isoformat()} 天气预报",
    )


def _sources_from_response(
    response: dict[str, object],
    retrieved_at: str,
) -> tuple[SourceProvenance, ...]:
    raw_results = response.get("results")
    if not isinstance(raw_results, list):
        return ()
    sources: list[SourceProvenance] = []
    for result in raw_results:
        if not isinstance(result, dict):
            continue
        title = _text(result.get("title"))
        url = _text(result.get("url"))
        content = _text(result.get("content"))
        if not title or not _safe_http_url(url) or not content:
            continue
        score = result.get("score")
        sources.append(
            SourceProvenance(
                title=title,
                url=url,
                excerpt=content[:500],
                retrieved_at=retrieved_at,
                relevance_score=float(score) if isinstance(score, (int, float)) else None,
                published_at=_text(result.get("published_date")) or None,
                source_type=_source_type(url),
            )
        )
    return tuple(sorted(sources, key=_source_rank, reverse=True))


def _recommendations_from_sources(
    sources: list[SourceProvenance],
) -> tuple[DestinationRecommendation, ...]:
    recommendations: list[DestinationRecommendation] = []
    seen: set[tuple[str, str]] = set()
    for source in sorted(sources, key=_source_rank, reverse=True):
        name = re.split(r"\s*[-—|_]\s*", source.title, maxsplit=1)[0].strip()
        identity = (re.sub(r"\s+", "", name).casefold(), urlparse(source.url).netloc.casefold())
        if not name or identity in seen:
            continue
        seen.add(identity)
        notice = source.excerpt if any(word in source.excerpt for word in ("闭馆", "施工", "预约", "限流")) else None
        recommendations.append(
            DestinationRecommendation(
                name=name,
                reason=source.excerpt,
                sources=(source,),
                access_notice=notice,
            )
        )
        if len(recommendations) == 8:
            break
    return tuple(recommendations)


def _weather_from_sources(
    requirement: TravelRequirement,
    sources: tuple[SourceProvenance, ...],
) -> tuple[WeatherCoverage, tuple[WeatherEvidenceGap, ...]]:
    forecasts: list[WeatherForecast] = []
    gaps: list[WeatherEvidenceGap] = []
    for offset in range(requirement.days):
        forecast_date = requirement.start_date + timedelta(days=offset)
        dated_candidates = [
            (source, parsed)
            for source in sources
            if (
                parsed := _parse_dated_weather(
                    source,
                    forecast_date,
                    requirement.destination,
                )
            ) is not None
        ]
        candidates = [
            (source, parsed)
            for source, parsed in dated_candidates
            if _is_fresh_weather_source(source)
        ]
        if not candidates:
            reason = (
                "天气来源缺少可用发布时间，或发布时间距抓取已超过 7 天。"
                if dated_candidates
                else "缺少精确日期且地点明确的天气来源。"
            )
            gaps.append(WeatherEvidenceGap(forecast_date, reason))
            continue
        best_authority = max(_source_authority(source) for source, _ in candidates)
        best = [
            (source, parsed)
            for source, parsed in candidates
            if _source_authority(source) == best_authority
        ]
        signatures = {parsed.signature for _, parsed in best}
        if len(signatures) > 1:
            gaps.append(WeatherEvidenceGap(forecast_date, "同等可信天气来源互相冲突。"))
            continue
        source, parsed_weather = best[0]
        forecasts.append(
            WeatherForecast(
                forecast_date=forecast_date,
                day_weather=parsed_weather.condition,
                night_weather=parsed_weather.condition,
                day_temperature=parsed_weather.high_temperature,
                night_temperature=parsed_weather.low_temperature,
                report_time=source.published_at or "",
                sources=(source,),
            )
        )
    report_time = max((item.report_time for item in forecasts), default="")
    return (
        WeatherCoverage(
            city=requirement.destination,
            adcode="web",
            report_time=report_time,
            forecasts=tuple(forecasts),
        ),
        tuple(gaps),
    )


def _parse_dated_weather(
    source: SourceProvenance,
    forecast_date: date,
    destination: str,
) -> _ParsedWeather | None:
    if destination not in source.excerpt:
        return None
    date_tokens = (
        forecast_date.isoformat(),
        f"{forecast_date.year}年{forecast_date.month}月{forecast_date.day}日",
        f"{forecast_date.month}月{forecast_date.day}日",
    )
    position = next((source.excerpt.find(token) for token in date_tokens if token in source.excerpt), -1)
    if position < 0:
        return None
    segment = re.split(r"[；;\n]", source.excerpt[position:], maxsplit=1)[0]
    weather = next((word for word in _WEATHER_WORDS if word in segment), "")
    temperatures = re.findall(r"-?\d+(?=\s*(?:℃|°C|度))", segment, flags=re.IGNORECASE)
    if not weather:
        return None
    low, high = (temperatures + ["", ""])[:2]
    if low and high and int(low) > int(high):
        low, high = high, low
    return _ParsedWeather(weather, low, high)


def _is_fresh_weather_source(source: SourceProvenance) -> bool:
    published = _iso_date(source.published_at)
    retrieved = _iso_date(source.retrieved_at)
    if published is None or retrieved is None:
        return False
    age_days = (retrieved - published).days
    return 0 <= age_days <= _MAX_WEATHER_SOURCE_AGE_DAYS


def _iso_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def _source_type(url: str) -> str:
    host = urlparse(url).netloc.casefold()
    if any(host == domain or host.endswith(domain) for domain in _OFFICIAL_DOMAINS):
        return "official"
    if any(hint in host for hint in _INSTITUTION_HINTS):
        return "institution"
    if host:
        return "editorial"
    return "other"


def _source_rank(source: SourceProvenance) -> tuple[int, float]:
    return _source_authority(source), source.relevance_score or 0.0


def _source_authority(source: SourceProvenance) -> int:
    return {"official": 4, "institution": 3, "editorial": 2, "other": 1}[source.source_type]


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _safe_http_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
