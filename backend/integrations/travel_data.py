from __future__ import annotations

import json
import logging
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import replace
from datetime import date

from backend.domain.activity_filters import is_map_overview_activity
from backend.domain.models import (
    DistanceEstimate,
    PoiReference,
    StructuredTravelPlan,
    TravelDataBundle,
    TravelRequirement,
    WeatherCoverage,
    WeatherForecast,
    WeatherSnapshot,
)
from backend.knowledge.geography import normalize_region_key


class AmapConfigurationError(RuntimeError):
    pass


class AmapDataError(RuntimeError):
    pass


HttpGet = Callable[[str, dict[str, str]], dict[str, object]]
Sleeper = Callable[[float], None]

_AMAP_RETRIABLE_INFOS = {"CUQPS_HAS_EXCEEDED_THE_LIMIT"}
logger = logging.getLogger(__name__)


_DEMO_PLACE_LOCATIONS = {
    "宽窄巷子": "104.0550,30.6700",
    "人民公园": "104.0559,30.6590",
    "武侯祠": "104.0472,30.6451",
    "锦里": "104.0490,30.6441",
    "金沙遗址博物馆": "104.0190,30.6800",
    "杜甫草堂": "104.0295,30.6601",
    "成都博物馆": "104.0633,30.6574",
    "上海博物馆": "121.4755,31.2283",
    "人民广场与南京路步行街": "121.4762,31.2322",
    "外滩建筑群": "121.4906,31.2410",
    "武康路历史文化街区": "121.4385,31.2105",
    "徐家汇源": "121.4373,31.1917",
    "田子坊": "121.4687,31.2088",
    "中华艺术宫": "121.4937,31.1868",
    "陆家嘴滨江步道": "121.5035,31.2400",
}


class DemoTravelDataProvider:
    def collect(
        self,
        requirement: TravelRequirement,
        plan: StructuredTravelPlan,
    ) -> TravelDataBundle:
        activity_pois = tuple(
            PoiReference(activity.name, "演示地点", location, "活动")
            for day in plan.current_segment.days
            for block in day.time_blocks
            for activity in (block.main_activity,)
            if is_map_overview_activity(activity)
            if (location := _DEMO_PLACE_LOCATIONS.get(activity.name)) is not None
        )
        return TravelDataBundle(
            city=requirement.destination,
            adcode="demo",
            weather=None,
            activity_pois=activity_pois,
            restaurant_pois=(),
            hotel_candidates=(),
            distance_estimates=(),
            opening_hours_gap="演示模式不提供实时营业时间。",
        )


class AmapTravelDataProvider:
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://restapi.amap.com",
        http_get: HttpGet | None = None,
        request_interval_seconds: float = 0.25,
        retry_sleep_seconds: float = 1.0,
        max_retries: int = 3,
        sleeper: Sleeper | None = None,
    ) -> None:
        if not api_key:
            raise AmapConfigurationError(
                "Missing AMAP_KEY. Set it to call Amap, or omit --travel-data amap."
            )
        if not base_url:
            raise AmapConfigurationError("AMAP_BASE_URL cannot be empty.")

        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._http_get = http_get or _urllib_json_get
        self._request_interval_seconds = request_interval_seconds
        self._retry_sleep_seconds = retry_sleep_seconds
        self._max_retries = max_retries
        self._sleeper = sleeper or time.sleep
        self._geocode_cache: dict[str, dict[str, str]] = {}

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> "AmapTravelDataProvider":
        values = env if env is not None else os.environ
        return cls(
            api_key=values.get("AMAP_KEY", ""),
            base_url=values.get("AMAP_BASE_URL", "https://restapi.amap.com"),
            request_interval_seconds=float(
                values.get("AMAP_REQUEST_INTERVAL_SECONDS", "0.25")
            ),
            retry_sleep_seconds=float(values.get("AMAP_RETRY_SLEEP_SECONDS", "1.0")),
        )

    def collect(
        self,
        requirement: TravelRequirement,
        plan: StructuredTravelPlan,
    ) -> TravelDataBundle:
        city_data = self._geocode_city(requirement.destination)
        return self._collect_geographic_evidence(
            requirement,
            plan,
            city=city_data["city"],
            adcode=city_data["adcode"],
        )

    def resolve_destination_region(self, destination: str) -> str:
        region = self._geocode_city(destination).get("region", "")
        if not region:
            raise AmapDataError(
                f"Amap geocode did not include a province for {destination}."
            )
        return normalize_region_key(region)

    def collect_weather(self, requirement: TravelRequirement) -> WeatherCoverage:
        city_data = self._geocode_city(requirement.destination)
        return self._fetch_weather(
            city=city_data["city"],
            adcode=city_data["adcode"],
        )

    def collect_with_weather(
        self,
        requirement: TravelRequirement,
        plan: StructuredTravelPlan,
        weather_coverage: WeatherCoverage,
    ) -> TravelDataBundle:
        return self._collect_geographic_evidence(
            requirement,
            plan,
            city=weather_coverage.city,
            adcode=weather_coverage.adcode,
            weather_coverage=weather_coverage,
        )

    def _collect_geographic_evidence(
        self,
        requirement: TravelRequirement,
        plan: StructuredTravelPlan,
        city: str,
        adcode: str,
        weather_coverage: WeatherCoverage | None = None,
    ) -> TravelDataBundle:
        logger.info("agent.provider.amap.collection_started destination=%s", requirement.destination)
        activity_pois = self._collect_activity_pois(plan, city)
        restaurant_pois = self._collect_restaurant_pois(plan, city)
        hotel_candidates = self._search_pois(
            keywords=f"{plan.current_segment.lodging_base} 酒店",
            city=city,
            kind="酒店",
            limit=3,
        )

        bundle = TravelDataBundle(
            city=city,
            adcode=adcode,
            weather=_snapshot_from_coverage(weather_coverage) if weather_coverage else None,
            activity_pois=activity_pois,
            restaurant_pois=restaurant_pois,
            hotel_candidates=hotel_candidates,
            distance_estimates=self._estimate_distances(activity_pois),
            weather_forecasts=weather_coverage.forecasts if weather_coverage else (),
            weather_forecast_report_time=weather_coverage.report_time if weather_coverage else None,
            opening_hours_gap=(
                "营业时间数据缺口: 高德 POI 搜索未稳定返回可用于硬性判断的营业时间，"
                "当前仅作为 advisory 展示。"
            ),
        )
        logger.info(
            "agent.provider.amap.collection_completed city=%s activity_pois=%s distances=%s",
            bundle.city,
            len(bundle.activity_pois),
            len(bundle.distance_estimates),
        )
        return bundle

    def _geocode_city(self, destination: str) -> dict[str, str]:
        cached = self._geocode_cache.get(destination)
        if cached is not None:
            return cached
        response = self._get(
            "/v3/geocode/geo",
            {
                "address": destination,
                "city": destination,
                "output": "JSON",
            },
        )
        geocodes = response.get("geocodes")
        if not isinstance(geocodes, list) or not geocodes:
            raise AmapDataError(f"Amap geocode returned no result for {destination}.")

        first = geocodes[0]
        if not isinstance(first, dict):
            raise AmapDataError("Amap geocode result was malformed.")
        city = _string_field(first, "city") or destination
        adcode = _string_field(first, "adcode")
        if not adcode:
            raise AmapDataError("Amap geocode result did not include adcode.")
        result = {
            "city": city,
            "adcode": adcode,
            "region": _string_field(first, "province"),
        }
        self._geocode_cache[destination] = result
        return result

    def _fetch_weather(self, city: str, adcode: str) -> WeatherCoverage:
        response = self._get(
            "/v3/weather/weatherInfo",
            {
                "city": adcode,
                "extensions": "all",
                "output": "JSON",
            },
        )
        forecasts = response.get("forecasts")
        if isinstance(forecasts, list) and forecasts:
            forecast = forecasts[0]
            if isinstance(forecast, dict):
                casts = forecast.get("casts")
                first_cast = casts[0] if isinstance(casts, list) and casts else {}
                if isinstance(first_cast, dict):
                    report_time = _string_field(forecast, "reporttime")
                    return WeatherCoverage(
                        city=_string_field(forecast, "city") or city,
                        adcode=adcode,
                        report_time=report_time,
                        forecasts=tuple(
                            weather_forecast
                            for cast in casts
                            if isinstance(cast, dict)
                            if (weather_forecast := _forecast_from_cast(cast, report_time))
                            is not None
                        ),
                        snapshot=WeatherSnapshot(
                            city=_string_field(forecast, "city") or city,
                            weather=_string_field(first_cast, "dayweather"),
                            temperature=_string_field(first_cast, "daytemp"),
                            report_time=report_time,
                        ),
                    )

        return WeatherCoverage(city=city, adcode=adcode, report_time="", forecasts=())

    def _collect_activity_pois(
        self,
        plan: StructuredTravelPlan,
        city: str,
    ) -> tuple[PoiReference, ...]:
        names: list[str] = []
        for day in plan.current_segment.days:
            for block in day.time_blocks:
                activity = block.main_activity
                if not is_map_overview_activity(activity):
                    continue
                name = activity.name
                if name not in names:
                    names.append(name)

        pois: list[PoiReference] = []
        for name in names[:6]:
            matches = self._search_pois(
                keywords=name,
                city=city,
                kind="活动",
                limit=5,
            )
            verified = next(
                (
                    match
                    for match in matches
                    if _same_place_identity(match.name, name)
                    if not match.city or _same_city(match.city, city)
                ),
                None,
            )
            if verified is not None:
                pois.append(replace(verified, name=name))
        return tuple(pois)

    def _collect_restaurant_pois(
        self,
        plan: StructuredTravelPlan,
        city: str,
    ) -> tuple[PoiReference, ...]:
        suggestions: list[str] = []
        for day in plan.current_segment.days:
            for block in day.time_blocks:
                if block.meal_suggestion and block.meal_suggestion not in suggestions:
                    suggestions.append(block.meal_suggestion)

        pois: list[PoiReference] = []
        for suggestion in suggestions[:3]:
            pois.extend(
                self._search_pois(
                    keywords=suggestion,
                    city=city,
                    kind="餐饮",
                    limit=1,
                )
            )
        return tuple(pois)

    def _search_pois(
        self,
        keywords: str,
        city: str,
        kind: str,
        limit: int,
    ) -> tuple[PoiReference, ...]:
        response = self._get(
            "/v3/place/text",
            {
                "keywords": keywords,
                "city": city,
                "citylimit": "true",
                "offset": str(limit),
                "page": "1",
                "extensions": "all",
                "output": "JSON",
            },
        )
        pois = response.get("pois")
        if not isinstance(pois, list):
            return ()
        return tuple(
            _poi_from_dict(poi, kind)
            for poi in pois[:limit]
            if isinstance(poi, dict)
        )

    def _estimate_distances(
        self,
        pois: tuple[PoiReference, ...],
    ) -> tuple[DistanceEstimate, ...]:
        estimates: list[DistanceEstimate] = []
        for origin, destination in zip(pois, pois[1:]):
            if not origin.location or not destination.location:
                continue
            response = self._get(
                "/v3/distance",
                {
                    "origins": origin.location,
                    "destination": destination.location,
                    "type": "1",
                    "output": "JSON",
                },
            )
            results = response.get("results")
            if not isinstance(results, list) or not results:
                continue
            first = results[0]
            if isinstance(first, dict):
                distance = _string_field(first, "distance")
                if distance.isdigit():
                    estimates.append(
                        DistanceEstimate(
                            origin=origin.name,
                            destination=destination.name,
                            meters=int(distance),
                        )
                    )
        return tuple(estimates)

    def _get(self, path: str, params: dict[str, str]) -> dict[str, object]:
        request_params = {"key": self._api_key, **params}
        url = f"{self._base_url}{path}"
        for attempt in range(self._max_retries + 1):
            logger.debug("agent.provider.amap.request path=%s attempt=%s", path, attempt + 1)
            if self._request_interval_seconds > 0:
                self._sleeper(self._request_interval_seconds)
            started_at = time.perf_counter()
            response = self._http_get(url, request_params)
            elapsed_ms = (time.perf_counter() - started_at) * 1000
            logger.info(
                "agent.provider.amap.response path=%s attempt=%s elapsed_ms=%d",
                path,
                attempt + 1,
                elapsed_ms,
            )
            if response.get("status") == "1":
                return response

            info = str(response.get("info", "unknown error"))
            if info in _AMAP_RETRIABLE_INFOS and attempt < self._max_retries:
                logger.warning(
                    "agent.provider.amap.retry path=%s attempt=%s reason=%s",
                    path,
                    attempt + 1,
                    info,
                )
                self._sleeper(self._retry_sleep_seconds * (attempt + 1))
                continue
            logger.error("agent.provider.amap.request_failed path=%s reason=%s", path, info)
            raise AmapDataError(f"Amap request failed: {info}")

        raise AmapDataError("Amap request failed after retries.")


def _poi_from_dict(data: dict[object, object], kind: str) -> PoiReference:
    business = data.get("business")
    biz_ext = data.get("biz_ext")
    details = business if isinstance(business, dict) else biz_ext if isinstance(biz_ext, dict) else {}
    consumption = _optional_float(details.get("cost"))
    rating = _optional_float(details.get("rating"))
    evidence_note = None
    if consumption is not None:
        evidence_note = (
            "高德 POI 消费字段，仅作为酒店价格参考，非实时房价或库存。"
            if kind == "酒店"
            else "高德 POI 人均消费参考，不代表菜单实时价格。"
        )
    return PoiReference(
        name=_string_field(data, "name"),
        address=_string_field(data, "address"),
        location=_string_field(data, "location"),
        kind=_string_field(data, "type") or kind,
        consumption=consumption,
        rating=rating,
        provider="amap",
        evidence_note=evidence_note,
        city=_string_field(data, "cityname"),
    )


def _same_place_identity(provider_name: str, planned_name: str) -> bool:
    return _identity_text(provider_name) == _identity_text(planned_name)


def _same_city(provider_city: str, requested_city: str) -> bool:
    return _identity_text(provider_city).removesuffix("市") == _identity_text(
        requested_city
    ).removesuffix("市")


def _identity_text(value: str) -> str:
    return re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]+", "", value).casefold()


def _optional_float(value: object) -> float | None:
    if isinstance(value, (int, float)):
        return float(value) if value > 0 else None
    if isinstance(value, str):
        try:
            parsed = float(value)
        except ValueError:
            return None
        return parsed if parsed > 0 else None
    return None


def _string_field(data: dict[object, object], key: str) -> str:
    value = data.get(key, "")
    if isinstance(value, list):
        return ""
    return str(value) if value is not None else ""


def _forecast_from_cast(
    cast: dict[object, object],
    report_time: str,
) -> WeatherForecast | None:
    raw_date = _string_field(cast, "date")
    try:
        forecast_date = date.fromisoformat(raw_date)
    except ValueError:
        return None
    return WeatherForecast(
        forecast_date=forecast_date,
        day_weather=_string_field(cast, "dayweather"),
        night_weather=_string_field(cast, "nightweather"),
        day_temperature=_string_field(cast, "daytemp"),
        night_temperature=_string_field(cast, "nighttemp"),
        report_time=report_time,
    )


def _snapshot_from_coverage(coverage: WeatherCoverage) -> WeatherSnapshot | None:
    if coverage.snapshot:
        return coverage.snapshot
    if not coverage.forecasts:
        return None
    first = coverage.forecasts[0]
    return WeatherSnapshot(
        city=coverage.city,
        weather=first.day_weather,
        temperature=first.day_temperature,
        report_time=first.report_time,
    )


def _urllib_json_get(url: str, params: dict[str, str]) -> dict[str, object]:
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(f"{url}?{query}", method="GET")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise AmapDataError(f"Amap request failed with HTTP {exc.code}: {body}") from exc
    except urllib.error.URLError as exc:
        raise AmapDataError(f"Amap request failed: {exc.reason}") from exc
