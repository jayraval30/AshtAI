"""
Pydantic v2 schemas for chart calculation input and output.

Input: ``ChartInput``
Output: ``ChartResult``
"""
from __future__ import annotations

import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator

__all__ = ["ChartInput", "ChartResult", "PlanetOut", "AscendantOut", "HouseOut"]

BirthTimeAccuracy = Literal["exact", "approximate_15m", "approximate_1h", "unknown"]
ReliabilityLevel = Literal["high", "medium", "low"]


# ---------------------------------------------------------------------------
# Input schema
# ---------------------------------------------------------------------------

class ChartInput(BaseModel):
    """Input for a birth chart calculation."""

    name: Optional[str] = Field(None, description="Person's name (optional)")
    date: str = Field(..., description="Birth date YYYY-MM-DD", pattern=r"^\d{4}-\d{2}-\d{2}$")
    time: str = Field(..., description="Local birth time HH:MM or HH:MM:SS",
                      pattern=r"^\d{2}:\d{2}(:\d{2})?$")
    place: Optional[str] = Field(None, description="Place name (for display only)")
    lat: float = Field(..., ge=-90.0, le=90.0, description="Geographic latitude")
    lon: float = Field(..., ge=-180.0, le=180.0, description="Geographic longitude")
    tz: str = Field("Asia/Kolkata", description="IANA timezone name")
    birth_time_accuracy: BirthTimeAccuracy = Field(
        "exact",
        description=(
            "Confidence in the recorded birth time.  "
            "'unknown' still computes but marks ascendant/houses/D9/Moon-nakshatra as low reliability."
        ),
    )

    @field_validator("date")
    @classmethod
    def validate_date_range(cls, v: str) -> str:
        try:
            d = datetime.date.fromisoformat(v)
        except ValueError as e:
            raise ValueError(f"Invalid date: {v!r}") from e
        if d < datetime.date(1900, 1, 1) or d > datetime.date(2100, 12, 31):
            raise ValueError("Date must be between 1900-01-01 and 2100-12-31")
        return v


# ---------------------------------------------------------------------------
# Output schemas
# ---------------------------------------------------------------------------

class AscendantOut(BaseModel):
    """Ascendant (Lagna) output."""

    longitude: float
    sign_index: int
    sign: str
    sign_sa: str
    deg_in_sign: float
    nakshatra: str
    nakshatra_sa: str
    nakshatra_gu: str
    nakshatra_hi: str
    pada: int
    nakshatra_lord: str
    reliability: ReliabilityLevel = "high"


class PlanetOut(BaseModel):
    """Output for a single Vedic graha."""

    name: str
    longitude: float
    sign_index: int
    sign: str
    sign_sa: str
    deg_in_sign: float
    nakshatra: str
    nakshatra_sa: str
    nakshatra_gu: str
    nakshatra_hi: str
    pada: int
    nakshatra_lord: str
    retrograde: bool
    speed: float
    house: int = 0
    dignity: Optional[str] = None
    combust: bool = False


class HouseOut(BaseModel):
    """A whole-sign house entry."""

    house: int
    sign: str
    sign_index: int


class DivisionalBodyOut(BaseModel):
    """D1/D9 position for one body."""

    d1_longitude: float
    d1_sign: str
    d1_sign_sa: str
    d1_deg_in_sign: float
    d1_nakshatra: str
    d1_pada: int
    d9_sign_index: int
    d9_sign: str
    d9_sign_sa: str


class VargaBodyOut(BaseModel):
    """Single body placement inside a divisional chart."""

    name: str
    sign_index: int
    sign: str
    sign_sa: str
    house: int


class VargaChartOut(BaseModel):
    """Single divisional chart with whole-sign houses and body placements."""

    code: str
    name: str
    ascendant_sign_index: int
    ascendant_sign: str
    houses: list[HouseOut]
    bodies: dict[str, VargaBodyOut]


class DashaPeriodOut(BaseModel):
    """A single mahadasha or antardasha period."""

    lord: str
    level: int
    start: str   # ISO date
    end: str     # ISO date
    years: float


class DashaSummaryOut(BaseModel):
    """Dasha summary included in the chart result."""

    moon_nakshatra: str
    moon_nakshatra_lord: str
    balance_days: float
    first_mahadasha_lord: str
    mahadashas: list[DashaPeriodOut]
    antardashas: list[DashaPeriodOut] = Field(default_factory=list)
    current_mahadasha: Optional[DashaPeriodOut] = None
    current_antardasha: Optional[DashaPeriodOut] = None


class ChartResult(BaseModel):
    """Full birth chart calculation result."""

    # Meta
    engine_version: str
    settings: dict[str, Any]
    settings_id: str
    ephemeris_mode: str
    ayanamsa_value: float

    # Input echo
    input: ChartInput
    utc_time: str          # ISO datetime string
    utc_offset_used: str   # e.g. "+05:30"

    # Warnings (non-empty for DST issues, polar latitudes, accuracy flags)
    warnings: list[str]

    # Core chart
    ascendant: AscendantOut
    planets: dict[str, PlanetOut]
    houses: list[HouseOut]

    # Divisional charts
    d1: dict[str, DivisionalBodyOut]
    d9: dict[str, DivisionalBodyOut]
    vargas: dict[str, VargaChartOut] = Field(default_factory=dict)

    # Dasha
    dasha: DashaSummaryOut

    # Reliability flags for time-sensitive fields
    houses_reliability: ReliabilityLevel = "high"
    d9_reliability: ReliabilityLevel = "high"
    moon_nakshatra_reliability: ReliabilityLevel = "high"
