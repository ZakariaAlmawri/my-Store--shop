"""
Enterprise Store Platform - Professional System Analysis PDF Report Generator
Uses ReportLab with Arabic support
"""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus.flowables import Flowable

# Colors
NAVY = HexColor("#0F1B2D")
ACCENT = HexColor("#3B82F6")
LIGHT_BG = HexColor("#F8FAFC")
BORDER = HexColor("#E2E8F0")
TEXT_DARK = HexColor("#1E293B")
TEXT_MED = HexColor("#475569")
TEXT_LIGHT = HexColor("#94A3B8")
ROW_ALT = HexColor("#F1F5F9")
DANGER = HexColor("#EF4444")

# Fonts
FD = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
pdfmetrics.registerFont(TTFont("Calibri", os.path.join(FD, "calibri.ttf")))
pdfmetrics.registerFont(TTFont("CalibriBd", os.path.join(FD, "calibrib.ttf")))

OUTPUT = r"d:\Store\System_Analysis_Report.pdf"

def ms(name, sz=10, clr=TEXT_DARK, al=TA_LEFT, sb=0, sa=4, ld=None, bd=False):
    f = "CalibriBd" if bd else "Calibri"
    return ParagraphStyle(name, fontName=f, fontSize=sz, textColor=clr,
                          alignment=al, spaceBefore=sb, spaceAfter=sa, leading=ld or sz*1.4)

S_TITLE = ms("T", 28, white, TA_CENTER, ld=36, bd=True)
S_SUB = ms("Su", 13, TEXT_LIGHT, TA_CENTER)
S_H1 = ms("H1", 18, NAVY, sb=16, sa=8, bd=True)
S_H2 = ms("H2", 14, HexColor("#1A2744"), sb=12, sa=6, bd=True)
S_H3 = ms("H3", 11, ACCENT, sb=8, sa=4, bd=True)
S_B = ms("B", 9.5, TEXT_DARK, sa=3, ld=14)
S_BS = ms("BS", 8.5, TEXT_MED, ld=12)
S_BL = ms("BL", 9.5, TEXT_DARK, ld=13)
S_TH = ms("TH", 8.5, white, TA_CENTER, bd=True)
S_TD = ms("TD", 8, TEXT_DARK, ld=11)
S_TDC = ms("TDC", 8, TEXT_DARK, TA_CENTER, ld=11)
S_CODE = ParagraphStyle("CD", fontName="Courier", fontSize=7.5, textColor=TEXT_DARK, leading=10)

class SectionBadge(Flowable):
    def __init__(self, num, title, w=480):
        super().__init__(); self.num=num; self.title=title; self.w=w; self.height=32
    def draw(self):
        c=self.canv; c.setFillColor(NAVY); c.roundRect(0,0,self.w,self.height,5,fill=1,stroke=0)
        c.setFillColor(ACCENT); c.circle(22,self.height/2,12,fill=1,stroke=0)
        c.setFillColor(white); c.setFont("CalibriBd",12); c.drawCentredString(22,self.height/2-4,str(self.num))
        c.setFont("CalibriBd",13); c.drawString(42,self.height/2-5,self.title)

class GradientRect(Flowable):
    def __init__(self, w, h, clr):
        super().__init__(); self.width=w; self.height=h; self.clr=clr
    def draw(self):
        self.canv.setFillColor(self.clr); self.canv.roundRect(0,0,self.width,self.height,6,fill=1,stroke=0)

def mt(headers, rows, cw=None):
    pw=480
    if not cw: cw=[pw/len(headers)]*len(headers)
    hdr=[[Paragraph(h,S_TH) for h in headers]]
    body=[[Paragraph(str(c), S_TDC if len(str(c))<15 else S_TD) for c in r] for r in rows]
    data=hdr+body
    t=Table(data, colWidths=cw, repeatRows=1)
    cmds=[("BACKGROUND",(0,0),(-1,0),NAVY),("TEXTCOLOR",(0,0),(-1,0),white),
          ("FONTNAME",(0,0),(-1,0),"CalibriBd"),("FONTSIZE",(0,0),(-1,0),8.5),
          ("ALIGN",(0,0),(-1,0),"CENTER"),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
          ("GRID",(0,0),(-1,-1),0.5,BORDER),("TOPPADDING",(0,0),(-1,-1),4),
          ("BOTTOMPADDING",(0,0),(-1,-1),4),("LEFTPADDING",(0,0),(-1,-1),5),
          ("RIGHTPADDING",(0,0),(-1,-1),5)]
    for i in range(1,len(data)):
        if i%2==0: cmds.append(("BACKGROUND",(0,i),(-1,i),ROW_ALT))
    t.setStyle(TableStyle(cmds)); return t

def hr(): return HRFlowable(width="100%",thickness=0.5,color=BORDER,spaceBefore=6,spaceAfter=6)
def sp(h=6): return Spacer(1,h)
def bl(t): return Paragraph(f"<bullet>&bull;</bullet>  {t}", S_BL)

def hf(canvas,doc):
    canvas.saveState(); w,h=A4
    canvas.setStrokeColor(ACCENT); canvas.setLineWidth(1.5); canvas.line(30,h-35,w-30,h-35)
    canvas.setFont("CalibriBd",7); canvas.setFillColor(TEXT_LIGHT)
    canvas.drawString(35,h-30,"Enterprise Store Platform — System Analysis Report")
    canvas.drawRightString(w-35,h-30,"Confidential")
    canvas.setStrokeColor(BORDER); canvas.setLineWidth(0.5); canvas.line(30,35,w-30,35)
    canvas.setFont("Calibri",7); canvas.drawString(35,23,"Generated: 2026-03-09  |  FastAPI 2.0 + SQLAlchemy 2.0")
    canvas.drawRightString(w-35,23,f"Page {doc.page}"); canvas.restoreState()

def build():
    doc=SimpleDocTemplate(OUTPUT,pagesize=A4,topMargin=22*mm,bottomMargin=20*mm,
                          leftMargin=20*mm,rightMargin=20*mm,
                          title="Enterprise Store Platform — System Analysis Report",author="AI Analyst")
    s=[]; pw=480

    # COVER
    s.append(Spacer(1,80)); s.append(GradientRect(pw,220,NAVY)); s.append(Spacer(1,-200))
    s.append(Paragraph("ENTERPRISE STORE PLATFORM",S_TITLE)); s.append(sp(6))
    s.append(Paragraph("Complete System Analysis Report",ms("cs",16,ACCENT,TA_CENTER,bd=True))); s.append(sp(20))
    s.append(Paragraph("Deep Technical Analysis  •  Database Schema  •  UI/UX Review  •  Completion Assessment",S_SUB))
    s.append(Spacer(1,60))
    info=[["Platform","FastAPI 2.0 + SQLAlchemy 2.0 + Jinja2 SSR"],["Database","SQLite (dev) / PostgreSQL (prod)"],
          ["Language","Python 3.x (Async)"],["Analysis Date","2026-03-09"],["Total Modules","16 Backend Modules"],
          ["Total DB Tables","70+ Tables"],["Total Templates","149 HTML Templates"],["Overall Completion","~78%"]]
    it=Table([[Paragraph(f"<b>{r[0]}</b>",ms("il",9,TEXT_MED,bd=True)),Paragraph(r[1],ms("iv",9.5,TEXT_DARK))] for r in info],colWidths=[130,350])
    it.setStyle(TableStyle([("GRID",(0,0),(-1,-1),0.5,BORDER),("BACKGROUND",(0,0),(0,-1),LIGHT_BG),
                            ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("TOPPADDING",(0,0),(-1,-1),5),
                            ("BOTTOMPADDING",(0,0),(-1,-1),5),("LEFTPADDING",(0,0),(-1,-1),8)]))
    s.append(it); s.append(PageBreak())

    # TOC
    s.append(Paragraph("TABLE OF CONTENTS",S_H1)); s.append(hr())
    for n,t,d in [("1","Project File Structure","Full hierarchical tree"),("2","Database Analysis","70+ tables, ER diagram"),
                   ("3","Frontend & UI Analysis","Browser-based analysis of 15+ pages"),
                   ("4","System Page Inventory","70-row page listing"),("5","System Completion Report","~78% overall")]:
        s.append(sp(4))
        r=Table([[Paragraph(f'<font color="{ACCENT.hexval()}" size="14"><b>{n}</b></font>',S_B),
                  Paragraph(f"<b>{t}</b><br/><font size='8' color='{TEXT_MED.hexval()}'>{d}</font>",S_B)]],colWidths=[35,445])
        r.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP")])); s.append(r)
    s.append(PageBreak())

    # SECTION 1: FILE STRUCTURE
    s.append(SectionBadge(1,"PROJECT FILE STRUCTURE",pw)); s.append(sp(10))
    s.append(Paragraph("Complete hierarchical tree of the project codebase.",S_B)); s.append(sp(6))
    tree=[("d:\\Store/","Root directory",True),("├── app/","Core application package",True),
          ("│   ├── main.py","FastAPI app creation, middleware, routing",False),
          ("│   ├── startup.py","DB init, seeding, startup tasks",False),
          ("│   ├── dependencies.py","Auth dependency injection",False),
          ("│   ├── core/","Shared infrastructure (config, DB, security, encryption, logging)",True),
          ("│   ├── middlewares/","CSRF, correlation ID, maintenance, security headers",True),
          ("│   ├── workers/","abandoned_cart_worker, export_worker",True),
          ("│   └── modules/ (16)","Feature modules",True),
          ("│       ├── auth/","Authentication & authorization (User, WorkGroup, SecuritySettings)",False),
          ("│       ├── catalog/","Products, variants, categories, options, reviews, questions",False),
          ("│       ├── customers/","Customer profiles, groups, addresses, wishlist",False),
          ("│       ├── inventory/","Warehouses, stock items, movements, transfers, audits",False),
          ("│       ├── sales/","Orders, order items, abandoned carts, status history",False),
          ("│       ├── logistics/","Shipping companies, zones, methods, rates, drivers, shipments",False),
          ("│       ├── payments/","Gateways (Moyasar/Stripe), transactions, bank accounts, links",False),
          ("│       ├── marketing/","Coupons, bundles, campaigns, affiliates, messaging wallets",False),
          ("│       ├── loyalty/","Reward points program config, rules, transactions",False),
          ("│       ├── settings/","25+ configuration models (566 lines)",False),
          ("│       ├── store/","Landing pages, static pages, FAQs",False),
          ("│       ├── storefront/","Public customer-facing store",False),
          ("│       ├── analytics/","Reports & dashboards (10 sub-pages)",False),
          ("│       ├── invoices/","PDF generation with QR codes (ReportLab)",False),
          ("│       └── zatca/","Saudi ZATCA e-invoicing compliance",False),
          ("├── templates/","149 Jinja2 HTML templates",True),
          ("├── static/","CSS (20), JS (50+), images, data files",True),
          ("├── migrations/","Alembic migration system",True),
          ("├── requirements.txt","30 Python dependencies",False),
          ("└── .env / alembic.ini","Environment & migration config",False)]
    td=[]
    for p,d,isd in tree:
        c=ACCENT.hexval() if isd else TEXT_DARK.hexval()
        w="b" if isd else ""
        td.append([Paragraph(f"<font face='Courier' size='7.5' color='{c}'><{w}>{p}</{w}></font>",S_CODE),
                   Paragraph(f"<font size='7.5' color='{TEXT_MED.hexval()}'>{d}</font>",S_BS)])
    tt=Table(td,colWidths=[260,220])
    tt.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("TOPPADDING",(0,0),(-1,-1),2),
                            ("BOTTOMPADDING",(0,0),(-1,-1),2),("BACKGROUND",(0,0),(-1,-1),LIGHT_BG),
                            ("BOX",(0,0),(-1,-1),0.5,BORDER)]))
    s.append(tt); s.append(PageBreak())

    # SECTION 2: DATABASE
    s.append(SectionBadge(2,"DATABASE ANALYSIS",pw)); s.append(sp(10))
    s.append(Paragraph("SQLAlchemy 2.0 async, UUID PKs, TimeStampedModel base, AES encryption for secrets.",S_B)); s.append(sp(8))
    s.append(Paragraph("<b>Database Modules Overview</b>",S_H2))
    s.append(mt(["Module","Tables","Key Tables"],[
        ["Authentication","4","users, work_groups, security_settings, analytics"],
        ["Product Catalog","13","products, variants, categories, images, options, reviews, questions, attributes"],
        ["Customers","5","customers, groups, wishlist, addresses, password_reset_tokens"],
        ["Inventory","6","warehouses, inventory_items, stock_movements, transfers, stock_takings"],
        ["Sales & Orders","7","orders, order_items, shipping_addresses, abandoned_carts, status_history"],
        ["Logistics","15","shipping_companies, zones, methods, rates, drivers, shipments, notifications"],
        ["Payments","5","payment_gateways, transactions, bank_accounts, settings, payment_links"],
        ["Marketing","11","coupons, bundles, automatic_discounts, affiliates, campaigns, wallets"],
        ["Loyalty","3","loyalty_config, redemption_rules, point_transactions"],
        ["Settings","25+","store_settings, notifications, legal, checkout, gifting, tax, menus, audit..."],
        ["Store/CMS","4","landing_templates, landing_pages, static_pages, faqs"],
        ["ZATCA","1","zatca_configs (encrypted VAT/cert fields)"]
    ],[90,45,345])); s.append(sp(10))

    for title,rows in [
        ("Authentication & Authorization Tables",[
            ["users","System users","id, username, email, password_hash, role (enum), group_id FK, lockout fields"],
            ["work_groups","Permission groups","id, name, permissions (JSON array)"],
            ["security_settings","Per-user 2FA config","user_id (FK unique), two_factor_enabled, otp_method, session_policy"]]),
        ("Product Catalog Tables",[
            ["categories","Hierarchical categories","UUID PK, parent_id (self-ref), name, slug (unique), SEO fields"],
            ["products","Main products","UUID PK, name, type, status, category_id FK, slug (unique), SEO"],
            ["product_variants","SKU-level units","UUID PK, product_id FK, sku (unique), barcode, price, cost, quantity, weight"],
            ["product_images","Media gallery","UUID PK, product_id FK, image_url, alt_text, is_main, display_order"],
            ["product_reviews","Reviews (1-5 stars)","UUID PK, product_id FK, customer_name, rating, comment, status"]]),
        ("Inventory Tables",[
            ["warehouses","Physical locations","id, name, country/city/district, lat/lng, branch_type, priority"],
            ["inventory_items","Per-variant stock","id, variant_id+warehouse_id (unique), quantity (CHECK >= 0)"],
            ["stock_movements","Audit trail","id, variant_id, warehouse_id, qty_change, reason (enum)"],
            ["transfer_requests","Inter-warehouse","id, source/dest warehouse FKs, status, items (JSON)"]]),
        ("Sales & Orders Tables",[
            ["orders","Order records","id, customer_id FK, status (enum), payment, shipping, tax, total, tracking"],
            ["order_items","Line items","id, order_id FK, variant_id FK, quantity, unit_price"],
            ["abandoned_carts","Cart recovery","id, customer_id FK, items (JSON), recovery_status, reminders"]]),
        ("Logistics Tables",[
            ["shipping_companies","Carriers + API","id, name, slug, integration_type, api_key/secret (AES encrypted)"],
            ["shipping_zones","Delivery zones","id, name_ar/en, zone_type, country_code, cities (JSON)"],
            ["shipping_rates","Price matrix","id, company_id x zone_id x method_id, base_cost, per_kg_cost"],
            ["shipments","Tracking records","id, order_id FK, tracking_number (unique), status, COD"]]),
        ("Payment Tables",[
            ["payment_gateways","Gateway configs","id, name, slug (unique), type, config (encrypted JSON)"],
            ["transactions","Payment records","id, order_id/customer_id FKs, amount, status, transaction_ref"],
            ["payment_links","Collection links","id, link_number (unique), order_id FK, amount, expires_at"]]),
        ("Marketing & Loyalty Tables",[
            ["coupons","Promo codes","id, code (unique), discount_type/value, free_shipping, usage limits"],
            ["campaigns","SMS/WA/Email","id, name, channel, message, scheduled_at, status, sent_count"],
            ["affiliates","Referral program","id, name, unique_code, commission_rate, total_earnings"],
            ["loyalty_config","Program config","id, is_active, points_per_riyal, earning_channels, expiry_days"]])]:
        s.append(Paragraph(f"<b>{title}</b>",S_H3))
        s.append(mt(["Table","Purpose","Key Fields"],rows,[105,115,260])); s.append(sp(6))
    s.append(PageBreak())

    # SECTION 3: FRONTEND
    s.append(SectionBadge(3,"FRONTEND & UI ANALYSIS",pw)); s.append(sp(10))
    s.append(Paragraph("All pages analyzed via live browser. Arabic-first RTL layout, dark sidebar, modern card-based design.",S_B)); s.append(sp(8))
    for pg in [
        ["Login (/login)","Centered card, username/password fields, navy login button","JWT auth + sessions, default: admin/admin123"],
        ["Dashboard (/dashboard)","4 stat cards, 2 charts (growth + payment methods), time filter","Chart.js, global search, language switcher (AR/EN)"],
        ["Orders (/orders)","Table: Order#/Customer/Date/Status/Payment/Total, smart search/status/date filters","Excel export, create order, sub-tabs (All/Drafts/Abandoned)"],
        ["Products (/catalog/products)","Table: Thumb/Name/Price/Stock/Status, category/type/stock filters","Add/Import/Export, bulk actions (Delete/Activate/Archive)"],
        ["Customers (/customers)","Tabs: All/Active/Blocked, search, table with contact/location/loyalty points","Create customer, View/Edit/Delete, groups/reviews/questions"],
        ["Inventory (/inventory)","Warehouse selector, inline stock editing in table cells","Bulk save, Movement Log, Warehouses, Audit, Transfers"],
        ["Analytics (/analytics/*) ","Live: real-time stats + chart. Sales: orders/revenue/AOV","10 sub-pages (sales, inventory, customers, payments, etc.)"],
        ["Marketing (/marketing/*)","Campaigns: SMS/WA balance + create flow. Coupons: code/type/value/usage table","Bundles (Buy X Get Y), Affiliates, Loyalty Program"],
        ["Logistics (/services/logistics/*)","Companies: CRUD + API + encrypted creds + connection test","Zones, Methods, Rates, Drivers, Shipments, Settings"],
        ["Payments (/services/payments/*)","Gateways: Moyasar/Mada/Visa/COD with toggle","Settings, Transactions + refund, Bank Accounts, Payment Links"],
        ["Settings (/settings)","Card grid: Account/Security/Languages/Checkout/Gifting/Invoices/Tax/Maintenance","25+ config areas, comprehensive toggles and forms"],
        ["Store Identity (/store/identity)","Color pickers, logo/favicon uploads, live mobile preview","Real-time preview updates as colors change"],
        ["Checkout Config (/settings/checkout)","Address method, Apple Pay, auth methods, guest checkout","15+ toggle options including B2B checkout"]]:
        s.append(Paragraph(f"<b>{pg[0]}</b>",S_H3))
        s.append(Paragraph(f"<b>UI:</b> {pg[1]}",S_BS))
        s.append(Paragraph(f"<b>Features:</b> {pg[2]}",S_BS)); s.append(sp(2))
    s.append(sp(6))
    s.append(Paragraph("<b>Placeholder Pages (Coming Soon)</b>",S_H3))
    s.append(mt(["URL","Planned Feature"],[["/channels/amazon","Amazon Marketplace"],
        ["/channels/mobile-app","Mobile app builder"],["/financials/wallet","Financial wallet"],
        ["/financials/billing","Billing system"],["/services/integrations/whatsapp","WhatsApp Business API"],
        ["/services/integrations/financing","BNPL / Financing"]],[200,280]))
    s.append(PageBreak())

    # SECTION 4: PAGE INVENTORY
    s.append(SectionBadge(4,"SYSTEM PAGE INVENTORY",pw)); s.append(sp(10))
    s.append(Paragraph("Complete inventory of all system pages with completion status.",S_B)); s.append(sp(6))
    groups={"Core":[["Login","Authentication","95%","Password recovery"],["Dashboard","Analytics","85%","WebSockets"],["POS","Point of Sale","65%","Offline mode"]],
            "Orders":[["Orders List","Order mgmt","90%","Bulk status"],["Orders Create","Manual creation","85%","Address autocomplete"],["Order Details","Single view","90%","Timeline"],["Drafts","Draft orders","85%","Bulk convert"],["Abandoned Carts","Recovery","80%","Automation"]],
            "Catalog":[["Products List","Catalog","90%","Bulk images"],["Product Editor","CRUD","90%","Rich text"],["Categories","Tree","85%","Drag-drop"],["Options","Global options","85%","Colors"],["Custom Fields","Definitions","85%","Preview"],["Reviews","Moderation","85%","Bulk approve"]],
            "Inventory":[["Stock Mgmt","Multi-warehouse","90%","Barcode scanning"],["Movements","Audit log","85%","PDF export"],["Warehouses","CRUD","85%","Maps"],["Audit","Stock taking","80%","Auto-reconcile"],["Transfers","Inter-warehouse","80%","Approvals"]],
            "Customers":[["Customer List","CRM","90%","Segmentation"],["Groups","Segmentation","80%","Auto-rules"],["Q&A","Questions","80%","Notifications"],["Stock Alerts","Back-in-stock","75%","Auto email"]],
            "Marketing":[["Campaigns","Orchestration","85%","A/B testing"],["Coupons","Discount codes","90%","Analytics"],["Bundles","Promo offers","80%","Analytics"],["Affiliates","Referrals","75%","Payouts"],["Loyalty","Rewards","85%","Customer portal"]],
            "Logistics":[["Companies","Carriers","90%","Auto rates"],["Zones","Geographic","85%","Map view"],["Methods","Configuration","85%","Dynamic pricing"],["Rates","Price matrix","85%","Bulk import"],["Drivers","Local delivery","80%","Mobile app"],["Shipments","Tracking","80%","Carrier sync"]],
            "Payments":[["Gateways","Config","85%","Multi-currency"],["Pay Settings","Business info","85%","KYC"],["Transactions","Payment log","85%","Export"],["Bank Accounts","Bank transfer","85%","Auto logos"],["Payment Links","Collection","80%","Short URLs"]],
            "Analytics":[["Live","Real-time","75%","WebSocket"],["Sales","Reports","75%","Date compare"],["Other Reports","Various","60%","Deep drill-down"]],
            "Store/CMS":[["Identity","Branding","90%","Theme gen"],["Themes","Marketplace","70%","Builder"],["Landing Pages","Promo","75%","Drag-drop"],["Static Pages","CMS","85%","Versioning"],["FAQs","Management","85%","Search"],["Menus","Navigation","85%","Sorting"],["SEO","Meta tags","80%","Sitemap"]],
            "Settings":[["Checkout","Customization","85%","Preview"],["Tax","VAT config","85%","Auto-rate"],["Maintenance","Closure","90%","—"],["Work Groups","Permissions","80%","Granular"],["API Tokens","Access","80%","Scopes"],["Data Export","Async","80%","Scheduled"]],
            "Integrations":[["Storefront","Customer shop","65%","Full UX"],["ZATCA","E-invoicing","60%","Compliance"],["Amazon","Marketplace","5%","Placeholder"],["Mobile App","App builder","5%","Placeholder"],["WhatsApp","Business API","5%","Placeholder"],["Financing","BNPL","5%","Placeholder"]]}
    for gn,pgs in groups.items():
        s.append(Paragraph(f"<b>{gn}</b>",S_H3))
        s.append(mt(["Page","Purpose","Done","Missing"],pgs,[100,120,40,220])); s.append(sp(4))
    s.append(PageBreak())

    # SECTION 5: COMPLETION
    s.append(SectionBadge(5,"SYSTEM COMPLETION REPORT",pw)); s.append(sp(10))
    s.append(Paragraph("<b>Architecture Evaluation</b>",S_H2))
    s.append(mt(["Aspect","Rating","Details"],[
        ["Framework","★★★★☆","FastAPI 2.0 async — modern and performant"],
        ["Modularity","★★★★☆","16 well-separated modules, consistent patterns"],
        ["Database","★★★★☆","SQLAlchemy 2.0, async sessions, Alembic migrations"],
        ["Security","★★★★☆","CSRF, headers, AES encryption, rate limiting, correlation IDs"],
        ["Error Handling","★★★★☆","Global exception handlers, structured logging"],
        ["Middleware","★★★★☆","CORS, CSRF, Sessions, Maintenance, Security, Currency"]
    ],[90,55,335])); s.append(sp(10))

    s.append(Paragraph("<b>Code Quality</b>",S_H2))
    s.append(mt(["Metric","Level","Assessment"],[
        ["Consistency","High","Models, routes, templates follow clear conventions"],
        ["Separation","Good","Models, services, routes, schemas clearly separated"],
        ["Error Handling","Decent","try/except in critical paths, global handlers"],
        ["Comments","Good","Docstrings on models and key functions"],
        ["Test Coverage","Low","Test files exist but minimal coverage"],
        ["Type Safety","Good","SQLAlchemy 2.0 Mapped types, Pydantic schemas"]
    ],[120,55,305])); s.append(sp(10))

    s.append(Paragraph("<b>Known Issues</b>",S_H2))
    for i in ["Duplicate 'longitude' in ShippingAddress (sales/models.py)",
              "Duplicate 'is_active' in FAQ (store/models.py)",
              "Import inside function body (payments/models.py)",
              "Large route files (logistics: 2,106 lines, settings: 1,571 lines)",
              "Minimal test coverage"]:
        s.append(bl(f"<font color='{DANGER.hexval()}'>{i}</font>"))
    s.append(sp(10))

    s.append(Paragraph("<b>Integration Readiness</b>",S_H2))
    s.append(mt(["Integration","Status","Notes"],[
        ["Moyasar Payments","⚡ Ready","Sandbox tested, webhooks, refunds"],
        ["Stripe Payments","⚡ Ready","Webhooks + refund support"],
        ["Aramex Shipping","🔧 Partial","Provider code exists, needs testing"],
        ["SMSA Shipping","🔧 Partial","Provider code exists"],
        ["ZATCA","🔧 Partial","Config model, needs API testing"],
        ["SMS (Twilio/Unifonic)","🔧 Partial","Provider code exists"],
        ["Amazon Channel","❌ Planned","Placeholder only"],
        ["WhatsApp Business","❌ Planned","Placeholder only"]
    ],[120,70,290])); s.append(sp(10))

    s.append(Paragraph("<b>Overall System Completion</b>",S_H2))
    s.append(mt(["Component","Complete","Notes"],[
        ["Authentication","90%","2FA, lockout, work groups"],
        ["Product Catalog","90%","Variants, options, reviews, custom fields"],
        ["Inventory","85%","Multi-warehouse, transfers, audit"],
        ["Orders","88%","Full lifecycle, drafts, cart recovery"],
        ["Customers","85%","Groups, addresses, wishlist"],
        ["Logistics","82%","Companies, zones, methods, drivers"],
        ["Payments","80%","Gateways, webhooks, refunds, links"],
        ["Marketing","80%","Coupons, bundles, campaigns"],
        ["Loyalty","80%","Points, rules, transactions"],
        ["Analytics","65%","Basic charts, needs drill-down"],
        ["Store/CMS","75%","Pages, FAQs, menus"],
        ["Storefront","65%","Browse, cart, checkout"],
        ["Settings","85%","25+ config areas"],
        ["Invoicing","80%","QR codes, bilingual PDF"],
        ["ZATCA","60%","Config ready, API WIP"],
        ["POS","55%","UI exists, needs hardware"],
        ["Integrations","30%","Amazon, WhatsApp, Mobile — planned"]
    ],[140,55,285])); s.append(sp(12))

    # Grand total
    tb=Table([[Paragraph("<font size='20' color='#FFFFFF'><b>~78%</b></font>",ms("t1",20,white,TA_CENTER,bd=True)),
               Paragraph("<font size='12' color='#FFFFFF'><b>OVERALL SYSTEM COMPLETION</b></font><br/>"
                         "<font size='9' color='#94A3B8'>Core platform functional — needs polish, testing, and integrations</font>",
                         ms("t2",12,white,TA_CENTER))]],colWidths=[100,380])
    tb.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),NAVY),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
                            ("ALIGN",(0,0),(-1,-1),"CENTER"),("TOPPADDING",(0,0),(-1,-1),15),
                            ("BOTTOMPADDING",(0,0),(-1,-1),15)]))
    s.append(tb); s.append(sp(16))

    s.append(Paragraph("<b>Conclusion</b>",S_H2))
    s.append(Paragraph("The Enterprise Store Platform is a <b>comprehensive, well-architected e-commerce admin system</b> "
        "built for the Saudi/GCC market. Core modules (catalog, orders, inventory, customers, logistics, payments) are "
        "production-ready at ~85%. Strong security (AES, CSRF, HMAC webhooks), mature DB design (70+ tables), "
        "professional Arabic-first RTL UI.",S_B))
    s.append(sp(4))
    s.append(Paragraph("<b>Priority areas:</b>",S_B))
    for i,p in enumerate(["Test coverage expansion","Analytics deep-drill and date comparisons",
                          "External integrations (Amazon, WhatsApp, ZATCA)","Storefront UX and mobile responsiveness"],1):
        s.append(Paragraph(f"<b>{i}.</b> {p}",S_B))

    doc.build(s,onFirstPage=hf,onLaterPages=hf)
    print(f"\n✅ PDF generated: {OUTPUT}")
    print(f"   Size: {os.path.getsize(OUTPUT)/1024:.1f} KB")

if __name__=="__main__":
    build()
