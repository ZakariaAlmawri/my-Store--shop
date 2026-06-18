import hmac
import hashlib
import time
import os
import asyncio
import logging
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from app.modules.sales.models import Order
from app.modules.settings.models import ReviewRequestConfig, NotificationTemplate
from app.modules.settings.notification_service import NotificationService
from app.core.database import AsyncSessionLocal
from app.core.config import settings

logger = logging.getLogger(__name__)

SECRET_KEY = settings.secret_key

def generate_review_token(order_id: int) -> str:
    """Generate an HMAC signed token expiring in 30 days"""
    expires = int(time.time()) + (30 * 24 * 3600)
    msg = f"{order_id}:{expires}"
    signature = hmac.new(SECRET_KEY.encode(), msg.encode(), hashlib.sha256).hexdigest()
    return f"{msg}:{signature}"

def verify_review_token(token: str) -> bool:
    """Verify the HMAC signed token"""
    try:
        order_id_str, expires_str, signature = token.split(":")
        
        if int(time.time()) > int(expires_str):
            return False
            
        msg = f"{order_id_str}:{expires_str}"
        expected_signature = hmac.new(SECRET_KEY.encode(), msg.encode(), hashlib.sha256).hexdigest()
        
        return hmac.compare_digest(expected_signature, signature)
    except Exception:
        return False

async def dispatch_review_request(order_id: int):
    """
    Background task to actually dispatch the review request.
    Called by webhook or separate worker.
    """
    try:
        async with AsyncSessionLocal() as db:
            stmt = select(ReviewRequestConfig).limit(1)
            config = (await db.execute(stmt)).scalar_one_or_none()
            
            if not config or not config.is_enabled:
                return
                
            stmt = select(Order).where(Order.id == order_id)
            order = (await db.execute(stmt)).scalar_one_or_none()
            
            if not order or not order.customer:
                return

            # Check if we should send it NOW based on delivery days (if 0, send now)
            # In a real app we'd queue this for later if send_after_delivery_days > 0
            # For this prototype, we'll demonstrate immediate sending via NotificationService
            template_id = config.template_id
            if not template_id:
                return

            stmt = select(NotificationTemplate).where(NotificationTemplate.id == template_id)
            template = (await db.execute(stmt)).scalar_one_or_none()
            
            if not template:
                return

            token = generate_review_token(order.id)
            review_link = f"https://mystore.com/orders/{order.id}/review?token={token}"

            phone = order.customer.phone
            if not phone:
                phone = order.customer.email
                if not phone: return # No contact

            # Simple rendering replacement
            store_name = "My Store" # Should be dynamic based on StoreSettings
            text_ar = template.message_template_ar or ""
            text_en = template.message_template_en or ""
            
            text_ar = text_ar.replace("{customer_name}", order.customer.name)
            text_ar = text_ar.replace("{review_url}", review_link)
            text_ar = text_ar.replace("{store_name}", store_name)
            
            text_en = text_en.replace("{customer_name}", order.customer.name)
            text_en = text_en.replace("{review_url}", review_link)
            text_en = text_en.replace("{store_name}", store_name)
            
            message = text_ar if text_ar else text_en
            
            if message:
                await NotificationService._dispatch(template.channel, phone, message)
                logger.info(f"✅ Dispatched review request for order {order.id}")
                
    except Exception as e:
        logger.error(f"Failed to dispatch review request: {e}", exc_info=True)
