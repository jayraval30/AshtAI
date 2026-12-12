"""
API tests for public GET /api/v1/panchang?date=&place_id= and place IDs.
"""
from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_panchang_public_and_cached_by_day_and_place(async_client):
    places_resp = await async_client.get("/api/v1/places", params={"q": "Mumbai"})
    assert places_resp.status_code == 200
    mumbai = places_resp.json()[0]
    assert mumbai["id"]

    # First call computes Panchang (uncached)
    resp1 = await async_client.get(
        "/api/v1/panchang",
        params={"date": "2026-01-14", "place_id": mumbai["id"]},
    )
    assert resp1.status_code == 200
    body1 = resp1.json()
    assert body1["cached"] is False
    assert body1["date"] == "2026-01-14"
    assert body1["tithi"]["name"] == "Krishna Ekadashi"
    assert body1["vara"]["en"] == "Wednesday (Budhavara)"
    assert body1["nakshatra"]["name"] == "Anuradha"
    assert body1["moon_sign"]["name"] == "Scorpio"
    assert body1["rahu_kalam"]["start"] < body1["rahu_kalam"]["end"]
    assert body1["gulika_kalam"]["start"] < body1["gulika_kalam"]["end"]
    assert body1["yamaganda"]["start"] < body1["yamaganda"]["end"]
    assert body1["abhijit_muhurta"]["start"] < body1["abhijit_muhurta"]["end"]
    assert body1["brahma_muhurta"]["start"] < body1["brahma_muhurta"]["end"]
    assert body1["vijaya_muhurta"]["start"] < body1["vijaya_muhurta"]["end"]
    assert body1["godhuli_muhurta"]["start"] < body1["godhuli_muhurta"]["end"]
    assert body1["nishita_muhurta"]["start"] < body1["nishita_muhurta"]["end"]
    assert len(body1["dur_muhurtam"]) >= 1
    assert len(body1["chandrabalam"]["good_signs"]) == 6
    assert len(body1["tarabalam"]["good_nakshatras"]) == 18
    assert "moon" in body1["pada_changes"] and "sun" in body1["pada_changes"]

    # Repeat call for same day + place hits cache
    resp2 = await async_client.get(
        "/api/v1/panchang",
        params={"date": "2026-01-14", "place_id": mumbai["id"]},
    )
    assert resp2.status_code == 200
    assert resp2.json()["cached"] is True

    # Different place misses cache
    resp3 = await async_client.get(
        "/api/v1/panchang",
        params={"date": "2026-01-14", "place_id": "offline:new-delhi-india"},
    )
    assert resp3.status_code == 200
    assert resp3.json()["cached"] is False

    # Unknown place_id returns 404
    missing = await async_client.get(
        "/api/v1/panchang",
        params={"date": "2026-01-14", "place_id": "offline:atlantis-nowhere"},
    )
    assert missing.status_code == 404
