# Disaster Recovery Plan — CareBridge AI

**Date:** 2027-01-02
**Status:** Backup/restore implementation **VERIFIED** on an isolated synthetic PostgreSQL 17 database. Scheduled
automation, offsite storage, monitoring, and legal retention approval remain external operational/legal items.

## 1. Backup Strategy

- **Method:** `backend/scripts/backup_db.py` (wrapper `backup_db.sh`).
- **Database:** PostgreSQL `pg_dump -F c` (custom format).
- **Encryption:** AES-256-GCM, authenticated. Format CBK1: `b"CBK1" || nonce(12) || AES-256-GCM(gzip(pg_dump))`.
- **Key:** supplied through key provider (`BACKUP_KEY_PROVIDER`, default `env` → `BACKUP_ENCRYPTION_KEY`,
  base64-encoded exactly 32 bytes). Never stored in repo, logs, backup files, or command-line arguments.
- **Storage:** `BACKUP_DIR` (default `/var/backups/carebridge`), directory mode `0700`, file mode `0600`.
- **Atomicity:** encrypted output written to `.partial` then renamed; temporary plaintext dump removed in `finally`.
- **Retention:** files older than `BACKUP_RETENTION_DAYS` (default 30) are deleted after a successful backup. This
  default requires legal/operations approval.
- **Integrity:** non-empty CBK1 file; authenticated tag verifies on restore.

### Key lifecycle and external managers

- Current verified provider: environment variable injection (`EnvKeyProvider`).
- Integration boundary: `VaultKeyProvider`, `AWSKMSKeyProvider`, `AzureKeyVaultKeyProvider` in
  `backend/app/services/backup_key_provider.py`. They fail closed with `KeyProviderNotConfigured` or
  `KeyProviderUnavailable`; no credentials are invented and no adapter is claimed active.
- Rotation: create a new key in the provider, keep the old key available for restore verification, take a fresh backup
  under the new key, verify restore of the new backup, then retire the old key per policy. Document key version with
  each backup externally (not inside the file).
- Access control: only backup/restore operators and the application secret manager may read the key.
- Loss of key: encrypted backups are unrecoverable (authenticated encryption). Maintain escrow/rotation procedure and
  test recovery before relying on backups.
- Never store keys in repository, logs, backups, or plaintext configuration files.

## 2. Restore Procedure

Script: `backend/scripts/restore_db.py` (wrapper `restore_db.sh`).

1. Set `ENCRYPTED_BACKUP`, `TARGET_DATABASE_URL`, key provider variables, and `RESTORE_CONFIRM=yes`.
2. Script validates CBK1 magic, minimum length, AES-GCM authentication, and gzip decompression **before** any DB
   change. Wrong key or modified/truncated data fails with a clear error.
3. Decrypted dump is written to a temporary file (`0600`), restored with `pg_restore --single-transaction --clean
   --if-exists`, then the temp file is deleted.
4. Target database must exist. Do not point a restore at a production database without explicit authorization.
5. Verify schema, row counts, and critical synthetic records after restore.

## 3. Verification Performed (2027-01-02)

- Isolated PostgreSQL 17 databases on `127.0.0.1:55432`: `carebridge_backup_src` → `carebridge_backup_dst`.
- Source migrated to head and seeded with synthetic users/reports/assignments/reviews/follow-ups/referrals.
- Backup created (CBK1), wrong-key restore rejected (`backup authentication failed`), valid restore succeeded.
- Parity check: **21 tables, 23 rows, indexes and constraints identical — PASS**.
- Unit tests cover wrong key, corrupted ciphertext, bad magic, truncation, confirmation requirement, key validation,
  retention cleanup, atomic output, and key-provider fail-closed behaviour.

## 4. Failure Handling

| Scenario | Behaviour |
|---|---|
| Missing `BACKUP_ENCRYPTION_KEY` / invalid key | Backup/restore fails with clear error; no output/change. |
| Interrupted backup | Only `.partial` file may remain; final `.enc` is not created; temp dump removed. |
| Corrupted or truncated backup | Restore rejects before `pg_restore`. |
| Wrong key | Authentication failure; restore rejects before `pg_restore`. |
| `pg_restore` failure | `--single-transaction` prevents partial restore; temp file removed. |
| Missing `RESTORE_CONFIRM=yes` | Restore refuses to run. |
| Target has existing objects | `--clean --if-exists` replaces objects inside the transaction. |
| Key lost | Backups unrecoverable; follow key escrow procedure. |

## 5. Operational Requirements (External)

- Schedule daily backups with success/failure alerting (external ops infrastructure).
- Store backups offsite/encrypted with approved retention and deletion propagation.
- Perform periodic restore drills and record results.
- Approve backup retention, legal hold, and deletion propagation with legal/compliance.
- For Vault/AWS KMS/Azure Key Vault, implement and verify the adapter before enabling the corresponding provider.

## 6. Known Limitations

- POSIX permission modes are set in code; Windows test environment cannot confirm POSIX ownership/permissions.
- No automated backup scheduler or monitoring is configured in this repository.
- Production restore was not performed (and must not be without authorization).
