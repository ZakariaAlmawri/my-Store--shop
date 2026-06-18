"""
Enterprise Store Platform — Application Entry Point
Slim configuration: app creation, middleware, routing, startup.
All seed/startup logic lives in app/startup.py.
"""
import asyncio
import sys

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.core.config import settings
from app.core.startup_checks import verify_production_secrets

# ── Startup Validation ────────────────────────────────────────────────────
verify_production_secrets()

# ── Import Routers ────────────────────────────────────────────────────────
from app.modules.auth.routes import router as auth_router
from app.modules.inventory.routes import router as inventory_router
from app.modules.sales.routes import router as sales_router
from app.modules.settings.routes import router as settings_router
from app.modules.catalog.routes import router as catalog_router
from app.modules.customers.routes import router as customers_router
from app.modules.marketing.routes import router as marketing_router, page_router as marketing_page_router
from app.modules.loyalty.routes import router as loyalty_router, page_router as loyalty_page_router
from app.modules.store.routes import page_router as store_page_router, router as store_api_router, root_router as store_root_router
from app.modules.storefront.routes import router as storefront_router
from app.modules.analytics.routes import router as analytics_router
from app.modules.payments.routes import router as payments_router
from app.modules.logistics.routes import router as logistics_router
from app.modules.zatca.routes import router as zatca_router
from app.modules.invoices.routes import router as invoices_router

# ── App Creation ──────────────────────────────────────────────────────────
app = FastAPI(title="Enterprise Store Platform", version="2.0.0")

# ── Rate Limiter & Exceptions ─────────────────────────────────────────────
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.rate_limit import limiter
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.core.exceptions import global_exception_handler, http_exception_handler, validation_exception_handler

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_exception_handler(Exception, global_exception_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)

# ── Middleware ────────────────────────────────────────────────────────────
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from app.middlewares.maintenance import MaintenanceMiddleware
from app.middlewares.settings_context import StoreSettingsMiddleware
from app.core.currency_middleware import CurrencyMiddleware
from app.middlewares.security_headers import SecurityHeadersMiddleware
from app.middlewares.csrf import CSRFMiddleware
from app.middlewares.csrf import CSRFMiddleware
from app.middlewares.correlation import CorrelationIdMiddleware
from app.middlewares.force_password_change import ForcePasswordChangeMiddleware
from app.middlewares.session_timeout import SessionTimeoutMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler
from app.core.rate_limit import limiter




# Note: Middlewares execute in reverse order of addition. The last added runs first.
# Session must be below CSRF so that CSRF can read request.session.
app.add_middleware(MaintenanceMiddleware)
app.add_middleware(MaintenanceMiddleware)
app.add_middleware(StoreSettingsMiddleware)
app.add_middleware(CurrencyMiddleware)

# Enforce password change for users with default passwords
app.add_middleware(ForcePasswordChangeMiddleware)


# Cross-Site Request Forgery Protection (Executes after Session is loaded)
app.add_middleware(CSRFMiddleware, secret=settings.csrf_secret)

# Session Timeout (Executes after Session is loaded)
app.add_middleware(SessionTimeoutMiddleware)

app.add_middleware(SessionMiddleware, 
                   secret_key=settings.session_secret_key,
                   https_only=settings.cookie_secure,
                   same_site=settings.cookie_samesite)


# Correlation ID (Very early in the stack so all downstream logs capture it)
app.add_middleware(CorrelationIdMiddleware)

# Security Response Headers
app.add_middleware(SecurityHeadersMiddleware, is_production=settings.is_production())

# CORS Restrictions
app.add_middleware(CORSMiddleware,
                   allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
                   allow_credentials=True,
                   allow_methods=["*"],
                   allow_headers=["*"])

# ── Static Files ──────────────────────────────────────────────────────────
app.mount("/static", StaticFiles(directory="static"), name="static")

# ── Exports Directory (async export job outputs) ──────────────────────────
import os
_exports_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "exports")
os.makedirs(_exports_dir, exist_ok=True)
app.mount("/exports", StaticFiles(directory=_exports_dir), name="exports")

# ── Include Routers ───────────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(inventory_router)
app.include_router(sales_router)
app.include_router(settings_router)
app.include_router(catalog_router)
app.include_router(customers_router)
app.include_router(marketing_router)
app.include_router(marketing_page_router)
app.include_router(loyalty_router)
app.include_router(loyalty_page_router)
app.include_router(store_page_router)
app.include_router(store_api_router)
app.include_router(store_root_router)
app.include_router(analytics_router)
app.include_router(payments_router)
app.include_router(logistics_router)
app.include_router(storefront_router)
app.include_router(zatca_router)
app.include_router(invoices_router)

# ── Admin Redirect ────────────────────────────────────────────────────────
@app.get("/admin")
async def admin_redirect():
    return RedirectResponse(url="/login")

# ── Templates ─────────────────────────────────────────────────────────────
templates = Jinja2Templates(directory="templates")

@app.get("/dashboard")
async def main_dashboard(request: Request):
    return templates.TemplateResponse("dashboard/index.html", {"request": request})

# ── Placeholder Routes (Under Development) ────────────────────────────────
@app.get("/channels/amazon")
async def channels_amazon(request: Request):
    return templates.TemplateResponse("coming_soon.html", {"request": request, "page_title": "الربط مع أمازون"})

@app.get("/channels/mobile-app")
async def channels_mobile_app(request: Request):
    return templates.TemplateResponse("coming_soon.html", {"request": request, "page_title": "تطبيق المتجر"})

@app.get("/financials/wallet")
async def financials_wallet(request: Request):
    return templates.TemplateResponse("coming_soon.html", {"request": request, "page_title": "المحفظة"})

@app.get("/financials/billing")
async def financials_billing(request: Request):
    return templates.TemplateResponse("coming_soon.html", {"request": request, "page_title": "الفوترة"})

@app.get("/services/integrations/whatsapp")
async def integrations_whatsapp(request: Request):
    return templates.TemplateResponse("coming_soon.html", {"request": request, "page_title": "رسائل الوتساب"})

@app.get("/services/integrations/financing")
async def integrations_financing(request: Request):
    return templates.TemplateResponse("coming_soon.html", {"request": request, "page_title": "التمويل"})


# ── Startup Event ─────────────────────────────────────────────────────────
from app.startup import run_startup

@app.on_event("startup")
async def startup():
    await run_startup()
# trigger reload
