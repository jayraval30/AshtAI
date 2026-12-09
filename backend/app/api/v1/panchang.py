"""
Daily Vedic almanac (Panchang) endpoints.
"""
from datetime import date

from fastapi import APIRouter, Query

from app.schemas.panchang import PanchangRequest, PanchangResponse
from app.services.panchang_service import PanchangService

router = APIRouter(prefix="/panchang", tags=["Panchang"])

# TODO: Cache Panchang per date and geographic grid cell

@router.get("", response_model=PanchangResponse)
async def get_panchang(
    target_date: date = Query(default_factory=date.today, alias="date"),
    place: str = Query("Ahmedabad, India")
):
    """Calculates Tithi, Vara, Nakshatra, Yoga, and Karana for a given date and place."""
    service = PanchangService()
    request = PanchangRequest(date=target_date, place=place)
    return await service.get_panchang(request)
