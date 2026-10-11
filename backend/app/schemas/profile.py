"""
Birth profile request and response Pydantic schemas.
"""
import uuid
from datetime import date, time
from typing import Optional
from pydantic import BaseModel, Field

class BirthProfileCreate(BaseModel):
    name: str = Field(min_length=1)
    birth_date: date
    birth_time: time
    place: str
    latitude: float
    longitude: float
    timezone: str
    birth_time_accuracy: Optional[str] = "exact"

class BirthProfileUpdate(BaseModel):
    name: Optional[str] = None
    place: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    timezone: Optional[str] = None
    birth_time_accuracy: Optional[str] = None

class BirthProfileRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    birth_date: date
    birth_time: time
    place: str
    latitude: float
    longitude: float
    timezone: str
    birth_time_accuracy: str

    class Config:
        from_attributes = True
