from fastapi import Request
from fastapi.responses import RedirectResponse
from starlette.middleware.base import BaseHTTPMiddleware
from jose import jwt, JWTError
from app.core.security import SECRET_KEY, ALGORITHM

class ForcePasswordChangeMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        
        # Safe paths that do not require redirect
        safe_paths = [
            "/login", "/logout", "/token", 
            "/account/settings", "/account/password", "/api/account/password",
            "/forgot-password", "/api/forgot-password",
            "/reset-password", "/api/reset-password",
            "/docs", "/openapi.json"
        ]
        
        if path.startswith("/static") or path in safe_paths:
            return await call_next(request)
            
        token = request.cookies.get("access_token")
        if token:
            if token.startswith("Bearer "):
                token = token.split(" ")[1]
            try:
                payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
                if payload.get("needs_password_change"):
                    return RedirectResponse(url="/account/settings?force_password_change=true")
            except JWTError:
                pass
                
        # Also check Authorization header if cookie not present (for API requests)
        else:
            auth_header = request.headers.get("Authorization")
            if auth_header and auth_header.startswith("Bearer "):
                token = auth_header.split(" ")[1]
                try:
                    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
                    if payload.get("needs_password_change"):
                        from fastapi import Response
                        return Response(content="Password change required", status_code=403)
                except JWTError:
                    pass
                
        return await call_next(request)
