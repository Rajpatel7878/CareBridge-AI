"""PHI-aware logging configuration and redaction helpers.

Redaction runs in two layers:
1. ``RedactFilter`` rewrites LogRecord messages, args, and extra fields
   (including nested dicts/lists and JSON-like strings).
2. ``RedactingFormatter`` redacts the final formatted output, which also
   covers exception messages, tracebacks, and stack traces.

Sensitive structured field names (passwords, tokens, cookies, report text,
names, addresses, phone numbers, identifiers) are replaced entirely.
"""

from __future__ import annotations

import json
import logging
import os
import re
import sys
from typing import Any

from app.core.config import settings

# ---------------------------------------------------------------------------
# Value patterns (ordered most specific first)
# ---------------------------------------------------------------------------

_SENSITIVE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # Authorization bearer / basic tokens
    (
        re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}"),
        r"\1 [REDACTED_TOKEN]",
    ),
    # key=value or key: value secrets in free text
    (
        re.compile(
            r"(?i)\b(password|passwd|pwd|secret|token|api[_-]?key|apikey|"
            r"authorization|cookie|set-cookie|session[_-]?(?:id|token)?|"
            r"csrf[_-]?token|access[_-]?token|refresh[_-]?token|"
            r"private[_-]?key|encryption[_-]?key)\b"
            r"(\s*[=:]\s*)"
            r'("[^"]*"|\'[^\']*\'|[^\s,;&]+)'
        ),
        r"\1\2[REDACTED]",
    ),
    # JSON-style "key": "value" for the same secret field names
    (
        re.compile(
            r'(?i)("(?:password|passwd|pwd|secret|token|api[_-]?key|apikey|'
            r"authorization|cookie|session[_-]?(?:id|token)?|csrf[_-]?token|"
            r"access[_-]?token|refresh[_-]?token|private[_-]?key|"
            r'encryption[_-]?key)"\s*:\s*)"[^"]*"'
        ),
        r"\1[REDACTED]",
    ),
    # Provider API keys
    (
        re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
        "[REDACTED_API_KEY]",
    ),
    (
        re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"),
        "[REDACTED_API_KEY]",
    ),
    (
        re.compile(r"\b(?:ghp|gho|ghs|ghr)_[A-Za-z0-9]{20,}\b"),
        "[REDACTED_API_KEY]",
    ),
    (
        re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
        "[REDACTED_API_KEY]",
    ),
    (
        re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
        "[REDACTED_API_KEY]",
    ),
    (
        re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
        "[REDACTED_API_KEY]",
    ),
    # JWT tokens
    (
        re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
        "[REDACTED_TOKEN]",
    ),
    # Email addresses
    (
        re.compile(r"\b[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}\b"),
        "[REDACTED_EMAIL]",
    ),
    # Phone numbers: international/US-style and Indian 10-digit mobile numbers
    (
        re.compile(
            r"(?<!\d)(?:\+?\d{1,3}[\s-]?)?(?:\(\d{2,4}\)[\s-]?)?"
            r"\d{3}[\s-]?\d{3}[\s-]?\d{4}(?!\d)"
        ),
        "[REDACTED_PHONE]",
    ),
    (
        re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)"),
        "[REDACTED_PHONE]",
    ),
    # SSN
    (
        re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
        "[REDACTED_SSN]",
    ),
    # Patient / medical record identifiers (PAT-12345, MRN: 123456, PID-...)
    (
        re.compile(r"\b(?:PAT|MRN|PID|UHID)(?:[\s\-_:#]{0,2})\d{4,}\b", re.IGNORECASE),
        "[REDACTED_PATIENT_ID]",
    ),
    # Date of birth labels
    (
        re.compile(
            r"(?i)\b(?:dob|date[ _]of[ _]birth)\b\s*[:=]?\s*"
            r"\d{1,4}[-/]\d{1,2}[-/]\d{1,4}"
        ),
        "[REDACTED_DOB]",
    ),
    # Long numeric identifiers (e.g., Aadhaar / MRN-like sequences)
    (
        re.compile(r"\b\d{12,}\b"),
        "[REDACTED_NUMBER]",
    ),
]

# Structured field names whose values are always redacted. Matching is
# case-insensitive on the normalized key (lowercase, "_" and "-" removed).
_SENSITIVE_KEYS = {
    "password",
    "passwd",
    "pwd",
    "passwordhash",
    "secret",
    "token",
    "sessiontoken",
    "sessionid",
    "session",
    "accesstoken",
    "refreshtoken",
    "csrftoken",
    "apikey",
    "authorization",
    "cookie",
    "setcookie",
    "privatekey",
    "encryptionkey",
    "backupencryptionkey",
    "geminiapikey",
    "credential",
    "credentials",
    "email",
    "phone",
    "contactphone",
    "address",
    "fullname",
    "patientname",
    "doctorname",
    "name",
    "firstname",
    "lastname",
    "mrn",
    "patientid",
    "ssn",
    "dob",
    "dateofbirth",
    "extractedtext",
    "reporttext",
    "documenttext",
    "medicaltext",
    "medicalreport",
    "reportcontent",
    "documentcontent",
    "clinicalnotes",
    "clinicalnote",
    "note",
    "notes",
    "prompt",
    "aiprompt",
    "airesponse",
    "userprompt",
    "responsebody",
    "requestbody",
    "body",
    "content",
}

# Standard LogRecord attributes that must not be redacted/removed.
_STANDARD_RECORD_ATTRS = set(
    logging.LogRecord(
        "name", logging.INFO, "path", 0, "msg", (), None, func="func"
    ).__dict__.keys()
) | {"message", "asctime"}


def _normalize_key(key: str) -> str:
    return re.sub(r"[^a-z0-9]", "", key.lower())


def _is_sensitive_key(key: str) -> bool:
    normalized = _normalize_key(key)
    if normalized in _SENSITIVE_KEYS:
        return True
    return any(
        marker in normalized
        for marker in (
            "password",
            "passwd",
            "secret",
            "apikey",
            "authorization",
            "cookie",
            "csrftoken",
            "sessiontoken",
            "accesstoken",
            "refreshtoken",
            "privatekey",
            "encryptionkey",
            "extractedtext",
            "reporttext",
            "patientid",
            "mrn",
        )
    )


def redact_string(msg: str) -> str:
    """Return *msg* with known sensitive patterns replaced."""
    for pattern, replacement in _SENSITIVE_PATTERNS:
        msg = pattern.sub(replacement, msg)
    return msg


def redact_value(value: Any, key: str | None = None) -> Any:
    """Recursively redact a value (dict, list, tuple, JSON string, scalar)."""
    if key is not None and _is_sensitive_key(key):
        return "[REDACTED]"
    if isinstance(value, str):
        stripped = value.strip()
        if stripped[:1] in ("{", "[") and stripped[-1:] in ("}", "]"):
            try:
                parsed = json.loads(stripped)
            except (ValueError, TypeError):
                return redact_string(value)
            return json.dumps(redact_value(parsed), default=str)
        return redact_string(value)
    if isinstance(value, dict):
        return {k: redact_value(v, str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_value(v) for v in value]
    if isinstance(value, tuple):
        return tuple(redact_value(v) for v in value)
    if isinstance(value, set):
        return {redact_value(v) for v in value}
    return value


def redact_message(msg: str) -> str:
    """Backward-compatible alias for ``redact_string``."""
    return redact_string(msg)


def redact_struct(data: Any) -> Any:
    """Public helper for redacting structured payloads before logging."""
    return redact_value(data)


class RedactFilter(logging.Filter):
    """Redact messages, args, and extra fields on every LogRecord."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact_value(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = redact_value(record.args)
            elif isinstance(record.args, tuple):
                record.args = tuple(redact_value(a) for a in record.args)
            else:
                record.args = redact_value(record.args)

        for key, value in list(record.__dict__.items()):
            if key in _STANDARD_RECORD_ATTRS:
                continue
            if isinstance(value, (str, dict, list, tuple)):
                record.__dict__[key] = redact_value(value, key)
        return True


class RedactingFormatter(logging.Formatter):
    """Formatter that redacts the final text, including exceptions/tracebacks."""

    def format(self, record: logging.LogRecord) -> str:
        return redact_string(super().format(record))


def _safe_formatter() -> logging.Formatter:
    return RedactingFormatter("%(asctime)s %(levelname)s %(name)s %(message)s")


def _configure_logger(
    logger: logging.Logger, level: int, *, replace_handlers: bool
) -> None:
    logger.setLevel(level)
    if replace_handlers:
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(level)
        handler.setFormatter(_safe_formatter())
        handler.addFilter(RedactFilter())
        logger.addHandler(handler)
    else:
        for handler in logger.handlers:
            handler.setFormatter(_safe_formatter())
            if not any(isinstance(f, RedactFilter) for f in handler.filters):
                handler.addFilter(RedactFilter())


def configure_logging() -> None:
    """Configure root and third-party loggers with PHI redaction enabled."""
    level_name = os.getenv("LOG_LEVEL", settings.log_level).upper()
    level = getattr(logging, level_name, logging.INFO)

    root_logger = logging.getLogger()
    _configure_logger(root_logger, level, replace_handlers=True)

    # Uvicorn configures its own loggers before importing the app; replace
    # their handlers so every request/error line goes through redaction.
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        _configure_logger(logging.getLogger(name), level, replace_handlers=True)

    # Third-party libraries: keep at a safe level and ensure any handler they
    # create uses the redacting formatter/filter.
    third_party_levels = {
        "sqlalchemy.engine": logging.WARNING,
        "httpx": logging.WARNING,
        "httpcore": logging.WARNING,
        "google": logging.WARNING,
        "google_genai": logging.WARNING,
        "redis": logging.WARNING,
    }
    for name, logger_level in third_party_levels.items():
        lib_logger = logging.getLogger(name)
        lib_logger.setLevel(logger_level)
        for handler in lib_logger.handlers:
            handler.setFormatter(_safe_formatter())
            if not any(isinstance(f, RedactFilter) for f in handler.filters):
                handler.addFilter(RedactFilter())
        if not any(isinstance(f, RedactFilter) for f in lib_logger.filters):
            lib_logger.addFilter(RedactFilter())


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
