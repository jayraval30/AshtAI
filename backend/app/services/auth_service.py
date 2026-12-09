"""
Authentication business service.
Handles credential verification, user registration, JWT generation, and token refresh.
"""
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    hash_token,
    verify_jwt_token,
    verify_password,
)
from app.models.user import RefreshToken, User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _issue_tokens(self, user: User) -> TokenResponse:
        """Creates access + refresh JWTs and persists the refresh token hash."""
        access = create_access_token({"sub": str(user.id), "email": user.email})
        refresh = create_refresh_token({"sub": str(user.id), "jti": str(uuid.uuid4())})
        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.jwt_refresh_days)
        self.db.add(
            RefreshToken(
                user_id=user.id,
                token_hash=hash_token(refresh),
                expires_at=expires_at,
            )
        )
        await self.db.commit()
        return TokenResponse(
            access_token=access,
            refresh_token=refresh,
            token_type="Bearer",
            expires_in_seconds=settings.jwt_access_minutes * 60,
        )

    async def register(self, request: RegisterRequest) -> TokenResponse:
        """Registers a new user and returns initial auth tokens."""
        email = request.email.strip().lower()
        existing = await self.db.execute(select(User).where(User.email == email))
        if existing.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        user = User(
            email=email,
            password_hash=hash_password(request.password),
            language=request.language or "en",
            plan="free",
        )
        self.db.add(user)
        await self.db.flush()
        return await self._issue_tokens(user)

    async def login(self, request: LoginRequest) -> TokenResponse:
        """Verifies credentials and issues access + refresh tokens."""
        email = request.email.strip().lower()
        result = await self.db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if not user or not verify_password(request.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )
        return await self._issue_tokens(user)

    async def refresh_tokens(self, refresh_token: str) -> TokenResponse:
        """Rotates a valid refresh token and issues new access and refresh tokens."""
        payload = verify_jwt_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token.",
            )

        try:
            user_id = uuid.UUID(str(payload.get("sub")))
        except (ValueError, TypeError) as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token subject.",
            ) from exc

        token_digest = hash_token(refresh_token)
        now = datetime.now(timezone.utc)
        stmt = select(RefreshToken).where(
            RefreshToken.user_id == user_id,
            RefreshToken.token_hash == token_digest,
            RefreshToken.expires_at > now,
        )
        stored = (await self.db.execute(stmt)).scalar_one_or_none()
        if not stored:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token has been revoked or expired.",
            )

        user = (
            await self.db.execute(select(User).where(User.id == user_id))
        ).scalar_one_or_none()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found.",
            )

        await self.db.delete(stored)
        await self.db.flush()
        return await self._issue_tokens(user)

    async def logout(self, user_id: str) -> None:
        """Revokes all refresh tokens for a user session."""
        user_uuid = uuid.UUID(user_id)
        await self.db.execute(
            delete(RefreshToken).where(RefreshToken.user_id == user_uuid)
        )
        await self.db.commit()
