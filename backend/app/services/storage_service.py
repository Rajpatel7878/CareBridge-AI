"""Secure document storage service for CareBridge AI."""

import uuid
from pathlib import Path

from app.core.config import settings


def _ensure_storage_dir() -> Path:
    """Ensure the storage directory exists."""
    storage_dir = Path(settings.storage_path)
    storage_dir.mkdir(parents=True, exist_ok=True)
    return storage_dir


def generate_storage_key() -> str:
    """Generate a unique storage key (UUID v4 hex)."""
    return uuid.uuid4().hex + ".bin"


def get_file_path(storage_key: str) -> Path:
    """Get the filesystem path for a storage key.

    Defends against path traversal: the storage key must be a plain file name
    (no separators or parent references). Any other value is rejected.
    """
    if not storage_key or storage_key != Path(storage_key).name:
        raise ValueError("Invalid storage key")
    if ".." in storage_key or "/" in storage_key or "\\" in storage_key:
        raise ValueError("Invalid storage key")
    storage_dir = _ensure_storage_dir()
    resolved = (storage_dir / storage_key).resolve()
    if (
        storage_dir.resolve() not in resolved.parents
        and resolved != storage_dir.resolve()
    ):
        raise ValueError("Invalid storage key")
    return resolved


def save_uploaded_file(
    storage_key: str,
    content: bytes,
) -> dict:
    """Save uploaded file content to storage.

    Returns metadata dict with:
    - storage_key: the key used
    - file_path: filesystem path
    - content_length: bytes written
    """
    file_path = get_file_path(storage_key)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_bytes(content)

    return {
        "storage_key": storage_key,
        "file_path": str(file_path),
        "content_length": len(content),
    }


def read_file(storage_key: str) -> bytes | None:
    """Read file content from storage."""
    file_path = get_file_path(storage_key)
    if not file_path.exists():
        return None
    return file_path.read_bytes()


def delete_file(storage_key: str) -> bool:
    """Delete file from storage. Returns True if deleted."""
    file_path = get_file_path(storage_key)
    if file_path.exists():
        file_path.unlink(missing_ok=True)
        return True
    return False


def is_file_allowed(storage_key: str) -> bool:
    """Check if file extension is in allowed MIME types."""
    storage_dir = Path(settings.storage_path)
    if not storage_dir.exists():
        return False

    # Find file with this key
    for p in storage_dir.rglob("*"):
        if p.name == storage_key or p.stem + p.suffix == storage_key:
            mime_type = guess_mime_type(p.name)
            return mime_type in settings.allowed_mime_types
    return False


def guess_mime_type(filename: str) -> str:
    """Guess MIME type from filename extension."""
    import mimetypes

    guessed, _ = mimetypes.guess_type(filename)
    return guessed or "application/octet-stream"
