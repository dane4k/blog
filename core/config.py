"""загрузка настроек приложения из конфигов"""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    return int(value)


@dataclass(frozen=True, slots=True)
class Settings:
    project_name: str = "Blog API"
    api_v1_prefix: str = "/api/v1"
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "DATABASE_URL",
            "sqlite+aiosqlite:///./data/blog.db",
        )
    )
    redis_url: str = field(
        default_factory=lambda: os.getenv(
            "REDIS_URL",
            "redis://localhost:6379/0",
        )
    )
    jwt_secret_key: str = field(
        default_factory=lambda: os.getenv(
            "JWT_SECRET_KEY",
            "dev-secret-change-me-before-publication",
        )
    )
    jwt_algorithm: str = "HS256"
    jwt_issuer: str = "blog-api"
    jwt_audience: str = "blog-api-users"
    access_token_expire_minutes: int = field(
        default_factory=lambda: _env_int("ACCESS_TOKEN_EXPIRE_MINUTES", 15)
    )
    refresh_token_expire_days: int = field(
        default_factory=lambda: _env_int("REFRESH_TOKEN_EXPIRE_DAYS", 7)
    )
    login_rate_limit: int = field(default_factory=lambda: _env_int("LOGIN_RATE_LIMIT", 5))
    login_rate_window_seconds: int = field(
        default_factory=lambda: _env_int("LOGIN_RATE_WINDOW_SECONDS", 900)
    )
    admin_username: str = field(
        default_factory=lambda: os.getenv("ADMIN_USERNAME", "").strip().lower()
    )
    admin_email: str = field(default_factory=lambda: os.getenv("ADMIN_EMAIL", "").strip().lower())
    admin_password: str = field(default_factory=lambda: os.getenv("ADMIN_PASSWORD", ""))
    run_migrations: bool = field(default_factory=lambda: _env_bool("RUN_MIGRATIONS", True))
    create_default_data: bool = field(
        default_factory=lambda: _env_bool("CREATE_DEFAULT_DATA", True)
    )
