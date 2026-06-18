from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.modules.store.models import StaticPage
from app.core.logger import get_logger

logger = get_logger()

async def seed_store_pages(db: AsyncSession):
    """Seed default static pages if not exists"""
    pages = [
        {"slug": "about-us", "title_ar": "من نحن", "content_ar": "نحن متجر رائد في مجال التجارة الإلكترونية..."},
        {"slug": "privacy-policy", "title_ar": "سياسة الخصوصية", "content_ar": "نحترم خصوصيتك ونلتزم بحماية بياناتك..."},
        {"slug": "terms-conditions", "title_ar": "الشروط والأحكام", "content_ar": "استخدامك للموقع يعني موافقتك على هذه الشروط..."}
    ]

    for page_data in pages:
        stmt = select(StaticPage).where(StaticPage.slug == page_data["slug"])
        result = await db.execute(stmt)
        page = result.scalar_one_or_none()
        
        if not page:
            new_page = StaticPage(
                slug=page_data["slug"],
                title_ar=page_data["title_ar"],
                content_ar=page_data["content_ar"],
                is_active=True
            )
            db.add(new_page)
            logger.info(f"Page {page_data['slug']} seeded.")
    
    await db.commit()
