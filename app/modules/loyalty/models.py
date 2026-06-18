# -*- coding: utf-8 -*-
"""
Models for the حصاد Loyalty System.
LoyaltyConfig: Singleton program settings
RedemptionRule: Individual reward rules (points → discount)
PointTransaction: Audit log for all point movements
"""

from datetime import datetime
from typing import Optional, List
from enum import Enum as PyEnum

from sqlalchemy import (
    String, Integer, Float, Boolean, DateTime, Text, JSON, Enum, ForeignKey,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.models import TimeStampedModel


# ==================== Enums ====================

class PointTransactionType(str, PyEnum):
    EARNED = "earned"
    REDEEMED = "redeemed"
    EXPIRED = "expired"
    ADJUSTED = "adjusted"  # manual adjustment by admin


class PointTransactionSource(str, PyEnum):
    ORDER = "order"
    REDEMPTION = "redemption"
    MANUAL = "manual"
    EXPIRY = "expiry"
    REFUND = "refund"


class RedemptionType(str, PyEnum):
    FIXED_AMOUNT = "fixed_amount"
    PERCENTAGE = "percentage"


# ==================== Loyalty Config (Singleton) ====================

class LoyaltyConfig(TimeStampedModel):
    """
    Singleton table: ONE row holds all program settings.
    Created automatically on first access.
    """
    __tablename__ = "loyalty_config"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # Program ON/OFF
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    program_name_ar: Mapped[str] = mapped_column(String(100), default="حصاد")
    program_name_en: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, default="Hasad")

    # ── Earning Rules ──
    points_per_riyal: Mapped[float] = mapped_column(Float, default=1.0)  # e.g. 1 SAR = 1 point

    # Channels where points can be earned (JSON: {web: true, app: true, pos: false})
    earning_channels: Mapped[dict] = mapped_column(JSON, default={"web": True, "app": True, "pos": False})

    # ── Redemption Settings ──
    redemption_min_points: Mapped[int] = mapped_column(Integer, default=100)

    # ── Points Expiry ──
    points_expiry_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, default=365)
    # None or 0 = lifetime (never expire)

    # ── Customer-Facing Content ──
    content_title_ar: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, default="برنامج حصاد للمكافآت")
    content_title_en: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, default="Hasad Rewards Program")
    content_body_ar: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    content_body_en: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


# ==================== Redemption Rule ====================

class RedemptionRule(TimeStampedModel):
    """
    A single redemption rule: spend X points → get Y discount.
    Multiple rules can exist (e.g. Bronze 500pts=25SAR, Gold 1000pts=50SAR).
    """
    __tablename__ = "loyalty_redemption_rules"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name_ar: Mapped[str] = mapped_column(String(100), default="مكافأة")
    name_en: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    points_required: Mapped[int] = mapped_column(Integer)
    discount_value: Mapped[float] = mapped_column(Float)
    discount_type: Mapped[RedemptionType] = mapped_column(
        Enum(RedemptionType), default=RedemptionType.FIXED_AMOUNT
    )

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


# ==================== Point Transaction (Audit Log) ====================

class PointTransaction(TimeStampedModel):
    """
    Every points movement is recorded here for transparency.
    """
    __tablename__ = "loyalty_point_transactions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), index=True)
    points: Mapped[int] = mapped_column(Integer)  # positive = earned, negative = redeemed/expired

    transaction_type: Mapped[PointTransactionType] = mapped_column(Enum(PointTransactionType))
    source: Mapped[PointTransactionSource] = mapped_column(Enum(PointTransactionSource))

    # Reference to the order or coupon that triggered this
    reference_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    note: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Snapshot of balance after this transaction
    balance_after: Mapped[int] = mapped_column(Integer, default=0)

    # Relationships
    customer = relationship("app.modules.customers.models.Customer")
