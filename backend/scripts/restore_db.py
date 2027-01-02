#!/usr/bin/env python3
"""Authenticated PostgreSQL restore for CareBridge AI.

Format: ``b"CBK1" || nonce(12) || AES-256-GCM(gzip(pg_dump))``.
Requires explicit ``RESTORE_CONFIRM=yes``. The backup is verified before any
change is made to the target database.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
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
        raise RuntimeError("database URL must use a PostgreSQL scheme")
    if not parsed.hostname or not parsed.path or parsed.path == "/":
        raise RuntimeError("database URL must include host and database name")
    return {
        "host": parsed.hostname,
        "port": str(parsed.port or 5432),
        "user": parsed.username or "",
        "password": parsed.password or "",
        "dbname": parsed.path.lstrip("/"),
    }


def decrypt_backup(key: bytes, blob: bytes) -> bytes:
    """Verify and decrypt CBK1 data. Rejects wrong keys and corrupt data."""
    import gzip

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


def restore_backup() -> None:
    if os.getenv("RESTORE_CONFIRM", "").lower() != "yes":
        raise RuntimeError("RESTORE_CONFIRM=yes is required before restoring")

    encrypted_backup = Path(_require_env("ENCRYPTED_BACKUP"))
    if not encrypted_backup.is_file():
        raise RuntimeError(f"backup file not found: {encrypted_backup}")

    target_url = _require_env("TARGET_DATABASE_URL")
    db = _parse_database_url(target_url)
    key = _load_key()
    if len(key) != KEY_SIZE:
        raise RuntimeError(f"key must be exactly {KEY_SIZE} bytes")

    blob = encrypted_backup.read_bytes()
    plaintext = decrypt_backup(key, blob)

    fd, dump_path = tempfile.mkstemp(prefix="carebridge_restore_", suffix=".dump")
    os.close(fd)
    dump_file = Path(dump_path)
    try:
        dump_file.write_bytes(plaintext)
        os.chmod(dump_file, 0o600)

        env = dict(os.environ)
        if db["password"]:
            env["PGPASSWORD"] = db["password"]
        subprocess.run(
            [
                "pg_restore",
                "-h",
                db["host"],
                "-p",
                db["port"],
                "-U",
                db["user"],
                "-d",
                db["dbname"],
                "--single-transaction",
                "--clean",
                "--if-exists",
                str(dump_file),
            ],
            check=True,
            env=env,
        )
    finally:
        dump_file.unlink(missing_ok=True)


def main() -> int:
    try:
        restore_backup()
    except Exception as exc:  # noqa: BLE001
        print(f"Restore failed: {exc}", file=sys.stderr)
        return 1
    print("Restore completed successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
