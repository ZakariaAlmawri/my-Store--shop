import time
from fastapi import Request
from fastapi.responses import RedirectResponse
from starlette.middleware.base import BaseHTTPMiddleware

# Configurable timeout: 30 minutes in seconds
SESSION_TIMEOUT_SECONDS = 30 * 60

class SessionTimeoutMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Exclude static assets and unauthenticated points
        path = request.url.path
        if path.startswith("/static") or path in ["/login", "/logout", "/token", "/forgot-password", "/api/forgot-password", "/reset-password", "/api/reset-password"]:
            return await call_next(request)
            
        # Only enforce timeout if logged in
        token = request.cookies.get("access_token")
        if not token:
             return await call_next(request)
             
        now = time.time()
        last_activity = request.session.get("last_activity")
        
        if last_activity and (now - last_activity) > SESSION_TIMEOUT_SECONDS:
            # Idle timeout reached
            request.session.clear()
            response = RedirectResponse(url="/login?timeout=1")
            response.delete_cookie("access_token")
            return response
            
        # Update last activity timestamp
        request.session["last_activity"] = now
        return await call_next(request)
