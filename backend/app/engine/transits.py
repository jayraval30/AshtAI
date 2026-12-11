"""
Transit (Gochara) positions and deterministic transit factors.

Computes current sidereal positions of the 9 Vedic grahas, their whole-sign
houses from both natal Moon sign and natal Lagna, relations to natal planets,
and active dasha lords — pure math, zero LLM/DB.
"""
from __future__ import annotations

import datetime
from typing import Any, Dict, Optional, TypedDict

from app.engine.config import DEFAULT_SETTINGS, CalcSettings
from app.engine.factors import (
    ALL_GRAHAS,
    RETROGRADE_ELIGIBLE,
    SPECIAL_ASPECTS,
    compute_planet_dignity,
    is_planet_combust,
)
from app.engine.planets import PlanetData, compute_planets

__all__ = ["TransitPositions", "positions_on", "compute_transit_factors"]


class TransitPositions(TypedDict):
    """Output of :func:`positions_on`."""

    date: str
    planets: dict[str, PlanetData]
    house_from_natal_asc: dict[str, int]
    house_from_natal_moon: dict[str, int]
    ephemeris_mode: str


def positions_on(
    date: datetime.date,
    settings: CalcSettings = DEFAULT_SETTINGS,
    natal_asc_sign_index: int | None = None,
    natal_moon_sign_index: int | None = None,
) -> TransitPositions:
    """Compute current sidereal planet positions on *date* at 12:00 UTC."""
    utc = datetime.datetime(
        date.year, date.month, date.day, 12, 0, 0, tzinfo=datetime.timezone.utc
    )
    planets, ephe_mode, _ = compute_planets(utc, settings)

    house_from_natal_asc: dict[str, int] = {}
    house_from_natal_moon: dict[str, int] = {}
    for pname, pdata in planets.items():
        p_sign_idx = pdata["sign_index"]
        if natal_asc_sign_index is not None:
            house_from_natal_asc[pname] = (p_sign_idx - natal_asc_sign_index) % 12 + 1
        if natal_moon_sign_index is not None:
            house_from_natal_moon[pname] = (p_sign_idx - natal_moon_sign_index) % 12 + 1

    return TransitPositions(
        date=date.isoformat(),
        planets=planets,
        house_from_natal_asc=house_from_natal_asc,
        house_from_natal_moon=house_from_natal_moon,
        ephemeris_mode=ephe_mode,
    )


def _resolve_active_dasha(dasha_data: Dict[str, Any], key: str, list_key: str, target_iso: str) -> Optional[Dict[str, Any]]:
    for period in dasha_data.get(list_key, []) or []:
        if isinstance(period, dict) and period.get("start") and period.get("end"):
            if str(period["start"]) <= target_iso <= str(period["end"]):
                return period
    cur = dasha_data.get(key)
    return cur if isinstance(cur, dict) and cur.get("lord") else None


def compute_transit_factors(
    target_date: datetime.date,
    natal_chart_data: Dict[str, Any],
    settings: CalcSettings = DEFAULT_SETTINGS,
) -> Dict[str, Any]:
    """
    Computes deterministic Gochara transit factors for *target_date* against a natal ChartResult dict:
    - Each of the 9 transit planets with sign, dignity, combustion, real retrograde,
      house from natal Moon, and house from natal Lagna
    - Conjunctions and whole-sign aspects of transit planets onto natal planets
    - Active Mahadasha & Antardasha lords for *target_date*
    Returns compact factor dict keyed by stable factor IDs.
    """
    asc = natal_chart_data.get("ascendant") or {}
    natal_planets = natal_chart_data.get("planets") or {}
    natal_moon = natal_planets.get("Moon") or {}

    natal_asc_idx = int(asc.get("sign_index", 0)) % 12
    natal_moon_idx = int(natal_moon.get("sign_index", 0)) % 12

    transit = positions_on(
        target_date,
        settings=settings,
        natal_asc_sign_index=natal_asc_idx,
        natal_moon_sign_index=natal_moon_idx,
    )
    t_planets = transit["planets"]
    sun_lon = float(t_planets["Sun"]["longitude"])

    factors: Dict[str, Dict[str, Any]] = {}
    transit_summary: Dict[str, Dict[str, Any]] = {}

    def _add(fid: str, category: str, **kwargs: Any) -> None:
        factors[fid] = {"id": fid, "category": category, **kwargs}

    for pname in ALL_GRAHAS:
        tp = t_planets.get(pname)
        if not tp:
            continue
        real_retro = bool(tp["retrograde"]) if pname in RETROGRADE_ELIGIBLE else False
        dignity = compute_planet_dignity(pname, tp["sign"], tp["deg_in_sign"])
        combust = is_planet_combust(pname, tp["longitude"], sun_lon, retrograde=real_retro)
        h_moon = transit["house_from_natal_moon"][pname]
        h_lagna = transit["house_from_natal_asc"][pname]

        transit_summary[pname] = {
            "name": pname,
            "sign": tp["sign"],
            "sign_index": tp["sign_index"],
            "deg_in_sign": round(float(tp["deg_in_sign"]), 2),
            "nakshatra": tp["nakshatra"],
            "pada": tp["pada"],
            "house_from_moon": h_moon,
            "house_from_lagna": h_lagna,
            "dignity": dignity,
            "combust": combust,
            "retrograde": real_retro,
        }

        _add(
            f"transit_{pname.lower()}_moon_h{h_moon}_lagna_h{h_lagna}",
            "transit_planet",
            planet=pname,
            sign=tp["sign"],
            house_from_moon=h_moon,
            house_from_lagna=h_lagna,
            dignity=dignity,
            combust=combust,
            retrograde=real_retro,
        )

        # Relations to natal planets (conjunction in same sign + whole-sign aspect)
        offsets = SPECIAL_ASPECTS.get(pname, (7,))
        for nname, npdata in natal_planets.items():
            if not isinstance(npdata, dict):
                continue
            n_sign_idx = int(npdata.get("sign_index", 0)) % 12
            if tp["sign_index"] == n_sign_idx:
                _add(
                    f"transit_{pname.lower()}_conj_natal_{nname.lower()}",
                    "transit_relation",
                    transit_planet=pname,
                    natal_planet=nname,
                    relation="conjunct",
                    sign=tp["sign"],
                    house_from_moon=h_moon,
                    house_from_lagna=h_lagna,
                )
            else:
                rel_dist = ((n_sign_idx - tp["sign_index"]) % 12) + 1
                if rel_dist in offsets and nname in ("Sun", "Moon", "Jupiter", "Venus", "Saturn"):
                    _add(
                        f"transit_{pname.lower()}_aspect_natal_{nname.lower()}",
                        "transit_relation",
                        transit_planet=pname,
                        natal_planet=nname,
                        relation="aspects",
                        aspect_house=rel_dist,
                        natal_sign=npdata.get("sign", ""),
                    )

    # Current Mahadasha & Antardasha for target_date
    dasha_data = natal_chart_data.get("dasha") or {}
    target_iso = target_date.isoformat()
    maha = _resolve_active_dasha(dasha_data, "current_mahadasha", "mahadashas", target_iso)
    antar = _resolve_active_dasha(dasha_data, "current_antardasha", "antardashas", target_iso)
    dasha_ctx: Dict[str, Any] = {}
    if maha:
        mlord = str(maha["lord"])
        dasha_ctx["mahadasha"] = {
            "lord": mlord,
            "start": str(maha.get("start", "")),
            "end": str(maha.get("end", "")),
        }
        _add(
            f"daily_maha_{mlord.lower()}",
            "daily_dasha",
            level="mahadasha",
            **dasha_ctx["mahadasha"],
        )
    if antar:
        alord = str(antar["lord"])
        dasha_ctx["antardasha"] = {
            "lord": alord,
            "start": str(antar.get("start", "")),
            "end": str(antar.get("end", "")),
        }
        _add(
            f"daily_antar_{alord.lower()}",
            "daily_dasha",
            level="antardasha",
            **dasha_ctx["antardasha"],
        )

    return {
        "date": target_iso,
        "natal_asc_sign": asc.get("sign", "Aries"),
        "natal_moon_sign": natal_moon.get("sign", "Aries"),
        "transits": transit_summary,
        "dasha": dasha_ctx,
        "factors": factors,
        "factor_ids": sorted(factors.keys()),
    }
