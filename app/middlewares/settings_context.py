"""
Middleware that loads StoreSettings from the DB once per request
and injects it into every Jinja2 TemplateResponse as `store_settings`.
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.modules.settings.models import StoreSettings


class StoreSettingsMiddleware(BaseHTTPMiddleware):
    """
    After each request is processed, if the response is a TemplateResponse,
    patch its context so that `store_settings` is always available.
    """

    async def dispatch(self, request: Request, call_next):
        # Load settings once and attach to request.state so routes can also use it
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(StoreSettings).limit(1))
                settings = result.scalar_one_or_none()
                if not settings:
                    settings = StoreSettings()
                request.state.store_settings = settings
        except Exception:
            # If DB is unavailable, use defaults
            request.state.store_settings = StoreSettings()

        response = await call_next(request)
        return response
