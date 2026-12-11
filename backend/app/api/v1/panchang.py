"""
Daily Vedic almanac (Panchang) endpoint (public, cached per day + place).
"""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_db
from app.schemas.panchang import PanchangRequest, PanchangResponse
from app.services.panchang_service import PanchangService

router = APIRouter(prefix="/panchang", tags=["Panchang"])


@router.get("", response_model=PanchangResponse)
async def get_panchang(
    target_date: date = Query(default_factory=date.today, alias="date"),
    place_id: Optional[str] = Query(
        None,
        description="Place ID (DB integer ID, offline slug e.g. 'offline:ahmedabad-india', or city name).",
    ),
    place: Optional[str] = Query(
        None,
        description="Optional fallback city query if place_id is omitted (defaults to Ahmedabad).",
    ),
    db: AsyncSession = Depends(get_db),
):
    """Calculates all Panchang limbs, sunrise/sunset, inauspicious periods, and Abhijit Muhurta."""
    service = PanchangService(db=db)
    request = PanchangRequest(date=target_date, place_id=place_id, place=place)
    return await service.get_panchang(request)
