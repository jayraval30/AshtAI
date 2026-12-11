"""
API tests for POST /api/v1/profiles/{id}/reading.
Covers happy path, validation failure & retry, fallback, safety rejection,
DB cache hits, auth & owner scoping, per-user rate limit, and 503 resilience.
"""
from __future__ import annotations

import json
from typing import Any, Dict
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import func, select

from app.ai.llm.exceptions import LLMPayloadTooLargeError, LLMRateLimitError, LLMTimeoutError
from app.ai.pipeline.factors import build_chart_evidence
from app.ai.pipeline.translate import get_planet_label, get_sign_label
from app.config import settings
from app.models.chart_reading import ChartReading
from tests.conftest import test_session_factory as db_session_factory


async def _register_and_create_profile(
    async_client,
    email: str = "reader@example.com",
) -> tuple[dict[str, str], str, Dict[str, Any]]:
    reg = await async_client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!"},
    )
    assert reg.status_code == 200
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    prof = await async_client.post(
        "/api/v1/profiles",
        json={
            "name": "Reading Person",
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

    chart_resp = await async_client.post(
        f"/api/v1/profiles/{profile_id}/chart", headers=headers
    )
    assert chart_resp.status_code == 200
    return headers, profile_id, chart_resp.json()["chart_data"]


def _build_grounded_llm_json(
    chart_data: Dict[str, Any],
    lang: str = "en",
    focus: str = "general",
) -> str:
    ev = build_chart_evidence(chart_data, focus=focus)
    plan = ev.reading_plan
    asc_sign = get_sign_label(chart_data["ascendant"]["sign"], lang)
    moon = chart_data["planets"]["Moon"]
    sun = chart_data["planets"]["Sun"]
    moon_label = get_planet_label("Moon", lang)
    moon_sign = get_sign_label(moon["sign"], lang)
    sun_label = get_planet_label("Sun", lang)
    sun_sign = get_sign_label(sun["sign"], lang)
    lagna_label = get_planet_label("Ascendant", lang)

    maha = chart_data["dasha"].get("current_mahadasha") or {"lord": "Jupiter", "start": "2020-01-01", "end": "2036-01-01"}
    antar = chart_data["dasha"].get("current_antardasha") or {"lord": "Saturn", "start": "2025-01-01", "end": "2027-01-01"}
    maha_lbl = get_planet_label(maha["lord"], lang)
    antar_lbl = get_planet_label(antar["lord"], lang)

    if lang == "gu":
        sum_txt = f"{lagna_label} {asc_sign} અને {moon_label} {moon_sign} રાશિમાં (ભાવ {moon['house']}) સંતુલન સૂચવી શકે છે."
        per_txt = f"{sun_label} {sun_sign} રાશિમાં (ભાવ {sun['house']}) પૂર્ણતાવાદ તરફનું વલણ દર્શાવી શકે છે."
        maha_txt = f"{maha_lbl} મહાદશા અને {antar_lbl} અંતર્દશા ધીરજ અને સંતુલન સૂચવી શકે છે."
        str_txt = f"{moon_label} {moon_sign} રાશિમાં સ્થિરતા આપી શકે છે."
        chl_txt = f"{sun_label} {sun_sign} રાશિમાં સંયમ માગી શકે છે."
        sug_txt = "નિયમિત દિનચર્યા મદદરૂપ થઈ શકે છે."
        disclaimer = "આ વાંચન માત્ર આત્મચિંતન માટે છે."
    elif lang == "hi":
        sum_txt = f"{lagna_label} {asc_sign} तथा {moon_label} {moon_sign} राशि (भाव {moon['house']}) में संतुलन का संकेत दे सकता है।"
        per_txt = f"{sun_label} {sun_sign} राशि (भाव {sun['house']}) में पूर्णतावाद की प्रवृत्ति दर्शा सकता है।"
        maha_txt = f"{maha_lbl} महादशा और {antar_lbl} अंतर्दशा धैर्य का संकेत दे सकती है।"
        str_txt = f"{moon_label} {moon_sign} राशि में स्थिरता दे सकता है।"
        chl_txt = f"{sun_label} {sun_sign} राशि में संयम की आवश्यकता हो सकती है।"
        sug_txt = "नियमित दिनचर्या सहायक हो सकती है।"
        disclaimer = "यह पठन केवल आत्मचिंतन के लिए है।"
    else:
        sum_txt = f"With {lagna_label} in {asc_sign} and {moon_label} in {moon_sign} (house {moon['house']}), this chart may show balanced focus."
        per_txt = f"{sun_label} in {sun_sign} (house {sun['house']}) tends to shape core motivation."
        maha_txt = f"During {maha_lbl} Mahadasha and {antar_lbl} Antardasha, steady effort can be helpful."
        str_txt = f"{moon_label} in {moon_sign} may support calm focus."
        chl_txt = f"{sun_label} in {sun_sign} can require mindful pacing."
        sug_txt = "Consistent routines tend to support clarity."
        disclaimer = "For educational and reflective insight only."

    return json.dumps(
        {
            "summary": {"text": sum_txt, "evidence": plan.summary_factors},
            "personality": {"text": per_txt, "evidence": plan.personality_factors},
            "current_period": {"text": maha_txt, "evidence": plan.current_period_factors},
            "strengths": [
                {"text": str_txt, "evidence": sp.factor_ids}
                for sp in plan.strength_points
            ],
            "challenges": [
                {"text": chl_txt, "evidence": cp.factor_ids}
                for cp in plan.challenge_points
            ],
            "suggestions": [
                {"text": sug_txt, "evidence": sg.factor_ids}
                for sg in plan.suggestion_points
            ],
            "disclaimer": disclaimer,
        },
        ensure_ascii=False,
    )


@pytest.mark.asyncio
async def test_reading_happy_path_and_cache_hit(async_client):
    headers, profile_id, chart_data = await _register_and_create_profile(async_client)
    llm_json = _build_grounded_llm_json(chart_data, "en", focus="career")

    mock_gen = AsyncMock(return_value=llm_json)
    with patch("app.ai.llm.client.LLMClient.generate_strict", mock_gen):
        # Before generation, GET cached reading returns 204 without calling LLM
        before = await async_client.get(
            f"/api/v1/profiles/{profile_id}/reading",
            params={"language": "en", "focus": "career"},
            headers=headers,
        )
        assert before.status_code == 204
        assert mock_gen.await_count == 0

        first = await async_client.post(
            f"/api/v1/profiles/{profile_id}/reading",
            json={"language": "en", "focus": "career"},
            headers=headers,
        )
        assert first.status_code == 200
        body1 = first.json()
        assert body1["cached"] is False
        assert body1["is_fallback"] is False
        assert body1["language"] == "en"
        assert body1["focus"] == "career"
        assert body1["summary"]["evidence"]
        assert body1["strengths"][0]["evidence"]
        assert body1["disclaimer"]
        assert mock_gen.await_count == 1

        # GET now returns the cached reading immediately without calling LLM
        after = await async_client.get(
            f"/api/v1/profiles/{profile_id}/reading",
            params={"language": "en", "focus": "career"},
            headers=headers,
        )
        assert after.status_code == 200
        assert after.json()["cached"] is True
        assert after.json()["reading_id"] == body1["reading_id"]
        assert mock_gen.await_count == 1

        # Second POST with same snapshot + language + focus + prompt_version hits DB cache
        second = await async_client.post(
            f"/api/v1/profiles/{profile_id}/reading",
            json={"language": "en", "focus": "career"},
            headers=headers,
        )
        assert second.status_code == 200
        body2 = second.json()
        assert body2["cached"] is True
        assert body2["reading_id"] == body1["reading_id"]
        assert body2["chart_snapshot_id"] == body1["chart_snapshot_id"]
        assert mock_gen.await_count == 1  # Not called again

        # Different language misses cache and generates in Gujarati
        mock_gen.return_value = _build_grounded_llm_json(chart_data, "gu", focus="career")
        third = await async_client.post(
            f"/api/v1/profiles/{profile_id}/reading",
            json={"language": "gu", "focus": "career"},
            headers=headers,
        )
        assert third.status_code == 200
        assert third.json()["cached"] is False
        assert third.json()["language"] == "gu"
        assert mock_gen.await_count == 2


@pytest.mark.asyncio
async def test_reading_validation_failure_retry_and_fallback(async_client):
    headers, profile_id, chart_data = await _register_and_create_profile(
        async_client, "retry@example.com"
    )
    valid_json = _build_grounded_llm_json(chart_data, "en")
    bad_payload = json.loads(valid_json)
    # Pick a guaranteed wrong sign for Moon
    wrong_sign = "Capricorn" if chart_data["planets"]["Moon"]["sign"] != "Capricorn" else "Aries"
    bad_payload["summary"]["text"] = f"Moon in {wrong_sign} drives your emotions."
    bad_json = json.dumps(bad_payload)

    # 1. Invalid once -> retry succeeds
    mock_retry_ok = AsyncMock(side_effect=[bad_json, valid_json])
    with patch("app.ai.llm.client.LLMClient.generate_strict", mock_retry_ok):
        resp = await async_client.post(
            f"/api/v1/profiles/{profile_id}/reading",
            json={"language": "en", "focus": "general"},
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_fallback"] is False
        assert mock_retry_ok.await_count == 2

    # 2. Invalid twice -> deterministic safe fallback (and not cached in DB)
    mock_always_bad = AsyncMock(return_value=bad_json)
    with patch("app.ai.llm.client.LLMClient.generate_strict", mock_always_bad):
        resp2 = await async_client.post(
            f"/api/v1/profiles/{profile_id}/reading",
            json={"language": "en", "focus": "relationships"},
            headers=headers,
        )
        assert resp2.status_code == 200
        data2 = resp2.json()
        assert data2["is_fallback"] is True
        assert data2["disclaimer"]
        assert mock_always_bad.await_count == 2

    async with db_session_factory() as session:
        fallback_count = await session.scalar(
            select(func.count(ChartReading.id)).where(ChartReading.is_fallback.is_(True))
        )
    assert fallback_count == 0


@pytest.mark.asyncio
async def test_reading_safety_rejection(async_client):
    headers, profile_id, _ = await _register_and_create_profile(
        async_client, "safety@example.com"
    )
    mock_gen = AsyncMock()
    with patch("app.ai.llm.client.LLMClient.generate_strict", mock_gen):
        for unsafe_focus in ("death", "when will i die", "medical diagnosis", "lottery"):
            resp = await async_client.post(
                f"/api/v1/profiles/{profile_id}/reading",
                json={"language": "en", "focus": unsafe_focus},
                headers=headers,
            )
            assert resp.status_code == 400
            assert resp.json()["detail"]
        assert mock_gen.await_count == 0

        # Non-unsafe unsupported focus gets 422
        invalid_resp = await async_client.post(
            f"/api/v1/profiles/{profile_id}/reading",
            json={"language": "en", "focus": "astro_unknown"},
            headers=headers,
        )
        assert invalid_resp.status_code == 422


@pytest.mark.asyncio
async def test_reading_auth_and_owner_scoping(async_client):
    owner_headers, profile_id, _ = await _register_and_create_profile(
        async_client, "owner@example.com"
    )
    # Unauthenticated
    unauth = await async_client.post(
        f"/api/v1/profiles/{profile_id}/reading",
        json={"language": "en", "focus": "general"},
    )
    assert unauth.status_code == 401

    # Different user cannot read owner's profile
    other = await async_client.post(
        "/api/v1/auth/register",
        json={"email": "other@example.com", "password": "Password123!"},
    )
    other_headers = {"Authorization": f"Bearer {other.json()['access_token']}"}
    forbidden = await async_client.post(
        f"/api/v1/profiles/{profile_id}/reading",
        json={"language": "en", "focus": "general"},
        headers=other_headers,
    )
    assert forbidden.status_code == 404
    assert owner_headers  # owner exists


@pytest.mark.asyncio
async def test_reading_rate_limit(async_client, monkeypatch):
    monkeypatch.setattr(settings, "reading_rate_limit_per_hour", 10)
    headers, profile_id, chart_data = await _register_and_create_profile(
        async_client, "ratelimit@example.com"
    )

    combos = [
        (lang, focus)
        for lang in ("en", "gu", "hi")
        for focus in ("general", "career", "relationships", "health_wellness")
    ]

    # 1. Pre-LLM validation errors (400/422) do NOT consume quota
    for bad_focus, expected_status in (("death", 400), ("bad_focus", 422)):
        bad_resp = await async_client.post(
            f"/api/v1/profiles/{profile_id}/reading",
            json={"language": "en", "focus": bad_focus},
            headers=headers,
        )
        assert bad_resp.status_code == expected_status

    # 2. Failed LLM calls (503) do NOT consume quota
    with patch(
        "app.ai.llm.client.LLMClient.generate_strict",
        AsyncMock(side_effect=LLMRateLimitError("Groq 429")),
    ):
        for _ in range(3):
            err_resp = await async_client.post(
                f"/api/v1/profiles/{profile_id}/reading",
                json={"language": "en", "focus": "general"},
                headers=headers,
            )
            assert err_resp.status_code == 503

    # 3. Ten real LLM generations succeed (400/422/503 above did not eat quota)
    def _mock_for_payload(messages, **kwargs):
        user_msg = messages[1]["content"]
        lang = "gu" if "Target Language: gu" in user_msg else ("hi" if "Target Language: hi" in user_msg else "en")
        focus = "general"
        for cand in ("career", "relationships", "health_wellness", "general"):
            if f"focused on: {cand}" in user_msg:
                focus = cand
                break
        return _build_grounded_llm_json(chart_data, lang, focus=focus)

    with patch(
        "app.ai.llm.client.LLMClient.generate_strict",
        AsyncMock(side_effect=_mock_for_payload),
    ) as mock_llm:
        for lang, focus in combos[:10]:
            ok = await async_client.post(
                f"/api/v1/profiles/{profile_id}/reading",
                json={"language": lang, "focus": focus},
                headers=headers,
            )
            assert ok.status_code == 200
            assert ok.json()["cached"] is False
        assert mock_llm.await_count == 10

        # 4. Cache hits do NOT consume quota and succeed even when quota is full
        for _ in range(5):
            cached_resp = await async_client.post(
                f"/api/v1/profiles/{profile_id}/reading",
                json={"language": "en", "focus": "general"},
                headers=headers,
            )
            assert cached_resp.status_code == 200
            assert cached_resp.json()["cached"] is True
        assert mock_llm.await_count == 10

        # 5. The 11th real LLM generation returns 429 without calling LLM
        lang_11, focus_11 = combos[10]
        blocked = await async_client.post(
            f"/api/v1/profiles/{profile_id}/reading",
            json={"language": lang_11, "focus": focus_11},
            headers=headers,
        )
        assert blocked.status_code == 429
        assert "Rate limit" in blocked.json()["detail"]
        assert mock_llm.await_count == 10


@pytest.mark.asyncio
async def test_reading_rate_limit_zero_is_unlimited(async_client, monkeypatch):
    monkeypatch.setattr(settings, "reading_rate_limit_per_hour", 0)
    headers, profile_id, chart_data = await _register_and_create_profile(
        async_client, "unlimited@example.com"
    )
    combos = [
        (lang, focus)
        for lang in ("en", "gu", "hi")
        for focus in ("general", "career", "relationships", "health_wellness")
    ]

    def _mock_for_payload(messages, **kwargs):
        user_msg = messages[1]["content"]
        lang = "gu" if "Target Language: gu" in user_msg else ("hi" if "Target Language: hi" in user_msg else "en")
        focus = "general"
        for cand in ("career", "relationships", "health_wellness", "general"):
            if f"focused on: {cand}" in user_msg:
                focus = cand
                break
        return _build_grounded_llm_json(chart_data, lang, focus=focus)

    with patch(
        "app.ai.llm.client.LLMClient.generate_strict",
        AsyncMock(side_effect=_mock_for_payload),
    ):
        for lang, focus in combos:
            resp = await async_client.post(
                f"/api/v1/profiles/{profile_id}/reading",
                json={"language": lang, "focus": focus},
                headers=headers,
            )
            assert resp.status_code == 200


@pytest.mark.asyncio
async def test_reading_returns_503_on_groq_429_or_timeout(async_client):
    headers, profile_id, _ = await _register_and_create_profile(
        async_client, "upstream503@example.com"
    )

    with patch(
        "app.ai.llm.client.LLMClient.generate_strict",
        AsyncMock(side_effect=LLMRateLimitError("Groq 429")),
    ):
        resp_429 = await async_client.post(
            f"/api/v1/profiles/{profile_id}/reading",
            json={"language": "en", "focus": "general"},
            headers=headers,
        )
        assert resp_429.status_code == 503
        assert "rate-limited" in resp_429.json()["detail"].lower()

    with patch(
        "app.ai.llm.client.LLMClient.generate_strict",
        AsyncMock(side_effect=LLMTimeoutError("Groq timeout")),
    ):
        resp_timeout = await async_client.post(
            f"/api/v1/profiles/{profile_id}/reading",
            json={"language": "en", "focus": "career"},
            headers=headers,
        )
        assert resp_timeout.status_code == 503
        assert "timed out" in resp_timeout.json()["detail"].lower()


@pytest.mark.asyncio
async def test_reading_returns_fallback_not_503_on_persistent_413(async_client):
    headers, profile_id, _ = await _register_and_create_profile(
        async_client, "payload413@example.com"
    )

    with patch(
        "app.ai.llm.client.LLMClient.generate_strict",
        AsyncMock(side_effect=LLMPayloadTooLargeError("413 Payload Too Large")),
    ) as mock_llm:
        resp = await async_client.post(
            f"/api/v1/profiles/{profile_id}/reading",
            json={"language": "en", "focus": "general"},
            headers=headers,
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["is_fallback"] is True
        assert body["summary"]["evidence"]
        assert body["disclaimer"]
        # Initial attempt + shrunk top-8 retry
        assert mock_llm.await_count == 2
