"""
Profile Doshas endpoint:
- POST /profiles/{id}/doshas?date=YYYY-MM-DD
"""
from __future__ import annotations

import uuid
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.schemas.doshas import DoshasResponse
from app.schemas.user import UserRead
from app.services.dosha_service import DoshaService

router = APIRouter(prefix="/profiles", tags=["Doshas"])


@router.post("/{id}/doshas", response_model=DoshasResponse)
async def compute_profile_doshas(
    id: uuid.UUID,
    target_date: Optional[date] = Query(
        None,
        alias="date",
        description="Evaluation date YYYY-MM-DD (defaults to today in profile timezone).",
    ),
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DoshasResponse:
    """Computes or returns cached Mangal, Kaal Sarp, and Sade Sati / Dhaiya Doshas."""
    service = DoshaService(db)
    return await service.get_or_compute_doshas(
        profile_id=id,
        user_id=current_user.id,
        target_date=target_date,
    )
