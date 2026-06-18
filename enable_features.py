import asyncio
from sqlalchemy import select, update
from app.core.database import AsyncSessionLocal
from app.modules.settings.models import CheckoutConfig, GiftingConfig

async def enable_features():
    async with AsyncSessionLocal() as db:
        # Checkout Config
        stmt = select(CheckoutConfig).limit(1)
        res = await db.execute(stmt)
        c_config = res.scalar_one_or_none()
        if not c_config:
            c_config = CheckoutConfig(address_collection_method='map', allow_guest_checkout=True)
            db.add(c_config)
        else:
            c_config.address_collection_method = 'map'
            c_config.allow_guest_checkout = True
            
        # Gifting Config
        stmt2 = select(GiftingConfig).limit(1)
        res2 = await db.execute(stmt2)
        g_config = res2.scalar_one_or_none()
        if not g_config:
            g_config = GiftingConfig(is_enabled=True, enable_custom_message=True, service_fee=15.0)
            db.add(g_config)
        else:
            g_config.is_enabled = True
            g_config.enable_custom_message = True
            g_config.service_fee = 15.0
            
        await db.commit()
        print('Features enabled successfully.')

if __name__ == "__main__":
    asyncio.run(enable_features())
