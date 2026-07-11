from __future__ import annotations

import json
import logging
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable

from smarttrip_agent.activity_filters import is_searchable_activity
from smarttrip_agent.models import (
    DistanceEstimate,
    PoiReference,
    StructuredTravelPlan,
    TravelDataBundle,
    TravelRequirement,
    WeatherSnapshot,
)


class AmapConfigurationError(RuntimeError):
    pass


class AmapDataError(RuntimeError):
    pass


HttpGet = Callable[[str, dict[str, str]], dict[str, object]]
Sleeper = Callable[[float], None]

_AMAP_RETRIABLE_INFOS = {"CUQPS_HAS_EXCEEDED_THE_LIMIT"}
logger = logging.getLogger(__name__)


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
        logger.info("agent.provider.amap.collection_started destination=%s", requirement.destination)
        city_data = self._geocode_city(requirement.destination)
        city = city_data["city"]
        adcode = city_data["adcode"]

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
            weather=self._fetch_weather(adcode),
            activity_pois=activity_pois,
            restaurant_pois=restaurant_pois,
            hotel_candidates=hotel_candidates,
            distance_estimates=self._estimate_distances(activity_pois),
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
        return {"city": city, "adcode": adcode}

    def _fetch_weather(self, adcode: str) -> WeatherSnapshot | None:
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
                    return WeatherSnapshot(
                        city=_string_field(forecast, "city"),
                        weather=_string_field(first_cast, "dayweather"),
                        temperature=_string_field(first_cast, "daytemp"),
                        report_time=_string_field(forecast, "reporttime"),
                    )

        lives = response.get("lives")
        if isinstance(lives, list) and lives:
            live = lives[0]
            if isinstance(live, dict):
                return WeatherSnapshot(
                    city=_string_field(live, "city"),
                    weather=_string_field(live, "weather"),
                    temperature=_string_field(live, "temperature"),
                    report_time=_string_field(live, "reporttime"),
                )
        return None

    def _collect_activity_pois(
        self,
        plan: StructuredTravelPlan,
        city: str,
    ) -> tuple[PoiReference, ...]:
        names: list[str] = []
        for day in plan.current_segment.days:
            for block in day.time_blocks:
                activity = block.main_activity
                if not is_searchable_activity(activity):
                    continue
                name = activity.name
                if name not in names:
                    names.append(name)

        pois: list[PoiReference] = []
        for name in names[:4]:
            pois.extend(
                self._search_pois(
                    keywords=name,
                    city=city,
                    kind="活动",
                    limit=1,
                )
            )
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
            response = self._http_get(url, request_params)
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
    return PoiReference(
        name=_string_field(data, "name"),
        address=_string_field(data, "address"),
        location=_string_field(data, "location"),
        kind=_string_field(data, "type") or kind,
    )


def _string_field(data: dict[object, object], key: str) -> str:
    value = data.get(key, "")
    if isinstance(value, list):
        return ""
    return str(value) if value is not None else ""


def _urllib_json_get(url: str, params: dict[str, str]) -> dict[str, object]:
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(f"{url}?{query}", method="GET")
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise AmapDataError(f"Amap request failed with HTTP {exc.code}: {body}") from exc
    except urllib.error.URLError as exc:
        raise AmapDataError(f"Amap request failed: {exc.reason}") from exc
