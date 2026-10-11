"""
AI Astrologer consultation and chat endpoints.
"""
import uuid
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.deps import get_db, get_current_user
from app.schemas.user import UserRead
from app.schemas.ask import AskQuestionRequest, AskQuestionResponse
from app.services.prediction_service import PredictionService

router = APIRouter(tags=["AI Astrologer"])

# TODO: Enforce question entitlements per subscription plan

@router.post("/ask", response_model=AskQuestionResponse)
async def ask_astrologer(
    request: AskQuestionRequest,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Executes the explainable 9-step prediction pipeline for an astrological question."""
    service = PredictionService(db)
    return await service.ask_question(current_user.id, request)

@router.get("/chat/sessions", response_model=List[Dict[str, Any]])
async def list_chat_sessions(
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Lists conversation sessions for current user."""
    # TODO: Query chat_sessions table via service
    return []

@router.get("/chat/sessions/{id}", response_model=Dict[str, Any])
async def get_chat_session(
    id: uuid.UUID,
    current_user: UserRead = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Retrieves conversation history for a specific chat session."""
    # TODO: Query chat_messages table via service
    return {"id": str(id), "title": "Career Reading", "messages": []}
