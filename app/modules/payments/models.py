
from sqlalchemy import String, Float, Boolean, ForeignKey, JSON, Enum
from app.core.encryption import encrypt_dict_secrets, decrypt_dict_secrets
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.models import TimeStampedModel
from typing import Optional, Dict
from sqlalchemy import DateTime

from enum import Enum as PyEnum
from datetime import datetime

class GatewayType(str, PyEnum):
    SANDBOX = "sandbox"
    LIVE = "live"
    MOCK = "mock"

class TransactionStatus(str, PyEnum):
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"

class PaymentGateway(TimeStampedModel):
    __tablename__ = "payment_gateways"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    slug: Mapped[str] = mapped_column(String(50), unique=True, index=True) # e.g., 'moyasar', 'cod'
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    type: Mapped[GatewayType] = mapped_column(Enum(GatewayType), default=GatewayType.SANDBOX)
    _config: Mapped[Dict] = mapped_column("config", JSON, default=dict)
    
    @property
    def config(self) -> Dict:
        return decrypt_dict_secrets(self._config or {}, ["secret_key", "publishable_key", "api_key", "token"])

    @config.setter
    def config(self, value: Dict):
        self._config = encrypt_dict_secrets(value or {}, ["secret_key", "publishable_key", "api_key", "token"])
    
    # Store settings related to display
    display_name_ar: Mapped[Optional[str]] = mapped_column(String(100))
    display_name_en: Mapped[Optional[str]] = mapped_column(String(100))
    icon_url: Mapped[Optional[str]] = mapped_column(String(500))

class Transaction(TimeStampedModel):
    __tablename__ = "payment_transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    customer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("customers.id"))
    
    amount: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(10), default="SAR")
    status: Mapped[TransactionStatus] = mapped_column(Enum(TransactionStatus), default=TransactionStatus.PENDING)
    payment_method: Mapped[str] = mapped_column(String(50)) # e.g., 'visa', 'mada'
    transaction_ref: Mapped[Optional[str]] = mapped_column(String(100), index=True) # Gateway ID
    gateway_response: Mapped[Dict] = mapped_column(JSON, default={})
    
    # Relationships
    # Using string reference to avoid circular imports
    order: Mapped["app.modules.sales.models.Order"] = relationship("app.modules.sales.models.Order")
    customer: Mapped["app.modules.customers.models.Customer"] = relationship("app.modules.customers.models.Customer")

class BankAccount(TimeStampedModel):
    __tablename__ = "payment_bank_accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    bank_name: Mapped[str] = mapped_column(String(100))
    account_name: Mapped[str] = mapped_column(String(100))
    account_number: Mapped[str] = mapped_column(String(50))
    iban: Mapped[str] = mapped_column(String(50))
    swift_code: Mapped[Optional[str]] = mapped_column(String(20))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    show_at_checkout: Mapped[bool] = mapped_column(Boolean, default=True) # Whether to display this account to customers

class PaymentSettings(TimeStampedModel):
    __tablename__ = "payment_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    
    # SMS & Notifications
    sms_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    payment_reminder_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    reminder_duration_hours: Mapped[int] = mapped_column(default=24)
    reminder_channel: Mapped[str] = mapped_column(String(20), default="email") # email, sms
    sms_sender_name: Mapped[Optional[str]] = mapped_column(String(50))
    
    # Owner Info
    owner_name: Mapped[Optional[str]] = mapped_column(String(100))
    owner_id_number: Mapped[Optional[str]] = mapped_column(String(20))
    owner_phone: Mapped[Optional[str]] = mapped_column(String(20))
    owner_email: Mapped[Optional[str]] = mapped_column(String(100))
    
    # Business Info
    business_name: Mapped[Optional[str]] = mapped_column(String(100))
    commercial_name: Mapped[Optional[str]] = mapped_column(String(100))
    business_type: Mapped[Optional[str]] = mapped_column(String(50)) # e.g. Corporation, Individual
    business_category: Mapped[Optional[str]] = mapped_column(String(50))
    cr_number: Mapped[Optional[str]] = mapped_column(String(50))
    tax_number: Mapped[Optional[str]] = mapped_column(String(50))
    city: Mapped[Optional[str]] = mapped_column(String(50))
    
    # Estimates
    expected_volume: Mapped[Optional[float]] = mapped_column(Float)
    expected_count: Mapped[Optional[int]] = mapped_column(default=0)

class PaymentLinkStatus(str, PyEnum):
    ACTIVE = "active"
    EXPIRED = "expired"
    CANCELLED = "cancelled"

class PaymentLink(TimeStampedModel):
    __tablename__ = "payment_links"

    id: Mapped[int] = mapped_column(primary_key=True)
    link_number: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    order_id: Mapped[Optional[int]] = mapped_column(ForeignKey("orders.id"))
    customer_name: Mapped[Optional[str]] = mapped_column(String(100))
    customer_mobile: Mapped[Optional[str]] = mapped_column(String(20))
    customer_email: Mapped[Optional[str]] = mapped_column(String(100))
    
    amount: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(10), default="SAR")
    
    link_status: Mapped[PaymentLinkStatus] = mapped_column(Enum(PaymentLinkStatus), default=PaymentLinkStatus.ACTIVE)
    payment_status: Mapped[TransactionStatus] = mapped_column(Enum(TransactionStatus), default=TransactionStatus.PENDING)
    
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    
    # Relationships
    order: Mapped[Optional["app.modules.sales.models.Order"]] = relationship("app.modules.sales.models.Order")
