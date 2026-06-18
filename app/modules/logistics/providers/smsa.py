import uuid
import datetime
import httpx
from typing import Dict, Any, Optional
from app.modules.logistics.providers.base import ShippingProvider

class SmsaProvider(ShippingProvider):
    """
    SMSA Integration Provider.
    Implements actual AWB generation via SMSA API.
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.pass_key = config.get("pass_key", "test_key")
        
        # SMSA usually uses a single endpoint for testing and production based on the passKey
        self.base_url = "https://track.smsaexpress.com/SecomRestWebApi/api"

    async def create_shipment(self, order_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create an Air Waybill (AWB) with SMSA using addingawb endpoint.
        """
        
        # Check if we are running in full mock mode
        if self.pass_key == "test_key":
            return self._mock_create_shipment(order_data)

        # Build Request Payload based on SMSA REST structure
        payload = {
            "passKey": self.pass_key,
            "refNo": f"ORDER-{order_data.get('order_id')}",
            "sentDate": datetime.datetime.now().strftime("%Y-%m-%d"),
            "idNo": "12345", # Sender ID (Usually configured internally)
            "cName": order_data.get("customer_name", "Guest"),
            "cntry": "SA",
            "cCity": order_data.get("destination_city", "Riyadh"),
            "cZip": "",
            "cPOBox": "",
            "cMobile": order_data.get("phone", "0500000000"),
            "cTel1": "",
            "cTel2": "",
            "cAddr1": order_data.get("shipping_address", "Default Address Line 1"),
            "cAddr2": "",
            "shipType": "DLV",
            "PCs": 1,
            "cEmail": order_data.get("customer_email", ""),
            "carrValue": 0,
            "carrCurr": "SAR",
            "codAmt": 0,
            "weight": order_data.get("weight", 1.0),
            "itemDesc": "Ecommerce Goods",
            "Sname": "Store Admin",
            "SContact": "Store Admin",
            "SAddr1": "Store Origin Address",
            "SAddr2": "",
            "SCity": "Riyadh",
            "SPhone": "0500000000",
            "Scntry": "SA"
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(f"{self.base_url}/addawb", json=payload, timeout=15.0)
                response.raise_for_status()
                data = response.json() # SMSA usually returns the AWB as a string or simple JSON

            # Parse Response
            # SMSA addawb endpoint usually returns AWB number directly if successful or error message string starting with 'Failed'
            awb_response = str(data)
            
            if "Failed" not in awb_response and len(awb_response) > 5:
                awb = awb_response.strip('"') # Strip quotes if scalar json string
                label_url = f"{self.base_url}/getpdf/{awb}" # Hypothetical PDF endpoint for example
                
                return {
                    "success": True,
                    "awb_number": awb,
                    "tracking_url": f"http://smsaexpress.com/tracking/{awb}",
                    "label_url": label_url,
                    "provider_response": data
                }
            else:
                return {"success": False, "error": awb_response, "provider_response": data}

        except Exception as e:
            return {"success": False, "error": str(e)}

    def _mock_create_shipment(self, order_data: Dict[str, Any]) -> Dict[str, Any]:
        """Mock fallback for missing credentials."""
        awb_number = f"293{str(uuid.uuid4().int)[:9]}" # SMSA specific style fake AWB (usually starts with 293 etc.)
        return {
            "success": True,
            "awb_number": awb_number,
            "tracking_url": f"http://smsaexpress.com/tracking/{awb_number}",
            "label_url": f"https://files.smsaexpress.com/labels/{awb_number}.pdf",
            "estimated_delivery": (datetime.datetime.now() + datetime.timedelta(days=2)).isoformat(),
            "provider_response": {
                "message": "Shipment created successfully (Mock SMSA)",
                "awb": awb_number
            }
        }

    async def track_shipment(self, awb_number: str) -> Dict[str, Any]:
        """
        Simulate fetching tracking status for SMSA.
        """
        return {
            "success": True,
            "awb": awb_number,
            "current_status": "Out for Delivery",
            "history": [
                {"status": "Received at SMSA Facility", "date": (datetime.datetime.now() - datetime.timedelta(days=1)).isoformat()},
                {"status": "Departed to Destination", "date": (datetime.datetime.now() - datetime.timedelta(hours=12)).isoformat()},
                {"status": "Out for Delivery", "date": datetime.datetime.now().isoformat()}
            ]
        }

    async def get_rates(self, origin: Dict[str, str], destination: Dict[str, str], weight: float) -> Optional[float]:
        """
        Simulate fetching live rates for SMSA.
        """
        base = 35.0
        return base + (weight * 1.5)
