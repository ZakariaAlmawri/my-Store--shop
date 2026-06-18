# -*- coding: utf-8 -*-
"""
Routes for the حصاد Loyalty System.
API + Page routes.
"""

from datetime import datetime, timedelta
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, func, extract, case, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.loyalty.models import (
    LoyaltyConfig, RedemptionRule, PointTransaction,
    PointTransactionType
)
from app.modules.loyalty.schemas import (
    LoyaltyConfigUpdate, LoyaltyConfigResponse,
    RedemptionRuleCreate, RedemptionRuleUpdate, RedemptionRuleResponse,
    LoyaltyStatsResponse, TopCustomerResponse
)
from app.modules.customers.models import Customer


router = APIRouter(prefix="/api/loyalty", tags=["Loyalty"])
page_router = APIRouter(tags=["Loyalty Pages"])
templates = Jinja2Templates(directory="templates")


# ============================================================
#  Helper: Get or Create singleton config
# ============================================================

async def get_or_create_config(db: AsyncSession) -> LoyaltyConfig:
    result = await db.execute(select(LoyaltyConfig).limit(1))
    config = result.scalar_one_or_none()
    if not config:
        config = LoyaltyConfig()
        db.add(config)
        await db.commit()
        await db.refresh(config)
    return config


# ============================================================
#  PAGE ROUTES
# ============================================================

@page_router.get("/loyalty")
async def loyalty_dashboard_page(request: Request, db: AsyncSession = Depends(get_db)):
    config = await get_or_create_config(db)
    return templates.TemplateResponse(
        "loyalty/dashboard.html",
        {"request": request, "config": config}
    )


# ============================================================
#  API: Config
# ============================================================

@router.get("/config", response_model=LoyaltyConfigResponse)
async def get_config(db: AsyncSession = Depends(get_db)):
    config = await get_or_create_config(db)
    return config


@router.put("/config", response_model=LoyaltyConfigResponse)
async def update_config(data: LoyaltyConfigUpdate, db: AsyncSession = Depends(get_db)):
    config = await get_or_create_config(db)

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(config, key, value)

    await db.commit()
    await db.refresh(config)
    return config


# ============================================================
#  API: Stats / Dashboard Data
# ============================================================

@router.get("/stats", response_model=LoyaltyStatsResponse)
async def get_stats(db: AsyncSession = Depends(get_db)):
    # Total members (customers with points > 0)
    members_q = await db.execute(
        select(func.count()).where(Customer.points > 0)
    )
    total_members = members_q.scalar() or 0

    # Points earned today
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    earned_today_q = await db.execute(
        select(func.coalesce(func.sum(PointTransaction.points), 0)).where(
            PointTransaction.transaction_type == PointTransactionType.EARNED,
            PointTransaction.created_at >= today_start
        )
    )
    points_earned_today = earned_today_q.scalar() or 0

    # Total earned
    total_earned_q = await db.execute(
        select(func.coalesce(func.sum(PointTransaction.points), 0)).where(
            PointTransaction.transaction_type == PointTransactionType.EARNED
        )
    )
    total_points_earned = total_earned_q.scalar() or 0

    # Total redeemed (stored as negative, so abs)
    total_redeemed_q = await db.execute(
        select(func.coalesce(func.sum(func.abs(PointTransaction.points)), 0)).where(
            PointTransaction.transaction_type == PointTransactionType.REDEEMED
        )
    )
    total_points_redeemed = total_redeemed_q.scalar() or 0

    # Total savings: sum of all redemption discount values given
    # For now, use a rough estimate based on config
    config = await get_or_create_config(db)
    # We'll approximate savings = redeemed points / points_per_riyal (if ratio is set)
    total_savings = 0.0
    if config.points_per_riyal and config.points_per_riyal > 0:
        total_savings = round(total_points_redeemed / config.points_per_riyal, 2)

    # Chart data: last 6 months
    chart_labels = []
    chart_earned = []
    chart_redeemed = []

    now = datetime.now()
    for i in range(5, -1, -1):
        # Go back i months
        target = now - timedelta(days=30 * i)
        month_num = target.month
        year_num = target.year

        # Arabic month names
        ar_months = {
            1: "يناير", 2: "فبراير", 3: "مارس", 4: "أبريل",
            5: "مايو", 6: "يونيو", 7: "يوليو", 8: "أغسطس",
            9: "سبتمبر", 10: "أكتوبر", 11: "نوفمبر", 12: "ديسمبر"
        }
        chart_labels.append(ar_months.get(month_num, str(month_num)))

        # Earned this month
        earned_q = await db.execute(
            select(func.coalesce(func.sum(PointTransaction.points), 0)).where(
                PointTransaction.transaction_type == PointTransactionType.EARNED,
                extract('month', PointTransaction.created_at) == month_num,
                extract('year', PointTransaction.created_at) == year_num
            )
        )
        chart_earned.append(earned_q.scalar() or 0)

        # Redeemed this month
        redeemed_q = await db.execute(
            select(func.coalesce(func.sum(func.abs(PointTransaction.points)), 0)).where(
                PointTransaction.transaction_type == PointTransactionType.REDEEMED,
                extract('month', PointTransaction.created_at) == month_num,
                extract('year', PointTransaction.created_at) == year_num
            )
        )
        chart_redeemed.append(redeemed_q.scalar() or 0)

    return LoyaltyStatsResponse(
        total_members=total_members,
        points_earned_today=points_earned_today,
        total_points_earned=total_points_earned,
        total_points_redeemed=total_points_redeemed,
        total_savings=total_savings,
        chart_labels=chart_labels,
        chart_earned=chart_earned,
        chart_redeemed=chart_redeemed
    )


@router.get("/top-customers", response_model=List[TopCustomerResponse])
async def get_top_customers(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Customer)
        .where(Customer.points > 0)
        .order_by(Customer.points.desc())
        .limit(5)
    )
    customers = result.scalars().all()
    return customers


# ============================================================
#  API: Redemption Rules
# ============================================================

@router.get("/redemption-rules", response_model=List[RedemptionRuleResponse])
async def list_rules(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(RedemptionRule).order_by(RedemptionRule.sort_order, RedemptionRule.points_required)
    )
    return result.scalars().all()


@router.post("/redemption-rules", response_model=RedemptionRuleResponse, status_code=201)
async def create_rule(data: RedemptionRuleCreate, db: AsyncSession = Depends(get_db)):
    rule = RedemptionRule(**data.model_dump())
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return rule


@router.put("/redemption-rules/{rule_id}", response_model=RedemptionRuleResponse)
async def update_rule(rule_id: int, data: RedemptionRuleUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(RedemptionRule).where(RedemptionRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(rule, key, value)

    await db.commit()
    await db.refresh(rule)
    return rule


@router.delete("/redemption-rules/{rule_id}")
async def delete_rule(rule_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(RedemptionRule).where(RedemptionRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")

    await db.delete(rule)
    await db.commit()
    return {"detail": "Rule deleted successfully"}
