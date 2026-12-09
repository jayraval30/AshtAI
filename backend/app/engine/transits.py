"""
Transit (Gochara) positions.

``positions_on(date)`` returns the current sidereal planet positions and,
when a natal ascendant sign is supplied, the house numbers counted from
that sign (Gochara houses).

No aspects are computed at this stage.
"""
from __future__ import annotations

import datetime
from typing import TypedDict

from app.engine.config import DEFAULT_SETTINGS, CalcSettings
from app.engine.planets import PlanetData, compute_planets

__all__ = ["TransitPositions", "positions_on"]


class TransitPositions(TypedDict):
    """Output of :func:`positions_on`."""

    date: str
    planets: dict[str, PlanetData]
    house_from_natal_asc: dict[str, int]  # planet → house counted from natal ascendant sign
    ephemeris_mode: str


def positions_on(
    date: datetime.date,
    settings: CalcSettings = DEFAULT_SETTINGS,
    natal_asc_sign_index: int | None = None,
) -> TransitPositions:
    """Compute current sidereal planet positions on *date* at 12:00 UTC.

    Parameters
    ----------
    date:
        The calendar date to compute transits for.
    settings:
        Calculation settings (ayanamsa etc.).
    natal_asc_sign_index:
        0-based index of the natal ascendant sign.  When supplied, each
        planet is assigned a Gochara house number (1 = natal ascendant sign).

    Returns
    -------
    TransitPositions
        Planet positions and optional house numbers from natal ascendant.
    """
    utc = datetime.datetime(date.year, date.month, date.day, 12, 0, 0,
                            tzinfo=datetime.timezone.utc)
    planets, ephe_mode, _ = compute_planets(utc, settings)

    house_from_natal_asc: dict[str, int] = {}
    if natal_asc_sign_index is not None:
        for pname, pdata in planets.items():
            p_sign_idx = pdata["sign_index"]
            house_num = (p_sign_idx - natal_asc_sign_index) % 12 + 1
            house_from_natal_asc[pname] = house_num

    return TransitPositions(
        date=date.isoformat(),
        planets=planets,
        house_from_natal_asc=house_from_natal_asc,
        ephemeris_mode=ephe_mode,
    )
