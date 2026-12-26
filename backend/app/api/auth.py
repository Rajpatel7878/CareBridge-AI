"""Authentication router for CareBridge AI.

Handles registration, login, logout, and session management.
Rate limiting uses a shared backend (Redis in production, in-memory in dev).
CSRF follows double-submit cookie pattern with session binding.
"""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_session, get_current_user, verify_csrf
from app.core import config as _config_mod
from app.core.database import get_db
from app.core.rate_limiter import RateLimitUnavailableError, get_rate_limiter
from app.core.security import hash_token
from app.models.session import SessionRecord
from app.models.user import User
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserResponse
from app.services.auth_service import (
    authenticate,
    create_session,
    create_user,
    get_user_by_email,
    record_audit,
    revoke_session,
    user_to_response,
)

router = APIRouter(prefix="/auth", tags=["auth"])

# Rate limiter is fetched lazily so tests can override via set_rate_limiter().


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _rate_limit_check(ip: str) -> None:
    """Check rate limit for login attempts from *ip*.

    Raises HTTP 429 if the limit is exceeded.
    In production, Redis-backed limiter is shared across workers.
    In development, in-memory per-process limiter is used.
    """
    try:
        limit = int(_config_mod.settings.auth_rate_limit_attempts)
        window = int(_config_mod.settings.auth_rate_limit_window_seconds)
        limiter = get_rate_limiter()
        allowed = limiter.check(ip, limit, window)
    except RateLimitUnavailableError:
        # Production fail-safe: Redis unavailable = reject the request
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service temporarily unavailable",
        )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many attempts"
        )


def _set_auth_cookies(
    response: Response, session_raw: str, csrf_raw: str, expires_hours: int
):
    response.set_cookie(
        key=_config_mod.settings.session_cookie_name,
        value=session_raw,
        httponly=True,
        secure=_config_mod.settings.cookie_secure,
        samesite=_config_mod.settings.cookie_samesite,
        path="/",
        max_age=expires_hours * 3600,
        domain=_config_mod.settings.cookie_domain,
    )
    response.set_cookie(
        key=_config_mod.settings.csrf_cookie_name,
        value=csrf_raw,
        httponly=False,
        secure=_config_mod.settings.cookie_secure,
        samesite=_config_mod.settings.cookie_samesite,
        path="/",
        max_age=expires_hours * 3600,
        domain=_config_mod.settings.cookie_domain,
    )


def _clear_auth_cookies(response: Response):
    response.delete_cookie(
        key=_config_mod.settings.session_cookie_name,
        path="/",
        domain=_config_mod.settings.cookie_domain,
    )
    response.delete_cookie(
        key=_config_mod.settings.csrf_cookie_name,
        path="/",
        domain=_config_mod.settings.cookie_domain,
    )


@router.post(
    "/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED
)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),  # noqa: B008
):
    if get_user_by_email(db, payload.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
        )
    # admin registration is never allowed publicly
    if payload.role == "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    try:
        user = create_user(
            db, payload.email, payload.password, payload.role, payload.full_name
        )
    except Exception:  # noqa: BLE001
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Registration failed"
        )
    # auto-login: create session
    session_raw, csrf_raw, record = create_session(
        db,
        user,
        ip_address=_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    # store csrf hash on session record
    record.csrf_token_hash = hash_token(csrf_raw)
    db.commit()
    _set_auth_cookies(
        response,
        session_raw,
        csrf_raw,
        _config_mod.settings.session_absolute_timeout_hours,
    )
    record_audit(
        db,
        action="auth.register",
        actor=user,
        target_type="user",
        target_id=user.id,
        ip_address=_client_ip(request),
        user_agent=request.headers.get("user-agent"),
        metadata={"role": user.role},
    )
    return AuthResponse(user=UserResponse(**user_to_response(user)))


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),  # noqa: B008
):
    ip = _client_ip(request)
    _rate_limit_check(ip)
    user = authenticate(db, payload.email, payload.password)
    if user is None:
        record_audit(
            db,
            action="auth.login_failed",
            actor=None,
            outcome="failure",
            ip_address=ip,
            user_agent=request.headers.get("user-agent"),
            metadata={"email": payload.email},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
        )
    session_raw, csrf_raw, record = create_session(
        db, user, ip_address=ip, user_agent=request.headers.get("user-agent")
    )
    record.csrf_token_hash = hash_token(csrf_raw)
    db.commit()
    _set_auth_cookies(
        response,
        session_raw,
        csrf_raw,
        _config_mod.settings.session_absolute_timeout_hours,
    )
    record_audit(
        db,
        action="auth.login_success",
        actor=user,
        target_type="user",
        target_id=user.id,
        ip_address=ip,
        user_agent=request.headers.get("user-agent"),
    )
    return AuthResponse(user=UserResponse(**user_to_response(user)))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    response: Response,
    session: SessionRecord = Depends(get_current_session),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    raw_token = request.cookies.get(_config_mod.settings.session_cookie_name)
    user = session.user
    if raw_token:
        revoke_session(db, raw_token)
    _clear_auth_cookies(response)
    record_audit(
        db,
        action="auth.logout",
        actor=user,
        target_type="session",
        target_id=str(session.id),
        ip_address=_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )


@router.get("/me", response_model=UserResponse)
def me(
    user: User = Depends(get_current_user),  # noqa: B008
    session: SessionRecord = Depends(get_current_session),  # noqa: B008
):
    return UserResponse(**user_to_response(user))
