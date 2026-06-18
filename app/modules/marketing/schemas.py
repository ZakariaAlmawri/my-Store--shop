from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class CampaignChannel(str, Enum):
    EMAIL = "email"
    SMS = "sms"
    WHATSAPP = "whatsapp"


class CampaignStatus(str, Enum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    SENDING = "sending"
    SENT = "sent"
    FAILED = "failed"


class TransactionType(str, Enum):
    TOPUP = "topup"
    DEDUCTION = "deduction"
    REFUND = "refund"


# ==================== Campaign Schemas ====================

class CampaignCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    channel: CampaignChannel = CampaignChannel.SMS
    subject: Optional[str] = Field(None, max_length=255)
    message: str = Field(..., min_length=1)
    group_id: Optional[int] = None
    scheduled_at: Optional[datetime] = None


class CampaignUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=255)
    channel: Optional[CampaignChannel] = None
    subject: Optional[str] = Field(None, max_length=255)
    message: Optional[str] = None
    group_id: Optional[int] = None
    scheduled_at: Optional[datetime] = None
    status: Optional[CampaignStatus] = None


class CampaignResponse(BaseModel):
    id: int
    name: str
    channel: str
    subject: Optional[str]
    message: str
    status: str
    sent_count: int
    cost: float = 0.0
    group_id: Optional[int]
    group_name: Optional[str] = None
    scheduled_at: Optional[datetime]
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CampaignListResponse(BaseModel):
    campaigns: list[CampaignResponse]
    total: int


class CampaignStats(BaseModel):
    total_campaigns: int = 0
    sent_campaigns: int = 0
    draft_campaigns: int = 0
    scheduled_campaigns: int = 0


# ==================== Wallet Schemas ====================

class WalletResponse(BaseModel):
    id: int
    sms_balance: int = 0
    whatsapp_balance: int = 0
    sms_provider: Optional[str] = None
    whatsapp_provider: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TopUpRequest(BaseModel):
    channel: CampaignChannel
    package_id: str
    payment_method: str = "credit_card" # credit_card, mada, apple_pay, etc.
    payment_token: Optional[str] = None # Token from payment gateway (e.g., Moyasar)  # e.g. "sms_500", "sms_1000", "wa_500"


class TopUpResponse(BaseModel):
    success: bool
    message: str
    new_balance: int
    transaction_id: int
    amount: int
    cost_sar: float


class WalletTransactionResponse(BaseModel):
    id: int
    transaction_type: str
    channel: str
    amount: int
    cost_sar: float
    description: str
    reference_id: Optional[str] = None
    balance_after: int
    created_at: datetime

    class Config:
        from_attributes = True


class PackageInfo(BaseModel):
    id: str
    name: str
    channel: str
    messages: int
    price_sar: float
    price_per_msg: float
    is_popular: bool = False


class ProviderSettingsUpdate(BaseModel):
    sms_provider: Optional[str] = None
    sms_api_key: Optional[str] = None
    sms_sender_id: Optional[str] = None
    whatsapp_provider: Optional[str] = None
    whatsapp_api_key: Optional[str] = None
    whatsapp_phone_id: Optional[str] = None
class DiscountType(str, Enum):
    PERCENTAGE = "percentage"
    FIXED_AMOUNT = "fixed_amount"
    BOGO = "bogo" # Buy One Get One (Future)

class CouponBase(BaseModel):
    code: str = Field(..., min_length=3, max_length=50)
    description: Optional[str] = Field(None, max_length=255)
    discount_type: DiscountType
    value: float
    max_discount_value: Optional[float] = None
    free_shipping: bool = False
    min_spend: float = 0.0
    usage_limit: Optional[int] = None
    usage_limit_per_user: Optional[int] = None
    applicable_to: str = "all" # all, specific_categories, specific_products
    exclude_discounted_products: bool = False
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    is_active: bool = True
    sales_channels: dict = {} # e.g. {"web": true}

class CouponCreate(CouponBase):
    product_ids: list[str] = [] # List of Product UUIDs
    category_ids: list[str] = [] # List of Category UUIDs

class CouponUpdate(BaseModel):
    code: Optional[str] = None
    description: Optional[str] = None
    discount_type: Optional[DiscountType] = None
    value: Optional[float] = None
    max_discount_value: Optional[float] = None
    free_shipping: Optional[bool] = None
    min_spend: Optional[float] = None
    usage_limit: Optional[int] = None
    usage_limit_per_user: Optional[int] = None
    applicable_to: Optional[str] = None
    exclude_discounted_products: Optional[bool] = None
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    is_active: Optional[bool] = None
    sales_channels: Optional[dict] = None
    product_ids: Optional[list[str]] = None
    category_ids: Optional[list[str]] = None

class CouponResponse(CouponBase):
    id: int
    used_count: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    # We will fetch these separately or include them if needed
    product_ids: list[str] = []
    category_ids: list[str] = []

    class Config:
        from_attributes = True

class CouponStats(BaseModel):
    total_coupons: int = 0
    active_coupons: int = 0
    total_uses: int = 0


# ==================== Bundle Offer Schemas ====================

class BundleOfferCreate(BaseModel):
    name_ar: str = Field(..., min_length=1, max_length=100)
    name_en: Optional[str] = Field(None, max_length=100)
    description_ar: Optional[str] = None
    description_en: Optional[str] = None
    offer_type: str  # percentage, fixed_amount, free_product
    discount_value: Optional[float] = None
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    is_active: bool = True
    trigger_type: str = "specific_products"  # specific_products | specific_categories
    trigger_quantity: int = 1
    reward_quantity: Optional[int] = 1
    exclude_discounted: bool = False
    usage_limit: Optional[int] = None
    usage_limit_per_user: Optional[int] = None
    sales_channels: dict = {}
    # Relations
    trigger_product_ids: list[str] = []
    trigger_category_ids: list[str] = []
    reward_product_ids: list[str] = []

class BundleOfferUpdate(BaseModel):
    name_ar: Optional[str] = None
    name_en: Optional[str] = None
    description_ar: Optional[str] = None
    description_en: Optional[str] = None
    offer_type: Optional[str] = None
    discount_value: Optional[float] = None
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    is_active: Optional[bool] = None
    trigger_type: Optional[str] = None
    trigger_quantity: Optional[int] = None
    reward_quantity: Optional[int] = None
    exclude_discounted: Optional[bool] = None
    usage_limit: Optional[int] = None
    usage_limit_per_user: Optional[int] = None
    sales_channels: Optional[dict] = None
    trigger_product_ids: Optional[list[str]] = None
    trigger_category_ids: Optional[list[str]] = None
    reward_product_ids: Optional[list[str]] = None

class BundleOfferResponse(BaseModel):
    id: int
    name_ar: str
    name_en: Optional[str] = None
    description_ar: Optional[str] = None
    description_en: Optional[str] = None
    offer_type: str
    discount_value: Optional[float] = None
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    is_active: bool
    trigger_type: str
    trigger_quantity: int
    reward_quantity: Optional[int] = None
    exclude_discounted: bool = False
    usage_limit: Optional[int] = None
    usage_limit_per_user: Optional[int] = None
    used_count: int = 0
    sales_channels: dict = {}
    created_at: datetime
    updated_at: Optional[datetime] = None
    # Relations
    trigger_product_ids: list[str] = []
    trigger_category_ids: list[str] = []
    reward_product_ids: list[str] = []

    class Config:
        from_attributes = True

class BundleOfferStats(BaseModel):
    total_bundles: int = 0
    active_bundles: int = 0
    scheduled_bundles: int = 0
