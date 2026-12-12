"""
Standard North Indian Ashtakoota (36-point Kundli matching) and Manglik (Kuja) Dosha engine.

Pure deterministic Vedic astrology math:
- Zero imports from app.ai, app.api, app.services, or app.models.
- Evaluates the 8 Kootas out of 36 points from Moon Nakshatra and Moon Rashi:
  Varna (1), Vashya (2), Tara (3), Yoni (4), Graha Maitri (5),
  Gana (6), Bhakoot (7), Nadi (8).
- Flags Nadi, Bhakoot, and Gana doshas along with standard classical cancellations.
- Evaluates Manglik (Kuja) Dosha for each partner from Lagna, Moon, and Venus,
  marking which method(s) triggered and reporting individual & mutual cancellations.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from app.engine.nakshatra import NAKSHATRAS, SIGNS

__all__ = [
    "VARNA_MAP",
    "NAKSHATRA_GANA",
    "NAKSHATRA_NADI",
    "NAKSHATRA_YONI",
    "YONI_ANIMALS",
    "YONI_MATRIX",
    "PLANET_FRIENDSHIP",
    "TARA_NAMES",
    "MANGLIK_HOUSES",
    "compute_ashtakoota",
    "compute_manglik_dosha",
    "compute_kundli_match",
    "nakshatra_index_from_name",
    "sign_index_from_name",
]

# ---------------------------------------------------------------------------
# Sign & Planet Lookups
# ---------------------------------------------------------------------------

SIGN_NAMES: Tuple[str, ...] = tuple(s["name"] for s in SIGNS)
SIGN_LORDS: Tuple[str, ...] = tuple(s["lord"] for s in SIGNS)

_SIGN_LOOKUP: Dict[str, int] = {}
for _idx, _s in enumerate(SIGNS):
    _SIGN_LOOKUP[_s["name"].lower()] = _idx
    _SIGN_LOOKUP[_s["name_sa"].lower()] = _idx

_NAK_LOOKUP: Dict[str, int] = {}
for _idx, _n in enumerate(NAKSHATRAS):
    _NAK_LOOKUP[_n["name"].lower()] = _idx
    _NAK_LOOKUP[_n["name_sa"].lower()] = _idx


def sign_index_from_name(name: str) -> int:
    """Resolve a zodiac sign name (English or Sanskrit) to 0-based index 0..11."""
    key = (name or "").strip().lower()
    if key not in _SIGN_LOOKUP:
        raise ValueError(f"Unknown zodiac sign: {name!r}")
    return _SIGN_LOOKUP[key]


def nakshatra_index_from_name(name: str) -> int:
    """Resolve a nakshatra name (English or Sanskrit) to 0-based index 0..26."""
    key = (name or "").strip().lower()
    if key not in _NAK_LOOKUP:
        raise ValueError(f"Unknown nakshatra: {name!r}")
    return _NAK_LOOKUP[key]


# ---------------------------------------------------------------------------
# 1. Varna (Max 1)
# ---------------------------------------------------------------------------
# Brahmin (4): Water signs - Cancer (3), Scorpio (7), Pisces (11)
# Kshatriya (3): Fire signs - Aries (0), Leo (4), Sagittarius (8)
# Vaishya (2): Earth signs - Taurus (1), Virgo (5), Capricorn (9)
# Shudra (1): Air signs - Gemini (2), Libra (6), Aquarius (10)

VARNA_MAP: Tuple[Tuple[str, int], ...] = (
    ("Kshatriya", 3),  # 0 Aries
    ("Vaishya", 2),    # 1 Taurus
    ("Shudra", 1),     # 2 Gemini
    ("Brahmin", 4),    # 3 Cancer
    ("Kshatriya", 3),  # 4 Leo
    ("Vaishya", 2),    # 5 Virgo
    ("Shudra", 1),     # 6 Libra
    ("Brahmin", 4),    # 7 Scorpio
    ("Kshatriya", 3),  # 8 Sagittarius
    ("Vaishya", 2),    # 9 Capricorn
    ("Shudra", 1),     # 10 Aquarius
    ("Brahmin", 4),    # 11 Pisces
)


# ---------------------------------------------------------------------------
# 2. Vashya (Max 2)
# ---------------------------------------------------------------------------
# Groups: Manava (Human), Chatushpada (Quadruped), Jalachara (Water),
#         Vanachara (Wild/Forest), Keeta (Insect)

def get_vashya_group(sign_index: int, deg_in_sign: Optional[float] = None) -> str:
    """Return Vashya group for a Moon sign (0..11) and optional degree within sign."""
    idx = sign_index % 12
    if idx in (0, 1):
        return "Chatushpada"
    if idx in (2, 5, 6, 10):
        return "Manava"
    if idx in (3, 11):
        return "Jalachara"
    if idx == 4:
        return "Vanachara"
    if idx == 7:
        return "Keeta"
    if idx == 8:  # Sagittarius: 0-15° Manava, 15-30° Chatushpada
        if deg_in_sign is not None and deg_in_sign >= 15.0:
            return "Chatushpada"
        return "Manava"
    # Capricorn (9): 0-15° Chatushpada, 15-30° Jalachara
    if deg_in_sign is not None and deg_in_sign >= 15.0:
        return "Jalachara"
    return "Chatushpada"


_VASHYA_MATRIX: Dict[Tuple[str, str], float] = {
    ("Chatushpada", "Chatushpada"): 2.0,
    ("Chatushpada", "Manava"): 1.0,
    ("Chatushpada", "Jalachara"): 1.0,
    ("Chatushpada", "Vanachara"): 0.0,
    ("Chatushpada", "Keeta"): 1.0,
    ("Manava", "Chatushpada"): 1.0,
    ("Manava", "Manava"): 2.0,
    ("Manava", "Jalachara"): 0.5,
    ("Manava", "Vanachara"): 0.0,
    ("Manava", "Keeta"): 1.0,
    ("Jalachara", "Chatushpada"): 1.0,
    ("Jalachara", "Manava"): 0.5,
    ("Jalachara", "Jalachara"): 2.0,
    ("Jalachara", "Vanachara"): 1.0,
    ("Jalachara", "Keeta"): 1.0,
    ("Vanachara", "Chatushpada"): 0.0,
    ("Vanachara", "Manava"): 0.0,
    ("Vanachara", "Jalachara"): 1.0,
    ("Vanachara", "Vanachara"): 2.0,
    ("Vanachara", "Keeta"): 0.0,
    ("Keeta", "Chatushpada"): 1.0,
    ("Keeta", "Manava"): 1.0,
    ("Keeta", "Jalachara"): 1.0,
    ("Keeta", "Vanachara"): 0.0,
    ("Keeta", "Keeta"): 2.0,
}


# ---------------------------------------------------------------------------
# 3. Tara (Max 3)
# ---------------------------------------------------------------------------

TARA_NAMES: Dict[int, str] = {
    1: "Janma",
    2: "Sampat",
    3: "Vipat",
    4: "Kshema",
    5: "Pratyari",
    6: "Sadhaka",
    7: "Vadha",
    8: "Mitra",
    9: "Parama Mitra",
}
_INAUSPICIOUS_TARAS = {3, 5, 7}


# ---------------------------------------------------------------------------
# 4. Yoni (Max 4)
# ---------------------------------------------------------------------------

YONI_ANIMALS: Tuple[str, ...] = (
    "Ashwa",    # 0 Horse
    "Gaja",     # 1 Elephant
    "Mesha",    # 2 Sheep
    "Sarpa",    # 3 Serpent
    "Shwana",   # 4 Dog
    "Marjara",  # 5 Cat
    "Mushaka",  # 6 Rat
    "Gau",      # 7 Cow
    "Mahisha",  # 8 Buffalo
    "Vyaghra",  # 9 Tiger
    "Mriga",    # 10 Deer
    "Vanara",   # 11 Monkey
    "Nakula",   # 12 Mongoose
    "Simha",    # 13 Lion
)

# 27 Nakshatras -> (Yoni Animal, Gender)
NAKSHATRA_YONI: Tuple[Tuple[str, str], ...] = (
    ("Ashwa", "M"),    # 0 Ashwini
    ("Gaja", "M"),     # 1 Bharani
    ("Mesha", "F"),    # 2 Krittika
    ("Sarpa", "M"),    # 3 Rohini
    ("Sarpa", "F"),    # 4 Mrigashira
    ("Shwana", "F"),   # 5 Ardra
    ("Marjara", "F"),  # 6 Punarvasu
    ("Mesha", "M"),    # 7 Pushya
    ("Marjara", "M"),  # 8 Ashlesha
    ("Mushaka", "M"),  # 9 Magha
    ("Mushaka", "F"),  # 10 Purva Phalguni
    ("Gau", "M"),      # 11 Uttara Phalguni
    ("Mahisha", "F"),  # 12 Hasta
    ("Vyaghra", "F"),  # 13 Chitra
    ("Mahisha", "M"),  # 14 Swati
    ("Vyaghra", "M"),  # 15 Vishakha
    ("Mriga", "F"),    # 16 Anuradha
    ("Mriga", "M"),    # 17 Jyeshtha
    ("Shwana", "M"),   # 18 Mula
    ("Vanara", "M"),   # 19 Purva Ashadha
    ("Nakula", "M"),   # 20 Uttara Ashadha
    ("Vanara", "F"),   # 21 Shravana
    ("Simha", "F"),    # 22 Dhanishta
    ("Ashwa", "F"),    # 23 Shatabhisha
    ("Simha", "M"),    # 24 Purva Bhadrapada
    ("Gau", "F"),      # 25 Uttara Bhadrapada
    ("Gaja", "F"),     # 26 Revati
)

# 14x14 Standard North Indian Yoni Compatibility Matrix (Muhurta Chintamani / AstroSage)
# Sworn enemies (0):
#   Ashwa-Mahisha, Gaja-Simha, Mesha-Vanara, Sarpa-Nakula,
#   Shwana-Mriga, Marjara-Mushaka, Gau-Vyaghra
_YONI_ROWS: Tuple[Tuple[int, ...], ...] = (
    # As Ga Me Sa Sh Ma Mu Go Mh Vy Mr Va Na Si
    (4, 2, 2, 3, 2, 2, 2, 1, 0, 1, 2, 3, 2, 1),  # 0 Ashwa
    (2, 4, 3, 3, 2, 2, 2, 2, 3, 1, 2, 3, 2, 0),  # 1 Gaja
    (2, 3, 4, 2, 1, 2, 1, 3, 3, 1, 2, 0, 3, 1),  # 2 Mesha
    (3, 3, 2, 4, 2, 1, 1, 1, 1, 2, 2, 2, 0, 2),  # 3 Sarpa
    (2, 2, 1, 2, 4, 2, 1, 2, 2, 1, 0, 2, 1, 1),  # 4 Shwana
    (2, 2, 2, 1, 2, 4, 0, 2, 2, 1, 2, 2, 2, 1),  # 5 Marjara
    (2, 2, 1, 1, 1, 0, 4, 2, 2, 2, 2, 2, 1, 2),  # 6 Mushaka
    (1, 2, 3, 1, 2, 2, 2, 4, 3, 0, 3, 2, 2, 1),  # 7 Gau
    (0, 3, 3, 1, 2, 2, 2, 3, 4, 1, 2, 2, 2, 1),  # 8 Mahisha
    (1, 1, 1, 2, 1, 1, 2, 0, 1, 4, 1, 1, 2, 1),  # 9 Vyaghra
    (2, 2, 2, 2, 0, 2, 2, 3, 2, 1, 4, 2, 2, 1),  # 10 Mriga
    (3, 3, 0, 2, 2, 2, 2, 2, 2, 1, 2, 4, 3, 2),  # 11 Vanara
    (2, 2, 3, 0, 1, 2, 1, 2, 2, 2, 2, 3, 4, 2),  # 12 Nakula
    (1, 0, 1, 2, 1, 1, 2, 1, 1, 1, 1, 2, 2, 4),  # 13 Simha
)

_YONI_IDX = {name: i for i, name in enumerate(YONI_ANIMALS)}
YONI_MATRIX: Dict[Tuple[str, str], float] = {
    (a, b): float(_YONI_ROWS[i][j])
    for i, a in enumerate(YONI_ANIMALS)
    for j, b in enumerate(YONI_ANIMALS)
}


# ---------------------------------------------------------------------------
# 5. Graha Maitri (Max 5)
# ---------------------------------------------------------------------------
# Parashari Naisargika Maitri (Natural Friendship)

PLANET_FRIENDSHIP: Dict[str, Dict[str, str]] = {
    "Sun": {
        "Sun": "friend", "Moon": "friend", "Mars": "friend",
        "Mercury": "neutral", "Jupiter": "friend", "Venus": "enemy", "Saturn": "enemy",
    },
    "Moon": {
        "Sun": "friend", "Moon": "friend", "Mars": "neutral",
        "Mercury": "friend", "Jupiter": "neutral", "Venus": "neutral", "Saturn": "neutral",
    },
    "Mars": {
        "Sun": "friend", "Moon": "friend", "Mars": "friend",
        "Mercury": "enemy", "Jupiter": "friend", "Venus": "neutral", "Saturn": "neutral",
    },
    "Mercury": {
        "Sun": "friend", "Moon": "enemy", "Mars": "neutral",
        "Mercury": "friend", "Jupiter": "neutral", "Venus": "friend", "Saturn": "neutral",
    },
    "Jupiter": {
        "Sun": "friend", "Moon": "friend", "Mars": "friend",
        "Mercury": "enemy", "Jupiter": "friend", "Venus": "enemy", "Saturn": "neutral",
    },
    "Venus": {
        "Sun": "enemy", "Moon": "enemy", "Mars": "neutral",
        "Mercury": "friend", "Jupiter": "neutral", "Venus": "friend", "Saturn": "friend",
    },
    "Saturn": {
        "Sun": "enemy", "Moon": "enemy", "Mars": "enemy",
        "Mercury": "friend", "Jupiter": "neutral", "Venus": "friend", "Saturn": "friend",
    },
}

_MAITRI_SCORES: Dict[frozenset[str], float] = {
    frozenset({"friend"}): 5.0,
    frozenset({"friend", "neutral"}): 4.0,
    frozenset({"neutral"}): 3.0,
    frozenset({"friend", "enemy"}): 1.0,
    frozenset({"neutral", "enemy"}): 0.5,
    frozenset({"enemy"}): 0.0,
}


# ---------------------------------------------------------------------------
# 6. Gana (Max 6)
# ---------------------------------------------------------------------------

NAKSHATRA_GANA: Tuple[str, ...] = (
    "Deva",      # 0 Ashwini
    "Manushya",  # 1 Bharani
    "Rakshasa",  # 2 Krittika
    "Manushya",  # 3 Rohini
    "Deva",      # 4 Mrigashira
    "Manushya",  # 5 Ardra
    "Deva",      # 6 Punarvasu
    "Deva",      # 7 Pushya
    "Rakshasa",  # 8 Ashlesha
    "Rakshasa",  # 9 Magha
    "Manushya",  # 10 Purva Phalguni
    "Manushya",  # 11 Uttara Phalguni
    "Deva",      # 12 Hasta
    "Rakshasa",  # 13 Chitra
    "Deva",      # 14 Swati
    "Rakshasa",  # 15 Vishakha
    "Deva",      # 16 Anuradha
    "Rakshasa",  # 17 Jyeshtha
    "Rakshasa",  # 18 Mula
    "Manushya",  # 19 Purva Ashadha
    "Manushya",  # 20 Uttara Ashadha
    "Deva",      # 21 Shravana
    "Rakshasa",  # 22 Dhanishta
    "Rakshasa",  # 23 Shatabhisha
    "Manushya",  # 24 Purva Bhadrapada
    "Manushya",  # 25 Uttara Bhadrapada
    "Deva",      # 26 Revati
)

_GANA_MATRIX: Dict[Tuple[str, str], float] = {
    ("Deva", "Deva"): 6.0,
    ("Deva", "Manushya"): 6.0,
    ("Deva", "Rakshasa"): 1.0,
    ("Manushya", "Deva"): 5.0,
    ("Manushya", "Manushya"): 6.0,
    ("Manushya", "Rakshasa"): 0.0,
    ("Rakshasa", "Deva"): 0.0,
    ("Rakshasa", "Manushya"): 0.0,
    ("Rakshasa", "Rakshasa"): 6.0,
}


# ---------------------------------------------------------------------------
# 7. Bhakoot (Max 7)
# ---------------------------------------------------------------------------

_BHAKOOT_GOOD_DISTANCES = {1, 3, 4, 7, 10, 11}
_BHAKOOT_LABELS: Dict[int, str] = {
    1: "1/1 (Same Rashi)",
    2: "2/12 (Dwirdwadasha)",
    3: "3/11 (Tritiya-Ekadasha)",
    4: "4/10 (Chaturtha-Dashama)",
    5: "5/9 (Navapanchama)",
    6: "6/8 (Shadashtaka)",
    7: "1/7 (Saptama)",
    8: "6/8 (Shadashtaka)",
    9: "5/9 (Navapanchama)",
    10: "4/10 (Chaturtha-Dashama)",
    11: "3/11 (Tritiya-Ekadasha)",
    12: "2/12 (Dwirdwadasha)",
}


# ---------------------------------------------------------------------------
# 8. Nadi (Max 8)
# ---------------------------------------------------------------------------

_NADI_PATTERN = ("Aadi", "Madhya", "Antya", "Antya", "Madhya", "Aadi")
NAKSHATRA_NADI: Tuple[str, ...] = tuple(_NADI_PATTERN[i % 6] for i in range(27))


# ---------------------------------------------------------------------------
# Manglik (Kuja) Dosha constants
# ---------------------------------------------------------------------------

MANGLIK_HOUSES = frozenset({1, 2, 4, 7, 8, 12})
_KENDRA_HOUSES = frozenset({1, 4, 7, 10})

# Classical sign-house exceptions where Mars in a Manglik house is mitigated:
# house_from_reference -> set of Mars sign indices that neutralize the dosha
_MANGLIK_SIGN_HOUSE_EXCEPTIONS: Dict[int, frozenset[int]] = {
    1: frozenset({0, 7}),     # Mars in 1st in Aries or Scorpio
    2: frozenset({2, 5}),     # Mars in 2nd in Gemini or Virgo
    4: frozenset({0, 7}),     # Mars in 4th in Aries or Scorpio
    7: frozenset({3, 9}),     # Mars in 7th in Cancer or Capricorn
    8: frozenset({8, 11}),    # Mars in 8th in Sagittarius or Pisces
    12: frozenset({1, 6}),    # Mars in 12th in Taurus or Libra
}


# ---------------------------------------------------------------------------
# Core Computation Functions
# ---------------------------------------------------------------------------

def _is_mutual_friend_or_same(lord_a: str, lord_b: str) -> bool:
    if lord_a == lord_b:
        return True
    rel_ab = PLANET_FRIENDSHIP[lord_a][lord_b]
    rel_ba = PLANET_FRIENDSHIP[lord_b][lord_a]
    return rel_ab == "friend" and rel_ba == "friend"


def compute_ashtakoota(
    moon_nakshatra_a: int | str,
    moon_rashi_a: int | str,
    moon_nakshatra_b: int | str,
    moon_rashi_b: int | str,
    *,
    moon_deg_in_sign_a: Optional[float] = None,
    moon_deg_in_sign_b: Optional[float] = None,
    moon_pada_a: Optional[int] = None,
    moon_pada_b: Optional[int] = None,
    d9_moon_rashi_a: Optional[int | str] = None,
    d9_moon_rashi_b: Optional[int | str] = None,
) -> Dict[str, Any]:
    """
    Compute standard North Indian Ashtakoota (out of 36) from Moon Nakshatra and Rashi
    of Partner A (Var / first partner) and Partner B (Kanya / second partner).

    Parameters
    ----------
    moon_nakshatra_a, moon_nakshatra_b:
        0-based nakshatra index (0..26) or nakshatra name.
    moon_rashi_a, moon_rashi_b:
        0-based Moon sign index (0..11) or sign name.
    moon_deg_in_sign_a, moon_deg_in_sign_b:
        Optional degrees within Moon sign [0, 30), used for Sagittarius/Capricorn Vashya split.
    moon_pada_a, moon_pada_b:
        Optional nakshatra pada (1..4), used for Pada-bheda Nadi Dosha cancellation check.
    d9_moon_rashi_a, d9_moon_rashi_b:
        Optional Navamsa (D9) Moon sign index or name, used for Bhakoot/Gana cancellation notes.
    """
    nak_a = (
        moon_nakshatra_a % 27
        if isinstance(moon_nakshatra_a, int)
        else nakshatra_index_from_name(moon_nakshatra_a)
    )
    nak_b = (
        moon_nakshatra_b % 27
        if isinstance(moon_nakshatra_b, int)
        else nakshatra_index_from_name(moon_nakshatra_b)
    )
    rashi_a = (
        moon_rashi_a % 12
        if isinstance(moon_rashi_a, int)
        else sign_index_from_name(moon_rashi_a)
    )
    rashi_b = (
        moon_rashi_b % 12
        if isinstance(moon_rashi_b, int)
        else sign_index_from_name(moon_rashi_b)
    )

    d9_a: Optional[int] = None
    if d9_moon_rashi_a is not None:
        d9_a = d9_moon_rashi_a % 12 if isinstance(d9_moon_rashi_a, int) else sign_index_from_name(d9_moon_rashi_a)
    d9_b: Optional[int] = None
    if d9_moon_rashi_b is not None:
        d9_b = d9_moon_rashi_b % 12 if isinstance(d9_moon_rashi_b, int) else sign_index_from_name(d9_moon_rashi_b)

    nak_name_a = NAKSHATRAS[nak_a]["name"]
    nak_name_b = NAKSHATRAS[nak_b]["name"]
    rashi_name_a = SIGN_NAMES[rashi_a]
    rashi_name_b = SIGN_NAMES[rashi_b]
    lord_a = SIGN_LORDS[rashi_a]
    lord_b = SIGN_LORDS[rashi_b]

    # 1. Varna (1)
    varna_a, rank_a = VARNA_MAP[rashi_a]
    varna_b, rank_b = VARNA_MAP[rashi_b]
    varna_score = 1.0 if rank_a >= rank_b else 0.0

    # 2. Vashya (2)
    vashya_a = get_vashya_group(rashi_a, moon_deg_in_sign_a)
    vashya_b = get_vashya_group(rashi_b, moon_deg_in_sign_b)
    vashya_score = _VASHYA_MATRIX[(vashya_a, vashya_b)]

    # 3. Tara (3)
    tara_a_num = ((nak_a - nak_b) % 27) % 9 + 1
    tara_b_num = ((nak_b - nak_a) % 27) % 9 + 1
    bad_a = tara_a_num in _INAUSPICIOUS_TARAS
    bad_b = tara_b_num in _INAUSPICIOUS_TARAS
    if not bad_a and not bad_b:
        tara_score = 3.0
    elif bad_a and bad_b:
        tara_score = 0.0
    else:
        tara_score = 1.5
    tara_a_label = f"{TARA_NAMES[tara_a_num]} ({tara_a_num})"
    tara_b_label = f"{TARA_NAMES[tara_b_num]} ({tara_b_num})"

    # 4. Yoni (4)
    yoni_a, yoni_gender_a = NAKSHATRA_YONI[nak_a]
    yoni_b, yoni_gender_b = NAKSHATRA_YONI[nak_b]
    yoni_score = YONI_MATRIX[(yoni_a, yoni_b)]

    # 5. Graha Maitri (5)
    if lord_a == lord_b:
        maitri_score = 5.0
        maitri_rel = "Same Rashi Lord"
    else:
        rel_ab = PLANET_FRIENDSHIP[lord_a][lord_b]
        rel_ba = PLANET_FRIENDSHIP[lord_b][lord_a]
        maitri_score = _MAITRI_SCORES[frozenset({rel_ab, rel_ba})]
        maitri_rel = f"{rel_ab.title()} / {rel_ba.title()}"

    # 6. Gana (6)
    gana_a = NAKSHATRA_GANA[nak_a]
    gana_b = NAKSHATRA_GANA[nak_b]
    gana_score = _GANA_MATRIX[(gana_a, gana_b)]

    # 7. Bhakoot (7)
    rel_dist = ((rashi_b - rashi_a) % 12) + 1
    bhakoot_label = _BHAKOOT_LABELS[rel_dist]
    bhakoot_score = 7.0 if rel_dist in _BHAKOOT_GOOD_DISTANCES else 0.0

    # 8. Nadi (8)
    nadi_a = NAKSHATRA_NADI[nak_a]
    nadi_b = NAKSHATRA_NADI[nak_b]
    nadi_score = 8.0 if nadi_a != nadi_b else 0.0

    # -----------------------------------------------------------------------
    # Dosha & Standard Cancellation Analysis (Nadi, Bhakoot, Gana)
    # -----------------------------------------------------------------------
    doshas: List[Dict[str, Any]] = []

    # Nadi Dosha
    nadi_present = nadi_score == 0.0
    nadi_cancellations: List[str] = []
    if nadi_present:
        if rashi_a == rashi_b and nak_a != nak_b:
            nadi_cancellations.append("Same Moon Rashi with different Moon Nakshatras")
        elif nak_a == nak_b and rashi_a != rashi_b:
            nadi_cancellations.append("Same Moon Nakshatra with different Moon Rashis")
        elif (
            nak_a == nak_b
            and rashi_a == rashi_b
            and moon_pada_a is not None
            and moon_pada_b is not None
            and moon_pada_a != moon_pada_b
        ):
            nadi_cancellations.append(
                f"Same Moon Nakshatra and Rashi with different Padas ({moon_pada_a} vs {moon_pada_b})"
            )
    nadi_cancelled = nadi_present and len(nadi_cancellations) > 0
    doshas.append({
        "dosha_type": "nadi",
        "name": "Nadi Dosha",
        "present": nadi_present,
        "cancelled": nadi_cancelled,
        "status": "cancelled" if nadi_cancelled else ("active" if nadi_present else "none"),
        "cancellation_reasons": nadi_cancellations,
        "details": (
            f"Both partners have {nadi_a} Nadi."
            if nadi_present
            else f"Different Nadis ({nadi_a} and {nadi_b}); no Nadi Dosha."
        ),
    })

    # Bhakoot Dosha
    bhakoot_present = bhakoot_score == 0.0
    bhakoot_cancellations: List[str] = []
    if bhakoot_present:
        if lord_a == lord_b:
            bhakoot_cancellations.append(f"Both Moon Rashis share the same lord ({lord_a})")
        elif maitri_score == 5.0:
            bhakoot_cancellations.append(
                f"Moon Rashi lords ({lord_a} and {lord_b}) are natural mutual friends (Graha Maitri 5/5)"
            )
        if d9_a is not None and d9_b is not None:
            d9_lord_a = SIGN_LORDS[d9_a]
            d9_lord_b = SIGN_LORDS[d9_b]
            if d9_a == d9_b:
                bhakoot_cancellations.append(
                    f"Same Navamsa (D9) Moon sign ({SIGN_NAMES[d9_a]})"
                )
            elif _is_mutual_friend_or_same(d9_lord_a, d9_lord_b):
                bhakoot_cancellations.append(
                    f"Navamsa (D9) Moon lords ({d9_lord_a} and {d9_lord_b}) are same or mutual friends"
                )
    bhakoot_cancelled = bhakoot_present and len(bhakoot_cancellations) > 0
    doshas.append({
        "dosha_type": "bhakoot",
        "name": "Bhakoot Dosha",
        "present": bhakoot_present,
        "cancelled": bhakoot_cancelled,
        "status": "cancelled" if bhakoot_cancelled else ("active" if bhakoot_present else "none"),
        "cancellation_reasons": bhakoot_cancellations,
        "details": (
            f"Moon Rashis ({rashi_name_a} and {rashi_name_b}) are in {bhakoot_label} relation."
            if bhakoot_present
            else f"Moon Rashis ({rashi_name_a} and {rashi_name_b}) are in {bhakoot_label} relation; no Bhakoot Dosha."
        ),
    })

    # Gana Dosha
    gana_present = gana_score <= 1.0
    gana_cancellations: List[str] = []
    if gana_present:
        if rashi_a == rashi_b:
            gana_cancellations.append(f"Same Moon Rashi ({rashi_name_a})")
        elif lord_a == lord_b:
            gana_cancellations.append(f"Both Moon Rashis share the same lord ({lord_a})")
        elif maitri_score == 5.0:
            gana_cancellations.append(
                f"Moon Rashi lords ({lord_a} and {lord_b}) are natural mutual friends (Graha Maitri 5/5)"
            )
        if d9_a is not None and d9_b is not None:
            d9_lord_a = SIGN_LORDS[d9_a]
            d9_lord_b = SIGN_LORDS[d9_b]
            if d9_a == d9_b or _is_mutual_friend_or_same(d9_lord_a, d9_lord_b):
                gana_cancellations.append(
                    f"Navamsa (D9) Moon lords ({d9_lord_a} and {d9_lord_b}) are compatible"
                )
    gana_cancelled = gana_present and len(gana_cancellations) > 0
    doshas.append({
        "dosha_type": "gana",
        "name": "Gana Dosha",
        "present": gana_present,
        "cancelled": gana_cancelled,
        "status": "cancelled" if gana_cancelled else ("active" if gana_present else "none"),
        "cancellation_reasons": gana_cancellations,
        "details": (
            f"Gana mismatch ({gana_a} vs {gana_b}, score {gana_score:g}/6)."
            if gana_present
            else f"Compatible Ganas ({gana_a} and {gana_b})."
        ),
    })

    kootas: List[Dict[str, Any]] = [
        {
            "key": "varna",
            "name": "Varna",
            "max_points": 1.0,
            "obtained_points": varna_score,
            "partner_a_value": varna_a,
            "partner_b_value": varna_b,
            "has_dosha": False,
            "description": f"{varna_a} (Partner A) vs {varna_b} (Partner B)",
        },
        {
            "key": "vashya",
            "name": "Vashya",
            "max_points": 2.0,
            "obtained_points": vashya_score,
            "partner_a_value": vashya_a,
            "partner_b_value": vashya_b,
            "has_dosha": False,
            "description": f"{vashya_a} vs {vashya_b}",
        },
        {
            "key": "tara",
            "name": "Tara",
            "max_points": 3.0,
            "obtained_points": tara_score,
            "partner_a_value": tara_a_label,
            "partner_b_value": tara_b_label,
            "has_dosha": tara_score == 0.0,
            "description": f"B→A: {tara_a_label}, A→B: {tara_b_label}",
        },
        {
            "key": "yoni",
            "name": "Yoni",
            "max_points": 4.0,
            "obtained_points": yoni_score,
            "partner_a_value": f"{yoni_a} ({yoni_gender_a})",
            "partner_b_value": f"{yoni_b} ({yoni_gender_b})",
            "has_dosha": yoni_score == 0.0,
            "description": f"{yoni_a} ({yoni_gender_a}) vs {yoni_b} ({yoni_gender_b})",
        },
        {
            "key": "graha_maitri",
            "name": "Graha Maitri",
            "max_points": 5.0,
            "obtained_points": maitri_score,
            "partner_a_value": f"{rashi_name_a} ({lord_a})",
            "partner_b_value": f"{rashi_name_b} ({lord_b})",
            "has_dosha": maitri_score == 0.0,
            "description": f"{lord_a} & {lord_b} ({maitri_rel})",
        },
        {
            "key": "gana",
            "name": "Gana",
            "max_points": 6.0,
            "obtained_points": gana_score,
            "partner_a_value": gana_a,
            "partner_b_value": gana_b,
            "has_dosha": gana_present and not gana_cancelled,
            "description": f"{gana_a} vs {gana_b}",
        },
        {
            "key": "bhakoot",
            "name": "Bhakoot",
            "max_points": 7.0,
            "obtained_points": bhakoot_score,
            "partner_a_value": rashi_name_a,
            "partner_b_value": rashi_name_b,
            "has_dosha": bhakoot_present and not bhakoot_cancelled,
            "description": bhakoot_label,
        },
        {
            "key": "nadi",
            "name": "Nadi",
            "max_points": 8.0,
            "obtained_points": nadi_score,
            "partner_a_value": nadi_a,
            "partner_b_value": nadi_b,
            "has_dosha": nadi_present and not nadi_cancelled,
            "description": f"{nadi_a} vs {nadi_b}",
        },
    ]

    obtained_total = round(sum(k["obtained_points"] for k in kootas), 2)
    percentage = round((obtained_total / 36.0) * 100.0, 1)

    if obtained_total >= 32.0:
        band = "excellent"
    elif obtained_total >= 24.0:
        band = "very_good"
    elif obtained_total >= 18.0:
        band = "acceptable"
    else:
        band = "low"

    return {
        "total_points": 36.0,
        "obtained_points": obtained_total,
        "percentage": percentage,
        "compatibility_band": band,
        "partner_a_moon": {
            "nakshatra_index": nak_a,
            "nakshatra": nak_name_a,
            "pada": moon_pada_a,
            "rashi_index": rashi_a,
            "rashi": rashi_name_a,
            "rashi_lord": lord_a,
        },
        "partner_b_moon": {
            "nakshatra_index": nak_b,
            "nakshatra": nak_name_b,
            "pada": moon_pada_b,
            "rashi_index": rashi_b,
            "rashi": rashi_name_b,
            "rashi_lord": lord_b,
        },
        "kootas": kootas,
        "doshas": doshas,
        "active_doshas": [d["name"] for d in doshas if d["present"] and not d["cancelled"]],
    }


# ---------------------------------------------------------------------------
# Manglik (Kuja) Dosha
# ---------------------------------------------------------------------------

def _house_diff(mars_sign: int, ref_sign: int) -> int:
    """Whole-sign house (1..12) of Mars from a reference sign."""
    return ((mars_sign - ref_sign) % 12) + 1


def _jupiter_aspects_mars(jupiter_sign: int, mars_sign: int) -> bool:
    """Whole-sign conjunction (1) or Jupiter special/7th aspect (5, 7, 9)."""
    h = ((mars_sign - jupiter_sign) % 12) + 1
    return h in (1, 5, 7, 9)


def compute_manglik_dosha(
    *,
    lagna_sign_index: int,
    moon_sign_index: int,
    venus_sign_index: int,
    mars_sign_index: int,
    jupiter_sign_index: Optional[int] = None,
    saturn_sign_index: Optional[int] = None,
    rahu_sign_index: Optional[int] = None,
    ketu_sign_index: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Evaluate Manglik (Kuja) Dosha from Lagna, Moon, and Venus.

    Mars in houses {1, 2, 4, 7, 8, 12} from a reference triggers Manglik from
    that reference. Standard classical cancellation conditions are checked and
    the triggering method(s) are explicitly marked.
    """
    lagna_idx = lagna_sign_index % 12
    moon_idx = moon_sign_index % 12
    venus_idx = venus_sign_index % 12
    mars_idx = mars_sign_index % 12

    checks = [
        ("lagna", lagna_idx),
        ("moon", moon_idx),
        ("venus", venus_idx),
    ]

    references: Dict[str, Dict[str, Any]] = {}
    triggered_methods: List[str] = []
    for method, ref_idx in checks:
        house = _house_diff(mars_idx, ref_idx)
        is_hit = house in MANGLIK_HOUSES
        if is_hit:
            triggered_methods.append(method)
        references[method] = {
            "method": method,
            "reference_sign": SIGN_NAMES[ref_idx],
            "reference_sign_index": ref_idx,
            "mars_sign": SIGN_NAMES[mars_idx],
            "mars_sign_index": mars_idx,
            "house": house,
            "is_manglik": is_hit,
        }

    is_manglik_raw = len(triggered_methods) > 0

    if not triggered_methods:
        method_used = "none (evaluated Lagna, Moon, Venus)"
    else:
        method_used = ", ".join(m.capitalize() for m in triggered_methods)

    # Check individual cancellation conditions when Manglik is present
    cancellation_notes: List[str] = []
    if is_manglik_raw:
        # 1. Mars in own sign (Aries/Scorpio) or exalted (Capricorn)
        if mars_idx in (0, 7):
            cancellation_notes.append(f"Mars is in its own sign ({SIGN_NAMES[mars_idx]}).")
        elif mars_idx == 9:
            cancellation_notes.append("Mars is exalted in Capricorn.")

        # 2. Specific house-sign classical exceptions (checked against triggered refs)
        for method in triggered_methods:
            h = references[method]["house"]
            if mars_idx in _MANGLIK_SIGN_HOUSE_EXCEPTIONS.get(h, frozenset()):
                cancellation_notes.append(
                    f"Mars in house {h} from {method.capitalize()} in {SIGN_NAMES[mars_idx]} is a classical exception."
                )

        # 3. Jupiter conjunct or aspecting Mars (5th, 7th, 9th whole-sign)
        if jupiter_sign_index is not None:
            jup_idx = jupiter_sign_index % 12
            if _jupiter_aspects_mars(jup_idx, mars_idx):
                rel = ((mars_idx - jup_idx) % 12) + 1
                if rel == 1:
                    cancellation_notes.append("Jupiter is conjunct Mars in the same sign.")
                else:
                    cancellation_notes.append(
                        f"Jupiter aspects Mars (house {rel} from Jupiter in {SIGN_NAMES[jup_idx]})."
                    )
            jup_from_lagna = _house_diff(jup_idx, lagna_idx)
            if jup_from_lagna in _KENDRA_HOUSES:
                cancellation_notes.append(
                    f"Benefic Jupiter is in Kendra (house {jup_from_lagna} from Lagna)."
                )

        # 4. Venus in Kendra from Lagna
        venus_from_lagna = _house_diff(venus_idx, lagna_idx)
        if venus_from_lagna in _KENDRA_HOUSES:
            cancellation_notes.append(
                f"Benefic Venus is in Kendra (house {venus_from_lagna} from Lagna)."
            )

    # Deduplicate preserving order
    cancellation_notes = list(dict.fromkeys(cancellation_notes))
    cancelled = is_manglik_raw and len(cancellation_notes) > 0

    if not is_manglik_raw:
        status = "non_manglik"
    elif cancelled:
        status = "cancelled"
    elif "lagna" in triggered_methods:
        status = "manglik"
    else:
        status = "anshik_manglik"

    # Malefic balance check helper values (Saturn/Rahu/Ketu in Manglik houses from Lagna/Moon)
    other_malefics_in_manglik_houses: List[str] = []
    for pname, pidx in (("Saturn", saturn_sign_index), ("Rahu", rahu_sign_index), ("Ketu", ketu_sign_index)):
        if pidx is None:
            continue
        m_idx = pidx % 12
        if _house_diff(m_idx, lagna_idx) in MANGLIK_HOUSES or _house_diff(m_idx, moon_idx) in MANGLIK_HOUSES:
            other_malefics_in_manglik_houses.append(pname)

    return {
        "is_manglik": is_manglik_raw,
        "effective_manglik": is_manglik_raw and not cancelled,
        "status": status,
        "method_used": method_used,
        "triggered_methods": triggered_methods,
        "references": references,
        "cancelled": cancelled,
        "cancellation_notes": cancellation_notes,
        "other_malefics_in_manglik_houses": other_malefics_in_manglik_houses,
    }


# ---------------------------------------------------------------------------
# Full Chart-to-Chart Kundli Match Orchestrator (Pure Engine)
# ---------------------------------------------------------------------------

def _extract_chart_fields(chart: Dict[str, Any]) -> Dict[str, Any]:
    """Extract required astronomical indices from a ChartResult-compatible dict."""
    asc = chart.get("ascendant") or {}
    planets = chart.get("planets") or {}
    moon = planets.get("Moon") or {}
    mars = planets.get("Mars") or {}
    venus = planets.get("Venus") or {}
    jupiter = planets.get("Jupiter") or {}
    saturn = planets.get("Saturn") or {}
    rahu = planets.get("Rahu") or {}
    ketu = planets.get("Ketu") or {}

    if "sign_index" not in moon or "nakshatra" not in moon:
        raise ValueError("Chart data must contain Moon sign_index and nakshatra.")
    if "sign_index" not in asc or "sign_index" not in mars or "sign_index" not in venus:
        raise ValueError("Chart data must contain Ascendant, Mars, and Venus sign_index.")

    d9_moon_sign: Optional[int] = None
    d9 = chart.get("d9") or {}
    if isinstance(d9, dict) and isinstance(d9.get("Moon"), dict) and "d9_sign_index" in d9["Moon"]:
        d9_moon_sign = int(d9["Moon"]["d9_sign_index"])

    return {
        "lagna_sign_index": int(asc["sign_index"]),
        "moon_sign_index": int(moon["sign_index"]),
        "moon_nakshatra_index": nakshatra_index_from_name(str(moon["nakshatra"])),
        "moon_deg_in_sign": float(moon.get("deg_in_sign", 0.0)),
        "moon_pada": int(moon["pada"]) if moon.get("pada") is not None else None,
        "d9_moon_sign_index": d9_moon_sign,
        "mars_sign_index": int(mars["sign_index"]),
        "venus_sign_index": int(venus["sign_index"]),
        "jupiter_sign_index": int(jupiter["sign_index"]) if "sign_index" in jupiter else None,
        "saturn_sign_index": int(saturn["sign_index"]) if "sign_index" in saturn else None,
        "rahu_sign_index": int(rahu["sign_index"]) if "sign_index" in rahu else None,
        "ketu_sign_index": int(ketu["sign_index"]) if "sign_index" in ketu else None,
    }


def _build_matching_factors(
    ashtakoota: Dict[str, Any],
    manglik_a: Dict[str, Any],
    manglik_b: Dict[str, Any],
    mutual_manglik_notes: List[str],
) -> Dict[str, Dict[str, Any]]:
    """Build deterministic factor dictionary for AI narrative grounding."""
    factors: Dict[str, Dict[str, Any]] = {}

    factors["ashtakoota_total"] = {
        "category": "ashtakoota_total",
        "obtained_points": ashtakoota["obtained_points"],
        "total_points": ashtakoota["total_points"],
        "band": ashtakoota["compatibility_band"],
        "moon_a_rashi": ashtakoota["partner_a_moon"]["rashi"],
        "moon_a_nakshatra": ashtakoota["partner_a_moon"]["nakshatra"],
        "moon_b_rashi": ashtakoota["partner_b_moon"]["rashi"],
        "moon_b_nakshatra": ashtakoota["partner_b_moon"]["nakshatra"],
    }

    for k in ashtakoota["kootas"]:
        fid = f"koota_{k['key']}"
        factors[fid] = {
            "category": "koota",
            "key": k["key"],
            "name": k["name"],
            "obtained_points": k["obtained_points"],
            "max_points": k["max_points"],
            "partner_a_value": k["partner_a_value"],
            "partner_b_value": k["partner_b_value"],
            "has_dosha": k["has_dosha"],
        }

    for d in ashtakoota["doshas"]:
        if d["present"]:
            fid = f"dosha_{d['dosha_type']}"
            factors[fid] = {
                "category": "dosha",
                "dosha_type": d["dosha_type"],
                "name": d["name"],
                "cancelled": d["cancelled"],
                "status": d["status"],
                "cancellation_reasons": list(d["cancellation_reasons"]),
            }

    for label, m in (("a", manglik_a), ("b", manglik_b)):
        factors[f"manglik_{label}"] = {
            "category": "manglik",
            "partner": label.upper(),
            "status": m["status"],
            "is_manglik": m["is_manglik"],
            "effective_manglik": m["effective_manglik"],
            "method_used": m["method_used"],
            "triggered_methods": list(m["triggered_methods"]),
            "cancelled": m["cancelled"],
            "cancellation_notes": list(m["cancellation_notes"]),
        }

    if mutual_manglik_notes:
        factors["manglik_mutual"] = {
            "category": "manglik_mutual",
            "notes": list(mutual_manglik_notes),
        }

    return factors


def compute_kundli_match(chart_a: Dict[str, Any], chart_b: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compute complete Ashtakoota (36-point) + Manglik (Kuja) Dosha compatibility
    from two ChartResult-compatible dicts.
    """
    fa = _extract_chart_fields(chart_a)
    fb = _extract_chart_fields(chart_b)

    ashtakoota = compute_ashtakoota(
        moon_nakshatra_a=fa["moon_nakshatra_index"],
        moon_rashi_a=fa["moon_sign_index"],
        moon_nakshatra_b=fb["moon_nakshatra_index"],
        moon_rashi_b=fb["moon_sign_index"],
        moon_deg_in_sign_a=fa["moon_deg_in_sign"],
        moon_deg_in_sign_b=fb["moon_deg_in_sign"],
        moon_pada_a=fa["moon_pada"],
        moon_pada_b=fb["moon_pada"],
        d9_moon_rashi_a=fa["d9_moon_sign_index"],
        d9_moon_rashi_b=fb["d9_moon_sign_index"],
    )

    manglik_a = compute_manglik_dosha(
        lagna_sign_index=fa["lagna_sign_index"],
        moon_sign_index=fa["moon_sign_index"],
        venus_sign_index=fa["venus_sign_index"],
        mars_sign_index=fa["mars_sign_index"],
        jupiter_sign_index=fa["jupiter_sign_index"],
        saturn_sign_index=fa["saturn_sign_index"],
        rahu_sign_index=fa["rahu_sign_index"],
        ketu_sign_index=fa["ketu_sign_index"],
    )
    manglik_b = compute_manglik_dosha(
        lagna_sign_index=fb["lagna_sign_index"],
        moon_sign_index=fb["moon_sign_index"],
        venus_sign_index=fb["venus_sign_index"],
        mars_sign_index=fb["mars_sign_index"],
        jupiter_sign_index=fb["jupiter_sign_index"],
        saturn_sign_index=fb["saturn_sign_index"],
        rahu_sign_index=fb["rahu_sign_index"],
        ketu_sign_index=fb["ketu_sign_index"],
    )

    # Partner-level mutual Manglik cancellation checks
    mutual_notes: List[str] = []
    mutual_cancelled = False
    if manglik_a["effective_manglik"] and manglik_b["effective_manglik"]:
        mutual_cancelled = True
        mutual_notes.append(
            "Both partners show Manglik placement; mutual Manglik status is traditionally considered mutually balancing."
        )
    elif manglik_a["effective_manglik"] and not manglik_b["is_manglik"]:
        if manglik_b["other_malefics_in_manglik_houses"]:
            malefics = ", ".join(manglik_b["other_malefics_in_manglik_houses"])
            mutual_cancelled = True
            mutual_notes.append(
                f"Partner B has {malefics} in Manglik houses (1/2/4/7/8/12), often noted as balancing Partner A's Manglik placement."
            )
    elif manglik_b["effective_manglik"] and not manglik_a["is_manglik"]:
        if manglik_a["other_malefics_in_manglik_houses"]:
            malefics = ", ".join(manglik_a["other_malefics_in_manglik_houses"])
            mutual_cancelled = True
            mutual_notes.append(
                f"Partner A has {malefics} in Manglik houses (1/2/4/7/8/12), often noted as balancing Partner B's Manglik placement."
            )

    factors = _build_matching_factors(ashtakoota, manglik_a, manglik_b, mutual_notes)

    return {
        **ashtakoota,
        "manglik": {
            "partner_a": manglik_a,
            "partner_b": manglik_b,
            "mutual_cancellation": mutual_cancelled,
            "mutual_notes": mutual_notes,
        },
        "factors": factors,
        "factor_ids": list(factors.keys()),
    }
