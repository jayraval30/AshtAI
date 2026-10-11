"""
Payment gateway asynchronous webhook ingestion.
"""
from typing import Any, Dict
from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from app.deps import get_db
from app.services.subscription_service import SubscriptionService

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])

# TODO: Verify cryptographic signature from webhook headers

@router.post("/payment")
async def handle_payment_webhook(
    payload: Dict[str, Any],
    x_webhook_provider: str = Header("stripe"),
    db: AsyncSession = Depends(get_db)
):
    """Processes recurring billing, successful charges, and subscription cancellations."""
    service = SubscriptionService(db)
    await service.handle_payment_webhook(x_webhook_provider, payload)
    return {"status": "received"}
