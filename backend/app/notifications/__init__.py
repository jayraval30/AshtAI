"""
Notification providers package.
Factory resolver selects provider based on NOTIFY_PROVIDER setting.
"""
from typing import Optional

from app.config import settings
from app.notifications.email import EmailNotificationProvider
from app.notifications.interface import BaseNotificationProvider
from app.notifications.none import NoneNotificationProvider
from app.notifications.telegram import TelegramNotificationProvider


def get_notification_provider(provider_name: Optional[str] = None) -> BaseNotificationProvider:
    name = (provider_name or settings.notify_provider).lower()
    if name == "email":
        return EmailNotificationProvider()
    elif name == "telegram":
        return TelegramNotificationProvider()
    return NoneNotificationProvider()
