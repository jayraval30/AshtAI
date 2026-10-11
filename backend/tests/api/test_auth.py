"""
Tests for authentication API routes.
"""
import pytest

@pytest.mark.asyncio
async def test_register_flow(async_client):
    """Verifies user registration endpoint."""
    payload = {
        "email": "testuser@astroplatform.com",
        "password": "Password123!",
        "language": "en"
    }
    response = await async_client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data

@pytest.mark.asyncio
async def test_login_flow(async_client):
    """Verifies user login endpoint."""
    payload = {
        "email": "testuser@astroplatform.com",
        "password": "Password123!"
    }
    response = await async_client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
