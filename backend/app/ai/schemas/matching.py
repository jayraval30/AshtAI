"""
Pydantic schemas for AI Kundli Matching narrative output.
"""
from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field, field_validator

from app.ai.schemas.reading import ReadingClaim


class MatchingNarrativeContent(BaseModel):
    """Validated JSON narrative grounded strictly in computed Ashtakoota & Manglik factors."""

    overview: ReadingClaim
    strengths: List[ReadingClaim] = Field(..., min_length=1)
    considerations: List[ReadingClaim] = Field(..., min_length=1)
    suggestions: List[ReadingClaim] = Field(..., min_length=1)
    disclaimer: str = Field(..., min_length=1)

    @field_validator("disclaimer")
    @classmethod
    def _strip_disclaimer(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Disclaimer must not be empty.")
        return cleaned
