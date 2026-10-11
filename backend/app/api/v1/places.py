"""
Places and geocoding autocomplete endpoints.
"""
from typing import Any, Dict, List
from fastapi import APIRouter, Query, Depends
from app.deps import get_current_user
from app.schemas.user import UserRead
from app.services.place_service import PlaceService

router = APIRouter(prefix="/places", tags=["Places"])

# TODO: Cache popular city queries in Redis

@router.get("/search", response_model=List[Dict[str, Any]])
async def search_places(
    q: str = Query(..., min_length=2, description="Place search query"),
    current_user: UserRead = Depends(get_current_user)
):
    """Searches coordinates and timezones for cities and places."""
    service = PlaceService()
    return await service.search_places(q)
