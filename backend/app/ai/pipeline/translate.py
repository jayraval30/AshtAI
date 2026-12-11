"""
Pipeline Multilingual Translation and Output Controller.
Ensures consistent terminology in English (en), Gujarati (gu), and Hindi (hi)
using canonical per-language lookup tables for planets, signs, dignities, and factor labels.
"""
from __future__ import annotations

import re
from typing import Any, Dict

# Sanskrit glossary mapping for technical consistency
SANSKRIT_TERMS = ["dasha", "nakshatra", "graha", "rashi", "lagna", "bhava", "gochara"]

PLANET_NAMES: Dict[str, Dict[str, str]] = {
    "en": {
        "Ascendant": "Ascendant",
        "Sun": "Sun",
        "Moon": "Moon",
        "Mars": "Mars",
        "Mercury": "Mercury",
        "Jupiter": "Jupiter",
        "Venus": "Venus",
        "Saturn": "Saturn",
        "Rahu": "Rahu",
        "Ketu": "Ketu",
    },
    "gu": {
        "Ascendant": "લગ્ન",
        "Sun": "સૂર્ય",
        "Moon": "ચંદ્ર",
        "Mars": "મંગળ",
        "Mercury": "બુધ",
        "Jupiter": "ગુરુ",
        "Venus": "શુક્ર",
        "Saturn": "શનિ",
        "Rahu": "રાહુ",
        "Ketu": "કેતુ",
    },
    "hi": {
        "Ascendant": "लग्न",
        "Sun": "सूर्य",
        "Moon": "चंद्र",
        "Mars": "मंगल",
        "Mercury": "बुध",
        "Jupiter": "गुरु",
        "Venus": "शुक्र",
        "Saturn": "शनि",
        "Rahu": "राहु",
        "Ketu": "केतु",
    },
}

SIGN_NAMES: Dict[str, Dict[str, str]] = {
    "en": {
        "Aries": "Aries",
        "Taurus": "Taurus",
        "Gemini": "Gemini",
        "Cancer": "Cancer",
        "Leo": "Leo",
        "Virgo": "Virgo",
        "Libra": "Libra",
        "Scorpio": "Scorpio",
        "Sagittarius": "Sagittarius",
        "Capricorn": "Capricorn",
        "Aquarius": "Aquarius",
        "Pisces": "Pisces",
    },
    "gu": {
        "Aries": "મેષ",
        "Taurus": "વૃષભ",
        "Gemini": "મિથુન",
        "Cancer": "કર્ક",
        "Leo": "સિંહ",
        "Virgo": "કન્યા",
        "Libra": "તુલા",
        "Scorpio": "વૃશ્ચિક",
        "Sagittarius": "ધનુ",
        "Capricorn": "મકર",
        "Aquarius": "કુંભ",
        "Pisces": "મીન",
    },
    "hi": {
        "Aries": "मेष",
        "Taurus": "वृषभ",
        "Gemini": "मिथुन",
        "Cancer": "कर्क",
        "Leo": "सिंह",
        "Virgo": "कन्या",
        "Libra": "तुला",
        "Scorpio": "वृश्चिक",
        "Sagittarius": "धनु",
        "Capricorn": "मकर",
        "Aquarius": "कुंभ",
        "Pisces": "मीन",
    },
}

DIGNITY_LABELS: Dict[str, Dict[str, str]] = {
    "en": {
        "exalted": "exalted",
        "moolatrikona": "moolatrikona",
        "own": "own sign",
        "friendly": "friendly sign",
        "neutral": "neutral sign",
        "enemy": "enemy sign",
        "debilitated": "debilitated",
    },
    "gu": {
        "exalted": "ઉચ્ચ",
        "moolatrikona": "મૂળત્રિકોણ",
        "own": "સ્વગૃહી",
        "friendly": "મિત્ર રાશિ",
        "neutral": "સમ રાશિ",
        "enemy": "શત્રુ રાશિ",
        "debilitated": "નીચ",
    },
    "hi": {
        "exalted": "उच्च",
        "moolatrikona": "मूलत्रिकोण",
        "own": "स्वराशि",
        "friendly": "मित्र राशि",
        "neutral": "सम राशि",
        "enemy": "शत्रु राशि",
        "debilitated": "नीच",
    },
}

DASHA_RELATION_LABELS: Dict[str, Dict[str, str]] = {
    "en": {
        "conjunct": "conjunct (1/1)",
        "2_12": "2/12 Dwirdwadasha",
        "3_11": "3/11 Upachaya",
        "kendra": "4/10 Kendra",
        "trine": "5/9 Trine",
        "6_8": "6/8 Shadashtaka",
        "mutual_7th": "1/7 mutual opposition",
    },
    "gu": {
        "conjunct": "યુતિ (૧/૧)",
        "2_12": "૨/૧૨ દ્વિર્દ્વાદશ",
        "3_11": "૩/૧૧ ઉપચય",
        "kendra": "૪/૧૦ કેન્દ્ર",
        "trine": "૫/૯ ત્રિકોણ",
        "6_8": "૬/૮ ષડાષ્ટક",
        "mutual_7th": "૧/૭ સમસપ્તક",
    },
    "hi": {
        "conjunct": "युति (1/1)",
        "2_12": "2/12 द्विर्द्वादश",
        "3_11": "3/11 उपचय",
        "kendra": "4/10 केंद्र",
        "trine": "5/9 त्रिकोण",
        "6_8": "6/8 षडाष्टक",
        "mutual_7th": "1/7 समसप्तक",
    },
}

YOGA_LABELS: Dict[str, Dict[str, str]] = {
    "en": {
        "Gajakesari Yoga": "Gajakesari Yoga",
        "Budhaditya Yoga": "Budhaditya Yoga",
        "Chandra-Mangala Yoga": "Chandra-Mangala Yoga",
        "Ruchaka Yoga": "Ruchaka Panch Mahapurusha Yoga",
        "Bhadra Yoga": "Bhadra Panch Mahapurusha Yoga",
        "Hamsa Yoga": "Hamsa Panch Mahapurusha Yoga",
        "Malavya Yoga": "Malavya Panch Mahapurusha Yoga",
        "Shasha Yoga": "Shasha Panch Mahapurusha Yoga",
        "Viparita Raja Yoga": "Viparita Raja Yoga",
    },
    "gu": {
        "Gajakesari Yoga": "ગજકેસરી યોગ",
        "Budhaditya Yoga": "બુધાદિત્ય યોગ",
        "Chandra-Mangala Yoga": "ચંદ્ર-મંગળ યોગ",
        "Ruchaka Yoga": "રુચક પંચમહાપુરુષ યોગ",
        "Bhadra Yoga": "ભદ્ર પંચમહાપુરુષ યોગ",
        "Hamsa Yoga": "હંસ પંચમહાપુરુષ યોગ",
        "Malavya Yoga": "માલવ્ય પંચમહાપુરુષ યોગ",
        "Shasha Yoga": "શશ પંચમહાપુરુષ યોગ",
        "Viparita Raja Yoga": "વિપરીત રાજયોગ",
    },
    "hi": {
        "Gajakesari Yoga": "गजकेसरी योग",
        "Budhaditya Yoga": "बुधादित्य योग",
        "Chandra-Mangala Yoga": "चंद्र-मंगल योग",
        "Ruchaka Yoga": "रुचक पंचमहापुरुष योग",
        "Bhadra Yoga": "भद्र पंचमहापुरुष योग",
        "Hamsa Yoga": "हंस पंचमहापुरुष योग",
        "Malavya Yoga": "मालव्य पंचमहापुरुष योग",
        "Shasha Yoga": "शश पंचमहापुरुष योग",
        "Viparita Raja Yoga": "विपरीत राजयोग",
    },
}

SIGN_SA_ALIASES: Dict[str, str] = {
    "Mesha": "Aries",
    "Vrishabha": "Taurus",
    "Vrishabh": "Taurus",
    "Mithuna": "Gemini",
    "Mithun": "Gemini",
    "Karka": "Cancer",
    "Karkata": "Cancer",
    "Simha": "Leo",
    "Sinha": "Leo",
    "Kanya": "Virgo",
    "Tula": "Libra",
    "Vrischika": "Scorpio",
    "Vrishchika": "Scorpio",
    "Dhanu": "Sagittarius",
    "Dhanus": "Sagittarius",
    "Makara": "Capricorn",
    "Makar": "Capricorn",
    "Kumbha": "Aquarius",
    "Kumbh": "Aquarius",
    "Meena": "Pisces",
    "Mina": "Pisces",
}

PLANET_SA_ALIASES: Dict[str, str] = {
    "Lagna": "Ascendant",
    "Surya": "Sun",
    "Chandra": "Moon",
    "Mangala": "Mars",
    "Mangal": "Mars",
    "Kuja": "Mars",
    "Budha": "Mercury",
    "Budh": "Mercury",
    "Guru": "Jupiter",
    "Brihaspati": "Jupiter",
    "Shukra": "Venus",
    "Shani": "Saturn",
    "Rahu": "Rahu",
    "Ketu": "Ketu",
}

_VARIANT_NORMALIZATIONS: Dict[str, Dict[str, str]] = {
    "hi": {
        "चन्द्र": "चंद्र",
        "कुम्भ": "कुंभ",
        "बृहस्पति": "गुरु",
    },
    "gu": {
        "બૃહસ્પતિ": "ગુરુ",
    },
    "en": {},
}

SIGN_TO_LORD: Dict[str, str] = {
    "Aries": "Mars",
    "Taurus": "Venus",
    "Gemini": "Mercury",
    "Cancer": "Moon",
    "Leo": "Sun",
    "Virgo": "Mercury",
    "Libra": "Venus",
    "Scorpio": "Mars",
    "Sagittarius": "Jupiter",
    "Capricorn": "Saturn",
    "Aquarius": "Saturn",
    "Pisces": "Jupiter",
}

SHORT_DISCLAIMER: Dict[str, str] = {
    "en": (
        "This Vedic astrology reading is for reflective and educational insight only, "
        "not a substitute for professional medical, legal, or financial advice."
    ),
    "gu": (
        "આ વૈદિક જ્યોતિષ વાંચન માત્ર આત્મચિંતન અને માર્ગદર્શન માટે છે; "
        "તે તબીબી, કાનૂની કે નાણાકીય સલાહનો વિકલ્પ નથી."
    ),
    "hi": (
        "यह वैदिक ज्योतिष पठन केवल आत्मचिंतन और मार्गदर्शन के लिए है; "
        "यह चिकित्सा, कानूनी या वित्तीय सलाह का विकल्प नहीं है।"
    ),
}

FOCUS_LABELS: Dict[str, Dict[str, str]] = {
    "en": {
        "general": "General Life Overview",
        "career": "Career & Work",
        "relationships": "Relationships & Partnerships",
        "health_wellness": "Health & Wellness",
    },
    "gu": {
        "general": "સામાન્ય જીવન ઝલક",
        "career": "કારકિર્દી અને કાર્ય",
        "relationships": "સંબંધો અને ભાગીદારી",
        "health_wellness": "સ્વાસ્થ્ય અને સુખાકારી",
    },
    "hi": {
        "general": "सामान्य जीवन दृष्टिकोण",
        "career": "करियर और कार्य",
        "relationships": "संबंध और साझेदारी",
        "health_wellness": "स्वास्थ्य एवं कल्याण",
    },
}


def normalize_lang(lang: str) -> str:
    code = (lang or "en").strip().lower()[:2]
    return code if code in ("en", "gu", "hi") else "en"


def get_planet_label(planet_en: str, lang: str = "en") -> str:
    code = normalize_lang(lang)
    return PLANET_NAMES[code].get(planet_en, PLANET_NAMES["en"].get(planet_en, planet_en))


def get_sign_label(sign_en: str, lang: str = "en") -> str:
    code = normalize_lang(lang)
    return SIGN_NAMES[code].get(sign_en, SIGN_NAMES["en"].get(sign_en, sign_en))


def get_dignity_label(dignity: str, lang: str = "en") -> str:
    code = normalize_lang(lang)
    return DIGNITY_LABELS[code].get(dignity, dignity)


def get_nakshatra_label(
    nakshatra_en: str,
    nakshatra_gu: str = "",
    nakshatra_hi: str = "",
    lang: str = "en",
) -> str:
    code = normalize_lang(lang)
    if code == "gu" and nakshatra_gu:
        return nakshatra_gu
    if code == "hi" and nakshatra_hi:
        return nakshatra_hi
    return nakshatra_en


def get_disclaimer(lang: str = "en") -> str:
    code = normalize_lang(lang)
    return SHORT_DISCLAIMER[code]


def build_terminology_glossary(lang: str = "en") -> Dict[str, Dict[str, str]]:
    code = normalize_lang(lang)
    return {
        "planets": dict(PLANET_NAMES[code]),
        "signs": dict(SIGN_NAMES[code]),
        "dignities": dict(DIGNITY_LABELS[code]),
    }


def format_placement_evidence(
    planet_en: str,
    sign_en: str,
    house: int,
    lang: str = "en",
    retrograde: bool = False,
) -> str:
    code = normalize_lang(lang)
    p = get_planet_label(planet_en, code)
    s = get_sign_label(sign_en, code)
    if code == "gu":
        retro = " (વક્રી)" if retrograde else ""
        return f"{p} {s} રાશિમાં, ભાવ {house}{retro}"
    if code == "hi":
        retro = " (वक्री)" if retrograde else ""
        return f"{p} {s} राशि में, भाव {house}{retro}"
    retro = " (retrograde)" if retrograde else ""
    return f"{p} in {s}, house {house}{retro}"


def format_factor_label(
    factor_id: str,
    factor_data: Dict[str, Any],
    lang: str = "en",
) -> str:
    """Renders a deterministic factor ID into a concise localized explanation."""
    code = normalize_lang(lang)
    cat = factor_data.get("category", "")

    if cat == "lagna":
        sign = get_sign_label(str(factor_data.get("sign", "")), code)
        lagna = get_planet_label("Ascendant", code)
        if code == "gu":
            return f"{lagna}: {sign} (ભાવ 1)"
        if code == "hi":
            return f"{lagna}: {sign} (भाव 1)"
        return f"{lagna} in {sign} (house 1)"

    if cat == "placement":
        return format_placement_evidence(
            str(factor_data.get("planet", "")),
            str(factor_data.get("sign", "")),
            int(factor_data.get("house", 0)),
            code,
            retrograde=bool(factor_data.get("retrograde", False)),
        )

    if cat == "house_lord":
        h = int(factor_data.get("house", 0))
        placed_h = int(factor_data.get("placed_house", 0))
        lord = get_planet_label(str(factor_data.get("lord", "")), code)
        placed_s = get_sign_label(str(factor_data.get("placed_sign", "")), code)
        if code == "gu":
            return f"ભાવ {h} નો સ્વામી {lord} ભાવ {placed_h} ({placed_s}) માં"
        if code == "hi":
            return f"भाव {h} के स्वामी {lord} भाव {placed_h} ({placed_s}) में"
        return f"House {h} lord {lord} placed in house {placed_h} ({placed_s})"

    if cat == "dignity":
        p = get_planet_label(str(factor_data.get("planet", "")), code)
        s = get_sign_label(str(factor_data.get("sign", "")), code)
        dig = get_dignity_label(str(factor_data.get("dignity", "")), code)
        if code == "gu":
            return f"{p} {s} માં ({dig})"
        if code == "hi":
            return f"{p} {s} में ({dig})"
        return f"{p} in {s} ({dig})"

    if cat == "combustion":
        p = get_planet_label(str(factor_data.get("planet", "")), code)
        h = int(factor_data.get("house", 0))
        if code == "gu":
            return f"{p} અસ્ત (ભાવ {h})"
        if code == "hi":
            return f"{p} अस्त (भाव {h})"
        return f"{p} combust (house {h})"

    if cat == "retrograde":
        p = get_planet_label(str(factor_data.get("planet", "")), code)
        h = int(factor_data.get("house", 0))
        if code == "gu":
            return f"{p} વક્રી (ભાવ {h})"
        if code == "hi":
            return f"{p} वक्री (भाव {h})"
        return f"{p} retrograde (house {h})"

    if cat == "conjunction":
        plist = [get_planet_label(str(p), code) for p in factor_data.get("planets", [])]
        s = get_sign_label(str(factor_data.get("sign", "")), code)
        h = int(factor_data.get("house", 0))
        joined = " + ".join(plist)
        if code == "gu":
            return f"{joined} યુતિ ({s}, ભાવ {h})"
        if code == "hi":
            return f"{joined} युति ({s}, भाव {h})"
        return f"{joined} conjunction ({s}, house {h})"

    if cat == "aspect_planet":
        p = get_planet_label(str(factor_data.get("planet", "")), code)
        tp = get_planet_label(str(factor_data.get("target_planet", "")), code)
        th = int(factor_data.get("target_house", 0))
        if code == "gu":
            return f"{p} ની {tp} પર દ્રષ્ટિ (ભાવ {th})"
        if code == "hi":
            return f"{p} की {tp} पर दृष्टि (भाव {th})"
        return f"{p} aspects {tp} (house {th})"

    if cat == "yoga":
        yname = str(factor_data.get("yoga_name", factor_id))
        return YOGA_LABELS[code].get(yname, yname)

    if cat == "dasha":
        lvl = str(factor_data.get("level", ""))
        lord = get_planet_label(str(factor_data.get("lord", "")), code)
        hp = int(factor_data.get("house_placed", 0))
        owned = ", ".join(str(x) for x in factor_data.get("houses_owned", [])) or "—"
        start = str(factor_data.get("start", ""))
        end = str(factor_data.get("end", ""))
        if code == "gu":
            lbl = "મહાદશા" if lvl == "mahadasha" else "અંતર્દશા"
            return f"{lord} {lbl} (ભાવ {owned} નો સ્વામી, ભાવ {hp} માં, {start} થી {end})"
        if code == "hi":
            lbl = "महादशा" if lvl == "mahadasha" else "अंतर्दशा"
            return f"{lord} {lbl} (भाव {owned} के स्वामी, भाव {hp} में, {start} से {end})"
        lbl = "Mahadasha" if lvl == "mahadasha" else "Antardasha"
        return f"{lord} {lbl} (owns house {owned}, placed in house {hp}, {start} to {end})"

    if cat == "dasha_relation":
        rel_type = str(factor_data.get("relation_type", ""))
        rel_lbl = DASHA_RELATION_LABELS[code].get(rel_type, rel_type)
        m_lord = get_planet_label(str(factor_data.get("mahadasha_lord", "")), code)
        a_lord = get_planet_label(str(factor_data.get("antardasha_lord", "")), code)
        if code == "gu":
            return f"{m_lord} અને {a_lord} વચ્ચે {rel_lbl} સંબંધ"
        if code == "hi":
            return f"{m_lord} और {a_lord} के बीच {rel_lbl} संबंध"
        return f"{m_lord}–{a_lord} dasha relation: {rel_lbl}"

    return factor_id


def format_output_language(text: str, target_language: str = "en") -> str:
    """
    Normalizes variant planet/sign spellings to the canonical per-language lookup table.
    """
    if not text:
        return text
    code = normalize_lang(target_language)
    variants = _VARIANT_NORMALIZATIONS.get(code, {})
    result = text
    for variant, canonical in variants.items():
        if variant in result:
            result = result.replace(variant, canonical)
    if code == "en":
        result = re.sub(r"[ \t]+", " ", result).strip()
    return result


def build_planet_alias_map() -> Dict[str, str]:
    """Maps lowercase planet labels across en/gu/hi/sa to canonical English planet names."""
    mapping: Dict[str, str] = {}
    for lang_map in PLANET_NAMES.values():
        for en_name, localized in lang_map.items():
            mapping[localized.lower()] = en_name
    for sa_name, en_name in PLANET_SA_ALIASES.items():
        mapping[sa_name.lower()] = en_name
    for code, variants in _VARIANT_NORMALIZATIONS.items():
        for variant, canonical in variants.items():
            for en_name, localized in PLANET_NAMES[code].items():
                if localized == canonical:
                    mapping[variant.lower()] = en_name
    return mapping


def build_sign_alias_map() -> Dict[str, str]:
    """Maps lowercase sign labels across en/gu/hi/sa to canonical English sign names."""
    mapping: Dict[str, str] = {}
    for lang_map in SIGN_NAMES.values():
        for en_name, localized in lang_map.items():
            mapping[localized.lower()] = en_name
    for sa_name, en_name in SIGN_SA_ALIASES.items():
        mapping[sa_name.lower()] = en_name
    for code, variants in _VARIANT_NORMALIZATIONS.items():
        for variant, canonical in variants.items():
            for en_name, localized in SIGN_NAMES[code].items():
                if localized == canonical:
                    mapping[variant.lower()] = en_name
    return mapping
