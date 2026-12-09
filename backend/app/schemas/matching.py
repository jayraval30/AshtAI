"""
Kundali matching and Ashtakoota score Pydantic schemas.
"""
import uuid
from typing import List, Optional

from pydantic import BaseModel


class MatchingRequest(BaseModel):
    groom_profile_id: uuid.UUID
    bride_profile_id: uuid.UUID

class KootaScoreDto(BaseModel):
    name: str
    max_points: float
    obtained_points: float
    description: Optional[str] = None

class MatchingResponse(BaseModel):
    total_points: float
    obtained_points: float
    kootas: List[KootaScoreDto]
    verdict: str
