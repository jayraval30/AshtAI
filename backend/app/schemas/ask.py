"""
Ask flow request and response Pydantic schemas.
"""
import uuid
from typing import List, Optional

from pydantic import BaseModel


class AskQuestionRequest(BaseModel):
    profile_id: uuid.UUID
    question: str
    language: Optional[str] = "en"

class AskQuestionResponse(BaseModel):
    prediction_id: uuid.UUID
    interpretation: str
    time_period: str
    supporting_rules: List[str]
    sources: List[str]
    limitations: List[str]
    follow_up_questions: List[str]
    confidence_notes: str
