from __future__ import annotations

from backend.domain.models import (
    PlaceReference,
    ResolvedPlace,
    RouteEvidence,
    RouteMode,
)
from backend.integrations.travel_data import AmapTravelDataProvider, _string_field


class AmapRouteIntelligenceTool:
    """Resolve contextual places and return route facts without judging the itinerary."""

    def __init__(
        self,
        amap_provider: AmapTravelDataProvider,
        max_route_queries: int = 8,
    ) -> None:
        if max_route_queries < 1:
            raise ValueError("max_route_queries must be at least 1.")
        self._amap_provider = amap_provider
        self._max_route_queries = max_route_queries
        self._queries_used = 0
        self._cache: dict[tuple[PlaceReference, PlaceReference, RouteMode], RouteEvidence] = {}
        self._place_cache: dict[PlaceReference, ResolvedPlace | str] = {}

    @property
    def queries_used(self) -> int:
        return self._queries_used

    def route(
        self,
        origin: PlaceReference,
        destination: PlaceReference,
        mode: RouteMode,
    ) -> RouteEvidence:
        key = (origin, destination, mode)
        if key in self._cache:
            return self._cache[key]
        if self._queries_used >= self._max_route_queries:
            return self._remember(
                key,
                RouteEvidence(
                    origin=None,
                    destination=None,
                    mode=mode,
                    available=False,
                    data_gap="路线工具调用额度已用尽。",
                ),
            )

        self._queries_used += 1
        resolved_origin = self._resolve(origin)
        resolved_destination = self._resolve(destination)
        if isinstance(resolved_origin, str) or isinstance(resolved_destination, str):
            gaps = tuple(
                item
                for item in (resolved_origin, resolved_destination)
                if isinstance(item, str)
            )
            return self._remember(
                key,
                RouteEvidence(
                    origin=resolved_origin if isinstance(resolved_origin, ResolvedPlace) else None,
                    destination=(
                        resolved_destination
                        if isinstance(resolved_destination, ResolvedPlace)
                        else None
                    ),
                    mode=mode,
                    available=False,
                    data_gap="；".join(gaps),
                ),
            )

        response = self._amap_provider._get(
            _route_path(mode),
            _route_params(mode, resolved_origin, resolved_destination, origin, destination),
        )
        route = _route_from_response(response, mode)
        if route is None:
            return self._remember(
                key,
                RouteEvidence(
                    origin=resolved_origin,
                    destination=resolved_destination,
                    mode=mode,
                    available=False,
                    data_gap="高德未返回可用路线。",
                ),
            )
        distance_meters, duration_seconds, polyline = route
        return self._remember(
            key,
            RouteEvidence(
                origin=resolved_origin,
                destination=resolved_destination,
                mode=mode,
                available=True,
                distance_meters=distance_meters,
                duration_seconds=duration_seconds,
                polyline=polyline,
            ),
        )

    def _resolve(self, reference: PlaceReference) -> ResolvedPlace | str:
        if reference in self._place_cache:
            return self._place_cache[reference]
        response = self._amap_provider._get(
            "/v3/place/text",
            {
                "keywords": reference.name,
                "city": reference.context,
                "offset": "2",
                "page": "1",
                "extensions": "all",
                "output": "JSON",
            },
        )
        pois = response.get("pois")
        candidates: list[ResolvedPlace] = []
        if isinstance(pois, list):
            for poi in pois:
                if not isinstance(poi, dict):
                    continue
                candidate = _resolved_place_from_poi(poi)
                if candidate is not None:
                    candidates.append(candidate)
        if not candidates:
            result: ResolvedPlace | str = f"未能解析地点：{reference.name}（{reference.context}）。"
        else:
            exact_matches = tuple(
                candidate
                for candidate in candidates
                if _normalized_place_name(candidate.name, reference.context)
                == _normalized_place_name(reference.name, reference.context)
            )
            if len(exact_matches) == 1:
                result = exact_matches[0]
            elif len(candidates) > 1:
                result = f"地点匹配存在歧义：{reference.name}（{reference.context}）。"
            else:
                result = candidates[0]
        self._place_cache[reference] = result
        return result

    def _remember(
        self,
        key: tuple[PlaceReference, PlaceReference, RouteMode],
        evidence: RouteEvidence,
    ) -> RouteEvidence:
        self._cache[key] = evidence
        return evidence


def _resolved_place_from_poi(data: dict[object, object]) -> ResolvedPlace | None:
    location = _string_field(data, "location")
    if not location:
        return None
    return ResolvedPlace(
        name=_string_field(data, "name"),
        address=_string_field(data, "address"),
        location=location,
        adcode=_string_field(data, "adcode"),
    )


def _normalized_place_name(name: str, context: str) -> str:
    normalized = "".join(name.split())
    context_names = tuple(
        dict.fromkeys(("".join(context.split()), "".join(context.split()).removesuffix("市")))
    )
    for context_name in context_names:
        if context_name and normalized.startswith(context_name):
            return normalized[len(context_name):]
    return normalized


def _route_path(mode: RouteMode) -> str:
    return "/v3/direction/driving" if mode == "driving" else "/v3/direction/transit/integrated"


def _route_params(
    mode: RouteMode,
    origin: ResolvedPlace,
    destination: ResolvedPlace,
    origin_reference: PlaceReference,
    destination_reference: PlaceReference,
) -> dict[str, str]:
    params = {
        "origin": origin.location,
        "destination": destination.location,
        "extensions": "base",
        "output": "JSON",
    }
    if mode == "transit":
        params["city"] = origin_reference.context
        params["cityd"] = destination_reference.context
    return params


def _route_from_response(
    response: dict[str, object],
    mode: RouteMode,
) -> tuple[int, int, str | None] | None:
    route = response.get("route")
    if not isinstance(route, dict):
        return None
    candidates = route.get("paths") if mode == "driving" else route.get("transits")
    if not isinstance(candidates, list) or not candidates or not isinstance(candidates[0], dict):
        return None
    first = candidates[0]
    distance = _as_non_negative_int(_string_field(first, "distance"))
    duration = _as_non_negative_int(_string_field(first, "duration"))
    if distance is None or duration is None:
        return None
    return distance, duration, _string_field(first, "polyline") or None


def _as_non_negative_int(value: str) -> int | None:
    try:
        parsed = int(value)
    except ValueError:
        return None
    return parsed if parsed >= 0 else None
