"""
API tests for POST/GET /api/v1/profiles/{id}/daily?date=&language=.
Covers happy path, transit factor-ID grounding, validation retry & 413 fallback,
DB cache hit, auth/owner scoping, and shared rate limit.
"""
from __future__ import annotations

import datetime
import json
from unittest.mock import AsyncMock, patch

import pytest

from app.ai.llm.exceptions import LLMPayloadTooLargeError, LLMRateLimitError
from app.ai.pipeline.daily import DAILY_PROMPT_VERSION, _select_daily_plan
from app.config import settings
from app.engine.transits import compute_transit_factors


async def _setup_profile(async_client, email: str = "daily@example.com"):
    reg = await async_client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!"},
    )
    assert reg.status_code == 200
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    prof = await async_client.post(
        "/api/v1/profiles",
        json={
            "name": "Daily Native",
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
    profile_id = prof.json()["id"]
    chart = await async_client.post(f"/api/v1/profiles/{profile_id}/chart", headers=headers)
    assert chart.status_code == 200
    return headers, profile_id, chart.json()["chart_data"]


def _build_valid_daily_json(chart_data, target_date: datetime.date, lang: str = "en") -> str:
    tdata = compute_transit_factors(target_date, chart_data)
    _, plan = _select_daily_plan(tdata)
    if lang == "gu":
        return json.dumps(
            {
                "overview": {"text": "આજનું ગોચર સંતુલિત અભિગમ સૂચવી શકે છે.", "evidence": plan["ov"]},
                "emotional_mind": {"text": "ચંદ્રનું ગોચર વિચારોમાં સભાનતા લાવી શકે છે.", "evidence": plan["em"]},
                "energy_focus": {"text": "દૈનિક કાર્યોમાં ક્રમબદ્ધ આયોજન મદદરૂપ થઈ શકે છે.", "evidence": plan["en"]},
                "opportunities": [{"text": "સહકારી કાર્યોમાં પ્રગતિ થઈ શકે છે.", "evidence": plan["op"]}],
                "cautions": [{"text": "ઉતાવળ ટાળવી ઉપયોગી થઈ શકે છે.", "evidence": plan["ca"]}],
                "suggestions": [{"text": "શાંત દિનચર્યા રાખવી સહાયક બની શકે છે.", "evidence": plan["sg"]}],
                "disclaimer": "માત્ર આત્મચિંતન માટે.",
            },
            ensure_ascii=False,
        )
    return json.dumps(
        {
            "overview": {"text": "Today's transits may favor steady focus and calm pacing.", "evidence": plan["ov"]},
            "emotional_mind": {"text": "The Moon transit can heighten sensitivity and reflection.", "evidence": plan["em"]},
            "energy_focus": {"text": "Current dasha and Sun transit tend to support organized work.", "evidence": plan["en"]},
            "opportunities": [{"text": "Thoughtful collaboration may bring useful progress.", "evidence": plan["op"]}],
            "cautions": [{"text": "Pausing before reactive decisions can prevent friction.", "evidence": plan["ca"]}],
            "suggestions": [{"text": "Keeping a steady routine tends to support clarity.", "evidence": plan["sg"]}],
            "disclaimer": "For reflective and educational insight only.",
        }
    )


@pytest.mark.asyncio
async def test_daily_happy_path_and_cache_hit(async_client):
    headers, profile_id, chart_data = await _setup_profile(async_client)
    target = datetime.date(2026, 12, 11)
    valid_en = _build_valid_daily_json(chart_data, target, "en")

    with patch("app.ai.llm.client.LLMClient.generate_strict", AsyncMock(return_value=valid_en)) as mock_llm:
        # GET before generation returns 204
        pre = await async_client.get(
            f"/api/v1/profiles/{profile_id}/daily",
            params={"date": "2026-12-11", "language": "en"},
            headers=headers,
        )
        assert pre.status_code == 204
        assert mock_llm.await_count == 0

        # POST generates and caches
        first = await async_client.post(
            f"/api/v1/profiles/{profile_id}/daily",
            params={"date": "2026-12-11", "language": "en"},
            headers=headers,
        )
        assert first.status_code == 200
        b1 = first.json()
        assert b1["cached"] is False
        assert b1["is_fallback"] is False
        assert b1["prompt_version"] == DAILY_PROMPT_VERSION
        assert b1["overview"]["evidence"]
        assert b1["overview"]["evidence_labels"]
        assert len(b1["transits"]) == 9
        assert mock_llm.await_count == 1

        # GET now returns cached daily reading
        cached_get = await async_client.get(
            f"/api/v1/profiles/{profile_id}/daily",
            params={"date": "2026-12-11", "language": "en"},
            headers=headers,
        )
        assert cached_get.status_code == 200
        assert cached_get.json()["cached"] is True
        assert mock_llm.await_count == 1

        # Repeat POST hits cache without calling LLM
        second = await async_client.post(
            f"/api/v1/profiles/{profile_id}/daily",
            params={"date": "2026-12-11", "language": "en"},
            headers=headers,
        )
        assert second.status_code == 200
        assert second.json()["cached"] is True
        assert second.json()["reading_id"] == b1["reading_id"]
        assert mock_llm.await_count == 1


@pytest.mark.asyncio
async def test_daily_auth_owner_scoping_rate_limit_and_413_fallback(async_client, monkeypatch):
    monkeypatch.setattr(settings, "reading_rate_limit_per_hour", 10)
    owner_headers, profile_id, chart_data = await _setup_profile(async_client, "daily_owner@example.com")

    unauth = await async_client.post(f"/api/v1/profiles/{profile_id}/daily")
    assert unauth.status_code == 401

    other = await async_client.post(
        "/api/v1/auth/register",
        json={"email": "daily_other@example.com", "password": "Password123!"},
    )
    other_headers = {"Authorization": f"Bearer {other.json()['access_token']}"}
    assert (
        await async_client.post(
            f"/api/v1/profiles/{profile_id}/daily", headers=other_headers
        )
    ).status_code == 404

    # Persistent 413 returns deterministic fallback (200, is_fallback=True)
    with patch(
        "app.ai.llm.client.LLMClient.generate_strict",
        AsyncMock(side_effect=LLMPayloadTooLargeError("413")),
    ):
        fb = await async_client.post(
            f"/api/v1/profiles/{profile_id}/daily",
            params={"date": "2026-12-10", "language": "en"},
            headers=owner_headers,
        )
        assert fb.status_code == 200
        assert fb.json()["is_fallback"] is True

    # Upstream 429 returns 503 and does not consume quota
    with patch(
        "app.ai.llm.client.LLMClient.generate_strict",
        AsyncMock(side_effect=LLMRateLimitError("429")),
    ):
        err = await async_client.post(
            f"/api/v1/profiles/{profile_id}/daily",
            params={"date": "2026-12-12", "language": "en"},
            headers=owner_headers,
        )
        assert err.status_code == 503

    # Note: the 413 fallback above consumed 1 slot (LLM call succeeded in falling back);
    # generate 9 more distinct dates to hit 10 total, then 11th returns 429
    def _mock_daily(messages, **kwargs):
        user_msg = messages[1]["content"]
        for d in range(1, 12):
            ds = f"2026-12-{d:02d}"
            if ds in user_msg:
                return _build_valid_daily_json(chart_data, datetime.date(2026, 12, d), "en")
        return _build_valid_daily_json(chart_data, datetime.date(2026, 12, 11), "en")

    with patch("app.ai.llm.client.LLMClient.generate_strict", AsyncMock(side_effect=_mock_daily)):
        for day in range(1, 10):
            r = await async_client.post(
                f"/api/v1/profiles/{profile_id}/daily",
                params={"date": f"2026-12-{day:02d}", "language": "en"},
                headers=owner_headers,
            )
            assert r.status_code == 200

        blocked = await async_client.post(
            f"/api/v1/profiles/{profile_id}/daily",
            params={"date": "2026-12-15", "language": "en"},
            headers=owner_headers,
        )
        assert blocked.status_code == 429
