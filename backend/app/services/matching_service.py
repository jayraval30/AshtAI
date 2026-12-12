"""
Kundli matching (Ashtakoota + Manglik + optional AI narrative) service.
Enforces owner-scoping on both birth profiles, caches deterministic matching
and AI narratives in PostgreSQL, and uses MatchingNarrativeOrchestrator when requested.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.pipeline.matching import (
    MATCHING_PROMPT_VERSION,
    MatchingNarrativeOrchestrator,
)
from app.ai.pipeline.orchestrator import LLMServiceUnavailableError
from app.ai.pipeline.translate import normalize_lang
from app.ai.schemas.matching import MatchingNarrativeContent
from app.config import settings
from app.core.rate_limit import increment_rate_limit, peek_rate_limit
from app.engine.ashtakoota import compute_kundli_match
from app.engine.version import ENGINE_VERSION
from app.models.matching import MatchResult
from app.schemas.matching import MatchingRequest, MatchingResponse
from app.services.chart_service import ChartService

_BASE_PROMPT_KEY = "base"


class MatchingService:
    """Service layer for owner-scoped Kundli matching and caching."""

    def __init__(
        self,
        db: AsyncSession,
        orchestrator: Optional[MatchingNarrativeOrchestrator] = None,
    ):
        self.db = db
        self.orchestrator = orchestrator or MatchingNarrativeOrchestrator()

    async def _find_cached(
        self,
        snapshot_a_id: uuid.UUID,
        snapshot_b_id: uuid.UUID,
        language: str,
        prompt_version: str,
    ) -> Optional[MatchResult]:
        stmt = select(MatchResult).where(
            MatchResult.snapshot_a_id == snapshot_a_id,
            MatchResult.snapshot_b_id == snapshot_b_id,
            MatchResult.engine_version == ENGINE_VERSION,
            MatchResult.language == language,
            MatchResult.prompt_version == prompt_version,
        )
        row = (await self.db.execute(stmt)).scalar_one_or_none()
        if row is not None and not row.is_fallback:
            return row
        return None

    @staticmethod
    def _strip_factors(match_result: Dict[str, Any]) -> Dict[str, Any]:
        return {
            k: v
            for k, v in match_result.items()
            if k not in ("factors", "factor_ids")
        }

    async def calculate_compatibility(
        self,
        request: MatchingRequest,
        user_id: uuid.UUID,
    ) -> MatchingResponse:
        """Compute or return cached Ashtakoota + Manglik match for two owned profiles."""
        lang = normalize_lang(request.language)
        chart_service = ChartService(self.db)

        # Verify ownership of BOTH profiles (404 if missing or owned by another user)
        profile_a = await chart_service._get_owned_profile(request.profile_a_id, user_id)
        profile_b = await chart_service._get_owned_profile(request.profile_b_id, user_id)

        snapshot_a = await chart_service.get_or_compute_for_profile(
            request.profile_a_id, user_id
        )
        snapshot_b = await chart_service.get_or_compute_for_profile(
            request.profile_b_id, user_id
        )

        # 1. If narrative is requested, check full narrative cache first
        if request.include_narrative:
            cached_narr = await self._find_cached(
                snapshot_a.id, snapshot_b.id, lang, MATCHING_PROMPT_VERSION
            )
            if cached_narr is not None and cached_narr.narrative_json is not None:
                return MatchingResponse(
                    match_id=cached_narr.id,
                    profile_a_id=profile_a.id,
                    profile_b_id=profile_b.id,
                    profile_a_name=profile_a.name,
                    profile_b_name=profile_b.name,
                    snapshot_a_id=snapshot_a.id,
                    snapshot_b_id=snapshot_b.id,
                    engine_version=cached_narr.engine_version,
                    language=lang,  # type: ignore[arg-type]
                    cached=True,
                    narrative=MatchingNarrativeContent.model_validate(cached_narr.narrative_json),
                    narrative_cached=True,
                    is_fallback=False,
                    prompt_version=cached_narr.prompt_version,
                    created_at=cached_narr.created_at,
                    **self._strip_factors(cached_narr.result_json),
                )

        # 2. Check base deterministic cache (for both include_narrative=False and narrative miss)
        cached_base = await self._find_cached(
            snapshot_a.id, snapshot_b.id, lang, _BASE_PROMPT_KEY
        )
        if cached_base is not None:
            computed_full = compute_kundli_match(snapshot_a.chart_data, snapshot_b.chart_data)
            base_row = cached_base
            base_cached = True
        else:
            computed_full = compute_kundli_match(snapshot_a.chart_data, snapshot_b.chart_data)
            base_payload = self._strip_factors(computed_full)
            insert_base = (
                pg_insert(MatchResult)
                .values(
                    user_id=user_id,
                    profile_a_id=profile_a.id,
                    profile_b_id=profile_b.id,
                    snapshot_a_id=snapshot_a.id,
                    snapshot_b_id=snapshot_b.id,
                    engine_version=ENGINE_VERSION,
                    language=lang,
                    prompt_version=_BASE_PROMPT_KEY,
                    result_json=base_payload,
                    narrative_json=None,
                    is_fallback=False,
                )
                .on_conflict_do_update(
                    constraint="uq_match_results_cache_key",
                    set_={
                        "result_json": base_payload,
                        "is_fallback": False,
                    },
                )
            )
            await self.db.execute(insert_base)
            await self.db.commit()
            base_row = await self._find_cached(
                snapshot_a.id, snapshot_b.id, lang, _BASE_PROMPT_KEY
            )
            base_cached = False

        if not request.include_narrative:
            assert base_row is not None
            return MatchingResponse(
                match_id=base_row.id,
                profile_a_id=profile_a.id,
                profile_b_id=profile_b.id,
                profile_a_name=profile_a.name,
                profile_b_name=profile_b.name,
                snapshot_a_id=snapshot_a.id,
                snapshot_b_id=snapshot_b.id,
                engine_version=ENGINE_VERSION,
                language=lang,  # type: ignore[arg-type]
                cached=base_cached,
                narrative=None,
                narrative_cached=False,
                is_fallback=False,
                prompt_version=None,
                created_at=base_row.created_at,
                **base_row.result_json,
            )

        # 3. Generate optional AI narrative using ONLY computed matching factors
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
            narrative_content, is_fallback, prompt_version = (
                await self.orchestrator.generate_narrative(
                    match_result=computed_full,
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

        base_payload = self._strip_factors(computed_full)
        narrative_dict = narrative_content.model_dump(mode="json")

        if is_fallback:
            return MatchingResponse(
                match_id=uuid.uuid4(),
                profile_a_id=profile_a.id,
                profile_b_id=profile_b.id,
                profile_a_name=profile_a.name,
                profile_b_name=profile_b.name,
                snapshot_a_id=snapshot_a.id,
                snapshot_b_id=snapshot_b.id,
                engine_version=ENGINE_VERSION,
                language=lang,  # type: ignore[arg-type]
                cached=base_cached,
                narrative=narrative_content,
                narrative_cached=False,
                is_fallback=True,
                prompt_version=prompt_version,
                created_at=datetime.now(timezone.utc),
                **base_payload,
            )

        insert_narr = (
            pg_insert(MatchResult)
            .values(
                user_id=user_id,
                profile_a_id=profile_a.id,
                profile_b_id=profile_b.id,
                snapshot_a_id=snapshot_a.id,
                snapshot_b_id=snapshot_b.id,
                engine_version=ENGINE_VERSION,
                language=lang,
                prompt_version=prompt_version,
                result_json=base_payload,
                narrative_json=narrative_dict,
                is_fallback=False,
            )
            .on_conflict_do_update(
                constraint="uq_match_results_cache_key",
                set_={
                    "result_json": base_payload,
                    "narrative_json": narrative_dict,
                    "is_fallback": False,
                },
            )
        )
        await self.db.execute(insert_narr)
        await self.db.commit()

        saved_row = await self._find_cached(
            snapshot_a.id, snapshot_b.id, lang, prompt_version
        )
        assert saved_row is not None
        return MatchingResponse(
            match_id=saved_row.id,
            profile_a_id=profile_a.id,
            profile_b_id=profile_b.id,
            profile_a_name=profile_a.name,
            profile_b_name=profile_b.name,
            snapshot_a_id=snapshot_a.id,
            snapshot_b_id=snapshot_b.id,
            engine_version=saved_row.engine_version,
            language=lang,  # type: ignore[arg-type]
            cached=False,
            narrative=narrative_content,
            narrative_cached=False,
            is_fallback=False,
            prompt_version=saved_row.prompt_version,
            created_at=saved_row.created_at,
            **saved_row.result_json,
        )
