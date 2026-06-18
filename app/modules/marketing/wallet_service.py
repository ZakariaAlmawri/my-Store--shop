"""
Wallet Service — core logic for the prepaid messaging wallet.
Handles balance checks, top-ups, deductions, and refunds.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.modules.marketing.models import (
    MessagingWallet, WalletTransaction, TransactionType, CampaignChannel
)

# ==================== Package Definitions ====================

PACKAGES = {
    # SMS Packages
    "sms_100": {
        "id": "sms_100",
        "name": "100 رسالة SMS",
        "channel": "sms",
        "messages": 100,
        "price_sar": 15.0,
        "price_per_msg": 0.15,
        "is_popular": False,
    },
    "sms_500": {
        "id": "sms_500",
        "name": "500 رسالة SMS",
        "channel": "sms",
        "messages": 500,
        "price_sar": 50.0,
        "price_per_msg": 0.10,
        "is_popular": False,
    },
    "sms_1000": {
        "id": "sms_1000",
        "name": "1,000 رسالة SMS",
        "channel": "sms",
        "messages": 1000,
        "price_sar": 90.0,
        "price_per_msg": 0.09,
        "is_popular": True,
    },
    "sms_5000": {
        "id": "sms_5000",
        "name": "5,000 رسالة SMS",
        "channel": "sms",
        "messages": 5000,
        "price_sar": 400.0,
        "price_per_msg": 0.08,
        "is_popular": False,
    },
    # WhatsApp Packages
    "wa_100": {
        "id": "wa_100",
        "name": "100 رسالة واتساب",
        "channel": "whatsapp",
        "messages": 100,
        "price_sar": 25.0,
        "price_per_msg": 0.25,
        "is_popular": False,
    },
    "wa_500": {
        "id": "wa_500",
        "name": "500 رسالة واتساب",
        "channel": "whatsapp",
        "messages": 500,
        "price_sar": 100.0,
        "price_per_msg": 0.20,
        "is_popular": False,
    },
    "wa_1000": {
        "id": "wa_1000",
        "name": "1,000 رسالة واتساب",
        "channel": "whatsapp",
        "messages": 1000,
        "price_sar": 180.0,
        "price_per_msg": 0.18,
        "is_popular": True,
    },
    "wa_5000": {
        "id": "wa_5000",
        "name": "5,000 رسالة واتساب",
        "channel": "whatsapp",
        "messages": 5000,
        "price_sar": 800.0,
        "price_per_msg": 0.16,
        "is_popular": False,
    },
}


class WalletService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_or_create_wallet(self) -> MessagingWallet:
        """Get the store's wallet, or create one if it doesn't exist."""
        stmt = select(MessagingWallet)
        result = await self.db.execute(stmt)
        wallet = result.scalar_one_or_none()

        if not wallet:
            wallet = MessagingWallet(
                sms_balance=0,
                whatsapp_balance=0,
                sms_provider="mock",
                whatsapp_provider="mock"
            )
            self.db.add(wallet)
            await self.db.commit()
            await self.db.refresh(wallet)

        return wallet

    async def top_up(self, channel: CampaignChannel, package_id: str, payment_method: str = "mock", payment_token: str = None) -> dict:
        """Add credits to the wallet from a package purchase."""
        package = PACKAGES.get(package_id)
        if not package:
            return {"success": False, "error": "الباقة غير موجودة"}

        if package["channel"] != channel.value:
            return {"success": False, "error": "القناة لا تتطابق مع الباقة"}

        # Process Payment
        from app.modules.sales.payment_service import PaymentService
        
        # Determine amount and currency (SAR implied by package)
        amount = package["price_sar"]
        payment_details = {
            "description": f"Top-up {package['name']}",
            "payment_token": payment_token,
            "callback_url": "http://localhost:8000/callback" # Dummy
        }

        payment_result = await PaymentService.process_payment(
            self.db, 
            payment_method, 
            amount, 
            "SAR", 
            payment_details
        )

        if payment_result.get("status") != "success":
             return {"success": False, "error": f"فشلت عملية الدفع: {payment_result.get('error', 'Unknown Error')}"}

        wallet = await self.get_or_create_wallet()

        # Add credits
        if channel == CampaignChannel.SMS:
            wallet.sms_balance += package["messages"]
            new_balance = wallet.sms_balance
        elif channel == CampaignChannel.WHATSAPP:
            wallet.whatsapp_balance += package["messages"]
            new_balance = wallet.whatsapp_balance
        else:
            return {"success": False, "error": "قناة غير مدعومة للمحفظة"}

        # Record transaction
        transaction = WalletTransaction(
            wallet_id=wallet.id,
            transaction_type=TransactionType.TOPUP,
            channel=channel,
            amount=package["messages"],
            cost_sar=package["price_sar"],
            description=f"شراء {package['name']}",
            reference_id=payment_result.get("transaction_id"),
            balance_after=new_balance,
        )
        self.db.add(transaction)
        await self.db.commit()
        await self.db.refresh(transaction)

        return {
            "success": True,
            "new_balance": new_balance,
            "transaction_id": transaction.id,
            "amount": package["messages"],
            "cost_sar": package["price_sar"],
            "payment_ref": payment_result.get("transaction_id")
        }

    async def deduct(self, channel: CampaignChannel, amount: int, description: str, reference_id: str = None) -> dict:
        """Deduct credits from the wallet. Returns success/failure."""
        wallet = await self.get_or_create_wallet()

        if channel == CampaignChannel.SMS:
            if wallet.sms_balance < amount:
                return {"success": False, "error": f"رصيد SMS غير كافٍ. المتاح: {wallet.sms_balance}، المطلوب: {amount}"}
            wallet.sms_balance -= amount
            new_balance = wallet.sms_balance
        elif channel == CampaignChannel.WHATSAPP:
            if wallet.whatsapp_balance < amount:
                return {"success": False, "error": f"رصيد واتساب غير كافٍ. المتاح: {wallet.whatsapp_balance}، المطلوب: {amount}"}
            wallet.whatsapp_balance -= amount
            new_balance = wallet.whatsapp_balance
        else:
            return {"success": False, "error": "قناة غير مدعومة للمحفظة"}

        transaction = WalletTransaction(
            wallet_id=wallet.id,
            transaction_type=TransactionType.DEDUCTION,
            channel=channel,
            amount=amount,
            description=description,
            reference_id=reference_id,
            balance_after=new_balance,
        )
        self.db.add(transaction)
        await self.db.commit()

        return {"success": True, "new_balance": new_balance}

    async def refund(self, channel: CampaignChannel, amount: int, description: str, reference_id: str = None) -> dict:
        """Refund credits to the wallet (e.g., on provider failure)."""
        wallet = await self.get_or_create_wallet()

        if channel == CampaignChannel.SMS:
            wallet.sms_balance += amount
            new_balance = wallet.sms_balance
        elif channel == CampaignChannel.WHATSAPP:
            wallet.whatsapp_balance += amount
            new_balance = wallet.whatsapp_balance
        else:
            return {"success": False, "error": "قناة غير مدعومة للمحفظة"}

        transaction = WalletTransaction(
            wallet_id=wallet.id,
            transaction_type=TransactionType.REFUND,
            channel=channel,
            amount=amount,
            description=description,
            reference_id=reference_id,
            balance_after=new_balance,
        )
        self.db.add(transaction)
        await self.db.commit()

        return {"success": True, "new_balance": new_balance}

    async def get_transactions(self, channel: str = None, limit: int = 50) -> list:
        """Get wallet transaction history."""
        wallet = await self.get_or_create_wallet()

        stmt = select(WalletTransaction).where(
            WalletTransaction.wallet_id == wallet.id
        ).order_by(WalletTransaction.created_at.desc())

        if channel and channel != "all":
            stmt = stmt.where(WalletTransaction.channel == channel)

        stmt = stmt.limit(limit)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_balance(self, channel: CampaignChannel) -> int:
        """Get current balance for a channel."""
        wallet = await self.get_or_create_wallet()
        if channel == CampaignChannel.SMS:
            return wallet.sms_balance
        elif channel == CampaignChannel.WHATSAPP:
            return wallet.whatsapp_balance
        return 0
