"""
Daily Transit Horoscope AI Pipeline.
Computes deterministic Gochara transit factors (planet, house from Moon, house from Lagna,
relation to natal planets, active dasha) and narrates them concisely in en, gu, or hi.
"""
from __future__ import annotations

import datetime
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
    build_terminology_glossary,
    format_output_language,
    get_dignity_label,
    get_disclaimer,
    get_planet_label,
    get_sign_label,
    normalize_lang,
)
from app.ai.pipeline.validate import (
    _check_native_language_purity,
    check_hedged_tone,
)
from app.ai.safety.policy import check_output_safety
from app.ai.schemas.daily import DailyReadingContent
from app.ai.schemas.reading import ReadingClaim
from app.config import settings
from app.engine.transits import compute_transit_factors

logger = logging.getLogger(__name__)

DAILY_PROMPT_VERSION = "daily_v1"

_LANGUAGE_DISPLAY = {
    "en": "English",
    "gu": "Gujarati (ગુજરાતી)",
    "hi": "Hindi (हिन्दी)",
}

_PRIORITY_PLANETS = ("Moon", "Sun", "Jupiter", "Saturn", "Mars", "Venus", "Mercury", "Rahu", "Ketu")


def _format_daily_factor_label(
    fid: str,
    fdata: Dict[str, Any],
    lang: str,
) -> str:
    code = normalize_lang(lang)
    cat = fdata.get("category", "")

    if cat == "transit_planet":
        p = get_planet_label(str(fdata.get("planet", "")), code)
        s = get_sign_label(str(fdata.get("sign", "")), code)
        hm = int(fdata.get("house_from_moon", 1))
        hl = int(fdata.get("house_from_lagna", 1))
        dig = get_dignity_label(str(fdata.get("dignity", "neutral")), code)
        if code == "gu":
            return f"ગોચર {p} {s}માં ({dig}) — ચંદ્રથી ભાવ {hm}, લગ્નથી ભાવ {hl}"
        if code == "hi":
            return f"गोचर {p} {s} में ({dig}) — चंद्र से भाव {hm}, लग्न से भाव {hl}"
        return f"Transit {p} in {s} ({dig}) — house {hm} from Moon, house {hl} from Lagna"

    if cat == "transit_relation":
        tp = get_planet_label(str(fdata.get("transit_planet", "")), code)
        np = get_planet_label(str(fdata.get("natal_planet", "")), code)
        rel = str(fdata.get("relation", "conjunct"))
        if code == "gu":
            rtxt = "સાથે યુતિ" if rel == "conjunct" else "પર દ્રષ્ટિ"
            return f"ગોચર {tp} ની જન્મના {np} {rtxt}"
        if code == "hi":
            rtxt = "से युति" if rel == "conjunct" else "पर दृष्टि"
            return f"गोचर {tp} की जन्म {np} {rtxt}"
        rtxt = "conjunct natal" if rel == "conjunct" else "aspects natal"
        return f"Transit {tp} {rtxt} {np}"

    if cat == "daily_dasha":
        lord = get_planet_label(str(fdata.get("lord", "")), code)
        lvl = str(fdata.get("level", ""))
        start = str(fdata.get("start", ""))
        end = str(fdata.get("end", ""))
        if code == "gu":
            lbl = "મહાદશા" if lvl == "mahadasha" else "અંતર્દશા"
            return f"{lord} {lbl} ({start} થી {end})"
        if code == "hi":
            lbl = "महादशा" if lvl == "mahadasha" else "अंतर्दशा"
            return f"{lord} {lbl} ({start} से {end})"
        lbl = "Mahadasha" if lvl == "mahadasha" else "Antardasha"
        return f"{lord} {lbl} ({start} to {end})"

    return fid


def _select_daily_plan(
    transit_data: Dict[str, Any],
    max_factors: int = 14,
) -> Tuple[List[str], Dict[str, List[str]]]:
    """Selects deterministic priority transit + dasha factors once per (profile, date)."""
    all_factors = transit_data.get("factors") or {}
    transits = transit_data.get("transits") or {}
    dasha = transit_data.get("dasha") or {}

    ordered: List[str] = []
    seen: set[str] = set()

    def _add(fid: Optional[str]) -> None:
        if fid and fid in all_factors and fid not in seen:
            seen.add(fid)
            ordered.append(fid)

    # 1. Moon & Sun transits first
    for pname in ("Moon", "Sun"):
        t = transits.get(pname)
        if t:
            _add(f"transit_{pname.lower()}_moon_h{t['house_from_moon']}_lagna_h{t['house_from_lagna']}")

    # 2. Active dasha lords
    if dasha.get("mahadasha"):
        _add(f"daily_maha_{str(dasha['mahadasha']['lord']).lower()}")
    if dasha.get("antardasha"):
        _add(f"daily_antar_{str(dasha['antardasha']['lord']).lower()}")

    # 3. Remaining transit planets by priority
    for pname in _PRIORITY_PLANETS[2:]:
        t = transits.get(pname)
        if t:
            _add(f"transit_{pname.lower()}_moon_h{t['house_from_moon']}_lagna_h{t['house_from_lagna']}")

    # 4. Transit-to-natal conjunctions then aspects
    for fid, fdata in all_factors.items():
        if fdata.get("category") == "transit_relation" and fdata.get("relation") == "conjunct":
            _add(fid)
    for fid, fdata in all_factors.items():
        if fdata.get("category") == "transit_relation":
            _add(fid)

    selected = ordered[: max(4, max_factors)]
    moon_t = transits.get("Moon") or {}
    sun_t = transits.get("Sun") or {}
    moon_fid = (
        f"transit_moon_moon_h{moon_t.get('house_from_moon', 1)}_lagna_h{moon_t.get('house_from_lagna', 1)}"
    )
    sun_fid = (
        f"transit_sun_moon_h{sun_t.get('house_from_moon', 1)}_lagna_h{sun_t.get('house_from_lagna', 1)}"
    )
    dasha_fids = [fid for fid in selected if fid.startswith("daily_")]
    rel_fids = [fid for fid in selected if "_conj_" in fid or "_aspect_" in fid]

    def _clip(cands: List[str]) -> List[str]:
        kept = [c for c in cands if c in selected]
        return kept if kept else selected[:1]

    plan = {
        "ov": _clip([moon_fid, sun_fid, *dasha_fids[:1]]),
        "em": _clip([moon_fid, *[r for r in rel_fids if "natal_moon" in r][:1]]),
        "en": _clip([sun_fid, *dasha_fids[:2]]),
        "op": _clip([selected[0], *(rel_fids[:1] or selected[2:3])]),
        "ca": _clip([selected[1], *(selected[3:4] or selected[:1])]),
        "sg": _clip([moon_fid, *dasha_fids[:1]]),
    }
    return selected, plan


def _compose_daily_prompt(
    transit_data: Dict[str, Any],
    selected_fids: List[str],
    plan: Dict[str, List[str]],
    language: str,
    max_prompt_tokens: Optional[int] = None,
) -> List[Dict[str, str]]:
    code = normalize_lang(language)
    lang_name = _LANGUAGE_DISPLAY[code]
    glossary = build_terminology_glossary(code)
    glossary_compact = json.dumps(
        {"p": glossary["planets"], "s": glossary["signs"]},
        ensure_ascii=False,
        separators=(",", ":"),
    )

    tone_rule = (
        "Write in natural Gujarati script; use hedged phrasing ('શકે છે','સંભાવના છે'); never certainty future ('ચોક્કસ થશે','સુધારો થશે જ')."
        if code == "gu"
        else (
            "Write in natural Hindi Devanagari; use hedged phrasing ('सकता है','संभावना है'); never certainty future ('निश्चित रूप से','सुधार होगा')."
            if code == "hi"
            else "Use hedged phrasing ('may','tends to','can'); never certainty promises ('will happen','will improve','definitely','you will')."
        )
    )

    system_prompt = (
        f"You narrate daily Vedic Gochara transits as JSON in {lang_name}. Never invent positions.\n"
        "Rules:\n"
        "1. Every 'evidence' array may cite ONLY factor IDs from 'f' keys.\n"
        "2. Explain transit house from Moon and Lagna, natal relations, and current dasha.\n"
        "3. Never mention Rahu/Ketu retrograde or Uranus/Neptune/Pluto.\n"
        f"4. {tone_rule}\n"
        "5. No death, medical diagnosis, legal/financial guarantees, or fear-based claims."
    )

    token_budget = max_prompt_tokens if max_prompt_tokens is not None else settings.llm_max_prompt_tokens
    max_chars = max(400, token_budget * 4)

    fids = list(selected_fids)
    while True:
        f_map = {
            fid: _format_daily_factor_label(fid, transit_data["factors"][fid], code)
            for fid in fids
            if fid in transit_data["factors"]
        }
        ev_payload = {
            "dt": transit_data["date"],
            "n_asc": get_sign_label(transit_data["natal_asc_sign"], code),
            "n_moo": get_sign_label(transit_data["natal_moon_sign"], code),
            "f": f_map,
            "plan": plan,
        }
        ev_json = json.dumps(ev_payload, ensure_ascii=False, separators=(",", ":"))
        user_prompt = (
            f"Daily transit horoscope for {transit_data['date']}. Target Language: {code}\n"
            f"g={glossary_compact}\n"
            f"e={ev_json}\n"
            'Return JSON: {"overview":{"text":"","evidence":[""]},"emotional_mind":{"text":"","evidence":[""]},'
            '"energy_focus":{"text":"","evidence":[""]},"opportunities":[{"text":"","evidence":[""]}],'
            '"cautions":[{"text":"","evidence":[""]}],"suggestions":[{"text":"","evidence":[""]}],"disclaimer":""}'
        )
        if len(system_prompt) + len(user_prompt) <= max_chars or len(fids) <= 4:
            break
        fids = fids[:-2] if len(fids) > 5 else fids[:-1]

    total_chars = len(system_prompt) + len(user_prompt)
    logger.info(
        "LLM daily prompt prepared: date=%s language=%s factors=%d chars=%d approx_tokens=%d",
        transit_data["date"],
        code,
        len(fids),
        total_chars,
        estimate_tokens(system_prompt + user_prompt),
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]


def _validate_daily_output(
    reading: DailyReadingContent,
    allowed_factor_ids: set[str],
    language: str,
) -> Tuple[bool, List[str]]:
    code = normalize_lang(language)
    violations: List[str] = []

    claims: List[Tuple[str, ReadingClaim]] = [
        ("overview", reading.overview),
        ("emotional_mind", reading.emotional_mind),
        ("energy_focus", reading.energy_focus),
        *((f"opportunities[{i}]", c) for i, c in enumerate(reading.opportunities)),
        *((f"cautions[{i}]", c) for i, c in enumerate(reading.cautions)),
        *((f"suggestions[{i}]", c) for i, c in enumerate(reading.suggestions)),
    ]
    for label, claim in claims:
        violations.extend(check_output_safety(claim.text))
        violations.extend(check_hedged_tone(claim.text, code, label))
        violations.extend(_check_native_language_purity(claim.text, code, label))
        for idx, fid in enumerate(claim.evidence):
            if fid not in allowed_factor_ids:
                violations.append(f"{label}.evidence[{idx}]: factor ID '{fid}' not in transit evidence.")

    violations.extend(check_output_safety(reading.disclaimer))
    violations.extend(_check_native_language_purity(reading.disclaimer, code, "disclaimer"))
    unique = list(dict.fromkeys(violations))
    return len(unique) == 0, unique


def _build_daily_fallback(
    transit_data: Dict[str, Any],
    plan: Dict[str, List[str]],
    language: str,
) -> DailyReadingContent:
    code = normalize_lang(language)
    factors = transit_data["factors"]

    def _lbls(fids: List[str]) -> str:
        return "; ".join(_format_daily_factor_label(fid, factors.get(fid, {}), code) for fid in fids)

    if code == "gu":
        return DailyReadingContent(
            overview=ReadingClaim(
                text=f"{_lbls(plan['ov'])} — આજના ગોચર અને દશા પ્રમાણે સંતુલિત અને શાંત અભિગમ ઉપયોગી બની શકે છે.",
                evidence=plan["ov"],
            ),
            emotional_mind=ReadingClaim(
                text=f"{_lbls(plan['em'])} — ચંદ્રના ગોચરને કારણે લાગણીઓ અને વિચારોમાં સભાનતા રાખવી મદદરૂપ થઈ શકે છે.",
                evidence=plan["em"],
            ),
            energy_focus=ReadingClaim(
                text=f"{_lbls(plan['en'])} — દૈનિક કાર્યોમાં ક્રમબદ્ધ આયોજન ઊર્જાનો સારો ઉપયોગ કરી શકે છે.",
                evidence=plan["en"],
            ),
            opportunities=[
                ReadingClaim(
                    text=f"{_lbls(plan['op'])} — સર્જનાત્મક અને સહકારી કાર્યોમાં સકારાત્મક પ્રગતિની સંભાવના છે.",
                    evidence=plan["op"],
                )
            ],
            cautions=[
                ReadingClaim(
                    text=f"{_lbls(plan['ca'])} — ઉતાવળા નિર્ણયો ટાળીને ધીરજ રાખવી હિતાવહ હોઈ શકે છે.",
                    evidence=plan["ca"],
                )
            ],
            suggestions=[
                ReadingClaim(
                    text=f"{_lbls(plan['sg'])} — શાંત દિનચર્યા અને પ્રાથમિકતાઓનું આયોજન દિવસને સુગમ બનાવી શકે છે.",
                    evidence=plan["sg"],
                )
            ],
            disclaimer=get_disclaimer(code),
        )

    if code == "hi":
        return DailyReadingContent(
            overview=ReadingClaim(
                text=f"{_lbls(plan['ov'])} — आज के गोचर और दशा के अनुसार संतुलित तथा शांत दृष्टिकोण सहायक हो सकता है।",
                evidence=plan["ov"],
            ),
            emotional_mind=ReadingClaim(
                text=f"{_lbls(plan['em'])} — चंद्र के गोचर में भावनाओं के प्रति सजग रहना उपयोगी हो सकता है।",
                evidence=plan["em"],
            ),
            energy_focus=ReadingClaim(
                text=f"{_lbls(plan['en'])} — दैनिक कार्यों में क्रमिक योजना ऊर्जा को सही दिशा दे सकती है।",
                evidence=plan["en"],
            ),
            opportunities=[
                ReadingClaim(
                    text=f"{_lbls(plan['op'])} — रचनात्मक और सहयोगी प्रयासों में सकारात्मक प्रगति की संभावना है।",
                    evidence=plan["op"],
                )
            ],
            cautions=[
                ReadingClaim(
                    text=f"{_lbls(plan['ca'])} — जल्दबाजी से बचकर धैर्य बनाए रखना लाभदायक हो सकता है।",
                    evidence=plan["ca"],
                )
            ],
            suggestions=[
                ReadingClaim(
                    text=f"{_lbls(plan['sg'])} — नियमित दिनचर्या और शांत चिंतन दिन को सुगम बना सकता है।",
                    evidence=plan["sg"],
                )
            ],
            disclaimer=get_disclaimer(code),
        )

    return DailyReadingContent(
        overview=ReadingClaim(
            text=f"{_lbls(plan['ov'])} — today's transits and dasha cycle may favor steady pacing and calm focus.",
            evidence=plan["ov"],
        ),
        emotional_mind=ReadingClaim(
            text=f"{_lbls(plan['em'])} — the Moon transit can heighten sensitivity to your surroundings and mood.",
            evidence=plan["em"],
        ),
        energy_focus=ReadingClaim(
            text=f"{_lbls(plan['en'])} — channeling attention toward clear priorities tends to support steady progress.",
            evidence=plan["en"],
        ),
        opportunities=[
            ReadingClaim(
                text=f"{_lbls(plan['op'])} — thoughtful collaboration and practical follow-through may open constructive openings.",
                evidence=plan["op"],
            )
        ],
        cautions=[
            ReadingClaim(
                text=f"{_lbls(plan['ca'])} — pausing before reactive decisions can help avoid unnecessary friction.",
                evidence=plan["ca"],
            )
        ],
        suggestions=[
            ReadingClaim(
                text=f"{_lbls(plan['sg'])} — keeping a balanced schedule and taking quiet breaks may help you stay centered.",
                evidence=plan["sg"],
            )
        ],
        disclaimer=get_disclaimer(code),
    )


def _enrich_daily(
    reading: DailyReadingContent,
    transit_data: Dict[str, Any],
    language: str,
) -> DailyReadingContent:
    factors = transit_data["factors"]

    def _enrich(claim: ReadingClaim) -> ReadingClaim:
        return ReadingClaim(
            text=format_output_language(claim.text, language),
            evidence=list(claim.evidence),
            evidence_labels=[
                _format_daily_factor_label(fid, factors.get(fid, {}), language)
                for fid in claim.evidence
            ],
        )

    return DailyReadingContent(
        overview=_enrich(reading.overview),
        emotional_mind=_enrich(reading.emotional_mind),
        energy_focus=_enrich(reading.energy_focus),
        opportunities=[_enrich(c) for c in reading.opportunities],
        cautions=[_enrich(c) for c in reading.cautions],
        suggestions=[_enrich(c) for c in reading.suggestions],
        disclaimer=format_output_language(reading.disclaimer, language),
    )


def _parse_daily_json(raw: str, language: str) -> DailyReadingContent:
    text = (raw or "").strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if m:
        text = m.group(1).strip()
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("Daily LLM output must be a JSON object.")
    if not str(data.get("disclaimer", "")).strip():
        data["disclaimer"] = get_disclaimer(language)
    return DailyReadingContent.model_validate(data)


class DailyReadingOrchestrator:
    """Orchestrates deterministic transit extraction and grounded daily narration."""

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm_client = llm_client or LLMClient()

    async def generate_daily(
        self,
        natal_chart_data: Dict[str, Any],
        target_date: datetime.date,
        language: str = "en",
    ) -> Tuple[DailyReadingContent, Dict[str, Any], bool, str]:
        lang = normalize_lang(language)
        transit_data = compute_transit_factors(target_date, natal_chart_data)
        allowed_ids = set(transit_data["factor_ids"])
        selected_fids, plan = _select_daily_plan(transit_data, max_factors=14)

        messages = _compose_daily_prompt(transit_data, selected_fids, plan, lang)
        try:
            raw_output = await self._call_llm(messages)
        except LLMPayloadTooLargeError:
            small_fids, small_plan = _select_daily_plan(transit_data, max_factors=8)
            compact_msgs = _compose_daily_prompt(
                transit_data,
                small_fids,
                small_plan,
                lang,
                max_prompt_tokens=min(settings.llm_max_prompt_tokens, 1600),
            )
            try:
                raw_output = await self._call_llm(compact_msgs)
            except LLMPayloadTooLargeError:
                fb = _enrich_daily(_build_daily_fallback(transit_data, plan, lang), transit_data, lang)
                return fb, transit_data, True, DAILY_PROMPT_VERSION

        violations: List[str] = []
        try:
            parsed = _enrich_daily(_parse_daily_json(raw_output, lang), transit_data, lang)
            ok, violations = _validate_daily_output(parsed, allowed_ids, lang)
            if ok:
                return parsed, transit_data, False, DAILY_PROMPT_VERSION
        except (ValueError, json.JSONDecodeError, ValidationError) as exc:
            violations = [f"Invalid JSON structure: {exc}"]

        # Retry once with compact correction
        correction_msgs = [
            *messages,
            {"role": "assistant", "content": (raw_output or "")[:350]},
            {
                "role": "user",
                "content": (
                    f"Validation failed: {'; '.join(violations[:4])}. "
                    "Cite ONLY factor IDs from 'f', use hedged phrasing, and pure native target language. Return ONLY JSON."
                ),
            },
        ]
        try:
            retry_raw = await self._call_llm(correction_msgs)
            retry_parsed = _enrich_daily(_parse_daily_json(retry_raw, lang), transit_data, lang)
            ok2, _ = _validate_daily_output(retry_parsed, allowed_ids, lang)
            if ok2:
                return retry_parsed, transit_data, False, DAILY_PROMPT_VERSION
        except (LLMPayloadTooLargeError, ValueError, json.JSONDecodeError, ValidationError):
            pass

        fb = _enrich_daily(_build_daily_fallback(transit_data, plan, lang), transit_data, lang)
        return fb, transit_data, True, DAILY_PROMPT_VERSION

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
                "AI daily reading service is temporarily rate-limited on the free tier. Please try again shortly."
            ) from exc
        except LLMTimeoutError as exc:
            raise LLMServiceUnavailableError(
                "AI daily reading service timed out. Please try again shortly."
            ) from exc
        except (LLMServiceError, LLMError) as exc:
            raise LLMServiceUnavailableError(
                "AI daily reading service is temporarily unavailable. Please try again later."
            ) from exc
