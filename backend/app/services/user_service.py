"""
User profile and preferences management service.
"""
import uuid
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.schemas.user import UserRead, UserUpdate
from app.models.user import User

# TODO: Connect with UserRepository queries

class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_by_id(self, user_id: uuid.UUID) -> Optional[UserRead]:
        """Retrieves a user by primary key ID."""
        # TODO: Execute select(User).where(User.id == user_id)
        return UserRead(
            id=user_id,
            email="dev@astroplatform.com",
            language="en",
            plan="free"
        )

    async def update_user(self, user_id: uuid.UUID, update: UserUpdate) -> UserRead:
        """Updates user language preferences and settings."""
        # TODO: Persist update to DB
        return UserRead(
            id=user_id,
            email="dev@astroplatform.com",
            language=update.language or "en",
            plan="free"
        )
