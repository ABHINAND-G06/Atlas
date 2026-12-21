"""Application settings for Atlas.

The module reads configuration from environment variables and the project
``.env`` file.  It never stores secrets in source code.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Hold all runtime configuration for the Atlas backend.

    Values come from environment variables.  The project ``.env`` file is a
    fallback for local development only.
    """

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Atlas"
    app_version: str = "1.0.0"
    app_env: str = "development"
    debug: bool = True
    api_prefix: str = "/api/v1"

    database_url: str = "sqlite+pysqlite:///./atlas_dev.db"
    sql_echo: bool = False
    database_pool_size: int = 5
    auto_create_tables: bool = True

    frontend_origin: str = "http://localhost:5173"
    extra_allowed_origins: str = "http://127.0.0.1:5173"

    session_cookie_name: str = "atlas_session"
    csrf_cookie_name: str = "atlas_csrf"
    session_ttl_days: int = 30
    password_reset_ttl_minutes: int = 30
    cookie_secure: bool | None = None
    cookie_samesite: str = "lax"

    login_rate_limit: int = 10
    reset_rate_limit: int = 5
    ai_rate_limit_per_hour: int = 30
    general_rate_limit_per_minute: int = 240

    ai_api_key: str = ""
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4o-mini"
    ai_timeout_seconds: float = 30.0

    seed_demo_data: bool = False

    @field_validator("app_env")
    @classmethod
    def validate_environment(cls, value: str) -> str:
        """Accept only known environment names."""

        allowed = {"development", "test", "production"}
        normalized = value.strip().lower()
        if normalized not in allowed:
            raise ValueError(f"app_env must be one of {sorted(allowed)}")
        return normalized

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        """Reject an empty database URL and normalize legacy prefixes."""

        url = value.strip()
        if not url:
            raise ValueError("database_url must not be empty")
        if url.startswith("postgres://"):
            url = "postgresql+psycopg://" + url.removeprefix("postgres://")
        return url

    @property
    def is_production(self) -> bool:
        """Return True when the application runs in production."""

        return self.app_env == "production"

    @property
    def secure_cookies(self) -> bool:
        """Return whether session cookies require HTTPS."""

        if self.cookie_secure is not None:
            return self.cookie_secure
        return self.is_production

    @property
    def allowed_origins(self) -> list[str]:
        """Return the explicit list of allowed browser origins."""

        origins = [self.frontend_origin]
        origins.extend(
            item.strip()
            for item in self.extra_allowed_origins.split(",")
            if item.strip()
        )
        return sorted(set(origins))

    @property
    def ai_enabled(self) -> bool:
        """Return True when an external AI provider is configured."""

        return bool(self.ai_api_key.strip())


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached settings object for the current process."""

    return Settings()


def reset_settings_cache() -> None:
    """Clear the settings cache.  Tests use this helper."""

    get_settings.cache_clear()
