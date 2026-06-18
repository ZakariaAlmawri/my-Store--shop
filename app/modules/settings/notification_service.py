
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.modules.settings.models import NotificationTemplate, NotificationChannel, NotificationEventType
from app.modules.sales.models import Order
from app.core.logger import get_logger

logger = get_logger()

class NotificationService:
    @staticmethod
    def render_message(template: str, order: Order, store_name: str = "My Store") -> str:
        """
        Replaces placeholders in the template with actual order data.
        """
        if not template:
            return ""
            
        # Basic variables
        customer_name = order.customer.name if order.customer else "Customer"
        order_id = str(order.id)
        order_status = order.status.value
        # For simplicity, we assume a standard URL structure. In a real app, use a proper URL generator.
        order_url = f"https://mystore.com/orders/{order.id}" 
        
        message = template.replace("{customer_name}", customer_name)
        message = message.replace("{order_id}", order_id)
        message = message.replace("{order_status}", order_status)
        message = message.replace("{order_url}", order_url)
        message = message.replace("{store_name}", store_name)
        
        return message

    @staticmethod
    async def send_notification(
        db: AsyncSession, 
        order: Order, 
        event_type: NotificationEventType, 
        store_name: str = "Zid Store"
    ):
        """
        Checks for enabled templates for the given event type and sends notifications via configured channels.
        """
        logger.info(f"Checking notifications for Order #{order.id}, Event: {event_type}")
        
        # Fetch enabled templates for this event type
        stmt = select(NotificationTemplate).where(
            NotificationTemplate.event_type == event_type,
            NotificationTemplate.is_enabled == True
        )
        result = await db.execute(stmt)
        templates = result.scalars().all()
        
        if not templates:
            logger.info("No enabled templates found for this event.")
            return

        for template in templates:
            # Determine language based on something? 
            # For now, let's assume we send the Arabic message if available, else English.
            # Or send both? Usually depends on customer preference. 
            # Let's default to sending Arabic content for now as it's a Saudi platform context.
            
            message_text = ""
            if template.message_template_ar:
                message_text = NotificationService.render_message(template.message_template_ar, order, store_name)
            elif template.message_template_en:
                 message_text = NotificationService.render_message(template.message_template_en, order, store_name)
            
            if not message_text:
                continue
                
            # Simulate Sending
            channel = template.channel
            await NotificationService._dispatch(channel, order.customer.mobile if order.customer else "", message_text)

    @staticmethod
    async def _dispatch(channel: NotificationChannel, recipient: str, message: str):
        """
        Dispatches notifications via the configured channel.
        Email: Uses SMTP if configured via env vars (SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, SMTP_FROM).
        SMS/WhatsApp: Logged to console (requires external API integration).
        """
        import os

        if channel == NotificationChannel.EMAIL:
            smtp_host = os.getenv("SMTP_HOST", "")
            smtp_port = int(os.getenv("SMTP_PORT", "587"))
            smtp_user = os.getenv("SMTP_USER", "")
            smtp_pass = os.getenv("SMTP_PASS", "")
            smtp_from = os.getenv("SMTP_FROM", smtp_user)

            if smtp_host and smtp_user:
                try:
                    import smtplib
                    from email.mime.text import MIMEText
                    from email.mime.multipart import MIMEMultipart

                    msg = MIMEMultipart("alternative")
                    msg["Subject"] = "إشعار طلب — متجرك"
                    msg["From"] = smtp_from
                    msg["To"] = recipient

                    html_part = MIMEText(
                        f"<div dir='rtl' style='font-family:Tahoma,sans-serif;padding:20px;'>{message}</div>",
                        "html", "utf-8",
                    )
                    msg.attach(html_part)

                    with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
                        server.ehlo()
                        if smtp_port != 25:
                            server.starttls()
                        server.login(smtp_user, smtp_pass)
                        server.sendmail(smtp_from, [recipient], msg.as_string())

                    logger.info(f"✅ EMAIL sent to {recipient}")
                except Exception as e:
                    logger.error(f"❌ EMAIL failed to {recipient}: {e}")
            else:
                logger.info(f"📧 [NO SMTP] EMAIL to {recipient}: {message}")

        elif channel == NotificationChannel.SMS:
            # Requires SMS gateway (e.g. Twilio, Unifonic). Log for now.
            logger.info(f"📱 [SMS] To {recipient}: {message}")

        elif channel == NotificationChannel.WHATSAPP:
            # Requires WhatsApp Business API. Log for now.
            logger.info(f"💬 [WHATSAPP] To {recipient}: {message}")
    
    @staticmethod
    async def send_staff_notification(db: AsyncSession, order: Order, status_key: str, store_settings):
        """
        Sends notifications to staff members based on store settings and role-based routing
        """
        try:
            staff_emails = set()
            
            # Fallback to static emails if set
            if store_settings.staff_emails and isinstance(store_settings.staff_emails, list):
                staff_emails.update(store_settings.staff_emails)
                
            # Query OrderNotificationSetting for role-based routing
            from app.modules.settings.models import OrderNotificationSetting
            from app.modules.auth.models import User
            
            # Map status_key to event_type string if needed, assuming status_key matches OrderNotificationSetting.status 
            stmt = select(OrderNotificationSetting).where(OrderNotificationSetting.status == status_key, OrderNotificationSetting.is_enabled == True)
            result = await db.execute(stmt)
            setting = result.scalar_one_or_none()
            
            if setting and setting.recipient_role_ids:
                # Query users that belong to these groups
                group_ids = [int(g_id) for g_id in setting.recipient_role_ids if str(g_id).isdigit()]
                if group_ids:
                    users_query = select(User).where(User.group_id.in_(group_ids), User.is_active == True)
                    users_result = await db.execute(users_query)
                    role_users = users_result.scalars().all()
                    for user in role_users:
                        if user.email:
                            staff_emails.add(user.email)
            
            if not staff_emails:
                logger.info(f"No staff emails configured for order status: {status_key}")
                return
            
            message = f"تنبيه: تحديث حالة الطلب #{order.id} إلى {status_key}"
            
            for email in staff_emails:
                await NotificationService._dispatch(
                    channel=NotificationChannel.EMAIL,
                    recipient=email,
                    message=message
                )
            
            logger.info(f"Staff notifications sent for order #{order.id}, status: {status_key} to {len(staff_emails)} recipients")
            
        except Exception as e:
            logger.error(f"Error sending staff notification: {e}")
