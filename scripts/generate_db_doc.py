# -*- coding: utf-8 -*-
"""Generates the database design HTML document."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import Base
import app.modules.auth.models
import app.modules.store.models
import app.modules.customers.models
import app.modules.catalog.models
import app.modules.inventory.models
import app.modules.sales.models
import app.modules.marketing.models
import app.modules.settings.models
import app.modules.payments.models
import app.modules.logistics.models
import app.modules.zatca.models

OUTPUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "تصميم_قاعدة_البيانات.html")

TABLE_NAMES_AR = {
    "users":"المستخدمون","work_groups":"مجموعات العمل","security_settings":"إعدادات الأمان",
    "analytics":"التحليلات","categories":"الفئات","products":"المنتجات",
    "product_variants":"متغيرات المنتجات","product_images":"صور المنتجات",
    "product_options":"خيارات المنتجات","attributes":"السمات","attribute_values":"قيم السمات",
    "product_reviews":"تقييمات المنتجات","product_questions":"أسئلة المنتجات",
    "stock_notifications":"إشعارات المخزون","stock_notification_settings":"إعدادات إشعارات المخزون",
    "custom_field_definitions":"تعريفات الحقول المخصصة","product_custom_field_values":"قيم الحقول المخصصة",
    "customers":"العملاء","customer_groups":"مجموعات العملاء","customer_wishlist":"قائمة الأمنيات",
    "customer_addresses":"عناوين العملاء","password_reset_tokens":"رموز إعادة التعيين",
    "orders":"الطلبات","order_items":"عناصر الطلبات","order_status_history":"سجل حالات الطلب",
    "abandoned_carts":"السلات المتروكة","shipping_addresses":"عناوين الشحن",
    "warehouses":"المستودعات","inventory_items":"عناصر المخزون","stock_movements":"حركات المخزون",
    "transfer_requests":"طلبات النقل","stock_takings":"الجرد","stock_taking_items":"عناصر الجرد",
    "shipping_companies":"شركات الشحن","shipping_zones":"مناطق الشحن",
    "shipping_zone_companies":"شركات مناطق الشحن","shipping_methods":"طرق الشحن",
    "shipping_method_companies":"شركات طرق الشحن","shipping_method_zones":"مناطق طرق الشحن",
    "shipping_settings":"إعدادات الشحن","free_shipping_rules":"قواعد الشحن المجاني",
    "shipping_rates":"أسعار الشحن","drivers":"السائقون","order_assignments":"تعيينات الطلبات",
    "shipments":"الشحنات","shipment_status_history":"سجل حالات الشحن",
    "logistics_notification_templates":"قوالب إشعارات اللوجستيات",
    "logistics_notification_logs":"سجلات إشعارات اللوجستيات",
    "loyalty_config":"إعدادات الولاء","loyalty_redemption_rules":"قواعد الاستبدال",
    "loyalty_point_transactions":"معاملات النقاط",
    "coupons":"القسائم","coupon_categories":"فئات القسائم","coupon_products":"منتجات القسائم",
    "bundle_offers":"عروض الباقات","bundle_trigger_products":"منتجات تفعيل الباقات",
    "bundle_trigger_categories":"فئات تفعيل الباقات","bundle_reward_products":"منتجات مكافآت الباقات",
    "automatic_discounts":"الخصومات التلقائية","affiliates":"المسوقون بالعمولة",
    "campaigns":"الحملات","messaging_wallets":"محافظ الرسائل","wallet_transactions":"معاملات المحفظة",
    "message_logs":"سجلات الرسائل",
    "payment_gateways":"بوابات الدفع","payment_transactions":"معاملات الدفع",
    "payment_bank_accounts":"حسابات بنكية","payment_settings":"إعدادات الدفع",
    "payment_links":"روابط الدفع",
    "store_settings":"إعدادات المتجر","notification_templates":"قوالب الإشعارات",
    "legal_pages":"الصفحات القانونية","payment_configs":"إعدادات بوابات الدفع",
    "shipping_rules":"قواعد الشحن","store_languages":"لغات المتجر","store_currencies":"عملات المتجر",
    "checkout_configs":"إعدادات الدفع","gifting_configs":"إعدادات الإهداء",
    "invoice_configs":"إعدادات الفواتير","order_settings":"إعدادات الطلبات",
    "product_settings":"إعدادات المنتجات","shipping_constraints":"قيود الشحن",
    "shipping_constraint_conditions":"شروط قيود الشحن","payment_constraints":"قيود الدفع",
    "payment_constraint_conditions":"شروط قيود الدفع","country_taxes":"ضرائب الدول",
    "menu_items":"عناصر القائمة","custom_fields":"الحقول المخصصة",
    "custom_field_values":"قيم الحقول المخصصة","order_notification_settings":"إعدادات إشعارات الطلبات",
    "abandoned_cart_configs":"إعدادات السلات المتروكة","review_request_configs":"إعدادات طلب التقييم",
    "business_hours":"ساعات العمل","store_holidays":"عطلات المتجر",
    "api_tokens":"رموز API","export_jobs":"مهام التصدير","audit_logs":"سجلات التدقيق",
    "store_domains":"نطاقات المتجر","landing_templates":"قوالب الصفحات","landing_pages":"صفحات الهبوط",
    "static_pages":"الصفحات الثابتة","faqs":"الأسئلة الشائعة","zatca_configs":"إعدادات زاتكا",
}

def col_type_str(col):
    try: return str(col.type)
    except: return "N/A"

def generate():
    meta = Base.metadata
    tables = sorted(meta.tables.values(), key=lambda t: t.name)
    total_tables = len(tables)
    total_fks = sum(len(t.foreign_keys) for t in tables)

    html = []
    h = html.append

    h('<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8">')
    h('<title>وثيقة تصميم قاعدة البيانات</title>')
    h('<style>')
    h('''
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@300;400;500;700;800&display=swap');
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Tajawal',sans-serif;background:#f8f9fa;color:#1a1a2e;line-height:1.8;direction:rtl}
@media print{body{background:#fff} .no-print{display:none!important} .page-break{page-break-before:always}}
.cover{min-height:100vh;display:flex;align-items:center;justify-content:center;background:linear-gradient(135deg,#0f0c29,#302b63,#24243e);color:#fff;text-align:center;page-break-after:always}
.cover h1{font-size:2.8rem;font-weight:800;margin-bottom:1rem;text-shadow:0 4px 20px rgba(0,0,0,.3)}
.cover h2{font-size:1.4rem;font-weight:300;opacity:.85;margin-bottom:2rem}
.cover .meta{font-size:1rem;opacity:.7;line-height:2}
.container{max-width:1100px;margin:0 auto;padding:2rem}
.section{background:#fff;border-radius:16px;padding:2rem;margin:2rem 0;box-shadow:0 4px 24px rgba(0,0,0,.06);page-break-inside:avoid}
.section h2{font-size:1.6rem;color:#302b63;border-bottom:3px solid #6c63ff;padding-bottom:.5rem;margin-bottom:1.5rem}
.section h3{font-size:1.2rem;color:#24243e;margin:1.5rem 0 .8rem;padding-right:.5rem;border-right:4px solid #6c63ff}
table{width:100%;border-collapse:collapse;margin:1rem 0;font-size:.85rem}
th{background:#302b63;color:#fff;padding:10px 12px;text-align:right;font-weight:500}
td{padding:8px 12px;border-bottom:1px solid #e9ecef}
tr:nth-child(even){background:#f8f9fa}
tr:hover{background:#e8e6ff}
.pk{color:#e74c3c;font-weight:700}
.fk{color:#2980b9;font-weight:500}
.badge{display:inline-block;padding:2px 8px;border-radius:12px;font-size:.75rem;font-weight:500}
.badge-pk{background:#fde8e8;color:#c0392b}
.badge-fk{background:#d6eaf8;color:#2471a3}
.badge-idx{background:#d5f5e3;color:#1e8449}
.overview-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:1rem}
.stat-card{background:linear-gradient(135deg,#6c63ff,#302b63);color:#fff;padding:1.5rem;border-radius:12px;text-align:center}
.stat-card .num{font-size:2.2rem;font-weight:800}
.stat-card .label{font-size:.9rem;opacity:.85}
.rel-card{background:#f8f9fa;border-radius:8px;padding:1rem;margin:.5rem 0;border-right:4px solid #6c63ff}
.br-card{background:#fff8f0;border-radius:8px;padding:1rem;margin:.5rem 0;border-right:4px solid #e67e22}
.br-id{font-weight:700;color:#e67e22;margin-left:.5rem}
pre{background:#1a1a2e;color:#a8e6cf;padding:1.5rem;border-radius:8px;overflow-x:auto;font-size:.8rem;line-height:1.6;direction:ltr;text-align:left}
.toc{columns:2;column-gap:2rem}
.toc a{text-decoration:none;color:#302b63;display:block;padding:4px 0}
.toc a:hover{color:#6c63ff}
''')
    h('</style></head><body>')

    # Cover
    h('<div class="cover"><div>')
    h('<div style="font-size:4rem;margin-bottom:1rem">🗄️</div>')
    h('<h1>وثيقة تصميم قاعدة البيانات</h1>')
    h('<h2>منصة التجارة الإلكترونية</h2>')
    h('<div class="meta">الإصدار: 1.0<br>التاريخ: 2026-03-05<br>الحالة: إنتاج</div>')
    h('</div></div>')

    h('<div class="container">')

    # Section 1: Overview
    h('<div class="section"><h2>📊 القسم 1: نظرة عامة على المشروع</h2>')
    h(f'''<table><tr><th>البند</th><th>التفاصيل</th></tr>
<tr><td>اسم المشروع</td><td>منصة التجارة الإلكترونية</td></tr>
<tr><td>وصف المشروع</td><td>متجر إلكتروني متكامل يدعم إدارة المنتجات والطلبات والعملاء والشحن والدفع</td></tr>
<tr><td>إطار التطوير</td><td>FastAPI + SQLAlchemy (Async)</td></tr>
<tr><td>نظام إدارة قواعد البيانات</td><td>SQLite (تطوير) / PostgreSQL (إنتاج)</td></tr>
<tr><td>لغة البرمجة</td><td>Python 3.13</td></tr>
<tr><td>إجمالي عدد الجداول</td><td><strong>{total_tables}</strong></td></tr>
<tr><td>إجمالي عدد المفاتيح الأجنبية</td><td><strong>{total_fks}</strong></td></tr>
</table>''')
    h('<div class="overview-grid">')
    h(f'<div class="stat-card"><div class="num">{total_tables}</div><div class="label">جدول</div></div>')
    h(f'<div class="stat-card"><div class="num">{total_fks}</div><div class="label">علاقة (مفتاح أجنبي)</div></div>')
    h('<div class="stat-card"><div class="num">12</div><div class="label">وحدة (Module)</div></div>')
    h('</div></div>')

    # Section 2: Entities
    h('<div class="section page-break"><h2>📋 القسم 2: الكيانات والخصائص</h2>')
    for tbl in tables:
        ar_name = TABLE_NAMES_AR.get(tbl.name, tbl.name)
        pk_cols = {c.name for c in tbl.primary_key.columns}
        fk_map = {}
        for fk in tbl.foreign_keys:
            fk_map[fk.parent.name] = str(fk.column)
        indexed = set()
        for idx in tbl.indexes:
            for c in idx.columns:
                indexed.add(c.name)

        h(f'<h3>🔹 {ar_name} ({tbl.name})</h3>')
        h('<table><tr><th>العمود</th><th>النوع</th><th>NULL</th><th>الافتراضي</th><th>ملاحظات</th></tr>')
        for col in tbl.columns:
            badges = []
            if col.name in pk_cols:
                badges.append('<span class="badge badge-pk">PK 🔑</span>')
            if col.name in fk_map:
                badges.append(f'<span class="badge badge-fk">FK → {fk_map[col.name]}</span>')
            if col.name in indexed:
                badges.append('<span class="badge badge-idx">IDX</span>')
            nullable = "✅" if col.nullable else "❌"
            default_val = str(col.default.arg) if col.default and hasattr(col.default, 'arg') and col.default.arg is not None else (str(col.server_default.arg) if col.server_default and hasattr(col.server_default, 'arg') else "-")
            if len(default_val) > 30:
                default_val = default_val[:30] + "..."
            h(f'<tr><td><strong>{col.name}</strong></td><td>{col_type_str(col)}</td><td>{nullable}</td><td>{default_val}</td><td>{" ".join(badges)}</td></tr>')
        h('</table>')
    h('</div>')

    # Section 3: Business Rules
    h('<div class="section page-break"><h2>⚖️ القسم 3: قواعد العمل</h2>')
    rules = [
        ("BR-001","يجب أن ينتمي المنتج إلى فئة واحدة على الأقل","products.category_id → categories"),
        ("BR-002","يجب أن يحتوي الطلب على عنصر واحد على الأقل","orders → order_items (cascade)"),
        ("BR-003","يمكن للعميل امتلاك عناوين متعددة، لكن عنوان افتراضي واحد فقط","customer_addresses.is_default"),
        ("BR-004","لا يمكن استخدام القسيمة بعد تاريخ انتهاء صلاحيتها","coupons.valid_until"),
        ("BR-005","لا يمكن أن تقل كمية المخزون عن الصفر","product_variants.quantity >= 0"),
        ("BR-006","حالة الطلب: جديد ← قيد المعالجة ← جاهز ← شحن ← مكتمل","OrderStatus Enum"),
        ("BR-007","لا يمكن إلا للمستخدمين الموثقين تقديم الطلبات","orders.customer_id (FK)"),
        ("BR-008","يجب أن يكون سعر المنتج أكبر من الصفر","product_variants.price > 0"),
        ("BR-009","رمز SKU للمتغير يجب أن يكون فريداً","product_variants.sku (UNIQUE)"),
        ("BR-010","البريد الإلكتروني واسم المستخدم فريدان لكل مستخدم","users.email, users.username (UNIQUE)"),
        ("BR-011","كل طلب يرتبط بعنوان شحن واحد فقط","shipping_addresses.order_id (UNIQUE)"),
        ("BR-012","القسيمة لها حد أقصى للاستخدام الكلي ولكل مستخدم","coupons.usage_limit, usage_limit_per_user"),
        ("BR-013","الشحنة تتبع مسار حالات محدد","Shipment status flow"),
        ("BR-014","المخزون يُتتبع لكل متغير في كل مستودع","inventory_items (variant_id + warehouse_id UNIQUE)"),
        ("BR-015","نقاط الولاء تنتهي بعد فترة محددة","loyalty_config.points_expiry_days"),
        ("BR-016","لا يمكن حذف فئة تحتوي على منتجات فعلية","categories → products (FK)"),
        ("BR-017","الدفعة المالية مرتبطة بطلب وعميل","payment_transactions (order_id + customer_id)"),
        ("BR-018","صورة رئيسية واحدة فقط لكل منتج","product_images.is_main"),
        ("BR-019","المتجر يدعم عملات ولغات متعددة مع واحدة افتراضية","is_default constraint"),
        ("BR-020","البيانات الحساسة (مفاتيح API) مشفرة في قاعدة البيانات","encryption at rest"),
    ]
    for rid, desc, ref in rules:
        h(f'<div class="br-card"><span class="br-id">{rid}</span> {desc}<br><small style="color:#888">المرجع: {ref}</small></div>')
    h('</div>')

    # Section 4: Relationships
    h('<div class="section page-break"><h2>🔗 القسم 4: العلاقات</h2>')
    h('<table><tr><th>الكيان أ</th><th>العلاقة</th><th>الكيان ب</th><th>العددية</th><th>سلوك الحذف</th></tr>')
    rels = [
        ("users","ينتمي إلى","work_groups","N:1","SET NULL"),
        ("users","يملك","security_settings","1:1","CASCADE"),
        ("categories","أب لـ","categories","1:N","CASCADE"),
        ("categories","تحتوي على","products","1:N","SET NULL"),
        ("products","يملك","product_variants","1:N","CASCADE"),
        ("products","يملك","product_images","1:N","CASCADE"),
        ("products","يملك","product_options","1:N","CASCADE"),
        ("products","يملك","product_reviews","1:N","CASCADE"),
        ("products","يملك","product_questions","1:N","CASCADE"),
        ("customers","يقدم","orders","1:N","RESTRICT"),
        ("customers","يملك","customer_addresses","1:N","CASCADE"),
        ("customers","يملك","abandoned_carts","1:N","CASCADE"),
        ("orders","يحتوي على","order_items","1:N","CASCADE"),
        ("orders","يملك","shipping_addresses","1:1","CASCADE"),
        ("orders","يملك","order_status_history","1:N","CASCADE"),
        ("orders","يملك","shipments","1:N","RESTRICT"),
        ("orders","يملك","payment_transactions","1:N","RESTRICT"),
        ("order_items","يشير إلى","product_variants","N:1","RESTRICT"),
        ("warehouses","يحتوي على","inventory_items","1:N","CASCADE"),
        ("product_variants","يوجد في","inventory_items","1:N","CASCADE"),
        ("shipping_companies","تملك","shipping_rates","1:N","CASCADE"),
        ("shipping_zones","تملك","shipping_rates","1:N","CASCADE"),
        ("shipping_companies","ترتبط بـ","shipping_zones","M:N","CASCADE"),
        ("shipping_methods","ترتبط بـ","shipping_companies","M:N","CASCADE"),
        ("shipping_methods","ترتبط بـ","shipping_zones","M:N","CASCADE"),
        ("drivers","يُعين لـ","order_assignments","1:N","CASCADE"),
        ("coupons","ترتبط بـ","categories","M:N","CASCADE"),
        ("coupons","ترتبط بـ","products","M:N","CASCADE"),
        ("customers","يملك","loyalty_point_transactions","1:N","RESTRICT"),
        ("campaigns","تستهدف","customer_groups","N:1","SET NULL"),
        ("messaging_wallets","تملك","wallet_transactions","1:N","CASCADE"),
        ("affiliates","يرتبط بـ","users","N:1","SET NULL"),
    ]
    for a, rel, b, card, delete in rels:
        a_ar = TABLE_NAMES_AR.get(a, a)
        b_ar = TABLE_NAMES_AR.get(b, b)
        h(f'<tr><td>{a_ar}<br><small>({a})</small></td><td>{rel}</td><td>{b_ar}<br><small>({b})</small></td><td><strong>{card}</strong></td><td>{delete}</td></tr>')
    h('</table></div>')

    # Section 5: Design Stages
    h('<div class="section page-break"><h2>🏗️ القسم 5: مراحل تصميم قاعدة البيانات</h2>')

    # 5.1 Conceptual
    h('<h3>5.1 التصميم المفاهيمي (Conceptual Design)</h3>')
    h('<p>المخطط المفاهيمي يوضح الكيانات الرئيسية وعلاقاتها على مستوى عالٍ:</p>')
    h('<pre>')
    h('''
    ┌──────────┐     1:N     ┌──────────┐     1:N     ┌───────────────┐
    │ الفئات   │◄───────────│ المنتجات │────────────►│ متغيرات       │
    │Categories│             │ Products │             │ ProductVariants│
    └──────────┘             └────┬─────┘             └───────┬───────┘
                                  │ 1:N                       │ N:1
                             ┌────▼─────┐             ┌───────▼───────┐
                             │  الصور   │             │ عناصر المخزون │
                             │  Images  │             │ InventoryItems│
                             └──────────┘             └───────┬───────┘
                                                              │ N:1
    ┌──────────┐     1:N     ┌──────────┐             ┌───────▼───────┐
    │ العملاء  │────────────►│ الطلبات  │             │  المستودعات   │
    │Customers │             │  Orders  │             │  Warehouses   │
    └──────────┘             └────┬─────┘             └───────────────┘
                                  │ 1:N
                             ┌────▼─────┐     N:1     ┌───────────────┐
                             │  عناصر   │────────────►│  متغيرات      │
                             │OrderItems│             │  المنتجات     │
                             └──────────┘             └───────────────┘

    ┌──────────┐   M:N   ┌───────────┐   M:N   ┌─────────────┐
    │ شركات   │◄───────►│  مناطق   │◄───────►│ طرق الشحن  │
    │ الشحن   │         │  الشحن   │         │  Methods    │
    └──────────┘         └───────────┘         └─────────────┘
''')
    h('</pre>')

    # 5.2 Logical
    h('<h3>5.2 التصميم المنطقي (Logical Design)</h3>')
    h('<p><strong>مستوى التطبيع:</strong> 3NF (الشكل العادي الثالث) - جميع الجداول محققة للشروط التالية:</p>')
    h('<ul><li><strong>1NF:</strong> كل عمود يحتوي على قيمة ذرية واحدة (ما عدا أعمدة JSON المستخدمة للمرونة)</li>')
    h('<li><strong>2NF:</strong> كل عمود غير مفتاحي يعتمد كلياً على المفتاح الأساسي</li>')
    h('<li><strong>3NF:</strong> لا يوجد اعتماد انتقالي بين الأعمدة غير المفتاحية</li></ul>')
    h('<p><strong>قرارات إلغاء التطبيع:</strong></p>')
    h('<ul><li>استخدام أعمدة JSON لتخزين الإعدادات المرنة (مثل sales_channels, permissions)</li>')
    h('<li>تخزين اسم المنتج في صفحات الهبوط (product_name) لتجنب JOIN إضافي</li>')
    h('<li>تخزين عدد الطلبات الكلي في جدول العملاء (total_orders) كـ denormalized counter</li></ul>')
    h('<p><strong>النموذج العلائقي (ترميز مختصر للجداول الرئيسية):</strong></p>')
    h('<pre>')
    h('users (PK: id, username, email, password_hash, role, FK: group_id → work_groups)')
    h('categories (PK: id, name, slug, FK: parent_id → categories)')
    h('products (PK: id, name, slug, FK: category_id → categories)')
    h('product_variants (PK: id, sku, price, quantity, FK: product_id → products)')
    h('customers (PK: id, name, email, FK: group_id → customer_groups)')
    h('orders (PK: id, status, total_amount, FK: customer_id → customers, FK: affiliate_id → affiliates)')
    h('order_items (PK: id, quantity, unit_price, FK: order_id → orders, FK: variant_id → product_variants)')
    h('inventory_items (PK: id, quantity, FK: variant_id → product_variants, FK: warehouse_id → warehouses)')
    h('shipments (PK: id, tracking_number, FK: order_id, FK: company_id, FK: method_id, FK: zone_id)')
    h('coupons (PK: id, code, discount_type, value, valid_from, valid_until)')
    h('</pre>')

    # 5.3 Relational Schema
    h('<h3>5.3 المخطط العلائقي (Relational Schema)</h3>')
    for tbl in tables[:15]:  # Show first 15 key tables in ASCII format
        ar = TABLE_NAMES_AR.get(tbl.name, tbl.name)
        pk_cols = {c.name for c in tbl.primary_key.columns}
        h(f'<pre>┌{"─"*50}┐\n│ {ar} ({tbl.name}){" "*(48-len(ar)-len(tbl.name)-3)}│\n├{"─"*50}┤')
        for col in tbl.columns:
            icon = "🔑" if col.name in pk_cols else "  "
            fk_str = ""
            for fk in col.foreign_keys:
                fk_str = f" → {fk.column}"
            line = f"│ {icon} {col.name}: {col_type_str(col)}{fk_str}"
            line += " "*(51-len(line)) + "│"
            h(line)
        h(f'└{"─"*50}┘</pre>')

    # 5.4 Physical
    h('<h3>5.4 التصميم المادي (Physical Design)</h3>')
    h('<p><strong>محرك التخزين:</strong> InnoDB (PostgreSQL للإنتاج) - يدعم المعاملات والمفاتيح الأجنبية</p>')
    h('<p><strong>ترميز الأحرف:</strong> utf8mb4 (لدعم اللغة العربية والإيموجي)</p>')
    h('<p><strong>استراتيجية الفهرسة:</strong></p>')
    h('<ul><li>فهرس على كل مفتاح أجنبي (تلقائي)</li>')
    h('<li>فهرس فريد على: users.email, users.username, products.slug, categories.slug, product_variants.sku</li>')
    h('<li>فهرس على أعمدة البحث المتكررة: products.status, orders.status, products.name</li></ul>')
    h('<p><strong>عبارات SQL CREATE TABLE (أمثلة رئيسية):</strong></p>')

    for tname in ['users','products','product_variants','orders','order_items','customers']:
        tbl = meta.tables.get(tname)
        if tbl is None: continue
        h(f'<pre>CREATE TABLE {tbl.name} (')
        col_defs = []
        for col in tbl.columns:
            parts = f"    {col.name} {col_type_str(col)}"
            if not col.nullable: parts += " NOT NULL"
            if col.primary_key: parts += " PRIMARY KEY"
            if col.unique: parts += " UNIQUE"
            col_defs.append(parts)
        for fk in tbl.foreign_keys:
            col_defs.append(f"    FOREIGN KEY ({fk.parent.name}) REFERENCES {fk.column.table.name}({fk.column.name})")
        h(',\n'.join(col_defs))
        h(') ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;</pre>')

    h('</div>')

    # Migration Guide Section
    h('<div class="section page-break"><h2>🚀 دليل الترحيل (Migration Guide)</h2>')
    h('''<h3>ما هو الترحيل (Migration)؟</h3>
<p>الترحيل هو عملية نقل <strong>هيكل</strong> قاعدة البيانات (الجداول والأعمدة والعلاقات) من بيئة إلى أخرى بشكل منظم وآمن. بدلاً من إعادة إنشاء كل شيء يدوياً، نستخدم أداة <strong>Alembic</strong> التي تتتبع التغييرات وتطبقها تلقائياً.</p>
<h3>لماذا نحتاج الترحيل؟</h3>
<ul>
<li>🔄 <strong>تتبع التغييرات:</strong> كل تعديل على الهيكل يُسجل في ملف مرقم</li>
<li>⏪ <strong>إمكانية التراجع:</strong> يمكن الرجوع لأي حالة سابقة</li>
<li>👥 <strong>عمل الفريق:</strong> يمكن لعدة مطورين العمل دون تعارض</li>
<li>🚀 <strong>النشر الآمن:</strong> تطبيق التحديثات على سيرفر الإنتاج بثقة</li>
</ul>
<h3>الخطوات التفصيلية للترحيل</h3>
<h4>1. تثبيت Alembic</h4>
<pre>pip install alembic</pre>
<h4>2. تهيئة Alembic في المشروع</h4>
<pre>cd d:\\Store
alembic init alembic</pre>
<h4>3. تعديل ملف alembic.ini</h4>
<pre># في ملف alembic.ini، عدّل سطر sqlalchemy.url:
sqlalchemy.url = postgresql+asyncpg://USER:PASSWORD@HOST:5432/store_db</pre>
<h4>4. تعديل ملف alembic/env.py</h4>
<pre>
# أضف في أعلى الملف:
from app.core.database import Base
import app.modules.auth.models
import app.modules.catalog.models
import app.modules.customers.models
import app.modules.sales.models
import app.modules.inventory.models
import app.modules.logistics.models
import app.modules.marketing.models
import app.modules.payments.models
import app.modules.settings.models
import app.modules.store.models
import app.modules.loyalty.models
import app.modules.zatca.models

# عدّل target_metadata:
target_metadata = Base.metadata
</pre>
<h4>5. إنشاء أول ترحيل</h4>
<pre>alembic revision --autogenerate -m "Initial schema"</pre>
<h4>6. تطبيق الترحيل على سيرفر الإنتاج</h4>
<pre># تعيين متغير البيئة
set DATABASE_URL=postgresql+asyncpg://USER:PASS@server:5432/store_db

# تطبيق جميع الترحيلات
alembic upgrade head</pre>
<h4>7. قائمة مراجعة الرفع على السيرفر</h4>
<table>
<tr><th>✅</th><th>المهمة</th></tr>
<tr><td>☐</td><td>تشغيل سكريبت reset_database.py لتنظيف البيانات الاختبارية</td></tr>
<tr><td>☐</td><td>تغيير SECRET_KEY في security.py إلى مفتاح قوي وعشوائي</td></tr>
<tr><td>☐</td><td>تعيين DATABASE_URL لقاعدة بيانات PostgreSQL</td></tr>
<tr><td>☐</td><td>تشغيل alembic upgrade head على سيرفر الإنتاج</td></tr>
<tr><td>☐</td><td>تغيير كلمة مرور المدير الافتراضية (admin123)</td></tr>
<tr><td>☐</td><td>تثبيت asyncpg بدلاً من aiosqlite</td></tr>
<tr><td>☐</td><td>إعداد النسخ الاحتياطي التلقائي</td></tr>
<tr><td>☐</td><td>تفعيل HTTPS/SSL</td></tr>
</table>
</div>''')

    h('</div></body></html>')

    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8") as f:
        f.write("\n".join(html))
    print(f"✅ Document generated: {OUTPUT}")

if __name__ == "__main__":
    generate()
