"""
Journal entry and reflection Pydantic schemas.
"""
import uuid
from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel

class JournalEntryRead(BaseModel):
    id: uuid.UUID
    prediction_id: uuid.UUID
    question: str
    interpretation: str
    outcome: Optional[str] = None
    created_at: datetime
