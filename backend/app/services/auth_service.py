from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import generate_token, hash_password, hash_token, verify_password
from app.models.audit_event import AuditEvent
from app.models.doctor_profile import DoctorProfile
from app.models.patient_profile import PatientProfile
from app.models.session import SessionRecord
from app.models.user import User

DUMMY_HASH = hash_password("dummy-password-for-timing-safety-please-ignore")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == normalize_email(email)).first()


def create_user(
    db: Session, email: str, password: str, role: str, full_name: str | None = None
) -> User:
    user = User(
        email=normalize_email(email),
        password_hash=hash_password(password),
        role=role,
        status="active",
    )
    db.add(user)
    db.flush()
    if role == "patient":
        db.add(PatientProfile(user_id=user.id, full_name=full_name))
    elif role == "doctor":
        db.add(
            DoctorProfile(
                user_id=user.id, full_name=full_name, verification_status="pending"
            )
        )
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, email: str, password: str) -> User | None:
    user = get_user_by_email(db, email)
    if user is None:
        verify_password(password, DUMMY_HASH)
        return None
    if not user.is_active():
        verify_password(password, user.password_hash)
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def create_session(
    db: Session,
    user: User,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[str, SessionRecord]:
    raw_token = generate_token(32)
    csrf_raw = generate_token(32)
    now = datetime.now(UTC)
    expires = now + timedelta(hours=settings.session_absolute_timeout_hours)
    record = SessionRecord(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        csrf_token_hash=hash_token(csrf_raw),
        created_at=now,
        last_activity_at=now,
        expires_at=expires,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(record)
    user.last_login_at = now
    db.commit()
    db.refresh(record)
    # Return raw token + csrf token combined? We need both. Return tuple of (session_raw, csrf_raw, record)
    return raw_token, csrf_raw, record


def get_session_by_token(db: Session, raw_token: str) -> SessionRecord | None:
    if not raw_token:
        return None
    th = hash_token(raw_token)
    record = db.query(SessionRecord).filter(SessionRecord.token_hash == th).first()
    if record is None:
        return None
    return record


def validate_session(
    db: Session, raw_token: str, idle_minutes: int | None = None
) -> SessionRecord | None:
    if idle_minutes is None:
        idle_minutes = settings.session_idle_timeout_minutes
    record = get_session_by_token(db, raw_token)
    if record is None:
        return None
    if record.is_revoked:
        return None
    now = datetime.now(UTC)
    if record.is_expired(now):
        return None
    if record.is_idle_expired(idle_minutes, now):
        return None
    # sliding renewal
    record.refresh_activity()
    # extend absolute? No, keep absolute. But extend idle by updating last_activity.
    db.commit()
    return record


def revoke_session(db: Session, raw_token: str) -> bool:
    record = get_session_by_token(db, raw_token)
    if record is None:
        return False
    if not record.is_revoked:
        record.revoke()
        db.commit()
    return True


def revoke_all_user_sessions(db: Session, user_id: str) -> int:
    records = (
        db.query(SessionRecord)
        .filter(SessionRecord.user_id == user_id, SessionRecord.revoked_at.is_(None))
        .all()
    )
    for r in records:
        r.revoke()
    db.commit()
    return len(records)


def record_audit(
    db: Session,
    action: str,
    actor: User | None = None,
    target_type: str | None = None,
    target_id: str | None = None,
    outcome: str = "success",
    ip_address: str | None = None,
    user_agent: str | None = None,
    metadata: dict | None = None,
) -> None:
    event = AuditEvent(
        actor_id=actor.id if actor else None,
        actor_role=actor.role if actor else None,
        action=action,
        target_type=target_type,
        target_id=target_id,
        outcome=outcome,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata_json=metadata,
    )
    db.add(event)
    db.commit()


def user_to_response(user: User) -> dict:
    doctor_status = None
    if user.role == "doctor" and user.doctor_profile is not None:
        doctor_status = user.doctor_profile.verification_status
    return {
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "status": user.status,
        "email_verified": user.email_verified,
        "doctor_verification_status": doctor_status,
    }
