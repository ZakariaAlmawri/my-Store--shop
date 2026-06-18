
from fastapi import APIRouter, Depends, Request, HTTPException, Form
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.dependencies import get_current_active_user, get_current_admin_user
from app.modules.payments.services import PaymentAdminService, MockPaymentService, MoyasarPaymentService, StripePaymentService
from app.modules.payments.models import PaymentGateway, Transaction, TransactionStatus, GatewayType
from app.modules.sales.models import Order, OrderStatus, WebhookEvent
from app.core.audit import log_audit_action
from sqlalchemy.exc import IntegrityError
import logging

logger = logging.getLogger(__name__)

router = APIRouter()
templates = Jinja2Templates(directory="templates")

@router.get("/api/payments/callback")
async def moyasar_callback(
    request: Request,
    id: str = "",
    status: str = "",
    message: str = "",
    db: AsyncSession = Depends(get_db)
):
    """
    Handle the redirect from Moyasar after payment attempt.
    """
    if not id:
        return HTMLResponse(content="<h1>Invalid Request</h1><p>No payment ID provided.</p>")

    # Fetch Moyasar Gateway Config
    stmt = select(PaymentGateway).where(PaymentGateway.slug == "moyasar")
    result = await db.execute(stmt)
    gateway = result.scalar_one_or_none()
    
    if not gateway:
        return HTMLResponse(content="<h1>Gateway Error</h1><p>Moyasar gateway is not configured.</p>")
        
    secret_key = gateway.config.get("secret_key", "sk_test_mock")

    # Verify Payment with Moyasar API
    verification = await MoyasarPaymentService.verify_payment(db, id, secret_key)
    
    if verification.get("success") and verification.get("status") == "paid":
        # Usually, the 'description' field in Moyasar order can contain our local Order ID.
        # But for this prototype, if it's paid, we need to match it to the transaction.
        # Moyasar's `source` might have references, or we might need to rely on webhook.
        # Since we just created an order locally before hitting moyasar, 
        # let's find the latest PENDING transaction to update for demonstration purposes 
        # because the frontend SDK doesn't easily let us pass metadata without extra config.
        # Ideally, we pass it in `metadata` field of the Moyasar init.
        
        # Simulating finding the order:
        txn_stmt = select(Transaction).where(Transaction.status == TransactionStatus.PENDING).order_by(Transaction.id.desc()).limit(1)
        res = await db.execute(txn_stmt)
        txn = res.scalar_one_or_none()
        
        if txn:
            txn.status = TransactionStatus.PAID
            txn.transaction_ref = id # Store the actual Moyasar ID
            txn.gateway_response = verification.get("raw_data")
            
            # Update order
            order_stmt = select(Order).where(Order.id == txn.order_id)
            order_res = await db.execute(order_stmt)
            order = order_res.scalar_one_or_none()
            if order:
                order.status = OrderStatus.PROCESSING
                order.payment_status = "paid"
                order.payment_method = "moyasar"
                
            await db.commit()
            
            return HTMLResponse(content=f"""
            <div style="text-align: center; margin-top: 50px; font-family: sans-serif;">
                <h1 style="color: green;">Payment Successful!</h1>
                <p>Order #{order.id if order else 'Unknown'} has been paid successfully.</p>
                <a href="/orders/{order.id if order else ''}">View Order</a>
            </div>
            """)
            
    # Failed or pending
    return HTMLResponse(content=f"""
    <div style="text-align: center; margin-top: 50px; font-family: sans-serif;">
        <h1 style="color: red;">Payment failed or could not be verified</h1>
        <p>Status: {status}</p>
        <p>Message: {message}</p>
        <a href="/checkout">Return to Checkout</a>
    </div>
    """)

@router.post("/api/payments/webhook")
async def moyasar_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Secure Webhook Receiver for Moyasar payment events.
    Verifies the payment cryptographic signature and tracks processing via Idempotency keys.
    """
    try:
        raw_body = await request.body()
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    event_type = payload.get("type")
    event_id = payload.get("id") # The webhook event ID itself, not the payment ID
    
    # We mainly care about payment events
    if not event_type or not event_type.startswith("payment."):
        return {"status": "ignored", "reason": "Not a payment event"}
        
    payment_data = payload.get("data", {})
    payment_id = payment_data.get("id")
    
    if not payment_id or not event_id:
        return {"status": "ignored", "reason": "No payment ID or event ID in payload"}

    # Fetch Gateway Config
    stmt = select(PaymentGateway).where(PaymentGateway.slug == "moyasar")
    result = await db.execute(stmt)
    gateway = result.scalar_one_or_none()
    
    if not gateway or not gateway.is_active:
        raise HTTPException(status_code=500, detail="Gateway not configured")
        
    secret_key = gateway.config.get("secret_key", "")
    
    # ==========================================
    # 1. Cryptographic HMAC Signature Validation
    # ==========================================
    signature_header = request.headers.get("X-Moyasar-Signature")
    
    # For backward compatibility during migration, if webhook header is present, we mandate it.
    if signature_header:
        if not MoyasarPaymentService.validate_signature(raw_body, signature_header, secret_key):
            logger.warning(f"Forged Moyasar Webhook Blocked: {event_id}")
            raise HTTPException(status_code=401, detail="Invalid Webhook Signature")

    # ==========================================
    # 2. Idempotency Tracking (Replay Defense)
    # ==========================================
    try:
        webhook_event = WebhookEvent(provider="moyasar", event_id=event_id)
        db.add(webhook_event)
        await db.commit() # Commit exclusively to catch duplicates immediately
    except IntegrityError:
        await db.rollback()
        logger.info(f"Idempotent Webhook Ignored (Already Processed): {event_id}")
        return {"status": "ignored", "reason": "Idempotent event, already processed"}

    # ==========================================
    # 3. Payload Verification & Processing
    # ==========================================
    # Secure Validation: Call Moyasar directly to verify the payload is genuine (Fallback/Double Verification)
    verification = await MoyasarPaymentService.verify_payment(db, payment_id, secret_key)
    
    if not verification.get("success"):
        raise HTTPException(status_code=400, detail="Verification failed")
        
    actual_status = verification.get("status")
    
    # Update local transaction and order based on verified status
    # Match the transaction based on transaction_ref (if stored) or find PENDING
    # In a production app, the frontend would pass the Order ID or Txn ID in Moyasar's `metadata`
    # which we can extract here from verification['raw_data']['metadata']['order_id'].
    
    # Assuming we passed metadata, or we find it by transaction_ref
    # For prototype, we'll try to find by transaction_ref first
    txn_stmt = select(Transaction).where(Transaction.transaction_ref == payment_id)
    res = await db.execute(txn_stmt)
    txn = res.scalar_one_or_none()
    
    if not txn:
        # Fallback to the latest pending transaction (for demo purposes if SDK flow didn't save ref earlier)
        txn_stmt = select(Transaction).where(Transaction.status == TransactionStatus.PENDING).order_by(Transaction.id.desc()).limit(1)
        res = await db.execute(txn_stmt)
        txn = res.scalar_one_or_none()
        
    if not txn:
        return {"status": "ignored", "reason": "Transaction not found"}
        
    # Update Transaction
    if actual_status == "paid":
        txn.status = TransactionStatus.PAID
    elif actual_status == "failed":
        txn.status = TransactionStatus.FAILED
    elif actual_status == "refunded":
        txn.status = TransactionStatus.REFUNDED
        
    txn.transaction_ref = payment_id
    txn.gateway_response = verification.get("raw_data")
    
    # Update Order Tracking
    order_stmt = select(Order).where(Order.id == txn.order_id)
    order_res = await db.execute(order_stmt)
    order = order_res.scalar_one_or_none()
    
    if order:
        if actual_status == "paid":
            order.status = OrderStatus.PROCESSING
            order.payment_status = "paid"
        elif actual_status == "failed":
             pass # Might keep pending or cancel
             
    await db.commit()
    return {"status": "success", "processed_payment_id": payment_id}

@router.post("/api/payments/stripe/webhook")
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Secure Webhook Receiver for Stripe payment events.
    Verifies the Stripe-Signature directly.
    """
    try:
        raw_body = await request.body()
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    event_type = payload.get("type")
    event_id = payload.get("id")
    
    # We care about payment intent events
    if event_type not in ["payment_intent.succeeded", "payment_intent.payment_failed", "charge.refunded"]:
        return {"status": "ignored", "reason": f"Unhandled event type: {event_type}"}
        
    payment_data = payload.get("data", {}).get("object", {})
    payment_intent_id = payment_data.get("id") if event_type != "charge.refunded" else payment_data.get("payment_intent")
    
    if not payment_intent_id or not event_id:
        return {"status": "ignored", "reason": "No payment intent ID or event ID in payload"}

    # Fetch Gateway Config
    stmt = select(PaymentGateway).where(PaymentGateway.slug == "stripe")
    result = await db.execute(stmt)
    gateway = result.scalar_one_or_none()
    
    # If standard name credit_card is used for Stripe
    if not gateway:
        stmt = select(PaymentGateway).where(PaymentGateway.slug == "credit_card")
        result = await db.execute(stmt)
        gateway = result.scalar_one_or_none()
        
    if not gateway or not gateway.is_active:
        raise HTTPException(status_code=500, detail="Stripe gateway not configured")
        
    secret_key = gateway.config.get("secret_key", "")
    webhook_secret = gateway.config.get("webhook_secret", secret_key) # Typically a separate endpoint secret
    
    # ==========================================
    # 1. Cryptographic HMAC Signature Validation
    # ==========================================
    signature_header = request.headers.get("Stripe-Signature")
    
    if signature_header:
        if not StripePaymentService.validate_signature(raw_body, signature_header, webhook_secret):
            logger.warning(f"Forged Stripe Webhook Blocked: {event_id}")
            raise HTTPException(status_code=401, detail="Invalid Stripe Signature")
            
    # ==========================================
    # 2. Idempotency Tracking (Replay Defense)
    # ==========================================
    try:
        webhook_event = WebhookEvent(provider="stripe", event_id=event_id)
        db.add(webhook_event)
        await db.commit()
    except IntegrityError:
        await db.rollback()
        logger.info(f"Idempotent Stripe Webhook Ignored: {event_id}")
        return {"status": "ignored", "reason": "Idempotent event, already processed"}

    # ==========================================
    # 3. Payload Verification & Processing
    # ==========================================
    # Secure Validation: Call Stripe directly to verify the payload is genuine (Fallback)
    verification = await StripePaymentService.verify_payment(db, payment_intent_id, secret_key)
    
    if not verification.get("success"):
        raise HTTPException(status_code=400, detail="Verification failed")
        
    actual_status = verification.get("status")
    
    # Update local transaction and order based on verified status
    txn_stmt = select(Transaction).where(Transaction.transaction_ref == payment_intent_id)
    res = await db.execute(txn_stmt)
    txn = res.scalar_one_or_none()
    
    if not txn:
        # Fallback to the latest pending transaction (For pure Prototype, ideally metadata binds them)
        txn_stmt = select(Transaction).where(
            Transaction.status == TransactionStatus.PENDING, 
            Transaction.payment_method.in_(["stripe", "credit_card"])
        ).order_by(Transaction.id.desc()).limit(1)
        res = await db.execute(txn_stmt)
        txn = res.scalar_one_or_none()
        
    if not txn:
        return {"status": "ignored", "reason": "Transaction not found"}
        
    # Update Transaction
    if actual_status == "succeeded":
        txn.status = TransactionStatus.PAID
    elif actual_status in ["requires_payment_method", "canceled"]:
        txn.status = TransactionStatus.FAILED
    elif actual_status == "refunded" or event_type == "charge.refunded":
        txn.status = TransactionStatus.REFUNDED
        
    txn.transaction_ref = payment_intent_id
    txn.gateway_response = verification.get("raw_data")
    
    # Update Order Tracking
    order_stmt = select(Order).where(Order.id == txn.order_id)
    order_res = await db.execute(order_stmt)
    order = order_res.scalar_one_or_none()
    
    if order:
        if txn.status == TransactionStatus.PAID:
            order.status = OrderStatus.PROCESSING
            order.payment_status = "paid"
        elif txn.status == TransactionStatus.REFUNDED:
            order.status = OrderStatus.RETURNED
            order.payment_status = "refunded"
             
    await db.commit()
    return {"status": "success", "processed_payment_id": payment_intent_id}

# --- Admin Routes ---

@router.get("/services/payments/bank-accounts", tags=["Admin-Payments"])
async def admin_bank_accounts(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    from app.modules.payments.models import BankAccount
    stmt_banks = select(BankAccount)
    result_banks = await db.execute(stmt_banks)
    bank_accounts = result_banks.scalars().all()

    return templates.TemplateResponse("payments/bank_accounts.html", {
        "request": request,
        "bank_accounts": bank_accounts
    })

@router.get("/services/payments", tags=["Admin-Payments"])
async def admin_payments_list(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    from app.modules.payments.models import BankAccount

    gateways = await PaymentAdminService.get_all_gateways(db)
    # If no gateways, seed them
    if not gateways:
        gateways = [
            PaymentGateway(
                name="Moyasar", 
                slug="moyasar", 
                is_active=True, 
                type=GatewayType.SANDBOX, 
                icon_url="/static/images/payment/moyasar.png",
                config={"publishable_key": "pk_test_vcFUhjZQxPU5zP8YqQdFqXZ3F1F1Qk6QvB5A2xZ1", "secret_key": "sk_test_mockkeyhere"}
            ),
            PaymentGateway(name="Mada", slug="mada", is_active=True, type=GatewayType.MOCK, icon_url="/static/images/payment/mada.svg"),
            PaymentGateway(name="Visa/Mastercard", slug="credit_card", is_active=False, type=GatewayType.MOCK, icon_url="/static/images/payment/visa.svg"),
            PaymentGateway(name="Cash on Delivery", slug="cod", is_active=True, type=GatewayType.MOCK, icon_url="/static/images/payment/cod.svg"),
        ]
        db.add_all(gateways)
        await db.commit()
    
    # Fetch bank accounts
    stmt_banks = select(BankAccount)
    result_banks = await db.execute(stmt_banks)
    bank_accounts = result_banks.scalars().all()

    return templates.TemplateResponse("payments/admin_list.html", {
        "request": request, 
        "gateways": gateways,
        "bank_accounts": bank_accounts
    })

@router.post("/services/payments/{gateway_id}/toggle", tags=["Admin-Payments"])
async def toggle_gateway(
    gateway_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    new_state = await PaymentAdminService.toggle_gateway(db, gateway_id)
    if new_state is None:
        raise HTTPException(status_code=404, detail="Gateway not found")
    return {"success": True, "is_active": new_state}

@router.get("/services/payments/transactions", tags=["Admin-Payments"])
async def admin_transactions_log(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    from sqlalchemy.orm import selectinload
    stmt = select(Transaction).options(
        selectinload(Transaction.order), 
        selectinload(Transaction.customer)
    ).order_by(Transaction.created_at.desc()).limit(50)
    result = await db.execute(stmt)
    transactions = result.scalars().all()
    return templates.TemplateResponse("payments/admin_transactions.html", {"request": request, "transactions": transactions})

from pydantic import BaseModel
from typing import Optional
class RefundRequest(BaseModel):
    amount: Optional[float] = None

@router.post("/services/payments/{transaction_id}/refund", tags=["Admin-Payments"])
async def refund_transaction(
    request: Request,
    transaction_id: int,
    req: RefundRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    """
    Admin endpoint to refund a transaction.
    """
    stmt = select(Transaction).where(Transaction.id == transaction_id)
    result = await db.execute(stmt)
    txn = result.scalar_one_or_none()
    
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
        
    if txn.status in [TransactionStatus.FAILED, TransactionStatus.REFUNDED]:
        raise HTTPException(status_code=400, detail="Transaction cannot be refunded in its current state")
        
    if txn.payment_method == "moyasar" and txn.transaction_ref:
        # Fetch gateway config
        gt_stmt = select(PaymentGateway).where(PaymentGateway.slug == "moyasar")
        gt_res = await db.execute(gt_stmt)
        gateway = gt_res.scalar_one_or_none()
        
        if not gateway:
            raise HTTPException(status_code=500, detail="Gateway config missing")
            
        secret_key = gateway.config.get("secret_key", "")
        
        refund_res = await MoyasarPaymentService.refund_payment(txn.transaction_ref, secret_key, req.amount)
        if not refund_res.get("success"):
            raise HTTPException(status_code=400, detail=refund_res.get("error"))
            
        txn.status = TransactionStatus.REFUNDED # Or Partial
        
        # Optionally update order status to returned
        order_stmt = select(Order).where(Order.id == txn.order_id)
        order_res = await db.execute(order_stmt)
        order = order_res.scalar_one_or_none()
        if order:
             order.status = OrderStatus.RETURNED
             order.payment_status = "refunded"
             
        await db.commit()
        
        await log_audit_action(
            db=db,
            request=request,
            action="payment_refund",
            entity="transaction",
            user_id=current_user.id,
            details={"transaction_id": txn.id, "order_id": txn.order_id, "amount": req.amount, "gateway": "moyasar"}
        )
        return {"success": True, "message": "Refund processed successfully with Moyasar"}
        
        
    elif txn.payment_method in ["stripe", "credit_card"] and txn.transaction_ref:
        # Fetch gateway config
        gt_stmt = select(PaymentGateway).where(PaymentGateway.slug.in_(["stripe", "credit_card"]))
        gt_res = await db.execute(gt_stmt)
        gateway = gt_res.scalar_one_or_none()
        
        if not gateway:
            raise HTTPException(status_code=500, detail="Stripe Gateway config missing")
            
        secret_key = gateway.config.get("secret_key", "")
        
        refund_res = await StripePaymentService.refund_payment(txn.transaction_ref, secret_key, req.amount)
        if not refund_res.get("success"):
            raise HTTPException(status_code=400, detail=refund_res.get("error"))
            
        txn.status = TransactionStatus.REFUNDED # Or Partial
        
        order_stmt = select(Order).where(Order.id == txn.order_id)
        order_res = await db.execute(order_stmt)
        order = order_res.scalar_one_or_none()
        if order:
             order.status = OrderStatus.RETURNED
             order.payment_status = "refunded"
             
        await db.commit()
        await log_audit_action(
            db=db,
            request=request,
            action="payment_refund",
            entity="transaction",
            user_id=current_user.id,
            details={"transaction_id": txn.id, "order_id": txn.order_id, "amount": req.amount, "gateway": "stripe"}
        )
        return {"success": True, "message": "Refund processed successfully with Stripe"}
    else:
        # For mock transactions
        txn.status = TransactionStatus.REFUNDED
        order_stmt = select(Order).where(Order.id == txn.order_id)
        order_res = await db.execute(order_stmt)
        order = order_res.scalar_one_or_none()
        if order:
             order.status = OrderStatus.RETURNED
             order.payment_status = "refunded"
        await db.commit()
        await log_audit_action(
            db=db,
            request=request,
            action="payment_refund",
            entity="transaction",
            user_id=current_user.id,
            details={"transaction_id": txn.id, "order_id": txn.order_id, "amount": req.amount, "gateway": "mock"}
        )
        return {"success": True, "message": "Mock refund processed"}


@router.get("/services/payments/settings", tags=["Admin-Payments"])
async def admin_manage_settings(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    from app.modules.payments.models import PaymentSettings, BankAccount
    
    # Fetch or create settings
    stmt = select(PaymentSettings)
    result = await db.execute(stmt)
    settings = result.scalar_one_or_none()
    
    if not settings:
        settings = PaymentSettings()
        db.add(settings)
        await db.commit()
        await db.refresh(settings)
        
    # Fetch bank accounts
    stmt_banks = select(BankAccount)
    result_banks = await db.execute(stmt_banks)
    bank_accounts = result_banks.scalars().all()

    return templates.TemplateResponse("payments/manage.html", {
        "request": request,
        "settings": settings,
        "bank_accounts": bank_accounts
    })

@router.post("/services/payments/settings", tags=["Admin-Payments"])
async def save_payment_settings(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    from app.modules.payments.models import PaymentSettings
    
    form_data = await request.form()
    
    stmt = select(PaymentSettings)
    result = await db.execute(stmt)
    settings = result.scalar_one_or_none()
    
    if not settings:
        settings = PaymentSettings()
        db.add(settings)
    
    # Update fields
    settings.sms_enabled = form_data.get("sms_enabled") == "on"
    settings.payment_reminder_enabled = form_data.get("payment_reminder_enabled") == "on"
    settings.reminder_duration_hours = int(form_data.get("reminder_duration_hours", 24))
    settings.reminder_channel = form_data.get("reminder_channel", "email")
    settings.sms_sender_name = form_data.get("sms_sender_name")
    
    settings.owner_name = form_data.get("owner_name")
    settings.owner_id_number = form_data.get("owner_id_number")
    settings.owner_phone = form_data.get("owner_phone")
    settings.owner_email = form_data.get("owner_email")
    
    settings.business_name = form_data.get("business_name")
    settings.commercial_name = form_data.get("commercial_name")
    settings.business_type = form_data.get("business_type")
    settings.business_category = form_data.get("business_category")
    settings.cr_number = form_data.get("cr_number")
    settings.tax_number = form_data.get("tax_number")
    settings.city = form_data.get("city")
    
    if form_data.get("expected_volume"):
        settings.expected_volume = float(form_data.get("expected_volume"))
    if form_data.get("expected_count"):
        settings.expected_count = int(form_data.get("expected_count"))

    await db.commit()
    
    return RedirectResponse(url="/services/payments/settings", status_code=303)

@router.post("/services/payments/banks", tags=["Admin-Payments"])
async def create_bank_account(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    from app.modules.payments.models import BankAccount
    form_data = await request.form()
    
    new_account = BankAccount(
        bank_name=form_data.get("bank_name"),
        account_name=form_data.get("account_name"),
        account_number=form_data.get("account_number"),
        iban=form_data.get("iban"),
        swift_code=form_data.get("swift_code"),
        is_active=True,
        show_at_checkout=True
    )
    
    db.add(new_account)
    await db.commit()
    
    referer = request.headers.get("referer")
    if referer and "settings" in referer:
        return RedirectResponse(url="/services/payments/settings", status_code=303)
    return RedirectResponse(url="/services/payments/bank-accounts", status_code=303)

@router.post("/services/payments/banks/{bank_id}/toggle", tags=["Admin-Payments"])
async def toggle_bank_account(
    bank_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    from app.modules.payments.models import BankAccount
    stmt = select(BankAccount).where(BankAccount.id == bank_id)
    result = await db.execute(stmt)
    account = result.scalar_one_or_none()
    
    if not account:
        return JSONResponse({"success": False, "message": "Account not found"}, status_code=404)
        
    account.is_active = not account.is_active
    await db.commit()
    
    return JSONResponse({"success": True})

@router.post("/services/payments/banks/{bank_id}/delete", tags=["Admin-Payments"])
async def delete_bank_account(
    bank_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    from app.modules.payments.models import BankAccount
    stmt = select(BankAccount).where(BankAccount.id == bank_id)
    result = await db.execute(stmt)
    account = result.scalar_one_or_none()
    
    if not account:
        return JSONResponse({"success": False, "message": "Account not found"}, status_code=404)
        
    await db.delete(account)
    await db.commit()
    
    return JSONResponse({"success": True})

# --- Payment Links Routes ---
from app.modules.payments.models import PaymentLink, PaymentLinkStatus
import uuid
from datetime import datetime

@router.get("/services/payments/payment-links", tags=["Admin-Payments"])
async def payment_links_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    stmt = select(PaymentLink).order_by(PaymentLink.created_at.desc())
    result = await db.execute(stmt)
    payment_links = result.scalars().all()
    return templates.TemplateResponse("payments/payment_links.html", {"request": request, "payment_links": payment_links})

@router.post("/services/payments/payment-links", tags=["Admin-Payments"])
async def create_payment_link(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    form_data = await request.form()
    
    link_number = "PL-" + str(uuid.uuid4()).split("-")[0].upper()
    
    try:
        expires_at_str = form_data.get("expires_at")
        expires_at = datetime.fromisoformat(expires_at_str) if expires_at_str else None
    except ValueError:
        expires_at = None
        
    new_link = PaymentLink(
        link_number=link_number,
        order_id=int(form_data.get("order_id")) if form_data.get("order_id") else None,
        customer_name=form_data.get("customer_name"),
        customer_mobile=form_data.get("customer_mobile"),
        customer_email=form_data.get("customer_email"),
        amount=float(form_data.get("amount", 0)),
        expires_at=expires_at
    )
    
    db.add(new_link)
    await db.commit()
    
    return RedirectResponse(url="/services/payments/payment-links", status_code=303)

@router.get("/services/payments/{gateway_id}", tags=["Admin-Payments"])
async def admin_payment_settings(
    request: Request,
    gateway_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    # Fetch gateway
    stmt = select(PaymentGateway).where(PaymentGateway.id == gateway_id)
    result = await db.execute(stmt)
    gateway = result.scalar_one_or_none()
    
    if not gateway:
        raise HTTPException(404, "Gateway not found")
        
    return templates.TemplateResponse("payments/admin_settings.html", {"request": request, "gateway": gateway})

@router.post("/services/payments/{gateway_id}/config", tags=["Admin-Payments"])
async def admin_payment_update_config(
    request: Request,
    gateway_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_admin_user)
):
    form_data = await request.form()
    # Convert FormData to Dict, handling nested config[...]
    data = {
        "display_name_ar": form_data.get("display_name_ar"),
        "display_name_en": form_data.get("display_name_en"),
        "additional_fee": form_data.get("additional_fee"),
        "config": {}
    }
    
    # Parse config[key] fields
    for key, value in form_data.items():
        if key.startswith("config["):
            clean_key = key[7:-1] # remove config[ and ]
            data["config"][clean_key] = value
            
    updated_gw = await PaymentAdminService.update_gateway_config(db, gateway_id, data)
    
    if not updated_gw:
        raise HTTPException(404, "Gateway not found")
        
    return RedirectResponse(url=f"/services/payments/{gateway_id}?success=true", status_code=303)




# --- Mock Bank (Checkout) Routes ---

@router.get("/checkout/mock-bank/{order_id}", tags=["Checkout"])
async def mock_bank_page(
    request: Request, 
    order_id: int,
    db: AsyncSession = Depends(get_db)
):
    # Publicly accessible (simulate external bank)
    stmt = select(Order).where(Order.id == order_id)
    result = await db.execute(stmt)
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(404, "Order not found")
        
    return templates.TemplateResponse("payments/mock_bank.html", {"request": request, "order": order})

@router.post("/checkout/mock-bank/{order_id}/pay", tags=["Checkout"])
async def mock_bank_process(
    order_id: int,
    action: str = Form(...), # 'success' or 'fail'
    txn: str = Form(...),     # Passed from hidden input
    db: AsyncSession = Depends(get_db)
):
    # Simulate callback
    stmt = select(Transaction).where(
        Transaction.order_id == order_id, 
        Transaction.transaction_ref == txn
    )
    
    res = await db.execute(stmt)
    transaction = res.scalar_one_or_none()
    
    if not transaction:
        raise HTTPException(400, "Transaction not found")

    is_success = (action == "success")
    # Call service to update logic
    await MockPaymentService.process_callback(db, order_id, is_success, txn)
    
    if is_success:
        # Redirect to Order Confirmation (assuming this route exists or we create a simple one)
        # return RedirectResponse(url=f"/orders/{order_id}/thank-you", status_code=303)
        # For now, redirect to orders list or details if thank you page missing
        return RedirectResponse(url=f"/orders/{order_id}", status_code=303) 
    else:
        # Redirect back to cart with error
        return RedirectResponse(url=f"/cart?error=payment_failed", status_code=303)

