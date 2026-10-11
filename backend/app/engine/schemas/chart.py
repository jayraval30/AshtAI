"""
Pydantic schemas for Chart Calculation.
Defines request payloads and structured response formats for positions and houses.
"""
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class ChartCalculationRequest(BaseModel):
    birth_date: str
    birth_time: str
    latitude: float
    longitude: float
    timezone: str
    ayanamsa: Optional[str] = "Lahiri"
    house_system: Optional[str] = "WholeSign"

class PlanetPosition(BaseModel):
    name: str
    sign: str
    degree: float
    speed: float
    is_retrograde: bool
    nakshatra: Optional[str] = None
    pada: Optional[int] = None

class HouseCusp(BaseModel):
    house: int
    sign: str
    degree: float

class ChartCalculationResponse(BaseModel):
    engine_version: str
    planets: List[PlanetPosition]
    houses: List[HouseCusp]
    ascendant: Dict[str, Any]
    divisional_charts: Optional[Dict[str, Any]] = None
