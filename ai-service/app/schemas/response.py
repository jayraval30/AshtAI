"""
Pydantic schemas for AI Service responses.
Defines response fields: interpretation, time_period, supporting_rules, sources, limitations, follow_up_questions, confidence_notes.
"""
from pydantic import BaseModel
from typing import List, Optional

class AnswerResponse(BaseModel):
    interpretation: str
    time_period: str
    supporting_rules: List[str]
    sources: List[str]
    limitations: List[str]
    follow_up_questions: List[str]
    confidence_notes: str
