import asyncio
from app.core.database import Base, engine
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

async def create_tables():
    async with engine.begin() as conn:
        print("Creating tables...")
        await conn.run_sync(Base.metadata.create_all)
        print("Tables created successfully!")

if __name__ == "__main__":
    asyncio.run(create_tables())
