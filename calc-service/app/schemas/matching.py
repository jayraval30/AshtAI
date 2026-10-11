"""
Pydantic schemas for Ashtakoota Kundali Matching.
Defines input payloads for bride and groom charts, and detailed scoring response.
"""
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class MatchingRequest(BaseModel):
    groom_chart_id: str
    bride_chart_id: str

class KootaScore(BaseModel):
    name: str
    max_points: float
    obtained_points: float
    description: Optional[str] = None

class MatchingResponse(BaseModel):
    total_points: float
    obtained_points: float
    kootas: List[KootaScore]
    verdict: str
