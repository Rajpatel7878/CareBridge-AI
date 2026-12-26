from collections.abc import Callable

from fastapi import Cookie, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core import config as _config_mod
from app.core.database import get_db
from app.core.security import constant_time_compare, hash_token
from app.models.session import SessionRecord
from app.models.user import User
from app.services.auth_service import validate_session


def get_current_session(
    request: Request,
    session_token: str | None = Cookie(
        default=None, alias=_config_mod.settings.session_cookie_name
    ),
    db: Session = Depends(get_db),  # noqa: B008
) -> SessionRecord:
    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated"
        )
    record = validate_session(
        db, session_token, _config_mod.settings.session_idle_timeout_minutes
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session",
        )
    user = record.user
    if user is None or not user.is_active():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Account inactive"
        )
    return record


def get_current_user(
    session: SessionRecord = Depends(get_current_session),  # noqa: B008
) -> User:
    return session.user


def require_roles(*roles: str) -> Callable:
    def checker(user: User = Depends(get_current_user)) -> User:  # noqa: B008
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden"
            )
        return user

    return checker


def verify_csrf(
    request: Request,
    session: SessionRecord = Depends(get_current_session),  # noqa: B008
) -> None:
    cookie_name = _config_mod.settings.csrf_cookie_name
    cookie_token = request.cookies.get(cookie_name)
    header_token = request.headers.get(_config_mod.settings.csrf_header_name)
    if not cookie_token or not header_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="CSRF token missing"
        )
    if not constant_time_compare(cookie_token, header_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="CSRF token mismatch"
        )
    if session.csrf_token_hash is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="CSRF not issued"
        )
    if hash_token(cookie_token) != session.csrf_token_hash:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="CSRF token invalid"
        )
