import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.modules.payments.models import PaymentGateway, GatewayType
import app.modules.sales.models
import app.modules.customers.models

async def seed_moyasar():
    async with AsyncSessionLocal() as db:
        stmt = select(PaymentGateway).where(PaymentGateway.slug == "moyasar")
        result = await db.execute(stmt)
        gateway = result.scalar_one_or_none()
        if not gateway:
            print("Seeding Moyasar...")
            gateway = PaymentGateway(
                name="Moyasar", 
                slug="moyasar", 
                is_active=True, 
                type=GatewayType.SANDBOX, 
                icon_url="/static/images/payment/moyasar.png",
                config={"publishable_key": "pk_test_vcFUhjZQxPU5zP8YqQdFqXZ3F1F1Qk6QvB5A2xZ1", "secret_key": "sk_test_mockkey"}
            )
            db.add(gateway)
            await db.commit()
            print("Seeded successfully!")
        else:
            print("Moyasar already seeded.")
            gateway.config = {"publishable_key": "pk_test_vcFUhjZQxPU5zP8YqQdFqXZ3F1F1Qk6QvB5A2xZ1", "secret_key": "sk_test_mockkey"}
            gateway.is_active = True
            await db.commit()
            print("Updated existing config.")

if __name__ == "__main__":
    asyncio.run(seed_moyasar())
