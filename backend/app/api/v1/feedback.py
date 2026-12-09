"""
User reading feedback and satisfaction ratings endpoint.
"""
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.schemas.prediction import FeedbackCreate
from app.schemas.user import UserRead
from app.services.prediction_service import PredictionService

router = APIRouter(prefix="/feedback", tags=["Feedback"])

# TODO: Connect with customer support alert trigger on low ratings

@router.post("")
async def submit_feedback(
    feedback: FeedbackCreate,
    prediction_id: uuid.UUID = Query(..., description="ID of prediction being rated"),
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Submits star rating and qualitative feedback for a prediction reading."""
    service = PredictionService(db)
    await service.submit_feedback(prediction_id, feedback)
    return {"message": "Feedback submitted successfully."}
