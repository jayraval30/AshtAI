"""
Subscription tiers, entitlements, and payment processing service.
"""
import uuid
from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.schemas.billing import PlanDto, SubscriptionCreate
from app.models.subscription import Subscription, Entitlement, PaymentRef

# TODO: Connect with payment gateway (Stripe/Razorpay) and update user entitlements

class SubscriptionService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_plans(self) -> List[PlanDto]:
        """Returns public subscription plans."""
        return [
            PlanDto(
                id="free",
                name="Free Tier",
                price_cents=0,
                currency="USD",
                features=["Basic birth chart", "Daily Panchang", "3 AI questions/month"]
            ),
            PlanDto(
                id="pro",
                name="Pro Astrologer Tier",
                price_cents=1500,
                currency="USD",
                features=["Unlimited charts", "Complete Dasha timeline", "Full AI consultation", "Matching"]
            )
        ]

    async def create_subscription(self, user_id: uuid.UUID, data: SubscriptionCreate) -> Dict[str, Any]:
        """Initializes a subscription for user."""
        # TODO: Call payment provider and persist subscription
        return {"subscription_id": "sub_mock_123", "status": "active"}

    async def handle_payment_webhook(self, provider: str, payload: Dict[str, Any]) -> None:
        """Processes asynchronous webhook from payment gateway."""
        # TODO: Verify webhook signature and update user plan in DB
        pass
