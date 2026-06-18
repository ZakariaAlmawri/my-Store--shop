# -*- coding: utf-8 -*-
"""
Professional Arabic Brochure Generator for King Mal Soft
Generates a 16:9 multi-page PDF brochure
"""
import os
from reportlab.lib.pagesizes import landscape
from reportlab.lib.units import inch, cm, mm
from reportlab.lib.colors import HexColor, white, black
from reportlab.pdfgen import canvas
from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
import arabic_reshaper
from bidi.algorithm import get_display

# === Page Setup (16:9) ===
PAGE_W = 960  # points
PAGE_H = 540  # points
MARGIN = 50

# === Brand Colors ===
BURGUNDY = HexColor('#7B1818')
DARK = HexColor('#1E1E2E')
CHARCOAL = HexColor('#333333')
LIGHT_GRAY = HexColor('#F5F5F7')
MEDIUM_GRAY = HexColor('#999999')
ACCENT_GOLD = HexColor('#C9A84C')
WHITE = white

# === Font Registration ===
def register_fonts():
    """Register Arabic-supporting fonts"""
    font_paths = [
        ("C:/Windows/Fonts/arial.ttf", "Arial"),
        ("C:/Windows/Fonts/arialbd.ttf", "ArialBold"),
        ("C:/Windows/Fonts/tahoma.ttf", "Tahoma"),
        ("C:/Windows/Fonts/tahomabd.ttf", "TahomaBold"),
    ]
    registered = []
    for path, name in font_paths:
        if os.path.exists(path):
            try:
                pdfmetrics.registerFont(TTFont(name, path))
                registered.append(name)
            except:
                pass
    return registered

# === Arabic Text Helper ===
def ar(text):
    """Reshape and reorder Arabic text for PDF rendering"""
    reshaped = arabic_reshaper.reshape(text)
    return get_display(reshaped)

def draw_arabic_text(c, x, y, text, font="ArialBold", size=14, color=CHARCOAL):
    """Draw Arabic text right-aligned"""
    c.setFont(font, size)
    c.setFillColor(color)
    c.drawRightString(x, y, ar(text))

def draw_centered_text(c, y, text, font="ArialBold", size=14, color=CHARCOAL):
    """Draw centered Arabic text"""
    c.setFont(font, size)
    c.setFillColor(color)
    c.drawCentredString(PAGE_W / 2, y, ar(text))

def draw_footer(c):
    """Draw professional footer on every page"""
    # Footer background
    c.setFillColor(DARK)
    c.rect(0, 0, PAGE_W, 35, fill=1, stroke=0)
    
    # Footer content
    items = [
        "info@kingmalsoft.com",
        "+967772235595",
        "+967774358335",
        ar("م/ زكريا الماوري")
    ]
    c.setFont("Arial", 8)
    c.setFillColor(HexColor('#CCCCCC'))
    
    spacing = PAGE_W / (len(items) + 1)
    for i, item in enumerate(items):
        c.drawCentredString(spacing * (i + 1), 13, item)
    
    # Thin accent line
    c.setStrokeColor(BURGUNDY)
    c.setLineWidth(2)
    c.line(0, 35, PAGE_W, 35)

def draw_page_decoration(c):
    """Subtle decorative elements"""
    # Top-right corner accent
    c.setFillColor(BURGUNDY)
    c.setFillAlpha(0.08)
    c.circle(PAGE_W + 50, PAGE_H + 50, 200, fill=1, stroke=0)
    # Bottom-left corner accent  
    c.circle(-50, -50, 150, fill=1, stroke=0)
    c.setFillAlpha(1)

def draw_icon_box(c, x, y, w, h, icon_num, title, desc, accent=BURGUNDY):
    """Draw a feature card with numbered icon, title and description"""
    # Card background
    c.setFillColor(WHITE)
    c.setStrokeColor(HexColor('#E5E5E5'))
    c.setLineWidth(0.5)
    c.roundRect(x, y, w, h, 8, fill=1, stroke=1)
    
    # Accent top bar
    c.setFillColor(accent)
    c.roundRect(x, y + h - 4, w, 4, 2, fill=1, stroke=0)
    
    # Icon circle with number
    cx = x + w / 2
    cy = y + h - 35
    c.setFillColor(accent)
    c.circle(cx, cy, 18, fill=1, stroke=0)
    
    # Number inside circle
    c.setFont("ArialBold", 14)
    c.setFillColor(WHITE)
    c.drawCentredString(cx, cy - 5, str(icon_num))
    
    # Title
    c.setFont("ArialBold", 10)
    c.setFillColor(DARK)
    c.drawCentredString(cx, y + h - 65, ar(title))
    
    # Description (wrapped manually)
    c.setFont("Arial", 7.5)
    c.setFillColor(CHARCOAL)
    words = desc.split()
    lines = []
    current = ""
    for word in words:
        test = current + " " + word if current else word
        if len(test) > 35:
            lines.append(current)
            current = word
        else:
            current = test
    if current:
        lines.append(current)
    
    start_y = y + h - 80
    for i, line in enumerate(lines[:3]):
        c.drawCentredString(cx, start_y - i * 11, ar(line))


# ============================================================
# PAGE GENERATORS
# ============================================================

def page_cover(c):
    """Page 1: Professional Cover"""
    # Full background gradient effect
    c.setFillColor(DARK)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    
    # Large decorative circle
    c.setFillColor(BURGUNDY)
    c.setFillAlpha(0.15)
    c.circle(PAGE_W * 0.75, PAGE_H * 0.5, 300, fill=1, stroke=0)
    c.circle(PAGE_W * 0.2, PAGE_H * 0.8, 150, fill=1, stroke=0)
    c.setFillAlpha(1)
    
    # Accent lines
    c.setStrokeColor(BURGUNDY)
    c.setLineWidth(3)
    c.line(80, PAGE_H - 80, 300, PAGE_H - 80)
    c.setLineWidth(1)
    c.setStrokeColor(ACCENT_GOLD)
    c.line(80, PAGE_H - 88, 200, PAGE_H - 88)
    
    # Company name
    c.setFont("ArialBold", 36)
    c.setFillColor(WHITE)
    c.drawRightString(PAGE_W - 80, PAGE_H - 150, ar("كنج مال سوفت"))
    
    c.setFont("Arial", 18)
    c.setFillColor(ACCENT_GOLD)
    c.drawRightString(PAGE_W - 80, PAGE_H - 185, "King Mal Soft")
    
    # Main title
    c.setFont("ArialBold", 40)
    c.setFillColor(WHITE)
    c.drawRightString(PAGE_W - 80, PAGE_H / 2 + 30, ar("بوابتك نحو التجارة الرقمية"))
    
    # Subtitle
    c.setFont("Arial", 16)
    c.setFillColor(HexColor('#BBBBBB'))
    c.drawRightString(PAGE_W - 80, PAGE_H / 2 - 15, ar("منصة متكاملة لإدارة متجرك الإلكتروني باحترافية وكفاءة عالية"))
    
    # Bottom decoration
    c.setFillColor(BURGUNDY)
    c.rect(0, 40, PAGE_W, 4, fill=1, stroke=0)
    c.setFillColor(ACCENT_GOLD)
    c.rect(0, 36, PAGE_W * 0.3, 2, fill=1, stroke=0)
    
    # Footer info on cover
    c.setFont("Arial", 9)
    c.setFillColor(HexColor('#888888'))
    c.drawCentredString(PAGE_W / 2, 15, "info@kingmalsoft.com  |  +967772235595  |  +967774358335")


def page_intro(c):
    """Page 2: Store Introduction"""
    c.setFillColor(WHITE)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    draw_page_decoration(c)
    draw_footer(c)
    
    # Section header
    c.setFillColor(BURGUNDY)
    c.rect(0, PAGE_H - 70, PAGE_W, 70, fill=1, stroke=0)
    c.setFont("ArialBold", 26)
    c.setFillColor(WHITE)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 50, ar("تعرّف على منصتنا"))
    
    # Main content area
    right_x = PAGE_W - 80
    y = PAGE_H - 120
    
    c.setFont("ArialBold", 16)
    c.setFillColor(DARK)
    c.drawRightString(right_x, y, ar("نظام متجر إلكتروني متكامل واحترافي"))
    
    y -= 15
    c.setStrokeColor(BURGUNDY)
    c.setLineWidth(2)
    c.line(right_x, y, right_x - 200, y)
    
    desc_lines = [
        "منصة كنج مال سوفت هي نظام تجارة إلكترونية شامل مبني بأحدث التقنيات البرمجية،",
        "يوفر بيئة متكاملة لإدارة المتاجر الرقمية بكفاءة عالية واحترافية تامة.",
        "يجمع النظام بين واجهة عربية أنيقة ولوحة تحكم قوية تغطي جميع جوانب",
        "التجارة الإلكترونية من إدارة المنتجات والطلبات إلى التسويق والشحن والدفع.",
    ]
    
    y -= 30
    c.setFont("Arial", 12)
    c.setFillColor(CHARCOAL)
    for line in desc_lines:
        c.drawRightString(right_x, y, ar(line))
        y -= 22
    
    # Key highlights in cards
    y -= 20
    highlights = [
        ("16+", "وحدة برمجية متكاملة", "نظام معماري منظم"),
        ("70+", "جدول بيانات", "قاعدة بيانات شاملة"),
        ("60+", "صفحة وواجهة", "تغطية كاملة للعمليات"),
        ("10+", "تقرير تحليلي", "رؤية شاملة للأداء"),
    ]
    
    card_w = 190
    card_h = 100
    start_x = PAGE_W - 80 - (card_w * 4 + 30)
    
    for i, (num, title, sub) in enumerate(highlights):
        cx = PAGE_W - 80 - i * (card_w + 10) - card_w
        # Card bg
        c.setFillColor(LIGHT_GRAY)
        c.roundRect(cx, y - card_h, card_w, card_h, 8, fill=1, stroke=0)
        # Number
        c.setFont("ArialBold", 28)
        c.setFillColor(BURGUNDY)
        c.drawCentredString(cx + card_w / 2, y - 35, num)
        # Title
        c.setFont("ArialBold", 10)
        c.setFillColor(DARK)
        c.drawCentredString(cx + card_w / 2, y - 60, ar(title))
        # Sub
        c.setFont("Arial", 8)
        c.setFillColor(MEDIUM_GRAY)
        c.drawCentredString(cx + card_w / 2, y - 78, ar(sub))


def page_vision(c):
    """Page 3: Vision & Value"""
    c.setFillColor(WHITE)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    draw_page_decoration(c)
    draw_footer(c)
    
    # Header
    c.setFillColor(BURGUNDY)
    c.rect(0, PAGE_H - 70, PAGE_W, 70, fill=1, stroke=0)
    c.setFont("ArialBold", 26)
    c.setFillColor(WHITE)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 50, ar("الرؤية والقيمة"))
    
    # Three columns
    col_w = 260
    gap = 20
    total = col_w * 3 + gap * 2
    start_x = (PAGE_W - total) / 2
    top_y = PAGE_H - 110
    col_h = 340
    
    columns = [
        ("01", "حضور رقمي احترافي", [
            "تحويل أي نشاط تجاري إلى",
            "متجر إلكتروني متكامل بواجهة",
            "عربية أنيقة تعكس هوية العلامة",
            "التجارية وتبني الثقة مع العملاء",
            "من خلال تصميم احترافي وتجربة",
            "تصفح سلسة ومتجاوبة مع جميع",
            "الأجهزة والشاشات."
        ]),
        ("02", "نمو وانتشار", [
            "أدوات تسويقية متقدمة تشمل",
            "الكوبونات والعروض الترويجية",
            "وبرنامج الولاء والتسويق بالعمولة",
            "مع حملات رسائل SMS و WhatsApp",
            "المدمجة، مما يدعم التوسع وزيادة",
            "المبيعات والوصول لشريحة أوسع",
            "من العملاء المستهدفين."
        ]),
        ("03", "تنظيم وكفاءة", [
            "لوحة تحكم شاملة تُمكّن من إدارة",
            "كافة العمليات التجارية من مكان واحد",
            "بما في ذلك المخزون والطلبات",
            "والعملاء والشحن والمدفوعات",
            "والتقارير، مع صلاحيات مرنة",
            "وسجل عمليات تفصيلي يضمن",
            "أعلى مستويات التنظيم والرقابة."
        ]),
    ]
    
    for i, (icon, title, lines) in enumerate(columns):
        x = start_x + i * (col_w + gap)
        # Card
        c.setFillColor(LIGHT_GRAY)
        c.roundRect(x, top_y - col_h, col_w, col_h, 10, fill=1, stroke=0)
        # Top accent
        c.setFillColor(BURGUNDY)
        c.roundRect(x, top_y - 4, col_w, 4, 2, fill=1, stroke=0)
        # Icon number in circle
        c.setFillColor(BURGUNDY)
        c.circle(x + col_w / 2, top_y - 40, 20, fill=1, stroke=0)
        c.setFont("ArialBold", 16)
        c.setFillColor(WHITE)
        c.drawCentredString(x + col_w / 2, top_y - 46, icon)
        # Title
        c.setFont("ArialBold", 13)
        c.setFillColor(DARK)
        c.drawCentredString(x + col_w / 2, top_y - 80, ar(title))
        # Lines
        c.setFont("Arial", 9.5)
        c.setFillColor(CHARCOAL)
        ly = top_y - 110
        for line in lines:
            c.drawCentredString(x + col_w / 2, ly, ar(line))
            ly -= 16


def page_features_1(c):
    """Page 4: Core Features - Products & Orders"""
    c.setFillColor(WHITE)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    draw_page_decoration(c)
    draw_footer(c)
    
    # Header
    c.setFillColor(BURGUNDY)
    c.rect(0, PAGE_H - 70, PAGE_W, 70, fill=1, stroke=0)
    c.setFont("ArialBold", 26)
    c.setFillColor(WHITE)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 50, ar("المميزات الرئيسية — إدارة المنتجات والطلبات"))
    
    features = [
        (1, "كتالوج المنتجات", "إدارة شاملة للمنتجات مع دعم المتغيرات والخيارات والصور وأنواع متعددة"),
        (2, "الأقسام الهرمية", "تنظيم المنتجات في فئات متداخلة غير محدودة مع دعم SEO لكل قسم"),
        (3, "إدارة الطلبات", "دورة حياة كاملة للطلب من الإنشاء حتى التسليم مع تتبع الحالة"),
        (4, "مسودات الطلبات", "إنشاء طلبات مسودة وتحويلها لطلبات فعلية مع مرونة كاملة"),
        (5, "السلات المتروكة", "نظام استعادة السلات المتروكة تلقائياً مع تنبيهات ذكية"),
        (6, "التقييمات والأسئلة", "نظام مراجعات العملاء وأسئلة المنتجات مع إدارة الموافقة"),
        (7, "نقاط البيع POS", "واجهة نقاط بيع متكاملة لإتمام عمليات البيع السريع"),
        (8, "حقول مخصصة", "محرك حقول ديناميكية لإضافة بيانات مخصصة لكل منتج"),
    ]
    
    cols = 4
    rows = 2
    card_w = 200
    card_h = 155
    gap_x = 15
    gap_y = 15
    total_w = cols * card_w + (cols - 1) * gap_x
    start_x = (PAGE_W - total_w) / 2
    top_y = PAGE_H - 100
    
    for idx, (icon, title, desc) in enumerate(features):
        row = idx // cols
        col = idx % cols
        x = start_x + col * (card_w + gap_x)
        y = top_y - row * (card_h + gap_y) - card_h
        draw_icon_box(c, x, y, card_w, card_h, icon, title, desc)


def page_features_2(c):
    """Page 5: Features - Customers, Inventory, Marketing"""
    c.setFillColor(WHITE)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    draw_page_decoration(c)
    draw_footer(c)
    
    c.setFillColor(BURGUNDY)
    c.rect(0, PAGE_H - 70, PAGE_W, 70, fill=1, stroke=0)
    c.setFont("ArialBold", 26)
    c.setFillColor(WHITE)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 50, ar("المميزات الرئيسية — العملاء والمخزون والتسويق"))
    
    features = [
        (1, "إدارة العملاء", "ملفات تعريف شاملة مع المجموعات والعناوين والمفضلة وسجل الطلبات"),
        (2, "إدارة المخزون", "تتبع متعدد المستودعات مع حركات المخزون وطلبات النقل والجرد"),
        (3, "المستودعات والفروع", "إدارة مواقع تخزين متعددة مع أولويات وعناوين تفصيلية"),
        (4, "طلبات النقل", "نقل المخزون بين المستودعات مع تتبع الحالة والكميات"),
        (5, "كوبونات الخصم", "نظام كوبونات متقدم مع شروط وحدود وصلاحية وقنوات بيع"),
        (6, "عروض الباقات", "عروض اشترِ X واحصل على Y مع تكوين مرن للمحفزات والمكافآت"),
        (7, "الحملات التسويقية", "حملات SMS و WhatsApp مع محفظة رسائل وتتبع التسليم"),
        (8, "التسويق بالعمولة", "نظام إحالة متكامل مع رموز فريدة وتتبع العمولات"),
    ]
    
    cols = 4
    card_w = 200
    card_h = 155
    gap_x = 15
    gap_y = 15
    total_w = cols * card_w + (cols - 1) * gap_x
    start_x = (PAGE_W - total_w) / 2
    top_y = PAGE_H - 100
    
    for idx, (icon, title, desc) in enumerate(features):
        row = idx // cols
        col = idx % cols
        x = start_x + col * (card_w + gap_x)
        y = top_y - row * (card_h + gap_y) - card_h
        draw_icon_box(c, x, y, card_w, card_h, icon, title, desc)


def page_ux(c):
    """Page 6: User Experience"""
    c.setFillColor(WHITE)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    draw_page_decoration(c)
    draw_footer(c)
    
    c.setFillColor(BURGUNDY)
    c.rect(0, PAGE_H - 70, PAGE_W, 70, fill=1, stroke=0)
    c.setFont("ArialBold", 26)
    c.setFillColor(WHITE)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 50, ar("تجربة المستخدم والواجهة"))
    
    # Left side - description
    rx = PAGE_W - 60
    y = PAGE_H - 120
    
    points = [
        ("واجهة عربية متكاملة RTL", "تصميم كامل من اليمين لليسار مع دعم كامل للغة العربية في جميع الصفحات والنماذج"),
        ("تصميم متجاوب", "واجهة تتكيف تلقائياً مع جميع أحجام الشاشات من الحاسب للجوال"),
        ("تصفح سلس وواضح", "تنظيم هرمي للأقسام مع شريط بحث ذكي وفلاتر متقدمة في جميع الصفحات"),
        ("سلة تسوق متقدمة", "إضافة سريعة للسلة مع المفضلة وعرض الخصومات والأسعار المقارنة"),
        ("عملية شراء مبسطة", "مسار شراء واضح من التصفح حتى تأكيد الطلب مع خيارات دفع وشحن متعددة"),
        ("واجهة متجر حديثة", "صفحة رئيسية جذابة مع أقسام المنتجات المميزة وشريط الثقة والنشرة البريدية"),
        ("تتبع الطلبات", "تمكين العملاء من متابعة حالة طلباتهم ومعرفة موقع الشحنة بشكل مباشر"),
        ("حساب العميل", "لوحة متكاملة للعميل تشمل الطلبات والعناوين والمفضلة والملف الشخصي"),
    ]
    
    for i, (title, desc) in enumerate(points):
        py = y - i * 48
        # Bullet
        c.setFillColor(BURGUNDY)
        c.circle(rx - 5, py + 4, 4, fill=1, stroke=0)
        # Title
        c.setFont("ArialBold", 11)
        c.setFillColor(DARK)
        c.drawRightString(rx - 15, py, ar(title))
        # Desc
        c.setFont("Arial", 8.5)
        c.setFillColor(CHARCOAL)
        c.drawRightString(rx - 15, py - 16, ar(desc))


def page_dashboard(c):
    """Page 7: Dashboard & Admin"""
    c.setFillColor(WHITE)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    draw_page_decoration(c)
    draw_footer(c)
    
    c.setFillColor(BURGUNDY)
    c.rect(0, PAGE_H - 70, PAGE_W, 70, fill=1, stroke=0)
    c.setFont("ArialBold", 26)
    c.setFillColor(WHITE)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 50, ar("لوحة التحكم والإدارة"))
    
    # Two column layout
    col_w = 400
    gap = 40
    
    left_items = [
        ("لوحة معلومات تفاعلية", "رؤية شاملة فورية لأداء المتجر مع بطاقات KPI ورسوم بيانية تفاعلية"),
        ("مخطط النمو والمبيعات", "رسم بياني تفاعلي يعرض تطور المبيعات وعدد الطلبات خلال فترات مختلفة"),
        ("تحليل وسائل الدفع", "مخطط دائري يوضح توزيع المبيعات حسب وسيلة الدفع المستخدمة"),
        ("أحدث الطلبات", "عرض فوري لآخر الطلبات مع حالتها وتفاصيل العميل والمبلغ"),
        ("المنتجات الأكثر مبيعاً", "ترتيب ذكي للمنتجات حسب حجم المبيعات لاتخاذ قرارات مدروسة"),
    ]
    
    right_items = [
        ("إدارة فريق العمل", "مجموعات عمل مع صلاحيات مفصلة تمنح كل مستخدم الوصول المناسب فقط"),
        ("إعدادات شاملة", "أكثر من 25 صفحة إعدادات تغطي كل جانب من جوانب تشغيل المتجر"),
        ("تصفية زمنية مرنة", "تحليل الأداء حسب اليوم أو الأسبوع أو الشهر أو فترة مخصصة"),
        ("تنبيهات المخزون", "تنبيهات فورية عند انخفاض المخزون لتجنب نفاد المنتجات"),
        ("سجل العمليات", "تتبع جميع التغييرات والإجراءات مع سجل تدقيق أمني شامل"),
    ]
    
    rx = PAGE_W - 60
    y_start = PAGE_H - 115
    
    for i, (title, desc) in enumerate(left_items):
        py = y_start - i * 52
        c.setFillColor(BURGUNDY)
        c.circle(rx - 5, py + 4, 4, fill=1, stroke=0)
        c.setFont("ArialBold", 11)
        c.setFillColor(DARK)
        c.drawRightString(rx - 15, py, ar(title))
        c.setFont("Arial", 8.5)
        c.setFillColor(CHARCOAL)
        c.drawRightString(rx - 15, py - 16, ar(desc))
    
    lx = PAGE_W / 2 - 30
    for i, (title, desc) in enumerate(right_items):
        py = y_start - i * 52
        c.setFillColor(BURGUNDY)
        c.circle(lx - 5, py + 4, 4, fill=1, stroke=0)
        c.setFont("ArialBold", 11)
        c.setFillColor(DARK)
        c.drawRightString(lx - 15, py, ar(title))
        c.setFont("Arial", 8.5)
        c.setFillColor(CHARCOAL)
        c.drawRightString(lx - 15, py - 16, ar(desc))


def page_commercial_value(c):
    """Page 8: Commercial Value"""
    c.setFillColor(WHITE)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    draw_page_decoration(c)
    draw_footer(c)
    
    c.setFillColor(BURGUNDY)
    c.rect(0, PAGE_H - 70, PAGE_W, 70, fill=1, stroke=0)
    c.setFont("ArialBold", 26)
    c.setFillColor(WHITE)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 50, ar("القيمة التجارية"))
    
    rx = PAGE_W - 80
    y = PAGE_H - 120
    
    c.setFont("ArialBold", 14)
    c.setFillColor(DARK)
    c.drawRightString(rx, y, ar("لماذا يُعد هذا المتجر حلاً تجارياً قوياً واحترافياً؟"))
    y -= 10
    c.setStrokeColor(BURGUNDY)
    c.setLineWidth(2)
    c.line(rx, y, rx - 250, y)
    
    values = [
        ("انطلاقة رقمية فورية", "نظام جاهز للتشغيل يوفر كل ما تحتاجه لبدء البيع عبر الإنترنت دون تعقيد"),
        ("توفير التكاليف", "بديل اقتصادي لبناء متجر من الصفر مع جميع المميزات المتقدمة مدمجة"),
        ("قابلية التوسع", "بنية تقنية مرنة تنمو مع نمو أعمالك دون الحاجة لإعادة البناء"),
        ("أدوات تسويق مدمجة", "كوبونات وعروض وحملات وبرنامج ولاء وتسويق بالعمولة في نظام واحد"),
        ("تعدد قنوات الدفع", "دعم بوابات دفع متعددة مع الدفع عند الاستلام وروابط دفع مخصصة"),
        ("نظام شحن متكامل", "ربط مع شركات الشحن مع حاسبة أسعار وتتبع الشحنات وإدارة السائقين"),
        ("تقارير ذكية", "أكثر من 10 تقارير تحليلية تغطي المبيعات والعملاء والمخزون والمالية"),
        ("بناء العلامة التجارية", "أدوات تخصيص الهوية البصرية والألوان والشعار وصفحات المحتوى"),
    ]
    
    y -= 25
    for i, (title, desc) in enumerate(values):
        py = y - i * 42
        c.setFillColor(BURGUNDY)
        c.setFont("ArialBold", 14)
        c.drawRightString(rx - 5, py + 4, "◆")
        c.setFont("ArialBold", 11)
        c.setFillColor(DARK)
        c.drawRightString(rx - 20, py, ar(title))
        c.setFont("Arial", 8.5)
        c.setFillColor(CHARCOAL)
        c.drawRightString(rx - 20, py - 15, ar(desc))


def page_technical(c):
    """Page 9: Technical & Organizational"""
    c.setFillColor(WHITE)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    draw_page_decoration(c)
    draw_footer(c)
    
    c.setFillColor(BURGUNDY)
    c.rect(0, PAGE_H - 70, PAGE_W, 70, fill=1, stroke=0)
    c.setFont("ArialBold", 26)
    c.setFillColor(WHITE)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 50, ar("الجوانب التقنية والتنظيمية"))
    
    features = [
        (1, "بنية حديثة", "مبني على FastAPI مع معالجة غير متزامنة لأداء عالٍ وسرعة استجابة فائقة"),
        (2, "قاعدة بيانات قوية", "أكثر من 70 جدول بيانات مع علاقات منظمة وفهارس محسّنة وقيود سلامة"),
        (3, "أمان متقدم", "تشفير AES للبيانات الحساسة مع حماية CSRF وJWT ورؤوس أمان متقدمة"),
        (4, "بنية وحدوية", "16 وحدة مستقلة بنمط معماري موحد يسهّل الصيانة والتوسع والتطوير"),
        (5, "دعم ثنائي اللغة", "واجهات عربية وإنجليزية مع محتوى ثنائي اللغة وتبديل فوري"),
        (6, "واجهة متجاوبة", "تصميم يتكيف مع جميع الأجهزة مع دعم RTL كامل"),
        (7, "نظام هجرة البيانات", "إدارة تطور قاعدة البيانات عبر Alembic مع سجل إصدارات"),
        (8, "جاهز للنشر", "تكوين جاهز للنشر على خوادم سحابية مع دعم PostgreSQL للإنتاج"),
    ]
    
    cols = 4
    card_w = 200
    card_h = 155
    gap_x = 15
    gap_y = 15
    total_w = cols * card_w + (cols - 1) * gap_x
    start_x = (PAGE_W - total_w) / 2
    top_y = PAGE_H - 100
    
    for idx, (icon, title, desc) in enumerate(features):
        row = idx // cols
        col = idx % cols
        x = start_x + col * (card_w + gap_x)
        y = top_y - row * (card_h + gap_y) - card_h
        draw_icon_box(c, x, y, card_w, card_h, icon, title, desc)


def page_differentiators(c):
    """Page 10: Differentiation Points"""
    c.setFillColor(WHITE)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    draw_page_decoration(c)
    draw_footer(c)
    
    c.setFillColor(BURGUNDY)
    c.rect(0, PAGE_H - 70, PAGE_W, 70, fill=1, stroke=0)
    c.setFont("ArialBold", 26)
    c.setFillColor(WHITE)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 50, ar("عناصر التميز"))
    
    items = [
        ("نظام لوجستي متكامل", "إدارة شاملة لشركات الشحن والمناطق وطرق التوصيل والأسعار والسائقين مع تكامل Aramex وSMSA"),
        ("برنامج ولاء حصاد", "نظام مكافآت متكامل يمنح نقاطاً مقابل كل عملية شراء مع قواعد استبدال مرنة وصلاحية قابلة للتخصيص"),
        ("نظام فوترة إلكترونية", "توليد فواتير PDF احترافية مع رموز QR وباركود ودعم ZATCA للفوترة الإلكترونية السعودية"),
        ("محرك إشعارات ذكي", "إشعارات SMS و WhatsApp و Email لكل حالة طلب مع قوالب مخصصة وسجل تسليم"),
        ("نظام تصدير احترافي", "تصدير البيانات بصيغة Excel بشكل غير متزامن مع إدارة المهام وروابط التحميل"),
        ("إدارة النطاقات", "ربط النطاقات المخصصة مع التحقق من SSL لتعزيز الهوية التجارية"),
        ("وضع الصيانة المتقدم", "إيقاف كامل أو جزئي للمتجر مع عداد تنازلي وجدولة زمنية وساعات عمل مخصصة"),
        ("حماية API متقدمة", "نظام توكنات API مع صلاحيات وتاريخ انتهاء وتحديد معدل الطلبات"),
    ]
    
    rx = PAGE_W - 60
    y = PAGE_H - 110
    
    for i, (title, desc) in enumerate(items):
        py = y - i * 48
        # Number badge
        c.setFillColor(BURGUNDY)
        c.circle(rx, py + 2, 12, fill=1, stroke=0)
        c.setFont("ArialBold", 9)
        c.setFillColor(WHITE)
        c.drawCentredString(rx, py - 2, str(i + 1))
        
        c.setFont("ArialBold", 11)
        c.setFillColor(DARK)
        c.drawRightString(rx - 20, py, ar(title))
        c.setFont("Arial", 8)
        c.setFillColor(CHARCOAL)
        c.drawRightString(rx - 20, py - 15, ar(desc))


def page_closing(c):
    """Page 11: Closing Page"""
    # Dark background
    c.setFillColor(DARK)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    
    # Decorative elements
    c.setFillColor(BURGUNDY)
    c.setFillAlpha(0.15)
    c.circle(PAGE_W / 2, PAGE_H / 2, 250, fill=1, stroke=0)
    c.setFillAlpha(0.08)
    c.circle(PAGE_W * 0.8, PAGE_H * 0.3, 180, fill=1, stroke=0)
    c.setFillAlpha(1)
    
    # Accent line
    c.setStrokeColor(BURGUNDY)
    c.setLineWidth(3)
    cx = PAGE_W / 2
    c.line(cx - 100, PAGE_H - 100, cx + 100, PAGE_H - 100)
    
    # Company name
    c.setFont("ArialBold", 30)
    c.setFillColor(WHITE)
    c.drawCentredString(cx, PAGE_H - 140, ar("كنج مال سوفت"))
    
    c.setFont("Arial", 16)
    c.setFillColor(ACCENT_GOLD)
    c.drawCentredString(cx, PAGE_H - 170, "King Mal Soft")
    
    # Closing message
    c.setFont("ArialBold", 22)
    c.setFillColor(WHITE)
    c.drawCentredString(cx, PAGE_H / 2 + 30, ar("حلٌّ متكامل للتجارة الإلكترونية"))
    c.drawCentredString(cx, PAGE_H / 2 - 5, ar("مصمّم بعناية ليمنحك القوة والمرونة والاحترافية"))
    
    # CTA
    c.setFillColor(BURGUNDY)
    c.roundRect(cx - 150, PAGE_H / 2 - 80, 300, 45, 8, fill=1, stroke=0)
    c.setFont("ArialBold", 16)
    c.setFillColor(WHITE)
    c.drawCentredString(cx, PAGE_H / 2 - 64, ar("تواصل معنا الآن"))
    
    # Contact details
    y = PAGE_H / 2 - 130
    c.setFont("Arial", 12)
    c.setFillColor(HexColor('#BBBBBB'))
    c.drawCentredString(cx, y, "info@kingmalsoft.com")
    c.drawCentredString(cx, y - 25, "+967 772 235 595  |  +967 774 358 335")
    c.setFont("ArialBold", 11)
    c.setFillColor(ACCENT_GOLD)
    c.drawCentredString(cx, y - 55, ar("م/ زكريا الماوري"))
    
    # Bottom accent
    c.setFillColor(BURGUNDY)
    c.rect(0, 0, PAGE_W, 4, fill=1, stroke=0)
    c.setFillColor(ACCENT_GOLD)
    c.rect(PAGE_W * 0.35, 6, PAGE_W * 0.3, 2, fill=1, stroke=0)


# ============================================================
# MAIN GENERATOR
# ============================================================
def generate_brochure():
    output_path = os.path.join(os.path.dirname(__file__), "KingMalSoft_Brochure_v2.pdf")
    
    registered = register_fonts()
    print(f"Registered fonts: {registered}")
    
    if "ArialBold" not in registered:
        print("WARNING: ArialBold not found, falling back...")
        if "TahomaBold" in registered:
            global ArialBold
            # Use available font
    
    c = canvas.Canvas(output_path, pagesize=(PAGE_W, PAGE_H))
    c.setTitle("King Mal Soft - E-Commerce Platform Brochure")
    c.setAuthor("King Mal Soft")
    c.setSubject("Professional E-Commerce Platform")
    
    pages = [
        page_cover,
        page_intro,
        page_vision,
        page_features_1,
        page_features_2,
        page_ux,
        page_dashboard,
        page_commercial_value,
        page_technical,
        page_differentiators,
        page_closing,
    ]
    
    for i, page_func in enumerate(pages):
        print(f"Generating page {i + 1}/{len(pages)}: {page_func.__doc__}")
        page_func(c)
        if i < len(pages) - 1:
            c.showPage()
    
    c.save()
    print(f"\n[OK] Brochure generated successfully: {output_path}")
    print(f"   Pages: {len(pages)}")
    return output_path


if __name__ == "__main__":
    generate_brochure()
