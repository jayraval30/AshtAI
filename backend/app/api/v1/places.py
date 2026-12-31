"""
Places and worldwide geocoding autocomplete endpoints.
"""
from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_db
from app.services.place_service import PlaceOut, PlaceService

router = APIRouter(prefix="/places", tags=["Places"])


@router.get("", response_model=List[PlaceOut])
@router.get("/search", response_model=List[PlaceOut], include_in_schema=False)
async def search_places(
    q: str = Query(..., min_length=1, description="Place search query"),
    db: AsyncSession = Depends(get_db),
):
    """Searches worldwide cities, towns, and villages via Open-Meteo with local fallback."""
    service = PlaceService(db=db)
    return await service.search_places(q)
