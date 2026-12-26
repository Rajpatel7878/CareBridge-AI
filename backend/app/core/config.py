import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_version: str
    environment: str
    debug: bool
    log_level: str

    # Database
    database_url: str
    database_echo: bool

    # Sessions
    session_idle_timeout_minutes: int
    session_absolute_timeout_hours: int

    # Cookies
    cookie_secure: bool
    cookie_samesite: str
    cookie_domain: str | None

    # Session cookie
    session_cookie_name: str
    # CSRF
    csrf_cookie_name: str
    csrf_header_name: str

    # Rate limiting (login)
    auth_rate_limit_attempts: int
    auth_rate_limit_window_seconds: int

    # Redis (rate limiting backend)
    redis_url: str | None
    redis_socket_timeout: float
    redis_socket_connect_timeout: float

    # Admin bootstrap (optional, env-based; no hardcoded secrets)
    admin_bootstrap_email: str | None
    admin_bootstrap_password: str | None

    # File storage
    storage_path: str
    max_upload_size_mb: int
    allowed_mime_types: list[str]


def _bool(value: str, default: bool = False) -> bool:
    return value.strip().lower() in {"true", "1", "yes", "on"}


def load_settings() -> Settings:
    env = os.getenv("ENVIRONMENT", "development").strip().lower()
    is_prod = env == "production"
    cookie_secure_default = "true" if is_prod else "false"
    return Settings(
        app_name=os.getenv("APP_NAME", "CareBridge AI"),
        app_version=os.getenv("APP_VERSION", "0.1.0"),
        environment=env,
        debug=_bool(os.getenv("DEBUG", "false")),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./carebridge.db"),
        database_echo=_bool(os.getenv("DATABASE_ECHO", "false")),
        session_idle_timeout_minutes=int(
            os.getenv("SESSION_IDLE_TIMEOUT_MINUTES", "30")
        ),
        session_absolute_timeout_hours=int(
            os.getenv("SESSION_ABSOLUTE_TIMEOUT_HOURS", "8")
        ),
        cookie_secure=_bool(os.getenv("COOKIE_SECURE", cookie_secure_default)),
        cookie_samesite=os.getenv("COOKIE_SAMESITE", "Lax"),
        cookie_domain=os.getenv("COOKIE_DOMAIN") or None,
        session_cookie_name=os.getenv("SESSION_COOKIE_NAME", "session_token"),
        csrf_cookie_name=os.getenv("CSRF_COOKIE_NAME", "csrf_token"),
        csrf_header_name=os.getenv("CSRF_HEADER_NAME", "X-CSRF-Token"),
        auth_rate_limit_attempts=int(os.getenv("AUTH_RATE_LIMIT_ATTEMPTS", "5")),
        auth_rate_limit_window_seconds=int(
            os.getenv("AUTH_RATE_LIMIT_WINDOW_SECONDS", "300")
        ),
        redis_url=os.getenv("REDIS_URL") or None,
        redis_socket_timeout=float(os.getenv("REDIS_SOCKET_TIMEOUT", "2.0")),
        redis_socket_connect_timeout=float(
            os.getenv("REDIS_SOCKET_CONNECT_TIMEOUT", "2.0")
        ),
        admin_bootstrap_email=os.getenv("ADMIN_BOOTSTRAP_EMAIL") or None,
        admin_bootstrap_password=os.getenv("ADMIN_BOOTSTRAP_PASSWORD") or None,
        storage_path=os.getenv("STORAGE_PATH", "./storage"),
        max_upload_size_mb=int(os.getenv("MAX_UPLOAD_SIZE_MB", "10")),
        allowed_mime_types=os.getenv(
            "ALLOWED_MIME_TYPES", "application/pdf,image/jpeg,image/png"
        ).split(","),
    )


settings = load_settings()
