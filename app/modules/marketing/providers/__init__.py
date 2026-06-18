"""
Messaging Provider Interface.

All SMS/WhatsApp providers must implement MessagingProvider.
To add a new provider (e.g., Unifonic, Twilio, 4Jawaly):
  1. Create a new file in this directory (e.g., unifonic.py)
  2. Implement the MessagingProvider abstract class
  3. Register it in get_provider()
"""

from abc import ABC, abstractmethod
from typing import Optional


class MessagingProvider(ABC):
    """Abstract base class for all messaging providers."""

    @abstractmethod
    async def send_sms(self, to: str, message: str, sender_id: str = None) -> dict:
        """
        Send an SMS message.
        Returns: {"success": bool, "message_id": str | None, "error": str | None}
        """
        pass

    @abstractmethod
    async def send_whatsapp(self, to: str, template_name: str, template_params: dict = None) -> dict:
        """
        Send a WhatsApp template message.
        Returns: {"success": bool, "message_id": str | None, "error": str | None}
        """
        pass

    @abstractmethod
    async def get_balance(self) -> dict:
        """
        Get current provider account balance.
        Returns: {"sms_balance": int | None, "whatsapp_balance": int | None}
        """
        pass


from .mock import MockProvider
from .unifonic import UnifonicProvider
from .twilio import TwilioProvider

def get_provider(provider_name: str, config: dict) -> MessagingProvider:
    """Factory function to get a provider by name."""
    if provider_name == "unifonic":
        return UnifonicProvider(config)
    elif provider_name == "twilio":
        return TwilioProvider(config)
    else:
        return MockProvider()
