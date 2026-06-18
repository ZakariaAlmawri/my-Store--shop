from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.dependencies import get_current_user
from app.modules.auth.models import User, UserRole
from app.modules.sales.models import Order, OrderItem
from app.modules.settings.models import StoreSettings, InvoiceConfig
from app.modules.catalog.models import ProductVariant, Product
from app.modules.invoices.generator import InvoicePDFGenerator
from app.core.logger import get_logger

logger = get_logger()

router = APIRouter(tags=["Invoices"])

@router.get("/api/invoices/{order_id}/pdf")
async def download_invoice_pdf(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Fetch Order with variants
    stmt = select(Order).where(Order.id == order_id).options(
        selectinload(Order.items).joinedload(OrderItem.variant).joinedload(ProductVariant.product)
    )
    result = await db.execute(stmt)
    order = result.unique().scalar_one_or_none()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
        
    # Permission Check
    if current_user.role != UserRole.ADMIN and order.customer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view this invoice")
        
    # Fetch Settings and Config
    store_settings = (await db.execute(select(StoreSettings).limit(1))).scalar_one_or_none() or StoreSettings()
    invoice_config = (await db.execute(select(InvoiceConfig).limit(1))).scalar_one_or_none() or InvoiceConfig()
    
    generator = InvoicePDFGenerator(order, store_settings, invoice_config)
    
    try:
        pdf_bytes = generator.generate()
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=invoice_{order.id}.pdf"
            }
        )
    except Exception as e:
        logger.error(f"Error generating PDF: {e}")
        raise HTTPException(status_code=500, detail="Error generating invoice PDF")

@router.get("/api/invoices/{order_id}/preview")
async def preview_invoice_pdf(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Fetch same as above, but return inline PDF
    stmt = select(Order).where(Order.id == order_id).options(
        selectinload(Order.items).joinedload(OrderItem.variant).joinedload(ProductVariant.product)
    )
    result = await db.execute(stmt)
    order = result.unique().scalar_one_or_none()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
        
    if current_user.role != UserRole.ADMIN and order.customer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view this invoice")
        
    store_settings = (await db.execute(select(StoreSettings).limit(1))).scalar_one_or_none() or StoreSettings()
    invoice_config = (await db.execute(select(InvoiceConfig).limit(1))).scalar_one_or_none() or InvoiceConfig()
    
    generator = InvoicePDFGenerator(order, store_settings, invoice_config)
    
    try:
        pdf_bytes = generator.generate()
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"inline; filename=invoice_{order.id}.pdf"
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail="Error generating invoice PDF")
