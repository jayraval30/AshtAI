"""
Ascendant and whole-sign house calculations.

Whole-sign house system
-----------------------
House 1 is the zodiac sign that contains the ascendant.
House N is the Nth sign counting from House 1 in direct order.
Each house spans the entire 30° of its sign.

Polar latitude guard
--------------------
Latitudes above |66°| raise a ``ValueError`` because the house cusps are
undefined near the poles (the ecliptic may never cross the horizon).
"""
from __future__ import annotations

import datetime
from typing import TypedDict

import swisseph as swe

from app.engine.config import DEFAULT_SETTINGS, CalcSettings
from app.engine.ephemeris import init_ephemeris, julian_day
from app.engine.nakshatra import NakshatraInfo, get_nakshatra_info, sign_from_longitude

__all__ = ["AscendantData", "HouseResult", "compute_houses"]

_POLAR_LATITUDE_LIMIT = 66.0


class AscendantData(TypedDict):
    """Ascendant (Lagna) position details."""

    longitude: float    # sidereal ecliptic longitude [0, 360)
    sign_index: int     # 0-based
    sign: str
    sign_sa: str
    deg_in_sign: float
    nakshatra: str
    nakshatra_sa: str
    nakshatra_gu: str
    nakshatra_hi: str
    pada: int
    nakshatra_lord: str


class HouseResult(TypedDict):
    """Result of house calculation."""

    ascendant: AscendantData
    house_to_sign: dict[int, str]   # house number (1-12) → sign name
    house_to_sign_index: dict[int, int]  # house number (1-12) → 0-based sign index
    planet_houses: dict[str, int]   # planet name → house number (filled externally)


def compute_houses(
    utc: datetime.datetime,
    lat: float,
    lon: float,
    settings: CalcSettings = DEFAULT_SETTINGS,
    planet_longitudes: dict[str, float] | None = None,
) -> HouseResult:
    """Compute ascendant and whole-sign house map.

    Parameters
    ----------
    utc:
        Birth moment in UTC.
    lat:
        Geographic latitude in decimal degrees (-90 to +90).
    lon:
        Geographic longitude in decimal degrees (-180 to +180).
    settings:
        Calculation settings.
    planet_longitudes:
        Optional dict of ``{planet_name: sidereal_longitude}`` used to
        assign each planet to a house number.  Pass the output of
        :func:`~app.engine.planets.compute_planets`.

    Returns
    -------
    HouseResult
        Ascendant data, house-to-sign map, and planet-to-house mapping.

    Raises
    ------
    ValueError
        If latitude is beyond ±66° (polar region where houses are undefined).
    """
    if abs(lat) > _POLAR_LATITUDE_LIMIT:
        raise ValueError(
            f"Latitude {lat:.2f}° is above the polar limit of ±{_POLAR_LATITUDE_LIMIT}°. "
            "Ascendant and whole-sign houses are undefined near the poles."
        )

    jd = julian_day(utc)
    actual_mode = init_ephemeris(settings)  # noqa: F841 — side-effect needed

    # Use the 'W' house system code for Whole Sign in pyswisseph
    # swe.houses_ex returns (cusps, ascmc)
    # cusps[0] is placeholder, cusps[1..12] are house cusps
    # ascmc[0] is Ascendant (tropical)
    cusps, ascmc = swe.houses_ex(jd, lat, lon, b"W", swe.FLG_SIDEREAL)

    asc_sidereal = ascmc[0] % 360.0

    asc_sign_idx = int(asc_sidereal / 30.0) % 12
    asc_sign = sign_from_longitude(asc_sidereal)
    asc_deg_in_sign = asc_sidereal - asc_sign_idx * 30.0
    asc_nak: NakshatraInfo = get_nakshatra_info(asc_sidereal)

    ascendant: AscendantData = AscendantData(
        longitude=asc_sidereal,
        sign_index=asc_sign_idx,
        sign=asc_sign["name"],
        sign_sa=asc_sign["name_sa"],
        deg_in_sign=asc_deg_in_sign,
        nakshatra=asc_nak["nakshatra"],
        nakshatra_sa=asc_nak["nakshatra_sa"],
        nakshatra_gu=asc_nak["nakshatra_gu"],
        nakshatra_hi=asc_nak["nakshatra_hi"],
        pada=asc_nak["pada"],
        nakshatra_lord=asc_nak["lord"],
    )

    # Whole-sign houses: house 1 = ascendant sign, house 2 = next sign, …
    from app.engine.nakshatra import SIGNS  # local import to avoid circularity

    house_to_sign: dict[int, str] = {}
    house_to_sign_index: dict[int, int] = {}
    for h in range(1, 13):
        sign_idx = (asc_sign_idx + h - 1) % 12
        house_to_sign[h] = SIGNS[sign_idx]["name"]
        house_to_sign_index[h] = sign_idx

    # Assign planets to houses
    planet_houses: dict[str, int] = {}
    if planet_longitudes:
        # Build reverse map: sign_index → house_number
        sign_to_house = {v: k for k, v in house_to_sign_index.items()}
        for pname, plon in planet_longitudes.items():
            p_sign_idx = int(plon % 360.0 / 30.0) % 12
            planet_houses[pname] = sign_to_house.get(p_sign_idx, 0)

    return HouseResult(
        ascendant=ascendant,
        house_to_sign=house_to_sign,
        house_to_sign_index=house_to_sign_index,
        planet_houses=planet_houses,
    )
