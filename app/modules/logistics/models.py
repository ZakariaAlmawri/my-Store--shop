from sqlalchemy import String, Float, Boolean, ForeignKey, JSON, Integer, Text, Date, DateTime, Enum as SAEnum
from app.core.encryption import encrypt_string, decrypt_string
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.models import TimeStampedModel
from typing import Optional, List, Dict
from datetime import date, datetime
import enum


# ═══════════════════════════════════════════════════════════════════════════════
# ENUMS
# ═══════════════════════════════════════════════════════════════════════════════

class ZoneType(str, enum.Enum):
    COUNTRY = "country"
    REGION = "region"
    CITY = "city"


class ShippingType(str, enum.Enum):
    STANDARD = "standard"
    EXPRESS = "express"
    SAME_DAY = "same_day"
    NEXT_DAY = "next_day"
    SCHEDULED = "scheduled"
    PICKUP = "pickup"


# ═══════════════════════════════════════════════════════════════════════════════
# SHIPPING COMPANY
# ═══════════════════════════════════════════════════════════════════════════════

class ShippingCompany(TimeStampedModel):
    """
    Shipping company with contract details and optional API integration.
    Sensitive fields (api_key, api_secret, webhook_secret) are encrypted at rest.
    Soft-deletable via deleted_at.
    """
    __tablename__ = "shipping_companies"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    slug: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    logo_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    tracking_url_template: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # ── New fields ────────────────────────────────────────────────────
    country_coverage: Mapped[Optional[List]] = mapped_column(JSON, default=list, nullable=True)
    integration_type: Mapped[str] = mapped_column(String(10), default="manual")  # "api" | "manual"

    # Contract
    contract_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    contract_start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    contract_end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    # API Integration fields (encrypted at rest)
    api_base_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    _api_key: Mapped[Optional[str]] = mapped_column("api_key_enc", String(1000), nullable=True)
    _api_secret: Mapped[Optional[str]] = mapped_column("api_secret_enc", String(1000), nullable=True)
    account_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    webhook_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    _webhook_secret: Mapped[Optional[str]] = mapped_column("webhook_secret_enc", String(1000), nullable=True)

    # Notes
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Soft delete
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Legacy JSON config (kept for Aramex/SMSA provider compatibility)
    _integration_config: Mapped[Dict] = mapped_column("integration_config", JSON, default=dict)

    # ── Encrypted property helpers ────────────────────────────────────

    @property
    def api_key(self) -> Optional[str]:
        return decrypt_string(self._api_key) if self._api_key else None

    @api_key.setter
    def api_key(self, value: Optional[str]):
        self._api_key = encrypt_string(value) if value else None

    @property
    def api_secret(self) -> Optional[str]:
        return decrypt_string(self._api_secret) if self._api_secret else None

    @api_secret.setter
    def api_secret(self, value: Optional[str]):
        self._api_secret = encrypt_string(value) if value else None

    @property
    def webhook_secret(self) -> Optional[str]:
        return decrypt_string(self._webhook_secret) if self._webhook_secret else None

    @webhook_secret.setter
    def webhook_secret(self, value: Optional[str]):
        self._webhook_secret = encrypt_string(value) if value else None

    # Legacy integration config (Aramex / SMSA providers)
    @property
    def integration_config(self) -> Dict:
        from app.core.encryption import decrypt_dict_secrets
        return decrypt_dict_secrets(
            self._integration_config or {},
            ["api_key", "account_number", "account_pin", "secret_key"]
        )

    @integration_config.setter
    def integration_config(self, value: Dict):
        from app.core.encryption import encrypt_dict_secrets
        self._integration_config = encrypt_dict_secrets(
            value or {},
            ["api_key", "account_number", "account_pin", "secret_key"]
        )

    # ── Helpers ───────────────────────────────────────────────────────

    def mask_secret(self, value: Optional[str]) -> Optional[str]:
        """Return '****xxxx' representation of a secret."""
        if not value:
            return None
        if len(value) <= 4:
            return "****"
        return "****" + value[-4:]

    def to_list_dict(self) -> dict:
        """Serialise for the list API — secrets are masked."""
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "logo_url": self.logo_url,
            "is_active": self.is_active,
            "country_coverage": self.country_coverage or [],
            "integration_type": self.integration_type or "manual",
            "contract_number": self.contract_number,
            "contract_start_date": self.contract_start_date.isoformat() if self.contract_start_date else None,
            "contract_end_date": self.contract_end_date.isoformat() if self.contract_end_date else None,
            "api_base_url": self.api_base_url,
            "api_key_masked": self.mask_secret(self.api_key),
            "api_secret_masked": self.mask_secret(self.api_secret),
            "account_number": self.account_number,
            "webhook_url": self.webhook_url,
            "webhook_secret_masked": self.mask_secret(self.webhook_secret),
            "notes": self.notes,
            "tracking_url_template": self.tracking_url_template,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def to_detail_dict(self) -> dict:
        """Full detail — still masked."""
        return self.to_list_dict()

    def to_reveal_dict(self) -> dict:
        """Unmasked secrets — admin-only."""
        d = self.to_list_dict()
        d["api_key"] = self.api_key
        d["api_secret"] = self.api_secret
        d["webhook_secret"] = self.webhook_secret
        return d

    # Relationships
    rates: Mapped[List["ShippingRate"]] = relationship(
        "ShippingRate", back_populates="company", cascade="all, delete-orphan"
    )


# ═══════════════════════════════════════════════════════════════════════════════
# SHIPPING ZONES
# ═══════════════════════════════════════════════════════════════════════════════

class ShippingZone(TimeStampedModel):
    __tablename__ = "shipping_zones"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), default="")           # Legacy compat
    name_ar: Mapped[str] = mapped_column(String(100), default="")
    name_en: Mapped[str] = mapped_column(String(100), default="")
    zone_type: Mapped[str] = mapped_column(String(20), default="region") # country|region|city
    country_code: Mapped[Optional[str]] = mapped_column(String(5), nullable=True)
    cities: Mapped[Optional[List]] = mapped_column(JSON, default=list, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[bool] = mapped_column(Boolean, default=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)     # Legacy compat
    delivery_days_min: Mapped[int] = mapped_column(Integer, default=1)
    delivery_days_max: Mapped[int] = mapped_column(Integer, default=5)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    rates: Mapped[List["ShippingRate"]] = relationship(
        "ShippingRate", back_populates="zone", cascade="all, delete-orphan"
    )
    zone_companies: Mapped[List["ShippingZoneCompany"]] = relationship(
        "ShippingZoneCompany", back_populates="zone", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        companies = []
        if self.zone_companies:
            for zc in self.zone_companies:
                if zc.company:
                    companies.append({
                        "id": zc.company.id,
                        "name": zc.company.name,
                        "logo_url": zc.company.logo_url,
                    })
        return {
            "id": self.id,
            "name_ar": self.name_ar or self.name or "",
            "name_en": self.name_en or "",
            "zone_type": self.zone_type or "region",
            "country_code": self.country_code,
            "cities": self.cities or [],
            "sort_order": self.sort_order or 0,
            "status": self.status if self.status is not None else True,
            "delivery_days_min": self.delivery_days_min or 1,
            "delivery_days_max": self.delivery_days_max or 5,
            "notes": self.notes,
            "companies": companies,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class ShippingZoneCompany(TimeStampedModel):
    """Pivot table linking zones to shipping companies."""
    __tablename__ = "shipping_zone_companies"

    id: Mapped[int] = mapped_column(primary_key=True)
    zone_id: Mapped[int] = mapped_column(Integer, ForeignKey("shipping_zones.id", ondelete="CASCADE"))
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("shipping_companies.id", ondelete="CASCADE"))

    zone: Mapped["ShippingZone"] = relationship("ShippingZone", back_populates="zone_companies")
    company: Mapped["ShippingCompany"] = relationship("ShippingCompany")


# ═══════════════════════════════════════════════════════════════════════════════
# SHIPPING METHODS
# ═══════════════════════════════════════════════════════════════════════════════

class ShippingMethod(TimeStampedModel):
    __tablename__ = "shipping_methods"

    id: Mapped[int] = mapped_column(primary_key=True)
    name_ar: Mapped[str] = mapped_column(String(100))
    name_en: Mapped[str] = mapped_column(String(100), default="")
    icon: Mapped[Optional[str]] = mapped_column(String(10), nullable=True, default="📦")
    description_ar: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    description_en: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    shipping_type: Mapped[str] = mapped_column(String(20), default="standard")
    days_min: Mapped[int] = mapped_column(Integer, default=1)
    days_max: Mapped[int] = mapped_column(Integer, default=5)
    allow_time_slot: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_signature: Mapped[bool] = mapped_column(Boolean, default=False)
    is_free: Mapped[bool] = mapped_column(Boolean, default=False)
    min_order_amount: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_weight: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    base_price: Mapped[float] = mapped_column(Float, default=0.0)
    price_per_kg: Mapped[float] = mapped_column(Float, default=0.0)
    display_order: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[bool] = mapped_column(Boolean, default=True)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    method_companies: Mapped[List["ShippingMethodCompany"]] = relationship(
        "ShippingMethodCompany", back_populates="method", cascade="all, delete-orphan"
    )
    method_zones: Mapped[List["ShippingMethodZone"]] = relationship(
        "ShippingMethodZone", back_populates="method", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        companies = []
        if self.method_companies:
            for mc in self.method_companies:
                if mc.company:
                    companies.append({
                        "id": mc.company.id,
                        "name": mc.company.name,
                        "logo_url": mc.company.logo_url,
                    })
        zones = []
        if self.method_zones:
            for mz in self.method_zones:
                if mz.zone:
                    zones.append({
                        "id": mz.zone.id,
                        "name_ar": mz.zone.name_ar or mz.zone.name or "",
                        "name_en": mz.zone.name_en or "",
                    })
        return {
            "id": self.id,
            "name_ar": self.name_ar,
            "name_en": self.name_en or "",
            "icon": self.icon or "📦",
            "description_ar": self.description_ar,
            "description_en": self.description_en,
            "shipping_type": self.shipping_type,
            "days_min": self.days_min,
            "days_max": self.days_max,
            "allow_time_slot": self.allow_time_slot,
            "requires_signature": self.requires_signature,
            "is_free": self.is_free,
            "min_order_amount": self.min_order_amount,
            "max_weight": self.max_weight,
            "base_price": self.base_price,
            "price_per_kg": self.price_per_kg,
            "display_order": self.display_order,
            "status": self.status if self.status is not None else True,
            "companies": companies,
            "zones": zones,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class ShippingMethodCompany(TimeStampedModel):
    __tablename__ = "shipping_method_companies"

    id: Mapped[int] = mapped_column(primary_key=True)
    method_id: Mapped[int] = mapped_column(Integer, ForeignKey("shipping_methods.id", ondelete="CASCADE"))
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("shipping_companies.id", ondelete="CASCADE"))

    method: Mapped["ShippingMethod"] = relationship("ShippingMethod", back_populates="method_companies")
    company: Mapped["ShippingCompany"] = relationship("ShippingCompany")


class ShippingMethodZone(TimeStampedModel):
    __tablename__ = "shipping_method_zones"

    id: Mapped[int] = mapped_column(primary_key=True)
    method_id: Mapped[int] = mapped_column(Integer, ForeignKey("shipping_methods.id", ondelete="CASCADE"))
    zone_id: Mapped[int] = mapped_column(Integer, ForeignKey("shipping_zones.id", ondelete="CASCADE"))

    method: Mapped["ShippingMethod"] = relationship("ShippingMethod", back_populates="method_zones")
    zone: Mapped["ShippingZone"] = relationship("ShippingZone")


# ═══════════════════════════════════════════════════════════════════════════════
# SHIPPING SETTINGS & FREE SHIPPING RULES
# ═══════════════════════════════════════════════════════════════════════════════

class ShippingSetting(TimeStampedModel):
    """Key-value store for shipping configuration."""
    __tablename__ = "shipping_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    group: Mapped[str] = mapped_column(String(50), default="general")


class FreeShippingRule(TimeStampedModel):
    __tablename__ = "free_shipping_rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    condition_type: Mapped[str] = mapped_column(String(50))   # min_order|product|category|customer_group
    condition_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON or amount
    applicable_zones: Mapped[Optional[List]] = mapped_column(JSON, default=list, nullable=True)
    applicable_methods: Mapped[Optional[List]] = mapped_column(JSON, default=list, nullable=True)
    priority: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


# ═══════════════════════════════════════════════════════════════════════════════
# SHIPPING RATES
# ═══════════════════════════════════════════════════════════════════════════════

class ShippingRate(TimeStampedModel):
    __tablename__ = "shipping_rates"

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("shipping_companies.id"))
    zone_id: Mapped[int] = mapped_column(ForeignKey("shipping_zones.id"))
    method_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("shipping_methods.id"), nullable=True)

    base_cost: Mapped[float] = mapped_column(Float, default=0.0)
    per_kg_cost: Mapped[float] = mapped_column(Float, default=0.0)
    free_shipping_threshold: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    estimated_delivery_days: Mapped[Optional[str]] = mapped_column(String(50))

    company: Mapped["ShippingCompany"] = relationship("ShippingCompany", back_populates="rates")
    zone: Mapped["ShippingZone"] = relationship("ShippingZone", back_populates="rates")
    method: Mapped[Optional["ShippingMethod"]] = relationship("ShippingMethod")


# ═══════════════════════════════════════════════════════════════════════════════
# DRIVERS & ASSIGNMENTS
# ═══════════════════════════════════════════════════════════════════════════════

class Driver(TimeStampedModel):
    __tablename__ = "drivers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(20), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    vehicle_details: Mapped[Optional[str]] = mapped_column(String(200))

    assignments: Mapped[List["OrderAssignment"]] = relationship(
        "OrderAssignment", back_populates="driver", cascade="all, delete-orphan"
    )


class OrderAssignment(TimeStampedModel):
    __tablename__ = "order_assignments"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(Integer, ForeignKey("orders.id"), unique=True, index=True)
    driver_id: Mapped[int] = mapped_column(Integer, ForeignKey("drivers.id"))
    status: Mapped[str] = mapped_column(String(50), default="assigned")
    notes: Mapped[Optional[str]] = mapped_column(String(500))

    driver: Mapped["Driver"] = relationship("Driver", back_populates="assignments")

class Shipment(TimeStampedModel):
    __tablename__ = "shipments"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    tracking_number: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    external_tracking_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    company_id: Mapped[int] = mapped_column(ForeignKey("shipping_companies.id"))
    method_id: Mapped[int] = mapped_column(ForeignKey("shipping_methods.id"))
    zone_id: Mapped[int] = mapped_column(ForeignKey("shipping_zones.id"))
    driver_id: Mapped[Optional[int]] = mapped_column(ForeignKey("drivers.id"), nullable=True)

    status: Mapped[str] = mapped_column(String(50), default="pending")  
    # pending | picked_up | in_warehouse | out_for_delivery | delivery_attempt | delivered | returned | cancelled
    
    recipient_name: Mapped[str] = mapped_column(String(100))
    recipient_phone: Mapped[str] = mapped_column(String(50))
    recipient_address: Mapped[Dict] = mapped_column(JSON, default=dict)
    
    weight: Mapped[float] = mapped_column(Float, default=0.0)
    dimensions: Mapped[Optional[Dict]] = mapped_column(JSON, nullable=True)
    declared_value: Mapped[float] = mapped_column(Float, default=0.0)
    
    is_cod: Mapped[bool] = mapped_column(Boolean, default=False)
    cod_amount: Mapped[float] = mapped_column(Float, default=0.0)
    
    estimated_delivery_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    actual_delivery_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    delivery_attempts: Mapped[int] = mapped_column(Integer, default=0)
    
    shipping_cost: Mapped[float] = mapped_column(Float, default=0.0)
    special_instructions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    company: Mapped["ShippingCompany"] = relationship("ShippingCompany")
    method: Mapped["ShippingMethod"] = relationship("ShippingMethod")
    zone: Mapped["ShippingZone"] = relationship("ShippingZone")
    driver: Mapped[Optional["Driver"]] = relationship("Driver")
    status_history: Mapped[List["ShipmentStatusHistory"]] = relationship("ShipmentStatusHistory", back_populates="shipment", cascade="all, delete-orphan", order_by="desc(ShipmentStatusHistory.created_at)")

class ShipmentStatusHistory(TimeStampedModel):
    __tablename__ = "shipment_status_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    shipment_id: Mapped[int] = mapped_column(ForeignKey("shipments.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(String(50))
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    updated_by: Mapped[str] = mapped_column(String(50), default="system")  # user_id or 'api' or 'driver'
    
    shipment: Mapped["Shipment"] = relationship("Shipment", back_populates="status_history")


# ═══════════════════════════════════════════════════════════════════════════════
# NOTIFICATION TEMPLATES & LOGS
# ═══════════════════════════════════════════════════════════════════════════════

class LogisticsNotificationTemplate(TimeStampedModel):
    """Template for automated shipment notifications per event."""
    __tablename__ = "logistics_notification_templates"

    id: Mapped[int] = mapped_column(primary_key=True)
    trigger_event: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    # e.g. picked_up, in_warehouse, out_for_delivery, delivery_attempt, delivered, returned, delayed
    event_label: Mapped[str] = mapped_column(String(100), default="")

    sms_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    sms_template: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    email_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    email_subject: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    email_body: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    whatsapp_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    whatsapp_template: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    push_enabled: Mapped[bool] = mapped_column(Boolean, default=False)

    send_delay_minutes: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class LogisticsNotificationLog(TimeStampedModel):
    """Log of all sent shipment notifications."""
    __tablename__ = "logistics_notification_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    shipment_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("shipments.id"), nullable=True)
    template_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("notification_templates.id"), nullable=True)
    event: Mapped[str] = mapped_column(String(50))
    channel: Mapped[str] = mapped_column(String(20))  # sms, email, whatsapp, push
    recipient: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), default="sent")  # sent, failed
    message_content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

