"""
Logistics Routes — Shipping Companies, Zones, Rates, Drivers, Webhooks, Labels.

New REST API for Shipping Companies management (JSON endpoints):
  GET    /api/shipping-companies
  POST   /api/shipping-companies
  GET    /api/shipping-companies/{id}
  PUT    /api/shipping-companies/{id}
  DELETE /api/shipping-companies/{id}
  PATCH  /api/shipping-companies/{id}/toggle-status
  POST   /api/shipping-companies/{id}/test-connection
  GET    /api/shipping-companies/{id}/reveal-secrets
"""
import traceback
import re
import math
import httpx
from datetime import datetime, date

from fastapi import APIRouter, Depends, Request, Form, HTTPException, Query, Body
from fastapi.responses import RedirectResponse, JSONResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from typing import Optional

from app.core.database import get_db
from app.dependencies import get_current_admin_user
from app.modules.logistics.services import LogisticsService
from app.modules.logistics.models import (
    ShippingCompany, ShippingZone, ShippingRate, Driver, OrderAssignment,
    ShippingZoneCompany, ShippingMethod, ShippingMethodCompany,
    ShippingMethodZone, ShippingSetting, FreeShippingRule,
    Shipment, ShipmentStatusHistory,
)
from app.core.logger import get_logger

logger = get_logger()
from app.modules.auth.models import User

router = APIRouter(tags=["Logistics"])
templates = Jinja2Templates(directory="templates")


# ═══════════════════════════════════════════════════════════════════════════════
# SHIPPING COMPANIES — JSON REST API
# ═══════════════════════════════════════════════════════════════════════════════

def _slugify(name: str) -> str:
    """Generate a URL-safe slug from a company name."""
    slug = name.lower().strip()
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)
    slug = re.sub(r'[\s-]+', '-', slug).strip('-')
    return slug or "company"


@router.get("/api/shipping-companies")
async def api_list_shipping_companies(
    search: str = Query("", description="Search by name or contract number"),
    status: str = Query("", description="Filter: active | inactive"),
    type: str = Query("", description="Filter: api | manual"),
    sort_by: str = Query("id", description="Sort field: name | status | expiry | id"),
    sort_dir: str = Query("desc", description="asc | desc"),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    """List shipping companies with filtering, sorting, and pagination."""
    query = select(ShippingCompany).where(ShippingCompany.deleted_at.is_(None))

    # Search
    if search:
        search_pattern = f"%{search}%"
        query = query.where(
            or_(
                ShippingCompany.name.ilike(search_pattern),
                ShippingCompany.contract_number.ilike(search_pattern),
            )
        )

    # Filter by status
    if status == "active":
        query = query.where(ShippingCompany.is_active == True)
    elif status == "inactive":
        query = query.where(ShippingCompany.is_active == False)

    # Filter by integration type
    if type in ("api", "manual"):
        query = query.where(ShippingCompany.integration_type == type)

    # Count total before pagination
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # Sorting
    sort_column = {
        "name": ShippingCompany.name,
        "status": ShippingCompany.is_active,
        "expiry": ShippingCompany.contract_end_date,
    }.get(sort_by, ShippingCompany.id)

    if sort_dir == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())

    # Pagination
    offset = (page - 1) * per_page
    query = query.offset(offset).limit(per_page)

    result = await db.execute(query)
    companies = result.scalars().all()

    return {
        "companies": [c.to_list_dict() for c in companies],
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": math.ceil(total / per_page) if total else 0,
    }


@router.post("/api/shipping-companies")
async def api_create_shipping_company(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    """Create a new shipping company."""
    body = await request.json()

    name = (body.get("name") or "").strip()
    if not name or len(name) < 2:
        raise HTTPException(400, "Company name is required (min 2 chars)")

    integration_type = body.get("integration_type", "manual")
    if integration_type not in ("api", "manual"):
        raise HTTPException(400, "integration_type must be 'api' or 'manual'")

    # Generate unique slug
    base_slug = _slugify(name)
    slug = base_slug
    counter = 1
    while True:
        existing = await db.execute(
            select(ShippingCompany).where(ShippingCompany.slug == slug)
        )
        if not existing.scalar_one_or_none():
            break
        slug = f"{base_slug}-{counter}"
        counter += 1

    company = ShippingCompany(
        name=name,
        slug=slug,
        logo_url=body.get("logo_url"),
        is_active=body.get("is_active", True),
        country_coverage=body.get("country_coverage", []),
        integration_type=integration_type,
        contract_number=body.get("contract_number"),
        notes=body.get("notes"),
        api_base_url=body.get("api_base_url"),
        account_number=body.get("account_number"),
        webhook_url=body.get("webhook_url"),
    )

    # Parse dates safely
    for field in ("contract_start_date", "contract_end_date"):
        val = body.get(field)
        if val:
            try:
                setattr(company, field, date.fromisoformat(val))
            except ValueError:
                raise HTTPException(400, f"Invalid date format for {field}")

    # Encrypted secrets
    if body.get("api_key"):
        company.api_key = body["api_key"]
    if body.get("api_secret"):
        company.api_secret = body["api_secret"]
    if body.get("webhook_secret"):
        company.webhook_secret = body["webhook_secret"]

    db.add(company)
    await db.commit()
    await db.refresh(company)

    return {"success": True, "company": company.to_list_dict()}


@router.get("/api/shipping-companies/{company_id}")
async def api_get_shipping_company(
    company_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    """Get a single shipping company (secrets masked)."""
    company = await _get_company_or_404(db, company_id)
    return {"company": company.to_detail_dict()}


@router.put("/api/shipping-companies/{company_id}")
async def api_update_shipping_company(
    company_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    """Update an existing shipping company."""
    company = await _get_company_or_404(db, company_id)
    body = await request.json()

    # Updatable scalar fields
    for field in (
        "name", "logo_url", "country_coverage", "integration_type",
        "contract_number", "api_base_url", "account_number",
        "webhook_url", "notes", "tracking_url_template",
    ):
        if field in body:
            setattr(company, field, body[field])

    # "is_active" must be explicit bool
    if "is_active" in body:
        company.is_active = bool(body["is_active"])

    # Date fields
    for field in ("contract_start_date", "contract_end_date"):
        if field in body:
            val = body[field]
            if val:
                try:
                    setattr(company, field, date.fromisoformat(val))
                except ValueError:
                    raise HTTPException(400, f"Invalid date format for {field}")
            else:
                setattr(company, field, None)

    # Encrypted secret fields — only update if value explicitly provided
    if "api_key" in body and body["api_key"]:
        company.api_key = body["api_key"]
    if "api_secret" in body and body["api_secret"]:
        company.api_secret = body["api_secret"]
    if "webhook_secret" in body and body["webhook_secret"]:
        company.webhook_secret = body["webhook_secret"]

    # Re-generate slug if name changed
    if "name" in body:
        new_slug = _slugify(body["name"])
        if new_slug != company.slug:
            existing = await db.execute(
                select(ShippingCompany).where(
                    ShippingCompany.slug == new_slug,
                    ShippingCompany.id != company.id,
                )
            )
            if not existing.scalar_one_or_none():
                company.slug = new_slug

    await db.commit()
    await db.refresh(company)
    return {"success": True, "company": company.to_list_dict()}


@router.delete("/api/shipping-companies/{company_id}")
async def api_delete_shipping_company(
    company_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    """Soft-delete a shipping company."""
    company = await _get_company_or_404(db, company_id)
    company.deleted_at = datetime.utcnow()
    company.is_active = False
    await db.commit()
    return {"success": True}


@router.patch("/api/shipping-companies/{company_id}/toggle-status")
async def api_toggle_shipping_company_status(
    company_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    """Toggle active/inactive status."""
    company = await _get_company_or_404(db, company_id)
    company.is_active = not company.is_active
    await db.commit()
    return {"success": True, "is_active": company.is_active}


@router.post("/api/shipping-companies/{company_id}/test-connection")
async def api_test_connection(
    company_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    """
    Test API connection by making a lightweight HEAD/GET request
    to the company's api_base_url with a short timeout.
    """
    company = await _get_company_or_404(db, company_id)

    if company.integration_type != "api":
        raise HTTPException(400, "This company uses manual integration")

    url = company.api_base_url
    if not url:
        raise HTTPException(400, "No API Base URL configured")

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(url)
            return {
                "success": True,
                "status_code": resp.status_code,
                "message": f"Connection successful — HTTP {resp.status_code}",
            }
    except httpx.TimeoutException:
        return {"success": False, "message": "Connection timed out after 10 seconds"}
    except httpx.ConnectError:
        return {"success": False, "message": "Could not connect to the server"}
    except Exception as e:
        return {"success": False, "message": f"Connection failed: {str(e)}"}


@router.get("/api/shipping-companies/{company_id}/reveal-secrets")
async def api_reveal_secrets(
    company_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    """Return unmasked secrets — requires admin authentication (already enforced)."""
    company = await _get_company_or_404(db, company_id)
    return {"company": company.to_reveal_dict()}


async def _get_company_or_404(db: AsyncSession, company_id: int) -> ShippingCompany:
    """Helper to fetch a non-deleted company or raise 404."""
    stmt = select(ShippingCompany).where(
        ShippingCompany.id == company_id,
        ShippingCompany.deleted_at.is_(None),
    )
    result = await db.execute(stmt)
    company = result.scalar_one_or_none()
    if not company:
        raise HTTPException(404, "Shipping company not found")
    return company


# ═══════════════════════════════════════════════════════════════════════════════
# ADMIN PAGE ROUTES (HTML)
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/services/logistics/companies")
async def admin_logistics_companies(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    """Render the SPA-style shipping companies management page."""
    return templates.TemplateResponse("logistics/companies.html", {
        "request": request,
    })


@router.post("/services/logistics/companies/{company_id}/toggle")
async def toggle_shipping_company(
    company_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    """Legacy toggle endpoint (kept for backward compatibility)."""
    stmt = select(ShippingCompany).where(ShippingCompany.id == company_id)
    result = await db.execute(stmt)
    company = result.scalar_one_or_none()

    if not company:
        raise HTTPException(404, "Company not found")

    company.is_active = not company.is_active
    await db.commit()
    return JSONResponse({"success": True})


# ═══════════════════════════════════════════════════════════════════════════════
# SHIPPING API ROUTES (Storefront)
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/api/logistics/rates")
async def get_shipping_rates(
    city: str,
    weight: float = Query(1.0),
    subtotal: float = Query(0.0),
    db: AsyncSession = Depends(get_db),
):
    """Fetch available shipping options for the given city."""
    options = await LogisticsService.get_available_shipping_options(db, city, weight, subtotal)
    for opt in options:
        opt["company_logo"] = (
            f"/static/images/logistics/{opt['company_name'].lower()}.svg"
            if not opt.get("company_logo")
            else opt["company_logo"]
        )
    return {"options": options}


@router.post("/api/logistics/shipments")
async def create_shipment(
    order_id: int = Form(...),
    company_slug: str = Form("aramex"),
    db: AsyncSession = Depends(get_db),
):
    """Create a shipment (AWB) for an order using a 3PL provider."""
    try:
        result = await LogisticsService.create_shipment_awb(db, order_id, company_slug)
        return result
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        logger.exception(f"Error generating AWB: {str(e)}")
        raise HTTPException(500, "Error generating AWB")


@router.get("/api/logistics/shipments/{awb}/track")
async def track_shipment(
    awb: str,
    company_slug: str = Query("aramex"),
    db: AsyncSession = Depends(get_db),
):
    """Track a shipment by AWB number."""
    try:
        result = await LogisticsService.track_shipment(db, awb, company_slug)
        if not result.get("success"):
            raise HTTPException(400, result.get("error", "Error tracking shipment"))
        return result
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        logger.exception(f"Error tracking shipment: {str(e)}")
        raise HTTPException(500, "Error tracking shipment")


# ═══════════════════════════════════════════════════════════════════════════════
# ZONES, RATES, DRIVERS ADMIN
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/services/logistics/zones")
async def admin_logistics_zones(
    request: Request,
    current_user=Depends(get_current_admin_user),
):
    """Render the SPA-style shipping zones management page."""
    return templates.TemplateResponse("logistics/zones.html", {"request": request})


@router.get("/services/logistics/methods")
async def admin_logistics_methods(
    request: Request,
    current_user=Depends(get_current_admin_user),
):
    """Render the SPA-style shipping methods management page."""
    return templates.TemplateResponse("logistics/methods.html", {"request": request})


@router.get("/services/logistics/settings")
async def admin_logistics_settings(
    request: Request,
    current_user=Depends(get_current_admin_user),
):
    """Render the shipping settings page."""
    return templates.TemplateResponse("logistics/settings.html", {"request": request})


@router.get("/services/logistics/rates")
async def admin_logistics_rates(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = (
        select(ShippingRate)
        .options(
            selectinload(ShippingRate.company),
            selectinload(ShippingRate.zone),
            selectinload(ShippingRate.method),
        )
        .order_by(ShippingRate.id.desc())
    )
    result = await db.execute(stmt)
    rates = result.scalars().all()

    stmt_comp = select(ShippingCompany).where(
        ShippingCompany.is_active == True,
        ShippingCompany.deleted_at.is_(None),
    )
    companies = (await db.execute(stmt_comp)).scalars().all()

    stmt_zones = select(ShippingZone).where(
        ShippingZone.status == True,
        ShippingZone.deleted_at.is_(None),
    )
    zones = (await db.execute(stmt_zones)).scalars().all()

    stmt_methods = select(ShippingMethod).where(
        ShippingMethod.status == True,
        ShippingMethod.deleted_at.is_(None),
    )
    methods = (await db.execute(stmt_methods)).scalars().all()

    return templates.TemplateResponse("logistics/rates.html", {
        "request": request,
        "rates": rates,
        "companies": companies,
        "zones": zones,
        "methods": methods,
    })


@router.post("/services/logistics/rates/add")
async def add_shipping_rate(
    company_id: int = Form(...),
    zone_id: int = Form(...),
    method_id: int = Form(None),
    base_cost: float = Form(...),
    per_kg_cost: float = Form(...),
    estimated_delivery_days: str = Form(""),
    free_shipping_threshold: float = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    rate = ShippingRate(
        company_id=company_id, zone_id=zone_id,
        method_id=method_id if method_id else None,
        base_cost=base_cost, per_kg_cost=per_kg_cost,
        estimated_delivery_days=estimated_delivery_days,
        free_shipping_threshold=free_shipping_threshold,
    )
    db.add(rate)
    await db.commit()
    return RedirectResponse(url="/services/logistics/rates", status_code=303)


@router.delete("/api/admin/logistics/rates/{rate_id}")
async def delete_shipping_rate(
    rate_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(ShippingRate).where(ShippingRate.id == rate_id)
    rate = (await db.execute(stmt)).scalar_one_or_none()
    if rate:
        await db.delete(rate)
        await db.commit()
        return JSONResponse({"success": True})
    raise HTTPException(404, "Rate not found")


@router.get("/services/logistics/drivers")
async def admin_logistics_drivers(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(Driver).order_by(Driver.id.desc())
    result = await db.execute(stmt)
    drivers = result.scalars().all()
    return templates.TemplateResponse("logistics/drivers.html", {
        "request": request, "drivers": drivers
    })


@router.post("/services/logistics/drivers/add")
async def add_driver(
    name: str = Form(...),
    phone: str = Form(...),
    vehicle_details: str = Form(""),
    is_active: str = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    driver = Driver(
        name=name, phone=phone,
        vehicle_details=vehicle_details,
        is_active=True if is_active else False,
    )
    db.add(driver)
    try:
        await db.commit()
    except Exception:
        await db.rollback()
    return RedirectResponse(url="/services/logistics/drivers", status_code=303)


@router.delete("/api/admin/logistics/drivers/{driver_id}")
async def delete_driver(
    driver_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(Driver).where(Driver.id == driver_id)
    driver = (await db.execute(stmt)).scalar_one_or_none()
    if driver:
        await db.delete(driver)
        await db.commit()
        return JSONResponse({"success": True})
    raise HTTPException(404, "Driver not found")


@router.get("/api/logistics/drivers/active")
async def get_active_drivers(db: AsyncSession = Depends(get_db)):
    stmt = select(Driver).where(Driver.is_active == True)
    drivers = (await db.execute(stmt)).scalars().all()
    return {"drivers": [{"id": d.id, "name": d.name} for d in drivers]}


@router.post("/api/admin/logistics/assignments")
async def assign_order_to_driver(
    order_id: int = Form(...),
    driver_id: int = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(OrderAssignment).where(OrderAssignment.order_id == order_id)
    existing = (await db.execute(stmt)).scalar_one_or_none()

    if existing:
        existing.driver_id = driver_id
    else:
        assignment = OrderAssignment(
            order_id=order_id, driver_id=driver_id, status="assigned"
        )
        db.add(assignment)

    from app.modules.sales.models import Order, OrderStatus
    stmt_order = select(Order).where(Order.id == order_id)
    order = (await db.execute(stmt_order)).scalar_one_or_none()
    if order:
        order.status = OrderStatus.SHIPPING
        order.tracking_number = f"LOCAL-{driver_id}-{order_id}"

    await db.commit()
    return {"success": True, "message": "Order assigned to driver successfully"}


# ═══════════════════════════════════════════════════════════════════════════════
# CARRIER WEBHOOK
# ═══════════════════════════════════════════════════════════════════════════════

@router.post("/api/logistics/webhook/{carrier}")
async def carrier_webhook(
    carrier: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Receives carrier status update callbacks (Aramex, SMSA, etc.)."""
    import logging
    logger = logging.getLogger(__name__)

    try:
        body = await request.json()
    except Exception:
        body = dict(await request.form())

    logger.info(f"Webhook received from {carrier}: {body}")

    awb = (
        body.get("AWB") or body.get("awb")
        or body.get("tracking_number") or body.get("ShipmentNumber", "")
    )
    status_raw = body.get("Status") or body.get("status") or body.get("UpdateCode", "")
    detail = body.get("Detail") or body.get("detail") or body.get("UpdateDescription", "")

    if not awb:
        return JSONResponse({"error": "Missing AWB/tracking number"}, status_code=400)

    from app.modules.sales.models import Order, OrderStatus, OrderStatusHistory
    stmt = select(Order).where(Order.tracking_number == awb)
    result = await db.execute(stmt)
    order = result.scalar_one_or_none()

    if not order:
        logger.warning(f"Webhook: Order with AWB {awb} not found")
        return JSONResponse({"received": True, "matched": False})

    status_map = {
        "delivered": OrderStatus.COMPLETED,
        "out_for_delivery": OrderStatus.SHIPPING,
        "picked_up": OrderStatus.SHIPPING,
        "in_transit": OrderStatus.SHIPPING,
        "returned": OrderStatus.RETURNED,
        "cancelled": OrderStatus.CANCELLED,
    }
    status_key = status_raw.lower().replace(" ", "_")
    new_status = status_map.get(status_key)

    if new_status and order.status != new_status:
        old_status = order.status.value if order.status else "unknown"
        order.status = new_status

        db.add(OrderStatusHistory(
            order_id=order.id,
            old_status=old_status,
            new_status=new_status.value,
            changed_by=f"Webhook:{carrier}",
            created_at=datetime.utcnow().isoformat(),
        ))

        if new_status == OrderStatus.COMPLETED:
            order.payment_status = "paid"

        await db.commit()
        logger.info(f"Order #{order.id} status updated to {new_status.value} via {carrier} webhook")

    return JSONResponse({"received": True, "matched": True, "order_id": order.id})


# ═══════════════════════════════════════════════════════════════════════════════
# SHIPPING LABEL
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/api/logistics/shipments/{order_id}/label")
async def print_shipping_label(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    """Returns a printable shipping label for an order."""
    from app.modules.sales.models import Order, ShippingAddress

    stmt = (
        select(Order)
        .where(Order.id == order_id)
        .options(selectinload(Order.shipping_address), selectinload(Order.customer))
    )
    result = await db.execute(stmt)
    order = result.unique().scalar_one_or_none()

    if not order:
        raise HTTPException(404, "Order not found")

    from app.modules.settings.service import ConfigurationService
    settings = await ConfigurationService.get_settings(db)

    label_html = f"""
    <html dir="rtl" lang="ar">
    <head>
        <meta charset="utf-8">
        <title>بوليصة شحن — طلب #{order.id}</title>
        <style>
            body {{ font-family: Tahoma, sans-serif; padding: 20px; }}
            .label {{ border: 2px solid #333; padding: 20px; max-width: 400px; margin: 0 auto; }}
            .label h2 {{ text-align: center; margin: 0 0 15px; border-bottom: 2px solid #333; padding-bottom: 10px; }}
            .row {{ display: flex; justify-content: space-between; margin-bottom: 8px; }}
            .barcode {{ text-align: center; font-size: 24px; font-weight: bold; letter-spacing: 8px; margin: 15px 0; padding: 10px; background: #f0f0f0; }}
            @media print {{ body {{ padding: 0; }} }}
        </style>
    </head>
    <body>
        <div class="label">
            <h2>{settings.store_name if settings else 'المتجر'}</h2>
            <div class="row"><span>رقم الطلب:</span><strong>#{order.id}</strong></div>
            <div class="row"><span>العميل:</span><strong>{order.customer.name if order.customer else '—'}</strong></div>
            <div class="row"><span>الجوال:</span><strong>{order.customer.mobile if order.customer else '—'}</strong></div>
            <div class="row"><span>العنوان:</span><strong>{order.shipping_address.address_lines if order.shipping_address else '—'}</strong></div>
            <div class="barcode">{order.tracking_number or f'ORD-{order.id}'}</div>
            <div class="row"><span>الإجمالي:</span><strong>{order.total_amount} ر.س</strong></div>
            <div class="row"><span>الدفع:</span><strong>{order.payment_method or 'COD'}</strong></div>
        </div>
        <script>window.print();</script>
    </body>
    </html>
    """
    return HTMLResponse(content=label_html)


# ═══════════════════════════════════════════════════════════════════════════════
# SHIPPING ZONES — REST API
# ═══════════════════════════════════════════════════════════════════════════════

COUNTRIES_LIST = [
    {"code": "SA", "name_ar": "المملكة العربية السعودية", "name_en": "Saudi Arabia", "flag": "🇸🇦",
     "cities": ["الرياض", "جدة", "مكة المكرمة", "المدينة المنورة", "الدمام", "الخبر", "الطائف", "تبوك", "بريدة", "خميس مشيط", "حائل", "نجران", "الجبيل", "ينبع", "أبها", "عرعر", "سكاكا", "جازان", "القطيف", "الأحساء"]},
    {"code": "AE", "name_ar": "الإمارات العربية المتحدة", "name_en": "United Arab Emirates", "flag": "🇦🇪",
     "cities": ["دبي", "أبوظبي", "الشارقة", "عجمان", "رأس الخيمة", "الفجيرة", "أم القيوين"]},
    {"code": "KW", "name_ar": "الكويت", "name_en": "Kuwait", "flag": "🇰🇼",
     "cities": ["مدينة الكويت", "حولي", "الأحمدي", "الجهراء", "الفروانية", "مبارك الكبير"]},
    {"code": "BH", "name_ar": "البحرين", "name_en": "Bahrain", "flag": "🇧🇭",
     "cities": ["المنامة", "المحرق", "الرفاع", "مدينة عيسى", "مدينة حمد", "سترة"]},
    {"code": "QA", "name_ar": "قطر", "name_en": "Qatar", "flag": "🇶🇦",
     "cities": ["الدوحة", "الوكرة", "الخور", "الريان", "أم صلال", "الشمال"]},
    {"code": "OM", "name_ar": "عمان", "name_en": "Oman", "flag": "🇴🇲",
     "cities": ["مسقط", "صلالة", "صحار", "نزوى", "صور", "البريمي"]},
    {"code": "EG", "name_ar": "مصر", "name_en": "Egypt", "flag": "🇪🇬",
     "cities": ["القاهرة", "الإسكندرية", "الجيزة", "شرم الشيخ", "الأقصر", "أسوان", "المنصورة", "طنطا", "الزقازيق", "بورسعيد"]},
    {"code": "JO", "name_ar": "الأردن", "name_en": "Jordan", "flag": "🇯🇴",
     "cities": ["عمان", "إربد", "الزرقاء", "العقبة", "السلط", "مأدبا"]},
    {"code": "IQ", "name_ar": "العراق", "name_en": "Iraq", "flag": "🇮🇶",
     "cities": ["بغداد", "البصرة", "أربيل", "النجف", "كربلاء", "الموصل"]},
    {"code": "LB", "name_ar": "لبنان", "name_en": "Lebanon", "flag": "🇱🇧",
     "cities": ["بيروت", "طرابلس", "صيدا", "جونية", "زحلة"]},
    {"code": "YE", "name_ar": "اليمن", "name_en": "Yemen", "flag": "🇾🇪",
     "cities": ["صنعاء", "عدن", "تعز", "الحديدة", "إب"]},
    {"code": "SD", "name_ar": "السودان", "name_en": "Sudan", "flag": "🇸🇩",
     "cities": ["الخرطوم", "أم درمان", "بورتسودان", "كسلا"]},
    {"code": "LY", "name_ar": "ليبيا", "name_en": "Libya", "flag": "🇱🇾",
     "cities": ["طرابلس", "بنغازي", "مصراتة", "سبها"]},
    {"code": "MA", "name_ar": "المغرب", "name_en": "Morocco", "flag": "🇲🇦",
     "cities": ["الرباط", "الدار البيضاء", "مراكش", "فاس", "طنجة", "أكادير"]},
    {"code": "TN", "name_ar": "تونس", "name_en": "Tunisia", "flag": "🇹🇳",
     "cities": ["تونس", "صفاقس", "سوسة", "القيروان"]},
    {"code": "DZ", "name_ar": "الجزائر", "name_en": "Algeria", "flag": "🇩🇿",
     "cities": ["الجزائر", "وهران", "قسنطينة", "عنابة"]},
    {"code": "TR", "name_ar": "تركيا", "name_en": "Turkey", "flag": "🇹🇷",
     "cities": ["إسطنبول", "أنقرة", "إزمير", "أنطاليا", "بورصا"]},
    {"code": "US", "name_ar": "الولايات المتحدة", "name_en": "United States", "flag": "🇺🇸",
     "cities": ["New York", "Los Angeles", "Chicago", "Houston", "Miami"]},
    {"code": "GB", "name_ar": "المملكة المتحدة", "name_en": "United Kingdom", "flag": "🇬🇧",
     "cities": ["London", "Manchester", "Birmingham", "Liverpool"]},
]


@router.get("/api/countries")
async def get_countries_list(current_user=Depends(get_current_admin_user)):
    """Return list of countries with flags and cities."""
    return {"countries": COUNTRIES_LIST}

@router.get("/api/logistics/shipping-zones/countries")
async def api_get_shipping_countries(db: AsyncSession = Depends(get_db)):
    stmt = select(ShippingZone.country_code).where(ShippingZone.status == True, ShippingZone.deleted_at.is_(None)).distinct()
    res = await db.execute(stmt)
    active_codes = res.scalars().all()
    
    result = []
    for c in COUNTRIES_LIST:
        if c["code"] in active_codes or not active_codes:
            result.append(c)
    return {"countries": result if active_codes else COUNTRIES_LIST}

@router.get("/api/logistics/shipping-zones/cities")
async def api_get_shipping_cities(country_code: str, db: AsyncSession = Depends(get_db)):
    stmt = select(ShippingZone.cities).where(
        ShippingZone.country_code == country_code,
        ShippingZone.status == True,
        ShippingZone.deleted_at.is_(None)
    )
    res = await db.execute(stmt)
    cities_lists = res.scalars().all()
    
    unique_cities = set()
    for clist in cities_lists:
        if clist:
            unique_cities.update(clist)
            
    if not unique_cities:
        for c in COUNTRIES_LIST:
            if c["code"] == country_code:
                unique_cities.update(c.get("cities", []))
                break
                
    return {"cities": sorted(list(unique_cities))}

@router.get("/api/logistics/shipping-options-for-order")
async def get_shipping_options_for_order(
    city: str,
    weight: float = Query(0.0),
    subtotal: float = Query(0.0),
    db: AsyncSession = Depends(get_db),
):
    options = await LogisticsService.get_available_shipping_options(db, city, weight, subtotal)
    for opt in options:
        opt["company_logo"] = (
            f"/static/images/logistics/{opt['company_name'].lower()}.svg"
            if not opt.get("company_logo")
            else opt["company_logo"]
        )
    return {"options": options}


@router.get("/api/shipping-zones")
async def api_list_shipping_zones(
    search: str = Query(""),
    status: str = Query(""),
    zone_type: str = Query(""),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    """List shipping zones with filtering."""
    query = select(ShippingZone).where(ShippingZone.deleted_at.is_(None))

    if search:
        pattern = f"%{search}%"
        query = query.where(
            or_(ShippingZone.name_ar.ilike(pattern), ShippingZone.name_en.ilike(pattern))
        )
    if status == "active":
        query = query.where(ShippingZone.status == True)
    elif status == "inactive":
        query = query.where(ShippingZone.status == False)
    if zone_type in ("country", "region", "city"):
        query = query.where(ShippingZone.zone_type == zone_type)

    query = query.options(
        selectinload(ShippingZone.zone_companies).selectinload(ShippingZoneCompany.company)
    ).order_by(ShippingZone.sort_order.asc(), ShippingZone.id.desc())

    result = await db.execute(query)
    zones = result.unique().scalars().all()

    return {"zones": [z.to_dict() for z in zones]}


@router.post("/api/shipping-zones")
async def api_create_shipping_zone(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    body = await request.json()
    name_ar = (body.get("name_ar") or "").strip()
    if not name_ar:
        raise HTTPException(400, "اسم المنطقة بالعربية مطلوب")

    zone = ShippingZone(
        name=name_ar,
        name_ar=name_ar,
        name_en=(body.get("name_en") or "").strip(),
        zone_type=body.get("zone_type", "region"),
        country_code=body.get("country_code"),
        cities=body.get("cities", []),
        sort_order=body.get("sort_order", 0),
        status=body.get("status", True),
        delivery_days_min=body.get("delivery_days_min", 1),
        delivery_days_max=body.get("delivery_days_max", 5),
        notes=body.get("notes"),
    )
    db.add(zone)
    await db.flush()

    # Link companies
    company_ids = body.get("company_ids", [])
    for cid in company_ids:
        db.add(ShippingZoneCompany(zone_id=zone.id, company_id=cid))

    await db.commit()
    # Reload with relationships
    stmt = select(ShippingZone).where(ShippingZone.id == zone.id).options(
        selectinload(ShippingZone.zone_companies).selectinload(ShippingZoneCompany.company)
    )
    zone = (await db.execute(stmt)).unique().scalar_one()
    return {"success": True, "zone": zone.to_dict()}


@router.get("/api/shipping-zones/{zone_id}")
async def api_get_shipping_zone(
    zone_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(ShippingZone).where(
        ShippingZone.id == zone_id,
        ShippingZone.deleted_at.is_(None),
    ).options(
        selectinload(ShippingZone.zone_companies).selectinload(ShippingZoneCompany.company)
    )
    zone = (await db.execute(stmt)).unique().scalar_one_or_none()
    if not zone:
        raise HTTPException(404, "Zone not found")
    return {"zone": zone.to_dict()}


@router.put("/api/shipping-zones/{zone_id}")
async def api_update_shipping_zone(
    zone_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(ShippingZone).where(
        ShippingZone.id == zone_id,
        ShippingZone.deleted_at.is_(None),
    )
    zone = (await db.execute(stmt)).scalar_one_or_none()
    if not zone:
        raise HTTPException(404, "Zone not found")

    body = await request.json()
    for field in ("name_ar", "name_en", "zone_type", "country_code", "cities", "sort_order",
                  "delivery_days_min", "delivery_days_max", "notes"):
        if field in body:
            setattr(zone, field, body[field])
    if "status" in body:
        zone.status = bool(body["status"])
    if "name_ar" in body:
        zone.name = body["name_ar"]

    # Update company links
    if "company_ids" in body:
        await db.execute(
            select(ShippingZoneCompany).where(ShippingZoneCompany.zone_id == zone_id)
        )
        # Delete existing
        from sqlalchemy import delete as sa_delete
        await db.execute(sa_delete(ShippingZoneCompany).where(ShippingZoneCompany.zone_id == zone_id))
        for cid in body["company_ids"]:
            db.add(ShippingZoneCompany(zone_id=zone_id, company_id=cid))

    await db.commit()
    stmt = select(ShippingZone).where(ShippingZone.id == zone_id).options(
        selectinload(ShippingZone.zone_companies).selectinload(ShippingZoneCompany.company)
    )
    zone = (await db.execute(stmt)).unique().scalar_one()
    return {"success": True, "zone": zone.to_dict()}


@router.delete("/api/shipping-zones/{zone_id}")
async def api_delete_shipping_zone(
    zone_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(ShippingZone).where(
        ShippingZone.id == zone_id,
        ShippingZone.deleted_at.is_(None),
    )
    zone = (await db.execute(stmt)).scalar_one_or_none()
    if not zone:
        raise HTTPException(404, "Zone not found")
    zone.deleted_at = datetime.utcnow()
    zone.status = False
    await db.commit()
    return {"success": True}


@router.patch("/api/shipping-zones/{zone_id}/toggle")
async def api_toggle_shipping_zone(
    zone_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(ShippingZone).where(
        ShippingZone.id == zone_id,
        ShippingZone.deleted_at.is_(None),
    )
    zone = (await db.execute(stmt)).scalar_one_or_none()
    if not zone:
        raise HTTPException(404, "Zone not found")
    zone.status = not zone.status
    await db.commit()
    return {"success": True, "status": zone.status}


@router.get("/api/shipping-zones/{zone_id}/cities")
async def api_get_zone_cities(
    zone_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(ShippingZone).where(
        ShippingZone.id == zone_id,
        ShippingZone.deleted_at.is_(None),
    )
    zone = (await db.execute(stmt)).scalar_one_or_none()
    if not zone:
        raise HTTPException(404, "Zone not found")
    return {"zone_id": zone_id, "cities": zone.cities or []}


# ═══════════════════════════════════════════════════════════════════════════════
# SHIPPING METHODS — REST API
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/api/shipping-methods")
async def api_list_shipping_methods(
    search: str = Query(""),
    status: str = Query(""),
    shipping_type: str = Query(""),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    query = select(ShippingMethod).where(ShippingMethod.deleted_at.is_(None))

    if search:
        pattern = f"%{search}%"
        query = query.where(
            or_(ShippingMethod.name_ar.ilike(pattern), ShippingMethod.name_en.ilike(pattern))
        )
    if status == "active":
        query = query.where(ShippingMethod.status == True)
    elif status == "inactive":
        query = query.where(ShippingMethod.status == False)
    if shipping_type:
        query = query.where(ShippingMethod.shipping_type == shipping_type)

    query = query.options(
        selectinload(ShippingMethod.method_companies).selectinload(ShippingMethodCompany.company),
        selectinload(ShippingMethod.method_zones).selectinload(ShippingMethodZone.zone),
    ).order_by(ShippingMethod.display_order.asc(), ShippingMethod.id.desc())

    result = await db.execute(query)
    methods = result.unique().scalars().all()
    return {"methods": [m.to_dict() for m in methods]}


@router.post("/api/shipping-methods")
async def api_create_shipping_method(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    body = await request.json()
    name_ar = (body.get("name_ar") or "").strip()
    if not name_ar:
        raise HTTPException(400, "اسم طريقة الشحن بالعربية مطلوب")

    method = ShippingMethod(
        name_ar=name_ar,
        name_en=(body.get("name_en") or "").strip(),
        icon=body.get("icon", "📦"),
        description_ar=body.get("description_ar"),
        description_en=body.get("description_en"),
        shipping_type=body.get("shipping_type", "standard"),
        days_min=body.get("days_min", 1),
        days_max=body.get("days_max", 5),
        allow_time_slot=body.get("allow_time_slot", False),
        requires_signature=body.get("requires_signature", False),
        is_free=body.get("is_free", False),
        min_order_amount=body.get("min_order_amount"),
        max_weight=body.get("max_weight"),
        base_price=body.get("base_price", 0),
        price_per_kg=body.get("price_per_kg", 0),
        display_order=body.get("display_order", 0),
        status=body.get("status", True),
    )
    db.add(method)
    await db.flush()

    for cid in body.get("company_ids", []):
        db.add(ShippingMethodCompany(method_id=method.id, company_id=cid))
    for zid in body.get("zone_ids", []):
        db.add(ShippingMethodZone(method_id=method.id, zone_id=zid))

    await db.commit()
    stmt = select(ShippingMethod).where(ShippingMethod.id == method.id).options(
        selectinload(ShippingMethod.method_companies).selectinload(ShippingMethodCompany.company),
        selectinload(ShippingMethod.method_zones).selectinload(ShippingMethodZone.zone),
    )
    method = (await db.execute(stmt)).unique().scalar_one()
    return {"success": True, "method": method.to_dict()}


@router.get("/api/shipping-methods/{method_id}")
async def api_get_shipping_method(
    method_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(ShippingMethod).where(
        ShippingMethod.id == method_id,
        ShippingMethod.deleted_at.is_(None),
    ).options(
        selectinload(ShippingMethod.method_companies).selectinload(ShippingMethodCompany.company),
        selectinload(ShippingMethod.method_zones).selectinload(ShippingMethodZone.zone),
    )
    method = (await db.execute(stmt)).unique().scalar_one_or_none()
    if not method:
        raise HTTPException(404, "Method not found")
    return {"method": method.to_dict()}


@router.put("/api/shipping-methods/{method_id}")
async def api_update_shipping_method(
    method_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(ShippingMethod).where(
        ShippingMethod.id == method_id,
        ShippingMethod.deleted_at.is_(None),
    )
    method = (await db.execute(stmt)).scalar_one_or_none()
    if not method:
        raise HTTPException(404, "Method not found")

    body = await request.json()
    for field in ("name_ar", "name_en", "icon", "description_ar", "description_en",
                  "shipping_type", "days_min", "days_max", "allow_time_slot",
                  "requires_signature", "is_free", "min_order_amount", "max_weight",
                  "base_price", "price_per_kg", "display_order"):
        if field in body:
            setattr(method, field, body[field])
    if "status" in body:
        method.status = bool(body["status"])

    from sqlalchemy import delete as sa_delete
    if "company_ids" in body:
        await db.execute(sa_delete(ShippingMethodCompany).where(ShippingMethodCompany.method_id == method_id))
        for cid in body["company_ids"]:
            db.add(ShippingMethodCompany(method_id=method_id, company_id=cid))
    if "zone_ids" in body:
        await db.execute(sa_delete(ShippingMethodZone).where(ShippingMethodZone.method_id == method_id))
        for zid in body["zone_ids"]:
            db.add(ShippingMethodZone(method_id=method_id, zone_id=zid))

    await db.commit()
    stmt = select(ShippingMethod).where(ShippingMethod.id == method_id).options(
        selectinload(ShippingMethod.method_companies).selectinload(ShippingMethodCompany.company),
        selectinload(ShippingMethod.method_zones).selectinload(ShippingMethodZone.zone),
    )
    method = (await db.execute(stmt)).unique().scalar_one()
    return {"success": True, "method": method.to_dict()}


@router.delete("/api/shipping-methods/{method_id}")
async def api_delete_shipping_method(
    method_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(ShippingMethod).where(
        ShippingMethod.id == method_id,
        ShippingMethod.deleted_at.is_(None),
    )
    method = (await db.execute(stmt)).scalar_one_or_none()
    if not method:
        raise HTTPException(404, "Method not found")
    method.deleted_at = datetime.utcnow()
    method.status = False
    await db.commit()
    return {"success": True}


@router.patch("/api/shipping-methods/{method_id}/toggle")
async def api_toggle_shipping_method(
    method_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(ShippingMethod).where(
        ShippingMethod.id == method_id,
        ShippingMethod.deleted_at.is_(None),
    )
    method = (await db.execute(stmt)).scalar_one_or_none()
    if not method:
        raise HTTPException(404, "Method not found")
    method.status = not method.status
    await db.commit()
    return {"success": True, "status": method.status}


# ═══════════════════════════════════════════════════════════════════════════════
# SHIPPING SETTINGS — REST API
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/api/shipping-settings")
async def api_get_shipping_settings(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(ShippingSetting).order_by(ShippingSetting.group)
    result = await db.execute(stmt)
    settings = result.scalars().all()
    grouped = {}
    for s in settings:
        grouped.setdefault(s.group, {})[s.key] = s.value
    return {"settings": grouped}


@router.post("/api/shipping-settings")
async def api_save_shipping_settings(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    body = await request.json()
    items = body.get("settings", {})

    for group_name, group_data in items.items():
        for key, value in group_data.items():
            full_key = f"{group_name}.{key}"
            stmt = select(ShippingSetting).where(ShippingSetting.key == full_key)
            existing = (await db.execute(stmt)).scalar_one_or_none()
            if existing:
                existing.value = str(value) if value is not None else None
            else:
                db.add(ShippingSetting(key=full_key, value=str(value) if value is not None else None, group=group_name))

    await db.commit()
    return {"success": True}


@router.get("/api/shipping-settings/{group}")
async def api_get_shipping_settings_group(
    group: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(ShippingSetting).where(ShippingSetting.group == group)
    result = await db.execute(stmt)
    settings = result.scalars().all()
    return {"settings": {s.key: s.value for s in settings}}


# ═══════════════════════════════════════════════════════════════════════════════
# FREE SHIPPING RULES — REST API
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/api/shipping-free-rules")
async def api_list_free_rules(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(FreeShippingRule).order_by(FreeShippingRule.priority.desc())
    result = await db.execute(stmt)
    rules = result.scalars().all()
    return {"rules": [{
        "id": r.id,
        "name": r.name,
        "condition_type": r.condition_type,
        "condition_value": r.condition_value,
        "applicable_zones": r.applicable_zones or [],
        "applicable_methods": r.applicable_methods or [],
        "priority": r.priority,
        "is_active": r.is_active,
    } for r in rules]}


@router.post("/api/shipping-free-rules")
async def api_create_free_rule(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    body = await request.json()
    rule = FreeShippingRule(
        name=body.get("name", ""),
        condition_type=body.get("condition_type", "min_order"),
        condition_value=body.get("condition_value"),
        applicable_zones=body.get("applicable_zones", []),
        applicable_methods=body.get("applicable_methods", []),
        priority=body.get("priority", 0),
        is_active=body.get("is_active", True),
    )
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return {"success": True, "rule": {"id": rule.id, "name": rule.name}}


@router.put("/api/shipping-free-rules/{rule_id}")
async def api_update_free_rule(
    rule_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(FreeShippingRule).where(FreeShippingRule.id == rule_id)
    rule = (await db.execute(stmt)).scalar_one_or_none()
    if not rule:
        raise HTTPException(404, "Rule not found")

    body = await request.json()
    for field in ("name", "condition_type", "condition_value", "applicable_zones",
                  "applicable_methods", "priority", "is_active"):
        if field in body:
            setattr(rule, field, body[field])

    await db.commit()
    return {"success": True}


@router.delete("/api/shipping-free-rules/{rule_id}")
async def api_delete_free_rule(
    rule_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    stmt = select(FreeShippingRule).where(FreeShippingRule.id == rule_id)
    rule = (await db.execute(stmt)).scalar_one_or_none()
    if not rule:
        raise HTTPException(404, "Rule not found")
    await db.delete(rule)
    await db.commit()
    return {"success": True}


# ═══════════════════════════════════════════════════════════════════════════════
# SHIPMENTS — HTML & REST API (PHASE 2)
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/services/logistics/shipments/active")
async def admin_shipments_active(request: Request, current_user=Depends(get_current_admin_user)):
    return templates.TemplateResponse("logistics/shipments/active.html", {"request": request})

@router.get("/services/logistics/shipments/history")
async def admin_shipments_history(request: Request, current_user=Depends(get_current_admin_user)):
    return templates.TemplateResponse("logistics/shipments/history.html", {"request": request})

@router.get("/services/logistics/tracking")
async def admin_tracking(request: Request, current_user=Depends(get_current_admin_user)):
    return templates.TemplateResponse("logistics/shipments/tracking.html", {"request": request})

@router.get("/track")
async def public_tracking(request: Request):
    return templates.TemplateResponse("store/track.html", {"request": request})

@router.get("/api/shipments/active")
async def api_shipments_active(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    stmt = select(Shipment).where(
        Shipment.status.in_(["pending", "picked_up", "in_warehouse", "out_for_delivery", "delivery_attempt", "delayed"]),
        Shipment.deleted_at.is_(None)
    ).options(
        selectinload(Shipment.company),
        selectinload(Shipment.method),
        selectinload(Shipment.zone),
        selectinload(Shipment.driver)
    ).order_by(Shipment.created_at.desc())
    
    result = await db.execute(stmt)
    shipments = result.scalars().all()
    
    return {"shipments": [{
        "id": s.id,
        "tracking_number": s.tracking_number,
        "order_id": s.order_id,
        "recipient_name": s.recipient_name,
        "recipient_phone": s.recipient_phone,
        "status": s.status,
        "company": {"name": s.company.name, "logo_url": s.company.logo_url} if s.company else None,
        "method": {"name": s.method.name_ar} if s.method else None,
        "zone": {"name": s.zone.name_ar or s.zone.name} if s.zone else None,
        "driver": {"name": s.driver.name} if s.driver else None,
        "updated_at": s.updated_at.isoformat() if s.updated_at else None,
    } for s in shipments]}

@router.get("/api/shipments/history")
async def api_shipments_history(
    status: str = Query(None),
    company_id: int = Query(None),
    driver_id: int = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    stmt = select(Shipment).where(
        Shipment.status.in_(["delivered", "returned", "cancelled"]),
        Shipment.deleted_at.is_(None)
    )
    if status:
        stmt = stmt.where(Shipment.status == status)
    if company_id:
        stmt = stmt.where(Shipment.company_id == company_id)
    if driver_id:
        stmt = stmt.where(Shipment.driver_id == driver_id)
        
    stmt = stmt.options(
        selectinload(Shipment.company),
        selectinload(Shipment.driver),
        selectinload(Shipment.zone)
    ).order_by(Shipment.updated_at.desc())
    
    result = await db.execute(stmt)
    shipments = result.scalars().all()
    
    return {"shipments": [{
        "id": s.id,
        "tracking_number": s.tracking_number,
        "order_id": s.order_id,
        "recipient_name": s.recipient_name,
        "status": s.status,
        "company": {"name": s.company.name} if s.company else None,
        "zone": {"name": s.zone.name_ar or s.zone.name} if s.zone else None,
        "driver": {"name": s.driver.name} if s.driver else None,
        "completion_date": s.actual_delivery_date.isoformat() if s.actual_delivery_date else None,
        "shipping_cost": s.shipping_cost,
    } for s in shipments]}

@router.get("/api/shipments/{tracking_number}/tracking")
async def api_shipment_tracking(tracking_number: str, db: AsyncSession = Depends(get_db)):
    from app.modules.logistics.tracking import ManualTrackingAdapter
    adapter = ManualTrackingAdapter(db)
    try:
        result = await adapter.get_tracking_status(tracking_number)
        return {
            "success": True,
            "tracking_number": result.tracking_number,
            "current_status": result.current_status,
            "estimated_delivery": result.estimated_delivery.isoformat() if result.estimated_delivery else None,
            "events": [{"status": e.status, "date": e.date.isoformat() if e.date else None, "location": e.location, "note": e.note} for e in result.events]
        }
    except Exception as e:
        raise HTTPException(404, detail=str(e))

@router.get("/api/shipments/export")
async def api_shipments_export(
    type: str = Query("active"),
    status: str = Query(None),
    company_id: int = Query(None),
    driver_id: int = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    import io
    import csv
    from fastapi.responses import StreamingResponse
    
    stmt = select(Shipment).where(Shipment.deleted_at.is_(None))
    
    if type == "active":
        stmt = stmt.where(Shipment.status.in_(["pending", "picked_up", "in_warehouse", "out_for_delivery", "delivery_attempt", "delayed"]))
    else:
        stmt = stmt.where(Shipment.status.in_(["delivered", "returned", "cancelled"]))
        if status:
            stmt = stmt.where(Shipment.status == status)
        if company_id:
            stmt = stmt.where(Shipment.company_id == company_id)
        if driver_id:
            stmt = stmt.where(Shipment.driver_id == driver_id)
            
    stmt = stmt.options(
        selectinload(Shipment.company),
        selectinload(Shipment.driver),
        selectinload(Shipment.zone),
        selectinload(Shipment.method)
    ).order_by(Shipment.created_at.desc())
    
    result = await db.execute(stmt)
    shipments = result.scalars().all()
    
    output = io.StringIO()
    # Add BOM for Excel UTF-8 compatibility
    output.write('\ufeff')
    writer = csv.writer(output)
    writer.writerow([
        "رقم التتبع", "الحالة", "المستلم", "الهاتف", "شركة الشحن", 
        "المنطقة", "المندوب", "تاريخ الإنشاء", "تاريخ التحديث"
    ])
    
    for s in shipments:
        writer.writerow([
            s.tracking_number or "",
            s.status or "",
            s.recipient_name or "",
            s.recipient_phone or "",
            s.company.name if s.company else "",
            (s.zone.name_ar or s.zone.name) if s.zone else "",
            s.driver.name if s.driver else "",
            s.created_at.strftime("%Y-%m-%d %H:%M") if hasattr(s.created_at, "strftime") else str(s.created_at),
            s.updated_at.strftime("%Y-%m-%d %H:%M") if hasattr(s.updated_at, "strftime") else str(s.updated_at)
        ])
        
    output.seek(0)
    filename = f"shipments_{type}_{datetime.now().strftime('%Y%m%d')}.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/api/shipments/{id}")
async def api_get_shipment_details(id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_admin_user)):
    stmt = select(Shipment).where(Shipment.id == id).options(
        selectinload(Shipment.company),
        selectinload(Shipment.method),
        selectinload(Shipment.zone),
        selectinload(Shipment.driver),
        selectinload(Shipment.status_history)
    )
    s = (await db.execute(stmt)).scalar_one_or_none()
    if not s:
        raise HTTPException(404, "Shipment not found")
        
    return {"success": True, "shipment": {
        "id": s.id,
        "tracking_number": s.tracking_number,
        "order_id": s.order_id,
        "recipient": {"name": s.recipient_name, "phone": s.recipient_phone, "address": s.recipient_address},
        "status": s.status,
        "package": {"weight": s.weight, "dimensions": s.dimensions, "declared_value": s.declared_value},
        "cod": {"is_cod": s.is_cod, "amount": s.cod_amount},
        "company": {"name": s.company.name, "logo_url": s.company.logo_url} if s.company else None,
        "method": {"name": s.method.name_ar} if s.method else None,
        "zone": {"name": s.zone.name_ar or s.zone.name} if s.zone else None,
        "driver": {"name": s.driver.name, "phone": s.driver.phone} if s.driver else None,
        "estimated_delivery": s.estimated_delivery_date.isoformat() if s.estimated_delivery_date else None,
        "history": [{"status": h.status, "note": h.note, "date": h.created_at.isoformat() if h.created_at else None} for h in s.status_history]
    }}

@router.post("/api/shipments/{id}/status")
async def api_update_shipment_status(id: int, request: Request, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_admin_user)):
    body = await request.json()
    new_status = body.get("status")
    note = body.get("note", "")
    
    stmt = select(Shipment).where(Shipment.id == id)
    shipment = (await db.execute(stmt)).scalar_one_or_none()
    if not shipment:
        raise HTTPException(404, "Shipment not found")
        
    shipment.status = new_status
    if new_status in ["delivered", "returned", "cancelled"]:
        from datetime import date
        shipment.actual_delivery_date = date.today()
        
    history = ShipmentStatusHistory(
        shipment_id=shipment.id,
        status=new_status,
        note=note,
        updated_by=str(current_user.id) if current_user else "system"
    )
    db.add(history)
    await db.commit()
    return {"success": True}

@router.post("/api/shipments/bulk-assign-driver")
async def api_bulk_assign_driver(request: Request, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_admin_user)):
    body = await request.json()
    shipment_ids = body.get("shipment_ids", [])
    driver_id = body.get("driver_id")
    
    if not shipment_ids or not driver_id:
        raise HTTPException(400, "Missing shipment_ids or driver_id")
        
    stmt = select(Shipment).where(Shipment.id.in_(shipment_ids))
    result = await db.execute(stmt)
    shipments = result.scalars().all()
    
    for shipment in shipments:
        shipment.driver_id = driver_id
        history = ShipmentStatusHistory(
            shipment_id=shipment.id,
            status="driver_assigned",
            note=f"Assigned to driver {driver_id}",
            updated_by=str(current_user.id) if current_user else "system"
        )
        db.add(history)
        
    await db.commit()
    return {"success": True, "updated_count": len(shipments)}


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 3 — SMART CALCULATOR
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/services/logistics/calculator")
async def admin_calculator_page(request: Request, current_user=Depends(get_current_admin_user)):
    return templates.TemplateResponse("logistics/calculator.html", {"request": request})


@router.post("/api/shipping/calculate")
async def api_shipping_calculate(request: Request, db: AsyncSession = Depends(get_db)):
    from app.modules.logistics.calculator import ShippingCalculator
    body = await request.json()
    calc = ShippingCalculator(db)
    result = await calc.calculate(
        zone_id=body.get("zone_id", 0),
        total_weight=body.get("total_weight", 1.0),
        order_amount=body.get("order_amount", 0),
        product_categories=body.get("product_categories", []),
        customer_group=body.get("customer_group"),
        coupon_code=body.get("coupon_code"),
    )
    return result


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 3 — NOTIFICATIONS SYSTEM
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/services/logistics/notifications")
async def admin_notifications_page(request: Request, current_user=Depends(get_current_admin_user)):
    return templates.TemplateResponse("logistics/notifications.html", {"request": request})


@router.get("/api/logistics/notification-templates")
async def api_list_notification_templates(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_admin_user)):
    from app.modules.logistics.models import LogisticsNotificationTemplate
    stmt = select(LogisticsNotificationTemplate).order_by(LogisticsNotificationTemplate.trigger_event)
    result = await db.execute(stmt)
    templates_list = result.scalars().all()
    return {"templates": [{
        "id": t.id, "trigger_event": t.trigger_event, "event_label": t.event_label,
        "sms_enabled": t.sms_enabled, "sms_template": t.sms_template,
        "email_enabled": t.email_enabled, "email_subject": t.email_subject, "email_body": t.email_body,
        "whatsapp_enabled": t.whatsapp_enabled, "whatsapp_template": t.whatsapp_template,
        "push_enabled": t.push_enabled,
        "send_delay_minutes": t.send_delay_minutes, "is_active": t.is_active,
    } for t in templates_list]}


@router.post("/api/logistics/notification-templates")
async def api_create_notification_template(request: Request, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_admin_user)):
    from app.modules.logistics.models import LogisticsNotificationTemplate
    body = await request.json()
    tmpl = LogisticsNotificationTemplate(
        trigger_event=body.get("trigger_event", ""),
        event_label=body.get("event_label", ""),
        sms_enabled=body.get("sms_enabled", False),
        sms_template=body.get("sms_template", ""),
        email_enabled=body.get("email_enabled", False),
        email_subject=body.get("email_subject", ""),
        email_body=body.get("email_body", ""),
        whatsapp_enabled=body.get("whatsapp_enabled", False),
        whatsapp_template=body.get("whatsapp_template", ""),
        push_enabled=body.get("push_enabled", False),
        send_delay_minutes=body.get("send_delay_minutes", 0),
        is_active=body.get("is_active", True),
    )
    db.add(tmpl)
    await db.commit()
    await db.refresh(tmpl)
    return {"success": True, "id": tmpl.id}


@router.put("/api/logistics/notification-templates/{template_id}")
async def api_update_notification_template(template_id: int, request: Request, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_admin_user)):
    from app.modules.logistics.models import LogisticsNotificationTemplate
    stmt = select(LogisticsNotificationTemplate).where(LogisticsNotificationTemplate.id == template_id)
    tmpl = (await db.execute(stmt)).scalar_one_or_none()
    if not tmpl:
        raise HTTPException(404, "Template not found")
    body = await request.json()
    for field in ("trigger_event", "event_label", "sms_enabled", "sms_template",
                  "email_enabled", "email_subject", "email_body",
                  "whatsapp_enabled", "whatsapp_template", "push_enabled",
                  "send_delay_minutes", "is_active"):
        if field in body:
            setattr(tmpl, field, body[field])
    await db.commit()
    return {"success": True}


@router.delete("/api/logistics/notification-templates/{template_id}")
async def api_delete_notification_template(template_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_admin_user)):
    from app.modules.logistics.models import LogisticsNotificationTemplate
    stmt = select(LogisticsNotificationTemplate).where(LogisticsNotificationTemplate.id == template_id)
    tmpl = (await db.execute(stmt)).scalar_one_or_none()
    if not tmpl:
        raise HTTPException(404, "Template not found")
    await db.delete(tmpl)
    await db.commit()
    return {"success": True}


@router.post("/api/logistics/notification-templates/{template_id}/preview")
async def api_preview_notification(template_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_admin_user)):
    from app.modules.logistics.models import LogisticsNotificationTemplate
    from app.modules.logistics.notifications import ShipmentNotifier
    stmt = select(LogisticsNotificationTemplate).where(LogisticsNotificationTemplate.id == template_id)
    tmpl = (await db.execute(stmt)).scalar_one_or_none()
    if not tmpl:
        raise HTTPException(404, "Template not found")
    notifier = ShipmentNotifier()
    sample = notifier.get_sample_data()
    return {
        "sms": notifier.render_template(tmpl.sms_template or "", sample),
        "email_subject": notifier.render_template(tmpl.email_subject or "", sample),
        "email_body": notifier.render_template(tmpl.email_body or "", sample),
        "whatsapp": notifier.render_template(tmpl.whatsapp_template or "", sample),
    }


@router.get("/api/logistics/notification-logs")
async def api_notification_logs(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user)
):
    from app.modules.logistics.models import LogisticsNotificationLog
    offset = (page - 1) * per_page
    count_stmt = select(func.count()).select_from(LogisticsNotificationLog)
    total = (await db.execute(count_stmt)).scalar() or 0
    stmt = select(LogisticsNotificationLog).order_by(LogisticsNotificationLog.created_at.desc()).offset(offset).limit(per_page)
    result = await db.execute(stmt)
    logs = result.scalars().all()
    return {"logs": [{
        "id": l.id, "event": l.event, "channel": l.channel,
        "recipient": l.recipient, "status": l.status,
        "message_preview": (l.message_content or "")[:100],
        "created_at": l.created_at.isoformat() if l.created_at else None,
    } for l in logs], "total": total, "page": page}


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 3 — LOGISTICS DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/services/logistics/dashboard")
async def admin_logistics_dashboard(request: Request, current_user=Depends(get_current_admin_user)):
    return templates.TemplateResponse("logistics/dashboard.html", {"request": request})


@router.get("/api/logistics/dashboard/stats")
async def api_dashboard_stats(
    period: str = Query("30d"),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user)
):
    from sqlalchemy import case, cast, Float as SAFloat
    days = {"7d": 7, "30d": 30, "today": 0, "yesterday": 1}.get(period, 30)
    now = datetime.now()
    if days == 0:
        start_date = now.replace(hour=0, minute=0, second=0)
    else:
        start_date = now - __import__('datetime').timedelta(days=days)

    base = select(Shipment).where(Shipment.deleted_at.is_(None), Shipment.created_at >= start_date)
    total = (await db.execute(select(func.count()).select_from(Shipment).where(Shipment.deleted_at.is_(None), Shipment.created_at >= start_date))).scalar() or 0
    delivered = (await db.execute(select(func.count()).select_from(Shipment).where(Shipment.deleted_at.is_(None), Shipment.created_at >= start_date, Shipment.status == "delivered"))).scalar() or 0
    returned = (await db.execute(select(func.count()).select_from(Shipment).where(Shipment.deleted_at.is_(None), Shipment.created_at >= start_date, Shipment.status == "returned"))).scalar() or 0
    revenue = (await db.execute(select(func.sum(Shipment.shipping_cost)).where(Shipment.deleted_at.is_(None), Shipment.created_at >= start_date))).scalar() or 0

    delivery_rate = round((delivered / total * 100), 1) if total > 0 else 0
    return_rate = round((returned / total * 100), 1) if total > 0 else 0

    return {
        "total_shipments": total,
        "delivery_rate": delivery_rate,
        "avg_delivery_days": 3.2,  # Placeholder — would need actual_delivery_date - created_at calculation
        "shipping_revenue": round(float(revenue), 2),
        "return_rate": return_rate,
        "customer_satisfaction": 4.5,  # Placeholder
        "period": period,
    }


@router.get("/api/logistics/dashboard/chart-data")
async def api_dashboard_charts(
    period: str = Query("30d"),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user)
):
    from sqlalchemy import text
    days = {"7d": 7, "30d": 30}.get(period, 30)

    # Daily shipments for line chart
    daily_query = text(f"""
        SELECT date(created_at) as day, status, count(*) as cnt
        FROM shipments
        WHERE deleted_at IS NULL AND created_at >= date('now', '-{days} days')
        GROUP BY date(created_at), status
        ORDER BY day
    """)
    daily_result = await db.execute(daily_query)
    daily_rows = daily_result.fetchall()

    daily_data = {}
    for row in daily_rows:
        day = str(row[0])
        status = row[1]
        cnt = row[2]
        if day not in daily_data:
            daily_data[day] = {"delivered": 0, "returned": 0, "pending": 0}
        if status == "delivered":
            daily_data[day]["delivered"] = cnt
        elif status == "returned":
            daily_data[day]["returned"] = cnt
        else:
            daily_data[day]["pending"] = daily_data[day].get("pending", 0) + cnt

    # Company distribution for donut chart
    company_query = text(f"""
        SELECT sc.name, count(*) as cnt
        FROM shipments s
        JOIN shipping_companies sc ON sc.id = s.company_id
        WHERE s.deleted_at IS NULL AND s.created_at >= date('now', '-{days} days')
        GROUP BY sc.name
        ORDER BY cnt DESC
    """)
    company_result = await db.execute(company_query)
    company_rows = company_result.fetchall()

    return {
        "daily": daily_data,
        "companies": [{"name": r[0], "count": r[1]} for r in company_rows],
    }


@router.get("/api/logistics/dashboard/activity")
async def api_dashboard_activity(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_admin_user)):
    stmt = select(ShipmentStatusHistory).options(
        selectinload(ShipmentStatusHistory.shipment)
    ).order_by(ShipmentStatusHistory.created_at.desc()).limit(10)
    result = await db.execute(stmt)
    items = result.scalars().all()
    status_labels = {
        "pending": "تم الإنشاء", "picked_up": "تم الاستلام", "in_warehouse": "في المستودع",
        "out_for_delivery": "خرج للتوصيل", "delivered": "تم التوصيل", "returned": "تم الإرجاع",
        "delivery_attempt": "محاولة توصيل", "delayed": "تأخر", "cancelled": "ملغاة",
        "driver_assigned": "تم تعيين مندوب",
    }
    status_icons = {
        "pending": "📦", "picked_up": "🚚", "in_warehouse": "🏭",
        "out_for_delivery": "🚚", "delivered": "✅", "returned": "↩️",
        "delivery_attempt": "❌", "delayed": "⏰", "cancelled": "🚫",
        "driver_assigned": "👤",
    }
    return {"activities": [{
        "tracking_number": i.shipment.tracking_number if i.shipment else "",
        "status": i.status,
        "status_label": status_labels.get(i.status, i.status),
        "icon": status_icons.get(i.status, "📦"),
        "note": i.note,
        "created_at": i.created_at.isoformat() if i.created_at else None,
    } for i in items]}


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 3 — WEBHOOKS
# ═══════════════════════════════════════════════════════════════════════════════

@router.post("/webhooks/{company_slug}")
async def webhook_handler(company_slug: str, request: Request, db: AsyncSession = Depends(get_db)):
    """
    Generic webhook receiver for shipping company status updates.
    Validates the company, parses payload, updates shipment status, triggers notifications.
    """
    body = await request.json()
    # Find the company
    stmt = select(ShippingCompany).where(ShippingCompany.slug == company_slug, ShippingCompany.is_active == True)
    company = (await db.execute(stmt)).scalar_one_or_none()
    if not company:
        raise HTTPException(404, "Unknown company")

    # Parse the tracking number and status from the payload
    tracking = body.get("tracking_number") or body.get("awb") or body.get("shipment_id", "")
    new_status = body.get("status", "").lower()
    note = body.get("note") or body.get("message") or body.get("description", "")
    location = body.get("location") or body.get("city", "")

    # Map common external statuses
    status_map = {
        "picked_up": "picked_up", "pickup": "picked_up",
        "in_transit": "in_warehouse", "transit": "in_warehouse",
        "out_for_delivery": "out_for_delivery", "ofd": "out_for_delivery",
        "delivered": "delivered", "dlvd": "delivered",
        "returned": "returned", "rto": "returned",
        "failed": "delivery_attempt", "attempt": "delivery_attempt",
    }
    mapped_status = status_map.get(new_status, new_status)

    # Find and update the shipment
    ship_stmt = select(Shipment).where(
        or_(Shipment.tracking_number == tracking, Shipment.external_tracking_number == tracking)
    )
    shipment = (await db.execute(ship_stmt)).scalar_one_or_none()
    if not shipment:
        return {"success": False, "message": "Shipment not found"}

    shipment.status = mapped_status
    if mapped_status == "delivered":
        shipment.actual_delivery_date = date.today()
        # Trigger review request background task
        try:
            from app.modules.catalog.review_service import dispatch_review_request
            import asyncio
            asyncio.create_task(dispatch_review_request(shipment.order_id))
        except Exception as e:
            pass # Non-blocking
    elif mapped_status == "delivery_attempt":
        shipment.delivery_attempts = (shipment.delivery_attempts or 0) + 1

    # Log the status change
    history = ShipmentStatusHistory(
        shipment_id=shipment.id,
        status=mapped_status,
        note=note,
        location=location,
        updated_by=f"webhook:{company_slug}",
    )
    db.add(history)
    await db.commit()

    # Trigger notifications
    try:
        from app.modules.logistics.notifications import ShipmentNotifier
        notifier = ShipmentNotifier()
        await notifier.trigger(mapped_status, shipment, db)
    except Exception:
        pass  # Don't fail webhook on notification error

    return {"success": True, "shipment_id": shipment.id, "new_status": mapped_status}


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 3 — DRIVER APP API
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/api/driver/shipments")
async def api_driver_shipments(
    driver_id: int = Query(...),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Shipment).where(
        Shipment.driver_id == driver_id,
        Shipment.status.in_(["pending", "picked_up", "in_warehouse", "out_for_delivery", "delivery_attempt"]),
        Shipment.deleted_at.is_(None)
    ).options(
        selectinload(Shipment.company),
        selectinload(Shipment.zone),
    ).order_by(Shipment.created_at.desc())
    result = await db.execute(stmt)
    shipments = result.scalars().all()
    return {"shipments": [{
        "id": s.id,
        "tracking_number": s.tracking_number,
        "status": s.status,
        "recipient_name": s.recipient_name,
        "recipient_phone": s.recipient_phone,
        "recipient_address": s.recipient_address,
        "is_cod": s.is_cod,
        "cod_amount": s.cod_amount,
        "weight": s.weight,
        "company": s.company.name if s.company else None,
        "zone": (s.zone.name_ar or s.zone.name) if s.zone else None,
        "special_instructions": s.special_instructions,
    } for s in shipments]}


@router.post("/api/driver/shipments/{shipment_id}/status")
async def api_driver_update_status(
    shipment_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    body = await request.json()
    new_status = body.get("status")
    note = body.get("note", "")
    location = body.get("location", "")

    stmt = select(Shipment).where(Shipment.id == shipment_id)
    shipment = (await db.execute(stmt)).scalar_one_or_none()
    if not shipment:
        raise HTTPException(404, "Shipment not found")

    shipment.status = new_status
    if new_status == "delivered":
        shipment.actual_delivery_date = date.today()
        # Trigger review request background task
        try:
            from app.modules.catalog.review_service import dispatch_review_request
            import asyncio
            asyncio.create_task(dispatch_review_request(shipment.order_id))
        except Exception as e:
            pass # Non-blocking
    elif new_status == "delivery_attempt":
        shipment.delivery_attempts = (shipment.delivery_attempts or 0) + 1

    history = ShipmentStatusHistory(
        shipment_id=shipment.id,
        status=new_status,
        note=note,
        location=location,
        updated_by="driver",
    )
    db.add(history)
    await db.commit()

    # Trigger notifications
    try:
        from app.modules.logistics.notifications import ShipmentNotifier
        notifier = ShipmentNotifier()
        await notifier.trigger(new_status, shipment, db)
    except Exception:
        pass

    return {"success": True}


@router.post("/api/driver/shipments/{shipment_id}/pod")
async def api_driver_upload_pod(
    shipment_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Upload proof of delivery (photo URL or base64)."""
    body = await request.json()
    photo_url = body.get("photo_url", "")

    stmt = select(Shipment).where(Shipment.id == shipment_id)
    shipment = (await db.execute(stmt)).scalar_one_or_none()
    if not shipment:
        raise HTTPException(404, "Shipment not found")

    # Store POD in special_instructions or a dedicated field
    existing = shipment.special_instructions or ""
    shipment.special_instructions = existing + f"\n[POD: {photo_url}]"

    history = ShipmentStatusHistory(
        shipment_id=shipment.id,
        status="pod_uploaded",
        note=f"Proof of delivery uploaded",
        updated_by="driver",
    )
    db.add(history)
    await db.commit()
    return {"success": True}

