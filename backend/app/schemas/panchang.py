"""
Daily Panchang request and response Pydantic schemas.
"""
from datetime import date
from typing import Optional

from pydantic import BaseModel


class PanchangRequest(BaseModel):
    date: date
    place: str
    latitude: Optional[float] = 23.0225
    longitude: Optional[float] = 72.5714

class PanchangResponse(BaseModel):
    date: str
    place: str
    tithi: str
    vara: str
    nakshatra: str
    yoga: str
    karana: str
