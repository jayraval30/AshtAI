"""
Tests for authentication API routes: register, login, refresh, logout, and /me.
"""
import pytest


@pytest.mark.asyncio
async def test_register_and_me_flow(async_client):
    """Registers a user, verifies JWT tokens, and fetches /api/v1/me."""
    payload = {
        "email": "testuser@astroplatform.com",
        "password": "Password123!",
        "language": "gu",
    }
    response = await async_client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "Bearer"

    me_resp = await async_client.get(
        "/api/v1/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me_resp.status_code == 200
    me = me_resp.json()
    assert me["email"] == "testuser@astroplatform.com"
    assert me["language"] == "gu"
    assert me["plan"] == "free"


@pytest.mark.asyncio
async def test_register_duplicate_email_returns_409(async_client):
    """Registering the same email twice returns 409 Conflict."""
    payload = {"email": "dup@example.com", "password": "Password123!"}
    r1 = await async_client.post("/api/v1/auth/register", json=payload)
    assert r1.status_code == 200

    r2 = await async_client.post("/api/v1/auth/register", json=payload)
    assert r2.status_code == 409


@pytest.mark.asyncio
async def test_login_and_wrong_password(async_client):
    """Verifies login succeeds with right password and returns 401 with wrong password."""
    await async_client.post(
        "/api/v1/auth/register",
        json={"email": "loginuser@example.com", "password": "Password123!"},
    )

    bad = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "loginuser@example.com", "password": "WrongPassword!"},
    )
    assert bad.status_code == 401

    good = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "loginuser@example.com", "password": "Password123!"},
    )
    assert good.status_code == 200
    assert "access_token" in good.json()


@pytest.mark.asyncio
async def test_refresh_and_logout_flow(async_client):
    """Refresh rotates token; logout revokes refresh tokens."""
    reg = await async_client.post(
        "/api/v1/auth/register",
        json={"email": "refresh@example.com", "password": "Password123!"},
    )
    tokens = reg.json()

    refreshed = await async_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refreshed.status_code == 200
    new_tokens = refreshed.json()
    assert new_tokens["refresh_token"] != tokens["refresh_token"]

    # Old refresh token must be rejected after rotation
    reused = await async_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert reused.status_code == 401

    logout_resp = await async_client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert logout_resp.status_code == 200

    after_logout = await async_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": new_tokens["refresh_token"]},
    )
    assert after_logout.status_code == 401


@pytest.mark.asyncio
async def test_me_requires_auth(async_client):
    """GET /api/v1/me without token returns 401."""
    resp = await async_client.get("/api/v1/me")
    assert resp.status_code == 401
