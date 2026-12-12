"""
API request and response Pydantic schemas for Kundli Matching (Ashtakoota + Manglik + optional AI narrative).
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel

from app.ai.schemas.matching import MatchingNarrativeContent
from app.ai.schemas.reading import LanguageCode
from app.engine.schemas.matching import (
    AshtakootaEngineResult,
    DoshaDetail,
    KootaScore,
    MatchingManglikReport,
    MoonSummary,
)


class MatchingRequest(BaseModel):
    profile_a_id: uuid.UUID
    profile_b_id: uuid.UUID
    language: LanguageCode = "en"
    include_narrative: bool = False


class MatchingResponse(AshtakootaEngineResult):
    match_id: uuid.UUID
    profile_a_id: uuid.UUID
    profile_b_id: uuid.UUID
    profile_a_name: str
    profile_b_name: str
    snapshot_a_id: uuid.UUID
    snapshot_b_id: uuid.UUID
    engine_version: str
    language: LanguageCode
    cached: bool = False
    narrative: Optional[MatchingNarrativeContent] = None
    narrative_cached: bool = False
    is_fallback: bool = False
    prompt_version: Optional[str] = None
    created_at: datetime


__all__ = [
    "MatchingRequest",
    "MatchingResponse",
    "KootaScore",
    "DoshaDetail",
    "MatchingManglikReport",
    "MoonSummary",
    "MatchingNarrativeContent",
    "List",
]
