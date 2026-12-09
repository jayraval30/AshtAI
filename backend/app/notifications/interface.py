"""
Notification Provider Base Interface.
Provides swappable contract for asynchronous notifications and alerts.
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class BaseNotificationProvider(ABC):
    """Abstract base class for notification dispatchers."""

    @abstractmethod
    async def send_message(self, recipient: str, title: str, body: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Sends an alert or message to the target recipient.
        Returns True if dispatched successfully, False otherwise.
        """
        pass
