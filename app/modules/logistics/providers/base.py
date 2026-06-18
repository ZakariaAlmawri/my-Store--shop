from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

class ShippingProvider(ABC):
    """
    Base interface for Third-Party Logistics (3PL) integrations.
    All specific provider integrations (Aramex, SMSA, etc.) must implement this interface.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize with provider-specific configuration (API keys, account numbers, etc.)
        """
        self.config = config

    @abstractmethod
    async def create_shipment(self, order_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new shipment (AWB) with the provider.
        Returns a dictionary containing tracking info, AWB number, label URL, etc.
        """
        pass

    @abstractmethod
    async def track_shipment(self, awb_number: str) -> Dict[str, Any]:
        """
        Get tracking updates for a specific AWB.
        Returns the current status and history.
        """
        pass

    @abstractmethod
    async def get_rates(self, origin: Dict[str, str], destination: Dict[str, str], weight: float) -> Optional[float]:
        """
        (Optional) Fetch dynamic rates directly from the provider API if supported.
        Return None if not supported or failed.
        """
        pass
