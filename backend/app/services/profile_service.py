"""
Birth profile business service.
Manages CRUD lifecycle of user birth profiles scoped to owner.
"""
import uuid
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.birth_profile import BirthProfile
from app.schemas.profile import BirthProfileCreate, BirthProfileRead, BirthProfileUpdate


def _to_read(profile: BirthProfile) -> BirthProfileRead:
    """Maps a BirthProfile ORM model to BirthProfileRead."""
    return BirthProfileRead(
        id=profile.id,
        user_id=profile.user_id,
        name=profile.name,
        date=profile.birth_date,
        time=profile.birth_time,
        lat=float(profile.latitude),
        lon=float(profile.longitude),
        timezone=profile.timezone,
        place_name=profile.place,
        time_accuracy=profile.birth_time_accuracy,
        language=profile.language,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


class ProfileService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_profile(
        self, user_id: uuid.UUID, data: BirthProfileCreate
    ) -> BirthProfileRead:
        """Creates a new birth profile linked to owner user."""
        profile = BirthProfile(
            user_id=user_id,
            name=data.name,
            birth_date=data.date,
            birth_time=data.time,
            place=data.place_name,
            latitude=Decimal(f"{data.lat:.6f}"),
            longitude=Decimal(f"{data.lon:.6f}"),
            timezone=data.timezone,
            birth_time_accuracy=data.time_accuracy,
            language=data.language,
        )
        self.db.add(profile)
        await self.db.commit()
        await self.db.refresh(profile)
        return _to_read(profile)

    async def get_profiles_by_user(self, user_id: uuid.UUID) -> List[BirthProfileRead]:
        """Lists all birth profiles owned by user."""
        stmt = (
            select(BirthProfile)
            .where(BirthProfile.user_id == user_id)
            .order_by(BirthProfile.created_at.desc())
        )
        rows = (await self.db.execute(stmt)).scalars().all()
        return [_to_read(row) for row in rows]

    async def get_profile_by_id(
        self, profile_id: uuid.UUID, user_id: uuid.UUID
    ) -> Optional[BirthProfileRead]:
        """Retrieves single profile ensuring ownership."""
        stmt = select(BirthProfile).where(
            BirthProfile.id == profile_id,
            BirthProfile.user_id == user_id,
        )
        profile = (await self.db.execute(stmt)).scalar_one_or_none()
        return _to_read(profile) if profile else None

    async def update_profile(
        self, profile_id: uuid.UUID, user_id: uuid.UUID, data: BirthProfileUpdate
    ) -> Optional[BirthProfileRead]:
        """Updates birth profile fields for owner."""
        stmt = select(BirthProfile).where(
            BirthProfile.id == profile_id,
            BirthProfile.user_id == user_id,
        )
        profile = (await self.db.execute(stmt)).scalar_one_or_none()
        if not profile:
            return None

        updates = data.model_dump(exclude_unset=True)
        if "name" in updates and updates["name"] is not None:
            profile.name = updates["name"]
        if "date" in updates and updates["date"] is not None:
            profile.birth_date = updates["date"]
        if "time" in updates and updates["time"] is not None:
            profile.birth_time = updates["time"]
        if "place_name" in updates and updates["place_name"] is not None:
            profile.place = updates["place_name"]
        if "lat" in updates and updates["lat"] is not None:
            profile.latitude = Decimal(f"{updates['lat']:.6f}")
        if "lon" in updates and updates["lon"] is not None:
            profile.longitude = Decimal(f"{updates['lon']:.6f}")
        if "timezone" in updates and updates["timezone"] is not None:
            profile.timezone = updates["timezone"]
        if "time_accuracy" in updates and updates["time_accuracy"] is not None:
            profile.birth_time_accuracy = updates["time_accuracy"]
        if "language" in updates and updates["language"] is not None:
            profile.language = updates["language"]

        await self.db.commit()
        await self.db.refresh(profile)
        return _to_read(profile)

    async def delete_profile(self, profile_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        """Deletes a birth profile owned by user."""
        stmt = select(BirthProfile).where(
            BirthProfile.id == profile_id,
            BirthProfile.user_id == user_id,
        )
        profile = (await self.db.execute(stmt)).scalar_one_or_none()
        if not profile:
            return False

        await self.db.delete(profile)
        await self.db.commit()
        return True
