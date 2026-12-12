"""
API tests for POST /api/v1/matching {profile_a_id, profile_b_id, language, include_narrative}.
Covers auth, owner scoping for both profiles, Ashtakoota + Manglik output,
DB caching, optional AI narrative grounding, safety/hedging rejection, retry, and fallback.
"""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch

import pytest

from app.ai.llm.exceptions import LLMRateLimitError
from app.ai.pipeline.matching import MATCHING_PROMPT_VERSION, _select_matching_plan
from app.engine.ashtakoota import compute_kundli_match


async def _register_and_create_two_profiles(
    async_client,
    email: str = "match@example.com",
) -> tuple[dict[str, str], str, str, dict, dict]:
    reg = await async_client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!"},
    )
    assert reg.status_code == 200
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    prof_a = await async_client.post(
        "/api/v1/profiles",
        json={
            "name": "Partner A",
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
            "name": "Partner B",
            "date": "1996-05-20",
            "time": "18:45:00",
            "lat": 19.0760,
            "lon": 72.8777,
            "timezone": "Asia/Kolkata",
            "place_name": "Mumbai, Maharashtra, India",
            "time_accuracy": "exact",
            "language": "en",
        },
        headers=headers,
    )
    assert prof_b.status_code == 201
    id_b = prof_b.json()["id"]

    chart_a = (await async_client.post(f"/api/v1/profiles/{id_a}/chart", headers=headers)).json()["chart_data"]
    chart_b = (await async_client.post(f"/api/v1/profiles/{id_b}/chart", headers=headers)).json()["chart_data"]
    return headers, id_a, id_b, chart_a, chart_b


def _build_valid_narrative_json(chart_a: dict, chart_b: dict, lang: str = "en") -> str:
    match_res = compute_kundli_match(chart_a, chart_b)
    _, plan = _select_matching_plan(match_res)
    if lang == "gu":
        return json.dumps(
            {
                "overview": {"text": "આ અષ્ટકૂટ મેળવણી સંતુલિત સુસંગતતા સૂચવી શકે છે.", "evidence": plan["ov"]},
                "strengths": [{"text": "સારા કૂટ ગુણો પરસ્પર સમજણમાં સહાયક બની શકે છે.", "evidence": plan["st"]}],
                "considerations": [{"text": "દોષ પરિહાર અને કુંડળીનું સંયુક્ત અવલોકન ઉપયોગી થઈ શકે છે.", "evidence": plan["co"]}],
                "suggestions": [{"text": "ખુલ્લો સંવાદ અને ધીરજ મદદરૂપ બની શકે છે.", "evidence": plan["sg"]}],
                "disclaimer": "માત્ર આત્મચિંતન માટે.",
            },
            ensure_ascii=False,
        )
    if lang == "hi":
        return json.dumps(
            {
                "overview": {"text": "यह अष्टकूट मिलान संतुलित अनुकूलता का संकेत दे सकता है।", "evidence": plan["ov"]},
                "strengths": [{"text": "उच्च कूट गुण आपसी समझ में सहायक हो सकते हैं।", "evidence": plan["st"]}],
                "considerations": [{"text": "दोष और मांगलिक स्थिति का समग्र अवलोकन उपयोगी हो सकता है।", "evidence": plan["co"]}],
                "suggestions": [{"text": "स्पष्ट संवाद और धैर्य लाभदायक हो सकते हैं।", "evidence": plan["sg"]}],
                "disclaimer": "केवल आत्मचिंतन के लिए।",
            },
            ensure_ascii=False,
        )
    return json.dumps(
        {
            "overview": {"text": "This Ashtakoota comparison may indicate balanced compatibility.", "evidence": plan["ov"]},
            "strengths": [{"text": "Higher-scoring kootas tend to support mutual understanding.", "evidence": plan["st"]}],
            "considerations": [{"text": "Dosha and Manglik notes can benefit from joint chart review.", "evidence": plan["co"]}],
            "suggestions": [{"text": "Clear communication tends to support long-term harmony.", "evidence": plan["sg"]}],
            "disclaimer": "For educational and reflective insight only.",
        }
    )


@pytest.mark.asyncio
async def test_matching_requires_auth(async_client):
    resp = await async_client.post(
        "/api/v1/matching",
        json={
            "profile_a_id": "00000000-0000-0000-0000-000000000001",
            "profile_b_id": "00000000-0000-0000-0000-000000000002",
            "language": "en",
        },
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_matching_enforces_ownership_on_both_profiles(async_client):
    headers_a, id_a, _, _, _ = await _register_and_create_two_profiles(
        async_client, "owner_a@example.com"
    )
    headers_b, id_b, _, _, _ = await _register_and_create_two_profiles(
        async_client, "owner_b@example.com"
    )

    # User A tries to match own profile A with User B's profile B -> 404
    resp = await async_client.post(
        "/api/v1/matching",
        json={"profile_a_id": id_a, "profile_b_id": id_b, "language": "en"},
        headers=headers_a,
    )
    assert resp.status_code == 404

    # User B tries to match User A's profile A with own profile B -> 404
    resp2 = await async_client.post(
        "/api/v1/matching",
        json={"profile_a_id": id_a, "profile_b_id": id_b, "language": "en"},
        headers=headers_b,
    )
    assert resp2.status_code == 404


@pytest.mark.asyncio
async def test_matching_happy_path_and_caching(async_client):
    headers, id_a, id_b, _, _ = await _register_and_create_two_profiles(async_client)

    first = await async_client.post(
        "/api/v1/matching",
        json={"profile_a_id": id_a, "profile_b_id": id_b, "language": "en"},
        headers=headers,
    )
    assert first.status_code == 200
    body1 = first.json()
    assert body1["cached"] is False
    assert body1["total_points"] == 36.0
    assert 0.0 <= body1["obtained_points"] <= 36.0
    assert len(body1["kootas"]) == 8
    assert [k["key"] for k in body1["kootas"]] == [
        "varna", "vashya", "tara", "yoni", "graha_maitri", "gana", "bhakoot", "nadi"
    ]
    assert len(body1["doshas"]) == 3
    assert set(body1["manglik"]["partner_a"]["references"].keys()) == {"lagna", "moon", "venus"}
    assert set(body1["manglik"]["partner_b"]["references"].keys()) == {"lagna", "moon", "venus"}
    assert body1["manglik"]["partner_a"]["method_used"]
    assert body1["narrative"] is None

    # Repeat request hits cache
    second = await async_client.post(
        "/api/v1/matching",
        json={"profile_a_id": id_a, "profile_b_id": id_b, "language": "en"},
        headers=headers,
    )
    assert second.status_code == 200
    body2 = second.json()
    assert body2["cached"] is True
    assert body2["match_id"] == body1["match_id"]
    assert body2["obtained_points"] == body1["obtained_points"]


@pytest.mark.asyncio
async def test_matching_optional_narrative_safety_and_caching(async_client):
    headers, id_a, id_b, chart_a, chart_b = await _register_and_create_two_profiles(
        async_client, "narr@example.com"
    )
    valid_en = _build_valid_narrative_json(chart_a, chart_b, "en")

    with patch("app.ai.llm.client.LLMClient.generate_strict", AsyncMock(return_value=valid_en)) as mock_llm:
        resp1 = await async_client.post(
            "/api/v1/matching",
            json={
                "profile_a_id": id_a,
                "profile_b_id": id_b,
                "language": "en",
                "include_narrative": True,
            },
            headers=headers,
        )
        assert resp1.status_code == 200
        b1 = resp1.json()
        assert b1["is_fallback"] is False
        assert b1["narrative_cached"] is False
        assert b1["prompt_version"] == MATCHING_PROMPT_VERSION
        assert b1["narrative"]["overview"]["evidence"]
        assert b1["narrative"]["overview"]["evidence_labels"]
        assert mock_llm.await_count == 1

        # Second call returns cached narrative without invoking LLM
        resp2 = await async_client.post(
            "/api/v1/matching",
            json={
                "profile_a_id": id_a,
                "profile_b_id": id_b,
                "language": "en",
                "include_narrative": True,
            },
            headers=headers,
        )
        assert resp2.status_code == 200
        b2 = resp2.json()
        assert b2["cached"] is True
        assert b2["narrative_cached"] is True
        assert mock_llm.await_count == 1

    # Unsafe output (marriage guarantee / fear language) triggers validation retry -> fallback
    unsafe_payload = json.loads(valid_en)
    unsafe_payload["overview"]["text"] = "Marriage is guaranteed and 100% compatible, or widowhood will occur."
    unsafe_json = json.dumps(unsafe_payload)
    with patch("app.ai.llm.client.LLMClient.generate_strict", AsyncMock(return_value=unsafe_json)) as mock_bad:
        resp_gu = await async_client.post(
            "/api/v1/matching",
            json={
                "profile_a_id": id_a,
                "profile_b_id": id_b,
                "language": "gu",
                "include_narrative": True,
            },
            headers=headers,
        )
        assert resp_gu.status_code == 200
        b_gu = resp_gu.json()
        assert b_gu["is_fallback"] is True
        assert b_gu["language"] == "gu"
        assert mock_bad.await_count == 2  # initial + 1 corrective retry

    # 503 resilience when LLM rate-limited
    with patch("app.ai.llm.client.LLMClient.generate_strict", AsyncMock(side_effect=LLMRateLimitError("429"))):
        resp_503 = await async_client.post(
            "/api/v1/matching",
            json={
                "profile_a_id": id_a,
                "profile_b_id": id_b,
                "language": "hi",
                "include_narrative": True,
            },
            headers=headers,
        )
        assert resp_503.status_code == 503
