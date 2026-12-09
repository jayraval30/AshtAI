"""
Prediction retrieval and real-world outcome feedback endpoints.
"""
import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.schemas.prediction import OutcomeReportCreate, PredictionRead
from app.schemas.user import UserRead
from app.services.prediction_service import PredictionService

router = APIRouter(prefix="/predictions", tags=["Predictions"])

# TODO: Add export formatting for individual readings

@router.get("", response_model=List[PredictionRead])
async def list_predictions(
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Lists past predictions for authenticated user."""
    service = PredictionService(db)
    return await service.get_predictions(current_user.id)

@router.get("/{id}", response_model=PredictionRead)
async def get_prediction(
    id: uuid.UUID,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Retrieves full prediction reading with supporting evidence and citations."""
    service = PredictionService(db)
    prediction = await service.get_prediction_by_id(id, current_user.id)
    if not prediction:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prediction not found")
    return prediction

@router.post("/{id}/outcome")
async def report_outcome(
    id: uuid.UUID,
    outcome: OutcomeReportCreate,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Records real-world outcome feedback to evaluate astrological accuracy."""
    service = PredictionService(db)
    await service.submit_outcome(id, outcome)
    return {"message": "Outcome reported successfully."}
