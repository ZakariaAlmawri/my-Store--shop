from sqlalchemy import String, Integer, DateTime, Enum, Boolean, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import List
from app.core.models import TimeStampedModel
from datetime import datetime
import enum

class CustomerType(str, enum.Enum):
    INDIVIDUAL = "individual"
    COMPANY = "company"
    RETAIL = "retail"
    WHOLESALE = "wholesale"

class Gender(str, enum.Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"

class Customer(TimeStampedModel):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), nullable=True)
    mobile: Mapped[str] = mapped_column(String(20), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=True)  # For customer self-service auth
    
    # Address
    country: Mapped[str] = mapped_column(String(100), default="Saudi Arabia")
    city: Mapped[str] = mapped_column(String(100), nullable=True)
    
    # Details
    customer_type: Mapped[CustomerType] = mapped_column(Enum(CustomerType), default=CustomerType.INDIVIDUAL)
    gender: Mapped[Gender] = mapped_column(Enum(Gender), nullable=True)
    dob: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    
    # Business
    channel: Mapped[str] = mapped_column(String(50), default="Store")
    points: Mapped[int] = mapped_column(Integer, default=0)
    total_orders: Mapped[int] = mapped_column(Integer, default=0)
    group_id: Mapped[int] = mapped_column(Integer, ForeignKey("customer_groups.id"), nullable=True)
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    deleted_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)  # Soft delete

    # Account Lockout
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Relationships
    orders: Mapped[List["app.modules.sales.models.Order"]] = relationship("app.modules.sales.models.Order", back_populates="customer")
    carts: Mapped[List["app.modules.sales.models.AbandonedCart"]] = relationship("app.modules.sales.models.AbandonedCart", back_populates="customer")

class CustomerGroup(TimeStampedModel):
    __tablename__ = "customer_groups"
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    criteria: Mapped[dict] = mapped_column(JSON, default={})


class WishlistItem(TimeStampedModel):
    __tablename__ = "customer_wishlist"
    __table_args__ = (
        # Unique constraint: one customer can only wishlist a product once
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(Integer, ForeignKey("customers.id"), index=True)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), index=True)


class CustomerAddress(TimeStampedModel):
    __tablename__ = "customer_addresses"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(Integer, ForeignKey("customers.id"), index=True)
    label: Mapped[str] = mapped_column(String(50), default="المنزل")      # المنزل / العمل / أخرى
    full_name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(20), nullable=True)
    address_line1: Mapped[str] = mapped_column(String(255))
    address_line2: Mapped[str] = mapped_column(String(255), nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=True)
    region: Mapped[str] = mapped_column(String(100), nullable=True)
    postal_code: Mapped[str] = mapped_column(String(20), nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)


class PasswordResetToken(TimeStampedModel):
    __tablename__ = "password_reset_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(Integer, ForeignKey("customers.id"), index=True)
    token: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    used: Mapped[bool] = mapped_column(Boolean, default=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
