"""
Tests for birth profile CRUD, Pydantic v2 validation, and owner scoping.
"""
import pytest


async def _register_and_headers(async_client, email: str) -> dict[str, str]:
    resp = await async_client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!"},
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


_SAMPLE_PROFILE = {
    "name": "Aarav Patel",
    "date": "1995-08-15",
    "time": "10:30:00",
    "lat": 23.0225,
    "lon": 72.5714,
    "timezone": "Asia/Kolkata",
    "place_name": "Ahmedabad, Gujarat, India",
    "time_accuracy": "exact",
    "language": "gu",
}


@pytest.mark.asyncio
async def test_profiles_require_auth(async_client):
    """Profile endpoints reject unauthenticated requests with 401."""
    assert (await async_client.get("/api/v1/profiles")).status_code == 401
    assert (await async_client.post("/api/v1/profiles", json=_SAMPLE_PROFILE)).status_code == 401


@pytest.mark.asyncio
async def test_profile_crud_lifecycle(async_client):
    """Creates, lists, fetches, updates, and deletes a birth profile."""
    headers = await _register_and_headers(async_client, "owner@example.com")

    create_resp = await async_client.post(
        "/api/v1/profiles", json=_SAMPLE_PROFILE, headers=headers
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    profile_id = created["id"]
    assert created["name"] == "Aarav Patel"
    assert created["date"] == "1995-08-15"
    assert created["time"] == "10:30:00"
    assert created["place_name"] == "Ahmedabad, Gujarat, India"
    assert created["time_accuracy"] == "exact"
    assert created["language"] == "gu"

    list_resp = await async_client.get("/api/v1/profiles", headers=headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    get_resp = await async_client.get(f"/api/v1/profiles/{profile_id}", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == profile_id

    patch_resp = await async_client.patch(
        f"/api/v1/profiles/{profile_id}",
        json={"name": "Aarav P.", "time_accuracy": "approximate_15m", "language": "hi"},
        headers=headers,
    )
    assert patch_resp.status_code == 200
    patched = patch_resp.json()
    assert patched["name"] == "Aarav P."
    assert patched["time_accuracy"] == "approximate_15m"
    assert patched["language"] == "hi"

    del_resp = await async_client.delete(f"/api/v1/profiles/{profile_id}", headers=headers)
    assert del_resp.status_code == 200

    after_del = await async_client.get(f"/api/v1/profiles/{profile_id}", headers=headers)
    assert after_del.status_code == 404


@pytest.mark.asyncio
async def test_profile_owner_scoping(async_client):
    """Users cannot read, update, or delete another user's birth profile."""
    owner_headers = await _register_and_headers(async_client, "user1@example.com")
    other_headers = await _register_and_headers(async_client, "user2@example.com")

    create_resp = await async_client.post(
        "/api/v1/profiles", json=_SAMPLE_PROFILE, headers=owner_headers
    )
    profile_id = create_resp.json()["id"]

    assert (await async_client.get("/api/v1/profiles", headers=other_headers)).json() == []
    assert (
        await async_client.get(f"/api/v1/profiles/{profile_id}", headers=other_headers)
    ).status_code == 404
    assert (
        await async_client.patch(
            f"/api/v1/profiles/{profile_id}",
            json={"name": "Hijacked"},
            headers=other_headers,
        )
    ).status_code == 404
    assert (
        await async_client.delete(f"/api/v1/profiles/{profile_id}", headers=other_headers)
    ).status_code == 404


@pytest.mark.asyncio
async def test_profile_validation_errors(async_client):
    """Invalid coordinates, timezone, or accuracy return 422."""
    headers = await _register_and_headers(async_client, "val@example.com")

    bad_lat = {**_SAMPLE_PROFILE, "lat": 120.0}
    assert (
        await async_client.post("/api/v1/profiles", json=bad_lat, headers=headers)
    ).status_code == 422

    bad_tz = {**_SAMPLE_PROFILE, "timezone": "Mars/Olympus"}
    assert (
        await async_client.post("/api/v1/profiles", json=bad_tz, headers=headers)
    ).status_code == 422

    bad_lang = {**_SAMPLE_PROFILE, "language": "fr"}
    assert (
        await async_client.post("/api/v1/profiles", json=bad_lang, headers=headers)
    ).status_code == 422
