"""
No-Op Notification Provider.
Default provider for Astro Platform; silently accepts and logs notifications.
"""
import logging
from typing import Any, Dict, Optional

from app.notifications.interface import BaseNotificationProvider

logger = logging.getLogger(__name__)

class NoneNotificationProvider(BaseNotificationProvider):
    """Silent no-op notification provider."""

    async def send_message(self, recipient: str, title: str, body: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        logger.debug("[Notification:none] Recipient: %s, Title: %s, Body: %s", recipient, title, body)
        return True
