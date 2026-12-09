"""
Timeline and dasha progression endpoints.
"""
import uuid
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.schemas.timeline import TimelineEntryRead, TimelineQuery
from app.schemas.user import UserRead
from app.services.timeline_service import TimelineService

router = APIRouter(tags=["Timeline"])

# TODO: Add dasha hierarchy traversal

@router.get("/profiles/{id}/timeline", response_model=List[TimelineEntryRead])
async def get_profile_timeline(
    id: uuid.UUID,
    from_date: Optional[date] = Query(None, alias="from"),
    to_date: Optional[date] = Query(None, alias="to"),
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Retrieves timeline entries and astrological transits for a profile."""
    service = TimelineService(db)
    query = TimelineQuery(from_date=from_date, to_date=to_date)
    return await service.get_timeline(id, query)
