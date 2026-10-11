"""
Pydantic schemas for Transits Calculation.
Defines payloads for computing planetary transits over natal positions.
"""
from pydantic import BaseModel
from typing import List, Dict, Any

class TransitCalculationRequest(BaseModel):
    natal_chart_id: str
    transit_date: str
    latitude: float
    longitude: float

class ActiveTransit(BaseModel):
    planet: str
    current_sign: str
    current_degree: float
    house_from_moon: int
    house_from_ascendant: int
    is_retrograde: bool

class TransitCalculationResponse(BaseModel):
    transit_date: str
    active_transits: List[ActiveTransit]
