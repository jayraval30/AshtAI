"""
Vedic daily almanac (Panchang) service.
Resolves places offline, invokes app.engine.panchang, and caches per (date, place).
"""
from __future__ import annotations

import json
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache_get, cache_set
from app.engine.panchang import compute_panchang
from app.schemas.panchang import PanchangRequest, PanchangResponse
from app.services.place_service import PlaceService


class PanchangService:
    """Service layer for public daily Panchang calculation and caching."""

    def __init__(self, db: Optional[AsyncSession] = None):
        self.db = db
        self.place_service = PlaceService(db=db)

    async def get_panchang(self, request: PanchangRequest) -> PanchangResponse:
        """Resolves place, checks day+place cache, and computes Panchang via pure-math engine."""
        resolved = await self.place_service.resolve_place(
            place_id=request.place_id,
            place_query=request.place,
        )
        cache_key = (
            f"panchang:v2:{request.date.isoformat()}:{resolved.id}:"
            f"{round(resolved.lat, 4)}:{round(resolved.lon, 4)}"
        )

        cached_raw = await cache_get(cache_key)
        if cached_raw:
            try:
                payload = json.loads(cached_raw) if isinstance(cached_raw, str) else cached_raw
                payload["cached"] = True
                return PanchangResponse.model_validate(payload)
            except Exception:
                pass

        try:
            computed = compute_panchang(
                target_date=request.date,
                lat=resolved.lat,
                lon=resolved.lon,
                tz_name=resolved.timezone,
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        response = PanchangResponse(
            date=computed["date"],
            place_id=resolved.id,
            place=resolved.name,
            lat=resolved.lat,
            lon=resolved.lon,
            timezone=computed["timezone"],
            sunrise=computed["sunrise"],
            sunset=computed["sunset"],
            moonrise=computed["moonrise"],
            moonset=computed["moonset"],
            vara=computed["vara"],
            tithi=computed["tithi"],
            nakshatra=computed["nakshatra"],
            yoga=computed["yoga"],
            karana=computed["karana"],
            moon_sign=computed["moon_sign"],
            rahu_kalam=computed["rahu_kalam"],  # type: ignore[arg-type]
            gulika_kalam=computed["gulika_kalam"],  # type: ignore[arg-type]
            yamaganda=computed["yamaganda"],  # type: ignore[arg-type]
            abhijit_muhurta=computed["abhijit_muhurta"],  # type: ignore[arg-type]
            brahma_muhurta=computed["brahma_muhurta"],  # type: ignore[arg-type]
            vijaya_muhurta=computed["vijaya_muhurta"],  # type: ignore[arg-type]
            godhuli_muhurta=computed["godhuli_muhurta"],  # type: ignore[arg-type]
            nishita_muhurta=computed["nishita_muhurta"],  # type: ignore[arg-type]
            dur_muhurtam=computed["dur_muhurtam"],  # type: ignore[arg-type]
            bhadra=computed["bhadra"],  # type: ignore[arg-type]
            ravi_yoga=computed["ravi_yoga"],  # type: ignore[arg-type]
            sarvartha_siddhi_yoga=computed["sarvartha_siddhi_yoga"],  # type: ignore[arg-type]
            chandrabalam=computed["chandrabalam"],
            tarabalam=computed["tarabalam"],
            pada_changes=computed["pada_changes"],  # type: ignore[arg-type]
            cached=False,
        )
        await cache_set(cache_key, response.model_dump_json(), ttl_seconds=86400)
        return response
