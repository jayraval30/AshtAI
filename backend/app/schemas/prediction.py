"""
Prediction records, feedback, and outcome reporting Pydantic schemas.
"""
import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, ConfigDict, Field


class PredictionRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    chart_snapshot_id: uuid.UUID
    question: str
    answer_json: Dict[str, Any]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class FeedbackCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = None

class OutcomeReportCreate(BaseModel):
    reported_outcome: str
    accuracy_rating: int = Field(ge=1, le=5)
