"""
Application Startup & Seed Logic
Extracted from main.py for cleanliness.
"""
import asyncio
from sqlalchemy import select

from app.core.database import engine, Base, AsyncSessionLocal


from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger()

async def create_tables():
    """Create all database tables if they don't exist (only in non-production environments)."""
    # In production, we rely strictly on Alembic migrations (`alembic upgrade head`)
    if settings.environment == "production":
        logger.info("Production environment detected. Skipping Base.metadata.create_all. Deferring to Alembic migrations.")
        return

    async with engine.begin() as conn:
        # Import all models so SQLAlchemy knows about them
        import app.modules.auth.models
        import app.modules.store.models
        import app.modules.customers.models
        import app.modules.catalog.models
        import app.modules.inventory.models
        import app.modules.sales.models
        import app.modules.marketing.models
        import app.modules.settings.models
        import app.modules.payments.models
        import app.modules.logistics.models
        import app.modules.zatca.models
        await conn.run_sync(Base.metadata.create_all)
        logger.info("Development environment: Base.metadata.create_all executed successfully.")





async def seed_core_data():
    """Seed users, store pages, and logistics defaults."""
    async with AsyncSessionLocal() as db:
        from app.modules.auth.seeds import seed_users
        from app.modules.store.seeds import seed_store_pages
        from app.modules.logistics.services import LogisticsService

        await seed_users(db)
        await seed_store_pages(db)
        await LogisticsService.seed_defaults(db)


async def seed_admin_user():
    """Create the default admin user if not exists."""
    from app.modules.auth.models import User, UserRole, SecuritySettings
    from app.core.security import get_password_hash
    from app.core.config import settings

    async with AsyncSessionLocal() as session:
        stmt = select(User).where(User.username == "admin")
        result = await session.execute(stmt)
        admin_user = result.scalar_one_or_none()

        if not admin_user:
            logger.info("Creating default admin user...")
            admin_user = User(
                username="admin",
                email="admin@store.com",
                password_hash=get_password_hash(settings.admin_default_password),
                role=UserRole.ADMIN,
                full_name="System Administrator",
                is_active=True,
                token_version=1
            )
            admin_user.security_settings = SecuritySettings()
            session.add(admin_user)
            await session.commit()
            logger.info("Default admin user created successfully!")
        else:
            logger.info("Admin user already exists, skipping seed.")


async def seed_notification_templates():
    """Seed order notification templates for SMS, WhatsApp, and Email."""
    from app.modules.settings.models import (
        NotificationTemplate, NotificationEventType, NotificationChannel
    )

    async with AsyncSessionLocal() as session:
        stmt = select(NotificationTemplate)
        result = await session.execute(stmt)
        existing_templates = result.scalars().all()

        if not existing_templates:
            logger.info("Seeding notification templates...")
            templates = [
                # SMS Templates
                {
                    "event_type": NotificationEventType.ORDER_CREATED,
                    "channel": NotificationChannel.SMS,
                    "message_template_ar": "مرحباً {customer_name}، تم استلام طلبك #{order_id} بنجاح. شكراً لثقتك بنا!",
                    "message_template_en": "Hello {customer_name}, your order #{order_id} has been received successfully. Thank you!"
                },
                {
                    "event_type": NotificationEventType.ORDER_PROCESSING,
                    "channel": NotificationChannel.SMS,
                    "message_template_ar": "طلبك #{order_id} قيد التجهيز الآن. سنقوم بإشعارك عند شحنه.",
                    "message_template_en": "Your order #{order_id} is now being processed. We'll notify you when it ships."
                },
                {
                    "event_type": NotificationEventType.ORDER_READY,
                    "channel": NotificationChannel.SMS,
                    "message_template_ar": "طلبك #{order_id} جاهز للشحن!",
                    "message_template_en": "Your order #{order_id} is ready for shipping!"
                },
                {
                    "event_type": NotificationEventType.ORDER_SHIPPED,
                    "channel": NotificationChannel.SMS,
                    "message_template_ar": "تم شحن طلبك #{order_id}. سيصلك قريباً!",
                    "message_template_en": "Your order #{order_id} has been shipped. It will arrive soon!"
                },
                {
                    "event_type": NotificationEventType.ORDER_COMPLETED,
                    "channel": NotificationChannel.SMS,
                    "message_template_ar": "تم تسليم طلبك #{order_id} بنجاح. نتمنى أن تكون راضياً عن تجربتك!",
                    "message_template_en": "Your order #{order_id} has been delivered successfully. We hope you enjoyed your experience!"
                },
                {
                    "event_type": NotificationEventType.ORDER_CANCELLED,
                    "channel": NotificationChannel.SMS,
                    "message_template_ar": "تم إلغاء طلبك #{order_id}. إذا كان لديك أي استفسار، يرجى التواصل معنا.",
                    "message_template_en": "Your order #{order_id} has been cancelled. If you have any questions, please contact us."
                },

                # WhatsApp Templates
                {
                    "event_type": NotificationEventType.ORDER_CREATED,
                    "channel": NotificationChannel.WHATSAPP,
                    "message_template_ar": "🎉 مرحباً {customer_name}!\n\nتم استلام طلبك #{order_id} بنجاح.\nسنقوم بمعالجته في أقرب وقت.\n\nشكراً لاختيارك {store_name}",
                    "message_template_en": "🎉 Hello {customer_name}!\n\nYour order #{order_id} has been received.\nWe'll process it shortly.\n\nThank you for choosing {store_name}"
                },
                {
                    "event_type": NotificationEventType.ORDER_PROCESSING,
                    "channel": NotificationChannel.WHATSAPP,
                    "message_template_ar": "⏳ طلبك #{order_id} قيد التجهيز\n\nنحن نعمل على تجهيز طلبك الآن.\nسنشعرك عندما يكون جاهزاً للشحن!",
                    "message_template_en": "⏳ Your order #{order_id} is being processed\n\nWe're working on preparing your order.\nWe'll notify you when it's ready to ship!"
                },
                {
                    "event_type": NotificationEventType.ORDER_READY,
                    "channel": NotificationChannel.WHATSAPP,
                    "message_template_ar": "✅ طلبك #{order_id} جاهز!\n\nطلبك جاهز الآن للشحن.\nسيتم إرساله قريباً.",
                    "message_template_en": "✅ Your order #{order_id} is ready!\n\nYour order is now ready for shipping.\nIt will be sent soon."
                },
                {
                    "event_type": NotificationEventType.ORDER_SHIPPED,
                    "channel": NotificationChannel.WHATSAPP,
                    "message_template_ar": "🚚 تم شحن طلبك #{order_id}!\n\nطلبك في الطريق إليك.\nسيصلك خلال الأيام القادمة.",
                    "message_template_en": "🚚 Your order #{order_id} has shipped!\n\nYour order is on its way.\nIt will arrive in the coming days."
                },
                {
                    "event_type": NotificationEventType.ORDER_COMPLETED,
                    "channel": NotificationChannel.WHATSAPP,
                    "message_template_ar": "🎁 تم تسليم طلبك #{order_id}\n\nنأمل أن تكون راضياً عن طلبك!\nشكراً لثقتك بنا.",
                    "message_template_en": "🎁 Your order #{order_id} delivered\n\nWe hope you're satisfied with your order!\nThank you for trusting us."
                },
                {
                    "event_type": NotificationEventType.ORDER_CANCELLED,
                    "channel": NotificationChannel.WHATSAPP,
                    "message_template_ar": "❌ تم إلغاء طلبك #{order_id}\n\nإذا كان لديك أي استفسار، لا تتردد في التواصل معنا.",
                    "message_template_en": "❌ Your order #{order_id} cancelled\n\nIf you have any questions, don't hesitate to contact us."
                },

                # Email Templates (disabled by default)
                {
                    "event_type": NotificationEventType.ORDER_CREATED,
                    "channel": NotificationChannel.EMAIL,
                    "is_enabled": False,
                    "message_template_ar": "مرحباً {customer_name}، تم استلام طلبك #{order_id}",
                    "message_template_en": "Hello {customer_name}, your order #{order_id} received"
                },
                {
                    "event_type": NotificationEventType.ORDER_PROCESSING,
                    "channel": NotificationChannel.EMAIL,
                    "is_enabled": False,
                    "message_template_ar": "طلبك #{order_id} قيد التجهيز",
                    "message_template_en": "Your order #{order_id} is processing"
                },
                {
                    "event_type": NotificationEventType.ORDER_SHIPPED,
                    "channel": NotificationChannel.EMAIL,
                    "is_enabled": False,
                    "message_template_ar": "تم شحن طلبك #{order_id}",
                    "message_template_en": "Your order #{order_id} shipped"
                },
                {
                    "event_type": NotificationEventType.ORDER_COMPLETED,
                    "channel": NotificationChannel.EMAIL,
                    "is_enabled": False,
                    "message_template_ar": "تم تسليم طلبك #{order_id}",
                    "message_template_en": "Your order #{order_id} delivered"
                },
                {
                    "event_type": NotificationEventType.ORDER_CANCELLED,
                    "channel": NotificationChannel.EMAIL,
                    "is_enabled": False,
                    "message_template_ar": "تم إلغاء طلبك #{order_id}",
                    "message_template_en": "Your order #{order_id} cancelled"
                },
            ]

            for template_data in templates:
                template = NotificationTemplate(**template_data)
                session.add(template)

            await session.commit()
            logger.info(f"Created {len(templates)} notification templates!")
        else:
            logger.info(f"Notification templates already exist ({len(existing_templates)} templates)")


async def run_startup():
    """Run all startup tasks in order."""
    await create_tables()
    await seed_core_data()
    await seed_admin_user()
    await seed_notification_templates()
