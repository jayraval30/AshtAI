"""
User profile and account management Pydantic schemas.
"""
import uuid
from typing import Optional
from pydantic import BaseModel, EmailStr

class UserRead(BaseModel):
    id: uuid.UUID
    email: EmailStr
    language: str
    plan: str

    class Config:
        from_attributes = True

class UserUpdate(BaseModel):
    language: Optional[str] = None
