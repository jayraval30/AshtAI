"""
Birth chart endpoints.

- POST /charts/preview — public, stateless calculation
- POST /profiles/{id}/chart — compute & cache ChartSnapshot for an owned profile
- GET /profiles/{id}/chart — retrieve latest ChartSnapshot for an owned profile
- POST /charts, GET /charts/{id} — snapshot endpoints by ID
"""
from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.engine.schemas.chart import ChartInput, ChartResult
from app.schemas.chart import ChartCalculateRequest, ChartSnapshotRead, VargasResponse
from app.schemas.user import UserRead
from app.services.chart_service import ChartService, compute_chart

router = APIRouter(prefix="/charts", tags=["Charts"])
profile_chart_router = APIRouter(prefix="/profiles", tags=["Charts"])


@router.post(
    "/preview",
    response_model=ChartResult,
    summary="Compute a birth chart without saving (stateless, public)",
    description=(
        "Calculates a full Vedic birth chart — planets, houses, D1, D9, "
        "and Vimshottari dasha — without requiring authentication or "
        "persisting the result.  Returns 422 for invalid input and 400 for "
        "polar latitudes."
    ),
)
def preview_chart(inp: ChartInput) -> ChartResult:
    """Public, stateless birth chart calculation endpoint."""
    try:
        return compute_chart(inp)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@profile_chart_router.post("/{id}/chart", response_model=ChartSnapshotRead)
async def compute_profile_chart(
    id: uuid.UUID,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Computes chart via engine and stores a ChartSnapshot (or returns cached)."""
    service = ChartService(db)
    return await service.get_or_compute_for_profile(id, current_user.id)


@profile_chart_router.get("/{id}/chart", response_model=ChartSnapshotRead)
async def get_profile_chart(
    id: uuid.UUID,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Returns the latest ChartSnapshot for an owned birth profile."""
    service = ChartService(db)
    return await service.get_latest_for_profile(id, current_user.id)


@profile_chart_router.get("/{id}/vargas", response_model=VargasResponse)
async def get_profile_vargas(
    id: uuid.UUID,
    codes: Optional[str] = Query(
        None,
        description="Comma-separated varga codes (e.g. D9,D10). Defaults to all 16.",
    ),
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Returns Shodashvarga (16 divisional charts) for an owned birth profile."""
    parsed_codes = [c.strip() for c in codes.split(",")] if codes else None
    service = ChartService(db)
    return await service.get_vargas_for_profile(id, current_user.id, parsed_codes)


@router.post("", response_model=ChartSnapshotRead)
async def calculate_chart(
    request: ChartCalculateRequest,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Calculates planetary positions and creates or returns a chart snapshot."""
    service = ChartService(db)
    return await service.calculate_and_snapshot(request, current_user.id)


@router.get("/{id}", response_model=ChartSnapshotRead)
async def get_chart(
    id: uuid.UUID,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Retrieves an immutable chart snapshot by ID."""
    service = ChartService(db)
    snapshot = await service.get_snapshot_by_id(id, current_user.id)
    if not snapshot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Chart snapshot not found"
        )
    return snapshot
