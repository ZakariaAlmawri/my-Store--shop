"""
Storefront Routes — Customer-facing pages for the online store.
Handles homepage, product listing, product detail, and shopping cart.
"""

import json
import math
from typing import Optional

from fastapi import APIRouter, Request, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload, joinedload

from app.core.database import get_db
from app.core.logger import get_logger
from app.modules.catalog.models import Product, Category, ProductVariant, ProductImage
from app.modules.inventory.models import InventoryItem
from app.modules.sales.models import Order, OrderItem, ShippingAddress, OrderStatusHistory
from app.modules.storefront.cart_service import CartService

from app.core.currency_middleware import convert_price

router = APIRouter(tags=["Storefront"])
templates = Jinja2Templates(directory="templates")
templates.env.filters["convert_price"] = convert_price

PRODUCTS_PER_PAGE = 24


# ═══════════════════════════════════════════════════════════════════════════
# HOMEPAGE
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/")
async def homepage(request: Request, db: AsyncSession = Depends(get_db)):
    """Customer-facing homepage with hero, featured products, and categories."""
    # Featured / latest products (Active only, limit 8)
    products_stmt = (
        select(Product)
        .where(Product.status == "Active")
        .options(selectinload(Product.images), selectinload(Product.variants))
        .order_by(Product.created_at.desc())
        .limit(8)
    )
    products_result = await db.execute(products_stmt)
    featured_products = list(products_result.scalars().all())

    # Calculate accurate stock for featured products
    from app.modules.inventory.service import get_variant_total_stock
    for p in featured_products:
        for v in p.variants:
            v.quantity = await get_variant_total_stock(db, v.id)

    # Active categories
    categories_stmt = (
        select(Category)
        .where(Category.is_active == True)
        .order_by(Category.sort_order.asc())
    )
    categories_result = await db.execute(categories_stmt)
    categories = categories_result.scalars().all()

    cart_count = CartService.get_cart_count(request)

    return templates.TemplateResponse(
        "storefront/home.html",
        {
            "request": request,
            "products": featured_products,
            "categories": categories,
            "cart_count": cart_count,
        },
    )


# ═══════════════════════════════════════════════════════════════════════════
# PRODUCT LISTING (SHOP / CATEGORY)
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/shop")
async def product_list(
    request: Request,
    q: Optional[str] = None,
    sort: str = "newest",
    page: int = Query(1, ge=1),
    in_stock: Optional[bool] = None,
    price_min: Optional[float] = None,
    price_max: Optional[float] = None,
    db: AsyncSession = Depends(get_db),
):
    """All products page with search, filter, sort, and pagination."""
    return await _render_product_list(
        request, db, q=q, sort=sort, page=page,
        in_stock=in_stock, price_min=price_min, price_max=price_max,
    )


@router.get("/category/{slug}")
async def category_products(
    request: Request,
    slug: str,
    q: Optional[str] = None,
    sort: str = "newest",
    page: int = Query(1, ge=1),
    in_stock: Optional[bool] = None,
    price_min: Optional[float] = None,
    price_max: Optional[float] = None,
    db: AsyncSession = Depends(get_db),
):
    """Products filtered by category."""
    # Resolve category
    cat_result = await db.execute(
        select(Category).where(Category.slug == slug, Category.is_active == True)
    )
    category = cat_result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code=404, detail="التصنيف غير موجود")

    return await _render_product_list(
        request, db, category=category, q=q, sort=sort, page=page,
        in_stock=in_stock, price_min=price_min, price_max=price_max,
    )


async def _render_product_list(
    request: Request,
    db: AsyncSession,
    category: Optional[Category] = None,
    q: Optional[str] = None,
    sort: str = "newest",
    page: int = 1,
    in_stock: Optional[bool] = None,
    price_min: Optional[float] = None,
    price_max: Optional[float] = None,
):
    """Shared product listing logic for /shop and /category/{slug}."""

    # Build base query — only active products
    stmt = (
        select(Product)
        .where(Product.status == "Active")
        .options(selectinload(Product.images), selectinload(Product.variants))
    )

    # Category filter
    if category:
        stmt = stmt.where(Product.category_id == category.id)

    # Search
    if q:
        stmt = stmt.where(Product.name.ilike(f"%{q}%"))

    # Sorting
    if sort == "price_asc":
        stmt = stmt.order_by(Product.created_at.asc())  # approximate; real sort done in Python
    elif sort == "price_desc":
        stmt = stmt.order_by(Product.created_at.desc())
    else:  # newest
        stmt = stmt.order_by(Product.created_at.desc())

    result = await db.execute(stmt)
    all_products = list(result.scalars().all())

    # In-memory filters and stock synchronization
    from app.modules.inventory.service import get_variant_total_stock
    
    # We always fetch stock to ensure display is accurate
    filtered = []
    for p in all_products:
        min_price = min((v.price for v in p.variants), default=0)
        
        # Sync stock for each variant
        total_qty = 0
        for v in p.variants:
            v_actual_stock = await get_variant_total_stock(db, v.id)
            v.quantity = v_actual_stock # Sync to model in-memory for template
            total_qty += v_actual_stock
            
        # Apply filters
        if in_stock and total_qty <= 0:
            continue
        if price_min is not None and min_price < price_min:
            continue
        if price_max is not None and min_price > price_max:
            continue
        filtered.append(p)
    all_products = filtered

    # In-memory price sorting
    if sort == "price_asc":
        all_products.sort(key=lambda p: min((v.price for v in p.variants), default=0))
    elif sort == "price_desc":
        all_products.sort(key=lambda p: min((v.price for v in p.variants), default=0), reverse=True)

    # Pagination
    total = len(all_products)
    total_pages = max(1, math.ceil(total / PRODUCTS_PER_PAGE))
    page = min(page, total_pages)
    start = (page - 1) * PRODUCTS_PER_PAGE
    products = all_products[start : start + PRODUCTS_PER_PAGE]

    # All categories for sidebar
    cat_stmt = select(Category).where(Category.is_active == True).order_by(Category.sort_order)
    cat_result = await db.execute(cat_stmt)
    categories = cat_result.scalars().all()

    cart_count = CartService.get_cart_count(request)

    return templates.TemplateResponse(
        "storefront/product_list.html",
        {
            "request": request,
            "products": products,
            "categories": categories,
            "current_category": category,
            "search_query": q or "",
            "sort": sort,
            "page": page,
            "total_pages": total_pages,
            "total_products": total,
            "in_stock": in_stock,
            "price_min": price_min,
            "price_max": price_max,
            "cart_count": cart_count,
        },
    )


# ═══════════════════════════════════════════════════════════════════════════
# PRODUCT DETAIL
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/product/{slug}")
async def product_detail(
    request: Request,
    slug: str,
    db: AsyncSession = Depends(get_db),
):
    """Product detail page with images, variants, stock, and related products."""
    stmt = (
        select(Product)
        .where(Product.slug == slug, Product.status == "Active")
        .options(
            selectinload(Product.images),
            selectinload(Product.variants),
            selectinload(Product.options),
            selectinload(Product.category),
        )
    )
    result = await db.execute(stmt)
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="المنتج غير موجود")

    # Total stock across all variants from Inventory Service
    from app.modules.inventory.service import get_variant_total_stock
    total_stock = 0
    
    # Parse variant options for display & fetch accurate quantities
    variants_data = []
    for v in product.variants:
        v_stock = await get_variant_total_stock(db, v.id)
        total_stock += v_stock
        try:
            opts = json.loads(v.options) if v.options and v.options != "{}" else {}
        except (json.JSONDecodeError, TypeError) as e:
            get_logger().warning(f"Failed to parse variant options for variant {v.id}", extra={"error": str(e)})
            opts = {}
        variants_data.append({
            "id": v.id,
            "sku": v.sku,
            "price": v.price,
            "compare_at_price": v.compare_at_price,
            "quantity": v_stock,
            "options": opts,
        })

    # Related products (same category, exclude current, limit 4)
    related = []
    if product.category_id:
        rel_stmt = (
            select(Product)
            .where(
                Product.category_id == product.category_id,
                Product.id != product.id,
                Product.status == "Active",
            )
            .options(selectinload(Product.images), selectinload(Product.variants))
            .order_by(Product.created_at.desc())
            .limit(4)
        )
        rel_result = await db.execute(rel_stmt)
        related = rel_result.scalars().all()

    cart_count = CartService.get_cart_count(request)

    # Load custom fields for this product
    from app.modules.settings.models import CustomFieldValue, CustomField
    cf_stmt = (
        select(CustomFieldValue)
        .where(CustomFieldValue.entity_type == "product", CustomFieldValue.entity_id == str(product.id))
        .options(selectinload(CustomFieldValue.field))
    )
    cf_result = await db.execute(cf_stmt)
    cf_values = cf_result.scalars().all()
    # Filter to only visible fields
    product_custom_fields = []
    for cfv in cf_values:
        if cfv.field and getattr(cfv.field, 'is_visible_to_customer', True):
            product_custom_fields.append({
                "name": cfv.field.label_ar,
                "value": cfv.value.get("value", "") if isinstance(cfv.value, dict) else str(cfv.value),
                "group": getattr(cfv.field, 'group', None),
                "field_type": cfv.field.field_type.value if cfv.field.field_type else "text",
            })

    return templates.TemplateResponse(
        "storefront/product_detail.html",
        {
            "request": request,
            "product": product,
            "total_stock": total_stock,
            "variants_data": variants_data,
            "variants_json": json.dumps(variants_data, ensure_ascii=False),
            "related_products": related,
            "cart_count": cart_count,
            "product_custom_fields": product_custom_fields,
        },
    )


# ═══════════════════════════════════════════════════════════════════════════
# SHOPPING CART PAGE
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/cart")
async def cart_page(request: Request, db: AsyncSession = Depends(get_db)):
    """Shopping cart page."""
    cart_items = CartService.get_cart(request)
    enriched_items = []
    subtotal = 0.0

    for item in cart_items:
        stmt = (
            select(ProductVariant)
            .where(ProductVariant.id == item["variant_id"])
            .options(
                joinedload(ProductVariant.product).selectinload(Product.images)
            )
        )
        result = await db.execute(stmt)
        variant = result.unique().scalar_one_or_none()
        if not variant:
            continue

        line_total = variant.price * item["quantity"]
        subtotal += line_total
        
        # Accurate stock for cart validation
        from app.modules.inventory.service import get_variant_total_stock
        v_stock = await get_variant_total_stock(db, variant.id)
        
        enriched_items.append({
            "variant_id": variant.id,
            "product_name": variant.product.name if variant.product else "Unknown",
            "product_slug": variant.product.slug if variant.product else "",
            "sku": variant.sku,
            "price": variant.price,
            "compare_at_price": variant.compare_at_price,
            "quantity": item["quantity"],
            "line_total": line_total,
            "available_stock": v_stock,
            "image": (
                variant.product.images[0].image_url
                if variant.product and variant.product.images
                else "/static/placeholder.png"
            ),
        })

    # Tax estimate
    from app.modules.settings.service import ConfigurationService
    settings = await ConfigurationService.get_settings(db)
    shipping_cost = await ConfigurationService.calculate_shipping(db, subtotal)
    taxable = subtotal + shipping_cost
    tax_res = ConfigurationService.calculate_tax(taxable, settings)

    if settings.tax_inclusive:
        total = taxable
    else:
        total = taxable + tax_res["tax_amount"]

    # Discount from session (if coupon was applied)
    discount = request.session.get("discount", 0.0)
    discount_code = request.session.get("discount_code", "")
    total = max(0, total - discount)

    cart_count = CartService.get_cart_count(request)

    return templates.TemplateResponse(
        "storefront/cart.html",
        {
            "request": request,
            "items": enriched_items,
            "subtotal": round(subtotal, 2),
            "shipping": round(shipping_cost, 2),
            "tax": round(tax_res["tax_amount"], 2),
            "discount": round(discount, 2),
            "discount_code": discount_code,
            "total": round(total, 2),
            "cart_count": cart_count,
            "is_empty": len(enriched_items) == 0,
        },
    )


# ═══════════════════════════════════════════════════════════════════════════
# CART API ENDPOINTS (JSON)
# ═══════════════════════════════════════════════════════════════════════════

from pydantic import BaseModel

class AddToCartRequest(BaseModel):
    variant_id: str
    quantity: int = 1

class UpdateCartRequest(BaseModel):
    variant_id: str
    quantity: int

class RemoveCartRequest(BaseModel):
    variant_id: str

class ApplyCouponRequest(BaseModel):
    code: str


@router.post("/cart/add")
async def cart_add(req: AddToCartRequest, request: Request, db: AsyncSession = Depends(get_db)):
    """Add item to cart."""
    # Validate variant exists
    result = await db.execute(select(ProductVariant).where(ProductVariant.id == req.variant_id))
    variant = result.scalar_one_or_none()
    if not variant:
        return JSONResponse({"error": "المنتج غير موجود"}, status_code=404)

    from app.modules.inventory.service import get_variant_total_stock
    actual_stock = await get_variant_total_stock(db, variant.id)
    
    if actual_stock < req.quantity:
        return JSONResponse({"error": "الكمية غير متوفرة"}, status_code=400)

    CartService.add_item(request, req.variant_id, req.quantity)
    return {"success": True, "cart_count": CartService.get_cart_count(request)}


@router.post("/cart/update")
async def cart_update(req: UpdateCartRequest, request: Request):
    """Update item quantity in cart."""
    CartService.update_item(request, req.variant_id, req.quantity)
    return {"success": True, "cart_count": CartService.get_cart_count(request)}


@router.post("/cart/remove")
async def cart_remove(req: RemoveCartRequest, request: Request):
    """Remove item from cart."""
    CartService.remove_item(request, req.variant_id)
    return {"success": True, "cart_count": CartService.get_cart_count(request)}


@router.post("/cart/apply-coupon")
async def cart_apply_coupon(
    req: ApplyCouponRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Apply a coupon code using existing DiscountService."""
    from app.modules.marketing.service import DiscountService

    cart_items = CartService.get_cart(request)
    if not cart_items:
        return JSONResponse({"error": "السلة فارغة"}, status_code=400)

    # Calculate subtotal
    subtotal = 0.0
    for item in cart_items:
        result = await db.execute(select(ProductVariant).where(ProductVariant.id == item["variant_id"]))
        variant = result.scalar_one_or_none()
        if variant:
            subtotal += variant.price * item["quantity"]

    # Call existing DiscountService
    svc = DiscountService(db)
    discount_result = await svc.apply_discounts(cart_items, subtotal, coupon_code=req.code)

    total_discount = sum(d.get("amount", 0) for d in discount_result)

    if total_discount > 0:
        request.session["discount"] = round(total_discount, 2)
        request.session["discount_code"] = req.code
        return {
            "success": True,
            "discount": round(total_discount, 2),
            "message": f"تم تطبيق الكوبون بنجاح! خصم {round(total_discount, 2)} ر.س",
        }
    else:
        request.session["discount"] = 0.0
        request.session["discount_code"] = ""
        return JSONResponse(
            {"error": "الكوبون غير صالح أو منتهي الصلاحية"},
            status_code=400,
        )


# ═══════════════════════════════════════════════════════════════════════════
# ORDER CONFIRMATION
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/order/confirmation/{order_id}")
async def order_confirmation(
    request: Request,
    order_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Order confirmation page shown after successful checkout."""
    stmt = (
        select(Order)
        .where(Order.id == order_id)
        .options(
            selectinload(Order.items).joinedload(OrderItem.variant).joinedload(ProductVariant.product).selectinload(Product.images),
            selectinload(Order.shipping_address),
            selectinload(Order.history),
        )
    )
    result = await db.execute(stmt)
    order = result.unique().scalar_one_or_none()

    if not order:
        raise HTTPException(status_code=404, detail="الطلب غير موجود")

    cart_count = CartService.get_cart_count(request)
    
    # Fetch bank accounts if payment method is bank_transfer and status is pending
    bank_accounts = []
    if order.payment_method == "bank_transfer" and order.payment_status in ["pending", "cod_pending"]:
        from app.modules.payments.models import BankAccount
        stmt_banks = select(BankAccount).where(BankAccount.is_active == True, BankAccount.show_at_checkout == True)
        res_banks = await db.execute(stmt_banks)
        bank_accounts = res_banks.scalars().all()

    return templates.TemplateResponse(
        "storefront/order_confirmation.html",
        {
            "request": request,
            "order": order,
            "cart_count": cart_count,
            "bank_accounts": bank_accounts,
        },
    )

@router.get("/checkout/pay/{order_id}")
async def process_online_payment(
    request: Request,
    order_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Initiates the payment process for online payments and redirects the user."""
    stmt = select(Order).where(Order.id == order_id)
    result = await db.execute(stmt)
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(status_code=404, detail="الطلب غير موجود")

    if order.payment_status in ["paid", "refunded"]:
        return RedirectResponse(url=f"/order/confirmation/{order.id}", status_code=303)

    from app.modules.payments.services import MockPaymentService
    # Currently pointing to the mock gateway for "online" since we don't have a specific slug built in checkout HTML for each gateway.
    # We will simulate a click on "online" mapping to the 'credit_card' mock gateway.
    res = await MockPaymentService.initiate_payment(db, order, gateway_slug="credit_card")
    
    if res.get("status") == "initiated" and "redirect_url" in res:
        return RedirectResponse(url=res["redirect_url"], status_code=303)
    
    # Fallback to confirmation page if gateway failed
    return RedirectResponse(url=f"/order/confirmation/{order.id}?error=gateway_error", status_code=303)


# ═══════════════════════════════════════════════════════════════════════════
# ORDER TRACKING
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/order/track/{order_id}")
async def order_tracking(
    request: Request,
    order_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Customer-facing order tracking page with status timeline."""
    stmt = (
        select(Order)
        .where(Order.id == order_id)
        .options(
            selectinload(Order.items).joinedload(OrderItem.variant).joinedload(ProductVariant.product).selectinload(Product.images),
            selectinload(Order.shipping_address),
            selectinload(Order.history),
        )
    )
    result = await db.execute(stmt)
    order = result.unique().scalar_one_or_none()

    if not order:
        raise HTTPException(status_code=404, detail="الطلب غير موجود")

    # Build status timeline
    status_labels = {
        "new": {"label": "طلب جديد", "icon": "fa-file-alt", "color": "#3b82f6"},
        "pending_payment": {"label": "بانتظار الدفع", "icon": "fa-clock", "color": "#f59e0b"},
        "processing": {"label": "قيد المعالجة", "icon": "fa-cog", "color": "#8b5cf6"},
        "ready": {"label": "جاهز للشحن", "icon": "fa-box", "color": "#06b6d4"},
        "shipping": {"label": "جارٍ الشحن", "icon": "fa-truck", "color": "#3b82f6"},
        "completed": {"label": "مكتمل", "icon": "fa-check-circle", "color": "#22c55e"},
        "cancelled": {"label": "ملغي", "icon": "fa-times-circle", "color": "#ef4444"},
        "returned": {"label": "مرتجع", "icon": "fa-undo", "color": "#f97316"},
    }

    cart_count = CartService.get_cart_count(request)

    return templates.TemplateResponse(
        "storefront/order_tracking.html",
        {
            "request": request,
            "order": order,
            "status_labels": status_labels,
            "cart_count": cart_count,
        },
    )


# ═══════════════════════════════════════════════════════════════════════════
# CUSTOMER AUTH (Register / Login / Logout)
# ═══════════════════════════════════════════════════════════════════════════

from app.modules.customers.models import Customer
from app.core.security import get_password_hash, verify_password
from fastapi import Form
from fastapi.responses import RedirectResponse


def get_current_customer(request: Request):
    """Helper to get current customer from session, or None."""
    customer_id = request.session.get("customer_id")
    return customer_id


@router.get("/account/register")
async def register_page(request: Request):
    """Customer registration page."""
    cart_count = CartService.get_cart_count(request)
    return templates.TemplateResponse(
        "storefront/register.html",
        {"request": request, "cart_count": cart_count, "error": None},
    )


@router.post("/account/register")
async def register_submit(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    mobile: str = Form(""),
    password: str = Form(...),
    confirm_password: str = Form(""),
    terms: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    """Process customer registration."""
    cart_count = CartService.get_cart_count(request)
    ctx = {"request": request, "cart_count": cart_count, "error": None}

    # Validate confirm password
    if confirm_password and password != confirm_password:
        ctx["error"] = "كلمة المرور غير متطابقة"
        return templates.TemplateResponse("storefront/register.html", ctx)

    # Validate password length
    if len(password) < 8:
        ctx["error"] = "كلمة المرور يجب أن تكون 8 أحرف على الأقل"
        return templates.TemplateResponse("storefront/register.html", ctx)

    # Check duplicate email
    existing = await db.execute(
        select(Customer).where(Customer.email == email)
    )
    if existing.scalar_one_or_none():
        ctx["error"] = "البريد الإلكتروني مسجل مسبقاً"
        return templates.TemplateResponse("storefront/register.html", ctx)

    customer = Customer(
        name=name,
        email=email,
        mobile=mobile,
        password_hash=get_password_hash(password),
    )
    db.add(customer)
    await db.commit()
    await db.refresh(customer)

    # Auto-login
    request.session["customer_id"] = customer.id
    request.session["customer_name"] = customer.name

    return RedirectResponse(url="/account/dashboard", status_code=303)


@router.get("/account/login")
async def login_page_customer(request: Request, next: str = None):
    """Customer login page."""
    cart_count = CartService.get_cart_count(request)
    return templates.TemplateResponse(
        "storefront/login.html",
        {"request": request, "cart_count": cart_count, "error": None, "next": next},
    )

from app.core.rate_limit import limiter
from datetime import timedelta, datetime

@router.post("/account/login")
@limiter.limit("5/minute")
async def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    next_url: str = Form(None),
    db: AsyncSession = Depends(get_db),
):
    """Process customer login."""
    result = await db.execute(
        select(Customer).where(Customer.email == email, Customer.is_active == True)
    )
    customer = result.scalar_one_or_none()
    
    if customer:
        if customer.locked_until and customer.locked_until > datetime.now():
            cart_count = CartService.get_cart_count(request)
            return templates.TemplateResponse(
                "storefront/login.html",
                {"request": request, "cart_count": cart_count, "error": f"تم قفل الحساب مؤقتاً بسبب محاولات الدخول الفاشلة. حاول مجدداً بعد {customer.locked_until.strftime('%H:%M:%S')}."},
            )

    if not customer or not customer.password_hash or not verify_password(password, customer.password_hash):
        if customer:
            customer.failed_login_attempts += 1
            if customer.failed_login_attempts >= 5:
                customer.locked_until = datetime.now() + timedelta(minutes=15)
            await db.commit()
            
        cart_count = CartService.get_cart_count(request)
        return templates.TemplateResponse(
            "storefront/login.html",
            {"request": request, "cart_count": cart_count, "error": "البريد الإلكتروني أو كلمة المرور غير صحيحة"},
        )
        
    customer.failed_login_attempts = 0
    customer.locked_until = None
    await db.commit()

    request.session["customer_id"] = customer.id
    request.session["customer_name"] = customer.name

    redirect_target = next_url if next_url and next_url.startswith("/") else "/account/dashboard"
    return RedirectResponse(url=redirect_target, status_code=303)


@router.get("/account/logout")
async def logout_customer(request: Request):
    """Customer logout."""
    request.session.pop("customer_id", None)
    request.session.pop("customer_name", None)
    return RedirectResponse(url="/", status_code=303)


# ═══════════════════════════════════════════════════════════════════════════
# CUSTOMER PROFILE & ORDER HISTORY
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/account/profile")
async def customer_profile(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Customer profile page."""
    customer_id = get_current_customer(request)
    if not customer_id:
        return RedirectResponse(url="/account/login", status_code=303)

    result = await db.execute(
        select(Customer).where(Customer.id == customer_id)
    )
    customer = result.scalar_one_or_none()
    if not customer:
        request.session.pop("customer_id", None)
        return RedirectResponse(url="/account/login", status_code=303)

    cart_count = CartService.get_cart_count(request)

    return templates.TemplateResponse(
        "storefront/profile.html",
        {"request": request, "customer": customer, "cart_count": cart_count},
    )


@router.get("/account/orders")
async def customer_orders(
    request: Request,
    page: int = Query(1, ge=1),
    db: AsyncSession = Depends(get_db),
):
    """Customer order history page."""
    customer_id = get_current_customer(request)
    if not customer_id:
        return RedirectResponse(url="/account/login", status_code=303)

    # Count total orders
    count_stmt = select(func.count(Order.id)).where(Order.customer_id == customer_id)
    total_result = await db.execute(count_stmt)
    total = total_result.scalar() or 0

    per_page = 10
    total_pages = max(1, math.ceil(total / per_page))
    page = min(page, total_pages)

    # Fetch orders
    stmt = (
        select(Order)
        .where(Order.customer_id == customer_id)
        .options(
            selectinload(Order.items).joinedload(OrderItem.variant).joinedload(ProductVariant.product).selectinload(Product.images),
        )
        .order_by(Order.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    result = await db.execute(stmt)
    orders = result.unique().scalars().all()

    cart_count = CartService.get_cart_count(request)

    return templates.TemplateResponse(
        "storefront/order_history.html",
        {
            "request": request,
            "orders": orders,
            "page": page,
            "total_pages": total_pages,
            "total_orders": total,
            "cart_count": cart_count,
        },
    )


# ═══════════════════════════════════════════════════════════════════════════
# CHECKOUT (Multi-Step)
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/checkout")
async def checkout_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """3-step checkout page: Address → Shipping → Payment."""
    cart_items = CartService.get_cart(request)
    if not cart_items:
        return RedirectResponse(url="/cart", status_code=303)

    # Enforce Guest Checkout Settings
    from app.modules.settings.models import CheckoutConfig
    stmt_cc = select(CheckoutConfig).limit(1)
    res_cc = await db.execute(stmt_cc)
    checkout_config = res_cc.scalar_one_or_none()
    
    if checkout_config and not checkout_config.allow_guest_checkout:
        if not get_current_customer(request):
            return RedirectResponse(url="/account/login?next=/checkout", status_code=303)

    # Enrich cart items
    enriched = []
    subtotal = 0.0
    for item in cart_items:
        stmt = (
            select(ProductVariant)
            .where(ProductVariant.id == item["variant_id"])
            .options(joinedload(ProductVariant.product).selectinload(Product.images))
        )
        result = await db.execute(stmt)
        variant = result.unique().scalar_one_or_none()
        if not variant:
            continue
        line_total = variant.price * item["quantity"]
        subtotal += line_total
        enriched.append({
            "variant_id": variant.id,
            "product_name": variant.product.name if variant.product else "Unknown",
            "sku": variant.sku,
            "price": variant.price,
            "quantity": item["quantity"],
            "line_total": line_total,
            "image": (
                variant.product.images[0].image_url
                if variant.product and variant.product.images
                else "/static/placeholder.png"
            ),
        })

    # Totals
    from app.modules.settings.service import ConfigurationService
    settings = await ConfigurationService.get_settings(db)
    shipping_cost = await ConfigurationService.calculate_shipping(db, subtotal)
    taxable = subtotal + shipping_cost
    tax_res = ConfigurationService.calculate_tax(taxable, settings)

    discount = request.session.get("discount", 0.0)
    discount_code = request.session.get("discount_code", "")

    if settings.tax_inclusive:
        total = taxable
    else:
        total = taxable + tax_res["tax_amount"]
    total = max(0, total - discount)

    # Customer info (pre-fill if logged in)
    customer_id = get_current_customer(request)
    customer = None
    if customer_id:
        res = await db.execute(select(Customer).where(Customer.id == customer_id))
        customer = res.scalar_one_or_none()

    cart_count = CartService.get_cart_count(request)

    return templates.TemplateResponse(
        "storefront/checkout.html",
        {
            "request": request,
            "items": enriched,
            "subtotal": round(subtotal, 2),
            "shipping": round(shipping_cost, 2),
            "tax": round(tax_res["tax_amount"], 2),
            "discount": round(discount, 2),
            "discount_code": discount_code,
            "total": round(total, 2),
            "customer": customer,
            "cart_count": cart_count,
        },
    )


class CheckoutSubmit(BaseModel):
    """Checkout form submission data."""
    customer_name: str
    customer_email: str
    customer_mobile: str = ""
    address_lines: str
    city: str = ""
    payment_method: str = "cod"
    shipping_method: str = ""
    is_gift: bool = False
    gift_message: str = ""
    hide_prices: bool = False


@router.post("/checkout/place-order")
async def place_order(
    request: Request,
    data: CheckoutSubmit,
    db: AsyncSession = Depends(get_db),
):
    """Process checkout and create order."""
    cart_items = CartService.get_cart(request)
    if not cart_items:
        return JSONResponse({"error": "السلة فارغة"}, status_code=400)

    # Enforce Guest Checkout Settings
    from app.modules.settings.models import CheckoutConfig
    stmt_cc = select(CheckoutConfig).limit(1)
    res_cc = await db.execute(stmt_cc)
    checkout_config = res_cc.scalar_one_or_none()
    
    if checkout_config and not checkout_config.allow_guest_checkout:
        if not get_current_customer(request):
            return JSONResponse({"error": "يجب تسجيل الدخول لإتمام الطلب."}, status_code=401)

    # 1. Get or create customer
    customer_id = get_current_customer(request)
    customer = None
    if customer_id:
        res = await db.execute(select(Customer).where(Customer.id == customer_id))
        customer = res.scalar_one_or_none()

    if not customer:
        # Check if email exists
        res = await db.execute(select(Customer).where(Customer.email == data.customer_email))
        customer = res.scalar_one_or_none()
        if not customer:
            customer = Customer(
                name=data.customer_name,
                email=data.customer_email,
                mobile=data.customer_mobile,
            )
            db.add(customer)
            await db.commit()
            await db.refresh(customer)

    # 2. Calculate totals
    from app.modules.settings.service import ConfigurationService
    subtotal = 0.0
    order_items_data = []

    for item in cart_items:
        stmt = select(ProductVariant).where(ProductVariant.id == item["variant_id"])
        res = await db.execute(stmt)
        variant = res.scalar_one_or_none()
        if not variant:
            continue

        # Check stock accurately
        from app.modules.inventory.service import get_variant_total_stock
        actual_stock = await get_variant_total_stock(db, variant.id)
        if actual_stock < item["quantity"]:
            return JSONResponse(
                {"error": f"الكمية غير متوفرة للمنتج (SKU: {variant.sku})"},
                status_code=400,
            )

        line_total = variant.price * item["quantity"]
        subtotal += line_total
        order_items_data.append({
            "variant": variant,
            "quantity": item["quantity"],
            "unit_price": variant.price,
        })

    settings = await ConfigurationService.get_settings(db)
    
    # 2.5 Resolve Shipping Cost based on selected method
    from app.modules.logistics.services import LogisticsService
    total_weight = 1.0 # default weight
    available_options = await LogisticsService.get_available_shipping_options(
        db, city=data.city, weight=total_weight, subtotal=subtotal
    )
    
    shipping_cost = 0.0
    selected_option = next((opt for opt in available_options if str(opt["company_id"]) == data.shipping_method), None)
    
    if selected_option:
        shipping_cost = selected_option["cost"]
    else:
        # Fallback if no matching method was found
        shipping_cost = await ConfigurationService.calculate_shipping(db, subtotal)

    taxable = subtotal + shipping_cost
    
    # 2.6 Gift Service Fee
    from app.modules.settings.models import GiftingConfig
    stmt_gift = select(GiftingConfig).limit(1)
    res_gift = await db.execute(stmt_gift)
    gifting_config = res_gift.scalar_one_or_none()
    
    gift_fee = 0.0
    if gifting_config and gifting_config.is_enabled and data.is_gift:
        gift_fee = gifting_config.service_fee
        taxable += gift_fee

    tax_res = ConfigurationService.calculate_tax(taxable, settings)

    # Apply discount from session
    discount = request.session.get("discount", 0.0)
    discount_code = request.session.get("discount_code", "")

    if settings.tax_inclusive:
        total = taxable
    else:
        total = taxable + tax_res["tax_amount"]
    total = max(0, total - discount)

    # 3. Create Order
    from app.modules.sales.models import OrderStatus
    new_order = Order(
        customer_id=customer.id,
        status=OrderStatus.NEW,
        payment_status="pending" if data.payment_method != "cod" else "cod_pending",
        payment_method=data.payment_method,
        shipping_cost=round(shipping_cost, 2),
        tax_amount=round(tax_res["tax_amount"], 2),
        total_amount=round(total, 2),
        discount_detail={"code": discount_code, "amount": discount} if discount > 0 else {},
        meta_data={
            "is_gift": data.is_gift,
            "gift_message": data.gift_message[:200] if data.gift_message else "",
            "hide_prices": data.hide_prices,
            "service_fee": gift_fee
        } if data.is_gift else {}
    )
    db.add(new_order)
    await db.commit()
    await db.refresh(new_order)

    # 4. Create Order Items + Deduct stock
    for item_data in order_items_data:
        variant = item_data["variant"]
        db.add(OrderItem(
            order_id=new_order.id,
            variant_id=variant.id,
            quantity=item_data["quantity"],
            unit_price=item_data["unit_price"],
        ))
        # Deduct stock accurately from warehouses
        from app.modules.inventory.service import get_withdrawal_plan, create_stock_movement
        from app.modules.inventory.models import StockMovementReason
        
        withdrawal_plan = await get_withdrawal_plan(db, variant.id, item_data["quantity"])
        if isinstance(withdrawal_plan, list) and withdrawal_plan and "error" not in withdrawal_plan[0]:
            for step in withdrawal_plan:
                await create_stock_movement(
                    db,
                    variant_id=variant.id,
                    warehouse_id=step["warehouse_id"],
                    qty_change=-step["take_qty"],
                    reason=StockMovementReason.NEW_ORDER,
                    related_id=new_order.id
                )
        else:
            # Fallback if plan fails (should not happen due to earlier check)
            # Log warning and attempt basic deduction for consistency
            from app.core.logger import get_logger
            get_logger().error(f"Stock withdrawal plan failed for variant {variant.id} during order {new_order.id}")
            # Note: create_stock_movement commits, so we don't manually decrement here

    # 5. Shipping Address
    if data.address_lines:
        db.add(ShippingAddress(
            order_id=new_order.id,
            address_lines=f"{data.address_lines}\n{data.city}".strip(),
        ))

    # 6. Status History
    from datetime import datetime
    db.add(OrderStatusHistory(
        order_id=new_order.id,
        old_status=None,
        new_status="new",
        changed_by="Customer",
        created_at=datetime.utcnow().isoformat(),
    ))

    # 7. Update customer stats
    customer.total_orders = (customer.total_orders or 0) + 1

    await db.commit()

    # 8. Clear cart and discount session
    CartService.clear_cart(request)
    request.session.pop("discount", None)
    request.session.pop("discount_code", None)

    return {"success": True, "order_id": new_order.id}


# ═══════════════════════════════════════════════════════════════════════════
# CUSTOMER DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/account/dashboard")
async def customer_dashboard(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Customer dashboard with KPIs, recent orders."""
    customer_id = get_current_customer(request)
    if not customer_id:
        return RedirectResponse(url="/account/login", status_code=303)

    result = await db.execute(select(Customer).where(Customer.id == customer_id))
    customer = result.scalar_one_or_none()
    if not customer:
        request.session.pop("customer_id", None)
        return RedirectResponse(url="/account/login", status_code=303)

    # Order counts
    from sqlalchemy import case
    total_q = await db.execute(
        select(func.count(Order.id)).where(Order.customer_id == customer_id)
    )
    total_orders = total_q.scalar() or 0

    pending_q = await db.execute(
        select(func.count(Order.id)).where(
            Order.customer_id == customer_id,
            Order.status.in_(["new", "pending_payment", "processing", "ready"])
        )
    )
    pending_orders = pending_q.scalar() or 0

    completed_q = await db.execute(
        select(func.count(Order.id)).where(
            Order.customer_id == customer_id, Order.status == "completed"
        )
    )
    completed_orders = completed_q.scalar() or 0

    # Wishlist count
    from app.modules.customers.models import WishlistItem
    wishlist_q = await db.execute(
        select(func.count(WishlistItem.id)).where(WishlistItem.customer_id == customer_id)
    )
    wishlist_count = wishlist_q.scalar() or 0

    # Recent 3 orders
    recent_stmt = (
        select(Order)
        .where(Order.customer_id == customer_id)
        .options(
            selectinload(Order.items).joinedload(OrderItem.variant)
            .joinedload(ProductVariant.product).selectinload(Product.images),
        )
        .order_by(Order.created_at.desc())
        .limit(3)
    )
    recent_result = await db.execute(recent_stmt)
    recent_orders = recent_result.unique().scalars().all()

    cart_count = CartService.get_cart_count(request)

    return templates.TemplateResponse(
        "storefront/dashboard.html",
        {
            "request": request,
            "customer": customer,
            "total_orders": total_orders,
            "pending_orders": pending_orders,
            "completed_orders": completed_orders,
            "wishlist_count": wishlist_count,
            "recent_orders": recent_orders,
            "cart_count": cart_count,
        },
    )


# ═══════════════════════════════════════════════════════════════════════════
# PASSWORD RESET
# ═══════════════════════════════════════════════════════════════════════════

import secrets
from datetime import datetime, timedelta
from app.modules.customers.models import PasswordResetToken

@router.get("/account/forgot-password")
async def forgot_password_page(request: Request):
    cart_count = CartService.get_cart_count(request)
    return templates.TemplateResponse(
        "storefront/forgot_password.html",
        {"request": request, "cart_count": cart_count, "error": None, "success": None},
    )

@router.post("/account/forgot-password")
async def forgot_password_submit(
    request: Request,
    email: str = Form(...),
    db: AsyncSession = Depends(get_db),
):
    cart_count = CartService.get_cart_count(request)
    result = await db.execute(select(Customer).where(Customer.email == email))
    customer = result.scalar_one_or_none()

    if not customer:
        return templates.TemplateResponse(
            "storefront/forgot_password.html",
            {"request": request, "cart_count": cart_count,
             "error": "لا يوجد حساب مرتبط بهذا البريد الإلكتروني", "success": None},
        )

    # Create token
    token = secrets.token_urlsafe(32)
    reset_token = PasswordResetToken(
        customer_id=customer.id,
        token=token,
        expires_at=datetime.utcnow() + timedelta(hours=1),
    )
    db.add(reset_token)
    await db.commit()

    reset_link = f"/account/reset-password/{token}"

    return templates.TemplateResponse(
        "storefront/forgot_password.html",
        {"request": request, "cart_count": cart_count, "error": None,
         "success": True, "reset_link": reset_link},
    )

@router.get("/account/reset-password/{token}")
async def reset_password_page(
    request: Request, token: str, db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(PasswordResetToken).where(
            PasswordResetToken.token == token,
            PasswordResetToken.used == False,
            PasswordResetToken.expires_at > datetime.utcnow(),
        )
    )
    reset_token = result.scalar_one_or_none()
    if not reset_token:
        cart_count = CartService.get_cart_count(request)
        return templates.TemplateResponse(
            "storefront/forgot_password.html",
            {"request": request, "cart_count": cart_count,
             "error": "رابط إعادة التعيين غير صالح أو منتهي الصلاحية", "success": None},
        )

    cart_count = CartService.get_cart_count(request)
    return templates.TemplateResponse(
        "storefront/reset_password.html",
        {"request": request, "cart_count": cart_count, "token": token, "error": None},
    )

@router.post("/account/reset-password/{token}")
async def reset_password_submit(
    request: Request,
    token: str,
    password: str = Form(...),
    confirm_password: str = Form(...),
    db: AsyncSession = Depends(get_db),
):
    cart_count = CartService.get_cart_count(request)

    if password != confirm_password:
        return templates.TemplateResponse(
            "storefront/reset_password.html",
            {"request": request, "cart_count": cart_count, "token": token,
             "error": "كلمة المرور غير متطابقة"},
        )

    if len(password) < 8:
        return templates.TemplateResponse(
            "storefront/reset_password.html",
            {"request": request, "cart_count": cart_count, "token": token,
             "error": "كلمة المرور يجب أن تكون 8 أحرف على الأقل"},
        )

    result = await db.execute(
        select(PasswordResetToken).where(
            PasswordResetToken.token == token,
            PasswordResetToken.used == False,
            PasswordResetToken.expires_at > datetime.utcnow(),
        )
    )
    reset_token = result.scalar_one_or_none()
    if not reset_token:
        return templates.TemplateResponse(
            "storefront/forgot_password.html",
            {"request": request, "cart_count": cart_count,
             "error": "رابط إعادة التعيين غير صالح أو منتهي الصلاحية", "success": None},
        )

    # Update password
    cust_result = await db.execute(select(Customer).where(Customer.id == reset_token.customer_id))
    customer = cust_result.scalar_one_or_none()
    if customer:
        customer.password_hash = get_password_hash(password)
        reset_token.used = True
        await db.commit()

    return RedirectResponse(url="/account/login?reset=success", status_code=303)


# ═══════════════════════════════════════════════════════════════════════════
# ORDER DETAIL (customer-facing)
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/account/orders/{order_id}")
async def customer_order_detail(
    request: Request,
    order_id: int,
    db: AsyncSession = Depends(get_db),
):
    customer_id = get_current_customer(request)
    if not customer_id:
        return RedirectResponse(url="/account/login", status_code=303)

    stmt = (
        select(Order)
        .where(Order.id == order_id, Order.customer_id == customer_id)
        .options(
            selectinload(Order.items).joinedload(OrderItem.variant)
            .joinedload(ProductVariant.product).selectinload(Product.images),
            selectinload(Order.shipping_address),
            selectinload(Order.history),
        )
    )
    result = await db.execute(stmt)
    order = result.unique().scalar_one_or_none()

    if not order:
        raise HTTPException(status_code=404, detail="الطلب غير موجود")

    status_labels = {
        "new": {"label": "طلب جديد", "icon": "fa-file-alt", "color": "#3b82f6"},
        "pending_payment": {"label": "بانتظار الدفع", "icon": "fa-clock", "color": "#f59e0b"},
        "processing": {"label": "قيد المعالجة", "icon": "fa-cog", "color": "#8b5cf6"},
        "ready": {"label": "جاهز للشحن", "icon": "fa-box", "color": "#06b6d4"},
        "shipping": {"label": "جارٍ الشحن", "icon": "fa-truck", "color": "#3b82f6"},
        "completed": {"label": "مكتمل", "icon": "fa-check-circle", "color": "#22c55e"},
        "cancelled": {"label": "ملغي", "icon": "fa-times-circle", "color": "#ef4444"},
        "returned": {"label": "مرتجع", "icon": "fa-undo", "color": "#f97316"},
    }

    cart_count = CartService.get_cart_count(request)

    return templates.TemplateResponse(
        "storefront/order_detail.html",
        {
            "request": request,
            "order": order,
            "status_labels": status_labels,
            "cart_count": cart_count,
        },
    )


# ═══════════════════════════════════════════════════════════════════════════
# WISHLIST
# ═══════════════════════════════════════════════════════════════════════════

from app.modules.customers.models import WishlistItem

@router.get("/account/wishlist")
async def wishlist_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    customer_id = get_current_customer(request)
    if not customer_id:
        return RedirectResponse(url="/account/login", status_code=303)

    stmt = (
        select(WishlistItem)
        .where(WishlistItem.customer_id == customer_id)
        .order_by(WishlistItem.created_at.desc())
    )
    result = await db.execute(stmt)
    wishlist_items = result.scalars().all()

    # Fetch products
    products = []
    for item in wishlist_items:
        prod_result = await db.execute(
            select(Product)
            .where(Product.id == item.product_id)
            .options(selectinload(Product.images), selectinload(Product.variants))
        )
        product = prod_result.scalar_one_or_none()
        if product:
            products.append(product)

    cart_count = CartService.get_cart_count(request)

    return templates.TemplateResponse(
        "storefront/wishlist.html",
        {"request": request, "products": products, "cart_count": cart_count},
    )

@router.post("/api/wishlist/{product_id}")
async def toggle_wishlist(
    request: Request, product_id: int, db: AsyncSession = Depends(get_db),
):
    customer_id = get_current_customer(request)
    if not customer_id:
        return JSONResponse({"error": "يجب تسجيل الدخول أولاً", "login_required": True}, status_code=401)

    existing = await db.execute(
        select(WishlistItem).where(
            WishlistItem.customer_id == customer_id,
            WishlistItem.product_id == product_id,
        )
    )
    item = existing.scalar_one_or_none()

    if item:
        await db.delete(item)
        await db.commit()
        return {"success": True, "action": "removed"}
    else:
        new_item = WishlistItem(customer_id=customer_id, product_id=product_id)
        db.add(new_item)
        await db.commit()
        return {"success": True, "action": "added"}

@router.delete("/api/wishlist/{product_id}")
async def remove_wishlist(
    request: Request, product_id: int, db: AsyncSession = Depends(get_db),
):
    customer_id = get_current_customer(request)
    if not customer_id:
        return JSONResponse({"error": "يجب تسجيل الدخول أولاً"}, status_code=401)

    result = await db.execute(
        select(WishlistItem).where(
            WishlistItem.customer_id == customer_id,
            WishlistItem.product_id == product_id,
        )
    )
    item = result.scalar_one_or_none()
    if item:
        await db.delete(item)
        await db.commit()
    return {"success": True}

@router.get("/api/wishlist")
async def get_wishlist_ids(request: Request, db: AsyncSession = Depends(get_db)):
    customer_id = get_current_customer(request)
    if not customer_id:
        return {"ids": []}
    result = await db.execute(
        select(WishlistItem.product_id).where(WishlistItem.customer_id == customer_id)
    )
    ids = [row[0] for row in result.all()]
    return {"ids": ids}


# ═══════════════════════════════════════════════════════════════════════════
# CUSTOMER ADDRESSES
# ═══════════════════════════════════════════════════════════════════════════

from app.modules.customers.models import CustomerAddress

@router.get("/account/addresses")
async def addresses_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    customer_id = get_current_customer(request)
    if not customer_id:
        return RedirectResponse(url="/account/login", status_code=303)

    result = await db.execute(
        select(CustomerAddress)
        .where(CustomerAddress.customer_id == customer_id)
        .order_by(CustomerAddress.is_default.desc(), CustomerAddress.created_at.desc())
    )
    addresses = result.scalars().all()
    cart_count = CartService.get_cart_count(request)

    return templates.TemplateResponse(
        "storefront/addresses.html",
        {"request": request, "addresses": addresses, "cart_count": cart_count},
    )

@router.post("/account/addresses")
async def add_address(request: Request, db: AsyncSession = Depends(get_db)):
    customer_id = get_current_customer(request)
    if not customer_id:
        return JSONResponse({"error": "غير مسجل"}, status_code=401)

    data = await request.json()
    # If setting as default, unset all others
    if data.get("is_default"):
        await db.execute(
            select(CustomerAddress).where(CustomerAddress.customer_id == customer_id)
        )
        # Manual update
        from sqlalchemy import update
        await db.execute(
            update(CustomerAddress)
            .where(CustomerAddress.customer_id == customer_id)
            .values(is_default=False)
        )

    addr = CustomerAddress(
        customer_id=customer_id,
        label=data.get("label", "المنزل"),
        full_name=data.get("full_name", ""),
        phone=data.get("phone", ""),
        address_line1=data.get("address_line1", ""),
        address_line2=data.get("address_line2", ""),
        city=data.get("city", ""),
        region=data.get("region", ""),
        postal_code=data.get("postal_code", ""),
        is_default=data.get("is_default", False),
    )
    db.add(addr)
    await db.commit()
    return {"success": True, "id": addr.id}

@router.put("/account/addresses/{addr_id}")
async def update_address(
    request: Request, addr_id: int, db: AsyncSession = Depends(get_db),
):
    customer_id = get_current_customer(request)
    if not customer_id:
        return JSONResponse({"error": "غير مسجل"}, status_code=401)

    result = await db.execute(
        select(CustomerAddress).where(
            CustomerAddress.id == addr_id, CustomerAddress.customer_id == customer_id
        )
    )
    addr = result.scalar_one_or_none()
    if not addr:
        return JSONResponse({"error": "العنوان غير موجود"}, status_code=404)

    data = await request.json()
    for key in ["label", "full_name", "phone", "address_line1", "address_line2",
                 "city", "region", "postal_code", "is_default"]:
        if key in data:
            setattr(addr, key, data[key])

    if data.get("is_default"):
        from sqlalchemy import update
        await db.execute(
            update(CustomerAddress)
            .where(CustomerAddress.customer_id == customer_id, CustomerAddress.id != addr_id)
            .values(is_default=False)
        )

    await db.commit()
    return {"success": True}

@router.delete("/account/addresses/{addr_id}")
async def delete_address(
    request: Request, addr_id: int, db: AsyncSession = Depends(get_db),
):
    customer_id = get_current_customer(request)
    if not customer_id:
        return JSONResponse({"error": "غير مسجل"}, status_code=401)

    result = await db.execute(
        select(CustomerAddress).where(
            CustomerAddress.id == addr_id, CustomerAddress.customer_id == customer_id
        )
    )
    addr = result.scalar_one_or_none()
    if addr:
        await db.delete(addr)
        await db.commit()
    return {"success": True}

@router.get("/api/addresses")
async def get_addresses_api(request: Request, db: AsyncSession = Depends(get_db)):
    customer_id = get_current_customer(request)
    if not customer_id:
        return {"addresses": []}
    result = await db.execute(
        select(CustomerAddress)
        .where(CustomerAddress.customer_id == customer_id)
        .order_by(CustomerAddress.is_default.desc())
    )
    addrs = result.scalars().all()
    return {"addresses": [
        {"id": a.id, "label": a.label, "full_name": a.full_name, "phone": a.phone,
         "address_line1": a.address_line1, "address_line2": a.address_line2 or "",
         "city": a.city or "", "region": a.region or "", "postal_code": a.postal_code or "",
         "is_default": a.is_default}
        for a in addrs
    ]}


# ═══════════════════════════════════════════════════════════════════════════
# ABOUT & CONTACT PAGES
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/pages/about")
async def about_page(request: Request):
    cart_count = CartService.get_cart_count(request)
    return templates.TemplateResponse(
        "storefront/about.html",
        {"request": request, "cart_count": cart_count},
    )

@router.get("/pages/contact")
async def contact_page(request: Request):
    cart_count = CartService.get_cart_count(request)
    return templates.TemplateResponse(
        "storefront/contact.html",
        {"request": request, "cart_count": cart_count, "success": None, "error": None},
    )

@router.post("/pages/contact")
async def contact_submit(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(""),
    subject: str = Form(""),
    message: str = Form(...),
    db: AsyncSession = Depends(get_db),
):
    from datetime import datetime
    from app.modules.logistics.business_days import is_within_business_hours
    from app.modules.settings.models import BusinessHours

    cart_count = CartService.get_cart_count(request)
    success_msg = "تم إرسال رسالتك بنجاح ✅ سنتواصل معك قريباً"

    # Check if currently outside business hours
    try:
        now = datetime.now()
        py_weekday = now.weekday()
        model_day = (py_weekday + 1) % 7

        stmt = select(BusinessHours).where(BusinessHours.day_of_week == model_day)
        result = await db.execute(stmt)
        today_hours = result.scalar_one_or_none()

        current_time_str = now.strftime("%H:%M")
        if not is_within_business_hours(current_time_str, today_hours):
            hours_info = ""
            if today_hours and not today_hours.is_closed:
                hours_info = f"{today_hours.open_time} — {today_hours.close_time}"
            else:
                # Find next open day
                for offset in range(1, 8):
                    next_day = (model_day + offset) % 7
                    stmt2 = select(BusinessHours).where(BusinessHours.day_of_week == next_day)
                    r2 = await db.execute(stmt2)
                    next_bh = r2.scalar_one_or_none()
                    if next_bh and not next_bh.is_closed:
                        DAY_NAMES = ['الأحد', 'الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت']
                        hours_info = f"{DAY_NAMES[next_day]}: {next_bh.open_time} — {next_bh.close_time}"
                        break

            if hours_info:
                success_msg += f"\n\n⏰ فريقنا حالياً غير متاح. سنرد عليك خلال أوقات العمل: {hours_info}"
            else:
                success_msg += "\n\n⏰ فريقنا حالياً غير متاح. سنرد عليك في أقرب وقت ممكن."
    except Exception:
        pass  # Don't block the contact form on errors

    return templates.TemplateResponse(
        "storefront/contact.html",
        {"request": request, "cart_count": cart_count,
         "success": success_msg, "error": None},
    )
