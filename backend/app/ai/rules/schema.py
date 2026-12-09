"""
Pydantic schemas for Astrological Rules.
Enforces structure on YAML rule definitions: id, tradition, topic, condition, interpretation, citations.
"""
from typing import List, Optional

from pydantic import BaseModel


class RuleCondition(BaseModel):
    planet: Optional[str] = None
    house: Optional[int] = None
    sign: Optional[str] = None
    aspects: Optional[List[str]] = None
    dignity: Optional[str] = None

class AstrologicalRule(BaseModel):
    id: str
    version: int
    tradition: str
    topic: str
    condition: RuleCondition
    interpretation: str
    strength_weight: float
    source_reference: str
