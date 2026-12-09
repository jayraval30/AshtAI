"""
Authentication endpoints: registration, login, token refresh, and logout.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.schemas.auth import LoginRequest, RefreshRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserRead
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Auth"])

# TODO: Connect with AuthService for credential verification and JWT generation

@router.post("/register", response_model=TokenResponse)
async def register(request: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """Registers a new user account."""
    service = AuthService(db)
    return await service.register(request)

@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Authenticates credentials and returns access and refresh tokens."""
    service = AuthService(db)
    return await service.login(request)

@router.post("/refresh", response_model=TokenResponse)
async def refresh(request: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """Generates new access token using a valid refresh token."""
    service = AuthService(db)
    return await service.refresh_tokens(request.refresh_token)

@router.post("/logout")
async def logout(current_user: UserRead = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Logs out and revokes active refresh tokens."""
    service = AuthService(db)
    await service.logout(str(current_user.id))
    return {"message": "Logged out successfully"}
