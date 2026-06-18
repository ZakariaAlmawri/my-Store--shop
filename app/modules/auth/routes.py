
from datetime import timedelta, datetime
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import verify_password, create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES
from app.core.schemas import Token
from app.modules.auth.models import User
from app.modules.auth.schemas import UserUpdate, PasswordChange, UserRead, ForgotPasswordRequest, ResetPasswordRequest
from app.modules.auth.service import update_user_profile, change_password, generate_reset_token, reset_password_with_token
from app.core.audit import log_audit_action


from app.dependencies import get_current_user
from fastapi.responses import RedirectResponse, JSONResponse

router = APIRouter(tags=["Auth"])
from app.core.rate_limit import limiter
from fastapi import Request

@router.post("/token", response_model=Token)
@limiter.limit("5/minute")
async def login_for_access_token(
    request: Request,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: AsyncSession = Depends(get_db)
):
    # Find user
    stmt = select(User).where(User.username == form_data.username)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if user:
        if user.locked_until and user.locked_until > datetime.now():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Account locked due to multiple failed attempts. Try again after {user.locked_until.strftime('%H:%M:%S')}."
            )
            
    if not user or not verify_password(form_data.password, user.password_hash):
        if user:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= 5:
                user.locked_until = datetime.now() + timedelta(minutes=15)
            await db.commit()
            
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    user.failed_login_attempts = 0
    user.locked_until = None
    await db.commit()
        
    needs_password_change = False
    if form_data.password == "admin123" or form_data.password == "123456" or form_data.password == "user123":
        needs_password_change = True
        
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username, "token_version": user.token_version, "needs_password_change": needs_password_change}, 
        expires_delta=access_token_expires
    )
    
    # Audit log login
    await log_audit_action(
        db=db,
        request=request,
        action="login",
        entity="user",
        user_id=user.id,
        details={"username": user.username}
    )
    
    response = JSONResponse(content={"access_token": access_token, "token_type": "bearer"})
    response.set_cookie(key="access_token", value=f"Bearer {access_token}", httponly=True)
    return response

@router.get("/logout")
async def logout():
    response = RedirectResponse(url="/login")
    response.delete_cookie("access_token")
    return response

from fastapi import Request
from fastapi.templating import Jinja2Templates
templates = Jinja2Templates(directory="templates")

@router.get("/login")
async def login_page(request: Request):
    return templates.TemplateResponse("auth/login.html", {"request": request})

@router.get("/forgot-password")
async def forgot_password_page(request: Request):
    return templates.TemplateResponse("auth/forgot_password.html", {"request": request})

@router.post("/api/forgot-password")
async def process_forgot_password(
    request: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db)
):
    token = await generate_reset_token(db, request.email_or_username)
    # Even if user not found, we return success to prevent user enumeration
    # In real world, print or send token via email/SMS here.
    if token:
        print(f"PASSWORD RESET TOKEN FOR {request.email_or_username}: {token}")
    return {"message": "إذا كان الحساب موجوداً، فسيتم إرسال رمز الاستعادة."}

@router.get("/reset-password")
async def reset_password_page(request: Request):
    return templates.TemplateResponse("auth/reset_password.html", {"request": request})

@router.post("/api/reset-password")
async def process_reset_password(
    request: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db)
):
    await reset_password_with_token(db, request.token, request.new_password, request.confirm_password)
    return {"message": "تم تغيير كلمة المرور بنجاح. يمكنك تسجيل الدخول الآن."}


@router.get("/account/settings")
async def account_settings_page(
    request: Request,
    current_user: User = Depends(get_current_user)
):
    return templates.TemplateResponse("auth/account_settings.html", {"request": request, "user": current_user})

@router.put("/account/profile", response_model=UserRead)
async def update_profile(
    update_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    return await update_user_profile(db, current_user, update_data)

@router.post("/account/password")
async def update_password(
    request: Request,
    password_data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await change_password(db, current_user, password_data)
    
    # Generate new token to clear needs_password_change
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": current_user.username, "token_version": current_user.token_version, "needs_password_change": False}, 
        expires_delta=access_token_expires
    )
    
    # Audit log password change
    await log_audit_action(
        db=db,
        request=request,
        action="password_change",
        entity="user",
        user_id=current_user.id,
        details={"username": current_user.username}
    )
    
    response = JSONResponse(content={"message": "تم تغيير كلمة المرور بنجاح", "access_token": access_token})
    response.set_cookie(key="access_token", value=f"Bearer {access_token}", httponly=True)
    return response


# Security Settings Endpoints
from app.modules.auth.schemas import SecuritySettingsRead, SecuritySettingsUpdate
from app.modules.auth.models import SecuritySettings

@router.get("/account/security", response_model=None) # Returns HTML
async def account_security_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Ensure security settings exist (lazy load check)
    if not current_user.security_settings:
        # Create if missing (sanity check)
        ss = SecuritySettings(user_id=current_user.id)
        db.add(ss)
        await db.commit()
        await db.refresh(current_user)
        
    return templates.TemplateResponse("auth/security_settings.html", {
        "request": request, 
        "user": current_user,
        "settings": current_user.security_settings
    })

@router.put("/api/account/security", response_model=SecuritySettingsRead)
async def update_security_settings(
    settings_data: SecuritySettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if not current_user.security_settings:
         # Should exist by now, but handle safely
         ss = SecuritySettings(user_id=current_user.id)
         db.add(ss)
         await db.commit()
         await db.refresh(current_user)

    # Update logic
    ss = current_user.security_settings
    
    # Manually update fields
    ss.two_factor_enabled = settings_data.two_factor_enabled
    ss.export_password_protection = settings_data.export_password_protection
    ss.otp_method = settings_data.otp_method
    ss.session_policy = settings_data.session_policy
    
    await db.commit()
    await db.refresh(ss)
    return ss

@router.post("/api/account/logout-all")
async def logout_all_devices(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Increment token version
    current_user.token_version += 1
    await db.commit()
    return {"message": "Logged out from all other devices"}
