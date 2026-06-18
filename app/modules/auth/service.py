from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_

from fastapi import HTTPException, status
from app.modules.auth.models import User
from app.modules.auth.schemas import UserUpdate, PasswordChange
from app.core.security import get_password_hash, verify_password
import secrets
from datetime import datetime, timedelta

async def get_user_by_email_or_username(db: AsyncSession, email_or_username: str) -> User | None:
    stmt = select(User).where(
        or_(User.username == email_or_username, User.email == email_or_username)
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()

async def generate_reset_token(db: AsyncSession, email_or_username: str) -> str | None:
    user = await get_user_by_email_or_username(db, email_or_username)
    if not user:
        return None
    
    # Generate 6-digit OTP
    otp = "".join([str(secrets.randbelow(10)) for _ in range(6)])
    user.reset_token = get_password_hash(otp)  # Hash it for security, or store plaintext depending on requirements. Let's just store simple string for now but hashed is better. Actually, for OTP, usually plaintext or hashed. Since it's temporary, let's just store plaintext for simplicity in this MVP unless security insists. No, let's hash it. Wait, the user will enter OTP, so we can verify.
    # Actually, simpler: just store plaintext string for token, since it expects "token expiration".
    
    user.reset_token = otp
    user.reset_token_expires = datetime.now() + timedelta(minutes=15)
    await db.commit()
    
    # In a real app, send email/SMS here. For now, we'll just return it to print in terminal or simulate.
    return otp

async def reset_password_with_token(db: AsyncSession, token: str, new_password: str, confirm_password: str) -> bool:
    if new_password != confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="كلمة المرور غير متطابقة"
        )
        
    stmt = select(User).where(User.reset_token == token, User.reset_token_expires > datetime.now())
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="رمز الاستعادة غير صالح أو منتهي الصلاحية"
        )
        
    user.password_hash = get_password_hash(new_password)
    user.reset_token = None
    user.reset_token_expires = None
    
    # Clear lockout on password reset as a courtesy
    user.failed_login_attempts = 0
    user.locked_until = None
    await db.commit()
    return True


async def get_user_by_username(db: AsyncSession, username: str) -> User | None:
    stmt = select(User).where(User.username == username)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()

async def update_user_profile(db: AsyncSession, user: User, update_data: UserUpdate) -> User:
    for key, value in update_data.model_dump(exclude_unset=True).items():
        setattr(user, key, value)
    
    await db.commit()
    await db.refresh(user)
    return user

async def change_password(db: AsyncSession, user: User, password_data: PasswordChange):
    if not verify_password(password_data.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="كلمة المرور الحالية غير صحيحة"
        )
    
    if password_data.new_password != password_data.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="كلمة المرور الجديدة غير متطابقة"
        )
        
    user.password_hash = get_password_hash(password_data.new_password)
    await db.commit()
    return {"message": "تم تغيير كلمة المرور بنجاح"}
