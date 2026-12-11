"""
Pipeline Step 3: Chart Factor Selector & Evidence Grounding Builder.
Uses pure-math Parashari factors from app.engine.factors and builds a deterministic,
language-independent ReadingPointPlan once per (chart_snapshot, focus).
"""
from __future__ import annotations

import datetime
from typing import Any, Dict, List, Optional

from app.ai.pipeline.translate import SIGN_TO_LORD
from app.ai.schemas.reading import (
    ChartEvidence,
    DashaEvidence,
    LagnaEvidence,
    MoonNakshatraEvidence,
    PlanetEvidence,
    ReadingPointPlan,
    ReadingPointSpec,
)
from app.engine.factors import compute_parashari_factors

PLANET_ORDER = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")

FOCUS_CONFIG: Dict[str, Dict[str, Any]] = {
    "general": {
        "houses": [1, 4, 5, 7, 9, 10],
        "karakas": ["Sun", "Moon", "Jupiter"],
    },
    "career": {
        "houses": [10, 6, 2, 11, 1],
        "karakas": ["Sun", "Mercury", "Saturn", "Jupiter"],
    },
    "relationships": {
        "houses": [7, 5, 11, 4, 1],
        "karakas": ["Venus", "Jupiter", "Moon"],
    },
    "health_wellness": {
        "houses": [1, 6, 8, 4],
        "karakas": ["Sun", "Moon", "Mars", "Saturn"],
    },
}


def _resolve_active_dasha(
    dasha_data: Dict[str, Any],
    key: str,
    periods_key: str,
) -> Optional[DashaEvidence]:
    current = dasha_data.get(key)
    if isinstance(current, dict) and current.get("lord"):
        return DashaEvidence(
            lord=str(current["lord"]),
            start=str(current.get("start", "")),
            end=str(current.get("end", "")),
        )
    today_iso = datetime.date.today().isoformat()
    for period in dasha_data.get(periods_key, []) or []:
        if not isinstance(period, dict):
            continue
        start = str(period.get("start", ""))
        end = str(period.get("end", ""))
        if start and end and start <= today_iso <= end and period.get("lord"):
            return DashaEvidence(lord=str(period["lord"]), start=start, end=end)
    return None


def _keep_valid(candidates: List[str], valid_ids: Dict[str, Any]) -> List[str]:
    seen: set[str] = set()
    out: List[str] = []
    for fid in candidates:
        if fid in valid_ids and fid not in seen:
            seen.add(fid)
            out.append(fid)
    return out


def select_reading_plan(parashari: Dict[str, Any], focus: str = "general") -> ReadingPointPlan:
    """
    Deterministically selects the exact factor IDs and thematic points (strengths,
    challenges, suggestions) ONCE per (chart, focus), independent of output language.
    """
    factors = parashari.get("factors") or {}
    pdetails = parashari.get("planet_details") or {}
    hlords = parashari.get("house_lords") or {}
    yogas = parashari.get("yogas") or []
    dasha_analysis = parashari.get("dasha_analysis") or {}
    lagna_sign = str(parashari.get("lagna_sign", "Aries"))

    cfg = FOCUS_CONFIG.get(focus, FOCUS_CONFIG["general"])
    focus_houses = cfg["houses"]
    focus_karakas = cfg["karakas"]

    lagna_fid = f"lagna_{lagna_sign.lower()}"
    lord1_info = hlords.get(1) or {}
    lord1_fid = f"lord_1_in_{lord1_info.get('placed_house', 0)}"
    moon_info = pdetails.get("Moon") or {}
    moon_fid = f"planet_moon_h{moon_info.get('house', 0)}"
    sun_info = pdetails.get("Sun") or {}
    sun_fid = f"planet_sun_h{sun_info.get('house', 0)}"

    # Summary & Personality factors
    yoga_fids = [str(y["id"]) for y in yogas if y.get("id") in factors]
    summary_factors = _keep_valid(
        [lagna_fid, lord1_fid, moon_fid, *yoga_fids[:1]],
        factors,
    )

    lord1_name = str(lord1_info.get("lord", ""))
    lord1_dig = (pdetails.get(lord1_name) or {}).get("dignity", "")
    lord1_dig_fid = f"dignity_{lord1_dig}_{lord1_name.lower()}" if lord1_name else ""
    personality_factors = _keep_valid(
        [lagna_fid, lord1_fid, lord1_dig_fid, sun_fid, moon_fid],
        factors,
    )

    # Current period factors (MUST include dasha lord lordships + placements + relation)
    cp_candidates: List[str] = []
    for level_key, prefix in (("mahadasha", "dasha_maha"), ("antardasha", "dasha_antar")):
        dinfo = dasha_analysis.get(level_key)
        if not isinstance(dinfo, dict):
            continue
        dlord = str(dinfo.get("lord", ""))
        dh = int(dinfo.get("house_placed", 0))
        cp_candidates.append(f"{prefix}_{dlord.lower()}_h{dh}")
        for owned_h in dinfo.get("houses_owned", []):
            cp_candidates.append(f"lord_{owned_h}_in_{dh}")
        dig = str(dinfo.get("dignity", ""))
        if dig:
            cp_candidates.append(f"dignity_{dig}_{dlord.lower()}")
        if dinfo.get("combust"):
            cp_candidates.append(f"combust_{dlord.lower()}")
        if dinfo.get("retrograde"):
            cp_candidates.append(f"retro_{dlord.lower()}")

    for fid, fdata in factors.items():
        if fdata.get("category") == "dasha_relation":
            cp_candidates.append(fid)

    current_period_factors = _keep_valid(cp_candidates, factors) or _keep_valid([moon_fid, lagna_fid], factors)

    # Deterministic Strengths (2-3 points)
    strength_points: List[ReadingPointSpec] = []
    if yoga_fids:
        strength_points.append(
            ReadingPointSpec(
                point_id=f"strength_yoga_{yoga_fids[0]}",
                theme=f"Supportive combination indicated by {factors[yoga_fids[0]].get('yoga_name', yoga_fids[0])}",
                factor_ids=[yoga_fids[0]],
            )
        )

    # Strong dignity planets prioritized by focus karakas
    strong_dignities = ("exalted", "moolatrikona", "own", "friendly")
    ordered_planets = [*focus_karakas, *[p for p in PLANET_ORDER if p not in focus_karakas]]
    for pname in ordered_planets:
        if len(strength_points) >= 3:
            break
        pi = pdetails.get(pname)
        if not pi or pi.get("combust"):
            continue
        dig = pi.get("dignity")
        if dig in strong_dignities:
            p_fid = f"planet_{pname.lower()}_h{pi['house']}"
            d_fid = f"dignity_{dig}_{pname.lower()}"
            fids = _keep_valid([p_fid, d_fid], factors)
            if fids:
                strength_points.append(
                    ReadingPointSpec(
                        point_id=f"strength_{pname.lower()}_{dig}",
                        theme=f"{pname} in {pi['sign']} ({dig}) in house {pi['house']} for {focus}",
                        factor_ids=fids,
                    )
                )

    # Focus house lord strength fallback so we always have at least 2 strengths
    for fh in focus_houses:
        if len(strength_points) >= 2:
            break
        hl = hlords.get(fh)
        if not hl:
            continue
        fid = f"lord_{fh}_in_{hl['placed_house']}"
        if fid in factors and not any(fid in sp.factor_ids for sp in strength_points):
            strength_points.append(
                ReadingPointSpec(
                    point_id=f"strength_lord_{fh}",
                    theme=f"House {fh} lord {hl['lord']} placed in house {hl['placed_house']}",
                    factor_ids=[fid],
                )
            )

    # Deterministic Challenges (2 points)
    challenge_points: List[ReadingPointSpec] = []
    for pname in ordered_planets:
        if len(challenge_points) >= 2:
            break
        pi = pdetails.get(pname)
        if not pi:
            continue
        if pi.get("combust"):
            fids = _keep_valid(
                [f"combust_{pname.lower()}", f"planet_{pname.lower()}_h{pi['house']}"],
                factors,
            )
            if fids:
                challenge_points.append(
                    ReadingPointSpec(
                        point_id=f"challenge_combust_{pname.lower()}",
                        theme=f"{pname} combustion in house {pi['house']} requiring mindful expression",
                        factor_ids=fids,
                    )
                )
                continue
        if pi.get("dignity") in ("debilitated", "enemy"):
            fids = _keep_valid(
                [f"dignity_{pi['dignity']}_{pname.lower()}", f"planet_{pname.lower()}_h{pi['house']}"],
                factors,
            )
            if fids:
                challenge_points.append(
                    ReadingPointSpec(
                        point_id=f"challenge_dignity_{pname.lower()}",
                        theme=f"{pname} in {pi['dignity']} sign ({pi['sign']}) in house {pi['house']}",
                        factor_ids=fids,
                    )
                )
                continue

    # Dusthana or retrograde real planet challenges
    if len(challenge_points) < 2:
        for h_num in (1, focus_houses[0], 6, 8, 12):
            if len(challenge_points) >= 2:
                break
            hl = hlords.get(h_num)
            if hl and hl.get("placed_house") in (6, 8, 12):
                fid = f"lord_{h_num}_in_{hl['placed_house']}"
                if fid in factors and not any(fid in cp.factor_ids for cp in challenge_points):
                    challenge_points.append(
                        ReadingPointSpec(
                            point_id=f"challenge_dusthana_lord_{h_num}",
                            theme=f"House {h_num} lord {hl['lord']} in house {hl['placed_house']} asking for patience",
                            factor_ids=[fid],
                        )
                    )

    for pname in ("Saturn", "Mars", "Mercury", "Jupiter", "Venus"):
        if len(challenge_points) >= 2:
            break
        rfid = f"retro_{pname.lower()}"
        if rfid in factors and not any(rfid in cp.factor_ids for cp in challenge_points):
            challenge_points.append(
                ReadingPointSpec(
                    point_id=f"challenge_retro_{pname.lower()}",
                    theme=f"{pname} retrograde inviting inward review and steady pacing",
                    factor_ids=[rfid],
                )
            )

    if len(challenge_points) < 2:
        for fid in current_period_factors:
            if len(challenge_points) >= 2:
                break
            if not any(fid in cp.factor_ids for cp in challenge_points):
                challenge_points.append(
                    ReadingPointSpec(
                        point_id=f"challenge_focus_{fid}",
                        theme=f"Balancing responsibilities linked to {fid}",
                        factor_ids=[fid],
                    )
                )

    # Deterministic Suggestions (2 points tied to selected challenge/strength/dasha factors)
    suggestion_points: List[ReadingPointSpec] = []
    if challenge_points:
        suggestion_points.append(
            ReadingPointSpec(
                point_id="suggestion_balance_primary",
                theme="Constructive routine and reflective pacing for primary challenge factors",
                factor_ids=list(challenge_points[0].factor_ids),
            )
        )
    s2_fids = _keep_valid(
        [*current_period_factors[:2], *(strength_points[0].factor_ids if strength_points else [])],
        factors,
    )[:2]
    if s2_fids:
        suggestion_points.append(
            ReadingPointSpec(
                point_id="suggestion_align_period",
                theme=f"Aligning steady daily habits with {focus} priorities and current dasha",
                factor_ids=s2_fids,
            )
        )

    return ReadingPointPlan(
        summary_factors=summary_factors,
        personality_factors=personality_factors,
        current_period_factors=current_period_factors,
        strength_points=strength_points[:3],
        challenge_points=challenge_points[:2],
        suggestion_points=suggestion_points[:2],
    )


def build_chart_evidence(
    chart_snapshot: Dict[str, Any],
    focus: str = "general",
) -> ChartEvidence:
    """
    Extracts a strictly grounded ChartEvidence object solely from stored chart_snapshot data
    enriched with deterministic Parashari factors and a language-neutral reading plan.
    """
    parashari = compute_parashari_factors(chart_snapshot)
    pdetails = parashari["planet_details"]
    reading_plan = select_reading_plan(parashari, focus=focus)

    asc = chart_snapshot.get("ascendant") or {}
    lagna = LagnaEvidence(
        sign=str(asc.get("sign", "Aries")),
        sign_index=int(asc.get("sign_index", 0)),
        house=1,
        nakshatra=str(asc.get("nakshatra", "")),
        nakshatra_gu=str(asc.get("nakshatra_gu", "")),
        nakshatra_hi=str(asc.get("nakshatra_hi", "")),
        pada=int(asc.get("pada", 1)),
        reliability=str(asc.get("reliability", "high")),
    )

    raw_planets = chart_snapshot.get("planets") or {}
    planets: Dict[str, PlanetEvidence] = {}
    for pname in PLANET_ORDER:
        pdata = raw_planets.get(pname)
        if not isinstance(pdata, dict):
            continue
        pd_extra = pdetails.get(pname) or {}
        planets[pname] = PlanetEvidence(
            name=str(pdata.get("name", pname)),
            sign=str(pdata.get("sign", "")),
            sign_index=int(pdata.get("sign_index", 0)),
            house=int(pd_extra.get("house") or pdata.get("house", 0)),
            nakshatra=str(pdata.get("nakshatra", "")),
            nakshatra_gu=str(pdata.get("nakshatra_gu", "")),
            nakshatra_hi=str(pdata.get("nakshatra_hi", "")),
            pada=int(pdata.get("pada", 1)),
            retrograde=bool(pd_extra.get("retrograde", False)),
            dignity=str(pd_extra.get("dignity") or pdata.get("dignity") or "neutral"),
            combust=bool(pd_extra.get("combust") if "combust" in pd_extra else pdata.get("combust", False)),
        )

    houses: Dict[int, str] = {}
    for h_entry in chart_snapshot.get("houses") or []:
        if isinstance(h_entry, dict) and h_entry.get("house") and h_entry.get("sign"):
            houses[int(h_entry["house"])] = str(h_entry["sign"])
    if not houses:
        for h_num, hl in (parashari.get("house_lords") or {}).items():
            houses[int(h_num)] = str(hl.get("sign", ""))

    dasha_data = chart_snapshot.get("dasha") or {}
    moon_planet = planets.get("Moon")
    moon_nak = MoonNakshatraEvidence(
        nakshatra=str(
            dasha_data.get("moon_nakshatra")
            or (moon_planet.nakshatra if moon_planet else "")
        ),
        nakshatra_gu=moon_planet.nakshatra_gu if moon_planet else "",
        nakshatra_hi=moon_planet.nakshatra_hi if moon_planet else "",
        lord=str(dasha_data.get("moon_nakshatra_lord", "")),
        pada=moon_planet.pada if moon_planet else 1,
    )

    current_maha = _resolve_active_dasha(dasha_data, "current_mahadasha", "mahadashas")
    current_antar = _resolve_active_dasha(dasha_data, "current_antardasha", "antardashas")

    input_meta = chart_snapshot.get("input") or {}
    birth_time_accuracy = str(input_meta.get("birth_time_accuracy", "exact"))
    reliability_notes = [str(w) for w in (chart_snapshot.get("warnings") or []) if w]

    focus_factors = _extract_focus_factors(
        focus=focus,
        lagna=lagna,
        planets=planets,
        houses=houses,
        current_maha=current_maha,
        current_antar=current_antar,
    )

    return ChartEvidence(
        lagna=lagna,
        planets=planets,
        houses=houses,
        moon_nakshatra=moon_nak,
        current_mahadasha=current_maha,
        current_antardasha=current_antar,
        birth_time_accuracy=birth_time_accuracy,
        reliability_notes=reliability_notes,
        focus_factors=focus_factors,
        parashari_factors=parashari["factors"],
        factor_ids=sorted(parashari["factors"].keys()),
        dasha_analysis=parashari["dasha_analysis"],
        yogas=parashari["yogas"],
        reading_plan=reading_plan,
    )


def _extract_focus_factors(
    focus: str,
    lagna: LagnaEvidence,
    planets: Dict[str, PlanetEvidence],
    houses: Dict[int, str],
    current_maha: Optional[DashaEvidence],
    current_antar: Optional[DashaEvidence],
) -> List[Dict[str, Any]]:
    cfg = FOCUS_CONFIG.get(focus, FOCUS_CONFIG["general"])
    factors: List[Dict[str, Any]] = [
        {
            "type": "lagna",
            "sign": lagna.sign,
            "house": 1,
            "lord": SIGN_TO_LORD.get(lagna.sign, ""),
        }
    ]

    for house_num in cfg["houses"]:
        sign = houses.get(house_num)
        if not sign:
            continue
        lord = SIGN_TO_LORD.get(sign, "")
        occupants = [p.name for p in planets.values() if p.house == house_num]
        lord_planet = planets.get(lord)
        factors.append(
            {
                "type": "house",
                "house": house_num,
                "sign": sign,
                "lord": lord,
                "lord_sign": lord_planet.sign if lord_planet else None,
                "lord_house": lord_planet.house if lord_planet else None,
                "occupants": occupants,
            }
        )

    for karaka in cfg["karakas"]:
        p = planets.get(karaka)
        if p:
            factors.append(
                {
                    "type": "karaka",
                    "planet": p.name,
                    "sign": p.sign,
                    "house": p.house,
                    "dignity": p.dignity,
                    "combust": p.combust,
                    "retrograde": p.retrograde,
                }
            )

    if current_maha:
        maha_p = planets.get(current_maha.lord)
        factors.append(
            {
                "type": "mahadasha",
                "lord": current_maha.lord,
                "start": current_maha.start,
                "end": current_maha.end,
                "natal_sign": maha_p.sign if maha_p else None,
                "natal_house": maha_p.house if maha_p else None,
            }
        )
    if current_antar:
        antar_p = planets.get(current_antar.lord)
        factors.append(
            {
                "type": "antardasha",
                "lord": current_antar.lord,
                "start": current_antar.start,
                "end": current_antar.end,
                "natal_sign": antar_p.sign if antar_p else None,
                "natal_house": antar_p.house if antar_p else None,
            }
        )
    return factors


def select_chart_factors(topic: str, chart_snapshot: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Filters and compiles pertinent astrological factors for the evaluated topic.
    """
    evidence = build_chart_evidence(chart_snapshot, focus=topic)
    return evidence.focus_factors
