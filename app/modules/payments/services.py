
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.modules.payments.models import PaymentGateway, Transaction, TransactionStatus, GatewayType
from app.modules.sales.models import Order, OrderStatus
from app.modules.settings.models import PaymentConfig # Legacy support if needed
from app.modules.inventory.models import InventoryItem, Warehouse, StockMovement, StockMovementReason
import uuid
import datetime
import httpx
import base64
import hmac
import hashlib

class MoyasarPaymentService:
    @staticmethod
    def validate_signature(payload_body: bytes, signature_header: str, secret_key: str) -> bool:
        """
        Validates the webhook cryptography signature (HMAC SHA-256).
        Currently Moyasar might not officially document a signature header exactly like Stripe, 
        but if they do, we validate it. If they don't use HMAC for webhooks,
        the fallback is querying the API as verification, but signing is the best practice.
        For demonstration/Stripe-compat, this method handles HMAC validation.
        """
        if not signature_header or not secret_key:
            return False
        
        expected_sig = hmac.new(
            secret_key.encode('utf-8'),
            payload_body,
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(expected_sig, signature_header)

    @staticmethod
    async def verify_payment(db: AsyncSession, payment_id: str, secret_key: str) -> dict:
        """
        Verify payment status directly with Moyasar API.
        """
        url = f"https://api.moyasar.com/v1/payments/{payment_id}"
        
        # Prepare basic auth
        auth_string = f"{secret_key}:"
        b64_auth = base64.b64encode(auth_string.encode()).decode()
        headers = {
            "Authorization": f"Basic {b64_auth}"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "status": data.get("status"), # "paid", "failed", etc.
                    "amount": data.get("amount") / 100.0, # Convert halalas to SAR
                    "currency": data.get("currency"),
                    "description": data.get("description"),
                    "source": data.get("source", {}),
                    "raw_data": data
                }
            else:
                return {
                    "success": False,
                    "error": response.text,
                    "status_code": response.status_code
                }

    @staticmethod
    async def refund_payment(payment_id: str, secret_key: str, amount: float = None) -> dict:
        """
        Refund a payment via Moyasar API.
        If amount is None, fully refunds.
        amount should be in SAR (will convert to halalas).
        """
        url = f"https://api.moyasar.com/v1/payments/{payment_id}/refund"
        
        auth_string = f"{secret_key}:"
        b64_auth = base64.b64encode(auth_string.encode()).decode()
        headers = {
            "Authorization": f"Basic {b64_auth}",
            "Content-Type": "application/json"
        }
        
        payload = {}
        if amount:
            payload["amount"] = int(amount * 100) # Convert SAR to Halalas
            
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=payload)
            
            if response.status_code in [200, 201]:
                return {"success": True, "data": response.json()}
            else:
                return {"success": False, "error": response.text, "status_code": response.status_code}

    @staticmethod
    async def initiate_payment(db: AsyncSession, order: Order, gateway_slug: str) -> dict:
        """
        Creates a pending transaction for Moyasar before rendering the form.
        """
        # Ensure gateway is active (Real DB check)
        stmt = select(PaymentGateway).where(PaymentGateway.slug == gateway_slug)
        result = await db.execute(stmt)
        gateway = result.scalar_one_or_none()
        
        if not gateway or not gateway.is_active:
             return {"status": "failed", "error": "Gateway not active"}
             
        # Create Transaction
        transaction_ref = f"txn_{uuid.uuid4().hex[:12]}"
        transaction = Transaction(
            order_id=order.id,
            customer_id=order.customer_id,
            amount=order.total_amount,
            currency="SAR",
            status=TransactionStatus.PENDING,
            payment_method=gateway_slug,
            transaction_ref=transaction_ref
        )
        db.add(transaction)
        await db.commit()
        await db.refresh(transaction)
        
        # We don't return a redirect URL for Moyasar Web SDK. 
        # The frontend SDK renders the form in place.
        return {
            "status": "initiated",
            "transaction_id": transaction.id,
            "transaction_ref": transaction_ref
        }

class StripePaymentService:
    @staticmethod
    def validate_signature(payload_body: bytes, signature_header: str, endpoint_secret: str) -> bool:
        """
        Validates Stripe's Stripe-Signature header.
        Stripe-Signature looks like: t=1492...,v1=5257...
        """
        if not signature_header or not endpoint_secret:
            return False

        try:
            # Parse signature header
            sig_parts = dict(part.split("=") for part in signature_header.split(","))
            timestamp = sig_parts.get("t")
            actual_signatures = [part.split("=")[1] for part in signature_header.split(",") if part.startswith("v1=")]

            if not timestamp or not actual_signatures:
                return False

            # Compute expected signature
            signed_payload = f"{timestamp}.{payload_body.decode('utf-8')}"
            expected_sig = hmac.new(
                endpoint_secret.encode('utf-8'),
                signed_payload.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()

            # Time attack / replay defense (e.g. timeout if older than 5 mins)
            import time
            if time.time() - int(timestamp) > 300:
                return False

            return any(hmac.compare_digest(expected_sig, sig) for sig in actual_signatures)
        except Exception:
            return False

    @staticmethod
    async def verify_payment(db: AsyncSession, payment_intent_id: str, secret_key: str) -> dict:
        """
        Verify payment status directly with Stripe API.
        """
        url = f"https://api.stripe.com/v1/payment_intents/{payment_intent_id}"
        
        headers = {
            "Authorization": f"Bearer {secret_key}",
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "status": data.get("status"), # "succeeded", "requires_payment_method", etc.
                    "amount": data.get("amount") / 100.0,
                    "currency": data.get("currency"),
                    "raw_data": data
                }
            else:
                return {
                    "success": False,
                    "error": response.text,
                    "status_code": response.status_code
                }

    @staticmethod
    async def refund_payment(payment_intent_id: str, secret_key: str, amount: float = None) -> dict:
        """
        Refund a payment via Stripe API.
        If amount is None, fully refunds.
        """
        url = "https://api.stripe.com/v1/refunds"
        
        headers = {
            "Authorization": f"Bearer {secret_key}",
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        payload = {"payment_intent": payment_intent_id}
        if amount:
            payload["amount"] = str(int(amount * 100))
            
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, data=payload)
            
            if response.status_code == 200:
                return {"success": True, "data": response.json()}
            else:
                return {"success": False, "error": response.text, "status_code": response.status_code}

    @staticmethod
    async def initiate_payment(db: AsyncSession, order: Order, gateway_slug: str) -> dict:
        """
        Creates a pending transaction for Stripe and retrieves the Client Secret.
        """
        stmt = select(PaymentGateway).where(PaymentGateway.slug == gateway_slug)
        result = await db.execute(stmt)
        gateway = result.scalar_one_or_none()
        
        if not gateway or not gateway.is_active:
             return {"status": "failed", "error": "Gateway not active"}
             
        # Create Transaction
        transaction_ref = f"txn_{uuid.uuid4().hex[:12]}"
        transaction = Transaction(
            order_id=order.id,
            customer_id=order.customer_id,
            amount=order.total_amount,
            currency="SAR",
            status=TransactionStatus.PENDING,
            payment_method=gateway_slug,
            transaction_ref=transaction_ref
        )
        db.add(transaction)
        await db.commit()
        await db.refresh(transaction)
        
        config = gateway.config or {}
        secret_key = config.get("secret_key")
        if not secret_key:
             return {"status": "failed", "error": "Stripe secret key not configured"}
             
        url = "https://api.stripe.com/v1/payment_intents"
        
        headers = {
            "Authorization": f"Bearer {secret_key}",
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        # Stripe expects smallest currency unit
        amount_cents = int(order.total_amount * 100)
        
        payload = {
            "amount": str(amount_cents),
            "currency": "SAR",
            "metadata[order_id]": str(order.id),
            "metadata[transaction_ref]": transaction_ref
        }
        
        async with httpx.AsyncClient() as client:
             response = await client.post(url, headers=headers, data=payload)
             if response.status_code == 200:
                 data = response.json()
                 client_secret = data.get("client_secret")
                 return {
                     "status": "initiated",
                     "transaction_id": transaction.id,
                     "transaction_ref": transaction_ref,
                     "client_secret": client_secret
                 }
             else:
                 return {
                     "status": "failed",
                     "error": response.text
                 }


class MockPaymentService:
    @staticmethod
    async def initiate_payment(db: AsyncSession, order: Order, gateway_slug: str) -> dict:
        """
        Creates a pending transaction and returns the redirect URL to the Mock Bank.
        """
        # 1. Verify Gateway
        stmt = select(PaymentGateway).where(PaymentGateway.slug == gateway_slug)
        result = await db.execute(stmt)
        gateway = result.scalar_one_or_none()
        
        if not gateway or not gateway.is_active:
             return {"status": "failed", "error": "Gateway not active"}
             
        # 2. Create Transaction
        transaction_ref = f"txn_{uuid.uuid4().hex[:12]}"
        transaction = Transaction(
            order_id=order.id,
            customer_id=order.customer_id,
            amount=order.total_amount,
            currency="SAR",
            status=TransactionStatus.PENDING,
            payment_method=gateway_slug,
            transaction_ref=transaction_ref
        )
        db.add(transaction)
        await db.commit()
        await db.refresh(transaction)
        
        # 3. Return Redirect URL (Internal Mock Page)
        # In a real app, this would be the Bank URL
        return {
            "status": "initiated",
            "redirect_url": f"/checkout/mock-bank/{order.id}?txn={transaction_ref}",
            "transaction_id": transaction.id
        }

    @staticmethod
    async def process_callback(db: AsyncSession, order_id: int, success: bool, txn_ref: str) -> dict:
        """
        Handles the return from the Mock Bank. Updates Order and Inventory.
        """
        # 1. Fetch Transaction
        stmt = select(Transaction).where(
            Transaction.order_id == order_id, 
            Transaction.transaction_ref == txn_ref
        ).order_by(Transaction.created_at.desc())
        
        result = await db.execute(stmt)
        transaction = result.scalar_one_or_none()
        
        if not transaction:
            return {"status": "failed", "error": "Transaction not found"}
            
        if transaction.status != TransactionStatus.PENDING:
             return {"status": "processed", "message": "Transaction already processed"}

        # 2. Update Status
        if success:
            transaction.status = TransactionStatus.PAID
            transaction.gateway_response = {"message": "Simulated Success from Mock Bank", "timestamp": str(datetime.datetime.now())}
            
            # Update Order
            order_stmt = select(Order).where(Order.id == order_id)
            order_res = await db.execute(order_stmt)
            order = order_res.scalar_one()
            
            order.status = OrderStatus.PROCESSING # Or COMPLETED depending on workflow
            order.payment_status = "paid"
            order.payment_method = transaction.payment_method
            
            # Deduct Inventory (If not already deducted on creation - usually deducted on creation in this system, 
            # but let's double check logic. In previous analysis, it deducted on creation. 
            # If so, we just confirm payment. If logic was 'deduct on pay', we do it here. 
            # The code trace showed deduction in routes.py create_order. So we don't double deduct.)
            
        else:
            transaction.status = TransactionStatus.FAILED
            transaction.gateway_response = {"message": "Simulated Failure from Mock Bank"}
            # Order stays as Pending Payment or is Cancelled if needed
            
        await db.commit()
        return {"status": "success", "new_status": transaction.status.value}

class PaymentAdminService:
    @staticmethod
    async def get_all_gateways(db: AsyncSession):
        result = await db.execute(select(PaymentGateway))
        return result.scalars().all()

    @staticmethod
    async def toggle_gateway(db: AsyncSession, gateway_id: int):
        stmt = select(PaymentGateway).where(PaymentGateway.id == gateway_id)
        result = await db.execute(stmt)
        gateway = result.scalar_one_or_none()
        if gateway:
            gateway.is_active = not gateway.is_active
            await db.commit()
            return gateway.is_active
        return None

    @staticmethod
    async def update_gateway_config(db: AsyncSession, gateway_id: int, data: dict):
        """Updates general settings and specific config map."""
        stmt = select(PaymentGateway).where(PaymentGateway.id == gateway_id)
        result = await db.execute(stmt)
        gateway = result.scalar_one_or_none()
        
        if not gateway:
            return None
            
        # Update Direct Fields
        if "display_name_ar" in data:
            gateway.display_name_ar = data["display_name_ar"]
        if "display_name_en" in data:
            gateway.display_name_en = data["display_name_en"]
            
        # Update Config JSON
        # We merge existing config with new fields to avoid losing unsubmitted keys if any
        current_config = gateway.config or {}
        
        # Helper to extract nested 'config[key]' from form data or direct dict
        new_config_values = data.get("config", {})
        if "additional_fee" in data:
             new_config_values["additional_fee"] = data["additional_fee"]
             
        # Merge
        current_config.update(new_config_values)
        
        # Handle Checkboxes (boolean) specifically if needed
        if "test_mode" in new_config_values:
             current_config["test_mode"] = (new_config_values["test_mode"] == "on" or new_config_values["test_mode"] is True)

        gateway.config = current_config
        
        # Force flag modified for JSON
        from sqlalchemy.orm.attributes import flag_modified
        flag_modified(gateway, "_config")
        
        await db.commit()
        await db.refresh(gateway)
        return gateway
