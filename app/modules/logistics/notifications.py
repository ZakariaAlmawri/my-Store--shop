"""
Shipment Notification Service
Handles triggering, rendering, and dispatching notifications when shipment events occur.
"""
from typing import Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.logger import get_logger

logger = get_logger()


class ShipmentNotifier:
    """Manages shipment notification logic."""

    SAMPLE_DATA = {
        "customer_name": "أحمد محمد",
        "tracking_number": "TRK-20260302-001",
        "estimated_date": "2026-03-05",
        "order_number": "ORD-1234",
        "company_name": "أرامكس",
        "delivery_attempts": "1",
        "store_name": "متجري",
        "driver_name": "خالد العتيبي",
        "driver_phone": "0501234567",
    }

    def get_sample_data(self) -> Dict[str, str]:
        return self.SAMPLE_DATA.copy()

    def render_template(self, template: str, data: Dict[str, str]) -> str:
        """Replace {{variable}} placeholders with actual data."""
        result = template
        for key, value in data.items():
            result = result.replace("{{" + key + "}}", str(value))
        return result

    def build_data_from_shipment(self, shipment) -> Dict[str, str]:
        """Extract template variables from a Shipment ORM instance."""
        return {
            "customer_name": shipment.recipient_name or "",
            "tracking_number": shipment.tracking_number or "",
            "estimated_date": str(shipment.estimated_delivery_date) if shipment.estimated_delivery_date else "",
            "order_number": str(shipment.order_id) if shipment.order_id else "",
            "company_name": shipment.company.name if hasattr(shipment, "company") and shipment.company else "",
            "delivery_attempts": str(shipment.delivery_attempts or 0),
            "store_name": "متجري",
            "driver_name": "",
            "driver_phone": "",
        }

    async def trigger(self, event: str, shipment, db: AsyncSession):
        """
        Find a matching notification template for the event and dispatch.
        """
        from app.modules.logistics.models import LogisticsNotificationTemplate, LogisticsNotificationLog

        stmt = select(LogisticsNotificationTemplate).where(
            LogisticsNotificationTemplate.trigger_event == event,
            LogisticsNotificationTemplate.is_active == True
        )
        template = (await db.execute(stmt)).scalar_one_or_none()
        if not template:
            return  # No template configured for this event

        data = self.build_data_from_shipment(shipment)

        # SMS
        if template.sms_enabled and template.sms_template and shipment.recipient_phone:
            message = self.render_template(template.sms_template, data)
            status = await self._send_sms(shipment.recipient_phone, message)
            log = NotificationLog(
                shipment_id=shipment.id,
                template_id=template.id,
                event=event,
                channel="sms",
                recipient=shipment.recipient_phone,
                status=status,
                message_content=message,
            )
            db.add(log)

        # Email — stub (would need customer email from order)
        if template.email_enabled and template.email_subject:
            subject = self.render_template(template.email_subject, data)
            body = self.render_template(template.email_body or "", data)
            recipient_email = "customer@example.com"  # Would come from order data
            status = await self._send_email(recipient_email, subject, body)
            log = NotificationLog(
                shipment_id=shipment.id,
                template_id=template.id,
                event=event,
                channel="email",
                recipient=recipient_email,
                status=status,
                message_content=f"Subject: {subject}\n{body}",
            )
            db.add(log)

        # WhatsApp
        if template.whatsapp_enabled and template.whatsapp_template and shipment.recipient_phone:
            message = self.render_template(template.whatsapp_template, data)
            status = await self._send_whatsapp(shipment.recipient_phone, message)
            log = NotificationLog(
                shipment_id=shipment.id,
                template_id=template.id,
                event=event,
                channel="whatsapp",
                recipient=shipment.recipient_phone,
                status=status,
                message_content=message,
            )
            db.add(log)

        await db.commit()

    async def _send_sms(self, phone: str, message: str) -> str:
        """Stub: Would integrate with SMS gateway (Unifonic, Twilio, etc.)"""
        # In production, this would call the SMS API
        logger.info(f"[SMS] To: {phone} | Message: {message[:50]}...")
        return "sent"

    async def _send_email(self, email: str, subject: str, body: str) -> str:
        """Stub: Would integrate with email service (SMTP, SendGrid, etc.)"""
        logger.info(f"[EMAIL] To: {email} | Subject: {subject}")
        return "sent"

    async def _send_whatsapp(self, phone: str, message: str) -> str:
        """Stub: Would integrate with WhatsApp Business API"""
        logger.info(f"[WHATSAPP] To: {phone} | Message: {message[:50]}...")
        return "sent"
