"""
Pydantic v2 schemas for Vimshottari Dasha calculation endpoints.
"""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class DashaCalculationRequest(BaseModel):
    """Request for a standalone dasha calculation."""

    birth_date: str
    birth_time: str
    moon_longitude: float
    years: Optional[int] = 120


class DashaPeriod(BaseModel):
    """A single dasha or antardasha period."""

    level: int    # 1 = Mahadasha, 2 = Antardasha
    lord: str
    start_date: str
    end_date: str
    years: float


class DashaCalculationResponse(BaseModel):
    """Response for a standalone dasha calculation."""

    system: str
    moon_nakshatra: str
    moon_nakshatra_lord: str
    balance_days: float
    periods: list[DashaPeriod]
