"""
Subscription tiers, entitlements, and payment processing service.
# DEFERRED: paid
"""
import uuid
from typing import Any, Dict, List

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.billing import PlanDto, SubscriptionCreate

# DEFERRED: paid - Paid billing is deferred. Entitlements default to free tier.

class SubscriptionService:
    """Subscription and entitlement service."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_plans(self) -> List[PlanDto]:
        """Returns subscription plans. Currently all users are on free tier."""
        return [
            PlanDto(
                id="free",
                name="Free Community Tier",
                price_cents=0,
                currency="USD",
                features=[
                    "Unlimited birth charts",
                    "Dasha & Transit timeline",
                    "Classical AI Astrologer (offline / free tier)",
                    "Panchang & Matching"
                ]
            )
        ]

    async def create_subscription(self, user_id: uuid.UUID, data: SubscriptionCreate) -> Dict[str, Any]:
        """
        Initializes a paid checkout session.
        # DEFERRED: paid
        """
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Payments are deferred"
        )

    async def handle_payment_webhook(self, provider: str, payload: Dict[str, Any]) -> None:
        """
        Processes asynchronous webhook from payment gateway.
        # DEFERRED: paid
        """
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Payments are deferred"
        )

    async def get_user_plan(self, user_id: uuid.UUID) -> str:
        """All users are automatically assigned to the free plan."""
        return "free"
