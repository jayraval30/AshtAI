"""
Chart Reading Service.
Coordinates owner-scoped snapshot loading, safety checks, per-user rate limiting,
database caching keyed by (chart_snapshot_id, language, focus, prompt_version),
and the grounded AI reading orchestrator.

Rate-limit quota is consumed ONLY by cache-miss requests that actually reach the
LLM provider and succeed (cache hits, pre-LLM validation errors, and Groq/upstream
503 failures do not consume quota).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.pipeline.compose import PROMPT_VERSION
from app.ai.pipeline.orchestrator import (
    ChartReadingOrchestrator,
    InvalidFocusError,
    LLMServiceUnavailableError,
    UnsafeRequestError,
)
from app.config import settings
from app.core.rate_limit import increment_rate_limit, peek_rate_limit
from app.models.chart_reading import ChartReading
from app.schemas.reading import ChartReadingRequest, ChartReadingResponse
from app.services.chart_service import ChartService


class ReadingService:
    """Service layer for generating and caching AI Vedic chart readings."""

    def __init__(
        self,
        db: AsyncSession,
        orchestrator: Optional[ChartReadingOrchestrator] = None,
    ):
        self.db = db
        self.orchestrator = orchestrator or ChartReadingOrchestrator()

    def _validate_inputs(self, focus: str, language: str) -> tuple[str, str]:
        try:
            return self.orchestrator.validate_request(focus=focus, language=language)
        except UnsafeRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc
        except InvalidFocusError as exc:
            raise HTTPException(
                status_code=getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422),
                detail=str(exc),
            ) from exc

    async def _find_cached_row(
        self,
        chart_snapshot_id: uuid.UUID,
        language: str,
        focus: str,
    ) -> Optional[ChartReading]:
        stmt = select(ChartReading).where(
            ChartReading.chart_snapshot_id == chart_snapshot_id,
            ChartReading.language == language,
            ChartReading.focus == focus,
            ChartReading.prompt_version == PROMPT_VERSION,
        )
        row = (await self.db.execute(stmt)).scalar_one_or_none()
        if row is not None and not row.is_fallback:
            return row
        return None

    @staticmethod
    def _row_to_response(
        row: ChartReading,
        profile_id: uuid.UUID,
        *,
        cached: bool,
    ) -> ChartReadingResponse:
        return ChartReadingResponse(
            reading_id=row.id,
            profile_id=profile_id,
            chart_snapshot_id=row.chart_snapshot_id,
            language=row.language,  # type: ignore[arg-type]
            focus=row.focus,  # type: ignore[arg-type]
            prompt_version=row.prompt_version,
            cached=cached,
            is_fallback=row.is_fallback,
            created_at=row.created_at,
            **row.reading_json,
        )

    async def get_cached_profile_reading(
        self,
        profile_id: uuid.UUID,
        user_id: uuid.UUID,
        language: str = "en",
        focus: str = "general",
    ) -> Optional[ChartReadingResponse]:
        """
        Returns a cached reading for (latest snapshot, language, focus) if present,
        or None if not yet generated. Never calls the LLM or consumes rate-limit quota.
        """
        normalized_focus, lang = self._validate_inputs(focus, language)
        chart_service = ChartService(self.db)
        try:
            snapshot = await chart_service.get_latest_for_profile(profile_id, user_id)
        except HTTPException as exc:
            # Owner check returns 404 "Profile not found"; missing snapshot returns "Chart snapshot not found..."
            if exc.status_code == status.HTTP_404_NOT_FOUND and "snapshot" in str(exc.detail).lower():
                return None
            raise

        cached_row = await self._find_cached_row(snapshot.id, lang, normalized_focus)
        if cached_row is None:
            return None
        return self._row_to_response(cached_row, profile_id, cached=True)

    async def generate_profile_reading(
        self,
        profile_id: uuid.UUID,
        user_id: uuid.UUID,
        request: ChartReadingRequest,
    ) -> ChartReadingResponse:
        """
        Generates or returns a cached grounded AI chart reading for an owned profile.
        """
        # 1. Verify profile ownership and retrieve stored ChartSnapshot (compute if absent)
        snapshot = await ChartService(self.db).get_or_compute_for_profile(
            profile_id, user_id
        )

        # 2. Enforce safety policy and focus validation before cache/quota/LLM
        normalized_focus, lang = self._validate_inputs(request.focus, request.language)

        # 3. Return cached DB reading when keyed match exists (does NOT consume quota)
        cached_row = await self._find_cached_row(snapshot.id, lang, normalized_focus)
        if cached_row is not None:
            return self._row_to_response(cached_row, profile_id, cached=True)

        # 4. Check per-user hourly rate limit BEFORE calling LLM (without incrementing yet)
        max_per_hour = settings.reading_rate_limit_per_hour
        rate_key = f"reading:{user_id}"
        allowed = await peek_rate_limit(
            key=rate_key,
            max_requests=max_per_hour,
            window_seconds=3600,
        )
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    f"Rate limit exceeded: maximum {max_per_hour} chart readings per hour. "
                    "Please try again later."
                ),
            )

        # 5. Execute grounded AI pipeline (Groq/upstream 503 errors do NOT consume quota)
        try:
            content, evidence, is_fallback, prompt_version = (
                await self.orchestrator.generate_reading(
                    chart_snapshot=snapshot.chart_data,
                    language=lang,
                    focus=normalized_focus,
                )
            )
        except LLMServiceUnavailableError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc

        # 6. Increment quota only after the LLM call succeeded
        if max_per_hour > 0:
            await increment_rate_limit(key=rate_key, window_seconds=3600)

        content_dict = content.model_dump(mode="json")

        # Do not persist deterministic fallbacks to cache so subsequent calls can retry LLM
        if is_fallback:
            return ChartReadingResponse(
                reading_id=uuid.uuid4(),
                profile_id=profile_id,
                chart_snapshot_id=snapshot.id,
                language=lang,  # type: ignore[arg-type]
                focus=normalized_focus,  # type: ignore[arg-type]
                prompt_version=prompt_version,
                cached=False,
                is_fallback=True,
                created_at=datetime.now(timezone.utc),
                **content_dict,
            )

        # 7. Persist validated reading in DB cache (race-safe on unique cache key)
        insert_stmt = (
            pg_insert(ChartReading)
            .values(
                user_id=user_id,
                profile_id=profile_id,
                chart_snapshot_id=snapshot.id,
                language=lang,
                focus=normalized_focus,
                prompt_version=prompt_version,
                reading_json=content_dict,
                evidence_json=evidence.model_dump(mode="json"),
                is_fallback=False,
            )
            .on_conflict_do_nothing(
                index_elements=[
                    "chart_snapshot_id",
                    "language",
                    "focus",
                    "prompt_version",
                ]
            )
        )
        await self.db.execute(insert_stmt)
        await self.db.commit()

        saved_row = await self._find_cached_row(snapshot.id, lang, normalized_focus)
        assert saved_row is not None
        return self._row_to_response(saved_row, profile_id, cached=False)
