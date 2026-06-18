"""
Smart Shipping Cost Calculator Engine
Calculates available shipping options, applies free shipping rules,
and returns ranked results for checkout or admin simulator.
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.modules.logistics.models import (
    ShippingRate, ShippingMethod, ShippingCompany, ShippingZone,
    FreeShippingRule, ShippingMethodCompany, ShippingMethodZone,
)


@dataclass
class ShippingOption:
    method_id: int
    method_name: str
    company_id: int
    company_name: str
    company_logo: Optional[str]
    estimated_days: str
    price: float
    original_price: float
    is_free: bool = False
    free_rule_name: Optional[str] = None
    is_cheapest: bool = False
    is_fastest: bool = False
    is_recommended: bool = False
    available: bool = True
    unavailable_reason: Optional[str] = None
    breakdown: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "method_id": self.method_id,
            "method_name": self.method_name,
            "company_id": self.company_id,
            "company_name": self.company_name,
            "company_logo": self.company_logo,
            "estimated_days": self.estimated_days,
            "price": self.price,
            "original_price": self.original_price,
            "is_free": self.is_free,
            "free_rule_name": self.free_rule_name,
            "is_cheapest": self.is_cheapest,
            "is_fastest": self.is_fastest,
            "is_recommended": self.is_recommended,
            "available": self.available,
            "unavailable_reason": self.unavailable_reason,
            "breakdown": self.breakdown,
        }


class ShippingCalculator:
    """
    Core calculation engine that powers checkout shipping options.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def calculate(
        self,
        zone_id: int,
        total_weight: float = 1.0,
        order_amount: float = 0.0,
        product_categories: Optional[List[str]] = None,
        customer_group: Optional[str] = None,
        coupon_code: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Main entry point. Returns all available shipping methods with prices.
        """
        product_categories = product_categories or []
        options: List[ShippingOption] = []

        # 1. Verify the zone exists
        zone = await self._get_zone(zone_id)
        if not zone:
            return {
                "success": False,
                "message": "المنطقة غير مغطاة بخدمة الشحن",
                "options": [],
            }

        # 2. Load all active rates for this zone
        rates = await self._get_rates_for_zone(zone_id)

        if not rates:
            return {
                "success": False,
                "message": f"لا توجد أسعار شحن محددة للمنطقة: {zone.name_ar or zone.name}",
                "options": [],
            }

        # 3. Load free shipping rules (sorted by priority desc)
        free_rules = await self._get_free_rules()

        # 4. Build shipping options from rates
        for rate in rates:
            company = rate.company
            method = rate.method
            if not company or not company.is_active:
                continue

            breakdown = []
            opt = ShippingOption(
                method_id=method.id if method else 0,
                method_name=method.name_ar if method else "شحن عادي",
                company_id=company.id,
                company_name=company.name,
                company_logo=company.logo_url,
                estimated_days=rate.estimated_delivery_days or "3-5 أيام",
                price=0.0,
                original_price=0.0,
            )

            # 4a. Check weight limits
            if method and method.max_weight and total_weight > method.max_weight:
                opt.available = False
                opt.unavailable_reason = f"الوزن ({total_weight} كجم) يتجاوز الحد الأقصى ({method.max_weight} كجم)"
                options.append(opt)
                continue

            # 4b. Calculate base cost
            base = rate.base_cost or 0.0
            breakdown.append({"step": "التكلفة الأساسية", "value": base})

            # 4c. Calculate per-kg cost
            per_kg_total = 0.0
            if rate.per_kg_cost and total_weight > 0:
                # First kg is included in base_cost; additional kgs are charged
                extra_weight = max(0, total_weight - 1.0)
                per_kg_total = extra_weight * rate.per_kg_cost
                breakdown.append({
                    "step": f"تكلفة الوزن الإضافي ({extra_weight:.1f} كجم × {rate.per_kg_cost} ر.س)",
                    "value": per_kg_total,
                })

            calculated_price = base + per_kg_total
            opt.price = round(calculated_price, 2)
            opt.original_price = round(calculated_price, 2)

            # 4d. Apply rate-level free shipping threshold
            if rate.free_shipping_threshold and order_amount >= rate.free_shipping_threshold:
                opt.price = 0.0
                opt.is_free = True
                opt.free_rule_name = f"شحن مجاني للطلبات فوق {rate.free_shipping_threshold} ر.س"
                breakdown.append({
                    "step": f"شحن مجاني (طلب {order_amount} ≥ حد {rate.free_shipping_threshold})",
                    "value": -calculated_price,
                })

            # 4e. Apply global free shipping rules (higher priority overrides)
            if not opt.is_free:
                for rule in free_rules:
                    if self._rule_matches(rule, zone_id, method.id if method else None, order_amount, product_categories, customer_group):
                        opt.price = 0.0
                        opt.is_free = True
                        opt.free_rule_name = rule.name
                        breakdown.append({
                            "step": f"قاعدة شحن مجاني: {rule.name}",
                            "value": -calculated_price,
                        })
                        break

            opt.breakdown = breakdown
            options.append(opt)

        # 5. Mark cheapest and fastest among available options
        available = [o for o in options if o.available]
        if available:
            cheapest = min(available, key=lambda o: o.price)
            cheapest.is_cheapest = True

            fastest = min(available, key=lambda o: self._parse_min_days(o.estimated_days))
            fastest.is_fastest = True

            # Recommended = cheapest among fastest group, or fastest if tied
            fast_days = self._parse_min_days(fastest.estimated_days)
            fast_group = [o for o in available if self._parse_min_days(o.estimated_days) == fast_days]
            recommended = min(fast_group, key=lambda o: o.price)
            recommended.is_recommended = True

        return {
            "success": True,
            "zone": {"id": zone.id, "name": zone.name_ar or zone.name},
            "inputs": {
                "weight": total_weight,
                "order_amount": order_amount,
                "categories": product_categories,
                "customer_group": customer_group,
            },
            "options": [o.to_dict() for o in options],
            "available_count": len(available) if available else 0,
        }

    # ── Private helpers ──────────────────────────────────────────────────

    async def _get_zone(self, zone_id: int) -> Optional[Any]:
        stmt = select(ShippingZone).where(ShippingZone.id == zone_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def _get_rates_for_zone(self, zone_id: int) -> List[ShippingRate]:
        stmt = (
            select(ShippingRate)
            .where(ShippingRate.zone_id == zone_id)
            .options(
                selectinload(ShippingRate.company),
                selectinload(ShippingRate.method),
                selectinload(ShippingRate.zone),
            )
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def _get_free_rules(self) -> List[FreeShippingRule]:
        stmt = (
            select(FreeShippingRule)
            .where(FreeShippingRule.is_active == True)
            .order_by(FreeShippingRule.priority.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    def _rule_matches(
        self,
        rule: FreeShippingRule,
        zone_id: int,
        method_id: Optional[int],
        order_amount: float,
        categories: List[str],
        customer_group: Optional[str],
    ) -> bool:
        """Check if a free shipping rule applies to the current context."""
        # Zone filter
        if rule.applicable_zones and zone_id not in rule.applicable_zones:
            return False
        # Method filter
        if rule.applicable_methods and method_id and method_id not in rule.applicable_methods:
            return False

        ctype = rule.condition_type
        cvalue = rule.condition_value

        if ctype == "min_order":
            try:
                return order_amount >= float(cvalue)
            except (TypeError, ValueError):
                return False
        elif ctype == "category":
            return cvalue in categories if cvalue else False
        elif ctype == "customer_group":
            return cvalue == customer_group if cvalue else False
        elif ctype == "product":
            return True  # Simplified: product-level free shipping
        return False

    @staticmethod
    def _parse_min_days(estimated: str) -> int:
        """Extract minimum days from strings like '2-4 أيام' or '1 يوم'."""
        import re
        nums = re.findall(r'\d+', estimated or "99")
        return int(nums[0]) if nums else 99
