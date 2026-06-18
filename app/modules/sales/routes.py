
from fastapi import APIRouter, Depends, Request, Response, HTTPException
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.core.database import get_db
from app.core.logger import get_logger
from app.core.schemas import OrderCreate, OrderResponse
from app.dependencies import get_current_user, get_optional_current_user
from app.modules.sales.models import Order, OrderItem, OrderStatus, OrderStatusHistory
from app.modules.customers.models import Customer
from app.modules.catalog.models import ProductVariant, Product
from app.modules.inventory.models import Warehouse, InventoryItem, StockMovement, StockMovementReason
from app.modules.auth.models import User
from app.modules.settings.service import ConfigurationService
from app.modules.sales.payment_service import PaymentService

from pydantic import BaseModel, HttpUrl
from typing import List, Optional
import datetime
from app.modules.settings.notification_service import NotificationService, NotificationEventType
from fastapi import BackgroundTasks

router = APIRouter(tags=["Sales"])
templates = Jinja2Templates(directory="templates")

@router.get("/pos")
async def pos_page(request: Request):
    return templates.TemplateResponse("sales/pos.html", {"request": request})

@router.get("/api/pos/products")
async def get_pos_products(
    search: str = "", 
    category_id: str = "all", 
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from sqlalchemy.orm import joinedload, selectinload
    from app.modules.catalog.models import ProductImage
    
    stmt = (
        select(ProductVariant)
        .join(Product)
        .options(
            joinedload(ProductVariant.product)
            .selectinload(Product.images)
        )
    )
    
    if search:
        stmt = stmt.where(
            Product.name.ilike(f"%{search}%") | 
            ProductVariant.sku.ilike(f"%{search}%")
        )
    
    if category_id != "all":
        try:
             cid = int(category_id)
             stmt = stmt.where(Product.category_id == cid)
        except Exception as e:
             get_logger().warning(f"Invalid category_id: {category_id}", extra={"error": str(e)})
        
    result = await db.execute(stmt)
    variants = result.unique().scalars().all()
    
    return [
        {
            "id": v.id,
            "name": v.product.name if v.product else "Unknown",
            "price": v.price,
            "image": (
                v.product.images[0].image_url 
                if v.product and v.product.images 
                else "/static/placeholder.png"
            )
        }
        for v in variants
    ]

# --- Calculation Schema ---
class CartItem(BaseModel):
    variant_id: str  # UUID string
    quantity: int

class CalculationRequest(BaseModel):
    items: List[CartItem]
    city: str = ""

@router.post("/api/orders/calculate")
async def calculate_order(
    req: CalculationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    subtotal = 0.0
    total_weight = 0.0
    
    # 1. Calculate Items Total & Weight
    for item in req.items:
        from sqlalchemy.orm import joinedload
        
        stmt = (
            select(ProductVariant)
            .join(Product)
            .where(ProductVariant.id == item.variant_id)
            .options(joinedload(ProductVariant.product))
        )
        res = await db.execute(stmt)
        variant = res.unique().scalar_one_or_none()
        if not variant: 
            continue
        
        subtotal += variant.price * item.quantity
        if variant.product and variant.product.weight:
            total_weight += variant.product.weight * item.quantity
            
    # 2. Shipping & Tax
    settings = await ConfigurationService.get_settings(db)
    shipping_cost = await ConfigurationService.calculate_shipping(db, subtotal, total_weight)
    
    taxable_base = subtotal + shipping_cost
    tax_res = ConfigurationService.calculate_tax(taxable_base, settings)
    
    total = taxable_base
    if not settings.tax_inclusive:
        total += tax_res['tax_amount']
        
    return {
        "subtotal": subtotal,
        "shipping": shipping_cost,
        "tax": tax_res['tax_amount'],
        "total": total,
        "weight": total_weight
    }

@router.get("/api/checkout/validate")
async def validate_checkout(
    request: Request,
    cart_id: str = None,
    customer_id: int = None,
    payment_method: str = None,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
):
    from app.modules.settings.models import CheckoutConfig
    
    stmt = select(CheckoutConfig).limit(1)
    res = await db.execute(stmt)
    config = res.scalar_one_or_none()
    
    if not config:
        return {"valid": True, "errors": [], "hidden_methods": [], "restricted_shipping": []}
        
    errors = []
    
    # Check for either admin user or customer session
    session_customer_id = request.session.get("customer_id")
    if not config.allow_guest_checkout and not current_user and not session_customer_id:
        errors.append("يجب تسجيل الدخول لإتمام الطلب.")
        
    if payment_method and config.enabled_payment_methods:
        if payment_method not in config.enabled_payment_methods:
            errors.append(f"طريقة الدفع غير مفعلة حالياً.")
        
    # Also fetch active payment providers based on constraints if needed, but for now we just return standard config
    # The prompt mainly asks to check the CheckoutConfig
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "hidden_methods": [m for m in ["online", "cod", "bank_transfer", "moyasar", "stripe", "apple_pay"] if m not in config.enabled_payment_methods],
        "restricted_shipping": []
    }

from app.core.rate_limit import limiter

@router.post("/api/orders", response_model=OrderResponse)
@limiter.limit("10/minute")
async def create_order(
    request: Request,
    order: OrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user)
):
    import datetime
    from app.modules.sales.models import IdempotencyKey, OrderItem
    from app.modules.customers.models import Customer
    
    # Extract optional idempotency key from headers
    idempotency_key_val = request.headers.get("Idempotency-Key")

    if idempotency_key_val:
        # Check for existing request with pessimistic row-locking to block duplicate simultaneous fires
        stmt_ik = select(IdempotencyKey).where(IdempotencyKey.id == idempotency_key_val).with_for_update()
        res_ik = await db.execute(stmt_ik)
        existing_ik = res_ik.scalar_one_or_none()
        
        if existing_ik:
            if existing_ik.locked_at:
                # A concurrent request matching this key is currently executing
                raise HTTPException(status_code=409, detail="Request is already being processed.")
            if existing_ik.response_code == 200 and existing_ik.response_body:
                # The request finished completely before, return the cached result
                cached_response = existing_ik.response_body
                await db.rollback() # Release the row lock we just acquired
                return OrderResponse(**cached_response)
            # Edge case processing failed before (e.g 500), allow retry logic by proceeding
        else:
            # First time seeing this key, insert lock
            new_ik = IdempotencyKey(
                id=idempotency_key_val, 
                request_path="/api/orders", 
                locked_at=datetime.datetime.now().isoformat()
            )
            db.add(new_ik)
            await db.flush()
    
    # Includes Checkout Logic (Tax, Shipping etc) migrated from old main.py
    
    # 0. Load Checkout Config & Validate
    from app.modules.settings.models import CheckoutConfig
    stmt_cc = select(CheckoutConfig).limit(1)
    res_cc = await db.execute(stmt_cc)
    checkout_config = res_cc.scalar_one_or_none()
    
    if checkout_config:
        if not checkout_config.allow_guest_checkout and not current_user:
            raise HTTPException(status_code=401, detail="Guest checkout is disabled. Please log in.")
            
        payment_method_str = str(order.payment_method) if order.payment_method else "multi"
        if payment_method_str != "multi" and checkout_config.enabled_payment_methods:
            if payment_method_str not in checkout_config.enabled_payment_methods:
                raise HTTPException(status_code=400, detail=f"Payment method '{payment_method_str}' is not supported.")
            
        # Address validation handled implicitly by the checkout UI forms, but we enforce presence if not guest.
    
    # 1. Customer
    customer = None
    if order.customer_id:
        result = await db.execute(select(Customer).where(Customer.id == order.customer_id))
        customer = result.scalar_one_or_none()
    
    try:
        if not customer:
            from app.modules.customers.models import CustomerType, Customer
            import time
            name = order.guest_name or "Guest"
            email = order.guest_email or f"guest_{int(time.time())}@store.com"
            mobile = order.guest_phone or ""
            customer = Customer(name=name, email=email, mobile=mobile, customer_type=CustomerType.INDIVIDUAL)
            db.add(customer)
            await db.flush() # Flush to get customer.id
        
        # Save address if provided
        if order.address_data:
            from app.modules.customers.models import CustomerAddress
            addr = CustomerAddress(
                customer_id=customer.id,
                label="Order Address",
                full_name=order.address_data.get("full_name", customer.name),
                phone=order.address_data.get("phone", customer.mobile),
                address_line1=order.address_data.get("address_line_1") or order.address_data.get("address_line1", ""),
                city=order.address_data.get("city", ""),
                region=order.address_data.get("country", ""),
                is_default=True
            )
            db.add(addr)
        
        # 2. Setup Order
        new_order = Order(
            customer_id=customer.id,
            status=OrderStatus.NEW,
            payment_status="pending",
            payment_method=str(order.payment_method) if order.payment_method else "multi",
            payment_details=order.payment_details or {},
            total_amount=0.0,
        )
        if order.shipping_company: # or shipping_company_id
            new_order.shipping_company_id = order.shipping_company
            
        # Handle alternate recipient as JSON in metadata if needed
        if order.alternate_recipient:
            new_order.metadata = {"alternate_recipient": order.alternate_recipient}
            
        db.add(new_order)
        await db.flush() # Secure new_order.id before inserting items attached to it
            
        subtotal = 0.0
        total_weight = 0.0
        
        # 3. Items
        for item in order.items:
            stmt = select(ProductVariant, Product).join(Product).where(ProductVariant.id == item.variant_id)
            res = await db.execute(stmt)
            row = res.first()
            if not row: continue
            variant, product = row
            
            if product.weight:
                total_weight += product.weight * item.quantity
                
            # Add Item
            db.add(OrderItem(order_id=new_order.id, variant_id=variant.id, quantity=item.quantity, unit_price=variant.price))
            subtotal += variant.price * item.quantity
            
        # Validate Constraints BEFORE deducting stock
        from app.modules.settings.constraints_validator import ConstraintsValidator
        
        # Collect product IDs from order
        product_ids = [item.variant_id for item in order.items]
        
        # Validate shipping constraints if shipping company is specified
        if order.shipping_company:
            shipping_validation = await ConstraintsValidator.validate_shipping_constraints(
                db=db,
                shipping_company_id=order.shipping_company,
                cart_total=subtotal,
                product_ids=product_ids
            )
            if not shipping_validation["allowed"]:
                raise HTTPException(status_code=400, detail=shipping_validation["error_message"])
        
        
        # Validate payment constraints (only if payment_method is numeric ID)
        # For simple methods like "cod", "transfer" we skip constraint validation
        if order.payment_method and isinstance(order.payment_method, int):
            payment_validation = await ConstraintsValidator.validate_payment_constraints(
                db=db,
                payment_method_id=order.payment_method,
                cart_total=subtotal,
                product_ids=product_ids
            )
            if not payment_validation["allowed"]:
                raise HTTPException(status_code=400, detail=payment_validation["error_message"])
        
        # Now deduct stock (after validation passes)
        for item in order.items:
            stmt = select(ProductVariant, Product).join(Product).where(ProductVariant.id == item.variant_id)
            res = await db.execute(stmt)
            row = res.first()
            if not row: continue
            variant, product = row
            
            # Deduct Stock (Main Implementation)
            if order.warehouse_id:
                stmt_wh = select(Warehouse).where(Warehouse.id == order.warehouse_id)
            else:
                stmt_wh = select(Warehouse).where(Warehouse.is_active == True).order_by(Warehouse.priority_index.asc()).limit(1)
                
            res_wh = await db.execute(stmt_wh)
            wh = res_wh.scalar_one_or_none()
            
            if wh:
                inv_stmt = select(InventoryItem).where(
                    InventoryItem.variant_id == variant.id, 
                    InventoryItem.warehouse_id == wh.id
                ).with_for_update()
                inv_res = await db.execute(inv_stmt)
                inv_item = inv_res.scalar_one_or_none()
                
                # STRICT VALIDATION
                current_qty = inv_item.quantity if inv_item else 0
                if current_qty < item.quantity:
                    # Rollback handled by FastAPI dependency exception usually, but explicit here is safer if we committed earlier
                    # However, for this simplified flow, we raise error. 
                    raise ValueError(f"Insufficient stock for {product.name} ({variant.sku}). Available: {current_qty}")
    
                if inv_item: inv_item.quantity -= item.quantity
                else: db.add(InventoryItem(variant_id=variant.id, warehouse_id=wh.id, quantity=-item.quantity))
                
                db.add(StockMovement(variant_id=variant.id, warehouse_id=wh.id, qty_change=-item.quantity, reason=StockMovementReason.NEW_ORDER, related_id=new_order.id))
    
        # 4. Settings Apply
        settings = await ConfigurationService.get_settings(db)
        shipping_cost = await ConfigurationService.calculate_shipping(db, subtotal, total_weight)
        
        taxable_base = subtotal + shipping_cost
        tax_res = ConfigurationService.calculate_tax(taxable_base, settings)
        
        new_order.shipping_cost = shipping_cost
        new_order.tax_amount = tax_res['tax_amount']
        
        if settings.tax_inclusive:
            new_order.total_amount = taxable_base
        else:
            new_order.total_amount = taxable_base + tax_res['tax_amount']
            
        # Payment Logic
        payment_url = None
        # Check if method is a gateway (simplified logic for prototype)
        # We assume 'cod' and 'transfer' are manual. Everything else goes to Mock Gateway.
        is_manual_payment = order.payment_method in ["cod", "transfer", "bank_transfer"]
        
        if not is_manual_payment:
            new_order.status = OrderStatus.PENDING_PAYMENT
            new_order.payment_status = "pending"
            
            # Initiate Real Payment
            from app.modules.payments.services import MockPaymentService, MoyasarPaymentService, StripePaymentService
            from app.modules.payments.models import PaymentGateway
            
            # We need to flush first to ensure Order is persisted before passing it to payment services
            await db.flush()
            
            # Determine specific gateway instance
            stmt_gateway = select(PaymentGateway).where(PaymentGateway.slug == str(order.payment_method))
            res_gateway = await db.execute(stmt_gateway)
            gateway = res_gateway.scalar_one_or_none()
            
            if gateway and gateway.slug == "moyasar":
                 payment_res = await MoyasarPaymentService.initiate_payment(db, new_order, "moyasar")
            elif gateway and gateway.slug == "stripe":
                 payment_res = await StripePaymentService.initiate_payment(db, new_order, "stripe")
            else:
                 # Fallback 
                 payment_res = await MockPaymentService.initiate_payment(db, new_order, str(order.payment_method))
            
            if payment_res.get("status") == "initiated":
                payment_url = payment_res.get("redirect_url")
                # For Moyasar and Stripe, we return the transaction reference or client secret
                if gateway and gateway.slug == "moyasar":
                    new_order.metadata = new_order.metadata or {}
                    new_order.metadata["transaction_ref"] = payment_res.get("transaction_ref")
                    await db.flush()
                elif gateway and gateway.slug == "stripe":
                    payment_url = payment_res.get("client_secret", None)
            else:
                # Fallback for errors
                import logging
                logger = logging.getLogger("store_app")
                logger.error(f"Payment Init Failed: {payment_res}")
                
        else:
            new_order.status = OrderStatus.NEW
            new_order.payment_status = "pending" # Paid on delivery or after transfer check
        
        history_entry = OrderStatusHistory(
            order_id=new_order.id,
            old_status=None,
            new_status=new_order.status.value,
            changed_by=current_user.email if current_user else "System",
            created_at=datetime.datetime.now().isoformat()
        )
        db.add(history_entry)
        
        from app.modules.settings.models import NotificationOutbox
        # Async Outbox Notification Insert
        db.add(NotificationOutbox(
            order_id=new_order.id,
            event_type=NotificationEventType.ORDER_CREATED.value
        ))
        
        # Final Atomic Commit
        await db.commit()
        await db.refresh(new_order)
                
    except ValueError as ve:
        await db.rollback()
        # Clean up lock manually on business error to allow retry
        if idempotency_key_val:
            async with db.begin_nested() as nested: # Create independent transaction for lock cleanup
                ik_cleanup = await db.get(IdempotencyKey, idempotency_key_val)
                if ik_cleanup:
                    await db.delete(ik_cleanup)
                # Not failing if nested commit fails
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        await db.rollback()
        get_logger().error("Unhandled Exception during order creation", extra={"error": str(e)})
        # Clean up lock manually on systemic error to allow retry
        if idempotency_key_val:
            try:
                # We need a fresh session or nested to delete it because rollback invalidated scope usually
                db.add(IdempotencyKey(id=idempotency_key_val)) # Doesn't work cleanly without tracking State.
                # In async SQLAlchemy, after an unhandled exception rollback, deleting is complex. 
                # We will just depend on TTL sweepers or manual intervention for locked 500s.
                pass
            except Exception as e_ik:
                get_logger().warning("Failed manual idempotency cleanup attempt", extra={"error": str(e_ik)})
        raise HTTPException(status_code=500, detail="An error occurred while placing the order.")
        
    # 6. Notifications (Executing after successful commit)
    try:
        from app.modules.customers.models import Customer
        from app.modules.sales.models import OrderItem
        
        # Refresh order with relationships loaded to avoid "MissingGreenlet" during serialization and email sending
        stmt_refresh = select(Order).options(
            selectinload(Order.customer).selectinload(Customer.carts), 
            selectinload(Order.items).selectinload(OrderItem.variant), 
            selectinload(Order.shipping_address)
        ).where(Order.id == new_order.id)
        result_refresh = await db.execute(stmt_refresh)
        order_with_rels = result_refresh.scalar_one()
        
        # Prepare OrderResponse payload after full loading
        final_response = OrderResponse(
            id=order_with_rels.id, 
            status=order_with_rels.status, 
            total_amount=order_with_rels.total_amount,
            payment_url=payment_url,
            shipping_cost=order_with_rels.shipping_cost,
            tax_amount=order_with_rels.tax_amount
        )
        
        if idempotency_key_val:
            ik_rec = await db.get(IdempotencyKey, idempotency_key_val)
            if ik_rec:
                ik_rec.locked_at = None
                ik_rec.response_code = 200
                ik_rec.response_body = final_response.dict()
                await db.commit()
                
        # Removed synchronous wait for NotificationService 
    except Exception as e:
        get_logger().error("Failed to finalize idempotency caching", extra={"error": str(e)})
        # Build a safe fallback response if notification/caching crashes
        final_response = OrderResponse(
            id=new_order.id, 
            status=new_order.status, 
            total_amount=new_order.total_amount,
            payment_url=payment_url
        )
        
    return final_response.dict()

# --- Management Endpoints ---

@router.get("/orders/create")
async def create_order_page(request: Request):
    return templates.TemplateResponse("orders/create.html", {"request": request})

@router.get("/api/orders/products-for-order")
async def get_products_for_order(
    search: str = "",
    warehouse_id: str = "all",
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from sqlalchemy.orm import joinedload, selectinload
    
    stmt = (
        select(ProductVariant, InventoryItem.quantity)
        .join(Product)
        .outerjoin(InventoryItem, InventoryItem.variant_id == ProductVariant.id)
        .options(
            joinedload(ProductVariant.product)
            .selectinload(Product.images)
        )
    )
    
    if warehouse_id != "all":
        try:
            wid = int(warehouse_id)
            stmt = stmt.where(InventoryItem.warehouse_id == wid)
        except Exception as e:
            get_logger().warning(f"Invalid warehouse_id: {warehouse_id}", extra={"error": str(e)})
            
    if search:
        stmt = stmt.where(
            Product.name.ilike(f"%{search}%") | 
            ProductVariant.sku.ilike(f"%{search}%")
        )
        
    result = await db.execute(stmt)
    rows = result.all()
    
    variants_dict = {}
    for rb in rows:
        v, qty = rb[0], rb[1] if rb[1] else 0
        if v.id not in variants_dict:
            variants_dict[v.id] = {
                "id": v.id,
                "name": v.product.name if v.product else "Unknown",
                "sku": v.sku,
                "price": v.price,
                "stock": 0,
                "image": (
                    v.product.images[0].image_url 
                    if v.product and getattr(v.product, 'images', None)
                    else "/static/placeholder.png"
                )
            }
        variants_dict[v.id]["stock"] += qty
        
    return list(variants_dict.values())

@router.get("/orders")
async def orders_page(request: Request):
    return templates.TemplateResponse("orders/list.html", {"request": request})

@router.get("/orders/drafts")
async def drafts_page(request: Request):
    return templates.TemplateResponse("orders/drafts.html", {"request": request})

@router.get("/orders/abandoned")
async def abandoned_page(request: Request):
    return templates.TemplateResponse("orders/abandoned.html", {"request": request})

@router.get("/orders/returns")
async def returns_page(request: Request):
    return templates.TemplateResponse("orders/returns.html", {"request": request})

@router.get("/orders/{order_id}")
async def order_details_page(request: Request, order_id: int):
    return templates.TemplateResponse("orders/details.html", {"request": request, "order_id": order_id})

@router.get("/api/orders_list")
async def list_orders(
    page: int = 1,
    limit: int = 10,
    status: str = "all",
    payment_status: str = "all",
    date_from: str = None,
    date_to: str = None,
    search: str = None,
    sort: str = "newest",
    response: Response = None, # To set headers
    db: AsyncSession = Depends(get_db),
):
    # Prevent caching to ensure fresh status updates are visible
    headers = {"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"}
    offset = (page - 1) * limit
    
    # Base Query
    stmt = select(Order).join(Customer).options(selectinload(Order.customer), selectinload(Order.items))
    
    # Filters
    if status and status != "all":
        stmt = stmt.where(Order.status == status)
        
    if payment_status and payment_status != "all":
        stmt = stmt.where(Order.payment_status == payment_status)

    if date_from:
         stmt = stmt.where(Order.created_at >= date_from)
         
    if date_to:
         stmt = stmt.where(Order.created_at <= date_to)

    if search:
        # Search ID or Customer Name
        if search.isdigit():
            stmt = stmt.where(Order.id == int(search))
        else:
            stmt = stmt.where(Customer.name.ilike(f"%{search}%"))
            
    # Sorting
    if sort == "newest":
        stmt = stmt.order_by(Order.created_at.desc())
    elif sort == "oldest":
        stmt = stmt.order_by(Order.created_at.asc())
    elif sort == "total_high":
        stmt = stmt.order_by(Order.total_amount.desc())
    elif sort == "total_low":
        stmt = stmt.order_by(Order.total_amount.asc())

    # Count Query (Simplified)
    # Ideally should run a separate count query or use window functions
    # For now, we fetch all to count then slice (Not optimized for huge data, but fits prototype scope)
    # Optimization: Use `func.count` separately.
    from sqlalchemy import func
    count_stmt = select(func.count()).select_from(stmt.subquery())
    count_res = await db.execute(count_stmt)
    total_count = count_res.scalar()
    
    # Apply Pagination
    stmt = stmt.offset(offset).limit(limit)
    
    result = await db.execute(stmt)
    orders = result.scalars().all()
    
    # Return with metadata (using dict to include meta, or headers)
    if response:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        
    return {
        "data": [
            {
                "id": o.id,
                "customer": o.customer.name if o.customer else "Unknown",
                "customer_phone": o.customer.mobile if o.customer else "",
                "date": o.created_at.strftime("%Y-%m-%d %H:%M"),
                "date_human": o.created_at.strftime("%Y-%m-%d"), # Could use humanize lib
                "status": o.status.value,
                "total": o.total_amount,
                "payment_status": o.payment_status,
                "payment_method": o.payment_method,
                "items_count": len(o.items)
            }
            for o in orders
        ],
        "meta": {
            "page": page,
            "limit": limit,
            "total": total_count,
            "pages": (total_count + limit - 1) // limit
        }
    }

from sqlalchemy.orm import selectinload

@router.get("/api/orders/{order_id}/details")
async def get_order_details(order_id: int, db: AsyncSession = Depends(get_db)):
    stmt = select(Order).options(
        selectinload(Order.items).selectinload(OrderItem.variant).selectinload(ProductVariant.product),
        selectinload(Order.customer),
        selectinload(Order.history)
    ).where(Order.id == order_id)
    
    result = await db.execute(stmt)
    order = result.scalar_one_or_none()
    
    if not order: raise HTTPException(status_code=404, detail="Order not found")
    
    # Sort history by creation date descending
    sorted_history = sorted(order.history, key=lambda x: x.created_at, reverse=True)
    
    return {
        "id": order.id,
        "date": order.created_at.isoformat(),
        "status": order.status.value if hasattr(order.status, 'value') else order.status,
        "payment_status": order.payment_status,
        "payment_method": order.payment_method,
        "tracking_number": order.tracking_number,
        "tracking_url": order.tracking_url,
        "internal_notes": order.internal_notes,
        "customer": {
            "name": order.customer.name,
            "email": order.customer.email,
            "phone": order.customer.mobile
        },
        "items": [
            {
                "name": item.variant.product.name,
                "variant": item.variant.sku,
                "qty": item.quantity,
                "price": item.unit_price,
                "total": item.quantity * item.unit_price,
                "image": item.variant.product.images[0].image_url if getattr(item.variant.product, 'images', None) else ""
            }
            for item in order.items
        ],
        "history": [
            {
                "old_status": h.old_status,
                "new_status": h.new_status,
                "changed_by": h.changed_by,
                "created_at": h.created_at
            }
            for h in sorted_history
        ],
        "subtotal": sum(i.quantity * i.unit_price for i in order.items),
        "tax": order.tax_amount,
        "shipping": order.shipping_cost,
        "total": order.total_amount
    }
class StatusUpdate(BaseModel):
    status: str

@router.patch("/api/orders/{order_id}/status")
async def update_order_status(
    order_id: int, 
    update: StatusUpdate, 
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    # Fetch order with items
    stmt = select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
    result = await db.execute(stmt)
    order = result.scalar_one_or_none()
    if not order: raise HTTPException(404)
    
    old_status = order.status.value if hasattr(order.status, 'value') else order.status
    order.status = update.status
    
    # Handle stock return for cancelled orders
    if update.status == "cancelled":
        from app.modules.settings.models import ProductSettings
        
        # Check if return_cancelled_quantity is enabled
        product_settings_stmt = select(ProductSettings).limit(1)
        ps_result = await db.execute(product_settings_stmt)
        product_settings = ps_result.scalar_one_or_none()
        
        if product_settings and product_settings.return_cancelled_quantity:
            # Return stock to inventory
            for item in order.items:
                stmt_wh = select(Warehouse).where(Warehouse.is_active == True).order_by(Warehouse.priority_index.asc()).limit(1)
                res_wh = await db.execute(stmt_wh)
                wh = res_wh.scalar_one_or_none()
                
                if wh:
                    inv_stmt = select(InventoryItem).where(
                        InventoryItem.variant_id == item.variant_id,
                        InventoryItem.warehouse_id == wh.id
                    )
                    inv_res = await db.execute(inv_stmt)
                    inv_item = inv_res.scalar_one_or_none()
                    
                    if inv_item:
                        inv_item.quantity += item.quantity
                    else:
                        db.add(InventoryItem(variant_id=item.variant_id, warehouse_id=wh.id, quantity=item.quantity))
                    
                    # Log stock movement
                    db.add(StockMovement(
                        variant_id=item.variant_id,
                        warehouse_id=wh.id,
                        qty_change=item.quantity,
                        reason=StockMovementReason.ORDER_CANCELLED,
                        related_id=order.id
                    ))
    
    # Add History
    history = OrderStatusHistory(
        order_id=order.id,
        old_status=old_status,
        new_status=update.status,
        changed_by=current_user.email if current_user else "System",
        created_at=datetime.datetime.now().isoformat()
    )
    db.add(history)
    
    await db.commit()
    return {"status": "updated"}
    
    # Customer Notifications
    try:
        event_map = {
            "new": NotificationEventType.ORDER_CREATED,
            "processing": NotificationEventType.ORDER_PROCESSING,
            "ready": NotificationEventType.ORDER_READY,
            "shipping": NotificationEventType.ORDER_SHIPPED,
            "completed": NotificationEventType.ORDER_COMPLETED,
            "cancelled": NotificationEventType.ORDER_CANCELLED
        }
        
        event = event_map.get(update.status)
        if event:
            # Re-fetch with customer explicitly
            stmt = select(Order).options(selectinload(Order.customer)).where(Order.id == order_id)
            res = await db.execute(stmt)
            order_full = res.scalar_one()
            
            await NotificationService.send_notification(db, order_full, event)
            
    except Exception as e:
        get_logger().error("Failed to send customer notification", extra={"order_id": order_id, "error": str(e)})
        
    # --- Auto Invoice Generation & Dispatch ---
    try:
        from app.modules.settings.models import InvoiceConfig, StoreSettings
        if update.status in ["processing", "confirmed", "ready"]:
            stmt_ic = select(InvoiceConfig).limit(1)
            ic_res = await db.execute(stmt_ic)
            invoice_config = ic_res.scalar_one_or_none()
            
            if invoice_config and invoice_config.create_invoice_automatically:
                stmt_st = select(StoreSettings).limit(1)
                st_res = await db.execute(stmt_st)
                store_settings = st_res.scalar_one_or_none()
                
                # Fetch full order for generator
                stmt_full = select(Order).options(
                    selectinload(Order.items).joinedload(OrderItem.variant).joinedload(ProductVariant.product)
                ).where(Order.id == order_id)
                res_full = await db.execute(stmt_full)
                order_full_v = res_full.scalar_one_or_none()
                
                if order_full_v:
                    def generate_and_send_invoice():
                        try:
                            from app.modules.invoices.generator import InvoicePDFGenerator
                            # Note: DB sessions in background tasks should theoretically be closed or decoupled,
                            # but for demonstration we just generate the PDF here using the detached order object
                            generator = InvoicePDFGenerator(order_full_v, store_settings or StoreSettings(), invoice_config)
                            pdf_bytes = generator.generate()
                            
                            # Log generation
                            get_logger().info(f"[Invoice] Auto-generated PDF for Order {order_full_v.id}")
                            
                            if invoice_config.email_invoice_to_customer:
                                # Mock sending email logic
                                get_logger().info(f"[Invoice] Dispatching email to customer: {order_full_v.customer_email}")
                        except Exception as ex:
                            get_logger().error("[Invoice] Background task failed", extra={"order_id": order_full_v.id, "error": str(ex)})
                            
                    background_tasks.add_task(generate_and_send_invoice)
    except Exception as e:
        get_logger().error("Failed to trigger invoice generation", extra={"order_id": order_id, "error": str(e)})

    # Staff Notifications
    try:
        from app.modules.settings.models import StoreSettings
        
        settings_stmt = select(StoreSettings).limit(1)
        settings_result = await db.execute(settings_stmt)
        store_settings = settings_result.scalar_one_or_none()
        
        if store_settings and store_settings.staff_notifications:
            status_key = update.status.replace("_", "")  # convert "pending_payment" to "pendingpayment"
            # Check simple mapping
            if update.status == "new" and store_settings.staff_notifications.get("new"):
                await NotificationService.send_staff_notification(db, order, "new", store_settings)
            elif update.status == "processing" and store_settings.staff_notifications.get("processing"):
                await NotificationService.send_staff_notification(db, order, "processing", store_settings)
            elif update.status == "ready" and store_settings.staff_notifications.get("ready"):
                await NotificationService.send_staff_notification(db, order, "ready", store_settings)
            elif update.status == "shipping" and store_settings.staff_notifications.get("delivering"):
                await NotificationService.send_staff_notification(db, order, "delivering", store_settings)
            elif update.status == "completed" and store_settings.staff_notifications.get("completed"):
                await NotificationService.send_staff_notification(db, order, "completed", store_settings)
            elif update.status == "cancelled" and store_settings.staff_notifications.get("cancelled"):
                await NotificationService.send_staff_notification(db, order, "cancelled", store_settings)
                
    except Exception as e:
        get_logger().error("Failed to send staff notification", extra={"order_id": order_id, "error": str(e)})
        
    return {"status": "updated"}

# --- Async Export ---
from datetime import datetime as dt_now
from fastapi import BackgroundTasks as BgTasks

@router.get("/api/orders/export/excel")
async def export_orders_excel(
    request: Request,
    background_tasks: BgTasks,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
):
    """Create an async export job for orders and return the job_id."""
    from app.modules.settings.models import ExportJob, AuditLog

    job = ExportJob(
        user_id=current_user.id,
        entity_type="orders",
        filters_applied={},
        status="pending",
        requested_at=dt_now.now().isoformat(),
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    # Fire background task via FastAPI's BackgroundTasks (more reliable than asyncio.create_task)
    from app.workers.export_worker import run_export_job
    background_tasks.add_task(run_export_job, job.id)

    return {"job_id": job.id, "status": "pending", "message": "جاري التصدير..."}


@router.get("/api/exports")
async def list_export_jobs(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
):
    """List all export jobs for the current user, newest first."""
    from app.modules.settings.models import ExportJob
    stmt = select(ExportJob).order_by(ExportJob.created_at.desc()).limit(50)
    result = await db.execute(stmt)
    jobs = result.scalars().all()
    return [{
        "id": j.id, "entity_type": j.entity_type, "status": j.status,
        "row_count": j.row_count, "file_url": j.file_url,
        "error_message": j.error_message,
        "requested_at": j.requested_at, "completed_at": j.completed_at,
    } for j in jobs]


@router.get("/api/exports/{job_id}/status")
async def get_export_status(job_id: int, db: AsyncSession = Depends(get_db)):
    """Poll export job status."""
    from app.modules.settings.models import ExportJob
    stmt = select(ExportJob).where(ExportJob.id == job_id)
    result = await db.execute(stmt)
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Export job not found")
    return {
        "id": job.id, "status": job.status, "row_count": job.row_count,
        "file_url": job.file_url, "error_message": job.error_message,
    }

class BulkStatusUpdate(BaseModel):
    order_ids: List[int]
    status: str

@router.patch("/api/orders/bulk-update")
async def bulk_update_orders_status(
    update_data: BulkStatusUpdate,
    background_tasks: BgTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.modules.settings.models import ProductSettings
    
    # Check if return_cancelled_quantity is enabled
    product_settings_stmt = select(ProductSettings).limit(1)
    ps_result = await db.execute(product_settings_stmt)
    product_settings = ps_result.scalar_one_or_none()

    stmt = select(Order).options(selectinload(Order.items)).where(Order.id.in_(update_data.order_ids))
    result = await db.execute(stmt)
    orders = result.scalars().all()
    
    updated_count = 0
    
    for order in orders:
        old_status = order.status.value if hasattr(order.status, 'value') else order.status
        order.status = update_data.status
        
        if update_data.status == "cancelled" and product_settings and product_settings.return_cancelled_quantity:
            for item in order.items:
                stmt_wh = select(Warehouse).where(Warehouse.is_active == True).order_by(Warehouse.priority_index.asc()).limit(1)
                res_wh = await db.execute(stmt_wh)
                wh = res_wh.scalar_one_or_none()
                if wh:
                    inv_stmt = select(InventoryItem).where(
                        InventoryItem.variant_id == item.variant_id,
                        InventoryItem.warehouse_id == wh.id
                    )
                    inv_res = await db.execute(inv_stmt)
                    inv_item = inv_res.scalar_one_or_none()
                    if inv_item:
                        inv_item.quantity += item.quantity
                    else:
                        db.add(InventoryItem(variant_id=item.variant_id, warehouse_id=wh.id, quantity=item.quantity))
                    
                    db.add(StockMovement(
                        variant_id=item.variant_id,
                        warehouse_id=wh.id,
                        qty_change=item.quantity,
                        reason=StockMovementReason.ORDER_CANCELLED,
                        related_id=order.id
                    ))
        
        history = OrderStatusHistory(
            order_id=order.id,
            old_status=old_status,
            new_status=update_data.status,
            changed_by=current_user.email if current_user else "System",
            created_at=dt_now.now().isoformat()
        )
        db.add(history)
        updated_count += 1
        
    await db.commit()
    return {"status": "success", "updated_count": updated_count}

class OrderNotesUpdate(BaseModel):
    internal_notes: str

@router.patch("/api/orders/{order_id}/notes")
async def update_order_notes(
    order_id: int,
    notes_data: OrderNotesUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    stmt = select(Order).where(Order.id == order_id)
    result = await db.execute(stmt)
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(404, "Order not found")
        
    order.internal_notes = notes_data.internal_notes
    await db.commit()
    
    return {"status": "success", "internal_notes": order.internal_notes}

from fastapi.responses import Response

@router.get("/api/orders/{order_id}/invoice")
async def get_order_invoice(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.modules.settings.models import InvoiceConfig, StoreSettings
    from app.modules.invoices.generator import InvoicePDFGenerator

    # Fetch full order for generator
    stmt_full = select(Order).options(
        selectinload(Order.items).joinedload(OrderItem.variant).joinedload(ProductVariant.product),
        selectinload(Order.customer)
    ).where(Order.id == order_id)
    res_full = await db.execute(stmt_full)
    order_full = res_full.scalar_one_or_none()
    
    if not order_full:
        raise HTTPException(404, "Order not found")

    stmt_ic = select(InvoiceConfig).limit(1)
    ic_res = await db.execute(stmt_ic)
    invoice_config = ic_res.scalar_one_or_none() or InvoiceConfig()
    
    stmt_st = select(StoreSettings).limit(1)
    st_res = await db.execute(stmt_st)
    store_settings = st_res.scalar_one_or_none() or StoreSettings()
    
    try:
        generator = InvoicePDFGenerator(order_full, store_settings, invoice_config)
        pdf_bytes = generator.generate()
        
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"inline; filename=invoice_{order_full.id}.pdf"
            }
        )
    except Exception as e:
        get_logger().error(f"Failed to generate invoice PDF for order {order_id}", extra={"error": str(e)})
        raise HTTPException(500, f"Error generating invoice: {str(e)}")

# --- Returns Management ---

# Admin Returns routes are further down

from pydantic import BaseModel
class ReturnItemCreate(BaseModel):
    order_item_id: int
    quantity: int

class ReturnCreate(BaseModel):
    reason: str
    customer_notes: Optional[str] = None
    items: List[ReturnItemCreate]

@router.post("/api/orders/{order_id}/returns")
async def create_return_request(
    order_id: int,
    return_data: ReturnCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.modules.sales.models import ReturnRequest, ReturnItem, ReturnStatus
    
    # Verify order exists
    stmt = select(Order).where(Order.id == order_id)
    res = await db.execute(stmt)
    order = res.scalar_one_or_none()
    if not order:
        raise HTTPException(404, "Order not found")
        
    ret_req = ReturnRequest(
        order_id=order.id,
        customer_id=order.customer_id,
        status=ReturnStatus.PENDING,
        reason=return_data.reason,
        customer_notes=return_data.customer_notes
    )
    db.add(ret_req)
    await db.flush()
    
    for item in return_data.items:
        ret_item = ReturnItem(
            return_request_id=ret_req.id,
            order_item_id=item.order_item_id,
            quantity=item.quantity
        )
        db.add(ret_item)
        
    await db.commit()
    return {"status": "success", "return_id": ret_req.id}

class ReturnReview(BaseModel):
    status: str # approved, rejected
    admin_notes: Optional[str] = None
    refund_amount: Optional[float] = None

@router.patch("/api/admin/returns/{return_id}")
async def review_return_request(
    return_id: int,
    review_data: ReturnReview,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.modules.sales.models import ReturnRequest, ReturnStatus, OrderItem
    from app.modules.settings.models import ProductSettings
    
    stmt = select(ReturnRequest).options(selectinload(ReturnRequest.items)).where(ReturnRequest.id == return_id)
    res = await db.execute(stmt)
    ret_req = res.scalar_one_or_none()
    
    if not ret_req:
        raise HTTPException(404, "Return request not found")
        
    old_status = ret_req.status.value if hasattr(ret_req.status, 'value') else ret_req.status
    
    if review_data.status == "approved" and old_status != "approved":
        ret_req.status = ReturnStatus.APPROVED
        ret_req.admin_notes = review_data.admin_notes
        ret_req.refund_amount = review_data.refund_amount
        
        # Process refund logic here if integrated with payment gateway
        # For prototype, we just mark it.
        ret_req.status = ReturnStatus.REFUNDED
        
        # Return stock
        ps_stmt = select(ProductSettings).limit(1)
        ps_res = await db.execute(ps_stmt)
        ps = ps_res.scalar_one_or_none()
        
        if ps and ps.return_cancelled_quantity:
            # We need the variants
            stmt_order_items = select(OrderItem).where(OrderItem.id.in_([i.order_item_id for i in ret_req.items]))
            res_oi = await db.execute(stmt_order_items)
            order_items_map = {oi.id: oi.variant_id for oi in res_oi.scalars().all()}
            
            stmt_wh = select(Warehouse).where(Warehouse.is_active == True).order_by(Warehouse.priority_index.asc()).limit(1)
            res_wh = await db.execute(stmt_wh)
            wh = res_wh.scalar_one_or_none()
            
            if wh:
                for r_item in ret_req.items:
                    variant_id = order_items_map.get(r_item.order_item_id)
                    if variant_id:
                        inv_stmt = select(InventoryItem).where(
                            InventoryItem.variant_id == variant_id,
                            InventoryItem.warehouse_id == wh.id
                        )
                        inv_res = await db.execute(inv_stmt)
                        inv_item = inv_res.scalar_one_or_none()
                        if inv_item:
                            inv_item.quantity += r_item.quantity
                        else:
                            db.add(InventoryItem(variant_id=variant_id, warehouse_id=wh.id, quantity=r_item.quantity))
                            
                        db.add(StockMovement(
                            variant_id=variant_id,
                            warehouse_id=wh.id,
                            qty_change=r_item.quantity,
                            reason=StockMovementReason.CUSTOMER_RETURN,
                            related_id=ret_req.order_id
                        ))
                        
    elif review_data.status == "rejected":
        ret_req.status = ReturnStatus.REJECTED
        ret_req.admin_notes = review_data.admin_notes
        
    await db.commit()
    return {"status": "success", "new_status": ret_req.status}

@router.get("/api/admin/returns")
async def list_returns(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.modules.sales.models import ReturnRequest
    
    stmt = select(ReturnRequest).options(
        selectinload(ReturnRequest.order),
        selectinload(ReturnRequest.customer),
        selectinload(ReturnRequest.items)
    ).order_by(ReturnRequest.created_at.desc())
    
    res = await db.execute(stmt)
    returns = res.scalars().all()
    
    return [
        {
            "id": r.id,
            "order_id": r.order_id,
            "customer_name": r.customer.name if r.customer else "Unknown",
            "status": r.status.value if hasattr(r.status, "value") else r.status,
            "reason": r.reason,
            "created_at": r.created_at.isoformat(),
            "items_count": len(r.items),
            "refund_amount": r.refund_amount
        }
        for r in returns
    ]
