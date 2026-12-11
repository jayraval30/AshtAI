"""
Daily Panchang request and response Pydantic schemas.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Dict, Optional

from pydantic import BaseModel


class PanchangPeriodOut(BaseModel):
    start: str
    end: str


class PanchangRequest(BaseModel):
    date: date
    place_id: Optional[str] = None
    place: Optional[str] = None


class PanchangResponse(BaseModel):
    date: str
    place_id: str
    place: str
    lat: float
    lon: float
    timezone: str
    sunrise: str
    sunset: str
    vara: Dict[str, Any]
    tithi: Dict[str, Any]
    nakshatra: Dict[str, Any]
    yoga: Dict[str, Any]
    karana: Dict[str, Any]
    moon_sign: Dict[str, Any]
    rahu_kalam: PanchangPeriodOut
    gulika_kalam: PanchangPeriodOut
    yamaganda: PanchangPeriodOut
    abhijit_muhurta: PanchangPeriodOut
    cached: bool = False
