"""
Pure deterministic Vedic Doshas engine (Parashari, Lahiri, whole-sign, mean node).

Zero imports from app.ai, app.api, app.services, or app.models.

Evaluates:
1. Mangal (Kuja) Dosha — reuses compute_manglik_dosha from app.engine.ashtakoota
   (houses 1, 2, 4, 7, 8, 12 from Lagna, Moon, and Venus + cancellations).
2. Kaal Sarp Dosha — checks whether all 7 classical planets (Sun to Saturn)
   or 6 of 7 (Partial) fall within the Rahu->Ketu or Ketu->Rahu forward
   zodiac arc, and identifies the 12 classical types from Rahu's house.
3. Sade Sati & Shani Dhaiya — evaluates transiting Saturn vs natal Moon sign
   on a target date (rising 12th, peak 1st, setting 2nd; Dhaiya 4th or 8th)
   and builds the full birth-to-age-90 Sade Sati timeline from Saturn sign
   ingress dates including retrograde re-entries as separate intervals.
"""
from __future__ import annotations

import datetime
import hashlib
import json
from typing import Any, Dict, List, Optional, Tuple

from app.engine.ashtakoota import SIGN_NAMES, compute_manglik_dosha
from app.engine.config import DEFAULT_SETTINGS, CalcSettings
from app.engine.ephemeris import SWE_SATURN, calc_body, init_ephemeris, julian_day
from app.engine.transits import positions_on
from app.engine.version import ENGINE_VERSION

__all__ = [
    "KAAL_SARP_PLANETS",
    "KAAL_SARP_TYPES",
    "SADE_SATI_PHASES",
    "DHAIYA_HOUSES",
    "compute_chart_hash",
    "evaluate_mangal_dosha",
    "evaluate_kaal_sarp_dosha",
    "evaluate_sade_sati_and_dhaiya",
    "compute_doshas",
]

KAAL_SARP_PLANETS: Tuple[str, ...] = (
    "Sun",
    "Moon",
    "Mars",
    "Mercury",
    "Jupiter",
    "Venus",
    "Saturn",
)

KAAL_SARP_TYPES: Dict[int, str] = {
    1: "Anant",
    2: "Kulik",
    3: "Vasuki",
    4: "Shankhpal",
    5: "Padma",
    6: "Mahapadma",
    7: "Takshak",
    8: "Karkotak",
    9: "Shankhachud",
    10: "Ghatak",
    11: "Vishdhar",
    12: "Sheshnag",
}

SADE_SATI_PHASES: Dict[int, str] = {
    12: "rising",
    1: "peak",
    2: "setting",
}

DHAIYA_HOUSES = frozenset({4, 8})

_MANGLIK_TO_BADGE: Dict[str, str] = {
    "manglik": "present",
    "anshik_manglik": "partial",
    "cancelled": "cancelled",
    "non_manglik": "not_present",
}

_CYCLE_GAP_DAYS = 730  # ~2 years separates distinct ~29.5-year Saturn orbits


def _whole_sign_house(body_sign_idx: int, ref_sign_idx: int) -> int:
    return ((body_sign_idx - ref_sign_idx) % 12) + 1


def _body_sign_index(body: Dict[str, Any]) -> int:
    if "sign_index" in body and body["sign_index"] is not None:
        return int(body["sign_index"]) % 12
    if "longitude" in body and body["longitude"] is not None:
        return int((float(body["longitude"]) % 360.0) / 30.0) % 12
    raise ValueError("Body must include sign_index or longitude.")


def _body_longitude(body: Dict[str, Any]) -> float:
    if "longitude" in body and body["longitude"] is not None:
        return float(body["longitude"]) % 360.0
    if "sign_index" in body and body["sign_index"] is not None:
        deg = float(body.get("deg_in_sign", 15.0))
        return ((int(body["sign_index"]) % 12) * 30.0 + deg) % 360.0
    raise ValueError("Body must include longitude or sign_index.")


def compute_chart_hash(chart_data: Dict[str, Any]) -> str:
    """Compute a deterministic SHA-256 hex digest for a chart's placements."""
    asc = chart_data.get("ascendant") or {}
    planets = chart_data.get("planets") or {}
    canonical_planets: Dict[str, Dict[str, Any]] = {}
    for pname in sorted(planets.keys()):
        pdata = planets.get(pname)
        if not isinstance(pdata, dict):
            continue
        entry: Dict[str, Any] = {}
        if "sign_index" in pdata:
            entry["sign_index"] = int(pdata["sign_index"]) % 12
        if "longitude" in pdata:
            entry["longitude"] = round(float(pdata["longitude"]) % 360.0, 6)
        if "house" in pdata:
            entry["house"] = int(pdata["house"])
        canonical_planets[pname] = entry

    canonical = {
        "utc_time": chart_data.get("utc_time"),
        "settings_id": chart_data.get("settings_id"),
        "ascendant": {
            "sign_index": int(asc["sign_index"]) % 12 if "sign_index" in asc else None,
            "longitude": round(float(asc["longitude"]) % 360.0, 6) if "longitude" in asc else None,
        },
        "planets": canonical_planets,
    }
    raw = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# 1. Mangal Dosha (single-chart wrapper over ashtakoota.compute_manglik_dosha)
# ---------------------------------------------------------------------------

def evaluate_mangal_dosha(chart: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate Mangal (Kuja) Dosha for a single chart reusing ashtakoota logic."""
    asc = chart.get("ascendant") or {}
    planets = chart.get("planets") or {}
    moon = planets.get("Moon") or {}
    mars = planets.get("Mars") or {}
    venus = planets.get("Venus") or {}
    jupiter = planets.get("Jupiter") or {}
    saturn = planets.get("Saturn") or {}
    rahu = planets.get("Rahu") or {}
    ketu = planets.get("Ketu") or {}

    if "sign_index" not in asc and "longitude" not in asc:
        raise ValueError("Chart must contain Ascendant sign_index or longitude.")
    for required_name, body in (("Moon", moon), ("Mars", mars), ("Venus", venus)):
        if "sign_index" not in body and "longitude" not in body:
            raise ValueError(f"Chart must contain {required_name} sign_index or longitude.")

    lagna_idx = _body_sign_index(asc)
    moon_idx = _body_sign_index(moon)
    venus_idx = _body_sign_index(venus)
    mars_idx = _body_sign_index(mars)
    jupiter_idx = _body_sign_index(jupiter) if jupiter else None
    saturn_idx = _body_sign_index(saturn) if saturn else None
    rahu_idx = _body_sign_index(rahu) if rahu else None
    ketu_idx = _body_sign_index(ketu) if ketu else None

    res = compute_manglik_dosha(
        lagna_sign_index=lagna_idx,
        moon_sign_index=moon_idx,
        venus_sign_index=venus_idx,
        mars_sign_index=mars_idx,
        jupiter_sign_index=jupiter_idx,
        saturn_sign_index=saturn_idx,
        rahu_sign_index=rahu_idx,
        ketu_sign_index=ketu_idx,
    )

    refs = res["references"]
    mars_h_lagna = refs["lagna"]["house"]
    mars_h_moon = refs["moon"]["house"]
    mars_h_venus = refs["venus"]["house"]

    evidence: List[Dict[str, Any]] = [
        {
            "planet": "Mars",
            "sign": SIGN_NAMES[mars_idx],
            "sign_index": mars_idx,
            "house": mars_h_lagna,
            "role": "mars_placement",
            "note": f"Lagna H{mars_h_lagna}, Moon H{mars_h_moon}, Venus H{mars_h_venus}",
        },
        {
            "planet": "Moon",
            "sign": SIGN_NAMES[moon_idx],
            "sign_index": moon_idx,
            "house": _whole_sign_house(moon_idx, lagna_idx),
            "role": "reference_moon",
            "note": f"Mars in H{mars_h_moon} from Moon",
        },
        {
            "planet": "Venus",
            "sign": SIGN_NAMES[venus_idx],
            "sign_index": venus_idx,
            "house": _whole_sign_house(venus_idx, lagna_idx),
            "role": "reference_venus",
            "note": f"Mars in H{mars_h_venus} from Venus",
        },
    ]
    if jupiter_idx is not None:
        evidence.append(
            {
                "planet": "Jupiter",
                "sign": SIGN_NAMES[jupiter_idx],
                "sign_index": jupiter_idx,
                "house": _whole_sign_house(jupiter_idx, lagna_idx),
                "role": "mitigation_check",
                "note": "Checked for aspect/conjunction or Kendra placement",
            }
        )

    return {
        "status": _MANGLIK_TO_BADGE[res["status"]],
        "manglik_status": res["status"],
        "is_manglik": res["is_manglik"],
        "effective_manglik": res["effective_manglik"],
        "cancelled": res["cancelled"],
        "method_used": res["method_used"],
        "triggered_methods": res["triggered_methods"],
        "references": refs,
        "cancellation_notes": res["cancellation_notes"],
        "other_malefics_in_manglik_houses": res["other_malefics_in_manglik_houses"],
        "evidence": evidence,
    }


# ---------------------------------------------------------------------------
# 2. Kaal Sarp Dosha
# ---------------------------------------------------------------------------

def evaluate_kaal_sarp_dosha(chart: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluate Kaal Sarp Dosha (Full, Partial, or Not present) and its type
    from Rahu's house (Anant 1 .. Sheshnag 12).
    """
    asc = chart.get("ascendant") or {}
    planets = chart.get("planets") or {}

    if "sign_index" not in asc and "longitude" not in asc:
        raise ValueError("Chart must contain Ascendant sign_index or longitude.")
    asc_idx = _body_sign_index(asc)

    rahu = planets.get("Rahu")
    ketu = planets.get("Ketu")
    if not isinstance(rahu, dict) or not isinstance(ketu, dict):
        raise ValueError("Chart must contain Rahu and Ketu.")

    rahu_lon = _body_longitude(rahu)
    ketu_lon = _body_longitude(ketu)
    rahu_sign_idx = _body_sign_index(rahu)
    ketu_sign_idx = _body_sign_index(ketu)
    rahu_house = _whole_sign_house(rahu_sign_idx, asc_idx)
    ketu_house = _whole_sign_house(ketu_sign_idx, asc_idx)

    planet_lons: Dict[str, float] = {}
    planet_signs: Dict[str, int] = {}
    planet_houses: Dict[str, int] = {}
    for pname in KAAL_SARP_PLANETS:
        pdata = planets.get(pname)
        if not isinstance(pdata, dict):
            raise ValueError(f"Chart must contain {pname} for Kaal Sarp evaluation.")
        p_lon = _body_longitude(pdata)
        p_sign = _body_sign_index(pdata)
        planet_lons[pname] = p_lon
        planet_signs[pname] = p_sign
        planet_houses[pname] = _whole_sign_house(p_sign, asc_idx)

    span_rk = (ketu_lon - rahu_lon) % 360.0
    if span_rk < 1e-9:
        span_rk = 180.0
    span_kr = (rahu_lon - ketu_lon) % 360.0
    if span_kr < 1e-9:
        span_kr = 180.0

    eps = 1e-9
    inside_rk = [
        p for p in KAAL_SARP_PLANETS if ((planet_lons[p] - rahu_lon) % 360.0) <= span_rk + eps
    ]
    inside_kr = [
        p for p in KAAL_SARP_PLANETS if ((planet_lons[p] - ketu_lon) % 360.0) <= span_kr + eps
    ]

    if len(inside_rk) == 7:
        status = "present"
        is_full = True
        is_partial = False
        arc_direction = "rahu_to_ketu"
        planets_inside = list(inside_rk)
        planets_outside: List[str] = []
    elif len(inside_kr) == 7:
        status = "present"
        is_full = True
        is_partial = False
        arc_direction = "ketu_to_rahu"
        planets_inside = list(inside_kr)
        planets_outside = []
    elif len(inside_rk) == 6:
        status = "partial"
        is_full = False
        is_partial = True
        arc_direction = "rahu_to_ketu"
        planets_inside = list(inside_rk)
        planets_outside = [p for p in KAAL_SARP_PLANETS if p not in inside_rk]
    elif len(inside_kr) == 6:
        status = "partial"
        is_full = False
        is_partial = True
        arc_direction = "ketu_to_rahu"
        planets_inside = list(inside_kr)
        planets_outside = [p for p in KAAL_SARP_PLANETS if p not in inside_kr]
    else:
        status = "not_present"
        is_full = False
        is_partial = False
        if len(inside_rk) >= len(inside_kr):
            arc_direction = "rahu_to_ketu"
            planets_inside = list(inside_rk)
        else:
            arc_direction = "ketu_to_rahu"
            planets_inside = list(inside_kr)
        planets_outside = [p for p in KAAL_SARP_PLANETS if p not in planets_inside]

    kaal_sarp_type = KAAL_SARP_TYPES[rahu_house] if status in ("present", "partial") else None

    inside_set = set(planets_inside)
    evidence: List[Dict[str, Any]] = [
        {
            "planet": "Rahu",
            "sign": SIGN_NAMES[rahu_sign_idx],
            "sign_index": rahu_sign_idx,
            "house": rahu_house,
            "role": "node_rahu",
            "note": f"Axis anchor ({round(rahu_lon % 30.0, 2)}°)",
        },
        {
            "planet": "Ketu",
            "sign": SIGN_NAMES[ketu_sign_idx],
            "sign_index": ketu_sign_idx,
            "house": ketu_house,
            "role": "node_ketu",
            "note": f"Axis anchor ({round(ketu_lon % 30.0, 2)}°)",
        },
    ]
    for pname in KAAL_SARP_PLANETS:
        is_in = pname in inside_set
        evidence.append(
            {
                "planet": pname,
                "sign": SIGN_NAMES[planet_signs[pname]],
                "sign_index": planet_signs[pname],
                "house": planet_houses[pname],
                "role": "inside_arc" if is_in else "outside_arc",
                "note": "Inside arc" if is_in else "Outside arc",
            }
        )

    return {
        "status": status,
        "is_full": is_full,
        "is_partial": is_partial,
        "kaal_sarp_type": kaal_sarp_type,
        "rahu_house": rahu_house,
        "ketu_house": ketu_house,
        "rahu_sign": SIGN_NAMES[rahu_sign_idx],
        "rahu_sign_index": rahu_sign_idx,
        "ketu_sign": SIGN_NAMES[ketu_sign_idx],
        "ketu_sign_index": ketu_sign_idx,
        "arc_direction": arc_direction,
        "planets_inside_arc": planets_inside,
        "planets_outside_arc": planets_outside,
        "evidence": evidence,
    }


# ---------------------------------------------------------------------------
# 3. Sade Sati & Shani Dhaiya
# ---------------------------------------------------------------------------

def _add_90_years(birth_date: datetime.date) -> datetime.date:
    try:
        return birth_date.replace(year=birth_date.year + 90)
    except ValueError:
        # Handle Feb 29 -> Feb 28 in non-leap year
        return birth_date.replace(year=birth_date.year + 90, day=28)


def _saturn_sign_and_deg(
    d: datetime.date,
    settings: CalcSettings,
    actual_mode: str,
) -> Tuple[int, float]:
    utc = datetime.datetime(d.year, d.month, d.day, 12, 0, 0, tzinfo=datetime.timezone.utc)
    jd = julian_day(utc)
    br = calc_body(jd, SWE_SATURN, settings, actual_mode)
    sign_idx = int(br.longitude / 30.0) % 12
    deg_in_sign = br.longitude - sign_idx * 30.0
    return sign_idx, deg_in_sign


def _compute_saturn_sign_intervals(
    start_date: datetime.date,
    end_date: datetime.date,
    settings: CalcSettings = DEFAULT_SETTINGS,
) -> List[Tuple[int, datetime.date, datetime.date]]:
    """
    Find every contiguous Saturn sidereal sign occupation interval [start, end]
    between *start_date* and *end_date* (inclusive), accurate to the single day
    at 12:00 UTC and preserving retrograde re-entries as separate intervals.
    """
    if end_date < start_date:
        return []

    actual_mode = init_ephemeris(settings)
    d = start_date
    cur_sign, cur_deg = _saturn_sign_and_deg(d, settings, actual_mode)
    run_start = d
    intervals: List[Tuple[int, datetime.date, datetime.date]] = []

    while d < end_date:
        step = 1 if (cur_deg < 1.5 or cur_deg > 28.5) else 10
        next_d = min(d + datetime.timedelta(days=step), end_date)
        next_sign, next_deg = _saturn_sign_and_deg(next_d, settings, actual_mode)
        if next_sign == cur_sign:
            d = next_d
            cur_deg = next_deg
        elif step == 1:
            intervals.append((cur_sign, run_start, d))
            cur_sign = next_sign
            cur_deg = next_deg
            run_start = next_d
            d = next_d
        else:
            # Binary search exact transition day in (d, next_d]
            lo, hi = d, next_d
            while (hi - lo).days > 1:
                mid = lo + datetime.timedelta(days=(hi - lo).days // 2)
                mid_sign, _ = _saturn_sign_and_deg(mid, settings, actual_mode)
                if mid_sign == cur_sign:
                    lo = mid
                else:
                    hi = mid
            intervals.append((cur_sign, run_start, lo))
            cur_sign, cur_deg = _saturn_sign_and_deg(hi, settings, actual_mode)
            run_start = hi
            d = hi

    intervals.append((cur_sign, run_start, end_date))
    return intervals


def evaluate_sade_sati_and_dhaiya(
    *,
    natal_moon_sign_index: int,
    birth_date: datetime.date,
    target_date: Optional[datetime.date] = None,
    natal_moon_house: int = 1,
    settings: CalcSettings = DEFAULT_SETTINGS,
) -> Dict[str, Any]:
    """
    Evaluate current Sade Sati / Shani Dhaiya status on *target_date* (default today)
    and compute the full Sade Sati timeline from *birth_date* to age 90.
    """
    eval_date = target_date or datetime.date.today()
    moon_idx = natal_moon_sign_index % 12

    transit = positions_on(
        eval_date,
        settings=settings,
        natal_moon_sign_index=moon_idx,
    )
    saturn = transit["planets"]["Saturn"]
    sat_sign_idx = int(saturn["sign_index"]) % 12
    h_from_moon = int(transit["house_from_natal_moon"]["Saturn"])

    sade_sati_phase = SADE_SATI_PHASES.get(h_from_moon)
    sade_sati_active = sade_sati_phase is not None
    dhaiya_active = h_from_moon in DHAIYA_HOUSES
    dhaiya_house: Optional[int] = h_from_moon if dhaiya_active else None

    if sade_sati_active:
        status = "present"
        active_type = "sade_sati"
    elif dhaiya_active:
        status = "present"
        active_type = "dhaiya"
    else:
        status = "not_present"
        active_type = "none"

    timeline_start = birth_date
    timeline_end = _add_90_years(birth_date)
    all_intervals = _compute_saturn_sign_intervals(timeline_start, timeline_end, settings)

    # Filter to Sade Sati signs (12th, 1st, 2nd from Moon)
    sade_sati_intervals: List[Dict[str, Any]] = []
    for sign_idx, s_date, e_date in all_intervals:
        rel_house = _whole_sign_house(sign_idx, moon_idx)
        phase = SADE_SATI_PHASES.get(rel_house)
        if phase is None:
            continue
        sade_sati_intervals.append(
            {
                "phase": phase,
                "house_from_moon": rel_house,
                "saturn_sign": SIGN_NAMES[sign_idx],
                "saturn_sign_index": sign_idx,
                "start_date": s_date,
                "end_date": e_date,
            }
        )

    # Group contiguous/retrograde-bridged intervals into cycles
    cycles: List[Dict[str, Any]] = []
    current_group: List[Dict[str, Any]] = []
    for item in sade_sati_intervals:
        if not current_group:
            current_group.append(item)
            continue
        prev_end: datetime.date = current_group[-1]["end_date"]
        gap_days = (item["start_date"] - prev_end).days
        if gap_days <= _CYCLE_GAP_DAYS:
            current_group.append(item)
        else:
            cycles.append(_finalize_cycle(len(cycles) + 1, current_group))
            current_group = [item]
    if current_group:
        cycles.append(_finalize_cycle(len(cycles) + 1, current_group))

    if sade_sati_active:
        saturn_note = f"House {h_from_moon} from natal Moon ({sade_sati_phase} phase)"
    elif dhaiya_active:
        saturn_note = f"House {h_from_moon} from natal Moon (Shani Dhaiya)"
    else:
        saturn_note = f"House {h_from_moon} from natal Moon"

    evidence = [
        {
            "planet": "Moon",
            "sign": SIGN_NAMES[moon_idx],
            "sign_index": moon_idx,
            "house": natal_moon_house,
            "role": "natal_moon",
            "note": "Natal Moon reference sign",
        },
        {
            "planet": "Saturn",
            "sign": saturn["sign"],
            "sign_index": sat_sign_idx,
            "house": h_from_moon,
            "role": "transit_saturn",
            "note": saturn_note,
        },
    ]

    return {
        "status": status,
        "active_type": active_type,
        "evaluation_date": eval_date.isoformat(),
        "natal_moon_sign": SIGN_NAMES[moon_idx],
        "natal_moon_sign_index": moon_idx,
        "natal_moon_house": natal_moon_house,
        "saturn_sign": saturn["sign"],
        "saturn_sign_index": sat_sign_idx,
        "saturn_deg_in_sign": round(float(saturn["deg_in_sign"]), 2),
        "saturn_retrograde": bool(saturn["retrograde"]),
        "saturn_house_from_moon": h_from_moon,
        "sade_sati_active": sade_sati_active,
        "sade_sati_phase": sade_sati_phase,
        "dhaiya_active": dhaiya_active,
        "dhaiya_house": dhaiya_house,
        "timeline_start_date": timeline_start.isoformat(),
        "timeline_end_date": timeline_end.isoformat(),
        "cycles": cycles,
        "evidence": evidence,
    }


def _finalize_cycle(cycle_number: int, items: List[Dict[str, Any]]) -> Dict[str, Any]:
    seen_signs: set[int] = set()
    phases: List[Dict[str, Any]] = []
    includes_reentry = False
    for item in items:
        s_idx = int(item["saturn_sign_index"])
        is_reentry = s_idx in seen_signs
        if is_reentry:
            includes_reentry = True
        seen_signs.add(s_idx)
        phases.append(
            {
                "phase": item["phase"],
                "house_from_moon": item["house_from_moon"],
                "saturn_sign": item["saturn_sign"],
                "saturn_sign_index": s_idx,
                "start_date": item["start_date"].isoformat(),
                "end_date": item["end_date"].isoformat(),
                "is_retrograde_reentry": is_reentry,
            }
        )
    return {
        "cycle_number": cycle_number,
        "start_date": items[0]["start_date"].isoformat(),
        "end_date": items[-1]["end_date"].isoformat(),
        "includes_retrograde_reentry": includes_reentry,
        "phases": phases,
    }


# ---------------------------------------------------------------------------
# Combined Chart Doshas Orchestrator
# ---------------------------------------------------------------------------

def _extract_birth_date(chart: Dict[str, Any], fallback: datetime.date) -> datetime.date:
    utc_time = chart.get("utc_time")
    if isinstance(utc_time, str) and len(utc_time) >= 10:
        try:
            return datetime.date.fromisoformat(utc_time[:10])
        except ValueError:
            pass
    inp = chart.get("input") or {}
    if isinstance(inp, dict) and isinstance(inp.get("date"), str):
        try:
            return datetime.date.fromisoformat(inp["date"])
        except ValueError:
            pass
    return fallback


def compute_doshas(
    chart: Dict[str, Any],
    *,
    target_date: Optional[datetime.date] = None,
    birth_date: Optional[datetime.date] = None,
    settings: CalcSettings = DEFAULT_SETTINGS,
) -> Dict[str, Any]:
    """Compute Mangal, Kaal Sarp, and Sade Sati + Shani Dhaiya for a chart."""
    eval_date = target_date or datetime.date.today()
    resolved_birth = birth_date or _extract_birth_date(chart, eval_date)

    asc = chart.get("ascendant") or {}
    planets = chart.get("planets") or {}
    moon = planets.get("Moon") or {}

    if "sign_index" not in asc and "longitude" not in asc:
        raise ValueError("Chart must contain Ascendant sign_index or longitude.")
    if "sign_index" not in moon and "longitude" not in moon:
        raise ValueError("Chart must contain Moon sign_index or longitude.")

    asc_idx = _body_sign_index(asc)
    moon_idx = _body_sign_index(moon)
    moon_house = _whole_sign_house(moon_idx, asc_idx)

    mangal = evaluate_mangal_dosha(chart)
    kaal_sarp = evaluate_kaal_sarp_dosha(chart)
    sade_sati = evaluate_sade_sati_and_dhaiya(
        natal_moon_sign_index=moon_idx,
        birth_date=resolved_birth,
        target_date=eval_date,
        natal_moon_house=moon_house,
        settings=settings,
    )

    return {
        "engine_version": ENGINE_VERSION,
        "chart_hash": compute_chart_hash(chart),
        "evaluation_date": eval_date.isoformat(),
        "method": "Parashari, Lahiri, whole-sign, mean node",
        "mangal": mangal,
        "kaal_sarp": kaal_sarp,
        "sade_sati": sade_sati,
    }
