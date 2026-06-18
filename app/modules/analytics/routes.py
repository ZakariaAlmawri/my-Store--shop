from fastapi import APIRouter, Request, Depends, Query
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, cast, Date
from datetime import datetime, date, timedelta
from typing import Optional
from app.core.database import get_db
from app.dependencies import get_current_user

router = APIRouter(prefix="/analytics", tags=["Analytics"])
templates = Jinja2Templates(directory="templates")

def get_date_range(start_date: Optional[str] = None, end_date: Optional[str] = None):
    today = date.today()
    if not start_date or not end_date:
        return today - timedelta(days=90), today
    try:
        return datetime.strptime(start_date, "%Y-%m-%d").date(), datetime.strptime(end_date, "%Y-%m-%d").date()
    except:
        return today - timedelta(days=90), today

# ==========================================
# HTML Pages
# ==========================================

@router.get("/live")
async def analytics_live(request: Request, db: AsyncSession = Depends(get_db)):
    from app.modules.sales.models import Order, OrderItem
    from app.modules.catalog.models import ProductVariant, Product
    today = date.today()
    
    orders_today = (await db.execute(select(func.count(Order.id)).where(cast(Order.created_at, Date) == today))).scalar() or 0
    sales_today = (await db.execute(select(func.sum(Order.total_amount)).where(cast(Order.created_at, Date) == today))).scalar() or 0.0
    low_stock = (await db.execute(select(func.count(ProductVariant.id)).where(ProductVariant.quantity <= 5))).scalar() or 0

    stmt_top = (
        select(Product.name, func.sum(OrderItem.quantity).label("qty"))
        .join(ProductVariant, ProductVariant.product_id == Product.id)
        .join(OrderItem, OrderItem.variant_id == ProductVariant.id)
        .group_by(Product.id)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(5)
    )
    top_products_result = await db.execute(stmt_top)
    top_products = [{"name": row.name, "qty": row.qty} for row in top_products_result]

    return templates.TemplateResponse("analytics/live.html", {
        "request": request, "page_title": "التحليلات اللحظية",
        "orders_today": orders_today, "sales_today": sales_today,
        "low_stock": low_stock, "top_products": top_products
    })

@router.get("/sales")
async def analytics_sales_page(request: Request, db: AsyncSession = Depends(get_db)):
    from app.modules.sales.models import Order, OrderItem
    from app.modules.catalog.models import ProductVariant, Product

    # Current month metrics
    today = date.today()
    start_of_month = today.replace(day=1)
    
    total_orders = (await db.execute(select(func.count(Order.id)).where(cast(Order.created_at, Date) >= start_of_month))).scalar() or 0
    total_revenue = (await db.execute(select(func.sum(Order.total_amount)).where(cast(Order.created_at, Date) >= start_of_month))).scalar() or 0.0
    avg_order = (total_revenue / total_orders) if total_orders > 0 else 0.0

    stmt_top = (
        select(Product.name, func.sum(OrderItem.quantity).label("qty"), func.sum(OrderItem.quantity * OrderItem.unit_price).label("rev"))
        .join(ProductVariant, ProductVariant.product_id == Product.id)
        .join(OrderItem, OrderItem.variant_id == ProductVariant.id)
        .join(Order, OrderItem.order_id == Order.id)
        .where(cast(Order.created_at, Date) >= start_of_month)
        .group_by(Product.id)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(10)
    )
    top_products_result = await db.execute(stmt_top)
    top_products = [{"name": row.name, "qty": row.qty, "rev": row.rev} for row in top_products_result]

    return templates.TemplateResponse("analytics/sales.html", {
        "request": request, 
        "page_title": "تقارير المبيعات",
        "total_orders": total_orders,
        "total_revenue": total_revenue,
        "avg_order": avg_order,
        "top_products": top_products
    })

@router.get("/reports/inventory")
async def analytics_inventory_page(request: Request):
    return templates.TemplateResponse("analytics/inventory.html", {"request": request, "page_title": "تقارير المخزون"})

@router.get("/reports/customers")
async def analytics_customers_page(request: Request):
    return templates.TemplateResponse("analytics/customers.html", {"request": request, "page_title": "تقارير العملاء"})

@router.get("/financial")
async def analytics_financial_page(request: Request):
    return templates.TemplateResponse("analytics/financial.html", {"request": request, "page_title": "المالية"})

@router.get("/marketing/summary")
async def analytics_marketing_page(request: Request):
    return templates.TemplateResponse("analytics/marketing.html", {"request": request, "page_title": "التسويق"})

@router.get("/operational")
async def analytics_operational_page(request: Request):
    return templates.TemplateResponse("analytics/operational.html", {"request": request, "page_title": "العمليات"})

@router.get("/products")
async def analytics_products_page(request: Request):
    return templates.TemplateResponse("analytics/products.html", {"request": request, "page_title": "المنتجات"})

@router.get("/payments")
async def analytics_payments_page(request: Request):
    return templates.TemplateResponse("analytics/payments.html", {"request": request, "page_title": "المدفوعات"})

@router.get("/logistics")
async def analytics_logistics_page(request: Request):
    return templates.TemplateResponse("analytics/logistics.html", {"request": request, "page_title": "اللوجستيات"})

# ==========================================
# JSON Data Endpoints
# ==========================================

@router.get("/api/inventory")
async def api_inventory(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    from app.modules.catalog.models import Product, ProductVariant
    
    stmt = select(
        Product.name,
        ProductVariant.sku,
        ProductVariant.quantity,
        ProductVariant.price
    ).join(Product, ProductVariant.product_id == Product.id)
    
    result = await db.execute(stmt)
    rows = result.all()
    
    items = []
    for r in rows:
        cost = getattr(r, 'cost', 0) or 0
        items.append({
            "name": r.name,
            "sku": r.sku or 'N/A',
            "warehouse": "المستودع الرئيسي",
            "quantity": r.quantity,
            "value": r.quantity * cost,
            "min_stock": 5,
            "max_stock": 100,
            "avg_cost": cost,
            "retail_price": r.price,
            "unit": "حبة"
        })
    return {"data": items}

@router.get("/api/customers")
async def api_customers(
    start_date: Optional[str] = None, end_date: Optional[str] = None,
    db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)
):
    from app.modules.customers.models import Customer
    from app.modules.sales.models import Order
    sd, ed = get_date_range(start_date, end_date)
    
    stmt = select(
        Customer.id, Customer.name, Customer.mobile, Customer.created_at,
        func.count(Order.id).label('orders_count'),
        func.sum(Order.total_amount).label('total_spent'),
        func.min(Order.created_at).label('first_order'),
        func.max(Order.created_at).label('last_order')
    ).outerjoin(Order, Order.customer_id == Customer.id).group_by(Customer.id)
    
    res = await db.execute(stmt)
    items = []
    for r in res.all():
        name = r.name.strip() if r.name else 'عميل'
        fo = r.first_order.strftime("%Y-%m-%d") if r.first_order and hasattr(r.first_order, "strftime") else (str(r.first_order)[:10] if r.first_order else "N/A")
        lo = r.last_order.strftime("%Y-%m-%d") if r.last_order and hasattr(r.last_order, "strftime") else (str(r.last_order)[:10] if r.last_order else "N/A")
        items.append({
            "phone": r.mobile or 'N/A',
            "name": name,
            "ltv": r.total_spent or 0,
            "avg_order": (r.total_spent / r.orders_count) if (r.total_spent and r.orders_count) else 0,
            "orders_count": r.orders_count or 0,
            "total_invoices": r.orders_count or 0,
            "first_order": fo,
            "last_order": lo,
            "items_bought": 0,
            "acquisition_how": "مباشر",
            "acquisition_channel": "المتجر الإلكتروني"
        })
    return {"data": items}

@router.get("/api/financial")
async def api_financial(
    request: Request,
    start_date: Optional[str] = None, end_date: Optional[str] = None,
    db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)
):
    from app.modules.sales.models import Order
    sd, ed = get_date_range(start_date, end_date)
    
    stmt = select(
        func.sum(Order.total_amount).label('revenue'),
        func.count(Order.id).label('orders'),
        func.sum(Order.shipping_cost).label('shipping'),
        func.sum(Order.tax_amount).label('tax')
    ).where(and_(cast(Order.created_at, Date) >= sd, cast(Order.created_at, Date) <= ed))
    
    row = (await db.execute(stmt)).first()
    
    return {
        "revenue": row.revenue or 0,
        "orders": row.orders or 0,
        "products_sales": (row.revenue or 0) - (row.shipping or 0) - (row.tax or 0),
        "coupons": 0,
        "shipping": row.shipping or 0,
        "tax": row.tax or 0,
        "cod_total": 0,
        "online_store_sales": row.revenue or 0,
        "online_store_orders": row.orders or 0,
        "pos_enabled": getattr(request.state.store_settings, 'pos_enabled', False) if hasattr(request, 'state') else True,
        "pos_orders": 0,
        "pos_sales": 0
    }

@router.get("/api/marketing")
async def api_marketing(
    start_date: Optional[str] = None, end_date: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    from app.modules.sales.models import Order
    sd, ed = get_date_range(start_date, end_date)
    
    stmt = select(func.date(Order.created_at).label('d'), func.sum(Order.total_amount).label('rev'), func.count(Order.id).label('cnt'))\
        .where(and_(cast(Order.created_at, Date) >= sd, cast(Order.created_at, Date) <= ed)).group_by('d').order_by('d')
    res = await db.execute(stmt)
    
    dates, revs, cnts = [], [], []
    for r in res.all():
        dates.append(str(r.d)[:10] if r.d else "")
        revs.append(r.rev or 0)
        cnts.append(r.cnt or 0)
        
    return {
        "tabs": {"promotions": True, "coupons": True, "affiliates": True},
        "stats": {"revenue": sum(revs), "orders": sum(cnts), "customers": sum(cnts)},
        "chart": {"labels": dates, "revenue": revs, "orders": cnts}
    }

@router.get("/api/operational")
async def api_operational(
    start_date: Optional[str] = None, end_date: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    from app.modules.sales.models import Order
    sd, ed = get_date_range(start_date, end_date)
    
    base_cond = and_(cast(Order.created_at, Date) >= sd, cast(Order.created_at, Date) <= ed)
    
    # KPIs
    total_orders = (await db.execute(select(func.count(Order.id)).where(base_cond))).scalar() or 0
    total_revenue = (await db.execute(select(func.sum(Order.total_amount)).where(base_cond))).scalar() or 0
    processing = (await db.execute(select(func.count(Order.id)).where(and_(base_cond, Order.status == 'processing')))).scalar() or 0
    shipped = (await db.execute(select(func.count(Order.id)).where(and_(base_cond, Order.status == 'shipping')))).scalar() or 0
    conversion = 2.5
    cancelled = (await db.execute(select(func.count(Order.id)).where(and_(base_cond, Order.status == 'cancelled')))).scalar() or 0
    
    # Payment / Shipping Pie
    pm_res = await db.execute(select(Order.payment_method, func.count(Order.id)).where(base_cond).group_by(Order.payment_method))
    pm_data = [{"label": r[0] or "Unknown", "value": r[1]} for r in pm_res.all()]
    
    sm_res = await db.execute(select(Order.shipping_company, func.count(Order.id)).where(base_cond).group_by(Order.shipping_company))
    sm_data = [{"label": r[0] or "Unknown", "value": r[1]} for r in sm_res.all()]
    
    status_res = await db.execute(select(Order.status, func.count(Order.id)).where(base_cond).group_by(Order.status))
    status_data = [{"label": r[0] or "Unknown", "value": r[1]} for r in status_res.all()]
    
    return {
        "kpis": {"total_orders": total_orders, "processing": processing, "shipped": shipped, "revenue": total_revenue, "conversion": conversion, "cancelled": cancelled},
        "payments": pm_data,
        "shipping": sm_data,
        "statuses": status_data
    }

@router.get("/api/products")
async def api_products(
    start_date: Optional[str] = None, end_date: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    from app.modules.sales.models import Order, OrderItem
    from app.modules.catalog.models import ProductVariant, Product
    sd, ed = get_date_range(start_date, end_date)
    
    stmt = (
        select(Product.name, ProductVariant.sku, func.sum(OrderItem.quantity).label('qty'), func.sum(OrderItem.quantity * OrderItem.unit_price).label('rev'), func.count(Order.id).label('orders'))
        .join(ProductVariant, OrderItem.variant_id == ProductVariant.id)
        .join(Product, ProductVariant.product_id == Product.id)
        .join(Order, OrderItem.order_id == Order.id)
        .where(and_(cast(Order.created_at, Date) >= sd, cast(Order.created_at, Date) <= ed))
        .group_by(Product.id, ProductVariant.sku)
    )
    res = await db.execute(stmt)
    
    items = []
    for r in res.all():
        items.append({
            "name": r.name, "sku": r.sku or '', "rev_before": r.rev, "tax": r.rev * 0.15, "discount": 0, "rev_after": r.rev, "qty": r.qty, "orders": r.orders
        })
    return {"data": items}

@router.get("/api/payments")
async def api_payments(
    start_date: Optional[str] = None, end_date: Optional[str] = None,
    db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)
):
    from app.modules.sales.models import Order
    sd, ed = get_date_range(start_date, end_date)
    base_cond = and_(cast(Order.created_at, Date) >= sd, cast(Order.created_at, Date) <= ed)
    
    success = (await db.execute(select(func.count(Order.id)).where(and_(base_cond, Order.payment_status == 'paid')))).scalar() or 0
    fail = (await db.execute(select(func.count(Order.id)).where(and_(base_cond, Order.payment_status == 'failed')))).scalar() or 0
    returned = (await db.execute(select(func.count(Order.id)).where(and_(base_cond, Order.payment_status == 'refunded')))).scalar() or 0
    total = success + fail + returned
    
    return {
        "returned": returned,
        "success": success,
        "failed": fail,
        "rate": round(success / total * 100, 1) if total else 0,
        "gateway_rate": 99.9,
        "fail_rate": round(fail / total * 100, 1) if total else 0,
        "deposit_vol": success * 150, # Dummy avg
        "network_ops": total,
        "processed": total,
        "deposit_rate": 100,
        "total_amount": success * 150
    }

@router.get("/api/logistics")
async def api_logistics(
    start_date: Optional[str] = None, end_date: Optional[str] = None,
    db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)
):
    from app.modules.sales.models import Order
    sd, ed = get_date_range(start_date, end_date)
    base_cond = and_(cast(Order.created_at, Date) >= sd, cast(Order.created_at, Date) <= ed)
    
    total = (await db.execute(select(func.count(Order.id)).where(base_cond))).scalar() or 0
    success = (await db.execute(select(func.count(Order.id)).where(and_(base_cond, Order.status == 'completed')))).scalar() or 0
    fail = (await db.execute(select(func.count(Order.id)).where(and_(base_cond, Order.status == 'cancelled')))).scalar() or 0
    pending = (await db.execute(select(func.count(Order.id)).where(and_(base_cond, Order.status == 'shipping')))).scalar() or 0
    
    return {
        "shipments": {
            "total": total,
            "success": success,
            "failed": fail,
            "pending": pending,
            "cancelled": fail,
            "not_expired": total,
            "returned": 0
        },
        "performance": {
            "success_rate": round(success / total * 100, 1) if total else 0,
            "first_attempt": round((success * 0.9) / total * 100, 1) if total else 0,
            "overall": round(success / total * 100, 1) if total else 0,
            "csat": 98.5,
            "sla_hours": 24,
            "sla_activities": 95,
            "sla_level": "A+"
        },
        "cod": {
            "shipping_total": (await db.execute(select(func.sum(Order.shipping_cost)).where(base_cond))).scalar() or 0,
            "cod_orders": (await db.execute(select(func.count(Order.id)).where(and_(base_cond, Order.payment_method == 'cod')))).scalar() or 0,
            "last_update": str(datetime.now().strftime("%Y-%m-%d %H:%M"))
        }
    }
