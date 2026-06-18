import asyncio
from app.core.database import AsyncSessionLocal
from app.modules.payments.models import PaymentGateway
from app.modules.logistics.models import ShippingCompany
from sqlalchemy import select

import app.modules.auth.models
import app.modules.inventory.models
import app.modules.sales.models
import app.modules.settings.models
import app.modules.catalog.models
import app.modules.customers.models
import app.modules.marketing.models
import app.modules.loyalty.models
import app.modules.store.models
import app.modules.payments.models
import app.modules.logistics.models

async def migrate():
    async with AsyncSessionLocal() as session:
        print("Migrating PaymentGateways...")
        gateways = (await session.execute(select(PaymentGateway))).scalars().all()
        for gw in gateways:
            print(f"Encrypting secrets for Gateway ID: {gw.id} - {gw.slug}")
            gw.config = gw.config # Triggers the setter which encrypts
            from sqlalchemy.orm.attributes import flag_modified
            flag_modified(gw, "_config")
            
        print("Migrating ShippingCompanies...")
        logistics = (await session.execute(select(ShippingCompany))).scalars().all()
        for comp in logistics:
            print(f"Encrypting secrets for ShippingCompany ID: {comp.id} - {comp.slug}")
            comp.integration_config = comp.integration_config
            from sqlalchemy.orm.attributes import flag_modified
            flag_modified(comp, "_integration_config")
            
        await session.commit()
        print("Migration complete!")

if __name__ == "__main__":
    asyncio.run(migrate())
