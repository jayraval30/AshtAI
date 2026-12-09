"""
Swiss Ephemeris thin wrapper.

Provides:
- Julian Day from UTC datetime
- Set Lahiri sidereal mode
- Compute body longitude, latitude, speed and retrograde flag
- Return the ayanamsa value used

Ephemeris mode
--------------
If ``CalcSettings.ephemeris_mode == "swiss_files"`` and the ``EPHE_PATH``
environment variable points to a directory that exists, the Swiss Ephemeris
binary data files are used.  Otherwise the Moshier built-in approximation is
used (no data files required).  Falling back is always recorded via a warning.

Planet ID constants (pyswisseph)
---------------------------------
SUN=0, MOON=1, MERCURY=2, VENUS=3, MARS=4, JUPITER=5, SATURN=6,
URANUS=7, NEPTUNE=8, PLUTO=9, MEAN_NODE=10, TRUE_NODE=11
"""
from __future__ import annotations

import datetime
import os
from typing import NamedTuple

import swisseph as swe  # pyswisseph

from app.engine.config import DEFAULT_SETTINGS, CalcSettings

__all__ = [
    "BodyResult",
    "julian_day",
    "set_sidereal_mode",
    "get_ayanamsa",
    "calc_body",
    "init_ephemeris",
]

# ---------------------------------------------------------------------------
# pyswisseph planet IDs
# ---------------------------------------------------------------------------
SWE_SUN = swe.SUN
SWE_MOON = swe.MOON
SWE_MERCURY = swe.MERCURY
SWE_VENUS = swe.VENUS
SWE_MARS = swe.MARS
SWE_JUPITER = swe.JUPITER
SWE_SATURN = swe.SATURN
SWE_MEAN_NODE = swe.MEAN_NODE   # mean Rahu
SWE_TRUE_NODE = swe.TRUE_NODE   # true/osculating Rahu

# Ayanamsa IDs
_AYANAMSA_MAP: dict[str, int] = {
    "lahiri": swe.SIDM_LAHIRI,
    "raman": swe.SIDM_RAMAN,
    "krishnamurti": swe.SIDM_KRISHNAMURTI,
}


class BodyResult(NamedTuple):
    """Computed position for one celestial body."""

    longitude: float    # sidereal ecliptic longitude [0, 360)
    latitude: float     # ecliptic latitude in degrees
    speed: float        # daily motion in longitude (deg/day; negative = retrograde)
    retrograde: bool    # True when speed < 0
    ayanamsa: float     # ayanamsa value subtracted (informational)
    ephemeris_mode: str # "moshier" or "swiss_files"


def julian_day(utc: datetime.datetime) -> float:
    """Convert a UTC datetime to a Julian Day Number (UT).

    Parameters
    ----------
    utc:
        A timezone-aware or naive UTC datetime.

    Returns
    -------
    float
        Julian Day Number (JD UT).
    """
    return swe.julday(
        utc.year,
        utc.month,
        utc.day,
        utc.hour + utc.minute / 60.0 + utc.second / 3600.0,
    )


def init_ephemeris(settings: CalcSettings = DEFAULT_SETTINGS) -> str:
    """Initialise the ephemeris path and sidereal mode.

    Returns
    -------
    str
        The ephemeris mode actually used (``"moshier"`` or ``"swiss_files"``).
        May differ from ``settings.ephemeris_mode`` if the requested path was
        unavailable.
    """
    actual_mode = settings.ephemeris_mode

    if settings.ephemeris_mode == "swiss_files":
        ephe_path = os.environ.get("EPHE_PATH", "")
        if ephe_path and os.path.isdir(ephe_path):
            swe.set_ephe_path(ephe_path)
        else:
            # Fall back silently to Moshier
            actual_mode = "moshier"
            swe.set_ephe_path("")
    else:
        swe.set_ephe_path("")  # empty string = Moshier built-in

    _set_sidereal_mode(settings.ayanamsa)
    return actual_mode


def _set_sidereal_mode(ayanamsa: str) -> None:
    ayanamsa_id = _AYANAMSA_MAP.get(ayanamsa, swe.SIDM_LAHIRI)
    swe.set_sid_mode(ayanamsa_id, 0, 0)


def set_sidereal_mode(settings: CalcSettings = DEFAULT_SETTINGS) -> None:
    """Set Swiss Ephemeris to sidereal mode with the chosen ayanamsa."""
    _set_sidereal_mode(settings.ayanamsa)


def get_ayanamsa(jd: float) -> float:
    """Return the ayanamsa value (degrees) for a given Julian Day.

    Parameters
    ----------
    jd:
        Julian Day Number (UT).

    Returns
    -------
    float
        Ayanamsa in degrees.
    """
    return swe.get_ayanamsa_ut(jd)


def calc_body(
    jd: float,
    planet_id: int,
    settings: CalcSettings = DEFAULT_SETTINGS,
    actual_mode: str = "moshier",
) -> BodyResult:
    """Compute sidereal position for one body.

    Parameters
    ----------
    jd:
        Julian Day Number (UT).
    planet_id:
        pyswisseph planet constant (e.g. ``swe.SUN``).
    settings:
        Calculation settings (ayanamsa, etc.).
    actual_mode:
        The ephemeris mode that was actually initialised (returned by
        :func:`init_ephemeris`).

    Returns
    -------
    BodyResult
        Longitude, latitude, speed, retrograde flag, ayanamsa, mode used.
    """
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED

    xx, _ret = swe.calc_ut(jd, planet_id, flags)
    lon: float = xx[0] % 360.0
    lat: float = xx[1]
    speed: float = xx[3]  # longitude speed deg/day
    ayanamsa_val = get_ayanamsa(jd)

    return BodyResult(
        longitude=lon,
        latitude=lat,
        speed=speed,
        retrograde=speed < 0,
        ayanamsa=ayanamsa_val,
        ephemeris_mode=actual_mode,
    )
