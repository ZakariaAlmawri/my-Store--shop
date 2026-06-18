from fastapi import APIRouter, Depends, HTTPException, Request, Query
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete
from typing import List, Optional

from app.core.database import get_db
from app.modules.marketing.models import (
    Coupon, Campaign, CampaignStatus, CampaignChannel, 
    MessagingWallet, WalletTransaction, MessageLog, MessageStatus,
    coupon_categories, coupon_products,
    BundleOffer, BundleOfferType,
    bundle_trigger_products, bundle_trigger_categories, bundle_reward_products
)
from app.modules.marketing.schemas import (
    CampaignCreate, CampaignUpdate, CampaignResponse, CampaignStats,
    WalletResponse, TopUpRequest, TopUpResponse,
    WalletTransactionResponse, PackageInfo, ProviderSettingsUpdate,
    CouponCreate, CouponUpdate, CouponResponse,
    BundleOfferCreate, BundleOfferUpdate, BundleOfferResponse
)
from app.modules.marketing.wallet_service import WalletService, PACKAGES
from app.modules.marketing.providers import get_provider
from app.modules.customers.models import CustomerGroup, Customer
from app.modules.auth.models import User
from app.dependencies import get_current_user
from app.core.logger import get_logger

logger = get_logger()
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/api/marketing", tags=["Marketing"])
page_router = APIRouter(prefix="/marketing", tags=["Marketing Pages"])
templates = Jinja2Templates(directory="templates")





# ==================== Wallet API Endpoints ====================

@router.get("/wallet", response_model=WalletResponse)
async def get_wallet(db: AsyncSession = Depends(get_db)):
    """Get wallet balances."""
    service = WalletService(db)
    wallet = await service.get_or_create_wallet()
    return WalletResponse(
        id=wallet.id,
        sms_balance=wallet.sms_balance,
        whatsapp_balance=wallet.whatsapp_balance,
        sms_provider=wallet.sms_provider,
        whatsapp_provider=wallet.whatsapp_provider,
        created_at=wallet.created_at,
        updated_at=wallet.updated_at,
    )


@router.get("/wallet/packages", response_model=List[PackageInfo])
async def get_packages(channel: Optional[str] = Query(None)):
    """Get available top-up packages."""
    packages = []
    for pkg in PACKAGES.values():
        if channel and pkg["channel"] != channel:
            continue
        packages.append(PackageInfo(**pkg))
    return packages


@router.post("/wallet/topup", response_model=TopUpResponse)
async def top_up_wallet(
    request: TopUpRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Purchase a message package and add credits to wallet."""
    service = WalletService(db)
    result = await service.top_up(
        request.channel, 
        request.package_id, 
        request.payment_method, 
        request.payment_token
    )

    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])

    return TopUpResponse(
        success=True,
        message="تم شحن الرصيد بنجاح",
        new_balance=result["new_balance"],
        transaction_id=result["transaction_id"],
        amount=result["amount"],
        cost_sar=result["cost_sar"],
    )


@router.get("/wallet/transactions", response_model=List[WalletTransactionResponse])
async def get_wallet_transactions(
    channel: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
    db: AsyncSession = Depends(get_db)
):
    """Get wallet transaction history."""
    service = WalletService(db)
    transactions = await service.get_transactions(channel=channel, limit=limit)

    return [
        WalletTransactionResponse(
            id=t.id,
            transaction_type=t.transaction_type.value if hasattr(t.transaction_type, 'value') else str(t.transaction_type),
            channel=t.channel.value if hasattr(t.channel, 'value') else str(t.channel),
            amount=t.amount,
            cost_sar=t.cost_sar,
            description=t.description,
            reference_id=t.reference_id,
            balance_after=t.balance_after,
            created_at=t.created_at,
        )
        for t in transactions
    ]


@router.put("/wallet/provider-settings")
async def update_provider_settings(settings: ProviderSettingsUpdate, db: AsyncSession = Depends(get_db)):
    """Update messaging provider settings."""
    service = WalletService(db)
    wallet = await service.get_or_create_wallet()

    if settings.sms_provider is not None:
        wallet.sms_provider = settings.sms_provider
        wallet.sms_provider_config = {
            "api_key": settings.sms_api_key or "",
            "sender_id": settings.sms_sender_id or "",
        }
    if settings.whatsapp_provider is not None:
        wallet.whatsapp_provider = settings.whatsapp_provider
        wallet.whatsapp_provider_config = {
            "api_key": settings.whatsapp_api_key or "",
            "phone_id": settings.whatsapp_phone_id or "",
        }

    await db.commit()
    return {"success": True, "message": "تم تحديث إعدادات المزود بنجاح"}


# ==================== Coupon & Campaign API Endpoints ====================

# ==================== Coupon Endpoints ====================

@router.get("/coupons", response_model=List[CouponResponse])
async def list_coupons(
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 100
):
    """List all coupons with pagination."""
    stmt = select(Coupon).order_by(Coupon.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(stmt)
    coupons = result.scalars().all()
    return coupons

@router.get("/coupons/{coupon_id}", response_model=CouponResponse)
async def get_coupon(coupon_id: int, db: AsyncSession = Depends(get_db)):
    """Get a single coupon by ID with relations."""
    stmt = select(Coupon).where(Coupon.id == coupon_id)
    result = await db.execute(stmt)
    coupon = result.scalar_one_or_none()
    
    if not coupon:
        raise HTTPException(status_code=404, detail="Coupon not found")
        
    # Fetch relations manually for now (until we have proper relationships)
    
    # Categories
    cat_stmt = select(coupon_categories.c.category_id).where(coupon_categories.c.coupon_id == coupon_id)
    cat_result = await db.execute(cat_stmt)
    category_ids = list(cat_result.scalars().all())
    
    # Products
    prod_stmt = select(coupon_products.c.product_id).where(coupon_products.c.coupon_id == coupon_id)
    prod_result = await db.execute(prod_stmt)
    product_ids = list(prod_result.scalars().all())

    # Convert to response
    response = CouponResponse.model_validate(coupon)
    response.category_ids = category_ids
    response.product_ids = product_ids
    
    return response

@router.post("/coupons", response_model=CouponResponse)
async def create_coupon(coupon_data: CouponCreate, db: AsyncSession = Depends(get_db)):
    """Create a new coupon with flexible rules."""
    # Check if code exists
    stmt = select(Coupon).where(Coupon.code == coupon_data.code)
    result = await db.execute(stmt)
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Coupon code already exists")
        
    try:
        # Create Coupon
        coupon = Coupon(
            code=coupon_data.code,
            description=coupon_data.description,
            discount_type=coupon_data.discount_type,
            value=coupon_data.value,
            max_discount_value=coupon_data.max_discount_value,
            free_shipping=coupon_data.free_shipping,
            min_spend=coupon_data.min_spend,
            usage_limit=coupon_data.usage_limit,
            usage_limit_per_user=coupon_data.usage_limit_per_user,
            applicable_to=coupon_data.applicable_to,
            exclude_discounted_products=coupon_data.exclude_discounted_products,
            valid_from=coupon_data.valid_from,
            valid_until=coupon_data.valid_until,
            is_active=coupon_data.is_active,
            sales_channels=coupon_data.sales_channels
        )
        
        db.add(coupon)
        await db.commit()
        await db.refresh(coupon)
        
        # Handle Relations
        if coupon_data.applicable_to == "specific_categories" and coupon_data.category_ids:
            for cat_id in coupon_data.category_ids:
                await db.execute(coupon_categories.insert().values(coupon_id=coupon.id, category_id=cat_id))
                
        if coupon_data.applicable_to == "specific_products" and coupon_data.product_ids:
            for prod_id in coupon_data.product_ids:
                await db.execute(coupon_products.insert().values(coupon_id=coupon.id, product_id=prod_id))
                
        await db.commit()
        
        # Return with empty lists (freshly created)
        response = CouponResponse.model_validate(coupon)
        response.category_ids = coupon_data.category_ids
        response.product_ids = coupon_data.product_ids
        return response
    except Exception as e:
        logger.exception(f"ERROR CREATING COUPON: {e}")
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")

@router.put("/coupons/{coupon_id}", response_model=CouponResponse)
async def update_coupon(coupon_id: int, coupon_data: CouponUpdate, db: AsyncSession = Depends(get_db)):
    """Update an existing coupon."""
    stmt = select(Coupon).where(Coupon.id == coupon_id)
    result = await db.execute(stmt)
    coupon = result.scalar_one_or_none()
    
    if not coupon:
        raise HTTPException(status_code=404, detail="Coupon not found")
        
    # Update fields
    update_data = coupon_data.model_dump(exclude_unset=True, exclude={'product_ids', 'category_ids'})
    for key, value in update_data.items():
        setattr(coupon, key, value)
        
    # Update Relations if provided
    if coupon_data.category_ids is not None:
        # Clear existing
        await db.execute(delete(coupon_categories).where(coupon_categories.c.coupon_id == coupon_id))
        # Add new
        if coupon.applicable_to == "specific_categories":
             for cat_id in coupon_data.category_ids:
                await db.execute(coupon_categories.insert().values(coupon_id=coupon.id, category_id=cat_id))

    if coupon_data.product_ids is not None:
        # Clear existing
        await db.execute(delete(coupon_products).where(coupon_products.c.coupon_id == coupon_id))
        # Add new
        if coupon.applicable_to == "specific_products":
            for prod_id in coupon_data.product_ids:
                await db.execute(coupon_products.insert().values(coupon_id=coupon.id, product_id=prod_id))

    await db.commit()
    await db.refresh(coupon)

    # Fetch updated relations
    cat_stmt = select(coupon_categories.c.category_id).where(coupon_categories.c.coupon_id == coupon_id)
    category_ids = list((await db.execute(cat_stmt)).scalars().all())
    
    prod_stmt = select(coupon_products.c.product_id).where(coupon_products.c.coupon_id == coupon_id)
    product_ids = list((await db.execute(prod_stmt)).scalars().all())

    response = CouponResponse.model_validate(coupon)
    response.category_ids = category_ids
    response.product_ids = product_ids
    return response

@router.delete("/coupons/{coupon_id}")
async def delete_coupon(coupon_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a coupon."""
    stmt = select(Coupon).where(Coupon.id == coupon_id)
    result = await db.execute(stmt)
    coupon = result.scalar_one_or_none()
    
    if not coupon:
        raise HTTPException(status_code=404, detail="Coupon not found")
        
    await db.delete(coupon)
    await db.commit()
    return {"success": True, "message": "Coupon deleted"}

# ==================== Search Proxies ====================

@router.get("/util/search-products")
async def search_products(q: Optional[str] = Query(None), db: AsyncSession = Depends(get_db)):
    """Search products from Catalog module. Returns all products if q is empty."""
    from app.modules.catalog.models import Product
    
    stmt = select(Product.id, Product.name)
    if q and len(q) >= 1:
        stmt = stmt.where(Product.name.ilike(f"%{q}%"))
    stmt = stmt.order_by(Product.name).limit(50)
    
    result = await db.execute(stmt)
    products = result.all()
    
    return [{"id": str(p.id), "name": p.name} for p in products]

@router.get("/util/search-categories")
async def search_categories(q: Optional[str] = Query(None), db: AsyncSession = Depends(get_db)):
    """Search categories from Catalog module. Returns all categories if q is empty."""
    from app.modules.catalog.models import Category
    
    stmt = select(Category.id, Category.name)
    if q and len(q) >= 1:
        stmt = stmt.where(Category.name.ilike(f"%{q}%"))
    stmt = stmt.order_by(Category.name).limit(50)
    
    result = await db.execute(stmt)
    categories = result.all()
    
    return [{"id": str(c.id), "name": c.name} for c in categories]


@router.get("/campaigns", response_model=List[CampaignResponse])
async def list_campaigns(
    db: AsyncSession = Depends(get_db),
    channel: Optional[str] = Query(None, description="Filter by channel: sms, whatsapp, email"),
    status: Optional[str] = Query(None, description="Filter by status"),
    skip: int = 0,
    limit: int = 50
):
    """List all campaigns with optional filtering."""
    stmt = select(Campaign).order_by(Campaign.created_at.desc())
    
    if channel:
        stmt = stmt.where(Campaign.channel == channel)
    if status:
        stmt = stmt.where(Campaign.status == status)
    
    stmt = stmt.offset(skip).limit(limit)
    result = await db.execute(stmt)
    campaigns = result.scalars().all()
    
    # Build response with group names
    response = []
    for campaign in campaigns:
        group_name = None
        if campaign.group_id:
            group_stmt = select(CustomerGroup).where(CustomerGroup.id == campaign.group_id)
            group_result = await db.execute(group_stmt)
            group = group_result.scalar_one_or_none()
            if group:
                group_name = group.name
        
        response.append(CampaignResponse(
            id=campaign.id,
            name=campaign.name,
            channel=campaign.channel.value if hasattr(campaign.channel, 'value') else str(campaign.channel),
            subject=campaign.subject,
            message=campaign.message,
            status=campaign.status.value if hasattr(campaign.status, 'value') else str(campaign.status),
            sent_count=campaign.sent_count,
            cost=campaign.cost or 0.0,
            group_id=campaign.group_id,
            group_name=group_name,
            scheduled_at=campaign.scheduled_at,
            created_at=campaign.created_at,
            updated_at=campaign.updated_at
        ))
    
    return response


@router.get("/campaigns/stats", response_model=CampaignStats)
async def get_campaign_stats(db: AsyncSession = Depends(get_db)):
    """Get campaign statistics for overview section."""
    total_stmt = select(func.count(Campaign.id))
    total_result = await db.execute(total_stmt)
    total = total_result.scalar() or 0
    
    sent_stmt = select(func.count(Campaign.id)).where(Campaign.status == CampaignStatus.SENT)
    sent_result = await db.execute(sent_stmt)
    sent = sent_result.scalar() or 0
    
    draft_stmt = select(func.count(Campaign.id)).where(Campaign.status == CampaignStatus.DRAFT)
    draft_result = await db.execute(draft_stmt)
    draft = draft_result.scalar() or 0
    
    scheduled_stmt = select(func.count(Campaign.id)).where(Campaign.status == CampaignStatus.SCHEDULED)
    scheduled_result = await db.execute(scheduled_stmt)
    scheduled = scheduled_result.scalar() or 0
    
    return CampaignStats(
        total_campaigns=total,
        sent_campaigns=sent,
        draft_campaigns=draft,
        scheduled_campaigns=scheduled
    )


@router.get("/campaigns/{campaign_id}", response_model=CampaignResponse)
async def get_campaign(campaign_id: int, db: AsyncSession = Depends(get_db)):
    """Get a single campaign by ID."""
    stmt = select(Campaign).where(Campaign.id == campaign_id)
    result = await db.execute(stmt)
    campaign = result.scalar_one_or_none()
    
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    group_name = None
    if campaign.group_id:
        group_stmt = select(CustomerGroup).where(CustomerGroup.id == campaign.group_id)
        group_result = await db.execute(group_stmt)
        group = group_result.scalar_one_or_none()
        if group:
            group_name = group.name
    
    return CampaignResponse(
        id=campaign.id,
        name=campaign.name,
        channel=campaign.channel.value if hasattr(campaign.channel, 'value') else str(campaign.channel),
        subject=campaign.subject,
        message=campaign.message,
        status=campaign.status.value if hasattr(campaign.status, 'value') else str(campaign.status),
        sent_count=campaign.sent_count,
        cost=campaign.cost or 0.0,
        group_id=campaign.group_id,
        group_name=group_name,
        scheduled_at=campaign.scheduled_at,
        created_at=campaign.created_at,
        updated_at=campaign.updated_at
    )


@router.post("/campaigns", response_model=CampaignResponse)
async def create_campaign(campaign_data: CampaignCreate, db: AsyncSession = Depends(get_db)):
    """Create a new campaign."""
    if campaign_data.group_id:
        group_stmt = select(CustomerGroup).where(CustomerGroup.id == campaign_data.group_id)
        group_result = await db.execute(group_stmt)
        if not group_result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Customer group not found")
    
    status = CampaignStatus.DRAFT
    if campaign_data.scheduled_at:
        status = CampaignStatus.SCHEDULED
    
    campaign = Campaign(
        name=campaign_data.name,
        channel=CampaignChannel(campaign_data.channel.value),
        subject=campaign_data.subject,
        message=campaign_data.message,
        group_id=campaign_data.group_id,
        scheduled_at=campaign_data.scheduled_at,
        status=status
    )
    
    db.add(campaign)
    await db.commit()
    await db.refresh(campaign)
    
    group_name = None
    if campaign.group_id:
        group_stmt = select(CustomerGroup).where(CustomerGroup.id == campaign.group_id)
        group_result = await db.execute(group_stmt)
        group = group_result.scalar_one_or_none()
        if group:
            group_name = group.name
    
    return CampaignResponse(
        id=campaign.id,
        name=campaign.name,
        channel=campaign.channel.value,
        subject=campaign.subject,
        message=campaign.message,
        status=campaign.status.value,
        sent_count=campaign.sent_count,
        cost=campaign.cost or 0.0,
        group_id=campaign.group_id,
        group_name=group_name,
        scheduled_at=campaign.scheduled_at,
        created_at=campaign.created_at,
        updated_at=campaign.updated_at
    )


@router.put("/campaigns/{campaign_id}", response_model=CampaignResponse)
async def update_campaign(campaign_id: int, campaign_data: CampaignUpdate, db: AsyncSession = Depends(get_db)):
    """Update an existing campaign."""
    stmt = select(Campaign).where(Campaign.id == campaign_id)
    result = await db.execute(stmt)
    campaign = result.scalar_one_or_none()
    
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    if campaign.status not in [CampaignStatus.DRAFT, CampaignStatus.SCHEDULED]:
        raise HTTPException(status_code=400, detail="Cannot edit sent or sending campaigns")
    
    if campaign_data.name is not None:
        campaign.name = campaign_data.name
    if campaign_data.channel is not None:
        campaign.channel = CampaignChannel(campaign_data.channel.value)
    if campaign_data.subject is not None:
        campaign.subject = campaign_data.subject
    if campaign_data.message is not None:
        campaign.message = campaign_data.message
    if campaign_data.group_id is not None:
        campaign.group_id = campaign_data.group_id
    if campaign_data.scheduled_at is not None:
        campaign.scheduled_at = campaign_data.scheduled_at
        campaign.status = CampaignStatus.SCHEDULED
    if campaign_data.status is not None:
        campaign.status = CampaignStatus(campaign_data.status.value)
    
    await db.commit()
    await db.refresh(campaign)
    
    group_name = None
    if campaign.group_id:
        group_stmt = select(CustomerGroup).where(CustomerGroup.id == campaign.group_id)
        group_result = await db.execute(group_stmt)
        group = group_result.scalar_one_or_none()
        if group:
            group_name = group.name
    
    return CampaignResponse(
        id=campaign.id,
        name=campaign.name,
        channel=campaign.channel.value,
        subject=campaign.subject,
        message=campaign.message,
        status=campaign.status.value,
        sent_count=campaign.sent_count,
        cost=campaign.cost or 0.0,
        group_id=campaign.group_id,
        group_name=group_name,
        scheduled_at=campaign.scheduled_at,
        created_at=campaign.created_at,
        updated_at=campaign.updated_at
    )


@router.delete("/campaigns/{campaign_id}")
async def delete_campaign(campaign_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a campaign."""
    stmt = select(Campaign).where(Campaign.id == campaign_id)
    result = await db.execute(stmt)
    campaign = result.scalar_one_or_none()
    
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    await db.delete(campaign)
    await db.commit()
    
    return {"success": True, "message": "Campaign deleted successfully"}


@router.post("/campaigns/{campaign_id}/send")
async def send_campaign(campaign_id: int, db: AsyncSession = Depends(get_db)):
    """
    Send a campaign: check wallet balance, deduct credits, 
    call provider, refund on failure.
    """
    stmt = select(Campaign).where(Campaign.id == campaign_id)
    result = await db.execute(stmt)
    campaign = result.scalar_one_or_none()
    
    if not campaign:
        raise HTTPException(status_code=404, detail="الحملة غير موجودة")
    
    if campaign.status == CampaignStatus.SENT:
        raise HTTPException(status_code=400, detail="الحملة مرسلة بالفعل")
    
    if campaign.status == CampaignStatus.SENDING:
        raise HTTPException(status_code=400, detail="الحملة قيد الإرسال حالياً")

    # Only check wallet for SMS and WhatsApp (not email)
    channel = campaign.channel if hasattr(campaign.channel, 'value') else CampaignChannel(campaign.channel)
    needs_wallet = channel in [CampaignChannel.SMS, CampaignChannel.WHATSAPP]
    
    # Count recipients
    if campaign.group_id:
        count_stmt = select(func.count(Customer.id)).where(Customer.group_id == campaign.group_id)
    else:
        count_stmt = select(func.count(Customer.id))
    count_result = await db.execute(count_stmt)
    recipients_count = count_result.scalar() or 0

    if recipients_count == 0:
        raise HTTPException(status_code=400, detail="لا يوجد مستلمين لهذه الحملة")

    wallet_service = WalletService(db)

    # Step 1: Check and deduct wallet balance
    if needs_wallet:
        deduct_result = await wallet_service.deduct(
            channel=channel,
            amount=recipients_count,
            description=f"حملة: {campaign.name}",
            reference_id=str(campaign.id),
        )
        if not deduct_result["success"]:
            raise HTTPException(status_code=400, detail=deduct_result["error"])

    # Step 2: Mark as sending
    campaign.status = CampaignStatus.SENDING
    await db.commit()

    # Step 3: Send via provider
    try:
        wallet = await wallet_service.get_or_create_wallet()
        
        if channel == CampaignChannel.SMS:
            provider = get_provider(wallet.sms_provider or "mock", wallet.sms_provider_config)
        elif channel == CampaignChannel.WHATSAPP:
            provider = get_provider(wallet.whatsapp_provider or "mock", wallet.whatsapp_provider_config)
        else:
            provider = get_provider("mock")

        # Get recipients
        if campaign.group_id:
            recipients_stmt = select(Customer).where(Customer.group_id == campaign.group_id)
        else:
            recipients_stmt = select(Customer)
        recipients_result = await db.execute(recipients_stmt)
        recipients = recipients_result.scalars().all()

        sent_count = 0
        failed_count = 0

        for customer in recipients:
            phone = customer.phone if hasattr(customer, 'phone') else None
            if not phone:
                continue

            if channel == CampaignChannel.SMS:
                send_result = await provider.send_sms(to=phone, message=campaign.message)
            elif channel == CampaignChannel.WHATSAPP:
                send_result = await provider.send_whatsapp(to=phone, template_name=campaign.message)
            else:
                send_result = {"success": True, "message_id": None}

            # Log each message
            log = MessageLog(
                campaign_id=campaign.id,
                recipient_phone=phone,
                channel=channel,
                status=MessageStatus.SENT if send_result["success"] else MessageStatus.FAILED,
                provider_message_id=send_result.get("message_id"),
                error_message=send_result.get("error"),
                sent_at=datetime.utcnow() if send_result["success"] else None,
            )
            db.add(log)

            if send_result["success"]:
                sent_count += 1
            else:
                failed_count += 1

        # Step 4: Update campaign
        campaign.status = CampaignStatus.SENT
        campaign.sent_count = sent_count
        campaign.cost = sent_count  # 1 credit = 1 message

        # Refund failed messages
        if failed_count > 0 and needs_wallet:
            await wallet_service.refund(
                channel=channel,
                amount=failed_count,
                description=f"استرداد {failed_count} رسالة فاشلة - حملة: {campaign.name}",
                reference_id=str(campaign.id),
            )

        await db.commit()
        await db.refresh(campaign)

        return {
            "success": True,
            "message": f"تم إرسال الحملة إلى {sent_count} مستلم",
            "sent_count": sent_count,
            "failed_count": failed_count,
        }

    except Exception as e:
        # Refund all on total failure
        if needs_wallet:
            await wallet_service.refund(
                channel=channel,
                amount=recipients_count,
                description=f"استرداد كامل - فشل إرسال حملة: {campaign.name}",
                reference_id=str(campaign.id),
            )
        campaign.status = CampaignStatus.FAILED
        await db.commit()
        raise HTTPException(status_code=500, detail=f"فشل في الإرسال: {str(e)}")


@router.get("/customer-groups")
async def get_customer_groups(db: AsyncSession = Depends(get_db)):
    """Get all customer groups for targeting."""
    stmt = select(CustomerGroup).order_by(CustomerGroup.name)
    result = await db.execute(stmt)
    groups = result.scalars().all()
    
    response = []
    for group in groups:
        count_stmt = select(func.count(Customer.id)).where(Customer.group_id == group.id)
        count_result = await db.execute(count_stmt)
        customer_count = count_result.scalar() or 0
        
        response.append({
            "id": group.id,
            "name": group.name,
            "customer_count": customer_count
        })
    
    return response


# ==================== HTML Page Routes ====================

@page_router.get("/messaging", response_class=HTMLResponse)
async def messaging_dashboard_page(request: Request, db: AsyncSession = Depends(get_db)):
    """Render the messaging & wallet dashboard page."""
    wallet_service = WalletService(db)
    wallet = await wallet_service.get_or_create_wallet()
    transactions = await wallet_service.get_transactions(limit=20)

    return templates.TemplateResponse(
        "marketing/messaging.html",
        {
            "request": request,
            "wallet": wallet,
            "transactions": transactions,
            "sms_packages": [p for p in PACKAGES.values() if p["channel"] == "sms"],
            "wa_packages": [p for p in PACKAGES.values() if p["channel"] == "whatsapp"],
        }
    )


@page_router.get("/campaigns", response_class=HTMLResponse)
async def campaigns_list_page(request: Request, db: AsyncSession = Depends(get_db)):
    """Render campaigns list page."""
    stmt = select(Campaign).order_by(Campaign.created_at.desc())
    result = await db.execute(stmt)
    campaigns = result.scalars().all()
    
    total_stmt = select(func.count(Campaign.id))
    total_result = await db.execute(total_stmt)
    total = total_result.scalar() or 0
    
    sent_stmt = select(func.count(Campaign.id)).where(Campaign.status == CampaignStatus.SENT)
    sent_result = await db.execute(sent_stmt)
    sent = sent_result.scalar() or 0
    
    groups_stmt = select(CustomerGroup)
    groups_result = await db.execute(groups_stmt)
    groups = groups_result.scalars().all()

    # Get wallet balances for stats cards
    wallet_service = WalletService(db)
    wallet = await wallet_service.get_or_create_wallet()
    
    return templates.TemplateResponse(
        "marketing/campaigns/list.html",
        {
            "request": request,
            "campaigns": campaigns,
            "groups": groups,
            "wallet": wallet,
            "stats": {
                "total": total,
                "sent": sent
            }
        }
    )


@page_router.get("/campaigns/create", response_class=HTMLResponse)
async def campaign_create_page(request: Request, db: AsyncSession = Depends(get_db)):
    """Render campaign create page."""
    groups_stmt = select(CustomerGroup)
    groups_result = await db.execute(groups_stmt)
    groups = groups_result.scalars().all()
    
    return templates.TemplateResponse(
        "marketing/campaigns/create.html",
        {
            "request": request,
            "groups": groups,
            "campaign": None
        }
    )


@page_router.get("/campaigns/{campaign_id}/edit", response_class=HTMLResponse)
async def campaign_edit_page(request: Request, campaign_id: int, db: AsyncSession = Depends(get_db)):
    """Render campaign edit page."""
    stmt = select(Campaign).where(Campaign.id == campaign_id)
    result = await db.execute(stmt)
    campaign = result.scalar_one_or_none()
    
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    groups_stmt = select(CustomerGroup)
    groups_result = await db.execute(groups_stmt)
    groups = groups_result.scalars().all()
    
    return templates.TemplateResponse(
        "marketing/campaigns/create.html",
        {
            "request": request,
            "groups": groups,
            "campaign": campaign
        }
    )


@page_router.get("/coupons", response_class=HTMLResponse)
async def coupons_list_page(request: Request):
    """Render coupons list page."""
    return templates.TemplateResponse(
        "marketing/coupons/list.html",
        {"request": request}
    )

@page_router.get("/coupons/create", response_class=HTMLResponse)
async def coupon_create_page(request: Request):
    """Render coupon create page."""
    return templates.TemplateResponse(
        "marketing/coupons/create.html",
        {
            "request": request,
            "campaign": None # Reusing same template variable name for consistency or if we need to pass data
        }
    )

@page_router.get("/coupons/{coupon_id}/edit", response_class=HTMLResponse)
async def coupon_edit_page(request: Request, coupon_id: int, db: AsyncSession = Depends(get_db)):
    """Render coupon edit page."""
    stmt = select(Coupon).where(Coupon.id == coupon_id)
    result = await db.execute(stmt)
    coupon = result.scalar_one_or_none()
    
    if not coupon:
        raise HTTPException(status_code=404, detail="Coupon not found")
        
    # Get relations to pass to template if needed, 
    # though JS fetches them. But for edit mode, we might want to pass basic object.
    
    return templates.TemplateResponse(
        "marketing/coupons/create.html",
        {
            "request": request,
            "campaign": coupon # Passing as 'campaign' to match the variable check in template: {% if campaign %}...
        }
    )


# ==================== Bundle Offer API Endpoints ====================

@router.get("/bundles", response_model=List[BundleOfferResponse])
async def list_bundles(db: AsyncSession = Depends(get_db), skip: int = 0, limit: int = 100):
    """List all bundle offers."""
    stmt = select(BundleOffer).order_by(BundleOffer.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(stmt)
    bundles = result.scalars().all()

    responses = []
    for b in bundles:
        # Fetch relations
        tp = list((await db.execute(select(bundle_trigger_products.c.product_id).where(bundle_trigger_products.c.bundle_id == b.id))).scalars().all())
        tc = list((await db.execute(select(bundle_trigger_categories.c.category_id).where(bundle_trigger_categories.c.bundle_id == b.id))).scalars().all())
        rp = list((await db.execute(select(bundle_reward_products.c.product_id).where(bundle_reward_products.c.bundle_id == b.id))).scalars().all())

        resp = BundleOfferResponse.model_validate(b)
        resp.trigger_product_ids = tp
        resp.trigger_category_ids = tc
        resp.reward_product_ids = rp
        responses.append(resp)
    return responses


@router.get("/bundles/{bundle_id}", response_model=BundleOfferResponse)
async def get_bundle(bundle_id: int, db: AsyncSession = Depends(get_db)):
    """Get a single bundle offer by ID."""
    stmt = select(BundleOffer).where(BundleOffer.id == bundle_id)
    result = await db.execute(stmt)
    bundle = result.scalar_one_or_none()
    if not bundle:
        raise HTTPException(status_code=404, detail="Bundle offer not found")

    tp = list((await db.execute(select(bundle_trigger_products.c.product_id).where(bundle_trigger_products.c.bundle_id == bundle_id))).scalars().all())
    tc = list((await db.execute(select(bundle_trigger_categories.c.category_id).where(bundle_trigger_categories.c.bundle_id == bundle_id))).scalars().all())
    rp = list((await db.execute(select(bundle_reward_products.c.product_id).where(bundle_reward_products.c.bundle_id == bundle_id))).scalars().all())

    resp = BundleOfferResponse.model_validate(bundle)
    resp.trigger_product_ids = tp
    resp.trigger_category_ids = tc
    resp.reward_product_ids = rp
    return resp


@router.post("/bundles", response_model=BundleOfferResponse)
async def create_bundle(data: BundleOfferCreate, db: AsyncSession = Depends(get_db)):
    """Create a new bundle offer."""
    try:
        bundle = BundleOffer(
            name_ar=data.name_ar,
            name_en=data.name_en,
            description_ar=data.description_ar,
            description_en=data.description_en,
            offer_type=BundleOfferType(data.offer_type),
            discount_value=data.discount_value,
            valid_from=data.valid_from,
            valid_until=data.valid_until,
            is_active=data.is_active,
            trigger_type=data.trigger_type,
            trigger_quantity=data.trigger_quantity,
            reward_quantity=data.reward_quantity,
            exclude_discounted=data.exclude_discounted,
            usage_limit=data.usage_limit,
            usage_limit_per_user=data.usage_limit_per_user,
            sales_channels=data.sales_channels,
        )
        db.add(bundle)
        await db.commit()
        await db.refresh(bundle)

        # Insert relations
        for pid in data.trigger_product_ids:
            await db.execute(bundle_trigger_products.insert().values(bundle_id=bundle.id, product_id=pid))
        for cid in data.trigger_category_ids:
            await db.execute(bundle_trigger_categories.insert().values(bundle_id=bundle.id, category_id=cid))
        for pid in data.reward_product_ids:
            await db.execute(bundle_reward_products.insert().values(bundle_id=bundle.id, product_id=pid))
        await db.commit()

        resp = BundleOfferResponse.model_validate(bundle)
        resp.trigger_product_ids = data.trigger_product_ids
        resp.trigger_category_ids = data.trigger_category_ids
        resp.reward_product_ids = data.reward_product_ids
        return resp
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")


@router.put("/bundles/{bundle_id}", response_model=BundleOfferResponse)
async def update_bundle(bundle_id: int, data: BundleOfferUpdate, db: AsyncSession = Depends(get_db)):
    """Update an existing bundle offer."""
    stmt = select(BundleOffer).where(BundleOffer.id == bundle_id)
    result = await db.execute(stmt)
    bundle = result.scalar_one_or_none()
    if not bundle:
        raise HTTPException(status_code=404, detail="Bundle offer not found")

    update_data = data.model_dump(exclude_unset=True, exclude={'trigger_product_ids', 'trigger_category_ids', 'reward_product_ids'})
    if 'offer_type' in update_data and update_data['offer_type']:
        update_data['offer_type'] = BundleOfferType(update_data['offer_type'])
    for key, value in update_data.items():
        setattr(bundle, key, value)

    # Update relations if provided
    if data.trigger_product_ids is not None:
        await db.execute(delete(bundle_trigger_products).where(bundle_trigger_products.c.bundle_id == bundle_id))
        for pid in data.trigger_product_ids:
            await db.execute(bundle_trigger_products.insert().values(bundle_id=bundle.id, product_id=pid))
    if data.trigger_category_ids is not None:
        await db.execute(delete(bundle_trigger_categories).where(bundle_trigger_categories.c.bundle_id == bundle_id))
        for cid in data.trigger_category_ids:
            await db.execute(bundle_trigger_categories.insert().values(bundle_id=bundle.id, category_id=cid))
    if data.reward_product_ids is not None:
        await db.execute(delete(bundle_reward_products).where(bundle_reward_products.c.bundle_id == bundle_id))
        for pid in data.reward_product_ids:
            await db.execute(bundle_reward_products.insert().values(bundle_id=bundle.id, product_id=pid))

    await db.commit()
    await db.refresh(bundle)

    tp = list((await db.execute(select(bundle_trigger_products.c.product_id).where(bundle_trigger_products.c.bundle_id == bundle_id))).scalars().all())
    tc = list((await db.execute(select(bundle_trigger_categories.c.category_id).where(bundle_trigger_categories.c.bundle_id == bundle_id))).scalars().all())
    rp = list((await db.execute(select(bundle_reward_products.c.product_id).where(bundle_reward_products.c.bundle_id == bundle_id))).scalars().all())

    resp = BundleOfferResponse.model_validate(bundle)
    resp.trigger_product_ids = tp
    resp.trigger_category_ids = tc
    resp.reward_product_ids = rp
    return resp


@router.delete("/bundles/{bundle_id}")
async def delete_bundle(bundle_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a bundle offer."""
    stmt = select(BundleOffer).where(BundleOffer.id == bundle_id)
    result = await db.execute(stmt)
    bundle = result.scalar_one_or_none()
    if not bundle:
        raise HTTPException(status_code=404, detail="Bundle offer not found")
    await db.delete(bundle)
    await db.commit()
    return {"success": True, "message": "Bundle offer deleted"}


# ==================== Bundle Offer Page Routes ====================

@page_router.get("/bundles", response_class=HTMLResponse)
async def bundles_list_page(request: Request):
    """Render bundles list page."""
    return templates.TemplateResponse("marketing/bundles/list.html", {"request": request})

@page_router.get("/bundles/create", response_class=HTMLResponse)
async def bundle_create_page(request: Request):
    """Render bundle create page."""
    return templates.TemplateResponse("marketing/bundles/create.html", {"request": request, "bundle": None})

@page_router.get("/bundles/{bundle_id}/edit", response_class=HTMLResponse)
async def bundle_edit_page(request: Request, bundle_id: int, db: AsyncSession = Depends(get_db)):
    """Render bundle edit page."""
    stmt = select(BundleOffer).where(BundleOffer.id == bundle_id)
    result = await db.execute(stmt)
    bundle = result.scalar_one_or_none()
    if not bundle:
        raise HTTPException(status_code=404, detail="Bundle offer not found")
    return templates.TemplateResponse("marketing/bundles/create.html", {"request": request, "bundle": bundle})
