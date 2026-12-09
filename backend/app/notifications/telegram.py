"""
Free Telegram Bot Notification Provider Stub.
Dispatches alert digests via Telegram Bot API with zero service costs.
"""
import logging
from typing import Any, Dict, Optional

import httpx

from app.notifications.interface import BaseNotificationProvider

logger = logging.getLogger(__name__)

class TelegramNotificationProvider(BaseNotificationProvider):
    """Free Telegram notification provider using Bot API."""

    def __init__(self, bot_token: Optional[str] = None):
        self.bot_token = bot_token

    async def send_message(self, recipient: str, title: str, body: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        if not self.bot_token:
            logger.info("[Notification:telegram] (Mock) ChatId: %s | Title: %s | Body: %s", recipient, title, body)
            return True

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        text = f"*{title}*\n\n{body}"
        payload = {
            "chat_id": recipient,
            "text": text,
            "parse_mode": "Markdown"
        }
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(url, json=payload)
                return res.status_code == 200
        except Exception as e:
            logger.error("Failed to dispatch Telegram notification: %s", e)
            return False
