from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.core.logger import get_logger

logger = get_logger()

async def global_exception_handler(request: Request, exc: Exception):
    """Fallback exception handler for unhandled errors."""
    from app.core.logger import correlation_id_ctx
    logger.exception(f"Unhandled server error: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred.",
                "request_id": correlation_id_ctx.get()
            }
        },
    )

async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handle standard HTTPExceptions but ensure they are logged."""
    from app.core.logger import correlation_id_ctx
    if exc.status_code >= 500:
        logger.error(f"HTTP {exc.status_code} Error: {exc.detail}")
    else:
        logger.warning(f"HTTP {exc.status_code} Error: {exc.detail}")
        
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": f"HTTP_{exc.status_code}",
                "message": exc.detail,
                "request_id": correlation_id_ctx.get()
            }
        },
    )

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle Pydantic validation errors cleanly."""
    from app.core.logger import correlation_id_ctx
    logger.warning(f"Validation Error {request.method} {request.url.path}: {exc.errors()}")
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "The request body or parameters are invalid.",
                "details": exc.errors(),
                "request_id": correlation_id_ctx.get()
            }
        },
    )
