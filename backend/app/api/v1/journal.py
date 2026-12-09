"""
Astrological journal and timeline reflections endpoint.
"""
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.schemas.journal import JournalEntryRead
from app.schemas.user import UserRead
from app.services.journal_service import JournalService

router = APIRouter(prefix="/journal", tags=["Journal"])

# TODO: Add user notes and date filtering

@router.get("", response_model=List[JournalEntryRead])
async def get_journal(
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Retrieves chronological readings and outcome reflections."""
    service = JournalService(db)
    return await service.get_journal_entries(current_user.id)
