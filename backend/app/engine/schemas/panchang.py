"""
Pydantic schemas for Panchang Calculation.
Defines input parameters and response structure for the five daily Vedic limbs.
"""
from pydantic import BaseModel
from typing import Optional

class PanchangRequest(BaseModel):
    date: str
    latitude: float
    longitude: float
    timezone: Optional[str] = "Asia/Kolkata"

class PanchangResponse(BaseModel):
    date: str
    tithi: str
    vara: str
    nakshatra: str
    yoga: str
    karana: str
