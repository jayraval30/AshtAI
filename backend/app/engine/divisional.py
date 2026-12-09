"""
Divisional chart (Varga) calculations.

Implemented
-----------
D1 (Rashi)    — same as the natal sidereal longitude.
D9 (Navamsa)  — 9th harmonic division; each sign split into 9 parts of 3°20'.

Formula for Navamsa sign
~~~~~~~~~~~~~~~~~~~~~~~~
1. Find which of the 12 signs the planet is in (sign_index 0-11).
2. Find the degree within that sign (0 to 30).
3. Find which 1/9th segment of the sign it is in:
       segment = int(deg_in_sign / (30/9))   → 0-8
4. Starting sign depends on the *quality* of the natal sign:
       Movable  (Aries, Cancer, Libra, Capricorn):      start = Aries  (index 0)
       Fixed    (Taurus, Leo, Scorpio, Aquarius):        start = Capricorn (index 9)
       Dual     (Gemini, Virgo, Sagittarius, Pisces):    start = Cancer (index 3)
5. D9 sign index = (start + segment) % 12

D10 (Dashamsha) — TODO (planned).
"""
from __future__ import annotations

from typing import TypedDict

from app.engine.nakshatra import SIGNS, get_nakshatra_info

__all__ = ["DivisionalData", "compute_divisional"]

# Navamsa starting signs by natal sign quality
_D9_START: dict[str, int] = {
    "Movable": 0,   # Aries
    "Fixed": 9,     # Capricorn
    "Dual": 3,      # Cancer
}

_NAVAMSA_SPAN = 30.0 / 9  # 3.333...° per navamsa segment


class BodyDivisional(TypedDict):
    """Divisional position for one body."""

    d1_longitude: float
    d1_sign: str
    d1_sign_sa: str
    d1_deg_in_sign: float
    d1_nakshatra: str
    d1_pada: int
    d9_sign_index: int
    d9_sign: str
    d9_sign_sa: str


class DivisionalData(TypedDict):
    """Output of :func:`compute_divisional`."""

    D1: dict[str, BodyDivisional]
    D9: dict[str, BodyDivisional]
    # D10: TODO


def compute_divisional(
    planet_longitudes: dict[str, float],
    ascendant_longitude: float,
) -> DivisionalData:
    """Compute D1 and D9 for all planets and the ascendant.

    Parameters
    ----------
    planet_longitudes:
        Dict of ``{body_name: sidereal_longitude}``.  Include
        ``"Ascendant"`` if desired.
    ascendant_longitude:
        Sidereal ascendant longitude for completeness; also included in output.

    Returns
    -------
    DivisionalData
        Typed dict with ``D1`` and ``D9`` sub-dicts keyed by body name.
    """
    all_bodies = dict(planet_longitudes)
    all_bodies["Ascendant"] = ascendant_longitude

    d1_out: dict[str, BodyDivisional] = {}
    d9_out: dict[str, BodyDivisional] = {}

    for name, lon in all_bodies.items():
        lon = lon % 360.0
        sign_idx = int(lon / 30.0) % 12
        sign_info = SIGNS[sign_idx]
        deg_in_sign = lon - sign_idx * 30.0
        nak_info = get_nakshatra_info(lon)

        d1_entry: BodyDivisional = BodyDivisional(
            d1_longitude=lon,
            d1_sign=sign_info["name"],
            d1_sign_sa=sign_info["name_sa"],
            d1_deg_in_sign=deg_in_sign,
            d1_nakshatra=nak_info["nakshatra"],
            d1_pada=nak_info["pada"],
            d9_sign_index=0,  # placeholder, filled below
            d9_sign="",
            d9_sign_sa="",
        )
        d1_out[name] = d1_entry

        # D9 calculation
        quality = sign_info["quality"]
        start = _D9_START[quality]
        segment = int(deg_in_sign / _NAVAMSA_SPAN)
        segment = min(segment, 8)  # clamp (edge: deg_in_sign exactly 30)
        d9_sign_idx = (start + segment) % 12
        d9_sign_info = SIGNS[d9_sign_idx]

        d9_entry: BodyDivisional = BodyDivisional(
            d1_longitude=lon,
            d1_sign=sign_info["name"],
            d1_sign_sa=sign_info["name_sa"],
            d1_deg_in_sign=deg_in_sign,
            d1_nakshatra=nak_info["nakshatra"],
            d1_pada=nak_info["pada"],
            d9_sign_index=d9_sign_idx,
            d9_sign=d9_sign_info["name"],
            d9_sign_sa=d9_sign_info["name_sa"],
        )
        # Also update d1_out with d9 fields
        d1_out[name]["d9_sign_index"] = d9_sign_idx
        d1_out[name]["d9_sign"] = d9_sign_info["name"]
        d1_out[name]["d9_sign_sa"] = d9_sign_info["name_sa"]

        d9_out[name] = d9_entry

    return DivisionalData(D1=d1_out, D9=d9_out)
