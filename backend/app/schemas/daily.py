"""
API request and response Pydantic schemas for Daily Transit Horoscope readings.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any, Dict

from app.ai.schemas.daily import DailyReadingContent
from app.ai.schemas.reading import LanguageCode


class DailyReadingResponse(DailyReadingContent):
    reading_id: uuid.UUID
    profile_id: uuid.UUID
    chart_snapshot_id: uuid.UUID
    date: date
    language: LanguageCode
    prompt_version: str
    transits: Dict[str, Any] = {}
    cached: bool = False
    is_fallback: bool = False
    created_at: datetime
