"""Notification API endpoints for CareBridge AI API v1."""

from datetime import UTC

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.core.database import get_db
from app.models.notification import Notification
from app.models.user import User

router = APIRouter(tags=["notifications"])


@router.get("/")
def list_notifications(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    limit: int = 20,
    offset: int = 0,
):
    """GET /api/v1/notifications - List current user's notifications."""
    query = db.query(Notification).filter(Notification.recipient_user_id == user.id)
    total = query.count()
    notifications = query.offset(offset).limit(limit).all()
    return {
        "items": [
            {
                "id": n.id,
                "recipient_user_id": n.recipient_user_id,
                "notification_type": n.notification_type,
                "title": n.title,
                "message": n.message,
                "read_at": n.read_at,
                "created_at": n.created_at,
                "related_entity_type": n.related_entity_type,
                "related_entity_id": n.related_entity_id,
            }
            for n in notifications
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/unread-count")
def unread_count(
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
):
    """GET /api/v1/notifications/unread-count - Get unread notification count."""
    count = (
        db.query(Notification)
        .filter(
            Notification.recipient_user_id == user.id,
            Notification.read_at.is_(None),
        )
        .count()
    )
    return {"unread_count": count}


@router.post("/{notification_id}/read")
def mark_read(
    notification_id: str = Path(max_length=36),
    user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
    _csrf=Depends(verify_csrf),  # noqa: B008
):
    """POST /api/v1/notifications/{notification_id}/read - Mark notification as read."""
    notification = (
        db.query(Notification).filter(Notification.id == notification_id).first()
    )
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    if notification.recipient_user_id != user.id:
        raise HTTPException(status_code=403, detail="Forbidden")
    from datetime import datetime

    notification.read_at = datetime.now(UTC)
    db.commit()
    return {"id": notification.id, "read_at": notification.read_at}
