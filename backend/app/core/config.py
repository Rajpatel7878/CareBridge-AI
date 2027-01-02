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

    # Document processing / OCR
    ocr_language: str
    extraction_max_chars: int
    extraction_max_pdf_pages: int
    tesseract_cmd: str | None
    ocr_max_pages: int
    ocr_render_dpi: int
    ocr_max_image_pixels: int
    ocr_timeout_seconds: int

    # AI / Gemini (backend only)
    gemini_api_key: str | None
    gemini_model: str
    ai_timeout_seconds: float
    ai_max_retries: int
    ai_simulated_mode: bool
    ai_max_input_chars: int
    ai_max_output_chars: int
    ai_rate_limit_requests: int
    ai_rate_limit_window_seconds: int

    # Phase 13 operational priority (approved operational settings; these are
    # NOT clinical thresholds).
    priority_rule_id: str
    priority_rule_version: str
    priority_report_review_sla_hours: int
    priority_referral_pending_sla_hours: int
    priority_appointment_coordination_window_hours: int

    # Data retention (destructive actions stay disabled until approved)
    retention_dry_run: bool
    retention_deletion_approved: bool
    retention_clinical_days: int
    retention_ai_analysis_days: int

    # Production domain and TLS (EXT-11)
    app_domain: str | None
    acme_email: str | None
    tls_mode: str
    tls_cert_path: str
    tls_key_path: str
    http_to_https_redirect: bool
    public_base_url: str | None


def _bool(value: str, default: bool = False) -> bool:
    return value.strip().lower() in {"true", "1", "yes", "on"}


def _clamp_int(value: str, default: int, minimum: int, maximum: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = default
    return max(minimum, min(maximum, parsed))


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
        ocr_language=os.getenv("OCR_LANGUAGE", "eng"),
        extraction_max_chars=int(os.getenv("EXTRACTION_MAX_CHARS", "200000")),
        extraction_max_pdf_pages=_clamp_int(
            os.getenv("EXTRACTION_MAX_PDF_PAGES", "200"), 200, 1, 1000
        ),
        tesseract_cmd=os.getenv("TESSERACT_CMD") or None,
        ocr_max_pages=_clamp_int(os.getenv("OCR_MAX_PAGES", "20"), 20, 1, 200),
        ocr_render_dpi=_clamp_int(os.getenv("OCR_RENDER_DPI", "200"), 200, 72, 400),
        ocr_max_image_pixels=_clamp_int(
            os.getenv("OCR_MAX_IMAGE_PIXELS", "40000000"), 40000000, 1000000, 200000000
        ),
        ocr_timeout_seconds=_clamp_int(
            os.getenv("OCR_TIMEOUT_SECONDS", "30"), 30, 1, 300
        ),
        gemini_api_key=os.getenv("GEMINI_API_KEY") or None,
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
        ai_timeout_seconds=max(
            1.0, min(120.0, float(os.getenv("AI_TIMEOUT_SECONDS", "30")))
        ),
        ai_max_retries=_clamp_int(os.getenv("AI_MAX_RETRIES", "1"), 1, 0, 2),
        ai_simulated_mode=_bool(os.getenv("AI_SIMULATED_MODE", "false")),
        ai_max_input_chars=_clamp_int(
            os.getenv("AI_MAX_INPUT_CHARS", "30000"), 30000, 1000, 100000
        ),
        ai_max_output_chars=_clamp_int(
            os.getenv("AI_MAX_OUTPUT_CHARS", "60000"), 60000, 2000, 200000
        ),
        ai_rate_limit_requests=_clamp_int(
            os.getenv("AI_RATE_LIMIT_REQUESTS", "5"), 5, 1, 100
        ),
        ai_rate_limit_window_seconds=_clamp_int(
            os.getenv("AI_RATE_LIMIT_WINDOW_SECONDS", "300"), 300, 10, 86400
        ),
        priority_rule_id=os.getenv(
            "PRIORITY_RULE_ID", "carebridge-operational-priority"
        ),
        priority_rule_version=os.getenv("PRIORITY_RULE_VERSION", "2026.12-v1"),
        priority_report_review_sla_hours=_clamp_int(
            os.getenv("PRIORITY_REPORT_REVIEW_SLA_HOURS", "48"), 48, 1, 720
        ),
        priority_referral_pending_sla_hours=_clamp_int(
            os.getenv("PRIORITY_REFERRAL_PENDING_SLA_HOURS", "48"), 48, 1, 720
        ),
        priority_appointment_coordination_window_hours=_clamp_int(
            os.getenv("PRIORITY_APPOINTMENT_COORDINATION_WINDOW_HOURS", "72"),
            72,
            1,
            720,
        ),
        retention_dry_run=_bool(os.getenv("RETENTION_DRY_RUN", "true"), True),
        retention_deletion_approved=_bool(
            os.getenv("RETENTION_DELETION_APPROVED", "false"), False
        ),
        retention_clinical_days=_clamp_int(
            os.getenv("RETENTION_CLINICAL_DAYS", "30"), 30, 1, 3650
        ),
        retention_ai_analysis_days=_clamp_int(
            os.getenv("RETENTION_AI_ANALYSIS_DAYS", "0"), 0, 0, 3650
        ),
        app_domain=os.getenv("APP_DOMAIN") or None,
        acme_email=os.getenv("ACME_EMAIL") or None,
        tls_mode=os.getenv("TLS_MODE", "development"),
        tls_cert_path=os.getenv("TLS_CERT_PATH") or None,
        tls_key_path=os.getenv("TLS_KEY_PATH") or None,
        http_to_https_redirect=_bool(os.getenv("HTTP_TO_HTTPS_REDIRECT", "true")),
        public_base_url=os.getenv("PUBLIC_BASE_URL") or None,
    )


settings = load_settings()
