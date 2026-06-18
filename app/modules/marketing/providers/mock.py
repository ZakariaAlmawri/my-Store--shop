"""
Mock Messaging Provider for development and testing.
Always returns success with a fake message ID.
"""

import uuid
from app.modules.marketing.providers import MessagingProvider


class MockProvider(MessagingProvider):
    """Mock provider that simulates successful message delivery."""

    def __init__(self, config: dict = None):
        self.config = config or {}

    async def send_sms(self, to: str, message: str, sender_id: str = None) -> dict:
        """Simulate sending an SMS — always succeeds."""
        return {
            "success": True,
            "message_id": f"mock_sms_{uuid.uuid4().hex[:12]}",
            "error": None
        }

    async def send_whatsapp(self, to: str, template_name: str, template_params: dict = None) -> dict:
        """Simulate sending a WhatsApp message — always succeeds."""
        return {
            "success": True,
            "message_id": f"mock_wa_{uuid.uuid4().hex[:12]}",
            "error": None
        }

    async def get_balance(self) -> dict:
        """Mock balance — unlimited."""
        return {
            "sms_balance": 999999,
            "whatsapp_balance": 999999
        }
