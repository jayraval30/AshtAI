"""
User profile and preferences management service.
"""
import uuid
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.user import UserRead, UserUpdate


class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_by_id(self, user_id: uuid.UUID) -> Optional[UserRead]:
        """Retrieves a user by primary key ID."""
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            return None
        return UserRead.model_validate(user)

    async def update_user(self, user_id: uuid.UUID, update: UserUpdate) -> UserRead:
        """Updates user language preferences and settings."""
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )
        if update.language is not None:
            user.language = update.language
        await self.db.commit()
        await self.db.refresh(user)
        return UserRead.model_validate(user)
