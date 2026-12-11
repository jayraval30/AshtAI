"""
Pydantic schemas for AI Daily Transit Horoscope output.
"""
from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field, field_validator

from app.ai.schemas.reading import ReadingClaim


class DailyReadingContent(BaseModel):
    """Validated JSON output for a daily Gochara transit horoscope."""

    overview: ReadingClaim
    emotional_mind: ReadingClaim
    energy_focus: ReadingClaim
    opportunities: List[ReadingClaim] = Field(..., min_length=1)
    cautions: List[ReadingClaim] = Field(..., min_length=1)
    suggestions: List[ReadingClaim] = Field(..., min_length=1)
    disclaimer: str = Field(..., min_length=1)

    @field_validator("disclaimer")
    @classmethod
    def _strip_disclaimer(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Disclaimer must not be empty.")
        return cleaned
