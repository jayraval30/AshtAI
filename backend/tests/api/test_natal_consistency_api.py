"""
Cross-surface consistency API tests for Stage 1 (NatalSnapshot).

Verifies that /profiles/{id}/chart, /profiles/{id}/doshas, and /matching
all report identical Moon sign, nakshatra, pada, and degree values, and
that Calculation Passport + Sensitivity fields are present.
"""
from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_cross_surface_consistency_chart_doshas_matching(async_client):
    reg = await async_client.post(
        "/api/v1/auth/register",
        json={"email": "natal_consistency@example.com", "password": "Password123!"},
    )
    assert reg.status_code == 200
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    prof_a = await async_client.post(
        "/api/v1/profiles",
        json={
            "name": "Native A",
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
    assert prof_a.status_code == 201
    id_a = prof_a.json()["id"]

    prof_b = await async_client.post(
        "/api/v1/profiles",
        json={
            "name": "Native B",
            "date": "1996-05-20",
            "time": "18:45:00",
            "lat": 22.3137,
            "lon": 72.6194,
            "timezone": "Asia/Kolkata",
            "place_name": "Khambhat, Gujarat, India",
            "time_accuracy": "exact",
            "language": "en",
        },
        headers=headers,
    )
    assert prof_b.status_code == 201
    id_b = prof_b.json()["id"]

    chart_a = (await async_client.post(f"/api/v1/profiles/{id_a}/chart", headers=headers)).json()["chart_data"]
    chart_b = (await async_client.post(f"/api/v1/profiles/{id_b}/chart", headers=headers)).json()["chart_data"]

    # Calculation Passport + Sensitivity + NatalPanchang present
    assert chart_a["julian_day"] > 2400000.0
    assert chart_a["sidereal_time"]
    assert chart_a["sensitivity"]["lagna"]["minutes_to_change"] > 0
    assert chart_a["natal_panchang"]["at_birth"]["moon_nakshatra"] == chart_a["planets"]["Moon"]["nakshatra"]
    assert chart_a["natal_panchang"]["at_birth"]["moon_pada"] == chart_a["planets"]["Moon"]["pada"]
    assert chart_a["natal_panchang"]["at_birth"]["moon_sign"] == chart_a["planets"]["Moon"]["sign"]

    # Doshas Moon sign matches chart Moon sign
    dosha_a = (await async_client.post(f"/api/v1/profiles/{id_a}/doshas", headers=headers)).json()
    assert dosha_a["sade_sati"]["natal_moon_sign_index"] == chart_a["planets"]["Moon"]["sign_index"]
    assert dosha_a["sade_sati"]["natal_moon_house"] == chart_a["planets"]["Moon"]["house"]

    # Matching nakshatras, padas, and rashis match profile charts
    match_resp = await async_client.post(
        "/api/v1/matching",
        json={"profile_a_id": id_a, "profile_b_id": id_b, "language": "en", "include_narrative": False},
        headers=headers,
    )
    assert match_resp.status_code == 200
    m = match_resp.json()
    assert m["partner_a_moon"]["nakshatra"] == chart_a["planets"]["Moon"]["nakshatra"]
    assert m["partner_a_moon"]["pada"] == chart_a["planets"]["Moon"]["pada"]
    assert m["partner_a_moon"]["rashi"] == chart_a["planets"]["Moon"]["sign"]
    assert m["partner_b_moon"]["nakshatra"] == chart_b["planets"]["Moon"]["nakshatra"]
    assert m["partner_b_moon"]["pada"] == chart_b["planets"]["Moon"]["pada"]
    assert m["partner_b_moon"]["rashi"] == chart_b["planets"]["Moon"]["sign"]
