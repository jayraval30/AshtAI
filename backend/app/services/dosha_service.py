"""
Doshas computation and caching service.

Enforces owner-scoped profile access via ChartService, computes Mangal,
Kaal Sarp, and Sade Sati + Shani Dhaiya via the pure-math engine, and
caches deterministic results keyed by chart hash, engine version, and date.
"""
from __future__ import annotations

import json
import uuid
from datetime import date, datetime, timezone
from typing import Optional
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache_get, cache_set
from app.engine.doshas import compute_chart_hash, compute_doshas
from app.engine.version import ENGINE_VERSION
from app.models.birth_profile import BirthProfile
from app.schemas.doshas import DoshasResponse
from app.services.chart_service import ChartService


class DoshaService:
    """Service layer for profile-scoped deterministic Dosha evaluation and caching."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def _resolve_default_date(
        self, profile_id: uuid.UUID, user_id: uuid.UUID
    ) -> date:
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

    @staticmethod
    def build_cache_key(chart_hash: str, target_date: date) -> str:
        return f"doshas:{ENGINE_VERSION}:{chart_hash}:{target_date.isoformat()}"

    async def get_or_compute_doshas(
        self,
        profile_id: uuid.UUID,
        user_id: uuid.UUID,
        target_date: Optional[date] = None,
    ) -> DoshasResponse:
        """Compute or return cached Doshas for an owned profile on *target_date*."""
        chart_service = ChartService(self.db)
        snapshot = await chart_service.get_or_compute_for_profile(profile_id, user_id)

        effective_date = target_date or await self._resolve_default_date(
            profile_id, user_id
        )
        chart_hash = compute_chart_hash(snapshot.chart_data)
        cache_key = self.build_cache_key(chart_hash, effective_date)

        cached_raw = await cache_get(cache_key)
        if cached_raw:
            try:
                payload = (
                    json.loads(cached_raw)
                    if isinstance(cached_raw, str)
                    else cached_raw
                )
                payload["profile_id"] = str(profile_id)
                payload["chart_snapshot_id"] = str(snapshot.id)
                payload["cached"] = True
                return DoshasResponse.model_validate(payload)
            except Exception:
                pass

        computed = compute_doshas(
            snapshot.chart_data,
            target_date=effective_date,
        )
        response = DoshasResponse(
            profile_id=profile_id,
            chart_snapshot_id=snapshot.id,
            cached=False,
            computed_at=datetime.now(timezone.utc),
            **computed,
        )
        await cache_set(cache_key, response.model_dump_json(), ttl_seconds=86400)
        return response
