
import json
import asyncio
import urllib.request
import urllib.error
from abc import ABC, abstractmethod
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.modules.settings.models import PaymentConfig
from app.modules.sales.models import Order
from app.core.logger import get_logger

logger = get_logger()

class PaymentGateway(ABC):
    @abstractmethod
    async def process_payment(self, amount: float, currency: str, payment_details: dict) -> dict:
        pass

class DummyGateway(PaymentGateway):
    async def process_payment(self, amount: float, currency: str, payment_details: dict) -> dict:
        # Simulate success
        return {"status": "success", "transaction_id": "dummy_txn_12345"}

class MoyasarGateway(PaymentGateway):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.moyasar.com/v1/payments"

    async def process_payment(self, amount: float, currency: str, payment_details: dict) -> dict:
        if not self.api_key:
             return {"status": "failed", "error": "Missing Moyasar API Key"}

        # In a real frontend integration, you get a token or payment_id.
        # Use existing payment_id to verify, or create a payment?
        # Usually for card: Front-end creates payment -> sends ID to backend -> Backend verifies.
        # Or: Front-end sends Token -> Backend creates payment.
        
        # Scenario A: Verification (Pre-created on Frontend)
        payment_id = payment_details.get("payment_id")
        if payment_id:
            return await self._verify_payment(payment_id, amount, currency)

        # Scenario B: Token (Backend creates payment) - e.g. for saved cards or server-side simple auth
        token = payment_details.get("payment_token")
        if token:
            return await self._create_payment(amount, currency, token, payment_details)

        return {"status": "failed", "error": "No payment_id or payment_token provided"}

    async def _verify_payment(self, payment_id: str, amount: float, currency: str) -> dict:
        url = f"{self.base_url}/{payment_id}"
        # Basic Auth with API Key (username=key, password='')
        password_mgr = urllib.request.HTTPPasswordMgrWithDefaultRealm()
        password_mgr.add_password(None, url, self.api_key, '')
        handler = urllib.request.HTTPBasicAuthHandler(password_mgr)
        opener = urllib.request.build_opener(handler)
        
        try:
            # We wrap blocking call in asyncio.to_thread if we were fully async, 
            # but for this prototype direct call is acceptable or we simulate async
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(None, opener.open, url)
            data = json.loads(response.read().decode('utf-8'))
            
            if data.get("status") == "paid":
                # Verify amount
                # Moyasar amount is in Halalas (integers)
                expected_amount_halalas = int(round(amount * 100))
                if data.get("amount") == expected_amount_halalas and data.get("currency") == currency:
                    return {"status": "success", "transaction_id": data.get("id"), "raw": data}
                else:
                    return {"status": "failed", "error": "Amount/Currency mismatch"}
            else:
                 return {"status": "failed", "error": f"Payment status is {data.get('status')}"}

        except urllib.error.HTTPError as e:
            error_body = e.read().decode('utf-8')
            logger.error(f"Moyasar Verification HTTP Error: {e.code}", extra={"error_body": error_body})
            return {"status": "failed", "error": f"Moyasar Error: {e.code} - {error_body}"}
        except Exception as e:
            logger.exception("Unexpected error during Moyasar verification")
            return {"status": "failed", "error": str(e)}

    async def _create_payment(self, amount: float, currency: str, token: str, details: dict) -> dict:
        # Create payment using token
        url = self.base_url
        amount_halalas = int(round(amount * 100))
        payload = {
            "amount": amount_halalas,
            "currency": currency,
            "description": details.get("description", "Order Payment"),
            "source": {
                "type": "creditcard",
                "token": token,
                "name": details.get("name", "Customer")
            },
            "callback_url": details.get("callback_url", "http://localhost:8000/callback")
        }
        
        data_bytes = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data_bytes, method='POST')
        req.add_header('Content-Type', 'application/json')
        
        # Auth
        import base64
        auth_str = f'{self.api_key}:'
        b64_auth = base64.b64encode(auth_str.encode()).decode()
        req.add_header('Authorization', f'Basic {b64_auth}')

        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(None, urllib.request.urlopen, req)
            data = json.loads(response.read().decode('utf-8'))
            
            if data.get("status") == "paid":
                 return {"status": "success", "transaction_id": data.get("id"), "raw": data}
            elif data.get("status") == "initiated":
                 # 3DS check required usually
                 return {"status": "pending", "transaction_id": data.get("id"), "redirect_url": data.get("source", {}).get("transaction_url")}
            else:
                 return {"status": "failed", "error": f"Payment status: {data.get('status')}"}
                 
        except urllib.error.HTTPError as e:
            error_body = e.read().decode('utf-8')
            logger.error(f"Moyasar Creation HTTP Error: {e.code}", extra={"error_body": error_body})
            return {"status": "failed", "error": f"Moyasar Error: {e.code} - {error_body}"}
        except Exception as e:
            logger.exception("Unexpected error during Moyasar creation")
            return {"status": "failed", "error": str(e)}

class StripeGateway(PaymentGateway):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.stripe.com/v1"

    async def process_payment(self, amount: float, currency: str, payment_details: dict) -> dict:
        if not self.api_key:
             return {"status": "failed", "error": "Missing Stripe API Key"}

        # Mock implementation for Stripe to match interface
        if amount < 0: return {"status": "failed", "error": "Invalid Amount"}
        
        # Simulate network delay and success
        await asyncio.sleep(0.5) 
        return {"status": "success", "transaction_id": f"stripe_chk_{int(amount*100)}"}

class PaymentService:
    @staticmethod
    async def process_payment(db: AsyncSession, provider_name: str, amount: float, currency: str, payment_details: dict) -> dict:
        """
        Generic process payment method. 
        Note: Removed 'Order' dependency to make it usable for Wallet too.
        """
        # 1. Fetch Config
        stmt = select(PaymentConfig).where(PaymentConfig.provider_name == provider_name)
        result = await db.execute(stmt)
        config = result.scalar_one_or_none()
        
        # Allow default/test keys if config missing for prototyping
        api_key = None
        if config and config.is_active:
             api_key = config.config.get("api_key") or config.config.get("secret_key")
        
        # Fallback for dev/test if no config in DB yet
        if not api_key:
            if provider_name == 'moyasar':
                api_key = "sk_test_..." # Placeholder, should be injected or used from env
            elif provider_name == 'stripe':
                api_key = "sk_test_..."

        # 2. Select Gateway
        gateway = None
        if provider_name == 'stripe':
            gateway = StripeGateway(api_key)
        elif provider_name == 'moyasar':
            gateway = MoyasarGateway(api_key)
        elif provider_name == 'cod':
            gateway = DummyGateway()
        elif provider_name == 'mock': # Added mock gateway
             gateway = DummyGateway()
        else:
            return {"status": "failed", "error": f"Unknown Provider: {provider_name}"}

        # 3. Process
        try:
            result = await gateway.process_payment(amount, currency, payment_details)
            return result
        except Exception as e:
            return {"status": "failed", "error": str(e)}

    @staticmethod
    async def process_order_payment(db: AsyncSession, order: Order, provider_name: str, payment_details: dict) -> dict:
        # Legacy/Order specific wrapper
        result = await PaymentService.process_payment(db, provider_name, order.total_amount, "SAR", payment_details) # Default SAR
        
        if result.get("status") == "success":
            order.payment_status = "paid"
            order.payment_method = provider_name
        
        return result
