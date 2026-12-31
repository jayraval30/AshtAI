"""
API and unit tests for worldwide place search (Open-Meteo Geocoding + local fallback).

Covers:
- Mocked Open-Meteo HTTP response for Khambhat (~22.31 N, 72.62 E, Asia/Kolkata)
- Both GET /api/v1/places and GET /api/v1/places/search
- In-memory 24h LRU cache keyed by lowercased query (repeated/case-variant queries do not re-fetch)
- Empty Open-Meteo results (no "results" key)
- Fallback to local catalog when Open-Meteo times out or errors
- Resolution of returned openmeteo:<id> place in /api/v1/panchang
"""
from __future__ import annotations

from typing import Callable, List
from unittest.mock import patch

import httpx
import pytest

from app.services.geocoding import GEOCODING_TIMEOUT_SECONDS, OPEN_METEO_GEOCODING_URL

_KHAMBHAT_PAYLOAD = {
    "results": [
        {
            "id": 1266972,
            "name": "Khambhat",
            "latitude": 22.31371,
            "longitude": 72.61942,
            "admin1": "Gujarat",
            "country": "India",
            "timezone": "Asia/Kolkata",
        }
    ],
    "generationtime_ms": 0.8,
}


def _mock_client_factory(
    handler: Callable[[httpx.Request], httpx.Response],
    captured_requests: List[httpx.Request] | None = None,
):
    def _factory() -> httpx.AsyncClient:
        def _wrapped(request: httpx.Request) -> httpx.Response:
            if captured_requests is not None:
                captured_requests.append(request)
            return handler(request)

        return httpx.AsyncClient(
            transport=httpx.MockTransport(_wrapped),
            timeout=GEOCODING_TIMEOUT_SECONDS,
        )

    return _factory


@pytest.mark.asyncio
async def test_places_search_khambhat_open_meteo_and_cache(async_client):
    requests_seen: List[httpx.Request] = []
    factory = _mock_client_factory(
        lambda req: httpx.Response(200, json=_KHAMBHAT_PAYLOAD, request=req),
        requests_seen,
    )

    with patch("app.services.geocoding._create_http_client", factory):
        resp = await async_client.get("/api/v1/places/search", params={"q": "Khambhat"})
        assert resp.status_code == 200
        results = resp.json()
        assert len(results) == 1
        khambhat = results[0]
        assert khambhat["id"] == "openmeteo:1266972"
        assert khambhat["name"] == "Khambhat, Gujarat, India"
        assert abs(khambhat["lat"] - 22.31) < 0.02
        assert abs(khambhat["lon"] - 72.62) < 0.02
        assert khambhat["timezone"] == "Asia/Kolkata"
        assert len(requests_seen) == 1

        # Verify Open-Meteo URL & params
        req = requests_seen[0]
        assert str(req.url).startswith(OPEN_METEO_GEOCODING_URL)
        assert req.url.params["name"] == "Khambhat"
        assert req.url.params["count"] == "10"
        assert req.url.params["language"] == "en"
        assert req.url.params["format"] == "json"

        # Case-variant / whitespace query hits the lowercased 24h LRU cache
        cached_resp = await async_client.get("/api/v1/places", params={"q": "  khambhat  "})
        assert cached_resp.status_code == 200
        assert cached_resp.json()[0]["name"] == "Khambhat, Gujarat, India"
        assert len(requests_seen) == 1

    # Resolved openmeteo:<id> also works for Panchang lookup without extra HTTP calls
    panchang_resp = await async_client.get(
        "/api/v1/panchang",
        params={"date": "2026-12-14", "place_id": "openmeteo:1266972"},
    )
    assert panchang_resp.status_code == 200
    assert "Khambhat" in panchang_resp.json()["place"]


@pytest.mark.asyncio
async def test_places_search_empty_open_meteo_result(async_client):
    requests_seen: List[httpx.Request] = []
    factory = _mock_client_factory(
        lambda req: httpx.Response(200, json={"generationtime_ms": 0.4}, request=req),
        requests_seen,
    )

    with patch("app.services.geocoding._create_http_client", factory):
        resp = await async_client.get("/api/v1/places/search", params={"q": "NoSuchVillageAnywhere"})
        assert resp.status_code == 200
        assert resp.json() == []
        assert len(requests_seen) == 1


@pytest.mark.asyncio
async def test_places_search_fallback_to_local_list_on_failure(async_client):
    def _raise_timeout(req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=req)

    with patch("app.services.geocoding._create_http_client", _mock_client_factory(_raise_timeout)):
        resp = await async_client.get("/api/v1/places/search", params={"q": "Ahmedabad"})
        assert resp.status_code == 200
        results = resp.json()
        assert len(results) >= 1
        assert "Ahmedabad" in results[0]["name"]
        assert abs(results[0]["lat"] - 23.0225) < 0.01
        assert abs(results[0]["lon"] - 72.5714) < 0.01
        assert results[0]["timezone"] == "Asia/Kolkata"

    # Non-200 status falls back to local catalog without caching failure
    with patch(
        "app.services.geocoding._create_http_client",
        _mock_client_factory(lambda req: httpx.Response(503, json={"error": True}, request=req)),
    ):
        resp2 = await async_client.get("/api/v1/places/search", params={"q": "Surat"})
        assert resp2.status_code == 200
        assert any("Surat" in item["name"] for item in resp2.json())
