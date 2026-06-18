import secrets
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from fastapi.templating import Jinja2Templates

# Global templates fallback for returning 403 HTML if possible, else JSON
templates = Jinja2Templates(directory="templates")

class CSRFMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, secret: str):
        super().__init__(app)
        self.secret = secret # Could be used to sign tokens, but for now we rely on the encrypted SessionMiddleware
        self.safe_methods = {"GET", "HEAD", "OPTIONS", "TRACE"}

    async def dispatch(self, request: Request, call_next):
        # 1. Ensure a CSRF token exists in the state/session
        if "session" in request.scope:
            if "csrf_token" not in request.session:
                request.session["csrf_token"] = secrets.token_urlsafe(32)
                
            request.state.csrf_token = request.session["csrf_token"]
            
        # 2. Check token on mutating requests
        if request.method not in self.safe_methods:
            # Bypass for testing
            if getattr(request.app.state, "testing", False):
                return await call_next(request)
            
            # API Webhook Bypass (Webhooks rely on HMAC signatures, not CSRF tokens)
            if request.url.path.startswith("/api/payments/webhook") or request.url.path.startswith("/api/payments/stripe/webhook") or "/webhooks/" in request.url.path:
                return await call_next(request)
                
            # We enforce CSRF primarily on SSR (Storefront / Admin UI).
            # If it's a pure API route meant for external apps (mobile, S2S), we would use Bearer tokens instead and might bypass this.
            
            # Read token from header
            submitted_token = request.headers.get("X-CSRF-Token")
            
            # Safe Form Data Extraction Hack for Starlette BaseHTTPMiddleware
            # Starlette's `BaseHTTPMiddleware` consumes the body stream and breaking `await request.form()`.
            # To fix this, we read the body, store it in memory, extract what we need, and inject it back.
            if not submitted_token and request.headers.get("content-type", "").startswith("application/x-www-form-urlencoded"):
                from urllib.parse import parse_qsl
                body = await request.body()
                
                # Parse form data to find csrf_token
                form_data = dict(parse_qsl(body.decode('utf-8')))
                submitted_token = form_data.get("csrf_token")
                
                # Restore the body stream so downstream endpoints (like OAuth2PasswordRequestForm) can read it again
                async def receive():
                    return {"type": "http.request", "body": body}
                request._receive = receive
                
            # Fallback 2: Check query params (e.g. ?csrf_token=123)
            if not submitted_token:
                submitted_token = request.query_params.get("csrf_token")

            if not submitted_token or submitted_token != request.session.get("csrf_token"):
                # CSRF Violation!
                return JSONResponse(
                    status_code=403, 
                    content={"detail": "CSRF token verification failed or token is missing. Please refresh the page and try again."}
                )

        response = await call_next(request)
        return response
