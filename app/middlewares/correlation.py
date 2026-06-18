import uuid
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from app.core.logger import correlation_id_ctx, get_logger

logger = get_logger()

class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Extract from header if forwarded from an API gateway, else generate a new UUID
        req_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        
        # Set the context variable so any downstream logger gets it
        token = correlation_id_ctx.set(req_id)
        
        # Optional: log the start of the request
        logger.info(f"Incoming Request: {request.method} {request.url.path}")
        
        try:
            response = await call_next(request)
            # Inject it back into the response header for the client to track
            response.headers["X-Request-ID"] = req_id
            return response
        finally:
            correlation_id_ctx.reset(token)
