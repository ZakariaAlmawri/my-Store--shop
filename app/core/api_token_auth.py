# -*- coding: utf-8 -*-
"""
API Token Authentication Middleware
Validates Bearer tokens via SHA-256 hash lookup, checks scope & expiry.
"""

import hashlib
import logging
from datetime import datetime
from fastapi import Request, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

logger = logging.getLogger(__name__)


async def validate_api_token(request: Request, db: AsyncSession, required_scope: str = None):
    """
    Validates Bearer token from Authorization header.
    Returns the ApiToken row if valid, raises HTTPException otherwise.
    Never logs raw token values.
    """
    from app.modules.settings.models import ApiToken

    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")

    raw_token = auth_header[7:]  # strip "Bearer "
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

    stmt = select(ApiToken).where(ApiToken.token_hash == token_hash)
    result = await db.execute(stmt)
    api_token = result.scalar_one_or_none()

    if not api_token:
        logger.warning("API token auth failed: token not found")
        raise HTTPException(status_code=401, detail="Invalid API token")

    if not api_token.is_active:
        logger.warning(f"API token auth failed: token '{api_token.name}' is revoked")
        raise HTTPException(status_code=401, detail="API token has been revoked")

    # Check expiry
    if api_token.expires_at:
        try:
            expires = datetime.fromisoformat(api_token.expires_at)
            if datetime.now() > expires:
                logger.warning(f"API token auth failed: token '{api_token.name}' expired")
                raise HTTPException(status_code=401, detail="API token has expired")
        except ValueError:
            logger.error(f"API token '{api_token.name}' has invalid expiry format: '{api_token.expires_at}'")

    # Check scope
    if required_scope:
        scopes = api_token.scopes if isinstance(api_token.scopes, list) else []
        if required_scope not in scopes and "*" not in scopes:
            logger.warning(f"API token scope mismatch: '{api_token.name}' needs '{required_scope}'")
            raise HTTPException(status_code=403, detail=f"Token does not have required scope: {required_scope}")

    # Update last_used_at
    api_token.last_used_at = datetime.now().isoformat()
    await db.commit()

    return api_token
