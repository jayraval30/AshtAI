"""
Birth chart calculation and immutable snapshot retrieval endpoints.
"""
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.deps import get_db, get_current_user
from app.schemas.user import UserRead
from app.schemas.chart import ChartCalculateRequest, ChartSnapshotRead
from app.services.chart_service import ChartService

router = APIRouter(prefix="/charts", tags=["Charts"])

# TODO: Cache computed charts in Redis keyed by profile_id and engine_version

@router.post("", response_model=ChartSnapshotRead)
async def calculate_chart(
    request: ChartCalculateRequest,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Calculates planetary positions and creates an immutable chart snapshot."""
    service = ChartService(db)
    return await service.calculate_and_snapshot(request)

@router.get("/{id}", response_model=ChartSnapshotRead)
async def get_chart(
    id: uuid.UUID,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Retrieves an immutable chart snapshot by ID."""
    service = ChartService(db)
    snapshot = await service.get_snapshot_by_id(id)
    if not snapshot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chart snapshot not found")
    return snapshot
