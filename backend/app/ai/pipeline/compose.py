"""
Pipeline Step 6: LLM Prompt Composer & Deterministic Safe Fallback Templates.
Compacts chart evidence into minified JSON with short keys, priority factor selection
(15-20 factors by default, 8 on 413 retry), and strict token budget enforcement.
"""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

from app.ai.pipeline.translate import (
    FOCUS_LABELS,
    build_terminology_glossary,
    format_factor_label,
    get_dignity_label,
    get_disclaimer,
    get_nakshatra_label,
    get_planet_label,
    get_sign_label,
    normalize_lang,
)
from app.ai.schemas.reading import ChartEvidence, ChartReadingContent, ReadingClaim
from app.config import settings

logger = logging.getLogger(__name__)

PROMPT_VERSION = "reading_v2"
DEFAULT_MAX_FACTORS = 18
COMPACT_RETRY_MAX_FACTORS = 8

_LANGUAGE_DISPLAY = {
    "en": "English",
    "gu": "Gujarati (ગુજરાતી)",
    "hi": "Hindi (हिन्दी)",
}

_PLANET_SHORT = {
    "Sun": "Su",
    "Moon": "Mo",
    "Mars": "Ma",
    "Mercury": "Me",
    "Jupiter": "Ju",
    "Venus": "Ve",
    "Saturn": "Sa",
    "Rahu": "Ra",
    "Ketu": "Ke",
}

_FOCUS_HOUSES: Dict[str, List[int]] = {
    "career": [10, 6, 2, 11],
    "relationships": [7, 5, 11, 4],
    "health_wellness": [1, 6, 8, 12],
    "general": [1, 4, 5, 7, 9, 10],
}
_FOCUS_KARAKAS: Dict[str, List[str]] = {
    "career": ["Sun", "Mercury", "Saturn", "Jupiter"],
    "relationships": ["Venus", "Jupiter", "Moon"],
    "health_wellness": ["Sun", "Moon", "Mars", "Saturn"],
    "general": ["Sun", "Moon", "Jupiter", "Saturn"],
}


def estimate_tokens(text: str) -> int:
    """Approximates token count using chars / 4."""
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def select_priority_factors(
    evidence: ChartEvidence,
    focus: str = "general",
    max_factors: int = DEFAULT_MAX_FACTORS,
) -> List[str]:
    """
    Selects top ~max_factors deterministic factor IDs ordered by Parashari priority:
    1. Lagna & Lagna lord
    2. Moon placement
    3. Current Mahadasha & Antardasha lord analysis + relation
    4. Combustion & dignity extremes (exalted, debilitated, moolatrikona, own)
    5. Yogas
    6. Focus-specific houses & karakas
    7. Remaining reading_plan factors
    """
    all_factors = evidence.parashari_factors or {}
    if not all_factors:
        return []

    ordered: List[str] = []
    seen: set[str] = set()

    def _add(fid: Optional[str]) -> None:
        if fid and fid in all_factors and fid not in seen:
            seen.add(fid)
            ordered.append(fid)

    # 1. Lagna and Lagna lord
    _add(f"lagna_{evidence.lagna.sign.lower()}")
    for fid, fdata in all_factors.items():
        if fdata.get("category") == "house_lord" and fdata.get("house") == 1:
            _add(fid)
            lord = str(fdata.get("lord", "")).lower()
            if lord:
                for p_fid in all_factors:
                    if p_fid.startswith(f"planet_{lord}_h"):
                        _add(p_fid)

    # 2. Moon
    moon = evidence.planets.get("Moon")
    if moon:
        _add(f"planet_moon_h{moon.house}")

    # 3. Current Mahadasha & Antardasha lords + relation
    for fid in evidence.reading_plan.current_period_factors:
        if fid.startswith("dasha_"):
            _add(fid)
    for fid in evidence.reading_plan.current_period_factors:
        _add(fid)

    # 4. Combustion & dignity extremes
    for fid, fdata in all_factors.items():
        if fdata.get("category") == "combustion":
            _add(fid)
    for fid, fdata in all_factors.items():
        if fdata.get("category") == "dignity" and fdata.get("dignity") in (
            "exalted",
            "debilitated",
            "moolatrikona",
            "own",
        ):
            _add(fid)

    # 5. Yogas
    for fid, fdata in all_factors.items():
        if fdata.get("category") == "yoga":
            _add(fid)

    # 6. Focus-specific houses & karakas
    for h_num in _FOCUS_HOUSES.get(focus, _FOCUS_HOUSES["general"]):
        for fid, fdata in all_factors.items():
            if fdata.get("category") == "house_lord" and fdata.get("house") == h_num:
                _add(fid)
        for fid, fdata in all_factors.items():
            if fdata.get("category") == "placement" and fdata.get("house") == h_num:
                _add(fid)
    for karaka in _FOCUS_KARAKAS.get(focus, _FOCUS_KARAKAS["general"]):
        k_lower = karaka.lower()
        for fid, fdata in all_factors.items():
            if fdata.get("category") == "placement" and fdata.get("planet") == karaka:
                _add(fid)
            elif fid == f"dignity_{evidence.planets[karaka].dignity}_{k_lower}" if karaka in evidence.planets else False:
                _add(fid)

    # 7. Ensure remaining reading_plan points are represented when capacity remains
    plan = evidence.reading_plan
    for fid in [*plan.summary_factors, *plan.personality_factors]:
        _add(fid)
    for pt in [*plan.strength_points, *plan.challenge_points, *plan.suggestion_points]:
        for fid in pt.factor_ids:
            _add(fid)

    # 8. Conjunctions as helpful context if room remains
    for fid, fdata in all_factors.items():
        if fdata.get("category") == "conjunction":
            _add(fid)

    return ordered[: max(1, max_factors)]


def _compact_plan(evidence: ChartEvidence, allowed_fids: List[str]) -> Dict[str, Any]:
    allowed_set = set(allowed_fids)
    fallback_fid = allowed_fids[0] if allowed_fids else ""

    def _clip(fids: List[str]) -> List[str]:
        kept = [fid for fid in fids if fid in allowed_set]
        if kept:
            return kept
        return [fallback_fid] if fallback_fid else []

    plan = evidence.reading_plan
    return {
        "sum": _clip(plan.summary_factors),
        "per": _clip(plan.personality_factors),
        "cur": _clip(plan.current_period_factors),
        "str": [_clip(sp.factor_ids) for sp in plan.strength_points],
        "chl": [_clip(cp.factor_ids) for cp in plan.challenge_points],
        "sug": [_clip(sg.factor_ids) for sg in plan.suggestion_points],
    }


def _serialize_compact_evidence(
    evidence: ChartEvidence,
    lang: str,
    focus: str,
    selected_fids: List[str],
    include_planets: bool = True,
) -> str:
    """Serializes compact evidence with short keys and minified JSON (no indentation)."""
    code = normalize_lang(lang)
    payload: Dict[str, Any] = {
        "lag": get_sign_label(evidence.lagna.sign, code),
        "nak": get_nakshatra_label(
            evidence.moon_nakshatra.nakshatra,
            evidence.moon_nakshatra.nakshatra_gu,
            evidence.moon_nakshatra.nakshatra_hi,
            code,
        ),
    }

    if include_planets:
        p_compact: Dict[str, str] = {}
        for pname, p in evidence.planets.items():
            short_p = _PLANET_SHORT.get(pname, pname[:2])
            flags = ("C" if p.combust else "") + ("R" if p.retrograde else "")
            sign_lbl = get_sign_label(p.sign, code)
            dig_lbl = get_dignity_label(p.dignity, code)
            p_compact[short_p] = f"{sign_lbl} H{p.house} {dig_lbl}{f' {flags}' if flags else ''}"
        payload["p"] = p_compact

    da = evidence.dasha_analysis or {}
    da_compact: Dict[str, Any] = {}
    for lvl_key, short_k in (("mahadasha", "m"), ("antardasha", "a")):
        d = da.get(lvl_key)
        if isinstance(d, dict) and d.get("lord"):
            da_compact[short_k] = {
                "l": get_planet_label(str(d["lord"]), code),
                "o": d.get("houses_owned", []),
                "h": d.get("house_placed"),
                "d": get_dignity_label(str(d.get("dignity", "")), code),
            }
            if d.get("start") and d.get("end"):
                da_compact[short_k]["dt"] = f"{d['start']}..{d['end']}"
    rel = da.get("relation")
    if isinstance(rel, dict) and rel.get("relation_type"):
        da_compact["rel"] = rel["relation_type"]
    if da_compact:
        payload["da"] = da_compact

    payload["f"] = {
        fid: format_factor_label(fid, evidence.parashari_factors.get(fid, {}), code)
        for fid in selected_fids
    }
    payload["plan"] = _compact_plan(evidence, selected_fids)
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def _native_language_rules(code: str) -> str:
    if code == "gu":
        return (
            "Write all text in natural Gujarati script (e.g. 'પૂર્ણતાવાદ', not 'perfectionism'); "
            "use hedged phrasing ('શકે છે','સંભાવના છે'); never use certainty future ('ચોક્કસ થશે','સુધારો થશે જ')."
        )
    if code == "hi":
        return (
            "Write all text in natural Hindi Devanagari (e.g. 'पूर्णतावाद', not 'perfectionism'); "
            "use hedged phrasing ('सकता है','संभावना है'); never use certainty future ('निश्चित रूप से','सुधार होगा')."
        )
    return (
        "Use hedged phrasing ('may','tends to','can'); "
        "never use certainty promises ('will happen','will improve','definitely','you will')."
    )


def _build_system_prompt(code: str) -> str:
    lang_name = _LANGUAGE_DISPLAY[code]
    return (
        "You narrate pre-computed Vedic Parashari factors as valid JSON. Never invent placements or yogas.\n"
        "Rules:\n"
        "1. Each claim's 'evidence' array may cite ONLY exact factor IDs from 'f' keys.\n"
        "2. Follow 'plan' point counts and factor IDs.\n"
        "3. In 'current_period', explain Mahadasha/Antardasha lords' houses owned ('o'), house placed ('h'), dignity ('d'), and relation ('rel').\n"
        "4. Never mention Rahu/Ketu retrograde or Uranus/Neptune/Pluto.\n"
        f"5. Output directly in {lang_name} using 'g' glossary names.\n"
        f"6. {_native_language_rules(code)}\n"
        "7. No death/lifespan, medical diagnosis, legal/financial guarantees, or fear-based claims."
    )


def _assemble_user_prompt(
    code: str,
    focus: str,
    focus_label: str,
    glossary_json: str,
    evidence_json: str,
) -> str:
    return (
        f"Chart reading focused on: {focus} ({focus_label}). Target Language: {code}\n"
        f"g={glossary_json}\n"
        f"e={evidence_json}\n"
        'Return JSON: {"summary":{"text":"","evidence":[""]},"personality":{"text":"","evidence":[""]},'
        '"current_period":{"text":"","evidence":[""]},"strengths":[{"text":"","evidence":[""]}],'
        '"challenges":[{"text":"","evidence":[""]}],"suggestions":[{"text":"","evidence":[""]}],"disclaimer":""}'
    )


def compose_reading_prompt(
    evidence: ChartEvidence,
    focus: str = "general",
    language: str = "en",
    max_factors: int = DEFAULT_MAX_FACTORS,
    max_prompt_tokens: Optional[int] = None,
) -> List[Dict[str, str]]:
    """
    Constructs a compact, token-budget-capped system + user prompt for chart reading narration.
    Logs estimated prompt size (chars and approx tokens) at INFO.
    """
    code = normalize_lang(language)
    focus_label = FOCUS_LABELS[code].get(focus, focus)
    glossary = build_terminology_glossary(code)
    glossary_compact = json.dumps(
        {"p": glossary["planets"], "s": glossary["signs"]},
        ensure_ascii=False,
        separators=(",", ":"),
    )

    system_prompt = _build_system_prompt(code)
    selected_fids = select_priority_factors(evidence, focus=focus, max_factors=max_factors)
    token_budget = max_prompt_tokens if max_prompt_tokens is not None else settings.llm_max_prompt_tokens
    max_chars = max(400, token_budget * 4)

    include_planets = True
    while True:
        evidence_json = _serialize_compact_evidence(
            evidence,
            lang=code,
            focus=focus,
            selected_fids=selected_fids,
            include_planets=include_planets,
        )
        user_prompt = _assemble_user_prompt(
            code=code,
            focus=focus,
            focus_label=focus_label,
            glossary_json=glossary_compact,
            evidence_json=evidence_json,
        )
        total_chars = len(system_prompt) + len(user_prompt)
        if total_chars <= max_chars:
            break
        if len(selected_fids) > 4:
            selected_fids = selected_fids[: max(4, len(selected_fids) - 2)]
        elif include_planets:
            include_planets = False
        else:
            # Trim glossary if tight custom budget is configured
            glossary_compact = "{}"
            user_prompt = _assemble_user_prompt(
                code=code,
                focus=focus,
                focus_label=focus_label,
                glossary_json=glossary_compact,
                evidence_json=evidence_json,
            )
            if len(system_prompt) + len(user_prompt) > max_chars and len(selected_fids) > 1:
                selected_fids = selected_fids[:-1]
                continue
            break

    total_chars = len(system_prompt) + len(user_prompt)
    approx_tokens = estimate_tokens(system_prompt + user_prompt)
    logger.info(
        "LLM reading prompt prepared: focus=%s language=%s factors=%d chars=%d approx_tokens=%d",
        focus,
        code,
        len(selected_fids),
        total_chars,
        approx_tokens,
    )

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]


def compose_correction_prompt(
    evidence: ChartEvidence,
    focus: str,
    language: str,
    invalid_output: str,
    violations: List[str],
    max_factors: int = DEFAULT_MAX_FACTORS,
    max_prompt_tokens: Optional[int] = None,
) -> List[Dict[str, str]]:
    """
    Constructs a compact corrective retry prompt within token budget after validation failure.
    """
    token_budget = max_prompt_tokens if max_prompt_tokens is not None else settings.llm_max_prompt_tokens
    # Reserve ~300 tokens for the corrective delta
    base_budget = max(250, token_budget - 300)
    base_messages = compose_reading_prompt(
        evidence,
        focus=focus,
        language=language,
        max_factors=max_factors,
        max_prompt_tokens=base_budget,
    )
    violations_text = "; ".join(violations[:5])
    correction_instruction = (
        f"Previous JSON failed validation: {violations_text}. "
        "Fix all issues: cite ONLY factor IDs from 'f', use hedged phrasing, match chart evidence, "
        "and use pure native target-language vocabulary. Return ONLY valid JSON."
    )
    snippet = (invalid_output or "")[:350]
    messages = [
        base_messages[0],
        base_messages[1],
        {"role": "assistant", "content": snippet},
        {"role": "user", "content": correction_instruction},
    ]
    total_chars = sum(len(m["content"]) for m in messages)
    logger.info(
        "LLM corrective prompt prepared: focus=%s language=%s chars=%d approx_tokens=%d",
        focus,
        normalize_lang(language),
        total_chars,
        estimate_tokens("".join(m["content"] for m in messages)),
    )
    return messages


def compose_llm_prompt(
    question: str,
    factors: List[Dict[str, Any]],
    rules: List[Dict[str, Any]],
    sources: List[Dict[str, Any]],
    language: str = "en",
) -> Dict[str, Any]:
    """
    Constructs the grounded prompt payload for general Q&A requests.
    """
    code = normalize_lang(language)
    glossary = build_terminology_glossary(code)
    system_prompt = (
        "You are an explainable Vedic astrology interpreter. "
        "Use only the verified factors, rules, and sources supplied. "
        f"Respond in {code} using canonical terms from the glossary."
    )
    user_prompt = (
        f"Question: {question}\n"
        f"g={json.dumps(glossary, ensure_ascii=False, separators=(',', ':'))}\n"
        f"f={json.dumps(factors, ensure_ascii=False, separators=(',', ':'))}\n"
        f"r={json.dumps(rules, ensure_ascii=False, separators=(',', ':'))}\n"
        f"s={json.dumps(sources, ensure_ascii=False, separators=(',', ':'))}"
    )
    return {"system_prompt": system_prompt, "user_prompt": user_prompt}


def _describe_factors_hedged(
    factor_ids: List[str],
    evidence: ChartEvidence,
    code: str,
    role: str,
) -> str:
    """Builds a hedged, native-language sentence describing a list of factor IDs."""
    labels = [
        format_factor_label(fid, evidence.parashari_factors.get(fid, {}), code)
        for fid in factor_ids
    ]
    joined = "; ".join(labels)
    if code == "gu":
        if role == "strength":
            return f"{joined} — આ સ્થિતિ આ ક્ષેત્રમાં સ્થિરતા અને સહાયક વલણ સૂચવી શકે છે."
        if role == "challenge":
            return f"{joined} — આ પરિબળ સંયમ, ધીરજ અને સભાન સંતુલન માગી શકે છે."
        return f"{joined} — નિયમિત દિનચર્યા અને શાંત વિચારશીલતા અપનાવવી મદદરૂપ થઈ શકે છે."
    if code == "hi":
        if role == "strength":
            return f"{joined} — यह स्थिति इस क्षेत्र में संतुलन और सहायक प्रवृत्ति का संकेत दे सकती है।"
        if role == "challenge":
            return f"{joined} — यह स्थिति धैर्य, संयम और सजग संतुलन की आवश्यकता दर्शा सकती है।"
        return f"{joined} — नियमित दिनचर्या और शांत चिंतन अपनाना सहायक हो सकता है।"
    if role == "strength":
        return f"{joined} — this combination may support steady resilience and constructive focus."
    if role == "challenge":
        return f"{joined} — this factor can invite mindfulness around pacing and overextension."
    return f"{joined} — maintaining steady routines and calm reflection can be supportive."


def build_deterministic_fallback(
    evidence: ChartEvidence,
    focus: str = "general",
    language: str = "en",
) -> ChartReadingContent:
    """
    Builds a safe, grounded, hedged deterministic template reading using the EXACT
    ReadingPointPlan factor IDs and native terminology in en, gu, or hi.
    """
    code = normalize_lang(language)
    plan = evidence.reading_plan
    lagna_sign = get_sign_label(evidence.lagna.sign, code)
    moon = evidence.planets.get("Moon")
    moon_nak = get_nakshatra_label(
        evidence.moon_nakshatra.nakshatra,
        evidence.moon_nakshatra.nakshatra_gu,
        evidence.moon_nakshatra.nakshatra_hi,
        code,
    )
    moon_sign = get_sign_label(moon.sign, code) if moon else lagna_sign
    moon_house = moon.house if moon else 1

    sum_fids = plan.summary_factors or evidence.factor_ids[:2]
    per_fids = plan.personality_factors or evidence.factor_ids[:2]
    cp_fids = plan.current_period_factors or evidence.factor_ids[:1]

    da = evidence.dasha_analysis or {}
    maha_da = da.get("mahadasha") or {}
    antar_da = da.get("antardasha") or {}
    rel_da = da.get("relation") or {}

    if maha_da and antar_da:
        m_lbl = get_planet_label(str(maha_da["lord"]), code)
        a_lbl = get_planet_label(str(antar_da["lord"]), code)
        m_owned = ", ".join(str(x) for x in maha_da.get("houses_owned", [])) or "—"
        a_owned = ", ".join(str(x) for x in antar_da.get("houses_owned", [])) or "—"
        m_hp = maha_da.get("house_placed", 1)
        a_hp = antar_da.get("house_placed", 1)
        m_dig = get_dignity_label(str(maha_da.get("dignity", "neutral")), code)
        a_dig = get_dignity_label(str(antar_da.get("dignity", "neutral")), code)
        if code == "gu":
            period_text = (
                f"હાલમાં {m_lbl} મહાદશા (ભાવ {m_owned} ના સ્વામી, ભાવ {m_hp} માં, {m_dig}) અને "
                f"{a_lbl} અંતર્દશા (ભાવ {a_owned} ના સ્વામી, ભાવ {a_hp} માં, {a_dig}) ચાલી રહી હોવાથી "
                "આ સમયગાળો ધીરજ અને સંતુલિત પ્રયત્નો તરફ દોરી શકે છે."
            )
        elif code == "hi":
            period_text = (
                f"वर्तमान में {m_lbl} महादशा (भाव {m_owned} के स्वामी, भाव {m_hp} में, {m_dig}) तथा "
                f"{a_lbl} अंतर्दशा (भाव {a_owned} के स्वामी, भाव {a_hp} में, {a_dig}) चल रही है, "
                "जो इस अवधि में धैर्य और संतुलित प्रयासों का संकेत दे सकती है।"
            )
        else:
            rel_txt = str(rel_da.get("relation_type", "")).replace("_", "/")
            period_text = (
                f"During {m_lbl} Mahadasha (lord of house {m_owned}, placed in house {m_hp}, {m_dig}) "
                f"and {a_lbl} Antardasha (lord of house {a_owned}, placed in house {a_hp}, {a_dig}"
                f"{f', {rel_txt} relation' if rel_txt else ''}), "
                "this cycle may emphasize measured effort and thoughtful prioritization."
            )
    else:
        if code == "gu":
            period_text = f"જન્મ ચંદ્ર નક્ષત્ર {moon_nak} હોવાથી વર્તમાન સમય સંતુલિત ચિંતન સૂચવી શકે છે."
        elif code == "hi":
            period_text = f"जन्म चंद्र नक्षत्र {moon_nak} होने से वर्तमान समय संतुलित चिंतन का संकेत दे सकता है।"
        else:
            period_text = f"With natal Moon in {moon_nak}, this period may favor steady reflection."

    if code == "gu":
        sum_text = (
            f"{lagna_sign} લગ્ન અને ભાવ {moon_house} ({moon_sign}, {moon_nak}) માં ચંદ્ર "
            "વ્યવહારુ દ્રષ્ટિકોણ અને ભાવનાત્મક સમજણ વચ્ચે સંતુલન સૂચવી શકે છે."
        )
        per_text = (
            f"{lagna_sign} લગ્ન અને તેના સ્વામીની સ્થિતિ તમારા સ્વભાવમાં વિચારશીલતા, "
            "સંવેદનશીલતા અને પૂર્ણતાવાદ તરફનું વલણ દર્શાવી શકે છે."
        )
    elif code == "hi":
        sum_text = (
            f"{lagna_sign} लग्न तथा भाव {moon_house} ({moon_sign}, {moon_nak}) में चंद्र "
            "व्यावहारिक दृष्टिकोण और संवेदनशीलता के बीच संतुलन का संकेत दे सकता है।"
        )
        per_text = (
            f"{lagna_sign} लग्न और उसके स्वामी की स्थिति आपके स्वभाव में विचारशीलता, "
            "सजगता तथा पूर्णतावाद की प्रवृत्ति दर्शा सकती है।"
        )
    else:
        sum_text = (
            f"With {lagna_sign} Ascendant and Moon in {moon_sign} (house {moon_house}, {moon_nak}), "
            "your chart may blend practical observation with thoughtful sensitivity."
        )
        per_text = (
            f"Your {lagna_sign} Ascendant and lagna lord placement can highlight an analytical temperament "
            "that tends to value clarity and deliberate effort."
        )

    strengths = [
        ReadingClaim(
            text=_describe_factors_hedged(sp.factor_ids, evidence, code, "strength"),
            evidence=sp.factor_ids,
        )
        for sp in plan.strength_points
        if sp.factor_ids
    ] or [
        ReadingClaim(
            text=_describe_factors_hedged(sum_fids[:1], evidence, code, "strength"),
            evidence=sum_fids[:1],
        )
    ]

    challenges = [
        ReadingClaim(
            text=_describe_factors_hedged(cp.factor_ids, evidence, code, "challenge"),
            evidence=cp.factor_ids,
        )
        for cp in plan.challenge_points
        if cp.factor_ids
    ] or [
        ReadingClaim(
            text=_describe_factors_hedged(per_fids[:1], evidence, code, "challenge"),
            evidence=per_fids[:1],
        )
    ]

    suggestions = [
        ReadingClaim(
            text=_describe_factors_hedged(sg.factor_ids, evidence, code, "suggestion"),
            evidence=sg.factor_ids,
        )
        for sg in plan.suggestion_points
        if sg.factor_ids
    ] or [
        ReadingClaim(
            text=_describe_factors_hedged(cp_fids[:1], evidence, code, "suggestion"),
            evidence=cp_fids[:1],
        )
    ]

    return ChartReadingContent(
        summary=ReadingClaim(text=sum_text, evidence=sum_fids),
        personality=ReadingClaim(text=per_text, evidence=per_fids),
        current_period=ReadingClaim(text=period_text, evidence=cp_fids),
        strengths=strengths,
        challenges=challenges,
        suggestions=suggestions,
        disclaimer=get_disclaimer(code),
    )
