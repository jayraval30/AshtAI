"""
Tests for profile chart snapshot computation, caching, retrieval, and place search.
"""
import asyncio
from unittest.mock import patch

import httpx
import pytest
from sqlalchemy import func, select

from app.models.chart import CalcSettings, ChartSnapshot
from tests.conftest import test_session_factory as db_session_factory


async def _setup_user_and_profile(async_client, email: str = "chart@example.com"):
    reg = await async_client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    prof = await async_client.post(
        "/api/v1/profiles",
        json={
            "name": "Chart Person",
            "date": "1995-08-15",
            "time": "10:30:00",
            "lat": 23.0225,
            "lon": 72.5714,
            "timezone": "Asia/Kolkata",
            "place_name": "Ahmedabad, Gujarat, India",
            "time_accuracy": "exact",
            "language": "en",
        },
        headers=headers,
    )
    assert prof.status_code == 201
    return headers, prof.json()["id"]


@pytest.mark.asyncio
async def test_compute_cache_and_get_profile_chart(async_client):
    """POST computes and caches ChartSnapshot; unchanged inputs return same snapshot ID."""
    headers, profile_id = await _setup_user_and_profile(async_client)

    # Before computation, GET returns 404
    missing = await async_client.get(
        f"/api/v1/profiles/{profile_id}/chart", headers=headers
    )
    assert missing.status_code == 404

    # First POST computes and persists snapshot
    first = await async_client.post(
        f"/api/v1/profiles/{profile_id}/chart", headers=headers
    )
    assert first.status_code == 200
    snap1 = first.json()
    assert snap1["profile_id"] == profile_id
    assert snap1["engine_version"]
    assert snap1["settings_id"] is not None
    chart_data = snap1["chart_data"]
    assert "ascendant" in chart_data
    assert "planets" in chart_data
    assert "houses" in chart_data
    assert len(chart_data["dasha"]["mahadashas"]) == 9
    assert len(chart_data["dasha"]["antardashas"]) > 0
    assert len(chart_data["vargas"]) == 16
    assert set(chart_data["vargas"]["D10"]["bodies"].keys()) >= {"Ascendant", "Sun", "Moon", "Saturn"}

    # GET /vargas defaults to all 16, and supports ?codes=D9,D10
    vargas_all = await async_client.get(
        f"/api/v1/profiles/{profile_id}/vargas", headers=headers
    )
    assert vargas_all.status_code == 200
    assert len(vargas_all.json()["vargas"]) == 16

    vargas_filtered = await async_client.get(
        f"/api/v1/profiles/{profile_id}/vargas",
        params={"codes": "D9,D10"},
        headers=headers,
    )
    assert vargas_filtered.status_code == 200
    assert set(vargas_filtered.json()["vargas"].keys()) == {"D9", "D10"}

    vargas_bad = await async_client.get(
        f"/api/v1/profiles/{profile_id}/vargas",
        params={"codes": "D99"},
        headers=headers,
    )
    assert vargas_bad.status_code == 422

    # Second POST with unchanged inputs returns cached snapshot (identical ID)
    second = await async_client.post(
        f"/api/v1/profiles/{profile_id}/chart", headers=headers
    )
    assert second.status_code == 200
    assert second.json()["id"] == snap1["id"]

    # GET returns the latest snapshot
    latest = await async_client.get(
        f"/api/v1/profiles/{profile_id}/chart", headers=headers
    )
    assert latest.status_code == 200
    assert latest.json()["id"] == snap1["id"]

    # Updating profile input invalidates cache and creates a new snapshot
    await async_client.patch(
        f"/api/v1/profiles/{profile_id}",
        json={"time": "11:00:00"},
        headers=headers,
    )
    recomputed = await async_client.post(
        f"/api/v1/profiles/{profile_id}/chart", headers=headers
    )
    assert recomputed.status_code == 200
    assert recomputed.json()["id"] != snap1["id"]


@pytest.mark.asyncio
async def test_profile_chart_owner_scoping(async_client):
    """Another user cannot compute or view charts for a profile they don't own."""
    owner_headers, profile_id = await _setup_user_and_profile(
        async_client, "chart_owner@example.com"
    )
    other_reg = await async_client.post(
        "/api/v1/auth/register",
        json={"email": "intruder@example.com", "password": "Password123!"},
    )
    other_headers = {"Authorization": f"Bearer {other_reg.json()['access_token']}"}

    await async_client.post(
        f"/api/v1/profiles/{profile_id}/chart", headers=owner_headers
    )

    assert (
        await async_client.post(
            f"/api/v1/profiles/{profile_id}/chart", headers=other_headers
        )
    ).status_code == 404
    assert (
        await async_client.get(
            f"/api/v1/profiles/{profile_id}/chart", headers=other_headers
        )
    ).status_code == 404
    assert (
        await async_client.get(
            f"/api/v1/profiles/{profile_id}/vargas", headers=other_headers
        )
    ).status_code == 404
    assert (
        await async_client.get(f"/api/v1/profiles/{profile_id}/vargas")
    ).status_code == 401


@pytest.mark.asyncio
async def test_places_search_offline(async_client):
    """GET /api/v1/places?q= falls back to offline data + timezonefinder when external API is unreachable."""
    def _failing_client():
        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("offline", request=request)
        return httpx.AsyncClient(transport=httpx.MockTransport(handler))

    with patch("app.services.geocoding._create_http_client", _failing_client):
        resp = await async_client.get("/api/v1/places", params={"q": "Ahmedabad"})
    assert resp.status_code == 200
    results = resp.json()
    assert len(results) >= 1
    first = results[0]
    assert "Ahmedabad" in first["name"]
    assert abs(first["lat"] - 23.0225) < 0.01
    assert abs(first["lon"] - 72.5714) < 0.01
    assert first["timezone"] == "Asia/Kolkata"


@pytest.mark.asyncio
async def test_concurrent_chart_requests_are_idempotent(async_client):
    """Two concurrent POST /profiles/{id}/chart calls both return 200 and share one calc_settings row."""
    headers, profile_id = await _setup_user_and_profile(
        async_client, "concurrent@example.com"
    )

    resp1, resp2 = await asyncio.gather(
        async_client.post(f"/api/v1/profiles/{profile_id}/chart", headers=headers),
        async_client.post(f"/api/v1/profiles/{profile_id}/chart", headers=headers),
    )

    assert resp1.status_code == 200
    assert resp2.status_code == 200
    assert resp1.json()["id"] == resp2.json()["id"]
    assert resp1.json()["settings_id"] == resp2.json()["settings_id"]

    async with db_session_factory() as session:
        settings_count = await session.scalar(select(func.count(CalcSettings.id)))
        snapshot_count = await session.scalar(select(func.count(ChartSnapshot.id)))
    assert settings_count == 1
    assert snapshot_count == 1
