
from typing import Optional
from enum import Enum as PyEnum
from sqlalchemy import String, Integer, Float, Boolean, ForeignKey, DateTime, Enum, JSON, Text, Table, Column
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from datetime import datetime
from app.core.models import TimeStampedModel
from app.core.database import Base

class DiscountType(str, PyEnum):
    PERCENTAGE = "percentage"
    FIXED_AMOUNT = "fixed_amount"
    BOGO = "bogo"

class CampaignChannel(str, PyEnum):
    EMAIL = "email"
    SMS = "sms"
    WHATSAPP = "whatsapp"

class CampaignStatus(str, PyEnum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    SENDING = "sending"
    SENT = "sent"
    FAILED = "failed"

class TransactionType(str, PyEnum):
    TOPUP = "topup"
    DEDUCTION = "deduction"
    REFUND = "refund"

class MessageStatus(str, PyEnum):
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"


# Association Tables
coupon_categories = Table(
    "coupon_categories",
    Base.metadata,
    Column("coupon_id", Integer, ForeignKey("coupons.id", ondelete="CASCADE"), primary_key=True),
    Column("category_id", String(36), primary_key=True) # ID from Catalog module
)

coupon_products = Table(
    "coupon_products", 
    Base.metadata,
    Column("coupon_id", Integer, ForeignKey("coupons.id", ondelete="CASCADE"), primary_key=True),
    Column("product_id", String(36), primary_key=True) # ID from Catalog module
)

class Coupon(TimeStampedModel):
    __tablename__ = "coupons"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String, unique=True, index=True)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Discount Logic
    discount_type: Mapped[DiscountType] = mapped_column(Enum(DiscountType))
    value: Mapped[float] = mapped_column(Float)
    max_discount_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    free_shipping: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Usage Limits
    min_spend: Mapped[float] = mapped_column(Float, default=0.0)
    usage_limit: Mapped[Optional[int]] = mapped_column(Integer, nullable=True) # Total uses
    usage_limit_per_user: Mapped[Optional[int]] = mapped_column(Integer, nullable=True) # Per customer
    used_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # Scope / Applicability
    applicable_to: Mapped[str] = mapped_column(String(20), default="all") # all, specific_categories, specific_products
    exclude_discounted_products: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Validity
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    valid_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Channels
    sales_channels: Mapped[dict] = mapped_column(JSON, default={}) # {"web": true, "app": true, "pos": false}

    # Relationships (Simulated M2M for now since foreign tables are in another module/base?)
    # Ideally we'd use nice relationships, but cross-module relations can be tricky if Base isn't shared strictly or tables not loaded.
    # We will trust the IDs stored in the association tables.

class BundleOfferType(str, PyEnum):
    PERCENTAGE = "percentage"
    FIXED_AMOUNT = "fixed_amount"
    FREE_PRODUCT = "free_product"

class BundleOfferStatus(str, PyEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    SCHEDULED = "scheduled"
    ENDED = "ended"

# Bundle Association Tables
bundle_trigger_products = Table(
    "bundle_trigger_products",
    Base.metadata,
    Column("bundle_id", Integer, ForeignKey("bundle_offers.id", ondelete="CASCADE"), primary_key=True),
    Column("product_id", String(36), primary_key=True)
)

bundle_trigger_categories = Table(
    "bundle_trigger_categories",
    Base.metadata,
    Column("bundle_id", Integer, ForeignKey("bundle_offers.id", ondelete="CASCADE"), primary_key=True),
    Column("category_id", String(36), primary_key=True)
)

bundle_reward_products = Table(
    "bundle_reward_products",
    Base.metadata,
    Column("bundle_id", Integer, ForeignKey("bundle_offers.id", ondelete="CASCADE"), primary_key=True),
    Column("product_id", String(36), primary_key=True)
)

class BundleOffer(TimeStampedModel):
    __tablename__ = "bundle_offers"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name_ar: Mapped[str] = mapped_column(String(100))
    name_en: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    description_ar: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    description_en: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Offer type & value
    offer_type: Mapped[BundleOfferType] = mapped_column(Enum(BundleOfferType))
    discount_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Validity
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    valid_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Trigger condition
    trigger_type: Mapped[str] = mapped_column(String(30), default="specific_products")  # specific_products | specific_categories
    trigger_quantity: Mapped[int] = mapped_column(Integer, default=1)

    # Reward (for free_product type)
    reward_quantity: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, default=1)
    exclude_discounted: Mapped[bool] = mapped_column(Boolean, default=False)

    # Usage limits
    usage_limit: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    usage_limit_per_user: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    used_count: Mapped[int] = mapped_column(Integer, default=0)

    # Channels
    sales_channels: Mapped[dict] = mapped_column(JSON, default={})


class AutomaticDiscount(TimeStampedModel):
    __tablename__ = "automatic_discounts"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String)
    discount_type: Mapped[DiscountType] = mapped_column(Enum(DiscountType))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    configuration: Mapped[dict] = mapped_column(JSON, default={})



class Affiliate(TimeStampedModel):
    __tablename__ = "affiliates"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String)
    unique_code: Mapped[str] = mapped_column(String, unique=True)
    commission_rate: Mapped[float] = mapped_column(Float, default=0.10)
    total_earnings: Mapped[float] = mapped_column(Float, default=0.0)
    
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"))
    user: Mapped["app.modules.auth.models.User"] = relationship("app.modules.auth.models.User")

class Campaign(TimeStampedModel):
    __tablename__ = "campaigns"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    channel: Mapped[CampaignChannel] = mapped_column(Enum(CampaignChannel), default=CampaignChannel.SMS)
    subject: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    message: Mapped[str] = mapped_column(Text)
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[CampaignStatus] = mapped_column(Enum(CampaignStatus), default=CampaignStatus.DRAFT)
    sent_count: Mapped[int] = mapped_column(Integer, default=0)
    cost: Mapped[float] = mapped_column(Float, default=0.0)
    
    group_id: Mapped[Optional[int]] = mapped_column(ForeignKey("customer_groups.id"), nullable=True)
    group: Mapped[Optional["app.modules.customers.models.CustomerGroup"]] = relationship("app.modules.customers.models.CustomerGroup")


class MessagingWallet(TimeStampedModel):
    """Internal wallet for SMS & WhatsApp credits."""
    __tablename__ = "messaging_wallets"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    sms_balance: Mapped[int] = mapped_column(Integer, default=0)
    whatsapp_balance: Mapped[int] = mapped_column(Integer, default=0)
    
    # Provider settings (stored as JSON)
    sms_provider: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    sms_provider_config: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    whatsapp_provider: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    whatsapp_provider_config: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    transactions: Mapped[list["WalletTransaction"]] = relationship(
        "WalletTransaction", back_populates="wallet", order_by="WalletTransaction.created_at.desc()"
    )


class WalletTransaction(TimeStampedModel):
    """Log of every top-up, deduction, and refund."""
    __tablename__ = "wallet_transactions"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    wallet_id: Mapped[int] = mapped_column(ForeignKey("messaging_wallets.id"))
    transaction_type: Mapped[TransactionType] = mapped_column(Enum(TransactionType))
    channel: Mapped[CampaignChannel] = mapped_column(Enum(CampaignChannel))
    amount: Mapped[int] = mapped_column(Integer)  # Number of messages
    cost_sar: Mapped[float] = mapped_column(Float, default=0.0)  # Monetary cost in SAR
    description: Mapped[str] = mapped_column(String(500))
    reference_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # Campaign ID or payment ref
    balance_after: Mapped[int] = mapped_column(Integer, default=0)
    
    wallet: Mapped["MessagingWallet"] = relationship("MessagingWallet", back_populates="transactions")


class MessageLog(TimeStampedModel):
    """Individual message delivery log for each recipient."""
    __tablename__ = "message_logs"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    campaign_id: Mapped[int] = mapped_column(ForeignKey("campaigns.id"))
    recipient_phone: Mapped[str] = mapped_column(String(20))
    channel: Mapped[CampaignChannel] = mapped_column(Enum(CampaignChannel))
    status: Mapped[MessageStatus] = mapped_column(Enum(MessageStatus), default=MessageStatus.PENDING)
    provider_message_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    campaign: Mapped["Campaign"] = relationship("Campaign")
