"""
API request and response Pydantic schemas for AI chart readings.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Literal

from pydantic import BaseModel

from app.ai.schemas.reading import (
    ChartReadingContent,
    LanguageCode,
    ReadingClaim,
    ReadingFocus,
)


class ChartReadingRequest(BaseModel):
    language: LanguageCode = "en"
    focus: str = "general"


class ChartReadingResponse(ChartReadingContent):
    reading_id: uuid.UUID
    profile_id: uuid.UUID
    chart_snapshot_id: uuid.UUID
    language: LanguageCode
    focus: ReadingFocus
    prompt_version: str
    cached: bool = False
    is_fallback: bool = False
    created_at: datetime


__all__ = [
    "ChartReadingRequest",
    "ChartReadingResponse",
    "ReadingClaim",
    "LanguageCode",
    "ReadingFocus",
    "List",
    "Literal",
]
