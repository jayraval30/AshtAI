"""
Daily Panchang request and response Pydantic schemas.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class PanchangPeriodOut(BaseModel):
    start: str
    end: str


class PadaChangeOut(BaseModel):
    body: str
    time: str
    from_nakshatra: str
    from_nakshatra_gu: str
    from_nakshatra_hi: str
    from_pada: int
    to_nakshatra: str
    to_nakshatra_gu: str
    to_nakshatra_hi: str
    to_pada: int


class PanchangPadaChangesOut(BaseModel):
    moon: List[PadaChangeOut] = Field(default_factory=list)
    sun: List[PadaChangeOut] = Field(default_factory=list)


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
    moonrise: Optional[str] = None
    moonset: Optional[str] = None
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
    brahma_muhurta: PanchangPeriodOut
    vijaya_muhurta: PanchangPeriodOut
    godhuli_muhurta: PanchangPeriodOut
    nishita_muhurta: PanchangPeriodOut
    dur_muhurtam: List[PanchangPeriodOut] = Field(default_factory=list)
    bhadra: List[PanchangPeriodOut] = Field(default_factory=list)
    ravi_yoga: List[PanchangPeriodOut] = Field(default_factory=list)
    sarvartha_siddhi_yoga: List[PanchangPeriodOut] = Field(default_factory=list)
    chandrabalam: Dict[str, Any] = Field(default_factory=dict)
    tarabalam: Dict[str, Any] = Field(default_factory=dict)
    pada_changes: PanchangPadaChangesOut = Field(default_factory=PanchangPadaChangesOut)
    cached: bool = False
