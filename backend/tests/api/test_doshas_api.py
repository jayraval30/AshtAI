"""
API tests for POST /api/v1/profiles/{id}/doshas?date=YYYY-MM-DD.
Covers auth, owner scoping, deterministic payload, engine version,
chart_hash + engine_version + date caching, and cache invalidation on profile edit.
"""
from __future__ import annotations

import pytest

from app.engine.version import ENGINE_VERSION


async def _setup_profile(async_client, email: str = "doshas@example.com"):
    reg = await async_client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!"},
    )
    assert reg.status_code == 200
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    prof = await async_client.post(
        "/api/v1/profiles",
        json={
            "name": "Dosha Native",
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
async def test_doshas_auth_and_owner_scoping(async_client):
    headers, profile_id = await _setup_profile(async_client, "dosha_owner@example.com")

    unauth = await async_client.post(f"/api/v1/profiles/{profile_id}/doshas")
    assert unauth.status_code == 401

    other_reg = await async_client.post(
        "/api/v1/auth/register",
        json={"email": "dosha_other@example.com", "password": "Password123!"},
    )
    other_headers = {"Authorization": f"Bearer {other_reg.json()['access_token']}"}
    intruder = await async_client.post(
        f"/api/v1/profiles/{profile_id}/doshas",
        headers=other_headers,
    )
    assert intruder.status_code == 404


@pytest.mark.asyncio
async def test_doshas_compute_cache_and_invalidation(async_client):
    headers, profile_id = await _setup_profile(async_client)

    # First call with explicit date=2026-12-14
    first = await async_client.post(
        f"/api/v1/profiles/{profile_id}/doshas",
        params={"date": "2026-12-14"},
        headers=headers,
    )
    assert first.status_code == 200
    b1 = first.json()
    assert b1["profile_id"] == profile_id
    assert b1["engine_version"] == ENGINE_VERSION
    assert b1["evaluation_date"] == "2026-12-14"
    assert b1["cached"] is False
    assert len(b1["chart_hash"]) == 64

    assert b1["mangal"]["status"] in ("present", "partial", "cancelled", "not_present")
    assert b1["kaal_sarp"]["status"] in ("present", "partial", "not_present")
    assert b1["sade_sati"]["saturn_sign"] == "Pisces"
    assert len(b1["sade_sati"]["cycles"]) >= 2

    # Second call with same chart + date -> cache hit
    second = await async_client.post(
        f"/api/v1/profiles/{profile_id}/doshas",
        params={"date": "2026-12-14"},
        headers=headers,
    )
    assert second.status_code == 200
    b2 = second.json()
    assert b2["cached"] is True
    assert b2["chart_hash"] == b1["chart_hash"]

    # Different date -> cache miss
    other_date = await async_client.post(
        f"/api/v1/profiles/{profile_id}/doshas",
        params={"date": "2030-01-15"},
        headers=headers,
    )
    assert other_date.status_code == 200
    assert other_date.json()["cached"] is False
    assert other_date.json()["evaluation_date"] == "2030-01-15"

    # Default date (no ?date param) works and defaults to today
    default_resp = await async_client.post(
        f"/api/v1/profiles/{profile_id}/doshas",
        headers=headers,
    )
    assert default_resp.status_code == 200
    assert default_resp.json()["evaluation_date"]

    # Invalid date returns 422
    bad_date = await async_client.post(
        f"/api/v1/profiles/{profile_id}/doshas",
        params={"date": "invalid-date"},
        headers=headers,
    )
    assert bad_date.status_code == 422

    # Updating profile birth time changes chart_hash and invalidates cache
    await async_client.patch(
        f"/api/v1/profiles/{profile_id}",
        json={"time": "18:45:00"},
        headers=headers,
    )
    after_edit = await async_client.post(
        f"/api/v1/profiles/{profile_id}/doshas",
        params={"date": "2026-12-14"},
        headers=headers,
    )
    assert after_edit.status_code == 200
    assert after_edit.json()["cached"] is False
    assert after_edit.json()["chart_hash"] != b1["chart_hash"]
