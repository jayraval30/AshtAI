"""
Timeline entries and period filtering Pydantic schemas.
"""
import uuid
from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel

class TimelineQuery(BaseModel):
    from_date: Optional[date] = None
    to_date: Optional[date] = None

class TimelineEntryRead(BaseModel):
    id: uuid.UUID
    profile_id: uuid.UUID
    entry_date: date
    event_type: str
    interpretation: str
    rule_ids: List[str]
    created_at: datetime

    class Config:
        from_attributes = True
