"""
Enterprise Store Platform — Professional System Analysis PDF Report Generator
Uses ReportLab with Arabic support (arabic_reshaper + python-bidi)
"""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm, cm
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, KeepTogether
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus.flowables import Flowable
import arabic_reshaper
from bidi.algorithm import get_display

# ─── Colors ───
NAVY      = HexColor("#0F1B2D")
DARK_BLUE = HexColor("#1A2744")
ACCENT    = HexColor("#3B82F6")
ACCENT2   = HexColor("#10B981")
ACCENT3   = HexColor("#F59E0B")
LIGHT_BG  = HexColor("#F8FAFC")
BORDER    = HexColor("#E2E8F0")
TEXT_DARK  = HexColor("#1E293B")
TEXT_MED   = HexColor("#475569")
TEXT_LIGHT = HexColor("#94A3B8")
ROW_ALT    = HexColor("#F1F5F9")
SUCCESS    = HexColor("#22C55E")
WARNING    = HexColor("#EAB308")
DANGER     = HexColor("#EF4444")

# ─── Font Registration ───
FONTS_DIR = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
pdfmetrics.registerFont(TTFont("Tahoma", os.path.join(FONTS_DIR, "tahoma.ttf")))
pdfmetrics.registerFont(TTFont("TahomaBd", os.path.join(FONTS_DIR, "tahomabd.ttf")))
pdfmetrics.registerFont(TTFont("Calibri", os.path.join(FONTS_DIR, "calibri.ttf")))
pdfmetrics.registerFont(TTFont("CalibriBd", os.path.join(FONTS_DIR, "calibrib.ttf")))

def ar(text):
    """Reshape Arabic text for correct PDF rendering."""
    if not text:
        return ""
    reshaped = arabic_reshaper.reshape(str(text))
    return get_display(reshaped)

OUTPUT_PATH = r"d:\Store\System_Analysis_Report.pdf"

# ─── Styles ───
styles = getSampleStyleSheet()

def make_style(name, font="Calibri", size=10, color=TEXT_DARK, align=TA_LEFT,
               space_before=0, space_after=4, leading=None, bold=False):
    f = "CalibriBd" if bold and "Calibri" in font else ("TahomaBd" if bold else font)
    return ParagraphStyle(name, fontName=f, fontSize=size, textColor=color,
                          alignment=align, spaceBefore=space_before,
                          spaceAfter=space_after, leading=leading or size * 1.4)

S_TITLE    = make_style("Title", size=28, color=white, bold=True, align=TA_CENTER, leading=36)
S_SUBTITLE = make_style("Sub", size=13, color=HexColor("#94A3B8"), align=TA_CENTER)
S_H1       = make_style("H1", size=18, color=NAVY, bold=True, space_before=16, space_after=8)
S_H2       = make_style("H2", size=14, color=DARK_BLUE, bold=True, space_before=12, space_after=6)
S_H3       = make_style("H3", size=11, color=ACCENT, bold=True, space_before=8, space_after=4)
S_BODY     = make_style("Body", size=9.5, color=TEXT_DARK, space_after=3, leading=14)
S_BODY_SM  = make_style("BodySm", size=8.5, color=TEXT_MED, leading=12)
S_BULLET   = make_style("Bullet", size=9.5, color=TEXT_DARK, leading=13)
S_TH       = make_style("TH", size=8.5, color=white, bold=True, align=TA_CENTER)
S_TD       = make_style("TD", size=8, color=TEXT_DARK, leading=11)
S_TD_C     = make_style("TDC", size=8, color=TEXT_DARK, align=TA_CENTER, leading=11)
S_CODE     = make_style("Code", font="Courier", size=7.5, color=TEXT_DARK, leading=10)
S_AR       = make_style("Ar", font="Tahoma", size=9, color=TEXT_DARK, align=TA_RIGHT, leading=13)
S_NOTE     = make_style("Note", size=8.5, color=HexColor("#1E40AF"), leading=12)


class GradientRect(Flowable):
    """A colored rectangle block for section headers."""
    def __init__(self, width, height, color1, color2=None):
        super().__init__()
        self.width = width
        self.height = height
        self.color1 = color1
        self.color2 = color2 or color1

    def draw(self):
        self.canv.setFillColor(self.color1)
        self.canv.roundRect(0, 0, self.width, self.height, 6, fill=1, stroke=0)


class SectionBadge(Flowable):
    """Numbered section badge."""
    def __init__(self, number, title, width=480):
        super().__init__()
        self.number = number
        self.title = title
        self.w = width
        self.height = 32

    def draw(self):
        c = self.canv
        # Background bar
        c.setFillColor(NAVY)
        c.roundRect(0, 0, self.w, self.height, 5, fill=1, stroke=0)
        # Number circle
        c.setFillColor(ACCENT)
        c.circle(22, self.height / 2, 12, fill=1, stroke=0)
        c.setFillColor(white)
        c.setFont("CalibriBd", 12)
        c.drawCentredString(22, self.height / 2 - 4, str(self.number))
        # Title
        c.setFont("CalibriBd", 13)
        c.drawString(42, self.height / 2 - 5, self.title)


def make_table(headers, rows, col_widths=None, alt_rows=True):
    """Create a styled table."""
    pw = 480
    if not col_widths:
        col_widths = [pw / len(headers)] * len(headers)
    hdr = [[Paragraph(h, S_TH) for h in headers]]
    body = []
    for row in rows:
        body.append([Paragraph(str(c), S_TD_C if len(str(c)) < 15 else S_TD) for c in row])
    data = hdr + body
    t = Table(data, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("FONTNAME", (0, 0), (-1, 0), "CalibriBd"),
        ("FONTSIZE", (0, 0), (-1, 0), 8.5),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]
    if alt_rows:
        for i in range(1, len(data)):
            if i % 2 == 0:
                style_cmds.append(("BACKGROUND", (0, i), (-1, i), ROW_ALT))
    t.setStyle(TableStyle(style_cmds))
    return t


def bullet(text):
    return Paragraph(f"<bullet>&bull;</bullet>  {text}", S_BULLET)

def hr():
    return HRFlowable(width="100%", thickness=0.5, color=BORDER, spaceBefore=6, spaceAfter=6)

def sp(h=6):
    return Spacer(1, h)

# ─── Page Template ───
def header_footer(canvas, doc):
    canvas.saveState()
    w, h = A4
    # Header line
    canvas.setStrokeColor(ACCENT)
    canvas.setLineWidth(1.5)
    canvas.line(30, h - 35, w - 30, h - 35)
    canvas.setFont("CalibriBd", 7)
    canvas.setFillColor(TEXT_LIGHT)
    canvas.drawString(35, h - 30, "Enterprise Store Platform — System Analysis Report")
    canvas.drawRightString(w - 35, h - 30, "Confidential")
    # Footer
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(30, 35, w - 30, 35)
    canvas.setFont("Calibri", 7)
    canvas.setFillColor(TEXT_LIGHT)
    canvas.drawString(35, 23, "Generated: 2026-03-09  |  FastAPI 2.0 + SQLAlchemy 2.0")
    canvas.drawRightString(w - 35, 23, f"Page {doc.page}")
    canvas.restoreState()


# ═══════════════════════════════════════════════════════════
# BUILD THE REPORT
# ═══════════════════════════════════════════════════════════
def build():
    doc = SimpleDocTemplate(
        OUTPUT_PATH, pagesize=A4,
        topMargin=22*mm, bottomMargin=20*mm,
        leftMargin=20*mm, rightMargin=20*mm,
        title="Enterprise Store Platform — System Analysis Report",
        author="AI System Analyst"
    )
    story = []
    pw = 480  # usable page width in points

    # ════════════════════════════════════════════════
    # COVER PAGE
    # ════════════════════════════════════════════════
    story.append(Spacer(1, 80))
    # Logo area
    cover_bg = GradientRect(pw, 220, NAVY)
    story.append(cover_bg)
    story.append(Spacer(1, -200))
    story.append(Paragraph("ENTERPRISE STORE PLATFORM", S_TITLE))
    story.append(Spacer(1, 6))
    story.append(Paragraph("Complete System Analysis Report",
                           make_style("cs", size=16, color=ACCENT, align=TA_CENTER, bold=True)))
    story.append(Spacer(1, 20))
    story.append(Paragraph("Deep Technical Analysis  •  Database Schema  •  UI/UX Review  •  Completion Assessment",
                           S_SUBTITLE))
    story.append(Spacer(1, 60))

    # Info cards
    info_data = [
        ["Platform", "FastAPI 2.0 + SQLAlchemy 2.0 + Jinja2 SSR"],
        ["Database", "SQLite (dev) / PostgreSQL (prod)"],
        ["Language", "Python 3.x (Async)"],
        ["Analysis Date", "2026-03-09"],
        ["Total Modules", "16 Backend Modules"],
        ["Total DB Tables", "70+ Tables"],
        ["Total Templates", "149 HTML Templates"],
        ["Overall Completion", "~78%"],
    ]
    info_table = Table(
        [[Paragraph(f"<b>{r[0]}</b>", make_style("il", size=9, color=TEXT_MED, bold=True)),
          Paragraph(r[1], make_style("iv", size=9.5, color=TEXT_DARK))] for r in info_data],
        colWidths=[130, 350]
    )
    info_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(info_table)
    story.append(PageBreak())

    # ════════════════════════════════════════════════
    # TABLE OF CONTENTS
    # ════════════════════════════════════════════════
    story.append(Paragraph("TABLE OF CONTENTS", S_H1))
    story.append(hr())
    toc_items = [
        ("1", "Project File Structure", "Full hierarchical tree of all files and folders"),
        ("2", "Database Analysis", "70+ tables with fields, types, keys, relationships & ER diagram"),
        ("3", "Frontend & UI Analysis", "Browser-based analysis of 15+ pages"),
        ("4", "System Page Inventory", "70-row complete page listing with completion status"),
        ("5", "System Completion Report", "Architecture evaluation & overall assessment (~78%)"),
    ]
    for num, title, desc in toc_items:
        story.append(Spacer(1, 4))
        row = Table(
            [[Paragraph(f'<font color="{ACCENT.hexval()}" size="14"><b>{num}</b></font>', S_BODY),
              Paragraph(f"<b>{title}</b><br/><font size='8' color='{TEXT_MED.hexval()}'>{desc}</font>", S_BODY)]],
            colWidths=[35, 445]
        )
        row.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (0, 0), 0),
        ]))
        story.append(row)
    story.append(PageBreak())

    # ════════════════════════════════════════════════
    # SECTION 1: PROJECT FILE STRUCTURE
    # ════════════════════════════════════════════════
    story.append(SectionBadge(1, "PROJECT FILE STRUCTURE", pw))
    story.append(sp(10))
    story.append(Paragraph("Complete hierarchical tree of the project codebase, showing all directories and key files.", S_BODY))
    story.append(sp(6))

    tree_lines = [
        ("d:\\Store/", "Root directory", True),
        ("├── app/", "Core application package", True),
        ("│   ├── main.py", "FastAPI app creation, middleware, routing", False),
        ("│   ├── startup.py", "DB init, seeding, startup tasks", False),
        ("│   ├── dependencies.py", "Auth dependency injection", False),
        ("│   ├── core/", "Shared infrastructure", True),
        ("│   │   ├── config.py / database.py", "Settings & async DB engine", False),
        ("│   │   ├── security.py / encryption.py", "Password hashing & AES encryption", False),
        ("│   │   ├── rate_limit.py / exceptions.py", "Rate limiter & error handlers", False),
        ("│   │   └── logger.py / schemas.py", "Structured logging & shared schemas", False),
        ("│   ├── middlewares/", "Middleware stack (5 middlewares)", True),
        ("│   │   └── csrf.py / correlation.py / maintenance.py / security_headers.py", "", False),
        ("│   ├── workers/", "Background job workers", True),
        ("│   │   └── abandoned_cart_worker.py / export_worker.py", "", False),
        ("│   └── modules/ (16 modules)", "Feature modules", True),
        ("│       ├── auth/", "Authentication & authorization", False),
        ("│       ├── catalog/", "Product catalog (products, categories, variants)", False),
        ("│       ├── customers/", "Customer management & CRM", False),
        ("│       ├── inventory/", "Warehouse & stock management", False),
        ("│       ├── sales/", "Orders & checkout", False),
        ("│       ├── logistics/", "Shipping ecosystem (carriers, zones, tracking)", False),
        ("│       ├── payments/", "Payment processing (Moyasar, Stripe)", False),
        ("│       ├── marketing/", "Coupons, bundles, campaigns, affiliates", False),
        ("│       ├── loyalty/", "Reward points program", False),
        ("│       ├── settings/", "Store configuration (25+ models)", False),
        ("│       ├── store/", "CMS & landing pages", False),
        ("│       ├── storefront/", "Public customer-facing store", False),
        ("│       ├── analytics/", "Reports & dashboards", False),
        ("│       ├── invoices/", "PDF invoice generation (QR codes)", False),
        ("│       └── zatca/", "Saudi ZATCA e-invoicing compliance", False),
        ("├── templates/", "149 Jinja2 HTML templates", True),
        ("├── static/", "CSS (20), JS (50+), images, data", True),
        ("├── migrations/", "Alembic migration system", True),
        ("├── requirements.txt", "30 Python dependencies", False),
        ("└── .env / alembic.ini", "Environment & migration config", False),
    ]

    tree_data = []
    for path, desc, is_dir in tree_lines:
        color = ACCENT.hexval() if is_dir else TEXT_DARK.hexval()
        weight = "b" if is_dir else ""
        tree_data.append([
            Paragraph(f"<font face='Courier' size='7.5' color='{color}'><{weight}>{path}</{weight}></font>", S_CODE),
            Paragraph(f"<font size='7.5' color='{TEXT_MED.hexval()}'>{desc}</font>", S_BODY_SM)
        ])

    tree_table = Table(tree_data, colWidths=[260, 220])
    tree_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (0, -1), 4),
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
    ]))
    story.append(tree_table)
    story.append(PageBreak())

    # ════════════════════════════════════════════════
    # SECTION 2: DATABASE ANALYSIS
    # ════════════════════════════════════════════════
    story.append(SectionBadge(2, "DATABASE ANALYSIS", pw))
    story.append(sp(10))
    story.append(Paragraph("The system uses <b>SQLAlchemy 2.0</b> with async sessions. Models use <b>UUID primary keys</b>, "
                           "<b>TimeStampedModel</b> base class (created_at/updated_at), and <b>AES encryption</b> for sensitive fields.", S_BODY))
    story.append(sp(8))

    # DB module summary table
    story.append(Paragraph("<b>Database Modules Overview</b>", S_H2))
    db_summary = [
        ["Authentication", "4", "users, work_groups, security_settings, analytics"],
        ["Product Catalog", "13", "products, variants, categories, images, options, reviews, questions, attributes, etc."],
        ["Customers", "5", "customers, groups, wishlist, addresses, password_reset_tokens"],
        ["Inventory", "6", "warehouses, inventory_items, stock_movements, transfers, stock_takings"],
        ["Sales & Orders", "7", "orders, order_items, shipping_addresses, abandoned_carts, status_history, idempotency"],
        ["Logistics", "15", "shipping_companies, zones, methods, rates, drivers, shipments, notifications"],
        ["Payments", "5", "payment_gateways, transactions, bank_accounts, settings, payment_links"],
        ["Marketing", "11", "coupons, bundles, automatic_discounts, affiliates, campaigns, wallets, message_logs"],
        ["Loyalty", "3", "loyalty_config, redemption_rules, point_transactions"],
        ["Settings", "25+", "store_settings, notifications, legal, checkout, gifting, invoices, tax, menus, audit, etc."],
        ["Store/CMS", "4", "landing_templates, landing_pages, static_pages, faqs"],
        ["ZATCA", "1", "zatca_configs (encrypted VAT/cert fields)"],
    ]
    story.append(make_table(
        ["Module", "Tables", "Key Tables"],
        db_summary,
        col_widths=[90, 45, 345]
    ))
    story.append(sp(10))

    # Auth tables
    story.append(Paragraph("<b>Authentication & Authorization Tables</b>", S_H3))
    story.append(make_table(
        ["Table", "Purpose", "Key Fields / Notes"],
        [
            ["users", "System users", "id, username, email, password_hash, role (enum), group_id (FK), failed_login_attempts, locked_until, token_version"],
            ["work_groups", "Permission-based role groups", "id, name, permissions (JSON array)"],
            ["security_settings", "Per-user security config", "user_id (FK, unique), two_factor_enabled, otp_method, session_policy"],
        ],
        col_widths=[105, 120, 255]
    ))
    story.append(sp(8))

    # Catalog tables
    story.append(Paragraph("<b>Product Catalog Tables</b>", S_H3))
    story.append(make_table(
        ["Table", "Purpose", "Key Fields"],
        [
            ["categories", "Hierarchical categories", "UUID PK, parent_id (self-ref FK), name, slug (unique), seo fields"],
            ["products", "Main product entities", "UUID PK, name, product_type, status, category_id (FK), slug (unique), SEO fields"],
            ["product_variants", "SKU-level units", "UUID PK, product_id (FK), sku (unique), barcode, price, cost, compare_at, quantity, weight"],
            ["product_images", "Media gallery", "UUID PK, product_id (FK), image_url, alt_text, is_main, display_order"],
            ["product_options", "Option schemas (Size/Color)", "UUID PK, product_id (FK), name, values (JSON)"],
            ["product_reviews", "Customer reviews (1-5★)", "UUID PK, product_id (FK), customer_name, rating, comment, status (enum)"],
            ["product_questions", "Product Q&A", "UUID PK, product_id (FK), question_text, answer_text, status"],
        ],
        col_widths=[105, 115, 260]
    ))
    story.append(sp(8))

    # Inventory tables
    story.append(Paragraph("<b>Inventory Tables</b>", S_H3))
    story.append(make_table(
        ["Table", "Purpose", "Key Fields"],
        [
            ["warehouses", "Physical locations/branches", "id, name, name_en, country/city/district, lat/lng, branch_type, priority, is_active"],
            ["inventory_items", "Per-variant per-warehouse stock", "id, variant_id+warehouse_id (unique), quantity (CHECK ≥ 0)"],
            ["stock_movements", "Stock change audit trail", "id, variant_id, warehouse_id, qty_change, reason (enum), related_id"],
            ["transfer_requests", "Inter-warehouse transfers", "id, source/destination warehouse FKs, status, items (JSON)"],
            ["stock_takings", "Inventory audit sessions", "id, warehouse_id, name, type, status, completed_at → stock_taking_items"],
        ],
        col_widths=[110, 130, 240]
    ))
    story.append(sp(8))

    # Sales tables
    story.append(Paragraph("<b>Sales & Orders Tables</b>", S_H3))
    story.append(make_table(
        ["Table", "Purpose", "Key Fields"],
        [
            ["orders", "Order records", "id, customer_id (FK), status (enum), payment_status/method, shipping_cost/tax/total, tracking, is_draft, meta (JSON)"],
            ["order_items", "Line items per order", "id, order_id (FK), variant_id (FK), quantity, unit_price"],
            ["shipping_addresses", "Per-order delivery address", "id, order_id (FK, unique), address_lines, lat/lng"],
            ["abandoned_carts", "Cart recovery tracking", "id, customer_id (FK), items (JSON), recovery_status, reminder timestamps"],
            ["order_status_history", "Status change audit", "id, order_id (FK), old_status, new_status, changed_by"],
        ],
        col_widths=[115, 120, 245]
    ))
    story.append(sp(8))

    # Logistics tables
    story.append(Paragraph("<b>Logistics & Shipping Tables</b>", S_H3))
    story.append(make_table(
        ["Table", "Purpose", "Key Fields"],
        [
            ["shipping_companies", "Carrier profiles + API", "id, name, slug (unique), integration_type, api_key/secret (AES encrypted), soft delete"],
            ["shipping_zones", "Geographic zones", "id, name_ar/en, zone_type, country_code, cities (JSON), delivery_days"],
            ["shipping_methods", "Delivery types", "id, name_ar/en, shipping_type, days range, pricing, capabilities"],
            ["shipping_rates", "Price matrix", "id, company_id × zone_id × method_id (FKs), base_cost, per_kg_cost, free threshold"],
            ["drivers", "Local delivery drivers", "id, name, phone (unique), vehicle_details, is_active"],
            ["shipments", "Shipment tracking", "id, order_id (FK), tracking_number (unique), status, recipient, COD flag, cost"],
        ],
        col_widths=[110, 115, 255]
    ))
    story.append(sp(8))

    # Payments tables
    story.append(Paragraph("<b>Payment Tables</b>", S_H3))
    story.append(make_table(
        ["Table", "Purpose", "Key Fields"],
        [
            ["payment_gateways", "Gateway configs", "id, name, slug (unique), type (enum), config (encrypted JSON), is_active"],
            ["transactions", "Payment records", "id, order_id/customer_id (FKs), amount, status (enum), payment_method, transaction_ref"],
            ["bank_accounts", "Bank transfer accounts", "id, bank_name, account_name, iban, swift_code, show_at_checkout"],
            ["payment_links", "Collection links", "id, link_number (unique), order_id (FK), amount, status, expires_at"],
        ],
        col_widths=[110, 115, 255]
    ))
    story.append(sp(8))

    # Marketing tables
    story.append(Paragraph("<b>Marketing & Loyalty Tables</b>", S_H3))
    story.append(make_table(
        ["Table", "Purpose", "Key Fields"],
        [
            ["coupons", "Promo codes", "id, code (unique), discount_type/value, max_discount, free_shipping, usage/spending limits"],
            ["bundle_offers", "Buy X Get Y", "id, name, offer_type, trigger/reward config, validity, usage limits"],
            ["campaigns", "SMS/WhatsApp/Email", "id, name, channel, message, scheduled_at, status, sent_count, group_id (FK)"],
            ["affiliates", "Referral program", "id, name, unique_code, commission_rate, total_earnings, user_id (FK)"],
            ["loyalty_config", "Reward program config", "id, is_active, points_per_riyal, earning_channels (JSON), redemption_min, expiry_days"],
            ["loyalty_point_transactions", "Point ledger", "id, customer_id (FK), points (+/-), transaction_type, balance_after"],
        ],
        col_widths=[130, 100, 250]
    ))
    story.append(sp(8))

    # Settings note
    story.append(Paragraph("<b>Settings & Configuration</b>  —  25+ configuration tables including:", S_H3))
    settings_list = [
        "store_settings (master config)", "notification_templates (SMS/WhatsApp/Email)", "legal_pages (Privacy/Terms/Refund)",
        "checkout_configs", "gifting_configs", "invoice_configs", "order_settings", "product_settings",
        "shipping_constraints + conditions", "payment_constraints + conditions", "country_taxes",
        "menu_items (tree)", "custom_fields + values", "business_hours + holidays", "api_tokens",
        "export_jobs", "audit_logs", "store_domains", "notification_outbox"
    ]
    for i in range(0, len(settings_list), 3):
        chunk = settings_list[i:i+3]
        story.append(Paragraph("&bull; " + "  &bull; ".join(chunk), S_BODY_SM))
    story.append(PageBreak())

    # ════════════════════════════════════════════════
    # SECTION 3: FRONTEND & UI ANALYSIS
    # ════════════════════════════════════════════════
    story.append(SectionBadge(3, "FRONTEND & UI ANALYSIS", pw))
    story.append(sp(10))
    story.append(Paragraph("All pages were analyzed via live browser sessions. The application uses an <b>Arabic-first RTL layout</b> "
                           "with a professional dark sidebar, modern card-based design, and comprehensive navigation.", S_BODY))
    story.append(sp(8))

    ui_pages = [
        ["Login (/login)", "Centered card, username/password fields, dark navy login button", "JWT auth with session cookies, default: admin/admin123"],
        ["Dashboard (/dashboard)", "4 stat cards (Sales, Orders, Shipped, Cancelled), 2 charts (Growth trend, Payment methods), time filter", "Chart.js integration, greeting banner, global search bar, language switcher (AR/EN)"],
        ["Orders (/orders)", "Table: Order#, Customer, Date, Status badge, Payment, Items, Total. Filters: smart search, status, date range", "Excel export, create new order (+), sub-tabs (All/Drafts/Abandoned Carts)"],
        ["Products (/catalog/products)", "Table: Thumbnail, Name, Price, Stock, Status. Filters: search, category, type, stock level", "Add/Import/Export buttons, bulk actions (Delete/Activate/Archive)"],
        ["Customers (/customers)", "Tabs: All/Active/Blocked. Table: Name, Contact, Location, Channel, Loyalty Points", "Create customer, row actions (View/Edit/Delete), sub-pages for groups/reviews/questions"],
        ["Inventory (/inventory)", "Warehouse selector dropdown, inline stock editing in table cells", "Bulk save button, sub-pages: Movement Log, Warehouses, Audit, Transfers"],
        ["Analytics (/analytics/*)", "Live: real-time stats + chart. Sales: total orders/revenue/AOV + top products", "10 analytics sub-pages (sales, inventory, customers, payments, financial, marketing, etc.)"],
        ["Campaigns (/marketing/campaigns)", "SMS/WhatsApp balance cards with 'Charge' buttons, campaign table with channel filtering", "Create campaign flow, channel tabs (SMS/WhatsApp/Email), search & ordering"],
        ["Coupons (/marketing/coupons)", "Table: Code, Type, Value, Usage Count, Status, Validity Period", "Create/Edit/Delete, percentage and fixed discount types"],
        ["Loyalty (/loyalty)", "Master toggle, performance tabs (Stats/Rules/Content), summary cards (members, points earned/redeemed)", "Configurable: points per SAR, min redemption, expiry days"],
        ["Shipping (/services/logistics/*)", "Companies: CRUD + API integration + encrypted credentials + connection testing", "Zones, Methods, Rates, Drivers, Shipments, Settings — 7 sub-pages"],
        ["Payments (/services/payments/*)", "Gateway list: Moyasar, Mada, Visa/MC, COD — toggle active/inactive", "Settings, Transactions (with refund), Bank Accounts, Payment Links — 5 sub-pages"],
        ["Settings (/settings)", "Modular card grid: Account, Security, Languages, Checkout, Gifting, Invoices, Tax, Maintenance, etc.", "25+ configuration areas, comprehensive toggles and forms"],
        ["Store Identity (/store/identity)", "Color pickers (primary/secondary), logo/favicon upload zones", "Live mobile preview that updates in real-time as colors change"],
        ["Checkout Config (/settings/checkout)", "Address method (Manual/Auto/Google), Apple Pay toggle, auth methods (SMS/Email)", "Guest checkout, stacked discounts, B2B checkout configuration"],
    ]

    for page_data in ui_pages:
        story.append(Paragraph(f"<b>{page_data[0]}</b>", S_H3))
        story.append(Paragraph(f"<b>UI Elements:</b> {page_data[1]}", S_BODY_SM))
        story.append(Paragraph(f"<b>Features:</b> {page_data[2]}", S_BODY_SM))
        story.append(sp(3))

    story.append(sp(6))
    story.append(Paragraph("<b>Placeholder Pages (Coming Soon)</b>", S_H3))
    placeholders = [
        ["/channels/amazon", "Amazon Marketplace integration"],
        ["/channels/mobile-app", "Mobile app builder"],
        ["/financials/wallet", "Financial wallet"],
        ["/financials/billing", "Internal billing system"],
        ["/services/integrations/whatsapp", "WhatsApp Business API"],
        ["/services/integrations/financing", "BNPL / Financing integration"],
    ]
    story.append(make_table(["URL", "Planned Feature"], placeholders, col_widths=[200, 280]))
    story.append(PageBreak())

    # ════════════════════════════════════════════════
    # SECTION 4: SYSTEM PAGE INVENTORY
    # ════════════════════════════════════════════════
    story.append(SectionBadge(4, "SYSTEM PAGE INVENTORY", pw))
    story.append(sp(10))
    story.append(Paragraph("Complete inventory of all system pages with completion status and missing features.", S_BODY))
    story.append(sp(6))

    # Split into groups for readability
    page_groups = {
        "Core Administration": [
            ["Login", "User authentication", "95%", "Password recovery, OAuth"],
            ["Dashboard", "Analytics overview", "85%", "Real-time WebSockets"],
            ["POS", "Point of Sale", "65%", "Offline mode, receipt printing"],
        ],
        "Order Management": [
            ["Orders - List", "Order management", "90%", "Bulk status update"],
            ["Orders - Create", "Manual order creation", "85%", "Address autocomplete"],
            ["Orders - Details", "Single order view", "90%", "Timeline visualization"],
            ["Order Drafts", "Draft orders", "85%", "Bulk convert"],
            ["Abandoned Carts", "Cart recovery", "80%", "Full automation testing"],
        ],
        "Product Catalog": [
            ["Products - List", "Product catalog", "90%", "Bulk image upload"],
            ["Products - Editor", "Product CRUD", "90%", "Rich text improvements"],
            ["Categories", "Category tree", "85%", "Drag-and-drop reorder"],
            ["Product Options", "Global options", "85%", "Option value colors"],
            ["Custom Fields", "Field definitions", "85%", "Validation preview"],
            ["Product Reviews", "Review moderation", "85%", "Bulk approve/reject"],
        ],
        "Inventory": [
            ["Inventory Mgmt", "Multi-warehouse stock", "90%", "Barcode scanning"],
            ["Stock Movements", "Movement audit log", "85%", "Export to PDF"],
            ["Warehouses", "Warehouse CRUD", "85%", "Map integration"],
            ["Inventory Audit", "Stock taking", "80%", "Auto-reconciliation"],
            ["Transfer Requests", "Inter-warehouse", "80%", "Approval workflow"],
        ],
        "Customers": [
            ["Customers - List", "Customer CRM", "90%", "Advanced segmentation"],
            ["Customer Groups", "Segmentation", "80%", "Auto-segmentation rules"],
            ["Customer Q&A", "Questions system", "80%", "Auto-notify on answer"],
            ["Stock Notifications", "Back-in-stock", "75%", "Automated email send"],
        ],
        "Marketing & Loyalty": [
            ["Campaigns", "Campaign orchestration", "85%", "A/B testing"],
            ["Coupons", "Discount codes", "90%", "Per-coupon analytics"],
            ["Bundle Offers", "Promotional offers", "80%", "Bundle analytics"],
            ["Affiliates", "Referral program", "75%", "Payout management"],
            ["Loyalty Program", "Reward points", "85%", "Customer-facing portal"],
        ],
        "Logistics & Shipping": [
            ["Shipping Companies", "Carrier management", "90%", "Auto rate-fetching"],
            ["Shipping Zones", "Geographic zones", "85%", "Map visualization"],
            ["Shipping Methods", "Method configuration", "85%", "Dynamic pricing"],
            ["Shipping Rates", "Price matrix", "85%", "Bulk rate import"],
            ["Drivers", "Local delivery", "80%", "Driver mobile app"],
            ["Shipments", "Shipment tracking", "80%", "Real-time carrier sync"],
        ],
        "Payments": [
            ["Payment Gateways", "Gateway config", "85%", "Multi-currency support"],
            ["Payment Settings", "Business info", "85%", "KYC verification"],
            ["Transactions", "Payment log", "85%", "Export, advanced filters"],
            ["Bank Accounts", "Bank transfer", "85%", "Bank logo auto-detect"],
            ["Payment Links", "Collection links", "80%", "Short URL generation"],
        ],
        "Analytics": [
            ["Live Analytics", "Real-time monitoring", "75%", "WebSocket updates"],
            ["Sales Reports", "Sales metrics", "75%", "Date range comparison"],
            ["Other Reports", "Various analytics", "60%", "Deep drill-down"],
        ],
        "Store & CMS": [
            ["Store Identity", "Brand config", "90%", "Theme generation"],
            ["Store Themes", "Theme marketplace", "70%", "Template builder"],
            ["Landing Pages", "Promo builder", "75%", "Visual drag-and-drop"],
            ["Static Pages", "CMS content", "85%", "Version history"],
            ["FAQs", "FAQ management", "85%", "Customer search"],
            ["Menu Builder", "Navigation", "85%", "Drag-and-drop sorting"],
            ["SEO Settings", "Meta tags", "80%", "Sitemap generation"],
        ],
        "Settings & Config": [
            ["Checkout Config", "Checkout customization", "85%", "Visual preview"],
            ["Invoice Config", "Invoice options", "85%", "—"],
            ["Tax Settings", "VAT config", "85%", "Multi-country auto-rate"],
            ["Maintenance Mode", "Store closure", "90%", "—"],
            ["Work Groups", "Permission groups", "80%", "Granular permissions"],
            ["API Tokens", "API access", "80%", "Scope picker UI"],
            ["Data Export", "Async exports", "80%", "Scheduled exports"],
        ],
        "External Integrations": [
            ["Storefront", "Customer shop", "65%", "Cart, account, full UX"],
            ["ZATCA", "Saudi e-invoicing", "60%", "Full compliance testing"],
            ["Amazon Channel", "Marketplace", "5%", "Everything (placeholder)"],
            ["Mobile App", "Store app", "5%", "Everything (placeholder)"],
            ["WhatsApp", "WhatsApp Business", "5%", "Everything (placeholder)"],
            ["Financing", "BNPL integration", "5%", "Everything (placeholder)"],
        ],
    }

    for group_name, pages in page_groups.items():
        story.append(Paragraph(f"<b>{group_name}</b>", S_H3))
        story.append(make_table(
            ["Page", "Purpose", "Done", "Missing Features"],
            pages,
            col_widths=[110, 130, 40, 200]
        ))
        story.append(sp(6))

    story.append(PageBreak())

    # ════════════════════════════════════════════════
    # SECTION 5: SYSTEM COMPLETION REPORT
    # ════════════════════════════════════════════════
    story.append(SectionBadge(5, "SYSTEM COMPLETION REPORT", pw))
    story.append(sp(10))

    # Architecture Evaluation
    story.append(Paragraph("<b>Architecture Evaluation</b>", S_H2))
    arch_data = [
        ["Framework", "★★★★☆", "FastAPI 2.0 with async/await — modern and performant"],
        ["Modularity", "★★★★☆", "16 well-separated modules with consistent patterns"],
        ["Database", "★★★★☆", "SQLAlchemy 2.0, async sessions, Alembic migrations"],
        ["Security", "★★★★☆", "CSRF, security headers, AES encryption, rate limiting, correlation IDs"],
        ["Error Handling", "★★★★☆", "Global exception handlers, structured logging"],
        ["Middleware", "★★★★☆", "CORS, CSRF, Sessions, Maintenance, Security headers, Currency"],
    ]
    story.append(make_table(["Aspect", "Rating", "Details"], arch_data, col_widths=[90, 55, 335]))
    story.append(sp(10))

    # Code Quality
    story.append(Paragraph("<b>Code Quality Overview</b>", S_H2))
    quality_data = [
        ["Consistency", "High", "Models, routes, templates follow clear conventions"],
        ["Separation of Concerns", "Good", "Models, services, routes, schemas clearly separated"],
        ["Error Handling", "Decent", "try/except in critical paths, global handlers"],
        ["Code Comments", "Good", "Docstrings on models and key functions"],
        ["Test Coverage", "Low", "Test files exist but minimal coverage"],
        ["Type Safety", "Good", "SQLAlchemy 2.0 Mapped types, Pydantic schemas"],
    ]
    story.append(make_table(["Metric", "Level", "Assessment"], quality_data, col_widths=[120, 55, 305]))
    story.append(sp(10))

    # Known Issues
    story.append(Paragraph("<b>⚠ Known Issues Identified</b>", S_H2))
    issues = [
        "Duplicate 'longitude' column mapping in ShippingAddress model (sales/models.py)",
        "Duplicate 'is_active' in FAQ model (store/models.py)",
        "Import inside function body in payments/models.py (from sqlalchemy import DateTime)",
        "Some route files are very large (logistics: 2,106 lines, settings: 1,571 lines)",
        "Test coverage is minimal — test files exist but lack comprehensive tests",
    ]
    for issue in issues:
        story.append(bullet(f"<font color='{DANGER.hexval()}'>{issue}</font>"))
    story.append(sp(10))

    # Integration readiness
    story.append(Paragraph("<b>Integration Readiness</b>", S_H2))
    integrations = [
        ["Moyasar Payments", "⚡ Ready", "Sandbox tested, webhook support, refund capability"],
        ["Stripe Payments", "⚡ Ready", "Webhook + refund support"],
        ["Aramex Shipping", "🔧 Partial", "Provider code exists, needs live testing"],
        ["SMSA Shipping", "🔧 Partial", "Provider code exists"],
        ["ZATCA E-Invoicing", "🔧 Partial", "Config model ready, needs API testing"],
        ["Twilio / Unifonic SMS", "🔧 Partial", "Provider code exists"],
        ["Amazon Channel", "❌ Planned", "Placeholder only"],
        ["WhatsApp Business", "❌ Planned", "Placeholder only"],
    ]
    story.append(make_table(["Integration", "Status", "Notes"], integrations, col_widths=[120, 70, 290]))
    story.append(sp(10))

    # FINAL: Overall Completion Table
    story.append(Paragraph("<b>Overall System Completion</b>", S_H2))
    completion = [
        ["Authentication & Auth", "90%", "2FA, lockout, work groups"],
        ["Product Catalog", "90%", "Variants, options, reviews, custom fields"],
        ["Inventory Management", "85%", "Multi-warehouse, transfers, audit"],
        ["Order Management", "88%", "Full lifecycle, drafts, cart recovery"],
        ["Customer Management", "85%", "Groups, addresses, wishlist"],
        ["Logistics & Shipping", "82%", "Companies, zones, methods, drivers, tracking"],
        ["Payment Processing", "80%", "Gateways, webhooks, refunds, links"],
        ["Marketing & Promotions", "80%", "Coupons, bundles, campaigns, affiliates"],
        ["Loyalty Program", "80%", "Points, rules, transactions"],
        ["Analytics & Reports", "65%", "Basic charts, needs deep drill-down"],
        ["Store / CMS", "75%", "Pages, FAQs, menus, landing pages"],
        ["Storefront (Customer)", "65%", "Browse, cart, checkout flow"],
        ["Settings & Config", "85%", "25+ config areas"],
        ["Invoicing (PDF)", "80%", "QR codes, bilingual, ReportLab"],
        ["ZATCA E-Invoicing", "60%", "Config ready, API integration WIP"],
        ["POS (Point of Sale)", "55%", "UI exists, needs hardware integration"],
        ["External Integrations", "30%", "Amazon, WhatsApp, Mobile — planned only"],
    ]
    story.append(make_table(["Component", "Complete", "Notes"], completion, col_widths=[140, 55, 285]))
    story.append(sp(12))

    # Grand total box
    total_box = Table(
        [[Paragraph("<font size='20' color='#FFFFFF'><b>~78%</b></font>", make_style("tot", size=20, color=white, bold=True, align=TA_CENTER)),
          Paragraph("<font size='12' color='#FFFFFF'><b>OVERALL SYSTEM COMPLETION</b></font><br/>"
                    "<font size='9' color='#94A3B8'>Core platform functional — needs polish, testing, and external integrations</font>",
                    make_style("totd", size=12, color=white, align=TA_CENTER))]],
        colWidths=[100, 380]
    )
    total_box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 15),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 15),
        ("ROUNDEDCORNERS", [8, 8, 8, 8]),
    ]))
    story.append(total_box)
    story.append(sp(16))

    # Conclusion
    story.append(Paragraph("<b>Conclusion</b>", S_H2))
    story.append(Paragraph(
        "The Enterprise Store Platform is a <b>comprehensive, well-architected e-commerce admin system</b> built for the Saudi/GCC market. "
        "The core modules (catalog, orders, inventory, customers, logistics, payments) are production-ready at ~85% completion. "
        "The system demonstrates <b>strong security practices</b> (encryption, CSRF, HMAC webhooks), <b>mature database design</b> (70+ tables), "
        "and a <b>professional Arabic-first RTL UI</b>.", S_BODY
    ))
    story.append(sp(4))
    story.append(Paragraph("<b>Priority areas for completion:</b>", S_BODY))
    priorities = [
        "Test coverage expansion across all modules",
        "Analytics deep-drill functionality and date comparisons",
        "External integration finalization (Amazon, WhatsApp, ZATCA)",
        "Storefront customer experience polish and mobile responsiveness",
    ]
    for i, p in enumerate(priorities, 1):
        story.append(Paragraph(f"<b>{i}.</b> {p}", S_BODY))

    # Build
    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    print(f"\n✅ PDF Report generated successfully: {OUTPUT_PATH}")
    print(f"   File size: {os.path.getsize(OUTPUT_PATH) / 1024:.1f} KB")

if __name__ == "__main__":
    build()
