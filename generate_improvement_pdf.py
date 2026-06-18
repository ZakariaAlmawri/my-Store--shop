"""
Enterprise Store Platform - Professional System Improvement Plan PDF Generator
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
    PageBreak, HRFlowable, KeepTogether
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
WARNING = HexColor("#F59E0B")
SUCCESS = HexColor("#10B981")

# Priority Colors
P0_COLOR = HexColor("#DC2626") # Red
P1_COLOR = HexColor("#EA580C") # Orange
P2_COLOR = HexColor("#CA8A04") # Yellow/Gold
P3_COLOR = HexColor("#16A34A") # Green
P4_COLOR = HexColor("#2563EB") # Blue
P5_COLOR = HexColor("#94A3B8") # Gray

# Fonts
FD = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
pdfmetrics.registerFont(TTFont("Calibri", os.path.join(FD, "calibri.ttf")))
pdfmetrics.registerFont(TTFont("CalibriBd", os.path.join(FD, "calibrib.ttf")))

OUTPUT = r"d:\Store\System_Improvement_Plan.pdf"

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
          ("ALIGN",(0,0),(-1,0),"CENTER"),("VALIGN",(0,0),(-1,-1),"TOP"),
          ("GRID",(0,0),(-1,-1),0.5,BORDER),("TOPPADDING",(0,0),(-1,-1),5),
          ("BOTTOMPADDING",(0,0),(-1,-1),5),("LEFTPADDING",(0,0),(-1,-1),5),
          ("RIGHTPADDING",(0,0),(-1,-1),5)]
    for i in range(1,len(data)):
        if i%2==0: cmds.append(("BACKGROUND",(0,i),(-1,i),ROW_ALT))
    t.setStyle(TableStyle(cmds)); return t

def hr(): return HRFlowable(width="100%",thickness=0.5,color=BORDER,spaceBefore=6,spaceAfter=6)
def sp(h=6): return Spacer(1,h)
def bl(t): return Paragraph(f"<bullet>&bull;</bullet>  {t}", S_BL)

def pt(prio):
    """Format priority symbol"""
    colors = {"🔴": P0_COLOR.hexval(), "🟠": P1_COLOR.hexval(), "🟡": P2_COLOR.hexval(), 
              "🟢": P3_COLOR.hexval(), "🔵": P4_COLOR.hexval(), "⚪": P5_COLOR.hexval()}
    for k, v in colors.items():
        if k in prio:
            return f'<font color="{v}">{prio}</font>'
    return prio

def hf(canvas,doc):
    canvas.saveState(); w,h=A4
    canvas.setStrokeColor(ACCENT); canvas.setLineWidth(1.5); canvas.line(30,h-35,w-30,h-35)
    canvas.setFont("CalibriBd",7); canvas.setFillColor(TEXT_LIGHT)
    canvas.drawString(35,h-30,"Enterprise Store Platform — System Improvement Plan")
    canvas.drawRightString(w-35,h-30,"Confidential")
    canvas.setStrokeColor(BORDER); canvas.setLineWidth(0.5); canvas.line(30,35,w-30,35)
    canvas.setFont("Calibri",7); canvas.drawString(35,23,"Target: 95% Completion  |  Phased Implementation")
    canvas.drawRightString(w-35,23,f"Page {doc.page}"); canvas.restoreState()

def build():
    doc=SimpleDocTemplate(OUTPUT,pagesize=A4,topMargin=22*mm,bottomMargin=20*mm,
                          leftMargin=20*mm,rightMargin=20*mm,
                          title="Enterprise Store Platform — System Improvement Plan",author="AI Analyst")
    s=[]; pw=480

    # COVER
    s.append(Spacer(1,80)); s.append(GradientRect(pw,220,NAVY)); s.append(Spacer(1,-200))
    s.append(Paragraph("ENTERPRISE STORE PLATFORM",S_TITLE)); s.append(sp(6))
    s.append(Paragraph("Complete System Improvement Plan",ms("cs",16,ACCENT,TA_CENTER,bd=True))); s.append(sp(20))
    s.append(Paragraph("Roadmap from ~78% to 95% Production Readiness",S_SUB))
    s.append(Spacer(1,60))
    
    info=[["Current State","~78% complete across 16 modules, 70+ DB tables"],
          ["Target State","95% production-ready"],
          ["Total Effort","~78-100 developer-days"],
          ["Action Items","~114 distinct items across 10 priorities"],
          ["Implementation Timeframe","20-week phased schedule"]]
    it=Table([[Paragraph(f"<b>{r[0]}</b>",ms("il",9,TEXT_MED,bd=True)),Paragraph(r[1],ms("iv",9.5,TEXT_DARK))] for r in info],colWidths=[140,340])
    it.setStyle(TableStyle([("GRID",(0,0),(-1,-1),0.5,BORDER),("BACKGROUND",(0,0),(0,-1),LIGHT_BG),
                            ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("TOPPADDING",(0,0),(-1,-1),5),
                            ("BOTTOMPADDING",(0,0),(-1,-1),5),("LEFTPADDING",(0,0),(-1,-1),8)]))
    s.append(it); s.append(PageBreak())

    # EXECUTIVE SUMMARY
    s.append(Paragraph("Executive Summary",S_H1)); s.append(hr())
    s.append(Paragraph("To bring the system from <b>~78% to 95%</b>, the following major work areas are required, ordered by priority and impact:",S_B)); s.append(sp(6))
    
    exec_summary = [
        [pt("🔴 P0"), "Bug Fixes & Code Issues", "—", "100%", "Low"],
        [pt("🔴 P0"), "Test Coverage", "~10%", "70%", "High"],
        [pt("🟠 P1"), "Authentication & Security Hardening", "90%", "97%", "Medium"],
        [pt("🟠 P1"), "Order Management Completion", "88%", "96%", "Medium"],
        [pt("🟠 P1"), "Storefront (Customer-Facing)", "65%", "92%", "High"],
        [pt("🟡 P2"), "Analytics & Reports Deep-Drill", "65%", "90%", "Medium"],
        [pt("🟡 P2"), "Logistics Finalization", "82%", "95%", "Medium"],
        [pt("🟡 P2"), "Payment Processing Polish", "80%", "95%", "Medium"],
        [pt("🟢 P3"), "Marketing & Loyalty Enhancements", "80%", "93%", "Medium"],
        [pt("🟢 P3"), "CMS & Store Pages Polish", "75%", "92%", "Medium"],
        [pt("🟢 P3"), "Settings & Configuration Gaps", "85%", "95%", "Low"],
        [pt("🔵 P4"), "ZATCA E-Invoicing Compliance", "60%", "90%", "High"],
        [pt("🔵 P4"), "POS Improvements", "55%", "85%", "Medium"],
        [pt("⚪ P5"), "Placeholder Features (Amazon/Mobile/WA)", "5%", "50%", "Very High"]
    ]
    s.append(mt(["Priority", "Work Area", "Current", "Target", "Effort"], exec_summary, [50, 230, 60, 60, 80]))
    s.append(PageBreak())

    # PRIORITY 0
    s.append(SectionBadge(1, "PRIORITY 0 — Critical Fixes & Testing", pw)); s.append(sp(10))
    
    s.append(Paragraph("<b>1. Bug Fixes & Code Issues</b>", S_H2))
    s.append(mt(["Type", "File", "Issue & Fix Required"], [
        ["Model Bug", "sales/models.py", "Duplicate column mapping: ShippingAddress maps longitude twice. Fix latitude field."],
        ["Model Bug", "store/models.py", "Duplicate column: FAQ model defines is_active twice. Remove duplicate."],
        ["Code Quality", "payments/models.py", "Import inside function body. Move 'from sqlalchemy import DateTime' to top."],
        ["Code Quality", "payments/routes.py", "Dead code: duplicate RedirectResponse after return statement. Remove it."],
        ["Architecture", "logistics/routes.py", "File is 2,106 lines. Split into companies, zones, drivers sub-routers."],
        ["Architecture", "settings/routes.py", "File is 1,571 lines. Split by settings category."],
        ["Security", "startup.py", "Hard-coded default admin password 'admin123'. Require env var or force change."],
        ["Security", "payments/routes.py", "Mock payment gateway auto-seeds test keys. Move to explicit startup script."],
        ["Security", "payments/routes.py", "Webhook signature validation is optional. Make it mandatory."],
        ["Security", "core/config.py", "CSRF secret fallback. Fail startup if no secret is set in production."]
    ], [70, 110, 300])); s.append(sp(10))

    s.append(Paragraph("<b>2. Test Coverage (Critical Risk)</b>", S_H2))
    s.append(mt(["Module", "Tests Needed"], [
        ["Auth", "Login/logout, invalid credentials, lockout, 2FA, JWT validation, roles"],
        ["Catalog", "CRUD, variants, category hierarchy, slug uniqueness, option handling"],
        ["Inventory", "Stock adjustments, warehouse transfers, movement logging, audit flow"],
        ["Sales", "Order creation, status transitions, draft conversion, cart detection"],
        ["Logistics", "Rate calculation, zone matching, rules, carrier integration (mocked)"],
        ["Payments", "Gateway CRUD, webhooks (valid/invalid/replay), refund flow"],
        ["Marketing", "Coupon validation, bundle trigger logic, campaign scheduling"],
        ["Loyalty", "Points earning, redemption, balance tracking, expiry logic"],
        ["Integration", "Full Order Flow (Cart -> Checkout -> Payment -> Order -> Invoice)"]
    ], [80, 400]))
    s.append(PageBreak())

    # PRIORITY 1
    s.append(SectionBadge(2, "PRIORITY 1 — Core System Gaps", pw)); s.append(sp(10))
    
    s.append(Paragraph("<b>1. Authentication & Security (Target: 97%)</b>", S_H2))
    s.append(mt(["Update", "Description"], [
        ["Password Recovery", "Forgot-password page, email/SMS OTP verification, reset form"],
        ["Force Pass Change", "Redirect admin to change password if still using default admin123"],
        ["Session Expiry", "Configurable idle timeout (e.g., 30 min = auto-logout)"],
        ["Audit Logging", "Log all sensitive actions (login, role change, refund) with IP/Agent"],
        ["Rate Limiting", "IP-based rate limit for /login (e.g., 5 attempts/min)"]
    ], [120, 360])); s.append(sp(10))

    s.append(Paragraph("<b>2. Order Management (Target: 96%)</b>", S_H2))
    s.append(mt(["Update", "Description"], [
        ["Bulk Status Update", "Select multiple orders -> change status in bulk (e.g., Ship 10 orders)"],
        ["Timeline Visual", "Visual component on order detail showing status transitions + timestamps"],
        ["Print Invoice BTN", "Button to call PDF generator and open invoice in new tab"],
        ["Internal Notes", "Staff-only notes field per order, not visible to customer"],
        ["Cart Automation", "Test background worker sending recovery emails/SMS on schedule"],
        ["Confirm Email", "Automated order summary email upon placement (storefront checkout)"],
        ["Return Workflow", "Customer requests -> Admin reviews -> Refund -> Restock items"]
    ], [120, 360])); s.append(sp(10))

    s.append(Paragraph("<b>3. Storefront / Customer-Facing (Target: 92%) - High Effort</b>", S_H2))
    s.append(mt(["Update", "Description"], [
        ["Product Listing", "Responsive grid: category/price filters, sort, pagination, quick-add"],
        ["Product Details", "Image gallery, variants, quantity, reviews, related items"],
        ["Shopping Cart", "Persistent cart (session/DB), coupon input, tax/shipping estimates"],
        ["Multi-step Checkout", "Contact -> Shipping -> Method -> Payment -> Review -> Confirm"],
        ["Customer Account", "Dashboard, orders, saved addresses, wishlist, loyalty points"],
        ["Auth Flow", "Registration with OTP, login with remember-me"],
        ["Search Engine", "Full-text product search with autocomplete suggestions"],
        ["Responsive UX", "Mobile-first touch-friendly templates"],
        ["SEO Optimization", "Meta tags, Open Graph, JSON-LD, sitemap.xml, robots.txt"],
        ["Theming Sync", "Apply store identity settings (colors, logo) to storefront templates"]
    ], [120, 360]))
    s.append(PageBreak())

    # PRIORITY 2
    s.append(SectionBadge(3, "PRIORITY 2 — Module Completion", pw)); s.append(sp(10))
    
    s.append(Paragraph("<b>1. Analytics & Reports (Target: 90%)</b>", S_H2))
    s.append(mt(["Update", "Description"], [
        ["Date Comparisons", "Compare current vs previous period (e.g., this month vs last month)"],
        ["Sales Deep-Drill", "Breakdown by product, category, customer, payment method, day"],
        ["Inventory Reports", "Valuation, slow-moving items, out-of-stock alerts, reorder suggestions"],
        ["Customer Analytics", "CLV, acquisition channel, retention rate, RFM segmentation"],
        ["Financial Reports", "Revenue, COGS, gross margin, tax collected, shipping revenue vs cost"],
        ["Export Capability", "Export all report views to PDF/Excel"],
        ["Dashboard Wiring", "Ensure dashboard stat cards pull real, live DB data"]
    ], [120, 360])); s.append(sp(10))

    s.append(Paragraph("<b>2. Logistics Finalization (Target: 95%)</b>", S_H2))
    s.append(mt(["Update", "Description"], [
        ["Aramex API", "Complete integration: create shipment, get AWB, track, cancel"],
        ["SMSA API", "Complete integration: create shipment, get AWB, track, cancel"],
        ["Shipment Dashboard", "Status summary cards (Pending/Delivered), bulk print labels"],
        ["Live Auto-Rates", "For API carriers, fetch checkout rates live instead of manual tables"],
        ["Delivery Hooks", "Automated SMS/WhatsApp on status (Shipped, Out for Delivery)"],
        ["Map Visualization", "Interactive map for configuring shipping zones"],
        ["COD Reconciliation", "Track cash-on-delivery: expected vs collected per driver"]
    ], [120, 360])); s.append(sp(10))

    s.append(Paragraph("<b>3. Payment Processing (Target: 95%)</b>", S_H2))
    s.append(mt(["Update", "Description"], [
        ["Multi-Currency", "Local currency checkout auto-converted by exchange rates"],
        ["Partial Refunds", "Support partial refunds with reason tracking"],
        ["Reconciliation", "Daily/weekly summary: expected vs received, outstanding"],
        ["Apple Pay", "Implement via Moyasar SDK (config toggle already exists)"],
        ["Bank Transfer Verification", "Customer uploads receipt -> Admin verifies -> Approves payment"],
        ["Links Enhancement", "Short URLs, copy-to-clipboard, WhatsApp sharing, expiry clocks"]
    ], [120, 360]))
    s.append(PageBreak())

    # PRIORITY 3
    s.append(SectionBadge(4, "PRIORITY 3 — Feature Enhancements", pw)); s.append(sp(10))
    
    s.append(Paragraph("<b>1. Marketing & Loyalty (Target: 93%)</b>", S_H2))
    s.append(mt(["Update", "Description"], [
        ["Coupon Analytics", "Usage stats, revenue generated, average order value with coupon"],
        ["A/B Testing", "Split audience for campaigns, compare message performance"],
        ["Affiliate Payouts", "Track pending payouts, mark as paid, generate reports"],
        ["Loyalty Portal", "Customer-facing portal for points balance and redemptions"],
        ["Auto-Discounts", "Ensure automatic discounts apply correctly at checkout"],
        ["Bundle Analytics", "Track usage, revenue impact, top bundles"],
        ["Review Requests", "Auto-send review request email X days after delivery"]
    ], [120, 360])); s.append(sp(10))

    s.append(Paragraph("<b>2. CMS & Settings Gaps (Target: 95%)</b>", S_H2))
    s.append(mt(["Update", "Description"], [
        ["Landing Page Builder", "Drag-and-drop: hero, grids, CTA blocks"],
        ["Theme Customizer", "Admin UI to tweak header, footer, product cards"],
        ["Blog System", "Simple blog for SEO: posts, categories, tags"],
        ["301 Redirects", "Admin UI to manage URL redirects for changed slugs"],
        ["FAQ Search", "Searchable FAQ page on storefront"],
        ["Page History", "Version history for CMS pages to revert changes"],
        ["Granular Permissions", "Enforce work group permissions on every API route"],
        ["Scheduled Exports", "Automated recurring exports (e.g., Weekly sales to email)"],
        ["SSL Auto-Provision", "Auto SSL via Let's Encrypt for custom domains"]
    ], [120, 360]))
    s.append(PageBreak())

    # PRIORITY 4 & 5
    s.append(SectionBadge(5, "PRIORITIES 4 & 5 — Specialized & Integrations", pw)); s.append(sp(10))
    
    s.append(Paragraph("<b>1. ZATCA E-Invoicing (Target: 90%)</b>", S_H2))
    s.append(mt(["Update", "Description"], [
        ["API Integration", "Fatoora API: generate compliant XML, sign with certificate"],
        ["TLV QR Codes", "Generate TLV-encoded QR codes per ZATCA specification"],
        ["Onboarding Flow", "Submit CSR, receive certificate, switch to prod"],
        ["Auto-Reporting", "Report B2B invoices to ZATCA within 24h"],
        ["Credit Notes", "ZATCA-compliant credit notes for returns/refunds"]
    ], [120, 360])); s.append(sp(10))

    s.append(Paragraph("<b>2. Point of Sale (Target: 85%)</b>", S_H2))
    s.append(mt(["Update", "Description"], [
        ["Quick Search", "Barcode scanner support + fast autocomplete search"],
        ["Cart Management", "Modify quantities, manual discounts, line item notes"],
        ["Payment Processing", "Cash, card terminal, split payments, calculate change"],
        ["Receipts", "Thermal printer compatible (80mm) with store branding"],
        ["Offline Mode", "Cache products, queue orders, sync when online"],
        ["Shift Management", "Open/close register, cash counting, shift reports"]
    ], [120, 360])); s.append(sp(10))

    s.append(Paragraph("<b>3. Integrations MVP (Target: 50%)</b>", S_H2))
    s.append(mt(["Integration", "Features"], [
        ["WhatsApp Business", "Meta/Cloud API setup, order notifications, campaign messaging"],
        ["Amazon SP-API", "Product sync, bidirectional inventory sync, order ingestion"],
        ["Mobile App API", "Complete REST API endpoints for a future Flutter/React Native app"],
        ["Firebase Push", "FCM integration for mobile push notifications"],
        ["Store Wallet", "Internal merchant wallet: balance, withdrawals, commissions"]
    ], [120, 360]))
    s.append(PageBreak())

    # INFRASTRUCTURE & SCHEDULE
    s.append(SectionBadge(6, "INFRASTRUCTURE & TIMELINE", pw)); s.append(sp(10))
    
    s.append(Paragraph("<b>1. Infrastructure & DevOps</b>", S_H2))
    s.append(mt(["Item", "Description", "Impact"], [
        ["Mobile Resp/WCAG", "Fix all breakpoints. Add ARIA, keyboard nav.", "High"],
        ["Performance", "Lazy-loading, pagination, DB indexes.", "High"],
        ["Connection Pool", "Replace NullPool with proper SQLAlchemy connection pool.", "High"],
        ["Task Queue", "Celery/APScheduler for email, exports, carts.", "High"],
        ["S3/MinIO Storage", "Move assets (images, exports) to cloud object storage.", "High"],
        ["Email Service", "SendGrid/SES integration for transactional emails.", "High"],
        ["Central Logging", "ELK/Loki, Sentry for errors, uptime monitoring.", "Medium"],
        ["Auto-Backups", "Automated DB backups with retention rules.", "High"]
    ], [120, 310, 50])); s.append(sp(10))
    
    s.append(Paragraph("<b>2. Effort Estimation</b>", S_H2))
    s.append(mt(["Category", "Items", "Estimated Effort"], [
        ["P0 — Bug Fixes & Tests", "17+", "10-13 dev-days"],
        ["P1 — Auth, Orders, Storefront", "22", "17-22 dev-days"],
        ["P2 — Analytics, Logistics, Payments", "21", "10-12 dev-days"],
        ["P3 — Marketing, CMS, Settings", "21", "8-10 dev-days"],
        ["P4 — ZATCA & POS", "13", "8-10 dev-days"],
        ["P5 — Integrations", "14", "15-20 dev-days"],
        ["UI/UX & Infrastructure", "16", "10-13 dev-days"]
    ], [170, 80, 230])); s.append(sp(10))

    s.append(Paragraph("<b>3. Recommended Schedule (20 Weeks)</b>", S_H2))
    
    sched = [
        "<b>Phase 1 (Week 1-2):</b> P0 Bug Fixes + Test Infrastructure + Core Tests",
        "<b>Phase 2 (Week 3-5):</b> P1 Storefront MVP (listing, detail, cart, checkout)",
        "<b>Phase 3 (Week 5-6):</b> P1 Auth hardening + Order management completion",
        "<b>Phase 4 (Week 7-8):</b> P2 Analytics deep-drill + Payment polish",
        "<b>Phase 5 (Week 9-10):</b> P2 Logistics API integration + Notifications",
        "<b>Phase 6 (Week 11-12):</b> P3 Marketing enhancements + CMS improvements",
        "<b>Phase 7 (Week 13-14):</b> P4 ZATCA compliance + POS improvements",
        "<b>Phase 8 (Week 15-16):</b> P5 WhatsApp + Amazon MVP",
        "<b>Phase 9 (Week 17-18):</b> UI/UX polish + Infrastructure + Performance",
        "<b>Phase 10 (Week 19-20):</b> Final testing, QA, deployment preparation"
    ]
    
    for item in sched:
        s.append(Paragraph(item, S_B))

    s.append(sp(10))
    s.append(Paragraph("<i>After Phase 7 (~14 weeks), the system reaches the 95% target for core modules. Phases 8-10 push the system closer to 98% with integrations and final polish.</i>", ms("i", 9.5, TEXT_MED, TA_CENTER)))

    # Build
    doc.build(s, onFirstPage=hf, onLaterPages=hf)
    print(f"\n✅ PDF Improvement Plan generated successfully: {OUTPUT}")
    print(f"   File size: {os.path.getsize(OUTPUT) / 1024:.1f} KB")

if __name__ == "__main__":
    build()
