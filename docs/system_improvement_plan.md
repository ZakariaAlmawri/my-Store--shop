# 🚀 Enterprise Store Platform — Complete Improvement Plan
### From ~78% → 95% System Completion

> **Based on**: Full System Analysis (2026-03-09)  
> **Current State**: ~78% complete across 16 modules, 70+ DB tables, 149 templates  
> **Target State**: 95% production-ready  
> **Scope**: This document is a READ-ONLY plan — no code modifications

---

## Executive Summary

To bring the system from **~78% to 95%**, the following major work areas are required, ordered by **priority and impact**:

| Priority | Work Area | Current | Target | Effort |
|---|---|---|---|---|
| 🔴 P0 | Bug Fixes & Code Issues | — | 100% | Low |
| 🔴 P0 | Test Coverage | ~10% | 70% | High |
| 🟠 P1 | Authentication & Security Hardening | 90% | 97% | Medium |
| 🟠 P1 | Order Management Completion | 88% | 96% | Medium |
| 🟠 P1 | Storefront (Customer-Facing) | 65% | 92% | High |
| 🟡 P2 | Analytics & Reports Deep-Drill | 65% | 90% | Medium |
| 🟡 P2 | Logistics Finalization | 82% | 95% | Medium |
| 🟡 P2 | Payment Processing Polish | 80% | 95% | Medium |
| 🟢 P3 | Marketing & Loyalty Enhancements | 80% | 93% | Medium |
| 🟢 P3 | CMS & Store Pages Polish | 75% | 92% | Medium |
| 🟢 P3 | Settings & Configuration Gaps | 85% | 95% | Low |
| 🔵 P4 | ZATCA E-Invoicing Compliance | 60% | 90% | High |
| 🔵 P4 | POS Improvements | 55% | 85% | Medium |
| ⚪ P5 | Placeholder Features (Amazon/Mobile/WhatsApp) | 5% | 50% | Very High |

---

## 🔴 PRIORITY 0 — Critical Bug Fixes & Code Issues

These must be fixed before any feature work.

### 1.1 Duplicate Column Mappings (Database Model Bugs)

| File | Issue | Fix Required |
|---|---|---|
| [app/modules/sales/models.py](file:///d:/Store/app/modules/sales/models.py) (line ~102-103) | [ShippingAddress](file:///d:/Store/app/modules/sales/models.py#95-106) model maps `longitude` column **twice** — both `latitude` and `longitude` fields point to a column named `longitude` | Correct the `latitude` field to map to a column named `latitude` |
| [app/modules/store/models.py](file:///d:/Store/app/modules/store/models.py) (lines ~116, 119) | [FAQ](file:///d:/Store/app/modules/store/models.py#106-121) model defines `is_active` column **twice** | Remove the duplicate `is_active` definition |

### 1.2 Code Quality Issues

| File | Issue | Fix Required |
|---|---|---|
| [app/modules/payments/models.py](file:///d:/Store/app/modules/payments/models.py) (line ~127) | `from sqlalchemy import DateTime` import **inside function body** | Move import to top of file |
| [app/modules/payments/routes.py](file:///d:/Store/app/modules/payments/routes.py) (line ~797-798) | **Dead code**: duplicate `return RedirectResponse(...)` after an earlier return statement | Remove unreachable code block |
| [app/modules/logistics/routes.py](file:///d:/Store/app/modules/logistics/routes.py) | File is **2,106 lines** — too large, difficult to maintain | Split into sub-routers: `companies_routes.py`, `zones_routes.py`, `shipping_api_routes.py`, `drivers_routes.py`, `webhooks_routes.py` |
| [app/modules/settings/routes.py](file:///d:/Store/app/modules/settings/routes.py) | File is **1,571 lines** — too large | Split into sub-routers by settings category |

### 1.3 Security Vulnerabilities

| Issue | Location | Fix Required |
|---|---|---|
| Hard-coded default admin password `admin123` | [app/startup.py](file:///d:/Store/app/startup.py), [app/core/config.py](file:///d:/Store/app/core/config.py) | Enforce strong password on first login, or require env variable with no default |
| Mock payment gateway seeds with test keys at runtime | [app/modules/payments/routes.py](file:///d:/Store/app/modules/payments/routes.py) (line ~364-379) | Move gateway seeding to [startup.py](file:///d:/Store/app/startup.py), never auto-seed in production |
| Webhook signature validation is optional | [app/modules/payments/routes.py](file:///d:/Store/app/modules/payments/routes.py) (lines ~140, 264) | Make signature validation **mandatory** (remove `if signature_header:` conditional) |
| CSRF secret fallback | [app/core/config.py](file:///d:/Store/app/core/config.py) | Ensure no default CSRF secret; fail startup if not set in production |

---

## 🟠 PRIORITY 1 — Core System Gaps

### 2.1 Authentication & Security (90% → 97%)

| # | Update | Description | Files Affected |
|---|---|---|---|
| 2.1.1 | **Password Recovery Flow** | Implement forgot-password page with email/SMS OTP verification, password reset form, and token expiration | `auth/routes.py`, `auth/service.py`, new template `auth/forgot_password.html`, `auth/reset_password.html` |
| 2.1.2 | **Force Password Change on First Login** | Redirect admin to change password if still using default `admin123` | `auth/routes.py`, `middlewares/` |
| 2.1.3 | **Session Expiry & Idle Timeout** | Implement configurable session timeout (e.g., 30 min idle = auto-logout) | `middlewares/`, `auth/routes.py` |
| 2.1.4 | **Audit Log Enhancement** | Log ALL sensitive actions (login, password change, permission change, order delete, payment refund) with IP address and user agent | [settings/models.py](file:///d:/Store/app/modules/settings/models.py) (AuditLog), create `core/audit.py` utility |
| 2.1.5 | **Rate Limiting on Login** | Add IP-based rate limiting specifically for `/login` endpoint (e.g., 5 attempts/min) | `auth/routes.py`, [core/rate_limit.py](file:///d:/Store/app/core/rate_limit.py) |

### 2.2 Order Management (88% → 96%)

| # | Update | Description | Files Affected |
|---|---|---|---|
| 2.2.1 | **Bulk Status Update** | Select multiple orders from list → change status in bulk (e.g., mark 10 orders as "Shipped") | `sales/routes.py`, `orders/list.html` (JS) |
| 2.2.2 | **Order Timeline Visualization** | Add a visual timeline component on order detail page showing status transitions with timestamps | `orders/detail.html`, new partial template |
| 2.2.3 | **Order Print Invoice Integration** | "Print Invoice" button on order detail page that calls the invoice generator and opens PDF in new tab | `sales/routes.py`, `orders/detail.html` |
| 2.2.4 | **Order Notes / Internal Comments** | Add internal notes field (not visible to customer) for staff to add notes per order | New model field `orders.internal_notes`, [sales/models.py](file:///d:/Store/app/modules/sales/models.py), `orders/detail.html` |
| 2.2.5 | **Abandoned Cart Automation Testing** | Ensure the [abandoned_cart_worker.py](file:///d:/Store/app/workers/abandoned_cart_worker.py) correctly sends recovery emails/SMS after configured delay | [workers/abandoned_cart_worker.py](file:///d:/Store/app/workers/abandoned_cart_worker.py), test with mock SMS provider |
| 2.2.6 | **Order Confirmation Email** | After order placement (storefront checkout), send confirmation email to customer with order summary | `sales/routes.py`, email template |
| 2.2.7 | **Return / Refund Workflow** | Full return request flow: customer requests return → admin reviews → approve/reject → refund processing → inventory re-stock | New model `ReturnRequest`, routes, templates |

### 2.3 Storefront — Customer-Facing Shop (65% → 92%)

This is the **largest gap** in the system. The admin panel is well-built, but the customer-facing experience needs significant work.

| # | Update | Description | Files Affected |
|---|---|---|---|
| 2.3.1 | **Product Listing Page** | Responsive product grid with: category filtering, price range filter, sort (price/newest/popular), pagination, quick-add-to-cart | `storefront/routes.py`, `storefront/products.html` |
| 2.3.2 | **Product Detail Page** | Full product page with: image gallery/carousel, variant selector, quantity picker, reviews display, related products, add-to-cart, add-to-wishlist | `storefront/routes.py`, `storefront/product_detail.html` |
| 2.3.3 | **Shopping Cart** | Persistent cart (session-based for guests, DB-based for logged-in): add/remove/update quantities, coupon code input, cart totals with tax/shipping estimate | `storefront/routes.py`, `storefront/cart.html`, new `CartService` |
| 2.3.4 | **Checkout Flow** | Multi-step checkout: (1) Contact info → (2) Shipping address (with saved addresses) → (3) Shipping method selection → (4) Payment method → (5) Order review → (6) Confirmation | `storefront/routes.py`, `storefront/checkout.html` (steps), shipping rate API integration |
| 2.3.5 | **Customer Account Pages** | Dashboard: order history, order tracking, address book, wishlist, profile edit, password change, loyalty points balance | `storefront/routes.py`, `storefront/account/*.html` |
| 2.3.6 | **Customer Registration / Login** | Registration form with email/phone verification, login with remember-me, social login preparation | `storefront/routes.py`, `customers/service.py` |
| 2.3.7 | **Search Functionality** | Full-text product search with autocomplete suggestions, search results page with filters | `storefront/routes.py`, `catalog/services.py` (search logic) |
| 2.3.8 | **Responsive Design** | Ensure all storefront pages are fully responsive (mobile-first) with touch-friendly interactions | All storefront CSS/templates |
| 2.3.9 | **SEO Optimization** | Proper meta tags, Open Graph, JSON-LD structured data, sitemap.xml generation, robots.txt | `storefront/routes.py`, templates, `store/routes.py` |
| 2.3.10 | **Storefront Theming** | Apply the store identity settings (colors, logo, fonts) from `/store/identity` to the actual storefront templates | `storefront/` templates, CSS variables injection |

---

## 🟡 PRIORITY 2 — Module Completion

### 3.1 Analytics & Reports (65% → 90%)

| # | Update | Description |
|---|---|---|
| 3.1.1 | **Date Range Comparison** | Compare current period vs previous period (e.g., this month vs last month) with % change indicators |
| 3.1.2 | **Sales Report Deep-Drill** | Click into any metric to see detailed breakdown: by product, by category, by customer, by payment method, by day/hour |
| 3.1.3 | **Inventory Reports** | Stock valuation report, slow-moving products, out-of-stock report, reorder suggestions |
| 3.1.4 | **Customer Analytics** | Customer lifetime value (CLV), acquisition channel breakdown, retention rate, RFM segmentation |
| 3.1.5 | **Financial Reports** | Revenue by period, cost of goods sold (if cost_price tracked), gross margin, tax collected, shipping revenue vs cost |
| 3.1.6 | **Export All Reports to PDF/Excel** | Each analytics page should have "Export to PDF" and "Export to Excel" buttons |
| 3.1.7 | **Dashboard Real Stat Cards** | Make dashboard stats pull real data from DB (currently some appear to be placeholders showing 0) |

### 3.2 Logistics Finalization (82% → 95%)

| # | Update | Description |
|---|---|---|
| 3.2.1 | **Aramex API Live Integration** | Complete and test the Aramex provider: create shipment, get AWB, track shipment, cancel shipment |
| 3.2.2 | **SMSA API Live Integration** | Same as above for SMSA provider |
| 3.2.3 | **Shipment Dashboard Enhancement** | Add status summary cards (Pending/In-Transit/Delivered/Returned), filterable shipment list, bulk print labels |
| 3.2.4 | **Shipping Rate Auto-Fetch** | For API-integrated carriers, auto-fetch live rates instead of using manual rate tables |
| 3.2.5 | **Delivery Notifications** | Send automated SMS/WhatsApp to customer when shipment status changes (shipped, out-for-delivery, delivered) |
| 3.2.6 | **Map Visualization for Zones** | Display shipping zones on an interactive map for visual zone management |
| 3.2.7 | **COD Reconciliation** | Track cash-on-delivery collections: amount expected vs collected per driver, settlement tracking |

### 3.3 Payment Processing (80% → 95%)

| # | Update | Description |
|---|---|---|
| 3.3.1 | **Multi-Currency Checkout** | Allow customers to pay in their local currency; auto-convert using configured exchange rates |
| 3.3.2 | **Partial Refund Support** | Currently refund is full-amount only; support partial refunds with reason tracking |
| 3.3.3 | **Payment Reconciliation Report** | Daily/weekly summary: expected vs received, outstanding, failed payments |
| 3.3.4 | **Apple Pay Integration** | Implement Apple Pay via Moyasar SDK (config toggle already exists in checkout settings) |
| 3.3.5 | **Bank Transfer Verification** | When customer pays via bank transfer, allow them to upload transfer receipt; admin verifies and approves |
| 3.3.6 | **Payment Link Enhancement** | Add short URL, copy-to-clipboard, share via WhatsApp, expiry countdown, payment status tracking |
| 3.3.7 | **Transaction Export** | Export transactions to Excel/CSV with filters (date range, status, payment method) |

---

## 🟢 PRIORITY 3 — Feature Enhancements

### 4.1 Marketing & Loyalty (80% → 93%)

| # | Update | Description |
|---|---|---|
| 4.1.1 | **Coupon Analytics** | Per-coupon usage stats: total uses, revenue generated, average order value with coupon |
| 4.1.2 | **A/B Testing for Campaigns** | Split audience into test groups, send different messages, compare performance |
| 4.1.3 | **Affiliate Payout Management** | Track pending payouts, mark as paid, generate payout reports |
| 4.1.4 | **Loyalty Customer Portal** | Customer-facing page showing their points balance, transaction history, available redemption rules |
| 4.1.5 | **Automatic Discount Engine Testing** | Ensure auto-discounts apply correctly at checkout based on configured conditions |
| 4.1.6 | **Bundle Offer Analytics** | Track bundle usage, revenue impact, most popular bundles |
| 4.1.7 | **Post-Purchase Review Requests** | Automatically send review request email/SMS X days after order delivery |

### 4.2 CMS & Store Pages (75% → 92%)

| # | Update | Description |
|---|---|---|
| 4.2.1 | **Landing Page Visual Builder** | Drag-and-drop section builder: hero banner, product grid, testimonials, CTA blocks |
| 4.2.2 | **Theme Customization** | Allow merchants to customize storefront theme: header style, footer layout, product card style |
| 4.2.3 | **Blog / Content Module** | Simple blog system for SEO: create posts, categories, tags, featured images |
| 4.2.4 | **Sitemap.xml Generation** | Auto-generate sitemap.xml including all products, categories, pages, blog posts |
| 4.2.5 | **301 Redirect Management** | Admin UI to manage URL redirects (e.g., when product slug changes) |
| 4.2.6 | **FAQ Customer-Facing Search** | Searchable FAQ page on storefront with category filtering |
| 4.2.7 | **Version History for Pages** | Track page content changes over time, ability to revert to previous versions |

### 4.3 Settings & Configuration Gaps (85% → 95%)

| # | Update | Description |
|---|---|---|
| 4.3.1 | **Work Group Granular Permissions** | Per-route permission enforcement (currently groups exist but not all routes check permissions) |
| 4.3.2 | **API Token Scope Picker UI** | Visual scope selector when creating API tokens (read/write per module) |
| 4.3.3 | **Scheduled Export Jobs** | Allow users to schedule recurring exports (e.g., "Email me orders export every Monday") |
| 4.3.4 | **Domain SSL Auto-Provisioning** | Auto-generate and install SSL certificate when custom domain is added |
| 4.3.5 | **Notification Template Preview** | Show a live preview of notification messages with sample data before enabling |
| 4.3.6 | **System Health Dashboard** | Show DB size, active sessions, background job status, error rate, response time metrics |
| 4.3.7 | **Multi-Store Support Preparation** | Data isolation architecture for future multi-tenant support (tenant_id in key tables) |

---

## 🔵 PRIORITY 4 — Specialized Modules

### 5.1 ZATCA E-Invoicing Compliance (60% → 90%)

| # | Update | Description |
|---|---|---|
| 5.1.1 | **ZATCA API Integration** | Implement the ZATCA Fatoora API: generate compliant XML invoices, sign with digital certificate |
| 5.1.2 | **QR Code Generation (ZATCA Format)** | Generate TLV-encoded QR codes per ZATCA specification on all invoices |
| 5.1.3 | **Onboarding Flow** | Step-by-step ZATCA onboarding: submit CSR, receive compliance certificate, switch to production |
| 5.1.4 | **Invoice Reporting** | Automatic reporting of B2B invoices to ZATCA API within 24 hours |
| 5.1.5 | **Credit/Debit Note Support** | Generate ZATCA-compliant credit notes for returns/refunds |
| 5.1.6 | **Compliance Dashboard** | Show ZATCA integration status, last sync, failed submissions, retry mechanism |

### 5.2 POS — Point of Sale (55% → 85%)

| # | Update | Description |
|---|---|---|
| 5.2.1 | **Product Quick Search** | Barcode scanner input + fast text search with autocomplete for POS product lookup |
| 5.2.2 | **Cart Management** | Add/remove products, modify quantities, apply discounts, add notes per item |
| 5.2.3 | **Payment Processing** | Support cash, card (via terminal), and split payments; display change due |
| 5.2.4 | **Receipt Generation** | Generate thermal-printer-compatible receipt (80mm width) with store branding |
| 5.2.5 | **Offline Mode** | Cache products locally, queue orders when offline, sync when connection restored |
| 5.2.6 | **Shift Management** | Open/close register, cash counting, shift reports (total sales, payment method breakdown) |
| 5.2.7 | **Customer Lookup** | Search existing customers, create new customer at POS, assign loyalty points |

---

## ⚪ PRIORITY 5 — Planned Integrations (5% → 50%)

> [!IMPORTANT]
> These are currently **placeholder pages only**. Reaching 50% means having functional MVP integrations.

### 6.1 WhatsApp Business Integration

| # | Update | Description |
|---|---|---|
| 6.1.1 | **WhatsApp Business API Setup** | Integrate with WhatsApp Cloud API (Meta) or BSP like Twilio/360dialog |
| 6.1.2 | **Order Notification Templates** | Send order confirmations, shipping updates, delivery confirmations via WhatsApp |
| 6.1.3 | **Two-Way Messaging** | Receive and respond to customer messages from admin panel |
| 6.1.4 | **Campaign Messages** | Send promotional messages to opted-in customers via WhatsApp |

### 6.2 Amazon Marketplace

| # | Update | Description |
|---|---|---|
| 6.2.1 | **Amazon SP-API Integration** | Connect to Amazon Seller Central via SP-API |
| 6.2.2 | **Product Sync** | Push products to Amazon, sync inventory levels bidirectionally |
| 6.2.3 | **Order Sync** | Pull Amazon orders into the system, update fulfillment status |
| 6.2.4 | **Pricing Sync** | Sync pricing and promotions between platforms |

### 6.3 Mobile App

| # | Update | Description |
|---|---|---|
| 6.3.1 | **REST API Completion** | Ensure all storefront features have clean JSON API endpoints for mobile consumption |
| 6.3.2 | **Push Notification Service** | Firebase Cloud Messaging (FCM) integration for order/promo notifications |
| 6.3.3 | **Mobile-Optimized Checkout** | Streamlined checkout API with Apple Pay / Google Pay support |

### 6.4 Financial Wallet & Billing

| # | Update | Description |
|---|---|---|
| 6.4.1 | **Store Wallet** | Internal wallet for merchants: track balance, withdrawals, commission deductions |
| 6.4.2 | **Subscription Billing** | Platform subscription management: plan tiers, billing cycles, auto-renewal |

---

## 🧪 PRIORITY 0+ — Test Coverage (10% → 70%)

> [!CAUTION]
> Test coverage is the **single biggest risk** in the current system. Without tests, any feature work risks introducing regressions.

### 7.1 Unit Tests Required

| Module | Test File | Tests Needed |
|---|---|---|
| Auth | `tests/test_auth.py` | Login, logout, invalid credentials, account lockout, 2FA flow, password hashing, JWT token generation/validation, role-based access |
| Catalog | `tests/test_catalog.py` | Product CRUD, variant management, category hierarchy, slug uniqueness, image upload, option handling |
| Customers | `tests/test_customers.py` | Customer CRUD, group assignment, address management, wishlist, points tracking |
| Inventory | `tests/test_inventory.py` | Stock add/subtract, warehouse transfer, movement logging, quantity constraint (≥0), audit flow |
| Sales | `tests/test_orders.py` | Order creation, status transitions (valid/invalid), total calculation, draft conversion, abandoned cart detection |
| Logistics | `tests/test_logistics.py` | Shipping rate calculation, zone matching, free shipping rules, carrier integration (mocked) |
| Payments | `tests/test_payments.py` | Gateway CRUD, transaction creation, webhook processing (valid/invalid/replay), refund flow, idempotency |
| Marketing | `tests/test_marketing.py` | Coupon validation (expiry, usage limits, min spend), bundle trigger logic, campaign scheduling |
| Loyalty | `tests/test_loyalty.py` | Points earning, redemption, balance tracking, expiry logic, rule validation |
| Settings | `tests/test_settings.py` | Config CRUD, maintenance mode toggle, business hours validation, tax calculation |

### 7.2 Integration Tests Required

| Test | Description |
|---|---|
| Full Order Flow | Create customer → Add to cart → Apply coupon → Checkout → Payment → Order created → Status update → Invoice generated |
| Inventory Sync | Order placed → Stock deducted → Cancel order → Stock restored |
| Loyalty Flow | Customer places order → Points earned → Customer redeems points → Discount applied → Points deducted |
| Webhook Processing | Simulate Moyasar/Stripe webhook → Verify transaction updated → Verify order status changed → Verify idempotency |

### 7.3 Test Infrastructure

| Item | Description |
|---|---|
| Test Database | Configure test to use in-memory SQLite or separate test database |
| Fixtures | Create reusable fixtures for: admin user, test customer, test product, test order |
| CI Pipeline | Set up GitHub Actions / GitLab CI to run tests on every push |
| Coverage Report | Add `pytest-cov` and require minimum 70% coverage |

---

## 📐 UI/UX Improvements (Cross-Cutting)

| # | Update | Description | Impact |
|---|---|---|---|
| 8.1 | **Mobile Responsiveness** | Audit and fix all admin pages for tablet/mobile breakpoints | High |
| 8.2 | **Accessibility (WCAG 2.1)** | Add ARIA labels, keyboard navigation, focus indicators, screen reader support | Medium |
| 8.3 | **Loading States** | Add skeleton loaders / spinners for all AJAX operations | Medium |
| 8.4 | **Toast Notifications** | Standardize success/error/warning toast notifications across all pages | Medium |
| 8.5 | **Form Validation UX** | Add real-time inline validation with clear error messages (not just server-side) | Medium |
| 8.6 | **Bulk Action Confirmations** | Add confirmation modals before destructive bulk actions (delete, archive) | Low |
| 8.7 | **Dark Mode** | Add optional dark mode toggle for admin panel | Low |
| 8.8 | **Performance Optimization** | Lazy-load images, paginate all list pages, add DB query indexes where needed | High |

---

## 🛠 Infrastructure & DevOps

| # | Update | Description | Impact |
|---|---|---|---|
| 9.1 | **Database Connection Pooling** | Replace `NullPool` in [database.py](file:///d:/Store/app/core/database.py) with proper connection pool for production | High |
| 9.2 | **Background Job Scheduler** | Implement Celery or APScheduler for: abandoned cart recovery, notification queue, export jobs, report generation | High |
| 9.3 | **File Storage Abstraction** | Move from local file storage to S3/MinIO for product images, logos, exports | High |
| 9.4 | **Email Service Integration** | Integrate SMTP or transactional email service (SendGrid/SES) for order confirmations, password resets, etc. | High |
| 9.5 | **Logging & Monitoring** | Centralized logging (ELK/Loki), uptime monitoring, error tracking (Sentry) | Medium |
| 9.6 | **Database Backups** | Automated daily database backups with retention policy | High |
| 9.7 | **Environment-Specific Config** | Ensure all secrets come from env vars, no defaults in production, validate on startup | Medium |
| 9.8 | **API Documentation** | Enable FastAPI auto-docs (`/docs`) with proper Pydantic schemas for all API endpoints | Medium |

---

## 📊 Total Effort Estimation

| Category | Items | Estimated Effort |
|---|---|---|
| 🔴 P0 — Bug Fixes | 7 items | ~2-3 days |
| 🔴 P0 — Test Coverage | 10+ test files | ~8-10 days |
| 🟠 P1 — Auth & Orders | 12 items | ~5-7 days |
| 🟠 P1 — Storefront | 10 items | ~12-15 days |
| 🟡 P2 — Analytics/Logistics/Payments | 21 items | ~10-12 days |
| 🟢 P3 — Marketing/CMS/Settings | 21 items | ~8-10 days |
| 🔵 P4 — ZATCA & POS | 13 items | ~8-10 days |
| ⚪ P5 — Integrations (MVP) | 14 items | ~15-20 days |
| 📐 UI/UX Cross-Cutting | 8 items | ~5-6 days |
| 🛠 Infrastructure | 8 items | ~5-7 days |
| **TOTAL** | **~114 items** | **~78-100 developer-days** |

---

## 📋 Recommended Implementation Order

```
Phase 1 (Week 1-2):    P0 Bug Fixes + Test Infrastructure + Core Tests
Phase 2 (Week 3-5):    P1 Storefront MVP (listing, detail, cart, checkout)
Phase 3 (Week 5-6):    P1 Auth hardening + Order management completion
Phase 4 (Week 7-8):    P2 Analytics deep-drill + Payment polish
Phase 5 (Week 9-10):   P2 Logistics API integration + Notifications
Phase 6 (Week 11-12):  P3 Marketing enhancements + CMS improvements
Phase 7 (Week 13-14):  P4 ZATCA compliance + POS improvements
Phase 8 (Week 15-16):  P5 WhatsApp + Amazon MVP
Phase 9 (Week 17-18):  UI/UX polish + Infrastructure + Performance
Phase 10 (Week 19-20): Final testing, QA, deployment preparation
```

> **After completing Phases 1-7 (~14 weeks)**, the system should reach the **95% target** for all core modules. Phases 8-10 are stretch goals that could push the system to **97-98%**.
