from __future__ import annotations

import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable

from fastapi import Response


class AmapJsProxyError(RuntimeError):
    pass


AmapJsProxyFetcher = Callable[
    [str, tuple[tuple[str, str], ...], str],
    Response,
]


def fetch_amap_js_resource(
    path: str,
    query_items: tuple[tuple[str, str], ...],
    security_code: str,
) -> Response:
    url = _amap_proxy_url(path, query_items, security_code)
    request = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return Response(
                content=response.read(),
                status_code=response.status,
                headers={
                    "Content-Type": response.headers.get(
                        "Content-Type", "application/octet-stream"
                    )
                },
            )
    except urllib.error.HTTPError as exc:
        return Response(
            content=exc.read(),
            status_code=exc.code,
            headers={
                "Content-Type": exc.headers.get(
                    "Content-Type", "application/octet-stream"
                )
            },
        )
    except urllib.error.URLError as exc:
        raise AmapJsProxyError(f"Amap JS proxy request failed: {exc.reason}") from exc


def _amap_proxy_url(
    path: str,
    query_items: tuple[tuple[str, str], ...],
    security_code: str,
) -> str:
    if not path or path.startswith("/") or ".." in path.split("/"):
        raise AmapJsProxyError("Unsupported Amap JS proxy path.")
    if path == "v4/map/styles" or path.startswith("v4/map/styles/"):
        base_url = "https://webapi.amap.com"
    elif path.startswith("v3/"):
        base_url = "https://restapi.amap.com"
    else:
        raise AmapJsProxyError("Unsupported Amap JS proxy path.")

    safe_query_items = tuple(
        (key, value) for key, value in query_items if key.lower() != "jscode"
    )
    query = urllib.parse.urlencode((*safe_query_items, ("jscode", security_code)))
    return f"{base_url}/{path}?{query}"
