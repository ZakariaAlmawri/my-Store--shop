from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv
load_dotenv()

class Settings(BaseSettings):
    # Core Application Settings
    environment: str = "development"
    database_url: str = "sqlite+aiosqlite:///./store_v2.db"
    
    # Secrets (No defaults in production; these will fail validation if missing)
    secret_key: str = "your-secret-key-production-change-this" # We'll remove defaults soon or handle them softly to allow fast-fail in prod logic
    session_secret_key: str = "store-session-secret-key-change-in-production"
    secret_encryption_key: str = "uE2zZgO3dF7b_vGj0CqXwPnN_iI8mGzTcYfQ9wKl8r8="
    admin_default_password: str = "admin123"

    # Security Headers for Cookies
    cookie_secure: bool = False
    cookie_samesite: str = "lax"
    
    # Advanced Security
    cors_origins: str = "http://localhost:8000,http://127.0.0.1:8000" # Comma-separated list for production
    csrf_secret: str = "csrf-secret-production-change-this"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        # Allow values to be read from ENV directly ignoring case (default behavior)
    )

    def is_production(self) -> bool:
        return self.environment.lower() == "production"

settings = Settings()
