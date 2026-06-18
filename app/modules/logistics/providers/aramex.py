import uuid
import datetime
import httpx
from typing import Dict, Any, Optional
from app.modules.logistics.providers.base import ShippingProvider

class AramexProvider(ShippingProvider):
    """
    Aramex Integration Provider.
    Implements actual AWB generation via Aramex V2 JSON API.
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.api_key = config.get("api_key", "test_key")
        self.account_number = config.get("account_number", "test_account")
        self.account_pin = config.get("account_pin", "test_pin")
        self.account_entity = config.get("account_entity", "DHA")
        self.account_country = config.get("account_country", "SA")
        
        # Sandbox / Prod URLs
        env = config.get("environment", "sandbox")
        if env == "production":
            self.base_url = "https://ws.aramex.net/ShippingAPI.V2/Shipping/Service_1_0.svc/json"
        else:
            self.base_url = "https://ws.dev.aramex.net/ShippingAPI.V2/Shipping/Service_1_0.svc/json"

    def _get_client_info(self) -> Dict[str, Any]:
        return {
            "AccountCountryCode": self.account_country,
            "AccountEntity": self.account_entity,
            "AccountNumber": self.account_number,
            "AccountPin": self.account_pin,
            "UserName": self.config.get("username", "test"),
            "Password": self.config.get("password", "test"),
            "Version": "v1.0"
        }

    async def create_shipment(self, order_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create an Air Waybill (AWB) with Aramex.
        """
        # Build Request Payload
        payload = {
            "ClientInfo": self._get_client_info(),
            "Transaction": {
                "Reference1": f"ORDER-{order_data.get('order_id')}",
            },
            "Shipments": [
                {
                    "Reference1": f"ORDER-{order_data.get('order_id')}",
                    "Shipper": {
                        "Reference1": "STORE",
                        "AccountNumber": self.account_number,
                        "PartyAddress": {
                            "Line1": "Store Origin Address",
                            "City": "Riyadh",
                            "CountryCode": "SA"
                        },
                        "Contact": {
                            "PersonName": "Store Admin",
                            "PhoneNumber1": "0500000000"
                        }
                    },
                    "Consignee": {
                        "Reference1": str(order_data.get('order_id')),
                        "PartyAddress": {
                            "Line1": order_data.get("shipping_address", "Default Address Line 1"),
                            "City": order_data.get("destination_city", "Riyadh"),
                            "CountryCode": "SA"
                        },
                        "Contact": {
                            "PersonName": order_data.get("customer_name", "Guest"),
                            "PhoneNumber1": order_data.get("phone", "0500000000")
                        }
                    },
                    "Details": {
                        "ActualWeight": {
                            "Value": order_data.get("weight", 1.0),
                            "Unit": "Kg"
                        },
                        "ProductGroup": "DOM",
                        "ProductType": "ONP",
                        "PaymentType": "P",
                        "PaymentOptions": "",
                        "DescriptionOfGoods": "Ecommerce Goods",
                        "GoodsOriginCountry": "SA",
                        "NumberOfPieces": 1
                    }
                }
            ],
            "LabelInfo": {
                "ReportID": 9729,
                "ReportType": "URL"
            }
        }
        
        # Check if we are running in full mock mode (no API key configured properly)
        if self.api_key == "test_key":
            return self._mock_create_shipment(order_data)

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(f"{self.base_url}/CreateShipments", json=payload, timeout=10.0)
                response.raise_for_status()
                data = response.json()

            # Parse Response
            if not data.get("HasErrors"):
                shipment_result = data.get("Shipments", [])[0]
                awb = shipment_result.get("ID")
                label_url = shipment_result.get("ShipmentLabel", {}).get("LabelURL")
                
                return {
                    "success": True,
                    "awb_number": awb,
                    "tracking_url": f"https://www.aramex.com/track/results?mode=0&ShipmentNumber={awb}",
                    "label_url": label_url,
                    "provider_response": data
                }
            else:
                errors = data.get("Notifications", [])
                error_msg = "; ".join([e.get("Message", "Unknown Error") for e in errors])
                return {"success": False, "error": error_msg, "provider_response": data}

        except Exception as e:
            return {"success": False, "error": str(e)}

    def _mock_create_shipment(self, order_data: Dict[str, Any]) -> Dict[str, Any]:
        """Mock fallback for missing credentials."""
        awb_number = f"ARX{str(uuid.uuid4().int)[:10]}"
        return {
            "success": True,
            "awb_number": awb_number,
            "tracking_url": f"https://www.aramex.com/track/results?mode=0&ShipmentNumber={awb_number}",
            "label_url": f"https://files.aramex.com/labels/{awb_number}.pdf",
            "estimated_delivery": (datetime.datetime.now() + datetime.timedelta(days=2)).isoformat(),
            "provider_response": {
                "message": "Shipment created successfully (Mock)",
                "transaction_id": str(uuid.uuid4())
            }
        }

    async def track_shipment(self, awb_number: str) -> Dict[str, Any]:
        """
        Simulate fetching tracking status.
        """
        return {
            "success": True,
            "awb": awb_number,
            "current_status": "Out for Delivery",
            "history": [
                {"status": "Record Created", "date": (datetime.datetime.now() - datetime.timedelta(days=1)).isoformat()},
                {"status": "Received at Origin Facility", "date": (datetime.datetime.now() - datetime.timedelta(hours=12)).isoformat()},
                {"status": "Out for Delivery", "date": datetime.datetime.now().isoformat()}
            ]
        }

    async def get_rates(self, origin: Dict[str, str], destination: Dict[str, str], weight: float) -> Optional[float]:
        """
        Simulate fetching live rates.
        """
        base = 25.0
        return base + (weight * 2.0)

