"""
User account self-management endpoints: profile details, data export, and deletion.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.schemas.user import UserRead, UserUpdate
from app.services.account_deletion_service import AccountDeletionService
from app.services.data_export_service import DataExportService
from app.services.user_service import UserService

router = APIRouter(prefix="/me", tags=["Me"])

# TODO: Add rate limiting and GDPR compliance audit logging

@router.get("", response_model=UserRead)
async def get_me(current_user: UserRead = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Retrieves profile details of current authenticated user."""
    service = UserService(db)
    user = await service.get_user_by_id(current_user.id)
    return user or current_user

@router.patch("", response_model=UserRead)
async def update_me(update: UserUpdate, current_user: UserRead = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Updates language or account preferences."""
    service = UserService(db)
    return await service.update_user(current_user.id, update)

@router.get("/export")
async def export_me(current_user: UserRead = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Exports all stored personal data in accordance with GDPR portability rights."""
    service = DataExportService(db)
    return await service.export_user_data(current_user.id)

@router.delete("")
async def delete_me(current_user: UserRead = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Permanently deletes account and all associated birth records."""
    service = AccountDeletionService(db)
    await service.schedule_account_deletion(current_user.id)
    return {"message": "Account deletion scheduled successfully."}
