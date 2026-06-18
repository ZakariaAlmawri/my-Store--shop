# -*- coding: utf-8 -*-
"""
Async Export Worker
Generates Excel/CSV exports in the background and updates ExportJob status.
"""

import asyncio
import io
import logging
import os
from datetime import datetime
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

EXPORTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "exports")


async def run_export_job(job_id: int) -> None:
    """
    Background task: loads data based on ExportJob.entity_type,
    generates Excel file, saves to disk, and updates the job record.

    Args:
        job_id: The ID of the ExportJob to process.
    """
    from app.core.database import AsyncSessionLocal
    from app.modules.settings.models import ExportJob, AuditLog

    os.makedirs(EXPORTS_DIR, exist_ok=True)

    async with AsyncSessionLocal() as db:
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload

        stmt = select(ExportJob).where(ExportJob.id == job_id)
        result = await db.execute(stmt)
        job = result.scalar_one_or_none()
        if not job:
            logger.error(f"Export job {job_id} not found")
            return

        job.status = "processing"
        await db.commit()

        try:
            import pandas as pd

            data = await _fetch_export_data(db, job.entity_type, job.filters_applied or {})
            df = pd.DataFrame(data)

            filename = f"{job.entity_type}_{job.id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            filepath = os.path.join(EXPORTS_DIR, filename)

            stream = io.BytesIO()
            with pd.ExcelWriter(stream, engine="openpyxl") as writer:
                df.to_excel(writer, index=False, sheet_name=job.entity_type.capitalize())
            stream.seek(0)

            with open(filepath, "wb") as f:
                f.write(stream.getvalue())

            job.status = "done"
            job.file_url = f"/exports/{filename}"
            job.row_count = len(data)
            job.completed_at = datetime.now().isoformat()
            await db.commit()

            # Audit log
            audit = AuditLog(
                action="data_export",
                entity=job.entity_type,
                user_id=job.user_id,
                details={"job_id": job.id, "row_count": len(data), "filters": job.filters_applied},
            )
            db.add(audit)
            await db.commit()

            logger.info(f"Export job {job_id} completed: {len(data)} rows -> {filename}")

        except Exception as e:
            job.status = "failed"
            job.error_message = str(e)[:1000]
            job.completed_at = datetime.now().isoformat()
            await db.commit()
            logger.exception(f"Export job {job_id} failed: {e}")


async def _fetch_export_data(db, entity_type: str, filters: Dict[str, Any]) -> list:
    """
    Fetches data rows for the given entity type using eager loading
    to avoid greenlet/lazy-load issues in async context.

    Args:
        db: AsyncSession instance.
        entity_type: One of 'orders', 'products', 'customers'.
        filters: Optional filter criteria.

    Returns:
        List of dicts suitable for DataFrame construction.
    """
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    if entity_type == "orders":
        from app.modules.sales.models import Order
        from app.modules.customers.models import Customer
        # Use selectinload to eagerly load customer relationship
        stmt = (
            select(Order)
            .options(selectinload(Order.customer))
            .order_by(Order.created_at.desc())
        )
        result = await db.execute(stmt)
        orders = result.scalars().all()
        return [{
            "رقم الطلب": o.id,
            "التاريخ": str(o.created_at),
            "العميل": o.customer.name if o.customer else "-",
            "الحالة": o.status.value if hasattr(o.status, 'value') else str(o.status),
            "الدفع": o.payment_status or "-",
            "المبلغ": o.total_amount,
        } for o in orders]

    elif entity_type == "products":
        from app.modules.catalog.models import Product
        stmt = select(Product).options(selectinload(Product.variants)).order_by(Product.created_at.desc())
        result = await db.execute(stmt)
        products = result.scalars().all()
        return [{
            "المنتج": p.name,
            "SKU": p.variants[0].sku if p.variants else "-",
            "السعر": p.variants[0].price if p.variants else 0,
            "المخزون": sum(v.quantity for v in p.variants),
            "الحالة": p.status,
        } for p in products]

    elif entity_type == "customers":
        from app.modules.customers.models import Customer
        stmt = select(Customer).order_by(Customer.created_at.desc())
        result = await db.execute(stmt)
        customers = result.scalars().all()
        return [{
            "الاسم": c.name,
            "البريد": c.email or "-",
            "الجوال": c.mobile or "-",
            "المدينة": c.city or "-",
            "إجمالي الطلبات": c.total_orders,
            "إجمالي المبالغ": c.total_spent,
        } for c in customers]

    return []
