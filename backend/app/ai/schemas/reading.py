"""
Pydantic schemas for AI Chart Reading evidence, deterministic reading plan, and structured output.
"""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

LanguageCode = Literal["en", "gu", "hi"]
ReadingFocus = Literal["general", "career", "relationships", "health_wellness"]
ALLOWED_FOCUSES = ("general", "career", "relationships", "health_wellness")


class LagnaEvidence(BaseModel):
    sign: str
    sign_index: int
    house: int = 1
    nakshatra: str = ""
    nakshatra_gu: str = ""
    nakshatra_hi: str = ""
    pada: int = 1
    reliability: str = "high"


class PlanetEvidence(BaseModel):
    name: str
    sign: str
    sign_index: int
    house: int
    nakshatra: str
    nakshatra_gu: str = ""
    nakshatra_hi: str = ""
    pada: int
    retrograde: bool = False
    dignity: str = "neutral"
    combust: bool = False


class MoonNakshatraEvidence(BaseModel):
    nakshatra: str
    nakshatra_gu: str = ""
    nakshatra_hi: str = ""
    lord: str
    pada: int = 1


class DashaEvidence(BaseModel):
    lord: str
    start: str
    end: str


class ReadingPointSpec(BaseModel):
    point_id: str
    theme: str
    factor_ids: List[str] = Field(default_factory=list)


class ReadingPointPlan(BaseModel):
    """Language-independent deterministic reading outline derived once per chart+focus."""

    summary_factors: List[str] = Field(default_factory=list)
    personality_factors: List[str] = Field(default_factory=list)
    current_period_factors: List[str] = Field(default_factory=list)
    strength_points: List[ReadingPointSpec] = Field(default_factory=list)
    challenge_points: List[ReadingPointSpec] = Field(default_factory=list)
    suggestion_points: List[ReadingPointSpec] = Field(default_factory=list)


class ChartEvidence(BaseModel):
    """Deterministic astrological evidence extracted strictly from ChartSnapshot."""

    lagna: LagnaEvidence
    planets: Dict[str, PlanetEvidence]
    houses: Dict[int, str]
    moon_nakshatra: MoonNakshatraEvidence
    current_mahadasha: Optional[DashaEvidence] = None
    current_antardasha: Optional[DashaEvidence] = None
    birth_time_accuracy: str = "exact"
    reliability_notes: List[str] = Field(default_factory=list)
    focus_factors: List[Dict[str, Any]] = Field(default_factory=list)
    parashari_factors: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    factor_ids: List[str] = Field(default_factory=list)
    dasha_analysis: Dict[str, Any] = Field(default_factory=dict)
    yogas: List[Dict[str, Any]] = Field(default_factory=list)
    reading_plan: ReadingPointPlan = Field(default_factory=ReadingPointPlan)


class ReadingClaim(BaseModel):
    """A single reading insight grounded strictly in deterministic factor IDs."""

    text: str = Field(..., min_length=1)
    evidence: List[str] = Field(..., min_length=1)
    evidence_labels: List[str] = Field(default_factory=list)

    @field_validator("text")
    @classmethod
    def _strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Claim text must not be empty.")
        return cleaned

    @field_validator("evidence", mode="before")
    @classmethod
    def _normalize_evidence(cls, value: Any) -> List[str]:
        if isinstance(value, str):
            cleaned = value.strip()
            return [cleaned] if cleaned else []
        if isinstance(value, list):
            items = [str(item).strip() for item in value if str(item).strip()]
            return items
        raise ValueError("Evidence must be a non-empty list of factor IDs.")


class ChartReadingContent(BaseModel):
    """Validated JSON output produced by the chart reading pipeline."""

    summary: ReadingClaim
    personality: ReadingClaim
    current_period: ReadingClaim
    strengths: List[ReadingClaim] = Field(..., min_length=1)
    challenges: List[ReadingClaim] = Field(..., min_length=1)
    suggestions: List[ReadingClaim] = Field(..., min_length=1)
    disclaimer: str = Field(..., min_length=1)

    @field_validator("disclaimer")
    @classmethod
    def _strip_disclaimer(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Disclaimer must not be empty.")
        return cleaned
