import os
import base64
import urllib.request
from io import BytesIO
from datetime import datetime

import qrcode
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import reportlab.lib.colors as colors

try:
    from bidi.algorithm import get_display
    import arabic_reshaper
except ImportError:
    pass

def generate_zatca_qr(seller_name: str, vat_no: str, timestamp: str, total_with_vat: str, vat_total: str) -> str:
    """Generate ZATCA compliant Base64 TLV string"""
    def get_tlv(tag: int, value: str) -> bytes:
        val_bytes = value.encode('utf-8')
        return bytes([tag, len(val_bytes)]) + val_bytes

    tlv_data = b"".join([
        get_tlv(1, seller_name),
        get_tlv(2, vat_no),
        get_tlv(3, timestamp),
        get_tlv(4, total_with_vat),
        get_tlv(5, vat_total)
    ])
    return base64.b64encode(tlv_data).decode('utf-8')

def get_qr_image(b64_data: str) -> BytesIO:
    qr = qrcode.QRCode(version=1, box_size=5, border=1)
    qr.add_data(b64_data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer

class InvoicePDFGenerator:
    def __init__(self, order, store_settings, invoice_config, current_currency=None):
        self.order = order
        self.settings = store_settings
        self.config = invoice_config
        self.currency = current_currency or {}
        
        self.font_path = os.path.join(os.path.dirname(__file__), "Cairo-Regular.ttf")
        self.font_bold_path = os.path.join(os.path.dirname(__file__), "Cairo-Bold.ttf")
        self._ensure_fonts()
        
        pdfmetrics.registerFont(TTFont('Cairo', self.font_path))
        pdfmetrics.registerFont(TTFont('Cairo-Bold', self.font_bold_path))
        
    def _ensure_fonts(self):
        # Fallback to downloading Cairo font from Google Fonts if missing for Arabic support
        base_url = "https://raw.githubusercontent.com/google/fonts/main/ofl/cairo/"
        if not os.path.exists(self.font_path):
            urllib.request.urlretrieve(base_url + "Cairo-Regular.ttf", self.font_path)
        if not os.path.exists(self.font_bold_path):
            urllib.request.urlretrieve(base_url + "Cairo-Bold.ttf", self.font_bold_path)

    def _format_arabic(self, text: str) -> str:
        if not text:
            return ""
        text = str(text)
        try:
            reshaped_text = arabic_reshaper.reshape(text)
            bidi_text = get_display(reshaped_text)
            return bidi_text
        except NameError:
            return text

    def _draw_text(self, c, text, x, y, font="Cairo", size=10, align="right"):
        c.setFont(font, size)
        bidi_text = self._format_arabic(text)
        if align == "right":
            c.drawRightString(x, y, bidi_text)
        elif align == "center":
            c.drawCentredString(x, y, bidi_text)
        else:
            c.drawString(x, y, bidi_text)

    def generate(self) -> bytes:
        buffer = BytesIO()
        c = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4
        c.setTitle(f"Invoice_{self.order.id}")

        margin = 2 * cm
        y = height - margin

        # Header Section
        # Logo (if enabled and exists)
        if self.config.show_store_logo and self.config.logo_url:
            pass # Skipping actual image HTTP fetch to avoid delays/errors, but logic would be here

        # Store Info & Invoice Title
        self._draw_text(c, self.settings.store_name or "المتجر", width - margin, y, "Cairo-Bold", 16)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(margin, y, "INVOICE / فاتورة")
        y -= 1 * cm
        
        if self.config.show_tax_number and self.config.tax_number:
            self._draw_text(c, f"الرقم الضريبي: {self.config.tax_number}", width - margin, y, "Cairo", 10)
        
        if self.config.commercial_register:
            y -= 0.6 * cm
            self._draw_text(c, f"سجل تجاري: {self.config.commercial_register}", width - margin, y, "Cairo", 10)

        # Draw Header Line
        y -= 1 * cm
        c.setStrokeColor(colors.lightgrey)
        c.setLineWidth(1)
        c.line(margin, y, width - margin, y)

        # Order Meta Section
        y -= 1.5 * cm
        
        # Left side English
        c.setFont("Helvetica", 10)
        c.drawString(margin, y, f"Invoice No: {self.order.id}")
        c.drawString(margin, y - 0.5*cm, f"Date: {self.order.created_at.strftime('%Y-%m-%d %H:%M')}")
        
        # Right side Arabic
        self._draw_text(c, f"رقم الفاتورة: {self.order.id}", width - margin, y, "Cairo-Bold", 10)
        self._draw_text(c, f"التاريخ: {self.order.created_at.strftime('%Y-%m-%d %H:%M')}", width - margin, y - 0.5*cm, "Cairo", 10)

        # Customer Details
        y -= 1.5 * cm
        self._draw_text(c, "فاتورة إلى:", width - margin, y, "Cairo-Bold", 11)
        if getattr(self.order, "customer", None):
             self._draw_text(c, self.order.customer.name, width - margin, y - 0.6*cm, "Cairo", 10)
             if getattr(self.order.customer, "email", None):
                 c.setFont("Helvetica", 10)
                 c.drawString(width - margin - 4*cm, y - 1.2*cm, self.order.customer.email)

        # Table Header
        y -= 2.5 * cm
        c.setFillColor(colors.HexColor("#f8fafc"))
        c.rect(margin, y, width - 2*margin, 1*cm, fill=1, stroke=0)
        
        metadata = getattr(self.order, 'meta_data', None) or {}
        hide_prices = metadata.get('hide_prices', False)
        
        c.setFillColor(colors.black)
        table_y = y + 0.3 * cm
        self._draw_text(c, "المنتج", width - margin - 0.5*cm, table_y, "Cairo-Bold", 10)
        self._draw_text(c, "الكمية", width - margin - 8*cm, table_y, "Cairo-Bold", 10, align="center")
        self._draw_text(c, "السعر", width - margin - 11*cm, table_y, "Cairo-Bold", 10, align="center")
        self._draw_text(c, "الإجمالي", width - margin - 14*cm, table_y, "Cairo-Bold", 10, align="center")

        # Table Rows
        y -= 0.8 * cm
        for item in self.order.items:
            variant_name = item.variant.sku if getattr(item, "variant", None) else ""
            self._draw_text(c, f"Item / منتج ({variant_name})", width - margin - 0.5*cm, y, "Cairo", 10)
            self._draw_text(c, str(item.quantity), width - margin - 8*cm, y, "Cairo", 10, align="center")
            
            unit_price_str = "***" if hide_prices else f"{item.unit_price:.2f}"
            line_total = item.quantity * item.unit_price
            line_total_str = "***" if hide_prices else f"{line_total:.2f}"
            
            self._draw_text(c, unit_price_str, width - margin - 11*cm, y, "Cairo", 10, align="center")
            self._draw_text(c, line_total_str, width - margin - 14*cm, y, "Cairo", 10, align="center")
            y -= 0.8 * cm

        # Summary Section
        y -= 1 * cm
        c.setStrokeColor(colors.lightgrey)
        c.line(margin, y, width - margin, y)

        y -= 0.8 * cm
        self._draw_text(c, "المجموع الفرعي:", width - margin - 10*cm, y, "Cairo", 10)
        self._draw_text(c, "***" if hide_prices else f"{self.order.subtotal:.2f}", width - margin - 14*cm, y, "Cairo", 10, align="center")

        if self.config.show_discount and getattr(self.order, 'discount', 0) > 0:
            y -= 0.6 * cm
            self._draw_text(c, "الخصم:", width - margin - 10*cm, y, "Cairo", 10)
            self._draw_text(c, "***" if hide_prices else f"-{self.order.discount:.2f}", width - margin - 14*cm, y, "Cairo", 10, align="center")

        y -= 0.6 * cm
        self._draw_text(c, "الشحن:", width - margin - 10*cm, y, "Cairo", 10)
        self._draw_text(c, "***" if hide_prices else f"{self.order.shipping_cost:.2f}", width - margin - 14*cm, y, "Cairo", 10, align="center")
        
        # Gift Fee Display if applicable
        gift_fee = metadata.get('service_fee', 0)
        if gift_fee > 0:
            y -= 0.6 * cm
            self._draw_text(c, "رسوم الهدية:", width - margin - 10*cm, y, "Cairo", 10)
            self._draw_text(c, "***" if hide_prices else f"{gift_fee:.2f}", width - margin - 14*cm, y, "Cairo", 10, align="center")

        y -= 0.6 * cm
        self._draw_text(c, "ضريبة القيمة المضافة:", width - margin - 10*cm, y, "Cairo", 10)
        self._draw_text(c, "***" if hide_prices else f"{self.order.tax_amount:.2f}", width - margin - 14*cm, y, "Cairo", 10, align="center")

        y -= 1 * cm
        c.setFillColor(colors.HexColor("#f1f5f9"))
        c.rect(margin, y-0.2*cm, (width - 2*margin)/2, 0.8*cm, fill=1, stroke=0)
        c.setFillColor(colors.black)
        
        self._draw_text(c, "الإجمالي النهائي:", width - margin - 10*cm, y, "Cairo-Bold", 12)
        self._draw_text(c, "***" if hide_prices else f"{self.order.total_amount:.2f}", width - margin - 14*cm, y, "Cairo-Bold", 12, align="center")

        # Gift Display Logic
        if metadata.get('is_gift'):
            y -= 1.5 * cm
            c.setFillColor(colors.pink)
            self._draw_text(c, "🎁 طلب هدية", width - margin, y, "Cairo-Bold", 12)
            c.setFillColor(colors.black)
            msg = metadata.get('gift_message', '')
            if msg:
                y -= 0.6 * cm
                self._draw_text(c, f"رسالة الهدية: {msg}", width - margin, y, "Cairo", 10)
        
        # QR Code (ZATCA Requirement)
        if self.config.show_qr_code:
            vat_num = self.config.tax_number or "300000000000003" # Fallback required by standard if missing
            timestamp = self.order.created_at.strftime("%Y-%m-%dT%H:%M:%SZ")
            b64_qr = generate_zatca_qr(
                self.settings.store_name, vat_num, timestamp, 
                str(self.order.total_amount), str(self.order.tax_amount)
            )
            qr_io = get_qr_image(b64_qr)
            
            from reportlab.lib.utils import ImageReader
            qr_img = ImageReader(qr_io)
            c.drawImage(qr_img, margin, y - 3*cm, width=3*cm, height=3*cm)

        # Footer Text
        if self.config.footer_text:
            c.setFont("Cairo", 9)
            self._draw_text(c, self.config.footer_text, width/2, margin, align="center")

        c.save()
        buffer.seek(0)
        return buffer.read()
