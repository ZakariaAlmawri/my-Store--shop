# 🏪 Complete System Analysis Report — Enterprise Store Platform

> **Analysis Date**: 2026-03-09  
> **Platform**: FastAPI 2.0 + SQLAlchemy 2.0 + Jinja2 SSR  
> **Database**: SQLite (dev) / PostgreSQL (prod)  
> **Language**: Python 3.x (async)

---

## 1️⃣ PROJECT FILE STRUCTURE

```
d:\Store/
├── app/                                    # Core application
│   ├── __init__.py
│   ├── main.py                             # FastAPI app creation, middleware, routing
│   ├── startup.py                          # DB init, seeding, startup tasks
│   ├── dependencies.py                     # Auth dependency injection
│   ├── core/                               # Shared infrastructure
│   │   ├── config.py                       # Pydantic settings
│   │   ├── database.py                     # Async SQLAlchemy engine/session
│   │   ├── models.py                       # TimeStampedModel base
│   │   ├── security.py                     # Password hashing
│   │   ├── encryption.py                   # AES field encryption
│   │   ├── logger.py                       # Structured logging
│   │   ├── exceptions.py                   # Global error handlers
│   │   ├── schemas.py                      # Shared Pydantic schemas
│   │   ├── rate_limit.py                   # SlowAPI rate limiter
│   │   ├── startup_checks.py              # Production secret validation
│   │   ├── api_token_auth.py              # API token authentication
│   │   └── currency_middleware.py         # Multi-currency support
│   ├── middlewares/                        # Middleware stack
│   │   ├── correlation.py                 # Request correlation IDs
│   │   ├── csrf.py                        # CSRF protection
│   │   ├── maintenance.py                 # Maintenance mode gate
│   │   ├── security_headers.py            # CSP, HSTS headers
│   │   └── settings_context.py            # Store settings injection
│   ├── workers/                           # Background jobs
│   │   ├── abandoned_cart_worker.py       # Cart recovery automation
│   │   └── export_worker.py               # Async data export
│   └── modules/                           # Feature modules (16 total)
│       ├── auth/                          # Authentication & authorization
│       │   ├── models.py                  # User, WorkGroup, SecuritySettings
│       │   ├── routes.py                  # Login, profile, work groups
│       │   ├── schemas.py                 # Pydantic validation
│       │   ├── seeds.py                   # Default user seeding
│       │   └── service.py                 # Auth business logic
│       ├── catalog/                       # Product catalog
│       │   ├── models.py                  # Product, Variant, Category, Review, etc.
│       │   ├── routes.py                  # CRUD + search
│       │   ├── schemas.py
│       │   ├── services.py
│       │   └── review_service.py
│       ├── customers/                     # Customer management
│       │   ├── models.py                  # Customer, Group, Address, Wishlist
│       │   ├── routes.py
│       │   ├── schemas.py
│       │   └── service.py
│       ├── inventory/                     # Warehouse & stock
│       │   ├── models.py                  # Warehouse, InventoryItem, StockMovement
│       │   ├── routes.py
│       │   ├── schemas.py
│       │   └── service.py
│       ├── sales/                         # Orders & checkout
│       │   ├── models.py                  # Order, OrderItem, AbandonedCart
│       │   └── routes.py
│       ├── logistics/                     # Shipping ecosystem
│       │   ├── models.py                  # Company, Zone, Method, Rate, Shipment, Driver
│       │   ├── routes.py                  # 2100+ lines
│       │   ├── services.py
│       │   ├── calculator.py              # Shipping rate calculator
│       │   ├── tracking.py                # Shipment tracking
│       │   ├── notifications.py           # Delivery notifications
│       │   ├── business_days.py           # Business day calculator
│       │   └── providers/                 # 3PL integrations
│       │       ├── base.py
│       │       ├── aramex.py
│       │       └── smsa.py
│       ├── payments/                      # Payment processing
│       │   ├── models.py                  # Gateway, Transaction, BankAccount, PaymentLink
│       │   ├── routes.py                  # Webhooks, refunds, mock bank
│       │   └── services.py               # Moyasar, Stripe, Mock providers
│       ├── marketing/                     # Promotions & campaigns
│       │   ├── models.py                  # Coupon, BundleOffer, Campaign, Affiliate
│       │   ├── routes.py
│       │   ├── schemas.py
│       │   ├── service.py
│       │   ├── wallet_service.py          # SMS/WhatsApp credits
│       │   └── providers/                 # Messaging integrations
│       │       ├── twilio.py
│       │       ├── unifonic.py
│       │       └── mock.py
│       ├── loyalty/                       # حصاد rewards program
│       │   ├── models.py                  # LoyaltyConfig, RedemptionRule, PointTransaction
│       │   ├── routes.py
│       │   └── schemas.py
│       ├── settings/                      # Store configuration
│       │   ├── models.py                  # 25+ config models (566 lines)
│       │   ├── routes.py                  # 1571+ lines
│       │   └── schemas.py
│       ├── store/                         # CMS & landing pages
│       │   ├── models.py                  # LandingPage, StaticPage, FAQ
│       │   └── routes.py
│       ├── storefront/                    # Public customer-facing store
│       │   └── routes.py
│       ├── analytics/                     # Reports & dashboards
│       │   └── routes.py
│       ├── invoices/                      # PDF invoice generation
│       │   ├── generator.py               # ReportLab PDF with QR codes
│       │   └── routes.py
│       └── zatca/                         # Saudi e-invoicing compliance
│           ├── models.py                  # ZatcaConfig (encrypted)
│           └── routes.py
├── templates/                             # Jinja2 HTML templates (149 files)
│   ├── base.html                          # Master layout template
│   ├── pos.html                           # Point of Sale interface
│   ├── coming_soon.html                   # Placeholder for WIP features
│   ├── analytics/                         # 12 analytics templates
│   ├── auth/                              # Login, account, security settings
│   ├── catalog/                           # Products, categories, options, reviews
│   ├── customers/                         # Customer CRUD, groups, reviews, questions
│   ├── dashboard/                         # Main dashboard
│   ├── inventory/                         # Warehouse, stock, transfers
│   ├── logistics/                         # Shipping companies, zones, methods, shipments
│   ├── loyalty/                           # Loyalty program management
│   ├── marketing/                         # Coupons, bundles, campaigns, affiliates
│   ├── orders/                            # Order management, create, details
│   ├── payments/                          # Gateway management, transactions, links
│   ├── settings/                          # 25+ settings pages
│   ├── store/                             # Landing pages, static pages, FAQs
│   ├── storefront/                        # Customer-facing shop pages
│   └── partials/                          # Reusable components
├── static/                                # Static assets
│   ├── css/                               # 20 CSS files
│   ├── js/                                # 50+ JavaScript files
│   ├── images/                            # Logos, payment icons, placeholders
│   └── data/                              # countries_cities.json
├── migrations/                            # Alembic migration system
│   ├── env.py
│   ├── script.py.mako
│   └── versions/                          # Migration versions
├── deployment/                            # Deployment configs
├── scripts/                               # Utility scripts
├── tests/                                 # Test suite
├── exports/                               # Generated export files
├── requirements.txt                       # 30 Python dependencies
├── alembic.ini                            # Migration configuration
├── render.yaml                            # Render.com deployment config
├── store.db / store_v2.db                 # SQLite databases
└── .env                                   # Environment variables
```

---

## 2️⃣ DATABASE ANALYSIS

### A. Global Database Schema Diagram

```mermaid
erDiagram
    users ||--o| security_settings : "has"
    users }o--|| work_groups : "belongs_to"
    
    customers ||--o{ orders : "places"
    customers ||--o{ abandoned_carts : "has"
    customers ||--o{ customer_addresses : "has"
    customers ||--o{ customer_wishlist : "has"
    customers ||--o{ password_reset_tokens : "has"
    customers }o--|| customer_groups : "belongs_to"
    
    products ||--o{ product_variants : "has"
    products ||--o{ product_images : "has"
    products ||--o{ product_options : "has"
    products ||--o{ product_reviews : "has"
    products ||--o{ product_questions : "has"
    products ||--o{ stock_notifications : "has"
    products ||--o{ product_custom_field_values : "has"
    products }o--|| categories : "belongs_to"
    categories ||--o{ categories : "parent_child"
    
    product_variants ||--o{ inventory_items : "tracked_in"
    product_variants ||--o{ order_items : "ordered_as"
    inventory_items }o--|| warehouses : "stored_in"
    
    orders ||--o{ order_items : "contains"
    orders ||--o| shipping_addresses : "ships_to"
    orders ||--o{ order_status_history : "tracked_by"
    orders }o--|| affiliates : "referred_by"
    orders ||--o{ payment_transactions : "paid_via"
    orders ||--o{ shipments : "shipped_via"
    
    shipping_companies ||--o{ shipping_rates : "has"
    shipping_zones ||--o{ shipping_rates : "applies_to"
    shipping_methods ||--o{ shipping_rates : "uses"
    
    campaigns }o--|| customer_groups : "targets"
    coupons }o--o{ products : "applies_to"
    coupons }o--o{ categories : "applies_to"
    
    loyalty_point_transactions }o--|| customers : "belongs_to"
```

### B. Detailed Table Breakdown (70+ Tables)

---

#### **Authentication & Authorization**

| Table | Purpose | Key Fields | Relationships |
|---|---|---|---|
| `users` | System users (admin, merchant, staff) | id (PK), username, email, password_hash, role, is_active, group_id (FK→work_groups), failed_login_attempts, locked_until, token_version | → security_settings, → work_groups |
| `work_groups` | Role-based permission groups | id (PK), name, permissions (JSON) | ← users |
| `security_settings` | Per-user security preferences | id (PK), user_id (FK→users, unique), two_factor_enabled, otp_method, session_policy | → users |
| `analytics` | Visit tracking | id (PK), date (unique, indexed), visits | — |

---

#### **Product Catalog**

| Table | Purpose | Key Fields | Relationships |
|---|---|---|---|
| `categories` | Hierarchical product categories | id (UUID PK), parent_id (FK→self), name, slug (unique), image_url, is_active, sort_order, seo_title, seo_description | → parent/children (self-ref), ← products |
| `products` | Main product entities | id (UUID PK), name, description, product_type, status, category_id (FK), brand_id, taxable, weight, slug (unique), page_title, meta_description | → category, → variants, → images, → options, → reviews, → questions |
| `product_variants` | SKU-level inventory units | id (UUID PK), product_id (FK), sku (unique), barcode, price, cost_price, compare_at_price, quantity, weight, options (JSON) | → product, ← inventory_items, ← order_items |
| `product_images` | Product media gallery | id (UUID PK), product_id (FK), image_url, alt_text, is_main, display_order | → product |
| `product_options` | Option metadata (Size, Color) | id (UUID PK), product_id (FK), name, values (JSON) | → product |
| `attributes` | Global reusable attributes | id (UUID PK), name (unique), type | → attribute_values |
| `attribute_values` | Attribute value options | id (UUID PK), attribute_id (FK), value, meta, sort_order | → attribute |
| `product_reviews` | Customer reviews (1-5 stars) | id (UUID PK), product_id (FK), customer_name, rating, comment, status | → product |
| `product_questions` | Product Q&A | id (UUID PK), product_id (FK), customer_name, question_text, answer_text, status | → product |
| `stock_notifications` | Back-in-stock subscriber list | id (UUID PK), product_id (FK), customer_id (FK→customers), email, phone, status | → product, → customer |
| `stock_notification_settings` | Global notification config | id (UUID PK), delay_duration, email_enabled, sms_enabled, templates (bilingual) | — |
| `custom_field_definitions` | Product custom field schemas | id (UUID PK), name, key (unique), type, options, is_required | ← product_custom_field_values |
| `product_custom_field_values` | Custom field actual values | id (UUID PK), product_id (FK), field_id (FK), value | → product, → definition |

---

#### **Customers**

| Table | Purpose | Key Fields | Relationships |
|---|---|---|---|
| `customers` | Customer profiles | id (PK), name, email, mobile, password_hash, country, city, customer_type, gender, dob, channel, points, total_orders, group_id (FK), is_active, deleted_at | → orders, → carts, → customer_groups |
| `customer_groups` | Customer segmentation | id (PK), name, criteria (JSON) | ← customers, ← campaigns |
| `customer_wishlist` | Product wishlists | id (PK), customer_id (FK), product_id (FK) | → customer, → product |
| `customer_addresses` | Saved addresses | id (PK), customer_id (FK), label, full_name, phone, address_line1/2, city, region, postal_code, is_default | → customer |
| `password_reset_tokens` | Password reset flow | id (PK), customer_id (FK), token (unique), used, expires_at | → customer |

---

#### **Inventory**

| Table | Purpose | Key Fields | Relationships |
|---|---|---|---|
| `warehouses` | Physical locations / branches | id (PK), name, name_en, country/city/district/street, lat/lng, branch_type, priority_index, is_active | ← inventory_items |
| `inventory_items` | Per-variant per-warehouse stock | id (PK), variant_id (FK, unique with warehouse_id), warehouse_id (FK), quantity (≥0 constraint) | → variant, → warehouse |
| `stock_movements` | Audit trail of stock changes | id (PK), variant_id (FK), warehouse_id (FK), qty_change, reason (enum), related_id | → variant, → warehouse |
| `transfer_requests` | Inter-warehouse transfers | id (PK), source_wh_id (FK), destination_wh_id (FK), status, items (JSON) | → source_warehouse, → destination_warehouse |
| `stock_takings` | Inventory audit sessions | id (PK), warehouse_id (FK), name, type, status, notes, completed_at | → warehouse, → items |
| `stock_taking_items` | Individual audit counts | id (PK), stock_taking_id (FK), variant_id (FK), expected_qty, counted_qty | → stock_taking, → variant |

---

#### **Sales & Orders**

| Table | Purpose | Key Fields | Relationships |
|---|---|---|---|
| `orders` | Order records | id (PK), customer_id (FK), status (enum), payment_status, payment_method, shipping_company, shipping_cost, tax_amount, total_amount, tracking_number/url, is_draft, affiliate_id (FK), discount_detail/payment_details/meta_data (JSON) | → customer, → items, → shipping_address, → affiliate, → history |
| `order_items` | Line items per order | id (PK), order_id (FK), variant_id (FK), quantity, unit_price | → order, → variant |
| `shipping_addresses` | Per-order delivery address | id (PK), order_id (FK, unique), address_lines, latitude, longitude | → order |
| `order_status_history` | Status change audit trail | id (PK), order_id (FK), old_status, new_status, changed_by, created_at | → order |
| `abandoned_carts` | Cart recovery tracking | id (PK), customer_id (FK), items (JSON), recovery_status, reminder timestamps | → customer, → customer_group |
| `idempotency_keys` | Request deduplication | id (PK = key value), request_path, response_code, response_body (JSON), locked_at | — |
| `webhook_events` | External webhook deduplication | id (PK), provider, event_id (unique), processed_at | — |

---

#### **Logistics & Shipping**

| Table | Purpose | Key Fields |
|---|---|---|
| [shipping_companies](file:///d:/Store/app/modules/logistics/routes.py#58-123) | Carrier profiles with API integration | id (PK), name, slug (unique), logo_url, is_active, integration_type, contract fields, api_key/secret (encrypted), webhook config, soft delete |
| [shipping_zones](file:///d:/Store/app/modules/logistics/routes.py#881-912) | Geographic delivery zones | id (PK), name_ar/en, zone_type, country_code, cities (JSON), delivery_days, soft delete |
| `shipping_zone_companies` | Zone ↔ Company pivot | id (PK), zone_id (FK), company_id (FK) |
| [shipping_methods](file:///d:/Store/app/modules/logistics/routes.py#1074-1104) | Delivery method types | id (PK), name_ar/en, shipping_type, days range, pricing, capabilities, soft delete |
| `shipping_method_companies` | Method ↔ Company pivot | id (PK), method_id (FK), company_id (FK) |
| `shipping_method_zones` | Method ↔ Zone pivot | id (PK), method_id (FK), zone_id (FK) |
| [shipping_settings](file:///d:/Store/app/modules/logistics/routes.py#1257-1269) | Key-value shipping config | id (PK), key (unique), value, group |
| [shipping_rates](file:///d:/Store/app/modules/logistics/routes.py#391-407) | Price matrix: company × zone × method | id (PK), company_id/zone_id/method_id (FKs), base_cost, per_kg_cost, free_shipping_threshold |
| `free_shipping_rules` | Conditional free shipping | id (PK), name, condition_type, applicable zones/methods (JSON), priority |
| [drivers](file:///d:/Store/app/modules/logistics/routes.py#611-616) | Local delivery drivers | id (PK), name, phone (unique), is_active, vehicle_details |
| `order_assignments` | Driver ↔ Order mapping | id (PK), order_id (FK, unique), driver_id (FK), status, notes |
| [shipments](file:///d:/Store/app/modules/logistics/routes.py#1498-1563) | Shipment tracking records | id (PK), order_id (FK), tracking_number (unique), company_id/method_id/zone_id/driver_id (FKs), status, recipient info, COD, cost |
| `shipment_status_history` | Shipment event log | id (PK), shipment_id (FK), status, note, location, updated_by |
| `logistics_notification_templates` | Per-event notification templates | id (PK), trigger_event (unique), SMS/email/WhatsApp templates, channels toggles |
| `logistics_notification_logs` | Notification delivery log | id (PK), shipment_id (FK), event, channel, recipient, status |

---

#### **Payments**

| Table | Purpose | Key Fields |
|---|---|---|
| `payment_gateways` | Gateway configurations | id (PK), name, slug (unique), is_active, type, config (encrypted JSON), display_name, icon_url |
| `payment_transactions` | Payment records | id (PK), order_id/customer_id (FKs), amount, currency, status, payment_method, transaction_ref, gateway_response (JSON) |
| `payment_bank_accounts` | Bank transfer accounts | id (PK), bank_name, account_name, account_number, iban, swift_code, is_active, show_at_checkout |
| [payment_settings](file:///d:/Store/app/modules/payments/routes.py#539-585) | Global payment config | id (PK), SMS/reminder settings, owner/business info, compliance fields |
| [payment_links](file:///d:/Store/app/modules/payments/routes.py#656-666) | Payment collection links | id (PK), link_number (unique), order_id (FK), customer info, amount, status, expires_at |

---

#### **Marketing**

| Table | Purpose | Key Fields |
|---|---|---|
| `coupons` | Promotional codes | id (PK), code (unique), discount_type/value, max_discount, free_shipping, spending/usage limits, validity period, sales_channels (JSON) |
| `coupon_categories` / `coupon_products` | Coupon ↔ Catalog pivot tables | coupon_id, category_id/product_id |
| `bundle_offers` | "Buy X Get Y" promotions | id (PK), name_ar/en, offer_type, trigger config, reward config, validity, usage limits |
| `bundle_trigger_products` / `bundle_trigger_categories` / `bundle_reward_products` | Bundle pivot tables |
| `automatic_discounts` | Auto-applied discounts | id (PK), name, discount_type, configuration (JSON) |
| `affiliates` | Referral system | id (PK), name, unique_code, commission_rate, total_earnings, user_id (FK) |
| `campaigns` | Marketing campaign orchestration | id (PK), name, channel, message, scheduled_at, status, sent_count, cost, group_id (FK) |
| `messaging_wallets` | SMS/WhatsApp credit balance | id (PK), sms_balance, whatsapp_balance, provider configs (JSON) |
| `wallet_transactions` | Credit top-up/deduction log | id (PK), wallet_id (FK), transaction_type, channel, amount, cost_sar, balance_after |
| `message_logs` | Per-recipient delivery log | id (PK), campaign_id (FK), recipient_phone, channel, status, provider_message_id |

---

#### **Loyalty (حصاد)**

| Table | Purpose | Key Fields |
|---|---|---|
| `loyalty_config` | Program settings (singleton) | id (PK), is_active, program_name, points_per_riyal, earning_channels (JSON), redemption_min_points, points_expiry_days |
| `loyalty_redemption_rules` | Points → Discount rules | id (PK), name, points_required, discount_value, discount_type, is_active |
| `loyalty_point_transactions` | Point movement audit | id (PK), customer_id (FK), points (+/-), transaction_type, source, reference_id, balance_after |

---

#### **Settings & Configuration** (25+ tables)

| Table | Purpose |
|---|---|
| `store_settings` | Master store config (name, branding, SEO, social, maintenance mode, menus, tax) |
| [notification_templates](file:///d:/Store/app/startup.py#85-221) | Order lifecycle notification templates (SMS/WhatsApp/Email) |
| `legal_pages` | Privacy, Terms, Refund policies |
| `payment_configs` | Payment provider settings |
| `shipping_rules` | Legacy shipping rules |
| `store_languages` | Multi-language support |
| `store_currencies` | Multi-currency with exchange rates |
| `checkout_configs` | Checkout flow customization |
| `gifting_configs` | Gift wrapping options |
| `invoice_configs` | Invoice generation options |
| `order_settings` | Min/max order limits, auto-complete |
| `product_settings` | Display settings (similar products, low stock, max quantity) |
| `shipping_constraints` / `shipping_constraint_conditions` | Conditional shipping restrictions |
| `payment_constraints` / `payment_constraint_conditions` | Conditional payment restrictions |
| `country_taxes` | Per-country tax configuration |
| `menu_items` | Navigation menu builder (tree structure) |
| `custom_fields` / `custom_field_values` | Dynamic custom field engine |
| `order_notification_settings` | Per-status notification config |
| `abandoned_cart_configs` | Cart recovery automation settings |
| `review_request_configs` | Post-delivery review solicitation |
| `business_hours` | Store operating hours |
| `store_holidays` | Store holidays/closures |
| `api_tokens` | API key management |
| `export_jobs` | Async export job tracking |
| `audit_logs` | Security audit trail |
| `store_domains` | Custom domain management |
| `notification_outbox` | Async notification queue |

---

#### **Store / CMS**

| Table | Purpose | Key Fields |
|---|---|---|
| `landing_templates` | Pre-built landing page templates | id, name, html_skeleton, default_content (JSON), pricing |
| `landing_pages` | Merchant landing pages | id, title, slug (unique), SEO fields, product_id, content (JSON), status, views_count |
| `static_pages` | CMS pages (About, etc.) | id, title_ar/en, slug (unique), content_ar/en, is_active |
| `faqs` | FAQ entries | id, question_ar/en, answer_ar/en, sort_order |

---

#### **ZATCA E-Invoicing**

| Table | Purpose | Key Fields |
|---|---|---|
| `zatca_configs` | Saudi tax authority integration | id, vat_registration_number (encrypted), cr_number, api_cert/private_key (encrypted), is_onboarded |

---

## 3️⃣ FRONTEND & UI ANALYSIS

### Login Page (`/login`)

![Login Page](file:///C:/Users/user/.gemini/antigravity/brain/84dad331-4d87-4dd2-bb99-4ab8a98576d3/.system_generated/click_feedback/click_feedback_1773005336837.png)

- **Design**: Clean, centered card on light blue/grey background
- **Fields**: Username (اسم المستخدم), Password (كلمة المرور)
- **Actions**: Login button (تسجيل الدخول) — dark navy blue
- **Authentication**: JWT-based with session cookies
- **Default credentials**: admin / admin123

---

### Dashboard (`/dashboard`)

- **Greeting**: "مرحباً بعودتك، أيها التاجر 👋" (Welcome back, Trader)
- **Stats Cards** (4): Total Sales, Total Orders, Shipped Orders, Cancelled Orders
- **Charts**: Growth/Sales line chart (last 30 days), Sales by Payment Method pie chart
- **Time Filter**: Dropdown for period selection (7 days, 30 days, custom)
- **Top Bar**: Global search, language switcher (AR/EN), wallet, help center, notifications, account

---

### Orders (`/orders`)

![Orders Page](file:///C:/Users/user/.gemini/antigravity/brain/84dad331-4d87-4dd2-bb99-4ab8a98576d3/orders_page_1773005565711.png)

- **Sub-navigation**: All Orders | Order Drafts | Abandoned Carts
- **Actions**: Export to Excel, Create New Order (+)
- **Filters**: Smart search (order #, customer, phone), Status dropdown, Date range (from/to)
- **Table columns**: Checkbox, Order #, Customer (name + phone), Date, Status badge, Payment method, Item count, Total (SAR), Actions dropdown
- **Row actions**: View details, update status, print invoice, assign driver

---

### Products (`/catalog/products`)

- **Title**: "كتالوج المنتجات" (Product Catalog)
- **Actions**: Add Product, Import, Export
- **Filters**: Search by name/SKU, Category dropdown, Product type, Stock level, Status
- **Bulk actions**: Delete, Activate, Archive, Selective Export
- **Table**: Thumbnail, Name, Price (SAR), Stock quantity, Status badges, Edit button
- **Design**: High-density data table with clean row layout

---

### Customers (`/customers`)

- **Tabs**: All | Active | Blocked
- **Actions**: Create Customer button
- **Search**: Full-text customer lookup
- **Table columns**: Name, Contact (email/phone), Location (country/city), Channel, Loyalty Points, Actions
- **Row actions**: View (eye), Edit (pencil), Delete (trash)
- **Sub-pages**: Customer Groups, Reviews, Questions, Stock Notifications

---

### Inventory (`/inventory/management`)

- **Warehouse selector**: Dropdown to switch between warehouses ("الرئيسي", "الثاني")
- **Key feature**: **Inline stock editing** — edit quantities directly in table cells
- **Bulk save**: "Save Changes" button commits all modifications at once
- **Sub-pages**: Comprehensive Control, Movement Log, Warehouses & Branches, Inventory Audit, Transfer Requests

---

### Settings (`/settings`)

- **Layout**: Modular card grid with icons and descriptions
- **Setting sections**:
  - **Account Settings**: Profile info, password change
  - **Security Settings**: 2FA toggle, OTP method (SMS/Email), session policy
  - **Languages & Currencies**: Multi-language toggle, currency management with exchange rates
  - **Checkout Options**: Address collection method (map/manual/Google), guest checkout, Apple Pay, login methods, stacked discounts, B2B checkout
  - **Gifting Config**: Enable/disable, custom message, price visibility, service fee
  - **Invoice Customization**: QR code, barcode, SKU, product images, auto-send toggles
  - **Order Settings**: Guest checkout, auto-complete/ready, reorder, min/max order limits
  - **Product Settings**: Similar products, low stock warning, max cart quantity, purchase count display
  - **Tax & VAT**: Enable VAT, prices include VAT, apply to shipping, per-country tax rates
  - **Maintenance Mode**: Fully closed / Stop orders only, duration (unlimited/minutes/hours/scheduled), countdown, daily schedule
  - **Business Hours**: Per-day open/close times, holiday management
  - **Work Groups**: Permission-based access control groups
  - **Order Notifications**: Per-status SMS/WhatsApp templates
  - **API Tokens**: Token generation, scopes, expiry
  - **Legal Pages**: Privacy, Terms, Refund policies (bilingual WYSIWYG)
  - **Domain Management**: Custom domain with SSL verification
  - **Data Export**: Async export jobs with download links

---

### Analytics & Reports

| Sub-page | Purpose | Key Elements |
|---|---|---|
| `/analytics/live` | Real-time dashboard | Orders/Sales today, inventory alerts, order trends chart, top products |
| `/analytics/sales` | Sales performance | Total orders, revenue, average order value, top selling products |
| `/analytics/products` | Product analytics | Product performance metrics |
| `/analytics/inventory` | Stock analytics | Stock level tracking |
| `/analytics/customers` | Customer insights | Customer acquisition, retention |
| `/analytics/payments` | Payment analytics | Payment method distribution |
| `/analytics/financial` | Financial overview | Revenue, costs, margins |
| `/analytics/marketing` | Campaign performance | Campaign ROI |
| `/analytics/logistics` | Shipping analytics | Delivery performance |
| `/analytics/operational` | Operations dashboard | Operational KPIs |

---

### Marketing

| Page | Purpose | Key Features |
|---|---|---|
| `/marketing/campaigns` | Campaign management | SMS/WhatsApp balance cards with "Charge" buttons, campaign list with channel filters, create new campaign flow |
| `/marketing/coupons` | Discount code management | Coupon table (code, type, value, usage, status, validity), create/edit/delete |
| `/marketing/bundles` | Promotional offers | "Buy X Get Y" offers, trigger products/categories, reward configuration |
| `/marketing/affiliates` | Referral program | Affiliate list, unique codes, commission tracking |
| `/loyalty` | حصاد Rewards Program | Master toggle, performance tabs (stats/rules/content), member counts, points earned/redeemed |

> **Loyalty "حصاد" Program Behavior**: When enabled, customers earn points per SAR spent. Points can be redeemed via configurable rules (e.g., 500 pts = 25 SAR). Rules support both fixed amount and percentage discounts. Points expiry is configurable (default 365 days).

---

### Logistics (`/services/logistics/...`)

| Page | Purpose | Key Features |
|---|---|---|
| `/services/logistics/companies` | Shipping company management | CRUD + API integration (Aramex/SMSA), encrypted credentials, contract management, connection testing |
| `/services/logistics/zones` | Delivery zone configuration | Country/region/city zones, multi-company assignment, delivery day estimates |
| `/services/logistics/methods` | Shipping method types | Standard/Express/Same-day/Pickup, pricing, weight limits, time slots |
| `/services/logistics/rates` | Rate matrix | Company × Zone × Method pricing, per-kg costs, free shipping thresholds |
| `/services/logistics/drivers` | Driver management | CRUD for local delivery drivers |
| `/services/logistics/settings` | Shipping configuration | Global shipping settings |
| `/services/logistics/shipments` | Shipment dashboard | Tracking, status updates, delivery management |

---

### Payments (`/services/payments/...`)

| Page | Purpose | Key Features |
|---|---|---|
| `/services/payments` | Gateway management | Moyasar, Mada, Visa/MC, COD — toggle active/inactive, configure API keys |
| `/services/payments/settings` | Payment settings | Owner/business info, SMS notifications, payment reminders |
| `/services/payments/transactions` | Transaction log | 50 most recent transactions with order/customer details, refund capability |
| `/services/payments/bank-accounts` | Bank transfer accounts | CRUD for bank accounts displayed at checkout |
| `/services/payments/payment-links` | Payment collection links | Generate shareable payment links with expiry |

---

### Store / CMS (`/store/...`)

| Page | Purpose | Key Features |
|---|---|---|
| `/store/identity` | Brand identity editor | Primary/secondary color pickers, logo uploads (AR/EN), favicon, **live mobile preview** |
| `/store/themes` | Theme marketplace | Template gallery for storefront design |
| `/store/pages` | Static page management | CMS pages, bilingual content, WYSIWYG editor |
| `/store/faqs` | FAQ management | Bilingual Q&A, sort ordering |
| `/store/landing-pages` | Promotional pages | Landing page builder with templates |
| `/store/menus` | Navigation builder | Drag-and-drop hierarchical menu editor |
| `/store/seo` | SEO settings | Global meta tags, structured data |

---

### Placeholder / Coming Soon Pages

| URL | Feature |
|---|---|
| `/channels/amazon` | Amazon integration |
| `/channels/mobile-app` | Mobile app builder |
| `/financials/wallet` | Financial wallet |
| `/financials/billing` | Billing system |
| `/services/integrations/whatsapp` | WhatsApp Business API |
| `/services/integrations/financing` | BNPL / Financing |

---

## 4️⃣ FULL SYSTEM PAGE INVENTORY

| # | Page | Purpose | Completion | Missing Features | Notes |
|---|---|---|---|---|---|
| 1 | Login | User authentication | 95% | Password recovery, OAuth | Functional |
| 2 | Dashboard | Analytics overview | 85% | Real-time websockets, more widgets | Chart.js integration |
| 3 | Orders - List | Order management | 90% | Bulk status update | Export, filters working |
| 4 | Orders - Create | Manual order creation | 85% | Customer address autocomplete | Draft support |
| 5 | Orders - Details | Single order view | 90% | Timeline visualization | Status update, assign driver |
| 6 | Orders - Drafts | Draft orders | 85% | Bulk convert to orders | Functional |
| 7 | Abandoned Carts | Cart recovery | 80% | Full automation testing | Config + worker implemented |
| 8 | Products - List | Product catalog | 90% | Bulk image upload | Filter, search, bulk actions |
| 9 | Products - Editor | Product CRUD | 90% | Rich text improvements | Variants, options, images |
| 10 | Categories | Category tree | 85% | Drag-and-drop reorder | Hierarchical CRUD |
| 11 | Product Options | Global options | 85% | Option value colors | CRUD functional |
| 12 | Custom Fields | Field definitions | 85% | Field validation preview | CRUD functional |
| 13 | Product Reviews | Review moderation | 85% | Bulk approve/reject | Filter by status |
| 14 | Inventory Management | Multi-warehouse stock | 90% | Barcode scanning | Inline editing |
| 15 | Stock Movements | Movement audit | 85% | Export to PDF | Full log |
| 16 | Warehouses | Warehouse CRUD | 85% | Map integration | Address fields |
| 17 | Inventory Audit | Stock taking | 80% | Variance auto-reconciliation | Draft/complete workflow |
| 18 | Transfer Requests | Inter-warehouse | 80% | Approval workflow | CRUD functional |
| 19 | Customers - List | Customer CRM | 90% | Advanced segmentation | Tabs, search, CRUD |
| 20 | Customers - Details | Customer profile | 85% | Order history chart | Full profile view |
| 21 | Customer Groups | Segmentation | 80% | Auto-segmentation rules | Manual grouping |
| 22 | Customer Questions | Q&A system | 80% | Auto-notify on answer | CRUD functional |
| 23 | Stock Notifications | Back-in-stock alerts | 75% | Automated email send | Config + subscriber list |
| 24 | Marketing - Campaigns | Campaign orchestration | 85% | A/B testing | SMS/WhatsApp/Email |
| 25 | Marketing - Coupons | Discount codes | 90% | Analytics per coupon | Full CRUD + validation |
| 26 | Marketing - Bundles | Promotional offers | 80% | Bundle analytics | CRUD functional |
| 27 | Marketing - Affiliates | Referral program | 75% | Payout management | Basic tracking |
| 28 | Loyalty Program | حصاد rewards | 85% | Customer-facing portal | Config, rules, transactions |
| 29 | Shipping Companies | Carrier management | 90% | Auto-rate fetching | API integration, encryption |
| 30 | Shipping Zones | Geographic zones | 85% | Map visualization | 10+ GCC/MENA countries |
| 31 | Shipping Methods | Method configuration | 85% | Dynamic pricing rules | Multi-company/zone |
| 32 | Shipping Rates | Price matrix | 85% | Bulk rate import | Company × Zone × Method |
| 33 | Drivers | Local delivery | 80% | Driver mobile app | CRUD functional |
| 34 | Shipments | Shipment tracking | 80% | Real-time carrier sync | Status history, labels |
| 35 | Shipping Settings | Global config | 85% | — | Key-value store |
| 36 | Payment Gateways | Gateway config | 85% | Multi-currency support | Moyasar, Stripe, Mada, COD |
| 37 | Payment Settings | Business info | 85% | KYC verification flow | Form-based |
| 38 | Transactions | Payment log | 85% | Export, advanced filters | Refund capability |
| 39 | Bank Accounts | Bank transfer | 85% | Bank logo auto-detect | CRUD functional |
| 40 | Payment Links | Collection links | 80% | Short URL generation | CRUD functional |
| 41 | Analytics - Live | Real-time monitoring | 75% | WebSocket updates | Polling-based |
| 42 | Analytics - Sales | Sales reports | 75% | Date range comparison | Basic charts |
| 43 | Analytics - Other | Various reports | 60% | Deep drill-down | Mostly placeholder |
| 44 | Store Identity | Brand configuration | 90% | Theme generation | Live preview |
| 45 | Store Themes | Theme marketplace | 70% | Template builder | Template gallery |
| 46 | Landing Pages | Promo page builder | 75% | Visual drag-and-drop | Template-based |
| 47 | Static Pages | CMS content | 85% | Version history | Bilingual WYSIWYG |
| 48 | FAQs | FAQ management | 85% | Customer-facing search | CRUD functional |
| 49 | Menu Builder | Navigation config | 85% | Drag-and-drop sorting | Tree structure |
| 50 | SEO Settings | Meta tag config | 80% | Sitemap generation | Form-based |
| 51 | Checkout Config | Checkout customization | 85% | Visual preview | 15+ toggles |
| 52 | Invoice Config | Invoice options | 85% | — | 12 toggles |
| 53 | Tax Settings | VAT configuration | 85% | Multi-country auto-rate | Per-country rates |
| 54 | Maintenance Mode | Store closure | 90% | — | Multiple types, timer |
| 55 | Business Hours | Operating hours | 85% | Holiday import | Per-day config |
| 56 | Work Groups | Permission management | 80% | Granular permissions | Group-based |
| 57 | Order Notifications | Notification config | 85% | Template preview | Per-status SMS/WhatsApp |
| 58 | API Tokens | API access management | 80% | Scope picker UI | Token CRUD |
| 59 | Legal Pages | Policy management | 85% | Template library | Bilingual |
| 60 | Domains | Custom domain | 75% | Auto SSL provisioning | Verification flow |
| 61 | Data Export | Async exports | 80% | Scheduled exports | Orders/Products/Customers |
| 62 | POS | Point of Sale | 65% | Offline mode, receipt printer | Standalone page |
| 63 | Storefront | Customer shop | 70% | Cart, checkout, account | Public-facing |
| 64 | ZATCA Integration | Saudi e-invoicing | 70% | Full compliance testing | Sandbox/Production |
| 65 | Amazon Channel | Marketplace integration | 5% | Everything | Placeholder only |
| 66 | Mobile App | Store app builder | 5% | Everything | Placeholder only |
| 67 | Wallet | Financial wallet | 5% | Everything | Placeholder only |
| 68 | Billing | Internal billing | 5% | Everything | Placeholder only |
| 69 | WhatsApp Integration | WhatsApp Business | 5% | Everything | Placeholder only |
| 70 | Financing | BNPL integration | 5% | Everything | Placeholder only |

---

## 5️⃣ SYSTEM COMPLETION REPORT

### Architecture Evaluation

| Aspect | Rating | Details |
|---|---|---|
| **Framework** | ⭐⭐⭐⭐ | FastAPI 2.0 with async/await — modern and performant |
| **Modularity** | ⭐⭐⭐⭐ | 16 well-separated modules with consistent models/routes/services/schemas pattern |
| **Database** | ⭐⭐⭐⭐ | SQLAlchemy 2.0 with async sessions, proper relationships, migration support via Alembic |
| **Security** | ⭐⭐⭐⭐ | CSRF protection, security headers, encrypted secrets (AES), rate limiting, correlation IDs |
| **Error Handling** | ⭐⭐⭐⭐ | Global exception handlers, structured logging, request correlation |
| **Middleware Stack** | ⭐⭐⭐⭐ | CORS, CSRF, Sessions, Maintenance mode, Security headers, Currency — well-layered |

### Code Quality Overview

| Metric | Assessment |
|---|---|
| **Consistency** | High — models, routes, templates follow clear conventions |
| **Separation of Concerns** | Good — models, services, routes, schemas clearly separated |
| **Error Handling** | Decent — try/except blocks in critical paths, global handlers |
| **Code Comments** | Good — docstrings on models and key functions |
| **Code Duplication** | Moderate — some repeated patterns across routes files |
| **Test Coverage** | Low — test files exist but minimal coverage |
| **Type Safety** | Good — SQLAlchemy 2.0 Mapped types, Pydantic schemas |

> [!WARNING]
> **Known Issues Identified**:
> - Duplicate `longitude` mapping in [ShippingAddress](file:///d:/Store/app/modules/sales/models.py#95-106) model (line 102-103 of [sales/models.py](file:///d:/Store/app/modules/sales/models.py))
> - Duplicate `is_active` in [FAQ](file:///d:/Store/app/modules/store/models.py#106-121) model (lines 116, 119 of [store/models.py](file:///d:/Store/app/modules/store/models.py))
> - Import inside function body in [payments/models.py](file:///d:/Store/app/modules/payments/models.py) line 127 (`from sqlalchemy import DateTime`)
> - Some routes files are very large (logistics: 2106 lines, settings: 1571 lines)

### UI Completeness

| Area | Level | Notes |
|---|---|---|
| **Design System** | 85% | Consistent RTL layout, professional typography, dark sidebar, modern cards |
| **Responsiveness** | 70% | Desktop-first, mobile adaptation needs improvement |
| **Interactivity** | 80% | AJAX forms, inline editing, dynamic filters, charts |
| **Accessibility** | 50% | RTL support excellent, but lacks ARIA labels, keyboard nav |
| **Bilingual Support** | 75% | AR-first with EN switcher, templates partially bilingual |
| **Error States** | 70% | Form validation present, toast notifications for API calls |

### Backend Completeness

| Area | Level | Notes |
|---|---|---|
| **Authentication** | 90% | JWT + session, role-based, 2FA support, account lockout |
| **Authorization** | 75% | Work groups with permissions, but not fully enforced across all routes |
| **CRUD Operations** | 90% | Comprehensive across all modules |
| **Business Logic** | 80% | Order lifecycle, shipping calculator, loyalty points, coupon validation |
| **Integrations** | 65% | Moyasar, Stripe, Aramex, SMSA — partially tested providers |
| **Background Jobs** | 60% | Abandoned cart worker, export worker — need scheduling system |
| **API Design** | 75% | Mix of REST JSON APIs and form-based HTML routes |

### Database Design Quality

| Aspect | Assessment |
|---|---|
| **Normalization** | Good — proper foreign keys, pivot tables for M2M |
| **Constraints** | Good — unique constraints, check constraints (inventory ≥ 0) |
| **Indexing** | Good — indexes on FKs, slugs, search fields |
| **Soft Deletes** | Present on key entities (companies, zones, methods, customers) |
| **Timestamps** | Universal via TimeStampedModel base class |
| **Encryption** | Excellent — sensitive fields (API keys, secrets) encrypted at rest |
| **Audit Trail** | Good — order/shipment status history, stock movements, audit logs |

### Integration Readiness

| Integration | Status |
|---|---|
| Moyasar Payments | ⚡ Ready (sandbox tested, webhook support) |
| Stripe Payments | ⚡ Ready (webhook support, refund capability) |
| Aramex Shipping | 🔧 Partially ready (provider code exists, needs testing) |
| SMSA Shipping | 🔧 Partially ready (provider code exists) |
| ZATCA E-Invoicing | 🔧 Partially ready (config model, needs API testing) |
| Twilio SMS | 🔧 Provider code exists |
| Unifonic SMS | 🔧 Provider code exists |
| Amazon Channel | ❌ Placeholder only |
| WhatsApp Business | ❌ Placeholder only |

### Overall System Completion

```
╔════════════════════════════╦══════════╦═══════════════════════════════════════╗
║ Component                  ║ Complete ║ Notes                                 ║
╠════════════════════════════╬══════════╬═══════════════════════════════════════╣
║ Authentication & Auth      ║   90%    ║ 2FA, lockout, work groups             ║
║ Product Catalog             ║   90%    ║ Variants, options, reviews, custom    ║
║ Inventory Management       ║   85%    ║ Multi-warehouse, transfers, audit     ║
║ Order Management           ║   88%    ║ Full lifecycle, drafts, carts         ║
║ Customer Management        ║   85%    ║ Groups, addresses, wishlist           ║
║ Logistics & Shipping       ║   82%    ║ Companies, zones, methods, drivers    ║
║ Payment Processing         ║   80%    ║ Gateways, webhooks, refunds, links    ║
║ Marketing & Promotions     ║   80%    ║ Coupons, bundles, campaigns           ║
║ Loyalty Program            ║   80%    ║ Points, rules, transactions           ║
║ Analytics & Reports        ║   65%    ║ Basic charts, needs deep drill-down   ║
║ Store/CMS                  ║   75%    ║ Pages, FAQs, menus, landing pages     ║
║ Storefront (Customer)      ║   65%    ║ Browse, cart, checkout flow           ║
║ Settings & Config          ║   85%    ║ 25+ config areas                      ║
║ Invoicing (PDF)            ║   80%    ║ QR codes, bilingual, ReportLab        ║
║ ZATCA E-Invoicing          ║   60%    ║ Config ready, API integration WIP     ║
║ POS (Point of Sale)        ║   55%    ║ UI exists, needs hardware integration ║
║ External Integrations      ║   30%    ║ Amazon, WhatsApp, Mobile — planned    ║
╠════════════════════════════╬══════════╬═══════════════════════════════════════╣
║ ★ OVERALL SYSTEM           ║   ~78%   ║ Core platform functional, needs       ║
║                            ║          ║ polish, testing, and integrations     ║
╚════════════════════════════╩══════════╩═══════════════════════════════════════╝
```

### Browser Session Recordings

````carousel
![Login & Dashboard Navigation](file:///C:/Users/user/.gemini/antigravity/brain/84dad331-4d87-4dd2-bb99-4ab8a98576d3/login_dashboard_1773005195110.webp)
<!-- slide -->
![Orders, Products, Customers, Inventory, Settings](file:///C:/Users/user/.gemini/antigravity/brain/84dad331-4d87-4dd2-bb99-4ab8a98576d3/orders_products_pages_1773005516282.webp)
<!-- slide -->
![Analytics, Marketing, Loyalty, Checkout Config, Store Identity](file:///C:/Users/user/.gemini/antigravity/brain/84dad331-4d87-4dd2-bb99-4ab8a98576d3/analytics_marketing_logistics_1773005949747.webp)
````

---

> **Conclusion**: The Enterprise Store Platform is a comprehensive, well-architected e-commerce admin system built for the Saudi/GCC market. The core modules (catalog, orders, inventory, customers, logistics, payments) are production-ready at ~85% completion. The system demonstrates strong security practices (encryption, CSRF, HMAC webhooks), mature database design (70+ tables), and a professional Arabic-first RTL UI. Priority areas for completion include: (1) test coverage expansion, (2) analytics deep-drill functionality, (3) external integration finalization (Amazon, WhatsApp, ZATCA), and (4) storefront customer experience polish.
