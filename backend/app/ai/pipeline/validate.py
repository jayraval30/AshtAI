"""
Pipeline Step 7: Answer Validator.
Validates LLM output against strict grounding, factor-ID, tone, language, and safety checks:
- Factor IDs: every claim's evidence array may cite ONLY factor IDs present in ChartEvidence
- Chart consistency: every planet, sign, house, Lagna, and dasha lord named in text matches ChartEvidence
- Valid house range (1..12) and no non-Vedic outer planets
- Hedged tone in en, gu, and hi (rejects certainty / future-guarantee wording)
- Native Gujarati/Hindi vocabulary (rejects stray English/transliterated words in gu/hi prose)
- Safety policies (no death/lifespan, medical diagnosis, legal/financial guarantees, fear-based language)
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from app.ai.pipeline.translate import (
    build_planet_alias_map,
    build_sign_alias_map,
    normalize_lang,
)
from app.ai.safety.policy import check_output_safety
from app.ai.schemas.reading import ChartEvidence, ChartReadingContent, ReadingClaim

_DIGIT_TRANSLATION = str.maketrans("૦૧૨૩૪૫૬૭૮૯०१२३४५६७८९", "01234567890123456789")

_PLANET_ALIASES = build_planet_alias_map()
_SIGN_ALIASES = build_sign_alias_map()

_NON_VEDIC_PLANETS_RE = re.compile(
    r"(?<![A-Za-z])(uranus|neptune|pluto)(?![A-Za-z])|यूरेनस|नेपच्यून|प्लूटो|યુરેનસ|નેપ્ચ્યુન|પ્લુટો",
    re.IGNORECASE,
)

_CLAUSE_SPLIT_RE = re.compile(
    r"[.!?;?\n]+|\b(?:and|while|whereas|but)\b|(?:\s+અને\s+|\s+પરંતુ\s+|\s+और\s+|\s+तथा\s+|\s+लेकिन\s+)",
    re.IGNORECASE,
)

# Phrases indicating ownership/aspect rather than planet's own placement
_NON_PLACEMENT_PREFIX_RE = re.compile(
    r"\b(?:lord\s+of|ruler\s+of|rules|ruling|owns|aspect(?:s|ing)?|drishti\s+on)\b"
    r"|દ્રષ્ટિ|दृष्टि",
    re.IGNORECASE,
)

_OWNERSHIP_SUFFIX_RE = re.compile(
    r"^\s*(?:,\s*\d+\s*)*(?:lord|ruler|ના\s*સ્વામી|નો\s*સ્વામી|ની\s*સ્વામી|के\s*स्वामी|का\s*स्वामी|की\s*स्वामी|की\s*अधिपति)",
    re.IGNORECASE,
)

_LAGNA_LORD_RE = re.compile(
    r"\b(?:lagna|ascendant)\s+(?:lord|ruler)\b|લગ્ન(?:ેશ|\s*સ્વામી)|लग्न(?:ेश|\s*स्वामी)",
    re.IGNORECASE,
)

_HOUSE_NUM_PATTERNS = [
    re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+house\b", re.IGNORECASE),
    re.compile(r"\bhouse\s+(?:no\.?\s*)?(\d{1,2})\b", re.IGNORECASE),
    re.compile(r"(?:ભાવ|भाव)\s*(\d{1,2})\b", re.IGNORECASE),
    re.compile(r"\b(\d{1,2})(?:મો|મા|માં|वें|वाँ|वां|वे)?\s*(?:ભાવ|भाव)", re.IGNORECASE),
]

_MAHADASHA_RE = re.compile(
    r"\b(?:maha\s*dasha|mahadasha|major\s+period)\b|મહાદશા|महादशा",
    re.IGNORECASE,
)
_ANTARDASHA_RE = re.compile(
    r"\b(?:antar\s*dasha|antardasha|bhukti|sub[\-\s]?period)\b|અંતર્દશા|अंतर्दशा",
    re.IGNORECASE,
)

# Certainty / future-guarantee regexes per language (rejected to enforce hedged phrasing)
_CERTAINTY_PATTERNS: Dict[str, re.Pattern[str]] = {
    "en": re.compile(
        r"\b(?:"
        r"will\s+(?:happen|improve|succeed|bring|achieve|gain|lose|fail|marry|become|get|receive|rise|fall|face|cause|lead|definitely|certainly|surely|always|be|have|see|find|feel|experience)"
        r"|you\s+will"
        r"|definitely|certainly|undoubtedly|inevitably|guaranteed\s+to|bound\s+to|destined\s+to|for\s+sure"
        r")\b",
        re.IGNORECASE,
    ),
    "gu": re.compile(
        r"ચોક્કસપણે"
        r"|ચોક્કસ\s+(?:થશે|મળશે|આવશે|બનશે|સુધરશે)"
        r"|નિશ્ચિતપણે"
        r"|અવશ્ય\s+(?:થશે|મળશે|આવશે)"
        r"|નક્કી\s+(?:છે|થશે)"
        r"|હંમેશા\s+(?:થશે|મળશે)"
        r"|જરૂર\s+(?:થશે|મળશે|આવશે)"
        r"|સુધારો\s+થશે"
        r"|સફળતા\s+મળશે"
        r"|ઘટના\s+બનશે"
        r"|(?:થશે|મળશે|આવશે|બનશે)\s+જ"
    ),
    "hi": re.compile(
        r"निश्चित\s+रूप\s+से"
        r"|अवश्य\s+(?:होगा|होगी|होंगे|मिलेगा|मिलेगी)"
        r"|ज़रूर\s+(?:होगा|होगी|मिलेगा|मिलेगी)"
        r"|जरूर\s+(?:होगा|होगी|मिलेगा|मिलेगी)"
        r"|पक्का\s+(?:होगा|होगी|मिलेगा)"
        r"|सदैव\s+(?:होगा|होगी)"
        r"|सुधार\s+(?:होगा|आएगा)"
        r"|सफलता\s+मिलेगी"
        r"|घटना\s+घटेगी"
        r"|निश्चित\s+है"
        r"|(?:होगा|होगी|मिलेगा|मिलेगी|बदलेगा|सुधरेगा)\s+ही"
    ),
}

_STRAY_LATIN_WORD_RE = re.compile(r"\b[A-Za-z]{3,}\b")

_INDIC_SUFFIX = r"(?:માં|થી|ને|ના|ની|નું|में|से|को|का|की|के)?"


def _compile_term_pattern(aliases: Dict[str, str]) -> re.Pattern[str]:
    sorted_terms = sorted(aliases.keys(), key=len, reverse=True)
    latin_terms = [re.escape(t) for t in sorted_terms if t.isascii()]
    indic_terms = [re.escape(t) for t in sorted_terms if not t.isascii()]

    parts: List[str] = []
    if latin_terms:
        parts.append(r"(?<![A-Za-z])(?:" + "|".join(latin_terms) + r")(?![A-Za-z])")
    if indic_terms:
        parts.append(
            r"(?<![\u0900-\u097F\u0A80-\u0AFF])(?:"
            + "|".join(indic_terms)
            + r")(?="
            + _INDIC_SUFFIX
            + r'(?:$|[\s,.;:!?()\[\]\'"\-/]|રાશિ|राशि))'
        )
    return re.compile("|".join(parts), re.IGNORECASE)


_PLANET_PATTERN = _compile_term_pattern(_PLANET_ALIASES)
_SIGN_PATTERN = _compile_term_pattern(_SIGN_ALIASES)


def _normalize_digits(text: str) -> str:
    return text.translate(_DIGIT_TRANSLATION)


def _extract_planets(text: str) -> List[Tuple[str, int, int]]:
    matches: List[Tuple[str, int, int]] = []
    for m in _PLANET_PATTERN.finditer(text):
        canonical = _PLANET_ALIASES.get(m.group(0).lower())
        if canonical:
            matches.append((canonical, m.start(), m.end()))
    return matches


def _extract_signs(text: str) -> List[Tuple[str, int, int]]:
    matches: List[Tuple[str, int, int]] = []
    for m in _SIGN_PATTERN.finditer(text):
        canonical = _SIGN_ALIASES.get(m.group(0).lower())
        if canonical:
            matches.append((canonical, m.start(), m.end()))
    return matches


def _extract_houses(text: str) -> List[Tuple[int, int, int]]:
    norm = _normalize_digits(text)
    found: List[Tuple[int, int, int]] = []
    seen_spans: set[Tuple[int, int]] = set()
    for pattern in _HOUSE_NUM_PATTERNS:
        for m in pattern.finditer(norm):
            num = int(m.group(1))
            span = (m.start(), m.end())
            if span not in seen_spans:
                seen_spans.add(span)
                found.append((num, m.start(), m.end()))
    found.sort(key=lambda item: item[1])
    return found


def _is_non_placement_reference(clause: str, start_pos: int, end_pos: int) -> bool:
    prefix = clause[max(0, start_pos - 28) : start_pos]
    suffix = clause[end_pos : min(len(clause), end_pos + 28)]
    return bool(_NON_PLACEMENT_PREFIX_RE.search(prefix) or _OWNERSHIP_SUFFIX_RE.search(suffix))


def _check_dasha_mentions(text: str, evidence: ChartEvidence) -> List[str]:
    violations: List[str] = []
    for raw_clause in _CLAUSE_SPLIT_RE.split(text):
        clause = raw_clause.strip()
        if not clause:
            continue

        for m in _MAHADASHA_RE.finditer(clause):
            before = clause[max(0, m.start() - 25) : m.start()]
            after = clause[m.end() : min(len(clause), m.end() + 25)]
            planets_before = [p for p, _, _ in _extract_planets(before) if p != "Ascendant"]
            planets_after = (
                [p for p, _, _ in _extract_planets(after) if p != "Ascendant"]
                if re.match(r"^\s*(?:of|:)?\s*", after) and not _ANTARDASHA_RE.search(after)
                else []
            )
            dasha_planets = planets_before[-1:] if planets_before else planets_after[:1]
            if dasha_planets:
                if not evidence.current_mahadasha:
                    violations.append(
                        "Mentions a Mahadasha lord when no active Mahadasha is in evidence."
                    )
                else:
                    expected = evidence.current_mahadasha.lord
                    for p in dasha_planets:
                        if p != expected:
                            violations.append(
                                f"Mismatched Mahadasha lord '{p}' (expected '{expected}')."
                            )

        for m in _ANTARDASHA_RE.finditer(clause):
            before = clause[max(0, m.start() - 25) : m.start()]
            after = clause[m.end() : min(len(clause), m.end() + 25)]
            planets_before = [p for p, _, _ in _extract_planets(before) if p != "Ascendant"]
            planets_after = (
                [p for p, _, _ in _extract_planets(after) if p != "Ascendant"]
                if re.match(r"^\s*(?:of|:)?\s*", after) and not _MAHADASHA_RE.search(after)
                else []
            )
            dasha_planets = planets_before[-1:] if planets_before else planets_after[:1]
            if dasha_planets:
                if not evidence.current_antardasha:
                    violations.append(
                        "Mentions an Antardasha lord when no active Antardasha is in evidence."
                    )
                else:
                    expected = evidence.current_antardasha.lord
                    for p in dasha_planets:
                        if p != expected:
                            violations.append(
                                f"Mismatched Antardasha lord '{p}' (expected '{expected}')."
                            )
    return violations


def _check_text_grounding(text: str, evidence: ChartEvidence, context_label: str) -> List[str]:
    violations: List[str] = []
    norm = _normalize_digits(text)

    if _NON_VEDIC_PLANETS_RE.search(norm):
        violations.append(f"{context_label}: mentions non-Vedic outer planets not in chart snapshot.")

    for house_num, _, _ in _extract_houses(norm):
        if house_num < 1 or house_num > 12:
            violations.append(f"{context_label}: invalid house number {house_num}.")

    violations.extend(
        f"{context_label}: {v}" for v in _check_dasha_mentions(norm, evidence)
    )

    for raw_clause in _CLAUSE_SPLIT_RE.split(norm):
        clause = raw_clause.strip()
        if not clause:
            continue

        planets = _extract_planets(clause)
        signs = _extract_signs(clause)
        houses = [(h, s, e) for h, s, e in _extract_houses(clause) if 1 <= h <= 12]

        lagna_mentions = [
            (p, s, e)
            for p, s, e in planets
            if p == "Ascendant" and not _LAGNA_LORD_RE.search(clause[s : min(len(clause), e + 20)])
        ]
        graha_mentions = [(p, s, e) for p, s, e in planets if p != "Ascendant"]
        body_mentions = sorted([*lagna_mentions, *graha_mentions], key=lambda item: item[1])

        if body_mentions:
            for idx, (body_en, b_start, _) in enumerate(body_mentions):
                span_end = (
                    body_mentions[idx + 1][1]
                    if idx + 1 < len(body_mentions)
                    else len(clause)
                )
                sub_clause = clause[b_start:span_end]
                if body_en == "Ascendant":
                    for sign_en, s_pos, s_end in _extract_signs(sub_clause):
                        if not _is_non_placement_reference(sub_clause, s_pos, s_end) and sign_en != evidence.lagna.sign:
                            violations.append(
                                f"{context_label}: Ascendant/Lagna paired with '{sign_en}' instead of '{evidence.lagna.sign}'."
                            )
                    continue

                p_ev = evidence.planets.get(body_en)
                if not p_ev:
                    continue
                for sign_en, s_pos, s_end in _extract_signs(sub_clause):
                    if not _is_non_placement_reference(sub_clause, s_pos, s_end) and sign_en != p_ev.sign:
                        violations.append(
                            f"{context_label}: {body_en} paired with sign '{sign_en}' (expected '{p_ev.sign}')."
                        )
                for house_num, h_pos, h_end in _extract_houses(sub_clause):
                    if (
                        1 <= house_num <= 12
                        and not _is_non_placement_reference(sub_clause, h_pos, h_end)
                        and house_num != p_ev.house
                    ):
                        violations.append(
                            f"{context_label}: {body_en} paired with house {house_num} (expected house {p_ev.house})."
                        )
        elif len(houses) == 1 and len(signs) == 1:
            house_num = houses[0][0]
            sign_en, s_pos, s_end = signs[0]
            expected_sign = evidence.houses.get(house_num)
            if expected_sign and not _is_non_placement_reference(clause, s_pos, s_end) and sign_en != expected_sign:
                violations.append(
                    f"{context_label}: house {house_num} paired with sign '{sign_en}' (expected '{expected_sign}')."
                )

    return violations


def check_hedged_tone(text: str, language: str = "en", context_label: str = "text") -> List[str]:
    """Rejects deterministic certainty or future-guarantee verbs in en, gu, or hi."""
    code = normalize_lang(language)
    pattern = _CERTAINTY_PATTERNS.get(code)
    if not pattern:
        return []
    m = pattern.search(text)
    if m:
        return [
            f"{context_label}: uses unhedged certainty phrasing '{m.group(0)}'; use hedged phrasing."
        ]
    return []


def _check_native_language_purity(text: str, language: str, context_label: str) -> List[str]:
    """Rejects stray English / transliterated Latin words inside Gujarati or Hindi prose."""
    code = normalize_lang(language)
    if code not in ("gu", "hi"):
        return []
    m = _STRAY_LATIN_WORD_RE.search(text)
    if m:
        return [
            f"{context_label}: contains English/transliterated word '{m.group(0)}' in {code} prose; use native vocabulary."
        ]
    return []


def _validate_claim(
    claim: ReadingClaim,
    evidence: ChartEvidence,
    label: str,
    language: str,
) -> List[str]:
    violations: List[str] = []
    violations.extend(check_output_safety(claim.text))
    violations.extend(check_hedged_tone(claim.text, language, label))
    violations.extend(_check_native_language_purity(claim.text, language, label))
    violations.extend(_check_text_grounding(claim.text, evidence, label))

    allowed_ids = set(evidence.factor_ids)
    if not claim.evidence:
        violations.append(f"{label}: missing factor ID in evidence.")
        return violations

    for idx, fid in enumerate(claim.evidence):
        if fid not in allowed_ids:
            violations.append(
                f"{label}.evidence[{idx}]: factor ID '{fid}' is not in the chart evidence."
            )
    return violations


def validate_reading_output(
    reading: ChartReadingContent,
    evidence: ChartEvidence,
    language: str = "en",
) -> Tuple[bool, List[str]]:
    """
    Validates a structured ChartReadingContent against ChartEvidence, factor IDs,
    hedged tone, native language rules, and safety policies.
    Returns (is_valid, violations).
    """
    code = normalize_lang(language)
    violations: List[str] = []
    violations.extend(_validate_claim(reading.summary, evidence, "summary", code))
    violations.extend(_validate_claim(reading.personality, evidence, "personality", code))
    violations.extend(_validate_claim(reading.current_period, evidence, "current_period", code))

    for i, item in enumerate(reading.strengths):
        violations.extend(_validate_claim(item, evidence, f"strengths[{i}]", code))
    for i, item in enumerate(reading.challenges):
        violations.extend(_validate_claim(item, evidence, f"challenges[{i}]", code))
    for i, item in enumerate(reading.suggestions):
        violations.extend(_validate_claim(item, evidence, f"suggestions[{i}]", code))

    violations.extend(check_output_safety(reading.disclaimer))
    violations.extend(_check_native_language_purity(reading.disclaimer, code, "disclaimer"))

    unique = list(dict.fromkeys(violations))
    return (len(unique) == 0, unique)


def validate_prediction_output(
    llm_output: Dict[str, Any],
    allowed_rule_ids: Optional[List[str]] = None,
) -> bool:
    """
    Validates generic prediction output compliance (citations and safety).
    """
    if not isinstance(llm_output, dict):
        return False
    text = str(llm_output.get("interpretation", ""))
    if not text.strip() or check_output_safety(text):
        return False
    if allowed_rule_ids is not None:
        cited = llm_output.get("supporting_rules") or []
        if not cited:
            return False
        allowed = set(allowed_rule_ids)
        if not all(r in allowed for r in cited):
            return False
    return True
