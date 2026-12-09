"""
Birth profile management endpoints (auth required, scoped to owner).
"""
import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.schemas.profile import BirthProfileCreate, BirthProfileRead, BirthProfileUpdate
from app.schemas.user import UserRead
from app.services.profile_service import ProfileService

router = APIRouter(prefix="/profiles", tags=["Profiles"])


@router.post("", response_model=BirthProfileRead, status_code=status.HTTP_201_CREATED)
async def create_profile(
    data: BirthProfileCreate,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Creates a new birth profile."""
    service = ProfileService(db)
    return await service.create_profile(current_user.id, data)


@router.get("", response_model=List[BirthProfileRead])
async def list_profiles(
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Lists all birth profiles for current user."""
    service = ProfileService(db)
    return await service.get_profiles_by_user(current_user.id)


@router.get("/{id}", response_model=BirthProfileRead)
async def get_profile(
    id: uuid.UUID,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Retrieves single birth profile."""
    service = ProfileService(db)
    profile = await service.get_profile_by_id(id, current_user.id)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found"
        )
    return profile


@router.patch("/{id}", response_model=BirthProfileRead)
async def update_profile(
    id: uuid.UUID,
    data: BirthProfileUpdate,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Updates birth profile fields."""
    service = ProfileService(db)
    updated = await service.update_profile(id, current_user.id, data)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found"
        )
    return updated


@router.delete("/{id}")
async def delete_profile(
    id: uuid.UUID,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Deletes a birth profile."""
    service = ProfileService(db)
    deleted = await service.delete_profile(id, current_user.id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found"
        )
    return {"message": "Profile deleted successfully"}
