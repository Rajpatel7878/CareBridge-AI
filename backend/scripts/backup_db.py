#!/usr/bin/env python3
"""Authenticated PostgreSQL backup for CareBridge AI.

Backup format (CBK1): ``b"CBK1" || nonce(12) || AES-256-GCM(gzip(pg_dump))``.

The encryption key comes from the configured backup key provider (default:
``BACKUP_ENCRYPTION_KEY`` env var, base64-encoded 32 bytes). The key is never
written to disk, logged, or included in command-line arguments.
"""

from __future__ import annotations

import gzip
import os
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlparse

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.backup_key_provider import (
    KEY_SIZE,
    load_backup_key,
)

MAGIC = b"CBK1"
NONCE_SIZE = 12


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} is required")
    return value


def _load_key() -> bytes:
    return load_backup_key()


def _parse_database_url(url: str) -> dict[str, str]:
    parsed = urlparse(url)
    if parsed.scheme not in {"postgresql", "postgresql+psycopg"}:
        raise RuntimeError("DATABASE_URL must use a PostgreSQL scheme")
    if not parsed.hostname or not parsed.path or parsed.path == "/":
        raise RuntimeError("DATABASE_URL must include host and database name")
    return {
        "host": parsed.hostname,
        "port": str(parsed.port or 5432),
        "user": parsed.username or "",
        "password": parsed.password or "",
        "dbname": parsed.path.lstrip("/"),
    }


def encrypt_backup(key: bytes, plaintext: bytes) -> bytes:
    """Encrypt *plaintext* (a pg_dump payload) into CBK1 format."""
    if len(key) != KEY_SIZE:
        raise ValueError(f"key must be exactly {KEY_SIZE} bytes")
    payload = gzip.compress(plaintext)
    nonce = os.urandom(NONCE_SIZE)
    ciphertext = AESGCM(key).encrypt(nonce, payload, None)
    return MAGIC + nonce + ciphertext


def decrypt_backup(key: bytes, blob: bytes) -> bytes:
    """Validate and decrypt CBK1 data. Rejects wrong keys and corrupt data."""
    if not blob.startswith(MAGIC):
        raise RuntimeError("backup file has an unknown or corrupted format")
    if len(blob) < len(MAGIC) + NONCE_SIZE + 16:
        raise RuntimeError("backup file is truncated")
    nonce = blob[len(MAGIC) : len(MAGIC) + NONCE_SIZE]
    ciphertext = blob[len(MAGIC) + NONCE_SIZE :]
    try:
        payload = AESGCM(key).decrypt(nonce, ciphertext, None)
    except InvalidTag as exc:
        raise RuntimeError(
            "backup authentication failed: incorrect key or modified data"
        ) from exc
    try:
        return gzip.decompress(payload)
    except Exception as exc:
        raise RuntimeError("backup payload is corrupted") from exc


def create_backup() -> Path:
    database_url = _require_env("DATABASE_URL")
    backup_dir = Path(os.getenv("BACKUP_DIR", "/var/backups/carebridge"))
    retention_days = int(os.getenv("BACKUP_RETENTION_DAYS", "30"))
    db = _parse_database_url(database_url)
    key = _load_key()

    backup_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(backup_dir, 0o700)

    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    encrypted_path = backup_dir / f"carebridge_{timestamp}.dump.gz.enc"

    fd, dump_path = tempfile.mkstemp(prefix="carebridge_dump_", suffix=".dump")
    os.close(fd)
    dump_file = Path(dump_path)
    os.chmod(dump_file, 0o600)
    try:
        env = dict(os.environ)
        if db["password"]:
            env["PGPASSWORD"] = db["password"]
        subprocess.run(
            [
                "pg_dump",
                "-h",
                db["host"],
                "-p",
                db["port"],
                "-U",
                db["user"],
                "-d",
                db["dbname"],
                "-F",
                "c",
                "-f",
                str(dump_file),
            ],
            check=True,
            env=env,
        )

        plaintext = dump_file.read_bytes()
        blob = encrypt_backup(key, plaintext)
        # Write atomically so an interrupted backup never looks complete.
        tmp_out = encrypted_path.with_suffix(encrypted_path.suffix + ".partial")
        tmp_out.write_bytes(blob)
        os.chmod(tmp_out, 0o600)
        tmp_out.replace(encrypted_path)
        os.chmod(encrypted_path, 0o600)

        # Retention cleanup.
        cutoff = time.time() - (retention_days * 86400)
        for old in backup_dir.glob("carebridge_*.dump.gz.enc"):
            if old != encrypted_path and old.stat().st_mtime < cutoff:
                old.unlink(missing_ok=True)

        return encrypted_path
    finally:
        dump_file.unlink(missing_ok=True)


def main() -> int:
    try:
        path = create_backup()
    except Exception as exc:  # noqa: BLE001
        print(f"Backup failed: {exc}", file=sys.stderr)
        return 1
    print(f"Backup completed: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
