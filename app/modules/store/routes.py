import os
import json
import re
import shutil
from typing import Optional
from datetime import datetime
from app.core.logger import get_logger

logger = get_logger()

from fastapi import APIRouter, Request, Depends, HTTPException, UploadFile, File, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update

from app.core.database import get_db
from app.modules.store.models import LandingPage, LandingPageStatus, LandingTemplate, TemplatePricing, StaticPage, FAQ
from app.modules.settings.models import CustomFieldValue, CustomEntity
from app.modules.store.schemas import (
    LandingPageCreate, LandingPageUpdate, LandingPageResponse,
    SlugCheckRequest, SlugCheckResponse, TemplateUploadResponse,
    StaticPageCreate, StaticPageUpdate, StaticPageResponse,
    FAQCreate, FAQUpdate, FAQResponse, FAQReorderRequest
)

templates = Jinja2Templates(directory="templates")

page_router = APIRouter(prefix="/store", tags=["Store Pages"])
router = APIRouter(prefix="/api/store", tags=["Store API"])
root_router = APIRouter(tags=["Store Root"])


# ═══════════════════════════════════════════════════════════════════════════
# Mock Landing-Page Templates (seeded data — eventually from DB)
# ═══════════════════════════════════════════════════════════════════════════
MOCK_LP_TEMPLATES = [
    {
        "id": 1, "name_ar": "عروض اليوم الوطني", "name_en": "National Day Offers",
        "pricing": "free", "price": None,
        "category": "events", "installs": 2340, "rating": 4.8,
        "thumbnail_gradient": "linear-gradient(135deg, #065f46 0%, #059669 50%, #34d399 100%)",
        "description": "قالب جاهز لعروض اليوم الوطني مع تصميم احترافي",
        "html_skeleton": "<section class='lp-hero'><h1>{{hero_title}}</h1><p>{{hero_subtitle}}</p></section><section class='lp-products'>{{products}}</section>",
        "default_content": {"hero_title": "عروض اليوم الوطني", "hero_subtitle": "خصومات تصل إلى 50%", "hero_image": "", "body_html": ""},
    },
    {
        "id": 2, "name_ar": "تخفيضات الجمعة البيضاء", "name_en": "White Friday Sale",
        "pricing": "paid", "price": 350.0,
        "category": "sales", "installs": 1870, "rating": 4.9,
        "thumbnail_gradient": "linear-gradient(135deg, #1e1b4b 0%, #4338ca 50%, #818cf8 100%)",
        "description": "قالب متطور لحملات الجمعة البيضاء مع عداد تنازلي",
        "html_skeleton": "<section class='lp-hero countdown'><h1>{{hero_title}}</h1></section>",
        "default_content": {"hero_title": "الجمعة البيضاء", "hero_subtitle": "أقوى العروض", "hero_image": "", "body_html": ""},
    },
    {
        "id": 3, "name_ar": "إطلاق منتج جديد", "name_en": "New Product Launch",
        "pricing": "paid", "price": 500.0,
        "category": "products", "installs": 1250, "rating": 4.7,
        "thumbnail_gradient": "linear-gradient(135deg, #7c2d12 0%, #ea580c 50%, #fb923c 100%)",
        "description": "قالب احترافي لإطلاق منتج جديد مع معرض صور متحرك",
        "html_skeleton": "<section class='lp-hero'><h1>{{hero_title}}</h1></section><section class='lp-gallery'>{{gallery}}</section>",
        "default_content": {"hero_title": "منتج جديد", "hero_subtitle": "اكتشف الآن", "hero_image": "", "body_html": ""},
    },
    {
        "id": 4, "name_ar": "صفحة عامة بسيطة", "name_en": "Simple General Page",
        "pricing": "free", "price": None,
        "category": "general", "installs": 4200, "rating": 4.5,
        "thumbnail_gradient": "linear-gradient(135deg, #0f172a 0%, #334155 50%, #94a3b8 100%)",
        "description": "قالب مجاني بسيط يناسب أي نوع من صفحات الهبوط",
        "html_skeleton": "<section class='lp-hero'><h1>{{hero_title}}</h1><p>{{hero_subtitle}}</p></section>",
        "default_content": {"hero_title": "مرحباً", "hero_subtitle": "اكتشف عروضنا المميزة", "hero_image": "", "body_html": ""},
    },
    {
        "id": 5, "name_ar": "رمضان كريم", "name_en": "Ramadan Offers",
        "pricing": "paid", "price": 280.0,
        "category": "events", "installs": 3100, "rating": 4.8,
        "thumbnail_gradient": "linear-gradient(135deg, #4a044e 0%, #86198f 50%, #d946ef 100%)",
        "description": "قالب خاص بعروض رمضان مع تصاميم إسلامية مميزة",
        "html_skeleton": "<section class='lp-hero ramadan'><h1>{{hero_title}}</h1></section>",
        "default_content": {"hero_title": "رمضان كريم", "hero_subtitle": "عروض رمضانية لا تُفوّت", "hero_image": "", "body_html": ""},
    },
    {
        "id": 6, "name_ar": "العودة للمدارس", "name_en": "Back to School",
        "pricing": "free", "price": None,
        "category": "events", "installs": 1580, "rating": 4.3,
        "thumbnail_gradient": "linear-gradient(135deg, #0c4a6e 0%, #0284c7 50%, #38bdf8 100%)",
        "description": "قالب مجاني لعروض العودة للمدارس بتصميم مرح",
        "html_skeleton": "<section class='lp-hero'><h1>{{hero_title}}</h1></section>",
        "default_content": {"hero_title": "عروض العودة للمدارس", "hero_subtitle": "كل ما يحتاجه طفلك", "hero_image": "", "body_html": ""},
    },
]


# ═══════════════════════════════════════════════════════════════════════════
# LANDING PAGE  ─  API  Endpoints
# ═══════════════════════════════════════════════════════════════════════════

@router.post("/landing-pages", response_model=LandingPageResponse)
async def create_landing_page(data: LandingPageCreate, db: AsyncSession = Depends(get_db)):
    """Create a new landing page (final wizard save)."""
    # Check slug uniqueness
    existing = await db.execute(select(LandingPage).where(LandingPage.slug == data.slug))
    if existing.scalar_one_or_none():
        raise HTTPException(400, f"الرابط '{data.slug}' مستخدم بالفعل")

    page = LandingPage(
        title=data.title,
        slug=data.slug,
        seo_title_ar=data.seo_title_ar,
        seo_title_en=data.seo_title_en,
        seo_desc_ar=data.seo_desc_ar,
        seo_desc_en=data.seo_desc_en,
        product_id=data.product_id,
        product_name=data.product_name,
        template_id=data.template_id,
        template_name=data.template_name,
        content=data.content,
        status=LandingPageStatus.PUBLISHED if data.status == "published" else LandingPageStatus.DRAFT,
        published_at=func.now() if data.status == "published" else None,
    )
    db.add(page)
    await db.commit()
    await db.refresh(page)
    return page


@router.get("/landing-pages")
async def list_landing_pages(db: AsyncSession = Depends(get_db)):
    """List all landing pages."""
    result = await db.execute(
        select(LandingPage).order_by(LandingPage.created_at.desc())
    )
    pages = result.scalars().all()
    return [
        {
            "id": p.id, "title": p.title, "slug": p.slug,
            "status": p.status.value if hasattr(p.status, 'value') else p.status,
            "template_name": p.template_name, "product_name": p.product_name,
            "views_count": p.views_count,
            "published_at": p.published_at.isoformat() if p.published_at else None,
            "created_at": p.created_at.isoformat() if p.created_at else None,
        }
        for p in pages
    ]


@router.get("/landing-pages/{page_id}")
async def get_landing_page(page_id: int, db: AsyncSession = Depends(get_db)):
    """Get a single landing page."""
    result = await db.execute(select(LandingPage).where(LandingPage.id == page_id))
    page = result.scalar_one_or_none()
    if not page:
        raise HTTPException(404, "الصفحة غير موجودة")
    return page


@router.put("/landing-pages/{page_id}", response_model=LandingPageResponse)
async def update_landing_page(page_id: int, data: LandingPageUpdate, db: AsyncSession = Depends(get_db)):
    """Update a landing page."""
    result = await db.execute(select(LandingPage).where(LandingPage.id == page_id))
    page = result.scalar_one_or_none()
    if not page:
        raise HTTPException(404, "الصفحة غير موجودة")

    update_data = data.model_dump(exclude_unset=True)

    if "slug" in update_data and update_data["slug"] != page.slug:
        existing = await db.execute(
            select(LandingPage).where(LandingPage.slug == update_data["slug"])
        )
        if existing.scalar_one_or_none():
            raise HTTPException(400, f"الرابط '{update_data['slug']}' مستخدم بالفعل")

    if "status" in update_data:
        if update_data["status"] == "published":
            update_data["status"] = LandingPageStatus.PUBLISHED
            if not page.published_at:
                update_data["published_at"] = func.now()
        elif update_data["status"] == "draft":
            update_data["status"] = LandingPageStatus.DRAFT
        elif update_data["status"] == "archived":
            update_data["status"] = LandingPageStatus.ARCHIVED

    for key, value in update_data.items():
        setattr(page, key, value)

    await db.commit()
    await db.refresh(page)
    return page


@router.delete("/landing-pages/{page_id}")
async def delete_landing_page(page_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a landing page."""
    result = await db.execute(select(LandingPage).where(LandingPage.id == page_id))
    page = result.scalar_one_or_none()
    if not page:
        raise HTTPException(404, "الصفحة غير موجودة")
    await db.delete(page)
    await db.commit()
    return {"success": True, "message": "تم حذف الصفحة بنجاح"}


@router.post("/landing-pages/check-slug", response_model=SlugCheckResponse)
async def check_slug(data: SlugCheckRequest, db: AsyncSession = Depends(get_db)):
    """Check slug availability."""
    slug = re.sub(r'[^a-z0-9-]', '', data.slug.lower().replace(' ', '-'))
    result = await db.execute(select(LandingPage).where(LandingPage.slug == slug))
    existing = result.scalar_one_or_none()
    suggestion = None
    if existing:
        suggestion = f"{slug}-{int(datetime.now().timestamp()) % 10000}"
    return SlugCheckResponse(available=not existing, slug=slug, suggestion=suggestion)


@router.get("/landing-templates")
async def list_landing_templates():
    """List available landing page templates."""
    return MOCK_LP_TEMPLATES


@router.post("/landing-themes/upload", response_model=TemplateUploadResponse)
async def upload_custom_template(
    name_ar: str = Form(...),
    name_en: str = Form(""),
    file: UploadFile = File(...),
):
    """Upload a custom landing page template (ZIP)."""
    if not file.filename.endswith('.zip'):
        raise HTTPException(400, "يجب أن يكون الملف بصيغة ZIP")
    if file.size and file.size > 10 * 1024 * 1024:
        raise HTTPException(400, "حجم الملف يتجاوز 10 ميجابايت")

    # Save to uploads directory
    upload_dir = os.path.join("static", "uploads", "landing-templates")
    os.makedirs(upload_dir, exist_ok=True)
    filepath = os.path.join(upload_dir, file.filename)

    with open(filepath, "wb") as f:
        content = await file.read()
        f.write(content)

    return TemplateUploadResponse(
        success=True,
        template_id=999,
        message=f"تم رفع القالب '{name_ar}' بنجاح"
    )


# ═══════════════════════════════════════════════════════════════════════════
# Product & Category helpers (for the wizard product-picker modal)
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/products")
async def search_products_for_lp(
    q: Optional[str] = None,
    category_id: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """Search products with optional text + category filter."""
    from app.modules.catalog.models import Product

    stmt = select(Product.id, Product.name, Product.category_id)
    if q and len(q) >= 1:
        stmt = stmt.where(Product.name.ilike(f"%{q}%"))
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)
    stmt = stmt.order_by(Product.name).limit(80)

    result = await db.execute(stmt)
    products = result.all()
    return [{"id": str(p.id), "name": p.name, "category_id": str(p.category_id) if p.category_id else None} for p in products]


@router.get("/categories")
async def list_categories_for_lp(db: AsyncSession = Depends(get_db)):
    """List all product categories."""
    from app.modules.catalog.models import Category

    stmt = select(Category.id, Category.name).order_by(Category.name)
    result = await db.execute(stmt)
    categories = result.all()
    return [{"id": str(c.id), "name": c.name} for c in categories]


# ═══════════════════════════════════════════════════════════════════════════
# LANDING PAGE  ─  HTML Page Routes
# ═══════════════════════════════════════════════════════════════════════════

@page_router.get("/landing-pages")
async def landing_pages_index(request: Request, db: AsyncSession = Depends(get_db)):
    """Landing pages index — shows empty state or list of pages."""
    result = await db.execute(
        select(LandingPage).order_by(LandingPage.created_at.desc())
    )
    pages = result.scalars().all()
    return templates.TemplateResponse(
        "store/landing_pages/index.html",
        {"request": request, "pages": pages, "templates_list": MOCK_LP_TEMPLATES},
    )


@page_router.get("/landing-pages/create")
async def landing_pages_create(request: Request):
    """3-step wizard for creating a landing page."""
    return templates.TemplateResponse(
        "store/landing_pages/create.html",
        {"request": request, "lp_templates": MOCK_LP_TEMPLATES},
    )


# ═══════════════════════════════════════════════════════════════════════════
# PUBLIC PAGE ROUTE — serves published landing pages
# ═══════════════════════════════════════════════════════════════════════════

@page_router.get("/p/{slug}", response_class=HTMLResponse)
async def serve_public_landing_page(slug: str, request: Request, db: AsyncSession = Depends(get_db)):
    """Serve a published landing page by its slug."""
    result = await db.execute(
        select(LandingPage).where(LandingPage.slug == slug, LandingPage.status == LandingPageStatus.PUBLISHED)
    )
    page = result.scalar_one_or_none()
    if not page:
        raise HTTPException(404, "الصفحة غير موجودة")

    # Increment view counter
    page.views_count += 1
    await db.commit()

    return templates.TemplateResponse(
        "store/landing_pages/public.html",
        {"request": request, "page": page},
    )



# ── Mock Theme Data ────────────────────────────────────────────────────────
MOCK_THEMES = [
    {
        "id": 1,
        "name": "المثالي",
        "version": "1.0.0",
        "is_active": True,
        "pricing": "free",
        "price": None,
        "original_price": None,
        "description": "التصميم المفعّل حالياً في متجرك. ثيم عصري ومتجاوب يدعم جميع الأجهزة مع أداء ممتاز وتجربة مستخدم سلسة.",
        "updated_at": "02-02-2026",
        "thumbnail": None,
        "thumbnail_gradient": "linear-gradient(135deg, #0f172a 0%, #1e3a5f 50%, #0ea5e9 100%)",
    },
    {
        "id": 2,
        "name": "لوكس",
        "version": "2.1.0",
        "is_active": False,
        "pricing": "paid",
        "price": "1,150.00",
        "original_price": "2,875.00",
        "description": "ثيم فاخر للعلامات التجارية الراقية",
        "updated_at": "15-01-2026",
        "thumbnail": None,
        "thumbnail_gradient": "linear-gradient(135deg, #1a1a2e 0%, #432371 50%, #a855f7 100%)",
    },
    {
        "id": 3,
        "name": "الأصايل",
        "version": "1.3.0",
        "is_active": False,
        "pricing": "paid",
        "price": "805.00",
        "original_price": "1,150.00",
        "description": "ثيم بطابع تراثي عربي أصيل",
        "updated_at": "10-01-2026",
        "thumbnail": None,
        "thumbnail_gradient": "linear-gradient(135deg, #7c2d12 0%, #c2410c 50%, #fb923c 100%)",
    },
    {
        "id": 4,
        "name": "ستايلي",
        "version": "1.0.2",
        "is_active": False,
        "pricing": "trial",
        "price": "690.00",
        "original_price": None,
        "description": "ثيم أنيق لمتاجر الأزياء والموضة",
        "updated_at": "20-01-2026",
        "thumbnail": None,
        "thumbnail_gradient": "linear-gradient(135deg, #831843 0%, #be185d 50%, #f472b6 100%)",
    },
    {
        "id": 5,
        "name": "تيم غلو",
        "version": "3.0.0",
        "is_active": False,
        "pricing": "free",
        "price": None,
        "original_price": None,
        "description": "ثيم مجاني وبسيط للمتاجر الجديدة",
        "updated_at": "05-02-2026",
        "thumbnail": None,
        "thumbnail_gradient": "linear-gradient(135deg, #064e3b 0%, #059669 50%, #34d399 100%)",
    },
]


# ── Themes page (custom handler with data) ─────────────────────────────────
@page_router.get("/themes")
async def store_themes_page(request: Request):
    active_theme = next((t for t in MOCK_THEMES if t["is_active"]), None)
    installed_themes = [t for t in MOCK_THEMES if not t["is_active"]]
    return templates.TemplateResponse(
        "store/themes.html",
        {
            "request": request,
            "active_theme": active_theme,
            "installed_themes": installed_themes,
        },
    )


# ── Store Identity ─────────────────────────────────────────────────────────
from PIL import Image
import io
from app.modules.settings.models import StoreSettings, MenuItem

@page_router.get("/identity")
async def store_identity_page(request: Request, db: AsyncSession = Depends(get_db)):
    """Render the store identity settings page."""
    # Get or create settings
    result = await db.execute(select(StoreSettings).limit(1))
    settings = result.scalar_one_or_none()
    if not settings:
        settings = StoreSettings()
        db.add(settings)
        await db.commit()
        await db.refresh(settings)
    
    return templates.TemplateResponse(
        "store/identity.html",
        {"request": request, "settings": settings},
    )


@page_router.get("/menu")
async def store_menu_page(request: Request, db: AsyncSession = Depends(get_db)):
    """Render the store meanu builder page."""
    # Get or create settings
    result = await db.execute(select(StoreSettings).limit(1))
    settings = result.scalar_one_or_none()
    if not settings:
        settings = StoreSettings()
        db.add(settings)
        await db.commit()
    
    # Get Menu Items
    items_result = await db.execute(select(MenuItem).order_by(MenuItem.sort_order))
    items = items_result.scalars().all()
    
    return templates.TemplateResponse(
        "store/menu.html",
        {"request": request, "settings": settings, "menu_items": items},
    )


@router.post("/brand/upload")
async def upload_brand_asset(
    file: UploadFile = File(...),
    type: str = Form(...), # logo_ar, logo_en, favicon, cover
):
    """Upload and optimize brand assets."""
    try:
        # Validate file type
        if not file.content_type.startswith("image/"):
            raise HTTPException(400, "File must be an image")
            
        # Create directory if not exists
        upload_dir = "static/uploads/brand"
        os.makedirs(upload_dir, exist_ok=True)
        
        # Generate filename
        ext = file.filename.split(".")[-1]
        filename = f"{type}_{int(datetime.now().timestamp())}.{ext}"
        filepath = os.path.join(upload_dir, filename)
        
        # Read and optimize image
        content = await file.read()
        image = Image.open(io.BytesIO(content))
        
        # Resize if too large (max 2000px)
        if image.width > 2000 or image.height > 2000:
            image.thumbnail((2000, 2000))
            
        # Save optimized
        image.save(filepath, optimize=True, quality=85)
        
        return {"url": f"/{filepath.replace(os.sep, '/')}"}
        
    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(500, f"Upload failed: {str(e)}")


# ── Other store sub-pages (placeholders) ───────────────────────────────────
STORE_PLACEHOLDER_PAGES = [
]


def _make_placeholder_handler(title: str):
    """Factory that returns an async handler for a placeholder page."""
    async def handler(request: Request):
        return templates.TemplateResponse(
            "store/placeholder.html",
            {"request": request, "page_title": title},
        )
    handler.__name__ = f"store_{title}"
    return handler



# ── SEO Settings ───────────────────────────────────────────────────────────

@page_router.get("/seo")
async def get_seo_settings(request: Request, db: AsyncSession = Depends(get_db)):
    """Render the SEO settings page."""
    # Get or create settings
    result = await db.execute(select(StoreSettings).limit(1))
    settings = result.scalar_one_or_none()
    
    if not settings:
        settings = StoreSettings()
        db.add(settings)
        await db.commit()
    
    return templates.TemplateResponse(
        "store/seo.html",
        {"request": request, "settings": settings},
    )

@page_router.post("/seo")
async def update_seo_settings(
    request: Request,
    seo_title_ar: Optional[str] = Form(None),
    seo_title_en: Optional[str] = Form(None),
    seo_desc_ar: Optional[str] = Form(None),
    seo_desc_en: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db)
):
    """Update SEO settings."""
    result = await db.execute(select(StoreSettings).limit(1))
    settings = result.scalar_one_or_none()
    
    if not settings:
        settings = StoreSettings()
        db.add(settings)
    
    settings.seo_title_ar = seo_title_ar
    settings.seo_title_en = seo_title_en
    settings.seo_desc_ar = seo_desc_ar
    settings.seo_desc_en = seo_desc_en
    
    await db.commit()
    
    # Return to the same page with success message (or HTMX partial if used)
    return templates.TemplateResponse(
        "store/seo.html",
        {
            "request": request, 
            "settings": settings,
            "success_message": "تم حفظ إعدادات محركات البحث بنجاح"
        },
    )



# ── Marketplace Themes Data ─────────────────────────────────────────────────
MARKETPLACE_THEMES = [
    {
        "id": 101, "name": "نبض", "version": "2.0.0",
        "pricing": "free", "price": None, "sort_price": 0,
        "category": "general",
        "description": "ثيم متعدد الاستخدامات بتصميم عصري ونظيف يناسب جميع أنواع المتاجر",
        "thumbnail_gradient": "linear-gradient(135deg, #0f172a 0%, #334155 50%, #64748b 100%)",
        "installs": "12,340", "rating": "4.8",
    },
    {
        "id": 102, "name": "إليغانت", "version": "1.5.0",
        "pricing": "paid", "price": "920.00", "sort_price": 920,
        "category": "fashion",
        "description": "ثيم أنيق مصمم خصيصاً لمتاجر الأزياء والملابس الراقية مع عرض منتجات مذهل",
        "thumbnail_gradient": "linear-gradient(135deg, #831843 0%, #be185d 50%, #f9a8d4 100%)",
        "installs": "8,750", "rating": "4.9",
    },
    {
        "id": 103, "name": "تِك ستور", "version": "3.1.0",
        "pricing": "paid", "price": "1,350.00", "sort_price": 1350,
        "category": "electronics",
        "description": "ثيم تقني متقدم لمتاجر الإلكترونيات والأجهزة الذكية مع مقارنة منتجات مدمجة",
        "thumbnail_gradient": "linear-gradient(135deg, #0c4a6e 0%, #0284c7 50%, #38bdf8 100%)",
        "installs": "6,200", "rating": "4.7",
    },
    {
        "id": 104, "name": "أروما", "version": "1.2.0",
        "pricing": "paid", "price": "575.00", "sort_price": 575,
        "category": "food",
        "description": "ثيم دافئ وجذاب لمتاجر الأغذية والمشروبات والمقاهي مع قوائم تفاعلية",
        "thumbnail_gradient": "linear-gradient(135deg, #78350f 0%, #b45309 50%, #fbbf24 100%)",
        "installs": "4,100", "rating": "4.6",
    },
    {
        "id": 105, "name": "بيوتي لاب", "version": "2.3.0",
        "pricing": "trial", "price": "1,150.00", "sort_price": 1150,
        "category": "beauty",
        "description": "ثيم فاخر لمتاجر مستحضرات التجميل والعناية بالبشرة مع تجربة تسوق مميزة",
        "thumbnail_gradient": "linear-gradient(135deg, #4a044e 0%, #86198f 50%, #d946ef 100%)",
        "installs": "5,890", "rating": "4.8",
    },
    {
        "id": 106, "name": "مينيمال", "version": "1.0.0",
        "pricing": "free", "price": None, "sort_price": 0,
        "category": "general",
        "description": "تصميم بسيط وأنيق مع التركيز على المحتوى والمنتجات — مثالي للمتاجر الصغيرة",
        "thumbnail_gradient": "linear-gradient(135deg, #1c1917 0%, #44403c 50%, #a8a29e 100%)",
        "installs": "15,200", "rating": "4.5",
    },
    {
        "id": 107, "name": "فلو", "version": "1.8.0",
        "pricing": "paid", "price": "690.00", "sort_price": 690,
        "category": "fashion",
        "description": "ثيم ديناميكي بتأثيرات حركية سلسة مع عرض منتجات بانورامي مذهل",
        "thumbnail_gradient": "linear-gradient(135deg, #312e81 0%, #4338ca 50%, #818cf8 100%)",
        "installs": "7,450", "rating": "4.7",
    },
    {
        "id": 108, "name": "فريش ماركت", "version": "2.0.1",
        "pricing": "paid", "price": "460.00", "sort_price": 460,
        "category": "food",
        "description": "ثيم نابض بالحياة لمتاجر المنتجات الطازجة والعضوية مع دعم للوصفات",
        "thumbnail_gradient": "linear-gradient(135deg, #14532d 0%, #15803d 50%, #4ade80 100%)",
        "installs": "3,800", "rating": "4.4",
    },
]


# ── Marketplace ────────────────────────────────────────────────────────────
@page_router.get("/themes/marketplace")
async def store_themes_marketplace(request: Request):
    return templates.TemplateResponse(
        "store/marketplace.html",
        {"request": request, "themes": MARKETPLACE_THEMES},
    )


# ── Theme Editor ───────────────────────────────────────────────────────────
@page_router.get("/themes/editor/{theme_id}")
async def store_theme_editor(request: Request, theme_id: int):
    all_themes = MOCK_THEMES + MARKETPLACE_THEMES
    theme = next((t for t in all_themes if t["id"] == theme_id), None)
    if not theme:
        theme = {"id": theme_id, "name": f"ثيم #{theme_id}", "version": "1.0.0"}
    return templates.TemplateResponse(
        "store/editor.html",
        {"request": request, "theme": theme},
    )


# ═══════════════════════════════════════════════════════════════════════════
# CMS (STATIC PAGES) APIs
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/static-pages", response_model=list[StaticPageResponse])
async def list_static_pages(db: AsyncSession = Depends(get_db)):
    """List all static pages."""
    result = await db.execute(
        select(StaticPage).order_by(StaticPage.created_at.desc())
    )
    return result.scalars().all()

@router.get("/static-pages/{page_id}", response_model=StaticPageResponse)
async def get_static_page(page_id: int, db: AsyncSession = Depends(get_db)):
    """Get a static page."""
    page = await db.get(StaticPage, page_id)
    if not page:
        raise HTTPException(404, "Page not found")
    
    # Fetch Custom Fields
    stmt = select(CustomFieldValue).where(
        CustomFieldValue.entity_type == CustomEntity.PAGE,
        CustomFieldValue.entity_id == str(page.id)
    )
    result = await db.execute(stmt)
    custom_values = result.scalars().all()
    
    # Map to simple dict {field_id: value}
    cf_data = {}
    for cv in custom_values:
        # value is stored as {"value": ...}
        if cv.value and "value" in cv.value:
            cf_data[cv.field_id] = cv.value["value"]
    
    # Attach to response
    response_obj = StaticPageResponse.model_validate(page)
    response_obj.custom_fields = cf_data
    
    return response_obj

@router.post("/static-pages", response_model=StaticPageResponse)
async def create_static_page(data: StaticPageCreate, db: AsyncSession = Depends(get_db)):
    """Create a new static page."""
    # Check slug uniqueness
    existing = await db.execute(select(StaticPage).where(StaticPage.slug == data.slug))
    if existing.scalar_one_or_none():
        raise HTTPException(400, "Slug already exists")

    page = StaticPage(**data.model_dump(exclude={"custom_fields"}))
    db.add(page)
    await db.commit()
    await db.refresh(page)
    
    # Save Custom Fields
    if data.custom_fields:
        for field_id, value in data.custom_fields.items():
            cf = CustomFieldValue(
                entity_type=CustomEntity.PAGE,
                entity_id=str(page.id),
                field_id=int(field_id),
                value={"value": value}
            )
            db.add(cf)
        await db.commit()

    # Re-construct response with custom fields
    response_obj = StaticPageResponse.model_validate(page)
    response_obj.custom_fields = data.custom_fields
    
    return response_obj

@router.put("/static-pages/{page_id}", response_model=StaticPageResponse)
async def update_static_page(page_id: int, data: StaticPageUpdate, db: AsyncSession = Depends(get_db)):
    """Update a static page."""
    page = await db.get(StaticPage, page_id)
    if not page:
        raise HTTPException(404, "Page not found")

    update_data = data.model_dump(exclude_unset=True)
    custom_fields_data = update_data.pop("custom_fields", None)
    
    if "slug" in update_data and update_data["slug"] != page.slug:
         existing = await db.execute(select(StaticPage).where(StaticPage.slug == update_data["slug"]))
         if existing.scalar_one_or_none():
             raise HTTPException(400, "Slug already exists")

    for key, value in update_data.items():
        setattr(page, key, value)
    
    # Update Custom Fields (Delete All & Insert strategy)
    if custom_fields_data is not None:
        from sqlalchemy import delete
        await db.execute(
            delete(CustomFieldValue).where(
                CustomFieldValue.entity_type == CustomEntity.PAGE,
                CustomFieldValue.entity_id == str(page.id)
            )
        )
        
        for field_id, value in custom_fields_data.items():
            cf = CustomFieldValue(
                entity_type=CustomEntity.PAGE,
                entity_id=str(page.id),
                field_id=int(field_id),
                value={"value": value}
            )
            db.add(cf)

    await db.commit()
    await db.refresh(page)
    
    # Re-fetch custom fields for response (or just use input data)
    response_obj = StaticPageResponse.model_validate(page)
    response_obj.custom_fields = custom_fields_data if custom_fields_data is not None else {}
    
    return response_obj

@router.delete("/static-pages/{page_id}")
async def delete_static_page(page_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a static page."""
    page = await db.get(StaticPage, page_id)
    if not page:
        raise HTTPException(404, "Page not found")
    
    await db.delete(page)
    await db.commit()
    return {"success": True}

# ── Page Manager Pages ─────────────────────────────────────────────────────

# NOTE: Old /checkout route removed — the storefront checkout in
# storefront/routes.py now handles /checkout with full settings integration
# (guest checkout, map/manual address, gifting, legal pages, payment filtering)

@page_router.get("/pages", response_class=HTMLResponse)
async def static_pages_dashboard(request: Request):
    return templates.TemplateResponse("store/pages/index.html", {"request": request})

@page_router.get("/pages/new")
async def static_pages_create(request: Request):
    return templates.TemplateResponse(
        "store/pages/editor.html",
        {"request": request, "page": None}
    )

@page_router.get("/pages/{page_id}/edit")
async def static_pages_edit(request: Request, page_id: int, db: AsyncSession = Depends(get_db)):
    page = await db.get(StaticPage, page_id)
    if not page:
        return templates.TemplateResponse("store/404.html", {"request": request}) 
    
    # Fetch Custom Fields for Template
    stmt = select(CustomFieldValue).where(
        CustomFieldValue.entity_type == CustomEntity.PAGE,
        CustomFieldValue.entity_id == str(page.id)
    )
    result = await db.execute(stmt)
    custom_values = result.scalars().all()
    cf_data = {cv.field_id: cv.value.get("value") for cv in custom_values if cv.value}
    return templates.TemplateResponse(
        "store/pages/editor.html",
        {
            "request": request, 
            "page": page,
            "custom_fields_json": json.dumps(cf_data)
        }
    )


# ═══════════════════════════════════════════════════════════════════════════
# FAQ Management
# ═══════════════════════════════════════════════════════════════════════════

@page_router.get("/faqs", response_class=HTMLResponse)
async def faqs_dashboard(request: Request):
    return templates.TemplateResponse("store/faqs/index.html", {"request": request})

@router.get("/faqs", response_model=list[FAQResponse])
async def list_faqs(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(FAQ).order_by(FAQ.sort_order.asc()))
    return result.scalars().all()

@router.post("/faqs", response_model=FAQResponse)
async def create_faq(faq: FAQCreate, db: AsyncSession = Depends(get_db)):
    new_faq = FAQ(**faq.model_dump())
    # Auto-sort at end
    last_sort = await db.execute(select(func.max(FAQ.sort_order)))
    max_sort = last_sort.scalar() or 0
    new_faq.sort_order = max_sort + 1
    
    db.add(new_faq)
    await db.commit()
    await db.refresh(new_faq)
    return new_faq

@router.put("/faqs/{id}", response_model=FAQResponse)
async def update_faq(id: int, faq: FAQUpdate, db: AsyncSession = Depends(get_db)):
    db_faq = await db.get(FAQ, id)
    if not db_faq:
        raise HTTPException(404, "FAQ not found")
        
    update_data = faq.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_faq, key, value)
        
    await db.commit()
    await db.refresh(db_faq)
    return db_faq

@router.delete("/faqs/{id}")
async def delete_faq(id: int, db: AsyncSession = Depends(get_db)):
    db_faq = await db.get(FAQ, id)
    if not db_faq:
        raise HTTPException(404, "FAQ not found")
        
    await db.delete(db_faq)
    await db.commit()
    return {"message": "FAQ deleted"}

@router.post("/faqs/reorder")
async def reorder_faqs(payload: FAQReorderRequest, db: AsyncSession = Depends(get_db)):
    for item in payload.items:
        await db.execute(
            update(FAQ).where(FAQ.id == item.id).values(sort_order=item.sort_order)
        )
    await db.commit()
    return {"message": "Reordered successfully"}

# Public API for Storefront
@router.get("/v1/faqs", response_model=list[FAQResponse])
async def public_list_faqs(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(FAQ).where(FAQ.is_active == True).order_by(FAQ.sort_order.asc()))
    return result.scalars().all()


# ── Public View for CMS Pages ──────────────────────────────────────────────
@page_router.get("/{slug}", response_class=HTMLResponse)
async def serve_static_page(slug: str, request: Request, db: AsyncSession = Depends(get_db)):
    """Serve a custom static page by its slug."""
    if slug in ["menu", "identity", "themes", "landing-pages", "products", "categories", "faqs"]:
        return # Skip
    
    result = await db.execute(
         select(StaticPage).where(StaticPage.slug == slug, StaticPage.is_active == True)
    )
    page = result.scalar_one_or_none()
    if not page:
        raise HTTPException(404, "Page not found")

    page.views_count += 1
    await db.commit()

    return templates.TemplateResponse(
        "store/pages/view.html",
        {"request": request, "page": page}
    )


