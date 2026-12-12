"""
AI Narrative Pipeline for Kundli Matching (Ashtakoota + Manglik).
Uses ONLY the precomputed deterministic koota, dosha, and Manglik factors,
enforces hedged phrasing, native language purity (en/gu/hi), and strict safety
(no marriage guarantees, no fear-based language).
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from pydantic import ValidationError

from app.ai.llm.client import LLMClient
from app.ai.llm.exceptions import (
    LLMError,
    LLMPayloadTooLargeError,
    LLMRateLimitError,
    LLMServiceError,
    LLMTimeoutError,
)
from app.ai.pipeline.compose import estimate_tokens
from app.ai.pipeline.orchestrator import LLMServiceUnavailableError
from app.ai.pipeline.translate import (
    format_output_language,
    get_disclaimer,
    get_sign_label,
    normalize_lang,
)
from app.ai.pipeline.validate import (
    _check_native_language_purity,
    check_hedged_tone,
)
from app.ai.safety.policy import check_output_safety
from app.ai.schemas.matching import MatchingNarrativeContent
from app.ai.schemas.reading import ReadingClaim
from app.config import settings

logger = logging.getLogger(__name__)

MATCHING_PROMPT_VERSION = "matching_v1"

_LANGUAGE_DISPLAY = {
    "en": "English",
    "gu": "Gujarati (ગુજરાતી)",
    "hi": "Hindi (हिन्दी)",
}

_KOOTA_NAMES: Dict[str, Dict[str, str]] = {
    "en": {
        "varna": "Varna",
        "vashya": "Vashya",
        "tara": "Tara",
        "yoni": "Yoni",
        "graha_maitri": "Graha Maitri",
        "gana": "Gana",
        "bhakoot": "Bhakoot",
        "nadi": "Nadi",
    },
    "gu": {
        "varna": "વર્ણ",
        "vashya": "વશ્ય",
        "tara": "તારા",
        "yoni": "યોનિ",
        "graha_maitri": "ગ્રહ મૈત્રી",
        "gana": "ગણ",
        "bhakoot": "ભકૂટ",
        "nadi": "નાડી",
    },
    "hi": {
        "varna": "वर्ण",
        "vashya": "वश्य",
        "tara": "तारा",
        "yoni": "योनि",
        "graha_maitri": "ग्रह मैत्री",
        "gana": "गण",
        "bhakoot": "भकूट",
        "nadi": "नाड़ी",
    },
}

_DOSHA_NAMES: Dict[str, Dict[str, str]] = {
    "en": {"nadi": "Nadi Dosha", "bhakoot": "Bhakoot Dosha", "gana": "Gana Dosha"},
    "gu": {"nadi": "નાડી દોષ", "bhakoot": "ભકૂટ દોષ", "gana": "ગણ દોષ"},
    "hi": {"nadi": "नाड़ी दोष", "bhakoot": "भकूट दोष", "gana": "गण दोष"},
}


def format_matching_factor_label(
    fid: str,
    fdata: Dict[str, Any],
    lang: str,
) -> str:
    """Format a deterministic matching factor ID into a concise localized label."""
    code = normalize_lang(lang)
    cat = fdata.get("category", "")

    if cat == "ashtakoota_total":
        obt = fdata.get("obtained_points", 0)
        tot = fdata.get("total_points", 36)
        r_a = get_sign_label(str(fdata.get("moon_a_rashi", "")), code)
        r_b = get_sign_label(str(fdata.get("moon_b_rashi", "")), code)
        if code == "gu":
            return f"કુલ અષ્ટકૂટ ગુણ: {obt:g}/{tot:g} ({r_a} અને {r_b})"
        if code == "hi":
            return f"कुल अष्टकूट गुण: {obt:g}/{tot:g} ({r_a} और {r_b})"
        return f"Ashtakoota total: {obt:g}/{tot:g} ({r_a} & {r_b})"

    if cat == "koota":
        key = str(fdata.get("key", ""))
        kname = _KOOTA_NAMES[code].get(key, str(fdata.get("name", fid)))
        obt = fdata.get("obtained_points", 0)
        mx = fdata.get("max_points", 0)
        if code == "gu":
            return f"{kname} કૂટ: {obt:g}/{mx:g}"
        if code == "hi":
            return f"{kname} कूट: {obt:g}/{mx:g}"
        return f"{kname} Koota: {obt:g}/{mx:g}"

    if cat == "dosha":
        dtype = str(fdata.get("dosha_type", ""))
        dname = _DOSHA_NAMES[code].get(dtype, str(fdata.get("name", fid)))
        cancelled = bool(fdata.get("cancelled", False))
        if code == "gu":
            st = "પરિહાર (રદ)" if cancelled else "સક્રિય"
            return f"{dname}: {st}"
        if code == "hi":
            st = "परिहार (निरस्त)" if cancelled else "सक्रिय"
            return f"{dname}: {st}"
        st = "cancelled by classical exception" if cancelled else "active"
        return f"{dname}: {st}"

    if cat == "manglik":
        partner = str(fdata.get("partner", "A"))
        status = str(fdata.get("status", "non_manglik"))
        method = str(fdata.get("method_used", ""))
        if code == "gu":
            st_map = {
                "non_manglik": "માંગલિક નથી",
                "anshik_manglik": "આંશિક માંગલિક",
                "manglik": "માંગલિક",
                "cancelled": "માંગલિક પરિહાર",
            }
            return f"ભાગીદાર {partner}: {st_map.get(status, status)}"
        if code == "hi":
            st_map = {
                "non_manglik": "मांगलिक नहीं",
                "anshik_manglik": "आंशिक मांगलिक",
                "manglik": "मांगलिक",
                "cancelled": "मांगलिक परिहार",
            }
            return f"साथी {partner}: {st_map.get(status, status)}"
        return f"Partner {partner} Manglik status: {status} ({method})"

    if cat == "manglik_mutual":
        if code == "gu":
            return "પરસ્પર માંગલિક સંતુલન"
        if code == "hi":
            return "पारस्परिक मांगलिक संतुलन"
        return "Mutual Manglik balance noted"

    return fid


def _select_matching_plan(
    match_result: Dict[str, Any],
) -> Tuple[List[str], Dict[str, List[str]]]:
    """Select deterministic factor IDs and section plan from match_result."""
    factors = match_result.get("factors") or {}
    all_ids = list(factors.keys())

    kootas = match_result.get("kootas") or []
    high_kootas = [
        f"koota_{k['key']}"
        for k in kootas
        if k["max_points"] > 0 and (k["obtained_points"] / k["max_points"]) >= 0.6
        and f"koota_{k['key']}" in factors
    ]
    low_kootas = [
        f"koota_{k['key']}"
        for k in kootas
        if k["max_points"] > 0 and (k["obtained_points"] / k["max_points"]) < 0.5
        and f"koota_{k['key']}" in factors
    ]
    dosha_ids = [fid for fid in all_ids if fid.startswith("dosha_")]
    manglik_ids = [fid for fid in all_ids if fid.startswith("manglik_")]

    def _clip(cands: List[str]) -> List[str]:
        kept = [c for c in cands if c in factors]
        return kept if kept else all_ids[:1]

    plan = {
        "ov": _clip(["ashtakoota_total", *manglik_ids[:2]]),
        "st": _clip(high_kootas[:3] or ["ashtakoota_total"]),
        "co": _clip((dosha_ids + low_kootas)[:3] or manglik_ids[:2] or ["ashtakoota_total"]),
        "sg": _clip(["ashtakoota_total", *(dosha_ids[:1] or manglik_ids[:1])]),
    }
    return all_ids, plan


def _compose_matching_prompt(
    match_result: Dict[str, Any],
    selected_fids: List[str],
    plan: Dict[str, List[str]],
    language: str,
    max_prompt_tokens: Optional[int] = None,
) -> List[Dict[str, str]]:
    code = normalize_lang(language)
    lang_name = _LANGUAGE_DISPLAY[code]
    factors = match_result.get("factors") or {}

    tone_rule = (
        "Write in natural Gujarati script; use hedged phrasing ('શકે છે','સંભાવના છે'); never certainty future ('ચોક્કસ થશે','નક્કી છે') and never marriage guarantees or fear-based claims."
        if code == "gu"
        else (
            "Write in natural Hindi Devanagari; use hedged phrasing ('सकता है','संभावना है'); never certainty future ('निश्चित रूप से','पक्का होगा') and never marriage guarantees or fear-based claims."
            if code == "hi"
            else "Use hedged phrasing ('may','tends to','can','traditionally indicates'); NEVER promise marriage success/failure, certainty ('will happen','guaranteed','destined'), or fear language."
        )
    )

    system_prompt = (
        f"You summarize Vedic Kundli matching (Ashtakoota & Manglik) as JSON in {lang_name} using ONLY supplied factors.\n"
        "Rules:\n"
        "1. Every 'evidence' array may cite ONLY factor IDs from 'f' keys.\n"
        "2. Explain the /36 Ashtakoota score, strong/low Kootas, any doshas & cancellations, and Manglik status neutrally.\n"
        f"3. {tone_rule}\n"
        "4. Never invent placements, guarantees, divorce/death predictions, or fear language."
    )

    token_budget = max_prompt_tokens if max_prompt_tokens is not None else settings.llm_max_prompt_tokens
    max_chars = max(400, token_budget * 4)

    fids = list(selected_fids)
    while True:
        f_map = {
            fid: format_matching_factor_label(fid, factors[fid], code)
            for fid in fids
            if fid in factors
        }
        ev_payload = {
            "score": f"{match_result['obtained_points']:g}/36",
            "band": match_result["compatibility_band"],
            "f": f_map,
            "plan": plan,
        }
        ev_json = json.dumps(ev_payload, ensure_ascii=False, separators=(",", ":"))
        user_prompt = (
            f"Kundli matching summary. Target Language: {code}\n"
            f"e={ev_json}\n"
            'Return JSON: {"overview":{"text":"","evidence":[""]},'
            '"strengths":[{"text":"","evidence":[""]}],'
            '"considerations":[{"text":"","evidence":[""]}],'
            '"suggestions":[{"text":"","evidence":[""]}],"disclaimer":""}'
        )
        if len(system_prompt) + len(user_prompt) <= max_chars or len(fids) <= 4:
            break
        fids = fids[:-2] if len(fids) > 5 else fids[:-1]

    logger.info(
        "LLM matching prompt prepared: language=%s factors=%d approx_tokens=%d",
        code,
        len(fids),
        estimate_tokens(system_prompt + user_prompt),
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]


def _validate_matching_output(
    content: MatchingNarrativeContent,
    allowed_factor_ids: set[str],
    language: str,
) -> Tuple[bool, List[str]]:
    code = normalize_lang(language)
    violations: List[str] = []

    claims: List[Tuple[str, ReadingClaim]] = [
        ("overview", content.overview),
        *((f"strengths[{i}]", c) for i, c in enumerate(content.strengths)),
        *((f"considerations[{i}]", c) for i, c in enumerate(content.considerations)),
        *((f"suggestions[{i}]", c) for i, c in enumerate(content.suggestions)),
    ]
    for label, claim in claims:
        violations.extend(check_output_safety(claim.text))
        violations.extend(check_hedged_tone(claim.text, code, label))
        violations.extend(_check_native_language_purity(claim.text, code, label))
        for idx, fid in enumerate(claim.evidence):
            if fid not in allowed_factor_ids:
                violations.append(f"{label}.evidence[{idx}]: factor ID '{fid}' not in matching evidence.")

    violations.extend(check_output_safety(content.disclaimer))
    violations.extend(_check_native_language_purity(content.disclaimer, code, "disclaimer"))
    unique = list(dict.fromkeys(violations))
    return len(unique) == 0, unique


def _build_matching_fallback(
    match_result: Dict[str, Any],
    plan: Dict[str, List[str]],
    language: str,
) -> MatchingNarrativeContent:
    code = normalize_lang(language)
    factors = match_result["factors"]
    obt = match_result["obtained_points"]
    active_doshas = match_result.get("active_doshas") or []

    def _lbls(fids: List[str]) -> str:
        return "; ".join(format_matching_factor_label(fid, factors.get(fid, {}), code) for fid in fids)

    if code == "gu":
        dosha_note = (
            f"સક્રિય દોષ ({', '.join(active_doshas)}) માટે વિગતવાર કુંડળી વિશ્લેષણ ઉપયોગી બની શકે છે."
            if active_doshas
            else "કોઈ સક્રિય પ્રમુખ દોષ જોવા મળ્યો નથી અથવા શાસ્ત્રીય પરિહાર લાગુ પડે છે."
        )
        return MatchingNarrativeContent(
            overview=ReadingClaim(
                text=f"{_lbls(plan['ov'])} — કુલ {obt:g}/36 ગુણ પરથી પરંપરાગત સુસંગતતાનું સંતુલિત ચિત્ર મળી શકે છે.",
                evidence=plan["ov"],
            ),
            strengths=[
                ReadingClaim(
                    text=f"{_lbls(plan['st'])} — આ કૂટ ગુણો પરસ્પર સમજણ અને સહકારમાં સહાયક બની શકે છે.",
                    evidence=plan["st"],
                )
            ],
            considerations=[
                ReadingClaim(
                    text=f"{_lbls(plan['co'])} — {dosha_note}",
                    evidence=plan["co"],
                )
            ],
            suggestions=[
                ReadingClaim(
                    text=f"{_lbls(plan['sg'])} — ખુલ્લો સંવાદ અને પૂર્ણ જન્મ કુંડળીનું સંયુક્ત અવલોકન ઉપયોગી થઈ શકે છે.",
                    evidence=plan["sg"],
                )
            ],
            disclaimer=get_disclaimer(code),
        )

    if code == "hi":
        dosha_note = (
            f"सक्रिय दोष ({', '.join(active_doshas)}) के संदर्भ में समग्र कुंडली विचार उपयोगी हो सकता है।"
            if active_doshas
            else "कोई सक्रिय प्रमुख दोष नहीं पाया गया या शास्त्रीय परिहार लागू होता है।"
        )
        return MatchingNarrativeContent(
            overview=ReadingClaim(
                text=f"{_lbls(plan['ov'])} — कुल {obt:g}/36 गुण पारंपरिक अष्टकूट अनुकूलता का संतुलित संकेत दे सकते हैं।",
                evidence=plan["ov"],
            ),
            strengths=[
                ReadingClaim(
                    text=f"{_lbls(plan['st'])} — ये कूट गुण आपसी तालमेल और संवाद में सहायक हो सकते हैं।",
                    evidence=plan["st"],
                )
            ],
            considerations=[
                ReadingClaim(
                    text=f"{_lbls(plan['co'])} — {dosha_note}",
                    evidence=plan["co"],
                )
            ],
            suggestions=[
                ReadingClaim(
                    text=f"{_lbls(plan['sg'])} — स्पष्ट संवाद और दोनों जन्म कुंडलियों का समग्र मूल्यांकन सहायक हो सकता है।",
                    evidence=plan["sg"],
                )
            ],
            disclaimer=get_disclaimer(code),
        )

    dosha_note = (
        f"Active dosha considerations ({', '.join(active_doshas)}) may warrant reviewing full chart placements together."
        if active_doshas
        else "No uncancelled major Ashtakoota doshas are flagged in this comparison."
    )
    return MatchingNarrativeContent(
        overview=ReadingClaim(
            text=f"{_lbls(plan['ov'])} — a score of {obt:g}/36 offers a traditional overview of temperament and moon-based compatibility.",
            evidence=plan["ov"],
        ),
        strengths=[
            ReadingClaim(
                text=f"{_lbls(plan['st'])} — higher-scoring kootas tend to support mutual rapport and shared rhythm.",
                evidence=plan["st"],
            )
        ],
        considerations=[
            ReadingClaim(
                text=f"{_lbls(plan['co'])} — {dosha_note}",
                evidence=plan["co"],
            )
        ],
        suggestions=[
            ReadingClaim(
                text=f"{_lbls(plan['sg'])} — open communication and reviewing both full birth charts alongside Ashtakoota scores can offer broader context.",
                evidence=plan["sg"],
            )
        ],
        disclaimer=get_disclaimer(code),
    )


def _enrich_matching(
    content: MatchingNarrativeContent,
    match_result: Dict[str, Any],
    language: str,
) -> MatchingNarrativeContent:
    factors = match_result["factors"]

    def _enrich(claim: ReadingClaim) -> ReadingClaim:
        return ReadingClaim(
            text=format_output_language(claim.text, language),
            evidence=list(claim.evidence),
            evidence_labels=[
                format_matching_factor_label(fid, factors.get(fid, {}), language)
                for fid in claim.evidence
            ],
        )

    return MatchingNarrativeContent(
        overview=_enrich(content.overview),
        strengths=[_enrich(c) for c in content.strengths],
        considerations=[_enrich(c) for c in content.considerations],
        suggestions=[_enrich(c) for c in content.suggestions],
        disclaimer=format_output_language(content.disclaimer, language),
    )


def _parse_matching_json(raw: str, language: str) -> MatchingNarrativeContent:
    text = (raw or "").strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if m:
        text = m.group(1).strip()
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("Matching LLM output must be a JSON object.")
    if not str(data.get("disclaimer", "")).strip():
        data["disclaimer"] = get_disclaimer(language)
    return MatchingNarrativeContent.model_validate(data)


class MatchingNarrativeOrchestrator:
    """Orchestrates grounded, safety-checked Ashtakoota + Manglik narrative generation."""

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm_client = llm_client or LLMClient()

    async def generate_narrative(
        self,
        match_result: Dict[str, Any],
        language: str = "en",
    ) -> Tuple[MatchingNarrativeContent, bool, str]:
        lang = normalize_lang(language)
        allowed_ids = set(match_result["factor_ids"])
        selected_fids, plan = _select_matching_plan(match_result)

        messages = _compose_matching_prompt(match_result, selected_fids, plan, lang)
        try:
            raw_output = await self._call_llm(messages)
        except LLMPayloadTooLargeError:
            compact_msgs = _compose_matching_prompt(
                match_result,
                selected_fids[:8],
                plan,
                lang,
                max_prompt_tokens=min(settings.llm_max_prompt_tokens, 1400),
            )
            try:
                raw_output = await self._call_llm(compact_msgs)
            except LLMPayloadTooLargeError:
                fb = _enrich_matching(_build_matching_fallback(match_result, plan, lang), match_result, lang)
                return fb, True, MATCHING_PROMPT_VERSION

        violations: List[str] = []
        try:
            parsed = _enrich_matching(_parse_matching_json(raw_output, lang), match_result, lang)
            ok, violations = _validate_matching_output(parsed, allowed_ids, lang)
            if ok:
                return parsed, False, MATCHING_PROMPT_VERSION
        except (ValueError, json.JSONDecodeError, ValidationError) as exc:
            violations = [f"Invalid JSON structure: {exc}"]

        # Retry once with compact correction prompt
        correction_msgs = [
            *messages,
            {"role": "assistant", "content": (raw_output or "")[:350]},
            {
                "role": "user",
                "content": (
                    f"Validation failed: {'; '.join(violations[:4])}. "
                    "Cite ONLY factor IDs from 'f', use hedged phrasing with no marriage guarantees or fear language, "
                    "and pure native target language. Return ONLY JSON."
                ),
            },
        ]
        try:
            retry_raw = await self._call_llm(correction_msgs)
            retry_parsed = _enrich_matching(_parse_matching_json(retry_raw, lang), match_result, lang)
            ok2, _ = _validate_matching_output(retry_parsed, allowed_ids, lang)
            if ok2:
                return retry_parsed, False, MATCHING_PROMPT_VERSION
        except (LLMPayloadTooLargeError, ValueError, json.JSONDecodeError, ValidationError):
            pass

        fb = _enrich_matching(_build_matching_fallback(match_result, plan, lang), match_result, lang)
        return fb, True, MATCHING_PROMPT_VERSION

    async def _call_llm(self, messages: List[Dict[str, str]]) -> str:
        try:
            return await self.llm_client.generate_strict(
                messages=messages,
                model=settings.llm_model_main,
                json_schema={"type": "json_object"},
                max_retries=2,
                timeout_seconds=settings.reading_llm_timeout_seconds,
            )
        except LLMPayloadTooLargeError:
            raise
        except LLMRateLimitError as exc:
            raise LLMServiceUnavailableError(
                "AI matching summary service is temporarily rate-limited on the free tier. Please try again shortly."
            ) from exc
        except LLMTimeoutError as exc:
            raise LLMServiceUnavailableError(
                "AI matching summary service timed out. Please try again shortly."
            ) from exc
        except (LLMServiceError, LLMError) as exc:
            raise LLMServiceUnavailableError(
                "AI matching summary service is temporarily unavailable. Please try again later."
            ) from exc
