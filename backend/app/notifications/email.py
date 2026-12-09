"""
Free Email Notification Provider Stub.
Dispatches transactional emails via local SMTP or logs them for local development.
"""
import logging
from typing import Any, Dict, Optional

from app.notifications.interface import BaseNotificationProvider

logger = logging.getLogger(__name__)

class EmailNotificationProvider(BaseNotificationProvider):
    """Free email notification provider."""

    async def send_message(self, recipient: str, title: str, body: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        # Local development / free tier stub: logs email dispatch
        logger.info("[Notification:email] To: %s | Subject: %s | Body: %s", recipient, title, body)
        return True
