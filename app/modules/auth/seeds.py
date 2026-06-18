from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.modules.auth.models import User, UserRole, SecuritySettings
from app.core.security import get_password_hash
from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger()

async def seed_users(db: AsyncSession):
    """Seed default admin user if not exists"""
    stmt = select(User).where(User.email == "admin@store.com")
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        user = User(
            username="admin",
            email="admin@store.com",
            hashed_password=get_password_hash(settings.admin_default_password),
            full_name="System Admin",
            role=UserRole.ADMIN,
            is_active=True
        )
        # Link SecuritySettings to the User via the relationship
        user.security_settings = SecuritySettings()
        
        db.add(user)
        await db.commit()
        logger.info("Admin user seeded.")
    else:
        logger.info("Admin user already exists.")
