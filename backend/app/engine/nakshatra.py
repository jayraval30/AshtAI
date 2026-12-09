"""
Nakshatra (lunar mansion) calculations.

27 nakshatras of 13°20' (= 40/3 degrees) each, 4 padas of 3°20' each.
Data is loaded once from ``engine/data/nakshatras.json`` and ``signs.json``.
"""
from __future__ import annotations

import json
import pathlib
from typing import TypedDict

__all__ = ["NakshatraInfo", "get_nakshatra_info", "NAKSHATRAS", "SIGNS"]

_DATA_DIR = pathlib.Path(__file__).parent / "data"

# Load at module level (tiny files, pure read)
with (_DATA_DIR / "nakshatras.json").open(encoding="utf-8") as _f:
    NAKSHATRAS: list[dict] = json.load(_f)

with (_DATA_DIR / "signs.json").open(encoding="utf-8") as _f:
    SIGNS: list[dict] = json.load(_f)

# Degree spans
_NAKSHATRA_SPAN: float = 360.0 / 27  # 13.333...°
_PADA_SPAN: float = _NAKSHATRA_SPAN / 4  # 3.333...°


class NakshatraInfo(TypedDict):
    """Result of :func:`get_nakshatra_info`."""

    nakshatra_index: int        # 0-based (0 = Ashwini)
    nakshatra_number: int       # 1-based (1 = Ashwini)
    nakshatra: str              # English name
    nakshatra_sa: str           # Sanskrit transliteration
    nakshatra_gu: str           # Gujarati
    nakshatra_hi: str           # Hindi
    pada: int                   # 1-4
    lord: str                   # Vimshottari dasha lord
    deg_in_nakshatra: float     # degrees elapsed within this nakshatra [0, 13.333...)
    progress: float             # fraction elapsed within nakshatra [0, 1)


def get_nakshatra_info(longitude: float) -> NakshatraInfo:
    """Return nakshatra details for a sidereal ecliptic longitude.

    Parameters
    ----------
    longitude:
        Sidereal longitude in degrees, must be in ``[0, 360)``.

    Returns
    -------
    NakshatraInfo
        A typed dict with nakshatra name (in four scripts), pada, lord, and
        the degrees elapsed within the nakshatra.

    Examples
    --------
    >>> get_nakshatra_info(0.0)["nakshatra"]
    'Ashwini'
    >>> get_nakshatra_info(0.0)["pada"]
    1
    >>> get_nakshatra_info(359.99)["nakshatra"]
    'Revati'
    >>> get_nakshatra_info(359.99)["pada"]
    4
    """
    lon = longitude % 360.0  # guard against floating-point drift

    idx = int(lon / _NAKSHATRA_SPAN)
    # Clamp to 0-26 (edge case: lon exactly 360.0 after modulo)
    idx = min(idx, 26)

    nak = NAKSHATRAS[idx]
    deg_in_nak = lon - idx * _NAKSHATRA_SPAN
    pada = int(deg_in_nak / _PADA_SPAN) + 1
    pada = min(pada, 4)  # safety clamp

    return NakshatraInfo(
        nakshatra_index=idx,
        nakshatra_number=idx + 1,
        nakshatra=nak["name"],
        nakshatra_sa=nak["name_sa"],
        nakshatra_gu=nak["name_gu"],
        nakshatra_hi=nak["name_hi"],
        pada=pada,
        lord=nak["lord"],
        deg_in_nakshatra=deg_in_nak,
        progress=deg_in_nak / _NAKSHATRA_SPAN,
    )


def sign_from_longitude(longitude: float) -> dict:
    """Return the sign dict for a sidereal longitude.

    Parameters
    ----------
    longitude:
        Sidereal longitude in degrees ``[0, 360)``.

    Returns
    -------
    dict
        One entry from ``SIGNS`` with id, name, name_sa, name_gu, name_hi,
        lord, element, quality.
    """
    idx = int(longitude % 360.0 / 30.0)
    idx = min(idx, 11)
    return SIGNS[idx]
