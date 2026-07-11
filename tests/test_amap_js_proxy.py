from __future__ import annotations

import os
from unittest import TestCase
from unittest.mock import patch

from fastapi import Request, Response
from fastapi.routing import APIRoute

from smarttrip_agent.api.app import create_app


class AmapJsProxyApiTests(TestCase):
    def test_missing_security_code_returns_service_unavailable(self) -> None:
        calls = 0

        def unexpected_fetcher(*_args):
            nonlocal calls
            calls += 1
            raise AssertionError("proxy fetcher must not run without a security code")

        with patch.dict(os.environ, {"SMARTTRIP_SKIP_DOTENV": "1"}, clear=True):
            app = create_app(runtime_mode="demo", amap_proxy_fetcher=unexpected_fetcher)
            response = _invoke_proxy(app, "v3/place/text", b"key=browser-key")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(calls, 0)

    def test_configured_proxy_forwards_path_query_and_server_security_code(self) -> None:
        captured: dict[str, object] = {}

        def fake_fetcher(path, query_items, security_code):
            captured["path"] = path
            captured["query_items"] = query_items
            captured["security_code"] = security_code
            return Response(content=b'{"status":"1"}', media_type="application/json")

        with patch.dict(
            os.environ,
            {
                "SMARTTRIP_SKIP_DOTENV": "1",
                "AMAP_JS_SECURITY_CODE": "server-only-code",
            },
            clear=True,
        ):
            app = create_app(runtime_mode="demo", amap_proxy_fetcher=fake_fetcher)
            response = _invoke_proxy(
                app,
                "v3/place/text",
                b"key=browser-key&keywords=%E6%88%90%E9%83%BD",
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(captured["path"], "v3/place/text")
        self.assertEqual(
            captured["query_items"],
            (("key", "browser-key"), ("keywords", "成都")),
        )
        self.assertEqual(captured["security_code"], "server-only-code")


def _invoke_proxy(app, path: str, query_string: bytes) -> Response:
    route = next(
        route
        for route in app.routes
        if isinstance(route, APIRoute)
        and route.path == "/_AMapService/{proxy_path:path}"
    )
    request = Request(
        {
            "type": "http",
            "method": "GET",
            "path": f"/_AMapService/{path}",
            "query_string": query_string,
            "headers": [],
        }
    )
    return route.endpoint(path, request)
