"""
Tests for API health check endpoints.
"""
import pytest


@pytest.mark.asyncio
async def test_health_endpoint(async_client):
    """Verifies that GET /api/v1/health returns status ok."""
    response = await async_client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "backend"

@pytest.mark.asyncio
async def test_root_health_endpoint(async_client):
    """Verifies that GET /health returns status ok."""
    response = await async_client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
