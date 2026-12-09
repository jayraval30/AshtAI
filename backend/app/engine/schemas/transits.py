"""
Pydantic v2 schemas for transit (Gochara) calculation.
"""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class TransitRequest(BaseModel):
    """Request for transit positions on a date."""

    transit_date: str   # YYYY-MM-DD
    lat: float
    lon: float
    tz: str = "Asia/Kolkata"
    natal_asc_sign_index: Optional[int] = None


class TransitPlanetOut(BaseModel):
    """Transit position for one planet."""

    name: str
    longitude: float
    sign: str
    deg_in_sign: float
    nakshatra: str
    pada: int
    retrograde: bool
    house_from_natal_asc: Optional[int] = None


class TransitResponse(BaseModel):
    """Response for transit calculation."""

    transit_date: str
    ephemeris_mode: str
    planets: list[TransitPlanetOut]
