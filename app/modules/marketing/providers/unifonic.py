
import json
import urllib.request
import urllib.parse
import urllib.error
from . import MessagingProvider

class UnifonicProvider(MessagingProvider):
    def __init__(self, config: dict):
        self.config = config
        self.app_sid = config.get("app_sid")
        self.sender_id = config.get("sender_id", "Store")
        self.base_url = "https://el.cloud.unifonic.com/rest"

    async def send_sms(self, phone: str, message: str) -> dict:
        if not self.app_sid:
            return {"success": False, "error": "Missing AppSID"}

        # Unifonic requires phone without + usually, but let's assume normalized
        # Endpoint: /Messages/Send
        url = f"{self.base_url}/Messages/Send"
        payload = {
            "AppSid": self.app_sid,
            "SenderID": self.sender_id,
            "Body": message,
            "Recipient": phone.replace("+", ""), # Simple sanitization
            "responseType": "JSON",
            "CorrelationID": ""
        }
        
        data = urllib.parse.urlencode(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, method='POST')
        
        try:
            with urllib.request.urlopen(req) as response:
                result = json.loads(response.read().decode('utf-8'))
                if result.get("success") == "true" or result.get("data", {}).get("Status") == "Sent":
                     return {"success": True, "message_id": result.get("data", {}).get("MessageID")}
                return {"success": False, "error": result.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def send_whatsapp(self, phone: str, message: str) -> dict:
        return {"success": False, "error": "WhatsApp not supported by Unifonic wrapper yet"}

    async def get_balance(self) -> dict:
        # Endpoint: /Account/GetBalance
        url = f"{self.base_url}/Account/GetBalance"
        payload = {"AppSid": self.app_sid, "responseType": "JSON"}
        data = urllib.parse.urlencode(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, method='POST')

        try:
            with urllib.request.urlopen(req) as response:
                result = json.loads(response.read().decode('utf-8'))
                if result.get("success") == "true":
                    return {"balance": result.get("data", {}).get("Balance"), "currency": result.get("data", {}).get("CurrencyCode")}
                return {"balance": 0, "error": result.get("message")}
        except Exception as e:
            return {"balance": 0, "error": str(e)}
