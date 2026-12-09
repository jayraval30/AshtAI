"""
Pydantic schemas for AI Service requests.
Defines payloads for POST /v1/answer.
"""
from typing import Any, Dict, Optional

from pydantic import BaseModel


class AnswerRequest(BaseModel):
    user_id: Optional[str] = None
    question: str
    chart_snapshot: Dict[str, Any]
    birth_time_accuracy: Optional[str] = "exact"
    language: Optional[str] = "en"
