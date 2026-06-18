from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Dict, Optional
from app.modules.logistics.models import ShippingCompany, ShippingRate, ShippingZone
from app.modules.logistics.providers.aramex import AramexProvider
from app.modules.logistics.providers.smsa import SmsaProvider
from app.core.logger import get_logger

logger = get_logger()

class LogisticsService:
    @staticmethod
    async def get_available_shipping_options(db: AsyncSession, city: str, weight: float, subtotal: float) -> List[Dict]:
        """
        Calculate available shipping options for a given city and cart details.
        Returns a list of dicts with company details and calculated cost.
        """
        options = []
        
        # 1. Find the zone for this city
        # Logic: Find a zone that explicitly lists this city. If none, look for a default zone.
        # Note: This is a simplified matching. In production, we might use exact ID or normalization.
        
        # Fetch all zones to match in python (simpler for JSON list matching than SQL queries usually)
        # OR use a JSON contains query if DB supports it efficiently. For now, fetch active zones.
        stmt_zones = select(ShippingZone)
        result_zones = await db.execute(stmt_zones)
        zones = result_zones.scalars().all()
        
        target_zone = None
        default_zone = None
        
        for zone in zones:
            if zone.is_default:
                default_zone = zone
            
            zone_cities = zone.cities or []
            if isinstance(zone_cities, str):
                import json
                try:
                    zone_cities = json.loads(zone_cities)
                except Exception as e:
                    from app.core.logger import get_logger
                    get_logger().warning(f"Failed to parse zone cities JSON: {zone_cities}", extra={"error": str(e)})
                    zone_cities = []

            if city and city in zone_cities:
                target_zone = zone
                break
        
        final_zone = target_zone if target_zone else default_zone
        
        if not final_zone:
            # Fallback if no zones cover this area
            return []

        # 2. Get rates for this zone from active companies
        from sqlalchemy.orm import selectinload
        stmt_rates = select(ShippingRate).join(ShippingCompany).options(
            selectinload(ShippingRate.company)
        ).where(
            ShippingRate.zone_id == final_zone.id,
            ShippingCompany.is_active == True
        )
        result_rates = await db.execute(stmt_rates)
        rates = result_rates.scalars().all()
        
        # Fallback to default zone if specific zone has no active rates
        if not rates and target_zone and default_zone and final_zone.id != default_zone.id:
            stmt_rates = select(ShippingRate).join(ShippingCompany).options(
                selectinload(ShippingRate.company)
            ).where(
                ShippingRate.zone_id == default_zone.id,
                ShippingCompany.is_active == True
            )
            result_rates = await db.execute(stmt_rates)
            rates = result_rates.scalars().all()
        
        for rate in rates:
            # Check if gateway supports live tracking and rates via integration wrapper
            live_cost = None
            if rate.company.integration_config and rate.company.slug in ["aramex", "smsa"]:
                 try:
                     config = rate.company.integration_config
                     if rate.company.slug == "aramex":
                         # Fetch live rates if using real credentials (mock handles sandbox implicitly)
                         provider = AramexProvider(config)
                         live_cost = await provider.get_rates({"city": "Riyadh"}, {"city": city}, weight)
                     elif rate.company.slug == "smsa":
                         provider = SmsaProvider(config)
                         live_cost = await provider.get_rates({"city": "Riyadh"}, {"city": city}, weight)
                 except Exception as e:
                     logger.error(f"Failed to fetch live rates for {rate.company.slug}: {e}")
            
            # Use Live rate, or Fallback to DB calculated rate
            if live_cost is not None:
                cost = live_cost
            else:
                # Calculate DB Cost Base Logic
                cost = rate.base_cost
            
            # Add weight based cost (simplified: assume base covers up to 1kg, add for rest)
            # You might want a 'base_weight_limit' field in future.
            if weight > 1:
                extra_weight = weight - 1
                cost += (extra_weight * rate.per_kg_cost)
            
            # Check free shipping
            if rate.free_shipping_threshold and subtotal >= rate.free_shipping_threshold:
                cost = 0.0
            
            options.append({
                "company_id": rate.company.id,
                "company_name": rate.company.name,
                "company_logo": rate.company.logo_url,
                "cost": round(cost, 2),
                "currency": "SAR",
                "estimated_days": rate.estimated_delivery_days,
                "tracking_supported": bool(rate.company.tracking_url_template)
            })
            
        return options

    @staticmethod
    async def seed_defaults(db: AsyncSession):
        """Seed default Logistics Data if empty"""
        stmt = select(ShippingCompany).limit(1)
        if (await db.execute(stmt)).scalar_one_or_none():
            return
            
        # Companies
        aramex = ShippingCompany(name="Aramex", slug="aramex", logo_url="/static/images/logistics/aramex.png", tracking_url_template="https://www.aramex.com/track/results?mode=0&ShipmentNumber={awb}")
        smsa = ShippingCompany(name="SMSA", slug="smsa", logo_url="/static/images/logistics/smsa.png", tracking_url_template="http://smsaexpress.com/tracking/{awb}")
        
        db.add_all([aramex, smsa])
        await db.flush() # to get IDs
        
        # Zones
        sa_default = ShippingZone(name="General SA", is_default=True, cities=[]) # Default for all SA
        riyadh = ShippingZone(name="Riyadh Region", is_default=False, cities=["Riyadh", "Al Kharj", "Diriyah"])
        
        db.add_all([sa_default, riyadh])
        await db.flush()
        
        # Rates
        # Aramex - 25 SAR base + 2 SAR/kg
        db.add(ShippingRate(company_id=aramex.id, zone_id=sa_default.id, base_cost=28.0, per_kg_cost=2.0, estimated_delivery_days="2-5 Days"))
        db.add(ShippingRate(company_id=aramex.id, zone_id=riyadh.id, base_cost=20.0, per_kg_cost=1.0, estimated_delivery_days="1-2 Days"))
        
        # SMSA - 30 SAR base + 1 SAR/kg
        db.add(ShippingRate(company_id=smsa.id, zone_id=sa_default.id, base_cost=30.0, per_kg_cost=1.5, estimated_delivery_days="2-4 Days", free_shipping_threshold=300.0))
        
        await db.commit()

    @staticmethod
    async def create_shipment_awb(db: AsyncSession, order_id: int, company_slug: str) -> Dict:
        """
        Creates an AWB by routing the request to the correct 3PL Provider.
        Returns the tracking information and label URL.
        """
        from app.modules.sales.models import Order
        from sqlalchemy.orm import selectinload
        
        # Fetch actual order Data
        stmt = select(Order).options(selectinload(Order.customer), selectinload(Order.shipping_address)).where(Order.id == order_id)
        order = (await db.execute(stmt)).scalar_one_or_none()
        
        if not order:
             raise ValueError("Order not found")
             
        # In a real app, map real addresses.
        order_data = {
            "order_id": order.id,
            "weight": 2.5, # In reality, sum of item weights
            "customer_name": f"{order.customer.first_name} {order.customer.last_name}" if order.customer else "Guest",
            "destination_city": "Default" # Map from order.shipping_address if available
        }

        # Initialize the correct provider based on slug
        if company_slug == "aramex":
            stmt = select(ShippingCompany).where(ShippingCompany.slug == company_slug)
            company = (await db.execute(stmt)).scalar_one_or_none()
            
            config = company.integration_config if company else {"api_key": "mock"}
            provider = AramexProvider(config)
            
            # Create shipment
            result = await provider.create_shipment(order_data)
            
            if result.get("success"):
                 order.tracking_number = result.get("awb_number")
                 order.tracking_url = result.get("tracking_url")
                 await db.commit()
                 
            return result
            
        elif company_slug == "smsa":
            stmt = select(ShippingCompany).where(ShippingCompany.slug == company_slug)
            company = (await db.execute(stmt)).scalar_one_or_none()
            
            config = company.integration_config if company else {"pass_key": "test_key"}
            provider = SmsaProvider(config)
            
            # Create shipment
            result = await provider.create_shipment(order_data)
            
            if result.get("success"):
                 order.tracking_number = result.get("awb_number")
                 order.tracking_url = result.get("tracking_url")
                 await db.commit()
                 
            return result
            
        else:
            raise ValueError(f"Provider {company_slug} is not currently supported or implemented.")

    @staticmethod
    async def track_shipment(db: AsyncSession, awb_number: str, company_slug: str) -> Dict:
        """
        Routes the tracking request to the correct Provider API.
        """
        stmt = select(ShippingCompany).where(ShippingCompany.slug == company_slug)
        company = (await db.execute(stmt)).scalar_one_or_none()
        
        if not company:
             raise ValueError(f"Company {company_slug} not found.")
             
        if company_slug == "aramex":
             config = company.integration_config if company else {"api_key": "test_key"}
             provider = AramexProvider(config)
             return await provider.track_shipment(awb_number)
             
        elif company_slug == "smsa":
             config = company.integration_config if company else {"pass_key": "test_key"}
             provider = SmsaProvider(config)
             return await provider.track_shipment(awb_number)
             
        else:
            raise ValueError(f"Tracking for Provider {company_slug} is not currently supported.")

