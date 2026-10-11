"""
Payment gateway asynchronous webhook ingestion.
# DEFERRED: paid
"""
from typing import Any, Dict
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.deps import get_db
from app.services.subscription_service import SubscriptionService

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])

# DEFERRED: paid - Payment gateway webhook handling is deferred in free-tier mode

@router.post("/payment")
async def handle_payment_webhook(
    payload: Dict[str, Any],
    x_webhook_provider: str = Header("generic"),
    db: AsyncSession = Depends(get_db)
):
    """
    Processes recurring billing, successful charges, and subscription cancellations.
    # DEFERRED: paid
    """
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Payments are deferred"
    )
