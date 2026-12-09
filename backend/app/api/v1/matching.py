"""
Ashtakoota Kundali matching endpoints.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.schemas.matching import MatchingRequest, MatchingResponse
from app.schemas.user import UserRead
from app.services.matching_service import MatchingService

router = APIRouter(prefix="/matching", tags=["Matching"])

# TODO: Add Mangal Dosha check and detailed Koota advice

@router.post("", response_model=MatchingResponse)
async def match_kundalis(
    request: MatchingRequest,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Calculates 36-point Ashtakoota compatibility between two profiles."""
    service = MatchingService(db)
    return await service.calculate_compatibility(request)
