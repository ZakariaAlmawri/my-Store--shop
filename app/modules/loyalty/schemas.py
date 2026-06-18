# -*- coding: utf-8 -*-
"""
Pydantic schemas for the حصاد Loyalty System.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime


# ==================== Config ====================

class LoyaltyConfigUpdate(BaseModel):
    is_active: Optional[bool] = None
    program_name_ar: Optional[str] = None
    program_name_en: Optional[str] = None
    points_per_riyal: Optional[float] = Field(None, gt=0)
    earning_channels: Optional[Dict[str, bool]] = None
    redemption_min_points: Optional[int] = Field(None, ge=0)
    points_expiry_days: Optional[int] = Field(None, ge=0)  # 0 = lifetime
    content_title_ar: Optional[str] = None
    content_title_en: Optional[str] = None
    content_body_ar: Optional[str] = None
    content_body_en: Optional[str] = None


class LoyaltyConfigResponse(BaseModel):
    id: int
    is_active: bool
    program_name_ar: str
    program_name_en: Optional[str]
    points_per_riyal: float
    earning_channels: dict
    redemption_min_points: int
    points_expiry_days: Optional[int]
    content_title_ar: Optional[str]
    content_title_en: Optional[str]
    content_body_ar: Optional[str]
    content_body_en: Optional[str]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


# ==================== Redemption Rule ====================

class RedemptionRuleCreate(BaseModel):
    name_ar: str = "مكافأة"
    name_en: Optional[str] = None
    points_required: int = Field(..., gt=0)
    discount_value: float = Field(..., gt=0)
    discount_type: str = "fixed_amount"
    is_active: bool = True
    sort_order: int = 0


class RedemptionRuleUpdate(BaseModel):
    name_ar: Optional[str] = None
    name_en: Optional[str] = None
    points_required: Optional[int] = Field(None, gt=0)
    discount_value: Optional[float] = Field(None, gt=0)
    discount_type: Optional[str] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None


class RedemptionRuleResponse(BaseModel):
    id: int
    name_ar: str
    name_en: Optional[str]
    points_required: int
    discount_value: float
    discount_type: str
    is_active: bool
    sort_order: int
    created_at: Optional[datetime]

    class Config:
        from_attributes = True


# ==================== Stats ====================

class LoyaltyStatsResponse(BaseModel):
    total_members: int = 0       # customers with points > 0
    points_earned_today: int = 0
    total_points_earned: int = 0
    total_points_redeemed: int = 0
    total_savings: float = 0.0   # monetary value given back to customers

    # Chart data: last 6 months
    chart_labels: List[str] = []
    chart_earned: List[int] = []
    chart_redeemed: List[int] = []


class TopCustomerResponse(BaseModel):
    id: int
    name: str
    points: int
    total_orders: int

    class Config:
        from_attributes = True
