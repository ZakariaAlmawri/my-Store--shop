import sys
from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger()

def verify_production_secrets():
    """Fail the application startup if running in production with default or missing critical secrets."""
    if not settings.is_production():
        return  # In dev, we allow weak defaults for ease of use

    insecure_defaults = [
        "your-secret-key-production-change-this",
        "store-session-secret-key-change-in-production",
        "uE2zZgO3dF7b_vGj0CqXwPnN_iI8mGzTcYfQ9wKl8r8=",
        "admin123",
        "super_secret_fallback_key",
        "test_secret_key"
    ]

    secrets_to_check = {
        "SECRET_KEY": settings.secret_key,
        "SESSION_SECRET_KEY": settings.session_secret_key,
        "SECRET_ENCRYPTION_KEY": settings.secret_encryption_key,
        "ADMIN_DEFAULT_PASSWORD": settings.admin_default_password
    }

    errors = []
    
    for name, value in secrets_to_check.items():
        if not value:
            errors.append(f"[{name}] is empty or missing.")
        elif value in insecure_defaults:
            errors.append(f"[{name}] is using an insecure default value and must be changed in production.")
        elif len(value) < 32 and "PASSWORD" not in name:
            errors.append(f"[{name}] is too short. It must be at least 32 characters long for cryptographic safety.")

    if not settings.cookie_secure:
        errors.append("[COOKIE_SECURE] must be set to True in production to ensure cookies are only sent over HTTPS.")

    if errors:
        logger.error("CRITICAL SECURITY ERROR: The application cannot start in production mode due to insecure secrets. Please configure valid environment variables.")
        for err in errors:
            logger.error(f"  - {err}")
        sys.exit(1)
    
    logger.info("Security validation passed. Production secrets are verified.")
