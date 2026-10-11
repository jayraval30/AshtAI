"""
Places and offline geocoding autocomplete endpoints.
"""
from typing import Any, Dict, List
from fastapi import APIRouter, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.deps import get_db, get_current_user
from app.schemas.user import UserRead
from app.services.place_service import PlaceService

router = APIRouter(prefix="/places", tags=["Places"])

@router.get("/search", response_model=List[Dict[str, Any]])
async def search_places(
    q: str = Query(..., min_length=2, description="Place search query"),
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Searches coordinates and timezones for cities and places offline."""
    service = PlaceService(db=db)
    return await service.search_places(q)
