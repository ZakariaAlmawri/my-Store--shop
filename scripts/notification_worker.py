import asyncio
import os
import sys
from datetime import datetime, timedelta

# Standard relative imports hack for standalone scripts
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select, and_, or_
from app.core.database import AsyncSessionLocal
from app.modules.settings.models import NotificationOutbox, NotificationOutboxStatus, NotificationEventType
from app.modules.sales.models import Order
from app.modules.settings.notification_service import NotificationService
from app.modules.customers.models import Customer
from app.modules.sales.models import OrderItem
from app.modules.catalog.models import ProductVariant
from app.modules.marketing.models import Affiliate
import logging
from sqlalchemy.orm import selectinload

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("NotificationWorker")

MAX_RETRIES = 3

async def process_outbox_queue():
    while True:
        try:
            async with AsyncSessionLocal() as db:
                # Polling for PENDING or ready-to-retry FAILED outbox messages
                # Using skip_locked is not strictly supported by SQLite, but we are mimicking it programmatically.
                # In PostgreSQL, we'd use .with_for_update(skip_locked=True)
                
                now = datetime.now()
                stmt = select(NotificationOutbox).where(
                    or_(
                        NotificationOutbox.status == NotificationOutboxStatus.PENDING,
                        and_(
                            NotificationOutbox.status == NotificationOutboxStatus.FAILED,
                            NotificationOutbox.retries < MAX_RETRIES,
                            NotificationOutbox.next_retry_at <= now
                        )
                    )
                ).limit(10)
                
                result = await db.execute(stmt)
                records = result.scalars().all()
                
                if not records:
                    await asyncio.sleep(5)
                    continue

                for record in records:
                    logger.info(f"Processing Outbox Record {record.id} for Order {record.order_id}")
                    record.status = NotificationOutboxStatus.PROCESSING
                    await db.commit() # Lock it (rudimentary without skip_locked)
                    
                    try:
                        # Load order with necessary relationships
                        order_stmt = select(Order).options(
                            selectinload(Order.customer),
                            selectinload(Order.items).selectinload(OrderItem.variant)
                        ).where(Order.id == record.order_id)
                        
                        order_res = await db.execute(order_stmt)
                        order = order_res.scalar_one_or_none()
                        
                        if not order:
                            raise ValueError(f"Order {record.order_id} not found.")

                        # Determine the typed event
                        event_type = NotificationEventType(record.event_type)

                        # Actually dispatch
                        await NotificationService.send_notification(db, order, event_type)
                        
                        record.status = NotificationOutboxStatus.COMPLETED
                        record.error_log = None
                        logger.info(f"✅ Successfully dispatched NotificationOutbox {record.id}")

                    except Exception as e:
                        logger.error(f"❌ Failed to dispatch Outbox {record.id}: {e}")
                        record.retries += 1
                        record.error_log = str(e)
                        
                        if record.retries >= MAX_RETRIES:
                            record.status = NotificationOutboxStatus.FAILED
                            logger.error(f"   [DEAD LETTER] Outbox {record.id} exceeded {MAX_RETRIES} retries. Abandoning.")
                        else:
                            record.status = NotificationOutboxStatus.FAILED
                            # Exponential backoff (e.g. 5 mins, 25 mins)
                            delay_minutes = 5 ** record.retries
                            record.next_retry_at = datetime.now() + timedelta(minutes=delay_minutes)
                            logger.info(f"   [RETRY SCHEDULED] Will retry Outbox {record.id} in {delay_minutes} minutes.")

                    await db.commit()

        except Exception as queue_e:
            logger.error(f"Worker iteration crashed: {queue_e}")
            await asyncio.sleep(10)

if __name__ == "__main__":
    logger.info("Starting NotificationOutbox Async Worker...")
    asyncio.run(process_outbox_queue())
