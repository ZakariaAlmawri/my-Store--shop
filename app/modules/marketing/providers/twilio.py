
import json
import urllib.request
import urllib.parse
import urllib.error
import base64
from . import MessagingProvider

class TwilioProvider(MessagingProvider):
    def __init__(self, config: dict):
        self.config = config
        self.account_sid = config.get("account_sid")
        self.auth_token = config.get("auth_token")
        self.from_number = config.get("from_number") # e.g. +1234567890
        self.whatsapp_from = config.get("whatsapp_from") # e.g. whatsapp:+1234567890
        self.base_url = f"https://api.twilio.com/2010-04-01/Accounts/{self.account_sid}"

    def _get_headers(self):
        auth_str = f"{self.account_sid}:{self.auth_token}"
        b64_auth = base64.b64encode(auth_str.encode()).decode()
        return {
            "Authorization": f"Basic {b64_auth}",
            "Content-Type": "application/x-www-form-urlencoded"
        }

    async def send_sms(self, phone: str, message: str) -> dict:
        url = f"{self.base_url}/Messages.json"
        payload = {
            "To": phone,
            "From": self.from_number,
            "Body": message
        }
        data = urllib.parse.urlencode(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=self._get_headers(), method='POST')
        
        try:
            with urllib.request.urlopen(req) as response:
                result = json.loads(response.read().decode('utf-8'))
                return {"success": True, "message_id": result.get("sid")}
        except urllib.error.HTTPError as e:
            return {"success": False, "error": e.read().decode('utf-8')}
        except Exception as e:
             return {"success": False, "error": str(e)}

    async def send_whatsapp(self, phone: str, message: str) -> dict:
        url = f"{self.base_url}/Messages.json"
        # Twilio WhatsApp requires 'whatsapp:' prefix
        to_num = f"whatsapp:{phone}" if not phone.startswith("whatsapp:") else phone
        from_num = self.whatsapp_from if self.whatsapp_from else f"whatsapp:{self.from_number}"
        
        payload = {
            "To": to_num,
            "From": from_num,
            "Body": message
        }
        data = urllib.parse.urlencode(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=self._get_headers(), method='POST')
        
        try:
            with urllib.request.urlopen(req) as response:
                result = json.loads(response.read().decode('utf-8'))
                return {"success": True, "message_id": result.get("sid")}
        except urllib.error.HTTPError as e:
             return {"success": False, "error": e.read().decode('utf-8')}
        except Exception as e:
             return {"success": False, "error": str(e)}

    async def get_balance(self) -> dict:
        # Twilio doesn't easy expose balance in free tier API standardly via same Account endpoint without addon,
        # but technically it is at /Balance.json (experimental) or we check Account info.
        # Let's check Account resource for simplicity or skip (return 0).
        # Account resource: https://api.twilio.com/2010-04-01/Accounts/{Sid}.json
        url = f"{self.base_url}.json"
        req = urllib.request.Request(url, headers=self._get_headers())
        
        try:
             with urllib.request.urlopen(req) as response:
                # Account resource doesn't strictly have 'balance' field in all versions, 
                # but 'subresource_uris' -> balance.
                # Actually, api.twilio.com/2010-04-01/Accounts/{Sid}/Balance.json is the spot.
                pass
        except:
            pass

        # Try specific balance endpoint
        url = f"{self.base_url}/Balance.json"
        req = urllib.request.Request(url, headers=self._get_headers())
        try:
             with urllib.request.urlopen(req) as response:
                result = json.loads(response.read().decode('utf-8'))
                return {"balance": result.get("balance"), "currency": result.get("currency")}
        except Exception as e:
            return {"balance": 0, "error": str(e)}
