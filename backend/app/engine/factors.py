"""
Deterministic Parashari Vedic astrology factor computation (pure math, no LLM/DB).

Computes from a chart:
- Whole-sign house lords and placements (``lord_{house}_in_{placed_house}``)
- Planet dignity (exalted, moolatrikona, own, friendly, neutral, enemy, debilitated)
- Functional nature per lagna (benefic, neutral, malefic, yogakaraka)
- Same-sign conjunctions and whole-sign graha drishti (7th for all; 4,8 Mars; 5,9 Jupiter; 3,10 Saturn)
- Combustion with standard Parashari orbs (Moon 12, Mars 17, Mercury 14/12R, Jupiter 11, Venus 10/8R, Saturn 15)
- Retrograde status for real planets only (Mars..Saturn; Rahu/Ketu never reported as retrograde factors)
- Basic yogas: Gajakesari, Budhaditya, Chandra-Mangala, Panch Mahapurusha (5), Viparita Raja
- Current Mahadasha & Antardasha lordship, placement, dignity, combust/retrograde, and mutual relation
"""
from __future__ import annotations

import datetime
from typing import Any, Dict, List, Optional, Tuple

__all__ = [
    "angular_distance",
    "compute_planet_dignity",
    "is_planet_combust",
    "compute_parashari_factors",
]

SIGNS_ORDER: Tuple[str, ...] = (
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
)

SIGN_TO_INDEX: Dict[str, int] = {name: idx for idx, name in enumerate(SIGNS_ORDER)}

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

REAL_PLANETS: Tuple[str, ...] = (
    "Sun",
    "Moon",
    "Mars",
    "Mercury",
    "Jupiter",
    "Venus",
    "Saturn",
)
RETROGRADE_ELIGIBLE: Tuple[str, ...] = ("Mars", "Mercury", "Jupiter", "Venus", "Saturn")
ALL_GRAHAS: Tuple[str, ...] = (
    "Sun",
    "Moon",
    "Mars",
    "Mercury",
    "Jupiter",
    "Venus",
    "Saturn",
    "Rahu",
    "Ketu",
)

EXALTATION_SIGNS: Dict[str, str] = {
    "Sun": "Aries",
    "Moon": "Taurus",
    "Mars": "Capricorn",
    "Mercury": "Virgo",
    "Jupiter": "Cancer",
    "Venus": "Pisces",
    "Saturn": "Libra",
    "Rahu": "Taurus",
    "Ketu": "Scorpio",
}

DEBILITATION_SIGNS: Dict[str, str] = {
    "Sun": "Libra",
    "Moon": "Scorpio",
    "Mars": "Cancer",
    "Mercury": "Pisces",
    "Jupiter": "Capricorn",
    "Venus": "Virgo",
    "Saturn": "Aries",
    "Rahu": "Scorpio",
    "Ketu": "Taurus",
}

# Standard BPHS Moolatrikona sign and [start_deg, end_deg) within the sign
MOOLATRIKONA_RANGES: Dict[str, Tuple[str, float, float]] = {
    "Sun": ("Leo", 0.0, 20.0),
    "Moon": ("Taurus", 3.0, 30.0),
    "Mars": ("Aries", 0.0, 12.0),
    "Mercury": ("Virgo", 15.0, 20.0),
    "Jupiter": ("Sagittarius", 0.0, 10.0),
    "Venus": ("Libra", 0.0, 15.0),
    "Saturn": ("Aquarius", 0.0, 20.0),
}

OWN_SIGNS: Dict[str, Tuple[str, ...]] = {
    "Sun": ("Leo",),
    "Moon": ("Cancer",),
    "Mars": ("Aries", "Scorpio"),
    "Mercury": ("Gemini", "Virgo"),
    "Jupiter": ("Sagittarius", "Pisces"),
    "Venus": ("Taurus", "Libra"),
    "Saturn": ("Capricorn", "Aquarius"),
    "Rahu": (),
    "Ketu": (),
}

# Standard Parashari Naisargika Maitri (natural friendship)
NATURAL_FRIENDS: Dict[str, Tuple[str, ...]] = {
    "Sun": ("Moon", "Mars", "Jupiter"),
    "Moon": ("Sun", "Mercury"),
    "Mars": ("Sun", "Moon", "Jupiter"),
    "Mercury": ("Sun", "Venus"),
    "Jupiter": ("Sun", "Moon", "Mars"),
    "Venus": ("Mercury", "Saturn"),
    "Saturn": ("Mercury", "Venus"),
    "Rahu": ("Venus", "Saturn", "Mercury"),
    "Ketu": ("Mars", "Venus", "Saturn"),
}

NATURAL_ENEMIES: Dict[str, Tuple[str, ...]] = {
    "Sun": ("Venus", "Saturn"),
    "Moon": (),
    "Mars": ("Mercury",),
    "Mercury": ("Moon",),
    "Jupiter": ("Mercury", "Venus"),
    "Venus": ("Sun", "Moon"),
    "Saturn": ("Sun", "Moon", "Mars"),
    "Rahu": ("Sun", "Moon", "Mars"),
    "Ketu": ("Sun", "Moon"),
}

# Functional nature per Lagna sign (BPHS lordship principles)
FUNCTIONAL_NATURE_BY_LAGNA: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "Aries": {
        "benefic": ("Mars", "Sun", "Jupiter"),
        "neutral": ("Moon", "Venus"),
        "malefic": ("Mercury", "Saturn"),
        "yogakaraka": (),
    },
    "Taurus": {
        "benefic": ("Venus", "Mercury", "Saturn"),
        "neutral": ("Sun",),
        "malefic": ("Moon", "Mars", "Jupiter"),
        "yogakaraka": ("Saturn",),
    },
    "Gemini": {
        "benefic": ("Mercury", "Venus"),
        "neutral": ("Moon", "Saturn"),
        "malefic": ("Sun", "Mars", "Jupiter"),
        "yogakaraka": (),
    },
    "Cancer": {
        "benefic": ("Moon", "Mars", "Jupiter"),
        "neutral": ("Sun",),
        "malefic": ("Mercury", "Venus", "Saturn"),
        "yogakaraka": ("Mars",),
    },
    "Leo": {
        "benefic": ("Sun", "Mars", "Jupiter"),
        "neutral": ("Moon",),
        "malefic": ("Mercury", "Venus", "Saturn"),
        "yogakaraka": ("Mars",),
    },
    "Virgo": {
        "benefic": ("Mercury", "Venus"),
        "neutral": ("Sun", "Saturn"),
        "malefic": ("Moon", "Mars", "Jupiter"),
        "yogakaraka": (),
    },
    "Libra": {
        "benefic": ("Venus", "Mercury", "Saturn"),
        "neutral": ("Moon",),
        "malefic": ("Sun", "Mars", "Jupiter"),
        "yogakaraka": ("Saturn",),
    },
    "Scorpio": {
        "benefic": ("Mars", "Sun", "Moon", "Jupiter"),
        "neutral": (),
        "malefic": ("Mercury", "Venus", "Saturn"),
        "yogakaraka": (),
    },
    "Sagittarius": {
        "benefic": ("Jupiter", "Sun", "Mars"),
        "neutral": ("Moon",),
        "malefic": ("Mercury", "Venus", "Saturn"),
        "yogakaraka": (),
    },
    "Capricorn": {
        "benefic": ("Saturn", "Venus", "Mercury"),
        "neutral": ("Sun",),
        "malefic": ("Moon", "Mars", "Jupiter"),
        "yogakaraka": ("Venus",),
    },
    "Aquarius": {
        "benefic": ("Saturn", "Venus"),
        "neutral": ("Sun", "Mars", "Mercury"),
        "malefic": ("Moon", "Jupiter"),
        "yogakaraka": ("Venus",),
    },
    "Pisces": {
        "benefic": ("Jupiter", "Moon", "Mars"),
        "neutral": ("Mercury",),
        "malefic": ("Sun", "Venus", "Saturn"),
        "yogakaraka": (),
    },
}

# Standard Parashari combustion orbs (degrees from Sun): (direct_orb, retrograde_orb)
COMBUSTION_ORBS: Dict[str, Tuple[float, float]] = {
    "Moon": (12.0, 12.0),
    "Mars": (17.0, 17.0),
    "Mercury": (14.0, 12.0),
    "Jupiter": (11.0, 11.0),
    "Venus": (10.0, 8.0),
    "Saturn": (15.0, 15.0),
}

# Whole-sign aspect offsets (in houses counting from planet's house)
SPECIAL_ASPECTS: Dict[str, Tuple[int, ...]] = {
    "Mars": (4, 7, 8),
    "Jupiter": (5, 7, 9),
    "Saturn": (3, 7, 10),
}

PANCH_MAHAPURUSHA_NAMES: Dict[str, str] = {
    "Mars": "ruchaka",
    "Mercury": "bhadra",
    "Jupiter": "hamsa",
    "Venus": "malavya",
    "Saturn": "shasha",
}


def angular_distance(lon1: float, lon2: float) -> float:
    """Returns shortest ecliptic angular separation [0, 180] between two longitudes."""
    diff = abs((lon1 - lon2) % 360.0)
    return min(diff, 360.0 - diff)


def compute_planet_dignity(
    planet: str,
    sign: str,
    deg_in_sign: Optional[float] = None,
) -> str:
    """
    Computes standard Parashari planetary dignity for a planet in a zodiac sign.
    Returns one of: exalted, moolatrikona, own, friendly, neutral, enemy, debilitated.
    """
    if DEBILITATION_SIGNS.get(planet) == sign:
        return "debilitated"

    if EXALTATION_SIGNS.get(planet) == sign:
        # Moon's Moolatrikona is Taurus 3-30 deg; 0-3 deg is deepest exaltation
        if planet == "Moon" and deg_in_sign is not None and deg_in_sign > 3.0:
            return "moolatrikona"
        # Mercury's Exaltation is Virgo 0-15 deg; 15-20 Moolatrikona; 20-30 Own
        if planet == "Mercury" and deg_in_sign is not None:
            if 15.0 <= deg_in_sign < 20.0:
                return "moolatrikona"
            if deg_in_sign >= 20.0:
                return "own"
        return "exalted"

    mt = MOOLATRIKONA_RANGES.get(planet)
    if mt and mt[0] == sign:
        if deg_in_sign is None or (mt[1] <= deg_in_sign < mt[2]):
            return "moolatrikona"

    if sign in OWN_SIGNS.get(planet, ()):
        return "own"

    sign_lord = SIGN_TO_LORD.get(sign, "")
    if sign_lord in NATURAL_FRIENDS.get(planet, ()):
        return "friendly"
    if sign_lord in NATURAL_ENEMIES.get(planet, ()):
        return "enemy"
    return "neutral"


def is_planet_combust(
    planet: str,
    planet_lon: float,
    sun_lon: float,
    retrograde: bool = False,
) -> bool:
    """Checks standard Parashari combustion against Sun's sidereal longitude."""
    if planet not in COMBUSTION_ORBS:
        return False
    direct_orb, retro_orb = COMBUSTION_ORBS[planet]
    orb = retro_orb if retrograde else direct_orb
    return angular_distance(planet_lon, sun_lon) <= orb


def _get_planet_lon(pdata: Dict[str, Any]) -> float:
    if "longitude" in pdata and pdata["longitude"] is not None:
        return float(pdata["longitude"]) % 360.0
    sign_idx = int(pdata.get("sign_index", SIGN_TO_INDEX.get(str(pdata.get("sign", "Aries")), 0)))
    deg = float(pdata.get("deg_in_sign", 0.0))
    return (sign_idx * 30.0 + deg) % 360.0


def _resolve_current_dasha(dasha_data: Dict[str, Any], key: str, list_key: str) -> Optional[Dict[str, Any]]:
    cur = dasha_data.get(key)
    if isinstance(cur, dict) and cur.get("lord"):
        return cur
    today_iso = datetime.date.today().isoformat()
    for period in dasha_data.get(list_key, []) or []:
        if isinstance(period, dict) and period.get("start") and period.get("end"):
            if str(period["start"]) <= today_iso <= str(period["end"]):
                return period
    return None


def _dasha_relation_code(sign_diff_1_to_12: int) -> Tuple[str, str]:
    """Returns (stable_slug, descriptive_type) for house distance 1..12 from maha lord to antar lord."""
    mapping = {
        1: ("conjunct_1_1", "conjunct"),
        2: ("dwirdwadasha_2_12", "2_12"),
        12: ("dwirdwadasha_2_12", "2_12"),
        3: ("upachaya_3_11", "3_11"),
        11: ("upachaya_3_11", "3_11"),
        4: ("kendra_4_10", "kendra"),
        10: ("kendra_4_10", "kendra"),
        5: ("trine_5_9", "trine"),
        9: ("trine_5_9", "trine"),
        6: ("shadashtaka_6_8", "6_8"),
        8: ("shadashtaka_6_8", "6_8"),
        7: ("opposition_1_7", "mutual_7th"),
    }
    return mapping.get(sign_diff_1_to_12, (f"offset_{sign_diff_1_to_12}", "other"))


def _get_planet_friendship(p1: str, p2: str) -> str:
    if p1 == p2:
        return "same_planet"
    if p2 in NATURAL_FRIENDS.get(p1, ()):
        return "friend"
    if p2 in NATURAL_ENEMIES.get(p1, ()):
        return "enemy"
    return "neutral"


def compute_parashari_factors(chart_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Computes all deterministic Parashari astrological factors from chart_data.
    Returns a structured dict containing:
    - ``factors``: dict keyed by stable factor_id -> factor payload
    - ``planet_details``: per-planet dignity, combust, retrograde_real, houses_owned, functional_nature
    - ``house_lords``: 1..12 house lordships and placements
    - ``conjunctions``: same-sign planet groups
    - ``aspects``: whole-sign graha drishti map
    - ``yogas``: triggered Parashari yogas
    - ``dasha_analysis``: current Mahadasha/Antardasha analysis & relation
    """
    asc = chart_data.get("ascendant") or {}
    lagna_sign = str(asc.get("sign", "Aries"))
    lagna_sign_idx = int(asc.get("sign_index", SIGN_TO_INDEX.get(lagna_sign, 0))) % 12

    # Whole-sign houses 1..12
    house_to_sign: Dict[int, str] = {}
    sign_to_house: Dict[str, int] = {}
    for h in range(1, 13):
        s_name = SIGNS_ORDER[(lagna_sign_idx + h - 1) % 12]
        house_to_sign[h] = s_name
        sign_to_house[s_name] = h

    raw_planets = chart_data.get("planets") or {}
    sun_data = raw_planets.get("Sun") or {}
    sun_lon = _get_planet_lon(sun_data) if sun_data else 0.0

    # Houses owned per planet
    houses_owned_map: Dict[str, List[int]] = {p: [] for p in ALL_GRAHAS}
    for h in range(1, 13):
        lord = SIGN_TO_LORD[house_to_sign[h]]
        houses_owned_map[lord].append(h)

    func_table = FUNCTIONAL_NATURE_BY_LAGNA.get(lagna_sign, {})

    factors: Dict[str, Dict[str, Any]] = {}

    def _add_factor(fid: str, category: str, **data: Any) -> None:
        factors[fid] = {"id": fid, "category": category, **data}

    # 1. Planet details: dignity, combustion, real retrograde, functional nature
    planet_details: Dict[str, Dict[str, Any]] = {}
    for pname in ALL_GRAHAS:
        pdata = raw_planets.get(pname)
        if not isinstance(pdata, dict):
            continue
        sign = str(pdata.get("sign", ""))
        sign_idx = int(pdata.get("sign_index", SIGN_TO_INDEX.get(sign, 0))) % 12
        house = int(pdata.get("house") or sign_to_house.get(sign, 0))
        deg_in_sign = float(pdata.get("deg_in_sign", 0.0)) if pdata.get("deg_in_sign") is not None else None
        plon = _get_planet_lon(pdata)

        # Retrograde only for real planets (never Rahu/Ketu)
        raw_retro = bool(pdata.get("retrograde", False))
        real_retro = raw_retro if pname in RETROGRADE_ELIGIBLE else False

        dignity = compute_planet_dignity(pname, sign, deg_in_sign)
        combust = is_planet_combust(pname, plon, sun_lon, retrograde=real_retro) if sun_data else False

        func_nature = "neutral"
        if pname in func_table.get("benefic", ()):
            func_nature = "benefic"
        elif pname in func_table.get("malefic", ()):
            func_nature = "malefic"
        yogakaraka = pname in func_table.get("yogakaraka", ())

        planet_details[pname] = {
            "name": pname,
            "sign": sign,
            "sign_index": sign_idx,
            "house": house,
            "dignity": dignity,
            "combust": combust,
            "retrograde": real_retro,
            "houses_owned": houses_owned_map.get(pname, []),
            "functional_nature": func_nature,
            "yogakaraka": yogakaraka,
        }

        _add_factor(
            f"planet_{pname.lower()}_h{house}",
            "placement",
            planet=pname,
            sign=sign,
            house=house,
            dignity=dignity,
            combust=combust,
            retrograde=real_retro,
        )
        _add_factor(
            f"dignity_{dignity}_{pname.lower()}",
            "dignity",
            planet=pname,
            sign=sign,
            house=house,
            dignity=dignity,
        )
        if combust:
            _add_factor(
                f"combust_{pname.lower()}",
                "combustion",
                planet=pname,
                sign=sign,
                house=house,
            )
        if real_retro:
            _add_factor(
                f"retro_{pname.lower()}",
                "retrograde",
                planet=pname,
                sign=sign,
                house=house,
            )
        if pname in REAL_PLANETS:
            _add_factor(
                f"func_{func_nature}_{pname.lower()}",
                "functional_nature",
                planet=pname,
                nature=func_nature,
                yogakaraka=yogakaraka,
                houses_owned=houses_owned_map.get(pname, []),
            )

    # 2. Lagna + House lords (1..12)
    _add_factor("lagna_" + lagna_sign.lower(), "lagna", sign=lagna_sign, house=1)
    house_lords: Dict[int, Dict[str, Any]] = {}
    for h in range(1, 13):
        h_sign = house_to_sign[h]
        lord = SIGN_TO_LORD[h_sign]
        lord_info = planet_details.get(lord)
        placed_house = lord_info["house"] if lord_info else 0
        placed_sign = lord_info["sign"] if lord_info else ""
        house_lords[h] = {
            "house": h,
            "sign": h_sign,
            "lord": lord,
            "placed_house": placed_house,
            "placed_sign": placed_sign,
            "dignity": lord_info["dignity"] if lord_info else "neutral",
        }
        if placed_house:
            _add_factor(
                f"lord_{h}_in_{placed_house}",
                "house_lord",
                house=h,
                house_sign=h_sign,
                lord=lord,
                placed_house=placed_house,
                placed_sign=placed_sign,
            )

    # 3. Same-sign conjunctions (pairwise + sign cluster)
    by_house: Dict[int, List[str]] = {h: [] for h in range(1, 13)}
    for pname, pinfo in planet_details.items():
        if 1 <= pinfo["house"] <= 12:
            by_house[pinfo["house"]].append(pname)

    conjunctions: List[Dict[str, Any]] = []
    for h in range(1, 13):
        occupants = by_house[h]
        if len(occupants) < 2:
            continue
        conjunctions.append({"house": h, "sign": house_to_sign[h], "planets": list(occupants)})
        for i in range(len(occupants)):
            for j in range(i + 1, len(occupants)):
                p1, p2 = occupants[i], occupants[j]
                _add_factor(
                    f"conj_{p1.lower()}_{p2.lower()}_h{h}",
                    "conjunction",
                    planets=[p1, p2],
                    house=h,
                    sign=house_to_sign[h],
                )

    # 4. Whole-sign Graha Drishti (aspects)
    aspects: Dict[str, List[int]] = {}
    for pname, pinfo in planet_details.items():
        h = pinfo["house"]
        if h < 1 or h > 12:
            continue
        offsets = SPECIAL_ASPECTS.get(pname, (7,))
        aspected_houses = [((h - 1 + off - 1) % 12) + 1 for off in offsets]
        aspects[pname] = aspected_houses
        for target_h in aspected_houses:
            _add_factor(
                f"aspect_{pname.lower()}_h{target_h}",
                "aspect_house",
                planet=pname,
                from_house=h,
                target_house=target_h,
                target_sign=house_to_sign[target_h],
            )
            for target_p in by_house.get(target_h, []):
                if target_p != pname:
                    _add_factor(
                        f"aspect_{pname.lower()}_on_{target_p.lower()}",
                        "aspect_planet",
                        planet=pname,
                        target_planet=target_p,
                        from_house=h,
                        target_house=target_h,
                    )

    # 5. Basic Yogas
    yogas: List[Dict[str, Any]] = []
    moon_info = planet_details.get("Moon")
    jup_info = planet_details.get("Jupiter")
    sun_info = planet_details.get("Sun")
    merc_info = planet_details.get("Mercury")
    mars_info = planet_details.get("Mars")

    # Gajakesari: Jupiter in Kendra (1,4,7,10) from Moon
    if moon_info and jup_info:
        rel_from_moon = ((jup_info["sign_index"] - moon_info["sign_index"]) % 12) + 1
        if rel_from_moon in (1, 4, 7, 10):
            yogas.append({"id": "yoga_gajakesari", "name": "Gajakesari Yoga", "planets": ["Jupiter", "Moon"]})
            _add_factor(
                "yoga_gajakesari",
                "yoga",
                yoga_name="Gajakesari Yoga",
                planets=["Jupiter", "Moon"],
                house_from_moon=rel_from_moon,
            )

    # Budhaditya: Sun and Mercury in same sign
    if sun_info and merc_info and sun_info["sign_index"] == merc_info["sign_index"]:
        yogas.append(
            {
                "id": "yoga_budhaditya",
                "name": "Budhaditya Yoga",
                "planets": ["Sun", "Mercury"],
                "house": sun_info["house"],
                "mercury_combust": merc_info["combust"],
            }
        )
        _add_factor(
            "yoga_budhaditya",
            "yoga",
            yoga_name="Budhaditya Yoga",
            planets=["Sun", "Mercury"],
            house=sun_info["house"],
            mercury_combust=merc_info["combust"],
        )

    # Chandra-Mangala: Moon and Mars in same sign
    if moon_info and mars_info and moon_info["sign_index"] == mars_info["sign_index"]:
        yogas.append(
            {
                "id": "yoga_chandra_mangala",
                "name": "Chandra-Mangala Yoga",
                "planets": ["Moon", "Mars"],
                "house": moon_info["house"],
            }
        )
        _add_factor(
            "yoga_chandra_mangala",
            "yoga",
            yoga_name="Chandra-Mangala Yoga",
            planets=["Moon", "Mars"],
            house=moon_info["house"],
        )

    # Five Panch Mahapurusha Yogas
    for pname, yoga_slug in PANCH_MAHAPURUSHA_NAMES.items():
        pinfo = planet_details.get(pname)
        if not pinfo:
            continue
        if pinfo["house"] in (1, 4, 7, 10) and pinfo["dignity"] in ("exalted", "moolatrikona", "own"):
            fid = f"yoga_panch_mahapurusha_{yoga_slug}"
            yogas.append(
                {
                    "id": fid,
                    "name": f"{yoga_slug.title()} Yoga",
                    "planets": [pname],
                    "house": pinfo["house"],
                    "dignity": pinfo["dignity"],
                }
            )
            _add_factor(
                fid,
                "yoga",
                yoga_name=f"{yoga_slug.title()} Yoga",
                planets=[pname],
                house=pinfo["house"],
                dignity=pinfo["dignity"],
            )

    # Viparita Raja Yoga: lord of 6, 8, or 12 placed in 6, 8, or 12
    viparita_triggers: List[Dict[str, Any]] = []
    viparita_names = {6: "Harsha", 8: "Sarala", 12: "Vimala"}
    for dusthana_h in (6, 8, 12):
        lord_entry = house_lords.get(dusthana_h)
        if lord_entry and lord_entry["placed_house"] in (6, 8, 12):
            viparita_triggers.append(
                {
                    "variant": viparita_names[dusthana_h],
                    "lord": lord_entry["lord"],
                    "from_house": dusthana_h,
                    "in_house": lord_entry["placed_house"],
                }
            )
    if viparita_triggers:
        yogas.append(
            {
                "id": "yoga_viparita_raja",
                "name": "Viparita Raja Yoga",
                "triggers": viparita_triggers,
            }
        )
        _add_factor(
            "yoga_viparita_raja",
            "yoga",
            yoga_name="Viparita Raja Yoga",
            triggers=viparita_triggers,
        )

    # 6. Current Mahadasha & Antardasha Analysis
    dasha_data = chart_data.get("dasha") or {}
    maha_cur = _resolve_current_dasha(dasha_data, "current_mahadasha", "mahadashas")
    antar_cur = _resolve_current_dasha(dasha_data, "current_antardasha", "antardashas")

    dasha_analysis: Dict[str, Any] = {}
    maha_lord = str(maha_cur["lord"]) if maha_cur and maha_cur.get("lord") else None
    antar_lord = str(antar_cur["lord"]) if antar_cur and antar_cur.get("lord") else None

    if maha_lord and maha_lord in planet_details:
        minfo = planet_details[maha_lord]
        dasha_analysis["mahadasha"] = {
            "lord": maha_lord,
            "start": str(maha_cur.get("start", "")),
            "end": str(maha_cur.get("end", "")),
            "houses_owned": minfo["houses_owned"],
            "house_placed": minfo["house"],
            "sign": minfo["sign"],
            "dignity": minfo["dignity"],
            "combust": minfo["combust"],
            "retrograde": minfo["retrograde"],
            "functional_nature": minfo["functional_nature"],
        }
        _add_factor(
            f"dasha_maha_{maha_lord.lower()}_h{minfo['house']}",
            "dasha",
            level="mahadasha",
            **dasha_analysis["mahadasha"],
        )

    if antar_lord and antar_lord in planet_details:
        ainfo = planet_details[antar_lord]
        dasha_analysis["antardasha"] = {
            "lord": antar_lord,
            "start": str(antar_cur.get("start", "")),
            "end": str(antar_cur.get("end", "")),
            "houses_owned": ainfo["houses_owned"],
            "house_placed": ainfo["house"],
            "sign": ainfo["sign"],
            "dignity": ainfo["dignity"],
            "combust": ainfo["combust"],
            "retrograde": ainfo["retrograde"],
            "functional_nature": ainfo["functional_nature"],
        }
        _add_factor(
            f"dasha_antar_{antar_lord.lower()}_h{ainfo['house']}",
            "dasha",
            level="antardasha",
            **dasha_analysis["antardasha"],
        )

    if maha_lord in planet_details and antar_lord in planet_details:
        minfo = planet_details[maha_lord]
        ainfo = planet_details[antar_lord]
        sign_diff = ((ainfo["sign_index"] - minfo["sign_index"]) % 12) + 1
        rel_slug, rel_type = _dasha_relation_code(sign_diff)
        friendship = _get_planet_friendship(maha_lord, antar_lord)
        maha_aspects_antar = ainfo["house"] in aspects.get(maha_lord, [])
        antar_aspects_maha = minfo["house"] in aspects.get(antar_lord, [])

        relation_payload = {
            "mahadasha_lord": maha_lord,
            "antardasha_lord": antar_lord,
            "house_distance_from_maha": sign_diff,
            "relation_type": rel_type,
            "natural_friendship": friendship,
            "maha_aspects_antar": maha_aspects_antar,
            "antar_aspects_maha": antar_aspects_maha,
        }
        dasha_analysis["relation"] = relation_payload
        _add_factor(
            f"dasha_relation_{rel_slug}",
            "dasha_relation",
            **relation_payload,
        )

    return {
        "lagna_sign": lagna_sign,
        "factors": factors,
        "planet_details": planet_details,
        "house_lords": house_lords,
        "conjunctions": conjunctions,
        "aspects": aspects,
        "yogas": yogas,
        "dasha_analysis": dasha_analysis,
    }
