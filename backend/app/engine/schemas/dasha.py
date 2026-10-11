"""
Pydantic schemas for Dasha Calculation.
Defines input parameters and response structure for Vimshottari dasha hierarchy.
"""
from pydantic import BaseModel
from typing import List, Optional

class DashaCalculationRequest(BaseModel):
    birth_date: str
    birth_time: str
    moon_longitude: float
    years: Optional[int] = 120

class DashaPeriod(BaseModel):
    level: int  # 1 = Mahadasha, 2 = Antardasha, 3 = Pratyantardasha
    planet: str
    start_date: str
    end_date: str

class DashaCalculationResponse(BaseModel):
    system: str
    periods: List[DashaPeriod]
