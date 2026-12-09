"""
Vedic planet (graha) position calculations.

Computes the 9 classical Vedic grahas:
  Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu

For each planet the result includes:
- sidereal longitude [0, 360)
- sign index (0-11) and sign name
- degrees within sign [0, 30)
- nakshatra, pada, nakshatra lord
- retrograde flag and daily speed
- Rahu/Ketu are always shown retrograde per convention

Combustion and dignity (exaltation etc.) are left for a future task.
"""
from __future__ import annotations

import datetime
from typing import TypedDict

from app.engine.config import DEFAULT_SETTINGS, CalcSettings
from app.engine.ephemeris import (
    SWE_JUPITER,
    SWE_MARS,
    SWE_MEAN_NODE,
    SWE_MERCURY,
    SWE_MOON,
    SWE_SATURN,
    SWE_SUN,
    SWE_TRUE_NODE,
    SWE_VENUS,
    BodyResult,
    calc_body,
    init_ephemeris,
    julian_day,
)
from app.engine.nakshatra import NakshatraInfo, get_nakshatra_info, sign_from_longitude

__all__ = ["PlanetData", "compute_planets"]


class PlanetData(TypedDict):
    """Position data for a single graha."""

    name: str
    longitude: float        # sidereal ecliptic longitude [0, 360)
    sign_index: int         # 0-based (0 = Aries)
    sign: str               # English sign name
    sign_sa: str            # Sanskrit name
    deg_in_sign: float      # degrees within sign [0, 30)
    nakshatra: str
    nakshatra_sa: str
    nakshatra_gu: str
    nakshatra_hi: str
    pada: int               # 1-4
    nakshatra_lord: str     # Vimshottari lord
    retrograde: bool
    speed: float            # deg/day (negative if retrograde)


def compute_planets(
    utc: datetime.datetime,
    settings: CalcSettings = DEFAULT_SETTINGS,
) -> tuple[dict[str, PlanetData], str, float]:
    """Compute sidereal positions for all 9 Vedic grahas.

    Parameters
    ----------
    utc:
        Birth moment in UTC (timezone-aware or naive).
    settings:
        Calculation settings (ayanamsa, node_type, etc.).

    Returns
    -------
    tuple[dict[str, PlanetData], str, float]
        - Dict keyed by planet name with full position data.
        - Ephemeris mode actually used (``"moshier"`` or ``"swiss_files"``).
        - Ayanamsa value in degrees.
    """
    jd = julian_day(utc)
    actual_mode = init_ephemeris(settings)

    # Rahu: mean or true node per settings
    rahu_id = SWE_MEAN_NODE if settings.node_type == "mean" else SWE_TRUE_NODE

    _BODY_MAP: list[tuple[str, int]] = [
        ("Sun", SWE_SUN),
        ("Moon", SWE_MOON),
        ("Mars", SWE_MARS),
        ("Mercury", SWE_MERCURY),
        ("Jupiter", SWE_JUPITER),
        ("Venus", SWE_VENUS),
        ("Saturn", SWE_SATURN),
        ("Rahu", rahu_id),
    ]

    result: dict[str, PlanetData] = {}
    ayanamsa_val: float = 0.0

    for name, pid in _BODY_MAP:
        br: BodyResult = calc_body(jd, pid, settings, actual_mode)
        ayanamsa_val = br.ayanamsa

        lon = br.longitude
        sign_idx = int(lon / 30.0) % 12
        sign_info = sign_from_longitude(lon)
        nak_info: NakshatraInfo = get_nakshatra_info(lon)
        deg_in_sign = lon - sign_idx * 30.0

        # Rahu and Ketu are always shown retrograde
        retrograde = True if name in ("Rahu", "Ketu") else br.retrograde

        result[name] = PlanetData(
            name=name,
            longitude=lon,
            sign_index=sign_idx,
            sign=sign_info["name"],
            sign_sa=sign_info["name_sa"],
            deg_in_sign=deg_in_sign,
            nakshatra=nak_info["nakshatra"],
            nakshatra_sa=nak_info["nakshatra_sa"],
            nakshatra_gu=nak_info["nakshatra_gu"],
            nakshatra_hi=nak_info["nakshatra_hi"],
            pada=nak_info["pada"],
            nakshatra_lord=nak_info["lord"],
            retrograde=retrograde,
            speed=br.speed,
        )

    # Ketu = Rahu + 180 (mod 360)
    rahu_lon = result["Rahu"]["longitude"]
    ketu_lon = (rahu_lon + 180.0) % 360.0
    ketu_sign_idx = int(ketu_lon / 30.0) % 12
    ketu_sign = sign_from_longitude(ketu_lon)
    ketu_nak: NakshatraInfo = get_nakshatra_info(ketu_lon)
    ketu_deg_in_sign = ketu_lon - ketu_sign_idx * 30.0

    result["Ketu"] = PlanetData(
        name="Ketu",
        longitude=ketu_lon,
        sign_index=ketu_sign_idx,
        sign=ketu_sign["name"],
        sign_sa=ketu_sign["name_sa"],
        deg_in_sign=ketu_deg_in_sign,
        nakshatra=ketu_nak["nakshatra"],
        nakshatra_sa=ketu_nak["nakshatra_sa"],
        nakshatra_gu=ketu_nak["nakshatra_gu"],
        nakshatra_hi=ketu_nak["nakshatra_hi"],
        pada=ketu_nak["pada"],
        nakshatra_lord=ketu_nak["lord"],
        retrograde=True,
        speed=result["Rahu"]["speed"],  # same magnitude, shown retrograde
    )

    return result, actual_mode, ayanamsa_val
