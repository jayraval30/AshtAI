"""
AI Chart Reading endpoints.
- GET  /profiles/{id}/reading — retrieve cached reading without calling LLM
- POST /profiles/{id}/reading — generate or retrieve cached grounded chart reading
"""
from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.schemas.reading import ChartReadingRequest, ChartReadingResponse, LanguageCode
from app.schemas.user import UserRead
from app.services.reading_service import ReadingService

router = APIRouter(prefix="/profiles", tags=["Readings"])


@router.get(
    "/{id}/reading",
    response_model=Optional[ChartReadingResponse],
    responses={204: {"description": "No cached reading exists for this snapshot, language, and focus."}},
)
async def get_cached_profile_reading(
    id: uuid.UUID,
    language: LanguageCode = Query("en"),
    focus: str = Query("general"),
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Returns a cached reading if present, or 204 No Content without invoking the LLM."""
    service = ReadingService(db)
    cached = await service.get_cached_profile_reading(
        profile_id=id,
        user_id=current_user.id,
        language=language,
        focus=focus,
    )
    if cached is None:
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    return cached


@router.post("/{id}/reading", response_model=ChartReadingResponse)
async def create_profile_reading(
    id: uuid.UUID,
    request: ChartReadingRequest,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChartReadingResponse:
    """Generates or returns a cached, evidence-grounded AI chart reading."""
    service = ReadingService(db)
    return await service.generate_profile_reading(id, current_user.id, request)
