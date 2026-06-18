
from typing import Optional, Dict
from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import String, Float, Boolean, Enum, JSON, Integer, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship, backref
from app.core.models import TimeStampedModel

class ShippingConditionType(str, PyEnum):
    FIXED = "fixed"
    WEIGHT_BASED = "weight_based"
    PRICE_BASED = "price_based"

class StoreSettings(TimeStampedModel):
    __tablename__ = "store_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    store_name: Mapped[str] = mapped_column(String(255), default="My Store")
    logo_url: Mapped[Optional[str]] = mapped_column(String(500))
    support_email: Mapped[Optional[str]] = mapped_column(String(255))
    support_phone: Mapped[Optional[str]] = mapped_column(String(50))
    iban: Mapped[Optional[str]] = mapped_column(String(100))
    vat_id: Mapped[Optional[str]] = mapped_column(String(50))
    tax_inclusive: Mapped[bool] = mapped_column(Boolean, default=True)
    tax_rate: Mapped[float] = mapped_column(Float, default=0.15) # Deprecated
    # Tax & VAT Settings
    is_vat_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    prices_include_vat: Mapped[bool] = mapped_column(Boolean, default=False)
    apply_vat_to_shipping: Mapped[bool] = mapped_column(Boolean, default=False)
    display_prices_with_vat: Mapped[bool] = mapped_column(Boolean, default=False)
    default_tax_rate: Mapped[float] = mapped_column(Float, default=0.0) # General tax rate if no country specific

    # Staff Notifications
    staff_notifications: Mapped[Dict] = mapped_column(JSON, default={
        "new": False,
        "processing": False,
        "ready": False,
        "delivering": False,
        "completed": False,
        "cancelled": False
    })
    staff_emails: Mapped[Dict] = mapped_column(JSON, default=[]) # List of email strings
    
    # Question Notifications
    is_question_customer_notification_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    is_question_merchant_notification_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    question_notification_email: Mapped[Optional[str]] = mapped_column(String(255))

    # Store Information (New Fields)
    store_desc: Mapped[Optional[str]] = mapped_column(String(500))
    commercial_activity_type: Mapped[Optional[str]] = mapped_column(String(50))
    commercial_name: Mapped[Optional[str]] = mapped_column(String(255))
    commercial_registration_number: Mapped[Optional[str]] = mapped_column(String(50))
    commercial_registration_name: Mapped[Optional[str]] = mapped_column(String(255))
    is_manager_owner: Mapped[bool] = mapped_column(Boolean, default=True)
    owner_name: Mapped[Optional[str]] = mapped_column(String(100))
    owner_phone: Mapped[Optional[str]] = mapped_column(String(50))

    # SEO Settings
    seo_title_ar: Mapped[Optional[str]] = mapped_column(String(255))
    seo_title_en: Mapped[Optional[str]] = mapped_column(String(255))
    seo_desc_ar: Mapped[Optional[str]] = mapped_column(String(500))
    seo_desc_en: Mapped[Optional[str]] = mapped_column(String(500))

    show_address_in_storefront: Mapped[bool] = mapped_column(Boolean, default=False)
    use_google_maps_location: Mapped[bool] = mapped_column(Boolean, default=False)
    timezone: Mapped[Optional[str]] = mapped_column(String(50))
    address_street: Mapped[Optional[str]] = mapped_column(String(255))
    address_city: Mapped[Optional[str]] = mapped_column(String(100))
    address_country: Mapped[Optional[str]] = mapped_column(String(100))
    address_lat: Mapped[Optional[float]] = mapped_column(Float)
    address_lng: Mapped[Optional[float]] = mapped_column(Float)

    # Detailed Commercial Fields
    national_id: Mapped[Optional[str]] = mapped_column(String(50))
    branches_count: Mapped[Optional[int]] = mapped_column(Integer)
    employees_count: Mapped[Optional[int]] = mapped_column(Integer)
    electronic_activity: Mapped[Optional[str]] = mapped_column(String(100))
    electronic_activity_type: Mapped[Optional[str]] = mapped_column(String(100))

    # File URLs
    national_id_image: Mapped[Optional[str]] = mapped_column(String(500))
    tax_certificate_image: Mapped[Optional[str]] = mapped_column(String(500))
    freelance_certificate_image: Mapped[Optional[str]] = mapped_column(String(500))
    ecommerce_auth_certificate_image: Mapped[Optional[str]] = mapped_column(String(500))
    bank_certificate_image: Mapped[Optional[str]] = mapped_column(String(500))
    activity_license_image: Mapped[Optional[str]] = mapped_column(String(500))
    commercial_registration_image_url: Mapped[Optional[str]] = mapped_column(String(500))

    # Brand Identity
    primary_color: Mapped[Optional[str]] = mapped_column(String(7), default="#4f46e5")
    secondary_color: Mapped[Optional[str]] = mapped_column(String(7), default="#f8fafc")
    logo_ar_url: Mapped[Optional[str]] = mapped_column(String(500))
    logo_en_url: Mapped[Optional[str]] = mapped_column(String(500))
    favicon_url: Mapped[Optional[str]] = mapped_column(String(500))
    cover_image_url: Mapped[Optional[str]] = mapped_column(String(500))
    copyright_text_ar: Mapped[Optional[str]] = mapped_column(String(500))
    copyright_text_en: Mapped[Optional[str]] = mapped_column(String(500))
    browser_title: Mapped[Optional[str]] = mapped_column(String(255))
    social_instagram: Mapped[Optional[str]] = mapped_column(String(500))
    social_facebook: Mapped[Optional[str]] = mapped_column(String(500))
    social_twitter: Mapped[Optional[str]] = mapped_column(String(500))
    social_tiktok: Mapped[Optional[str]] = mapped_column(String(500))
    social_snapchat: Mapped[Optional[str]] = mapped_column(String(500))
    social_maroof: Mapped[Optional[str]] = mapped_column(String(500))
    social_website: Mapped[Optional[str]] = mapped_column(String(500))

    # Header Menu Toggles
    menu_show_home: Mapped[bool] = mapped_column(Boolean, default=True)
    menu_show_all_products: Mapped[bool] = mapped_column(Boolean, default=True)
    menu_show_all_categories: Mapped[bool] = mapped_column(Boolean, default=True)

    # Maintenance Mode / Working Hours
    maintenance_mode_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    maintenance_type: Mapped[str] = mapped_column(String(50), default="fully_closed") # 'fully_closed', 'stop_orders'
    maintenance_period_type: Mapped[str] = mapped_column(String(50), default="unlimited") # 'unlimited', 'minutes', 'hours', 'scheduled'
    maintenance_minutes: Mapped[Optional[int]] = mapped_column(Integer)
    maintenance_hours: Mapped[Optional[int]] = mapped_column(Integer)
    maintenance_start_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    maintenance_end_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    maintenance_show_countdown: Mapped[bool] = mapped_column(Boolean, default=False)
    maintenance_title_ar: Mapped[Optional[str]] = mapped_column(String(255))
    maintenance_title_en: Mapped[Optional[str]] = mapped_column(String(255))
    maintenance_message_ar: Mapped[Optional[str]] = mapped_column(String(1000))
    maintenance_message_en: Mapped[Optional[str]] = mapped_column(String(1000))
    maintenance_daily_schedule: Mapped[Dict] = mapped_column(JSON, default={})


class NotificationEventType(str, PyEnum):
    ORDER_CREATED = "order_created"
    ORDER_PROCESSING = "order_processing"
    ORDER_READY = "order_ready"
    ORDER_SHIPPED = "order_shipped"
    ORDER_DELIVERED = "order_delivered"
    ORDER_COMPLETED = "order_completed"
    ORDER_CANCELLED = "order_cancelled"

class NotificationChannel(str, PyEnum):
    SMS = "sms"
    WHATSAPP = "whatsapp"
    EMAIL = "email"

class NotificationTemplate(TimeStampedModel):
    __tablename__ = "notification_templates"

    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(Integer, default=1) # Single store for now
    event_type: Mapped[NotificationEventType] = mapped_column(Enum(NotificationEventType, values_callable=lambda x: [e.value for e in x]))
    channel: Mapped[NotificationChannel] = mapped_column(Enum(NotificationChannel, values_callable=lambda x: [e.value for e in x]))
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    message_template_ar: Mapped[Optional[str]] = mapped_column(String(500))
    message_template_en: Mapped[Optional[str]] = mapped_column(String(500))


class LegalPage(TimeStampedModel):
    __tablename__ = "legal_pages"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(50), unique=True, index=True) # privacy, terms, refund, complaints, license
    title_ar: Mapped[str] = mapped_column(String(255))
    title_en: Mapped[str] = mapped_column(String(255))
    content_ar: Mapped[Optional[str]] = mapped_column(String) # Text or HTML
    content_en: Mapped[Optional[str]] = mapped_column(String)
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True)
    is_customer_visible: Mapped[bool] = mapped_column(Boolean, default=True)
    show_in_checkout: Mapped[bool] = mapped_column(Boolean, default=False)
    locations: Mapped[Dict] = mapped_column(JSON, default=["footer"]) # 'footer', 'header', etc.



class PaymentConfig(TimeStampedModel):
    __tablename__ = "payment_configs"

    id: Mapped[int] = mapped_column(primary_key=True)
    provider_name: Mapped[str] = mapped_column(String(100), unique=True)
    display_name: Mapped[str] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    config: Mapped[Dict] = mapped_column(JSON, default={})

class ShippingRule(TimeStampedModel):
    __tablename__ = "shipping_rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    zone: Mapped[str] = mapped_column(String(100), default="All")
    condition_type: Mapped[ShippingConditionType] = mapped_column(Enum(ShippingConditionType), default=ShippingConditionType.FIXED)
    condition_value: Mapped[float] = mapped_column(Float, default=0.0)
    cost: Mapped[float] = mapped_column(Float, default=0.0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

class StoreLanguage(TimeStampedModel):
    __tablename__ = "store_languages"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True)  # e.g., 'ar', 'en'
    name: Mapped[str] = mapped_column(String(50))  # e.g., 'Arabic'
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    flag_code: Mapped[Optional[str]] = mapped_column(String(10))  # For UI flag icon

class Currency(TimeStampedModel):
    __tablename__ = "store_currencies"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True)  # e.g., 'SAR', 'USD'
    name: Mapped[str] = mapped_column(String(50))
    symbol: Mapped[str] = mapped_column(String(10))  # e.g., 'ر.س', '$'
    exchange_rate: Mapped[float] = mapped_column(Float, default=1.0)  # Relative to default currency
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)

class AddressCollectionMethod(str, PyEnum):
    MAP = "map"
    MANUAL = "manual"
    GOOGLE_AUTOCOMPLETE = "google_autocomplete"

class CheckoutConfig(TimeStampedModel):
    __tablename__ = "checkout_configs"

    id: Mapped[int] = mapped_column(primary_key=True)
    address_collection_method: Mapped[AddressCollectionMethod] = mapped_column(Enum(AddressCollectionMethod), default=AddressCollectionMethod.MAP)
    enable_apple_pay_quick: Mapped[bool] = mapped_column(Boolean, default=False)
    enable_sms_login: Mapped[bool] = mapped_column(Boolean, default=False)
    enable_email_login: Mapped[bool] = mapped_column(Boolean, default=True)
    is_email_mandatory: Mapped[bool] = mapped_column(Boolean, default=False)
    enable_whatsapp_login: Mapped[bool] = mapped_column(Boolean, default=False)
    show_apple_pay_on_other_browsers: Mapped[bool] = mapped_column(Boolean, default=False)
    enable_stacked_discounts: Mapped[bool] = mapped_column(Boolean, default=False)
    allow_guest_checkout: Mapped[bool] = mapped_column(Boolean, default=True)
    enabled_payment_methods: Mapped[Dict] = mapped_column(JSON, default=["online", "cod", "bank_transfer"])
    enable_customer_notes: Mapped[bool] = mapped_column(Boolean, default=True)
    enable_one_step_checkout: Mapped[bool] = mapped_column(Boolean, default=True)
    show_pickup_items: Mapped[bool] = mapped_column(Boolean, default=False)
    allow_b2b_checkout: Mapped[bool] = mapped_column(Boolean, default=False)

class GiftingConfig(TimeStampedModel):
    __tablename__ = "gifting_configs"

    id: Mapped[int] = mapped_column(primary_key=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    enable_custom_message: Mapped[bool] = mapped_column(Boolean, default=True)
    price_visible: Mapped[bool] = mapped_column(Boolean, default=False)
    service_fee: Mapped[float] = mapped_column(Float, default=0.0)

class InvoiceConfig(TimeStampedModel):
    __tablename__ = "invoice_configs"

    id: Mapped[int] = mapped_column(primary_key=True)
    create_invoice_automatically: Mapped[bool] = mapped_column(Boolean, default=True)
    email_invoice_to_admin: Mapped[bool] = mapped_column(Boolean, default=True)
    email_invoice_to_customer: Mapped[bool] = mapped_column(Boolean, default=True)
    show_qr_code: Mapped[bool] = mapped_column(Boolean, default=True)
    show_barcode: Mapped[bool] = mapped_column(Boolean, default=True)
    show_order_status: Mapped[bool] = mapped_column(Boolean, default=False)
    show_expected_delivery: Mapped[bool] = mapped_column(Boolean, default=False)
    show_sku: Mapped[bool] = mapped_column(Boolean, default=False)
    show_product_image: Mapped[bool] = mapped_column(Boolean, default=False)
    show_weight: Mapped[bool] = mapped_column(Boolean, default=False)
    show_discount_code: Mapped[bool] = mapped_column(Boolean, default=False)
    show_tax_number: Mapped[bool] = mapped_column(Boolean, default=True)
    show_product_description: Mapped[bool] = mapped_column(Boolean, default=True)

class OrderSettings(TimeStampedModel):
    __tablename__ = "order_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    is_guest_checkout_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    auto_complete_paid_orders: Mapped[bool] = mapped_column(Boolean, default=False)
    auto_ready_paid_orders: Mapped[bool] = mapped_column(Boolean, default=False)
    enable_reorder: Mapped[bool] = mapped_column(Boolean, default=False)
    min_order_limit_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    min_order_limit: Mapped[float] = mapped_column(Float, default=0.0)
    max_order_limit_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    max_order_limit: Mapped[float] = mapped_column(Float, default=0.0)

class ProductSettings(TimeStampedModel):
    __tablename__ = "product_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    show_similar_products: Mapped[bool] = mapped_column(Boolean, default=True)
    return_cancelled_quantity: Mapped[bool] = mapped_column(Boolean, default=True) # Return products to stock when order is cancelled
    show_similar_on_product_page: Mapped[bool] = mapped_column(Boolean, default=True)
    similar_products_limit: Mapped[int] = mapped_column(Integer, default=4)
    show_low_stock_warning: Mapped[bool] = mapped_column(Boolean, default=True) # Show remaining qty when low
    low_stock_threshold: Mapped[int] = mapped_column(Integer, default=10)
    set_max_quantity_per_cart: Mapped[bool] = mapped_column(Boolean, default=False) # Limit max qty per product purchase
    max_quantity_per_cart: Mapped[int] = mapped_column(Integer, default=10)
    show_purchase_count: Mapped[bool] = mapped_column(Boolean, default=True)
    min_purchase_count_to_show: Mapped[int] = mapped_column(Integer, default=0)
    show_out_of_stock_at_end: Mapped[bool] = mapped_column(Boolean, default=False)


class ShippingConstraint(TimeStampedModel):
    __tablename__ = "shipping_constraints"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    shipping_company_ids: Mapped[Dict] = mapped_column(JSON, default=[]) # List of IDs/Names
    custom_error_message: Mapped[Optional[str]] = mapped_column(String(500))
    is_custom_error_enabled: Mapped[bool] = mapped_column(Boolean, default=False)

    conditions: Mapped[list["ShippingConstraintCondition"]] = relationship("ShippingConstraintCondition", back_populates="constraint", cascade="all, delete-orphan")

class ShippingConstraintCondition(TimeStampedModel):
    __tablename__ = "shipping_constraint_conditions"

    id: Mapped[int] = mapped_column(primary_key=True)
    constraint_id: Mapped[int] = mapped_column(ForeignKey("shipping_constraints.id"))
    type: Mapped[str] = mapped_column(String(50)) # CART_TOTAL, PRODUCT, etc.
    operator: Mapped[Optional[str]] = mapped_column(String(20)) # EQ, GT, LT, IN
    value: Mapped[Dict] = mapped_column(JSON, default={}) # {min: 10, max: 100} or [ids]

    constraint: Mapped["ShippingConstraint"] = relationship("ShippingConstraint", back_populates="conditions")


class PaymentConstraint(TimeStampedModel):
    __tablename__ = "payment_constraints"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    payment_method_ids: Mapped[Dict] = mapped_column(JSON, default=[]) # List of Strings (cod, stripe, etc.)
    custom_error_message: Mapped[Optional[str]] = mapped_column(String(500))
    is_custom_error_enabled: Mapped[bool] = mapped_column(Boolean, default=False)

    conditions: Mapped[list["PaymentConstraintCondition"]] = relationship("PaymentConstraintCondition", back_populates="constraint", cascade="all, delete-orphan")


class PaymentConstraintCondition(TimeStampedModel):
    __tablename__ = "payment_constraint_conditions"

    id: Mapped[int] = mapped_column(primary_key=True)
    constraint_id: Mapped[int] = mapped_column(ForeignKey("payment_constraints.id"))
    type: Mapped[str] = mapped_column(String(50)) 
    operator: Mapped[Optional[str]] = mapped_column(String(20))
    value: Mapped[Dict] = mapped_column(JSON, default={}) 

    constraint: Mapped["PaymentConstraint"] = relationship("PaymentConstraint", back_populates="conditions")

class CountryTax(TimeStampedModel):
    __tablename__ = "country_taxes"

    id: Mapped[int] = mapped_column(primary_key=True)
    country_code: Mapped[str] = mapped_column(String(10)) # unique per store ideally, but simple here
    country_name: Mapped[str] = mapped_column(String(100))
    tax_number: Mapped[Optional[str]] = mapped_column(String(50))
    tax_rate: Mapped[float] = mapped_column(Float, default=0.0)
    vat_certificate_url: Mapped[Optional[str]] = mapped_column(String(500))
    # Footer display options
    display_tax_number_in_footer: Mapped[bool] = mapped_column(Boolean, default=True)
    display_vat_certificate_in_footer: Mapped[bool] = mapped_column(Boolean, default=True)


class MenuItemLinkType(str, PyEnum):
    PRODUCT = "product"
    CATEGORY = "category"
    LEGAL_PAGE = "legal_page"
    CUSTOM_PAGE = "custom_page"
    EXTERNAL = "external"


class MenuItem(TimeStampedModel):
    """Navigation menu item with tree structure for sub-menus."""
    __tablename__ = "menu_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[Optional[int]] = mapped_column(ForeignKey("menu_items.id"), nullable=True, index=True)
    label_ar: Mapped[str] = mapped_column(String(255))
    label_en: Mapped[Optional[str]] = mapped_column(String(255))
    link_type: Mapped[str] = mapped_column(String(50))  # product, category, legal_page, custom_page, external
    link_value: Mapped[Optional[str]] = mapped_column(String(500))  # ID, slug, or full URL
    link_label: Mapped[Optional[str]] = mapped_column(String(255))  # human-readable reference
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Self-referential relationship for sub-menus
    children = relationship(
        "MenuItem",
        backref=backref("parent", remote_side="MenuItem.id"),
        cascade="all, delete-orphan",
        order_by="MenuItem.sort_order",
        lazy="selectin",
    )

# --- Custom Fields Engine Models ---

class CustomEntity(str, PyEnum):
    PRODUCT = "product"
    CATEGORY = "category"
    PAGE = "page"

class CustomFieldType(str, PyEnum):
    TEXT = "text"
    NUMBER = "number"
    IMAGE = "image"
    FILE = "file"
    DROPDOWN = "dropdown"
    DATE = "date"
    BOOLEAN = "boolean"

class CustomField(TimeStampedModel):
    __tablename__ = "custom_fields"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entity_type: Mapped[CustomEntity] = mapped_column(Enum(CustomEntity))
    key: Mapped[str] = mapped_column(String(50)) # Programmatic key (e.g. 'material')
    label_ar: Mapped[str] = mapped_column(String(200))
    label_en: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    field_type: Mapped[CustomFieldType] = mapped_column(Enum(CustomFieldType))
    options: Mapped[Optional[list]] = mapped_column(JSON, nullable=True) # For dropdowns
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_required: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    __table_args__ = (
        # Unique key per entity type
        UniqueConstraint('entity_type', 'key', name='uq_custom_field_key'),
    )

class CustomFieldValue(TimeStampedModel):
    __tablename__ = "custom_field_values"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    field_id: Mapped[int] = mapped_column(ForeignKey('custom_fields.id', ondelete="CASCADE"))
    entity_id: Mapped[str] = mapped_column(String(50)) # Polymorphic ID (String to support UUIDs)
    entity_type: Mapped[CustomEntity] = mapped_column(Enum(CustomEntity)) # Redundant but useful for filtering
    value: Mapped[dict] = mapped_column(JSON) # e.g. {"value": "Red"} or {"urls": [...]}

    field: Mapped["CustomField"] = relationship("CustomField", backref="values")

class OrderNotificationSetting(TimeStampedModel):
    __tablename__ = "order_notification_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status_key: Mapped[str] = mapped_column(String(50)) # e.g. new, processing, ready, shipping, completed
    channel: Mapped[str] = mapped_column(String(20)) # e.g. sms, whatsapp
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    message_text: Mapped[Optional[str]] = mapped_column(String(1000))
    recipient_role_ids: Mapped[Optional[Dict]] = mapped_column(JSON, nullable=True) # List of role/workgroup IDs

class AbandonedCartConfig(TimeStampedModel):
    __tablename__ = "abandoned_cart_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    first_reminder_hours: Mapped[int] = mapped_column(Integer, default=2)
    second_reminder_hours: Mapped[int] = mapped_column(Integer, default=24)
    third_reminder_hours: Mapped[int] = mapped_column(Integer, default=72)
    discount_code_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    template_id_1: Mapped[Optional[int]] = mapped_column(ForeignKey("notification_templates.id"), nullable=True)
    template_id_2: Mapped[Optional[int]] = mapped_column(ForeignKey("notification_templates.id"), nullable=True)
    template_id_3: Mapped[Optional[int]] = mapped_column(ForeignKey("notification_templates.id"), nullable=True)
    target_registered_only: Mapped[bool] = mapped_column(Boolean, default=True)

class ReviewRequestConfig(TimeStampedModel):
    __tablename__ = "review_request_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    send_after_delivery_days: Mapped[int] = mapped_column(Integer, default=7)
    template_id: Mapped[Optional[int]] = mapped_column(ForeignKey("notification_templates.id"), nullable=True)
    include_product_specific_links: Mapped[bool] = mapped_column(Boolean, default=True)

class BusinessHours(TimeStampedModel):
    __tablename__ = "business_hours"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store_id: Mapped[int] = mapped_column(Integer, default=1)
    day_of_week: Mapped[int] = mapped_column(Integer)  # 0=Sun, 1=Mon ... 6=Sat
    open_time: Mapped[Optional[str]] = mapped_column(String(10), default="09:00")  # HH:MM
    close_time: Mapped[Optional[str]] = mapped_column(String(10), default="21:00")
    is_closed: Mapped[bool] = mapped_column(Boolean, default=False)

class StoreHoliday(TimeStampedModel):
    __tablename__ = "store_holidays"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store_id: Mapped[int] = mapped_column(Integer, default=1)
    date: Mapped[str] = mapped_column(String(10))  # YYYY-MM-DD
    description_ar: Mapped[Optional[str]] = mapped_column(String(255))
    description_en: Mapped[Optional[str]] = mapped_column(String(255))
    is_recurring: Mapped[bool] = mapped_column(Boolean, default=False)

class ApiToken(TimeStampedModel):
    __tablename__ = "api_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store_id: Mapped[int] = mapped_column(Integer, default=1)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(String(100))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    scopes: Mapped[Dict] = mapped_column(JSON, default=[])
    last_used_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    expires_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class ExportJob(TimeStampedModel):
    """Tracks async data export jobs (orders, products, customers)."""
    __tablename__ = "export_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store_id: Mapped[int] = mapped_column(Integer, default=1)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    entity_type: Mapped[str] = mapped_column(String(50))  # orders, products, customers
    filters_applied: Mapped[Dict] = mapped_column(JSON, default={})
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending, processing, done, failed
    file_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    row_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    requested_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    completed_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)


class AuditLog(TimeStampedModel):
    """Immutable audit trail for security-sensitive operations."""
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    action: Mapped[str] = mapped_column(String(100))  # data_export, token_create, etc.
    entity: Mapped[str] = mapped_column(String(100))  # orders, products, etc.
    user_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    details: Mapped[Dict] = mapped_column(JSON, default={})
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)



class StoreDomain(TimeStampedModel):
    """Custom domains for the storefront."""
    __tablename__ = "store_domains"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    store_id: Mapped[int] = mapped_column(Integer, default=1)
    domain: Mapped[str] = mapped_column(String(255), unique=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_token: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    ssl_status: Mapped[str] = mapped_column(String(20), default="pending")  # pending, active, error


class NotificationOutboxStatus(str, PyEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class NotificationOutbox(TimeStampedModel):
    """Database-backed outbox for asynchronous notification processing (emails, SMS)."""
    __tablename__ = "notification_outbox"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    event_type: Mapped[str] = mapped_column(String(50), nullable=True) # e.g. order_created
    status: Mapped[NotificationOutboxStatus] = mapped_column(Enum(NotificationOutboxStatus), default=NotificationOutboxStatus.PENDING, index=True)
    
    retries: Mapped[int] = mapped_column(Integer, default=0)
    error_log: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)
    next_retry_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Optional context if we need to pass arbitrary payload data
    payload: Mapped[Optional[Dict]] = mapped_column(JSON, nullable=True)

