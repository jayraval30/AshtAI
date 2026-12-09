"""
User profile and account management Pydantic schemas.
"""
import uuid
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr


class UserRead(BaseModel):
    id: uuid.UUID
    email: EmailStr
    language: str
    plan: str

    model_config = ConfigDict(from_attributes=True)

class UserUpdate(BaseModel):
    language: Optional[str] = None
