import asyncio
import logging
from datetime import datetime
from zoneinfo import ZoneInfo
import uuid

from sqlalchemy import select, update
from app.core.database import AsyncSessionLocal
from app.modules.sales.models import AbandonedCart
from app.modules.settings.models import AbandonedCartConfig, NotificationTemplate
from app.modules.settings.notification_service import NotificationService

# Import all models so SQLAlchemy registry finds string relationships
import app.modules.customers.models
import app.modules.catalog.models
import app.modules.marketing.models
import app.modules.logistics.models

logger = logging.getLogger(__name__)

async def render_cart_message(template_text: str, cart: AbandonedCart, store_name: str = "My Store", discount_code: str = "") -> str:
    """Renders a notification template for an abandoned cart"""
    if not template_text:
        return ""
    
    customer_name = cart.customer.name if cart.customer else "Customer"
    cart_url = f"https://mystore.com/checkout"
    
    message = template_text.replace("{customer_name}", customer_name)
    message = message.replace("{cart_url}", cart_url)
    message = message.replace("{store_name}", store_name)
    if discount_code:
        message = message.replace("{discount_code}", discount_code)
        
    return message

async def process_abandoned_carts():
    logger.info("Starting abandoned cart worker...")
    async with AsyncSessionLocal() as db:
        # Load Config
        stmt = select(AbandonedCartConfig).limit(1)
        res = await db.execute(stmt)
        config = res.scalar_one_or_none()

        if not config or not config.is_enabled:
            logger.info("Abandoned cart recovery is disabled. Exiting worker.")
            return

        # Fetch Carts (simulate NOW in simple string compare since we use isoformat strings in sqlite)
        # Note: In production with proper DateTime columns, use native SQL functions
        stmt = select(AbandonedCart).where(
            AbandonedCart.recovery_status != "recovered"
        )
        if config.target_registered_only:
            stmt = stmt.where(AbandonedCart.customer_id.isnot(None))
            
        result = await db.execute(stmt)
        carts = result.scalars().all()
        
        now = datetime.now()
        
        for cart in carts:
            try:
                if not cart.last_activity_at:
                    continue
                
                last_activity = datetime.fromisoformat(cart.last_activity_at)
                hours_since = (now - last_activity).total_seconds() / 3600.0
                
                # Check thresholds
                await check_and_send_reminder(db, cart, config, hours_since, now)

            except Exception as e:
                logger.error(f"Failed processing abandoned cart {cart.id}: {e}")

async def check_and_send_reminder(db, cart, config, hours_since, now):
    try:
        updated = False
        # Reminder 1
        if hours_since >= config.first_reminder_hours and not cart.reminder_1_sent_at:
            logger.info(f"Sending first reminder for cart {cart.id}")
            await dispatch_reminder(db, cart, config.template_id_1)
            cart.reminder_1_sent_at = now.isoformat()
            updated = True
        
        # Reminder 2
        elif cart.reminder_1_sent_at and hours_since >= config.second_reminder_hours and not cart.reminder_2_sent_at:
            logger.info(f"Sending second reminder for cart {cart.id}")
            await dispatch_reminder(db, cart, config.template_id_2)
            cart.reminder_2_sent_at = now.isoformat()
            updated = True
            
        # Reminder 3 (with optional discount code)
        elif cart.reminder_2_sent_at and hours_since >= config.third_reminder_hours and not cart.reminder_3_sent_at:
            logger.info(f"Sending third reminder for cart {cart.id}")
            discount_code = ""
            if config.discount_code_id:
                # Generate unique generic discount code for demonstration
                discount_code = f"DISCOUNT-{uuid.uuid4().hex[:8].upper()}"
            await dispatch_reminder(db, cart, config.template_id_3, discount_code)
            cart.reminder_3_sent_at = now.isoformat()
            updated = True

        if updated:
            db.add(cart)
            await db.commit()
    except Exception as e:
        await db.rollback()
        logger.error(f"Error in sending reminder for cart {cart.id}: {e}")
        # Could log this to a structured "notification_log" table as required

async def dispatch_reminder(db, cart, template_id, discount_code=""):
    if not template_id:
        return
        
    stmt = select(NotificationTemplate).where(NotificationTemplate.id == template_id)
    res = await db.execute(stmt)
    template = res.scalar_one_or_none()
    
    if not template:
        return
        
    # Make sure we have a customer
    phone = cart.customer.phone if cart.customer else ""
    if not phone and cart.customer:
        phone = cart.customer.email # fallback
        
    if not phone:
        # no contact info
        return
        
    message_text = ""
    if template.message_template_ar:
        message_text = await render_cart_message(template.message_template_ar, cart, discount_code=discount_code)
    elif template.message_template_en:
        message_text = await render_cart_message(template.message_template_en, cart, discount_code=discount_code)
        
    if message_text:
        await NotificationService._dispatch(template.channel, phone, message_text)

if __name__ == "__main__":
    asyncio.run(process_abandoned_carts())
