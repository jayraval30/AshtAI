"""
Daily Transit Horoscope Service.
Coordinates owner-scoped snapshot loading, DB caching keyed by
(profile_id, date, language, prompt_version), shared hourly rate limiting,
and the grounded DailyReadingOrchestrator.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Optional
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.pipeline.daily import DAILY_PROMPT_VERSION, DailyReadingOrchestrator
from app.ai.pipeline.orchestrator import LLMServiceUnavailableError
from app.ai.pipeline.translate import normalize_lang
from app.config import settings
from app.core.rate_limit import increment_rate_limit, peek_rate_limit
from app.models.birth_profile import BirthProfile
from app.models.daily_reading import DailyReading
from app.schemas.daily import DailyReadingResponse
from app.services.chart_service import ChartService


class DailyService:
    """Service layer for generating and caching daily Gochara readings."""

    def __init__(
        self,
        db: AsyncSession,
        orchestrator: Optional[DailyReadingOrchestrator] = None,
    ):
        self.db = db
        self.orchestrator = orchestrator or DailyReadingOrchestrator()

    async def _resolve_default_date(self, profile_id: uuid.UUID, user_id: uuid.UUID) -> date:
        stmt = select(BirthProfile.timezone).where(
            BirthProfile.id == profile_id,
            BirthProfile.user_id == user_id,
        )
        tz_name = (await self.db.execute(stmt)).scalar_one_or_none()
        if tz_name:
            try:
                return datetime.now(ZoneInfo(tz_name)).date()
            except Exception:
                pass
        return datetime.now(timezone.utc).date()

    async def _find_cached(
        self,
        profile_id: uuid.UUID,
        snapshot_id: uuid.UUID,
        target_date: date,
        lang: str,
    ) -> Optional[DailyReading]:
        stmt = select(DailyReading).where(
            DailyReading.profile_id == profile_id,
            DailyReading.reading_date == target_date,
            DailyReading.language == lang,
            DailyReading.prompt_version == DAILY_PROMPT_VERSION,
        )
        row = (await self.db.execute(stmt)).scalar_one_or_none()
        if row is not None and not row.is_fallback and row.chart_snapshot_id == snapshot_id:
            return row
        return None

    @staticmethod
    def _row_to_response(row: DailyReading, *, cached: bool) -> DailyReadingResponse:
        return DailyReadingResponse(
            reading_id=row.id,
            profile_id=row.profile_id,
            chart_snapshot_id=row.chart_snapshot_id,
            date=row.reading_date,
            language=row.language,  # type: ignore[arg-type]
            prompt_version=row.prompt_version,
            transits=row.transits_json.get("transits", {}),
            cached=cached,
            is_fallback=row.is_fallback,
            created_at=row.created_at,
            **row.reading_json,
        )

    async def get_cached_daily(
        self,
        profile_id: uuid.UUID,
        user_id: uuid.UUID,
        target_date: Optional[date] = None,
        language: str = "en",
    ) -> Optional[DailyReadingResponse]:
        lang = normalize_lang(language)
        chart_service = ChartService(self.db)
        try:
            snapshot = await chart_service.get_latest_for_profile(profile_id, user_id)
        except HTTPException as exc:
            if exc.status_code == status.HTTP_404_NOT_FOUND and "snapshot" in str(exc.detail).lower():
                return None
            raise

        effective_date = target_date or await self._resolve_default_date(profile_id, user_id)
        row = await self._find_cached(profile_id, snapshot.id, effective_date, lang)
        if row is None:
            return None
        return self._row_to_response(row, cached=True)

    async def generate_daily(
        self,
        profile_id: uuid.UUID,
        user_id: uuid.UUID,
        target_date: Optional[date] = None,
        language: str = "en",
    ) -> DailyReadingResponse:
        snapshot = await ChartService(self.db).get_or_compute_for_profile(profile_id, user_id)
        lang = normalize_lang(language)
        effective_date = target_date or await self._resolve_default_date(profile_id, user_id)

        cached_row = await self._find_cached(profile_id, snapshot.id, effective_date, lang)
        if cached_row is not None:
            return self._row_to_response(cached_row, cached=True)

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
                    f"Rate limit exceeded: maximum {max_per_hour} readings per hour. "
                    "Please try again later."
                ),
            )

        try:
            content, transit_data, is_fallback, prompt_version = (
                await self.orchestrator.generate_daily(
                    natal_chart_data=snapshot.chart_data,
                    target_date=effective_date,
                    language=lang,
                )
            )
        except LLMServiceUnavailableError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc

        if max_per_hour > 0:
            await increment_rate_limit(key=rate_key, window_seconds=3600)

        content_dict = content.model_dump(mode="json")
        if is_fallback:
            return DailyReadingResponse(
                reading_id=uuid.uuid4(),
                profile_id=profile_id,
                chart_snapshot_id=snapshot.id,
                date=effective_date,
                language=lang,  # type: ignore[arg-type]
                prompt_version=prompt_version,
                transits=transit_data.get("transits", {}),
                cached=False,
                is_fallback=True,
                created_at=datetime.now(timezone.utc),
                **content_dict,
            )

        insert_stmt = (
            pg_insert(DailyReading)
            .values(
                user_id=user_id,
                profile_id=profile_id,
                chart_snapshot_id=snapshot.id,
                reading_date=effective_date,
                language=lang,
                prompt_version=prompt_version,
                reading_json=content_dict,
                transits_json=transit_data,
                is_fallback=False,
            )
            .on_conflict_do_update(
                constraint="uq_daily_readings_cache_key",
                set_={
                    "chart_snapshot_id": snapshot.id,
                    "reading_json": content_dict,
                    "transits_json": transit_data,
                    "is_fallback": False,
                },
            )
        )
        await self.db.execute(insert_stmt)
        await self.db.commit()

        saved_row = await self._find_cached(profile_id, snapshot.id, effective_date, lang)
        assert saved_row is not None
        return self._row_to_response(saved_row, cached=False)
