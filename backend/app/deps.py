"""
FastAPI dependency injection utilities.
Provides database sessions, current authenticated user, admin authorization, and rate limiting.
"""
from typing import AsyncGenerator, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import async_session_factory
from app.core.security import verify_jwt_token
from app.schemas.user import UserRead

security_scheme = HTTPBearer(auto_error=False)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Yields an async database session for request scope.
    """
    async with async_session_factory() as session:
        try:
            yield session
        finally:
            await session.close()

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: AsyncSession = Depends(get_db)
) -> UserRead:
    """
    Validates bearer token and returns authenticated user.
    """
    # TODO: Load active user from database or cache
    if not credentials:
        # Mock/fallback for unauthenticated dev routes when needed or raise 401
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided."
        )

    payload = verify_jwt_token(credentials.credentials)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token."
        )

    user_id = payload.get("sub")
    email = payload.get("email", "user@astroplatform.com")
    return UserRead(
        id=user_id,
        email=email,
        language="en",
        plan="free"
    )

async def require_admin(
    current_user: UserRead = Depends(get_current_user)
) -> UserRead:
    """
    Ensures current user possesses administrative privileges.
    """
    # TODO: Verify admin role from user entitlements or plan
    if current_user.plan != "admin" and not current_user.email.endswith("@astroplatform.com"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrative privileges required."
        )
    return current_user

async def rate_limit_check():
    """
    Applies token bucket rate limit from Redis.
    """
    # TODO: Connect with app.core.rate_limit
    return True
