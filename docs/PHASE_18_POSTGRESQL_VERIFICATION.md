# Phase 18: PostgreSQL Verification

## 1. Status

VERIFIED. PostgreSQL 17.12 is available on this machine (loopback
`127.0.0.1:5432`, user `postgres`). The full backend test suite was executed
against an isolated database `carebridge_test` and all 268 tests passed. All 7
Alembic migrations applied cleanly to a fresh database `carebridge_migrate`
(head: `a7b8c9d0e1f2`).

## 2. Environment

- PostgreSQL 17.12 (Windows x64, MSVC build), listening on `127.0.0.1:5432`.
- Python driver: `psycopg 3.3.11` (already installed).
- SQLAlchemy URL form used: `postgresql+psycopg://postgres:postgres@127.0.0.1:5432/<db>`.
- Isolated databases created for verification only:
  - `carebridge_migrate` (fresh `alembic upgrade head`),
  - `carebridge_test` (full pytest run).
- No production or development database (`backend/carebridge.db`) was modified.

## 3. Setup steps (reproducible)

```bash
cd backend
# Create an isolated test database (one-time)
python -c "import psycopg; c=psycopg.connect('postgresql://postgres:postgres@127.0.0.1:5432/postgres', autocommit=True); c.execute('CREATE DATABASE carebridge_test'); c.close()"

# Run the full suite against PostgreSQL
TEST_DATABASE_URL="postgresql+psycopg://postgres:postgres@127.0.0.1:5432/carebridge_test" \
  ENVIRONMENT=testing .venv/Scripts/python.exe -m pytest -q

# Verify migrations on a fresh database
python -c "import psycopg; c=psycopg.connect('postgresql://postgres:postgres@127.0.0.1:5432/postgres', autocommit=True); c.execute('CREATE DATABASE carebridge_migrate'); c.close()"
DATABASE_URL="postgresql+psycopg://postgres:postgres@127.0.0.1:5432/carebridge_migrate" \
  ENVIRONMENT=testing .venv/Scripts/alembic.exe upgrade head
DATABASE_URL="postgresql+psycopg://postgres:postgres@127.0.0.1:5432/carebridge_migrate" \
  ENVIRONMENT=testing .venv/Scripts/alembic.exe current   # -> a7b8c9d0e1f2 (head)
```

## 4. Migration verification

Command: `alembic upgrade head` on empty `carebridge_migrate`.

Observed chain:

```
Running upgrade  -> 38389878869f, initial auth schema
Running upgrade 38389878869f -> c6c40bdf8b4e, phase 6 database architecture
Running upgrade c6c40bdf8b4e -> 4461efd8e40f, phase 7 consent history preservation
Running upgrade 4461efd8e40f -> 8f33355c0ccf, phase 8 patient profile contact fields
Running upgrade 8f33355c0ccf -> f1a2b3c4d5e6, phase 12 ai analysis history and metadata
Running upgrade f1a2b3c4d5e6 -> a7b8c9d0e1f2, phase 13 operational priority auditability
```

`alembic current`: `a7b8c9d0e1f2 (head)`. Exit code 0.

## 5. Test results

- SQLite (in-memory): 264 passed, 4 skipped (the 4 PostgreSQL-specific tests).
- PostgreSQL (`carebridge_test`): **268 passed**, 4 warnings, in 253.39s (re-run after Ruff remediation; exit code 0).
  The 4 previously skipped PostgreSQL-specific tests now execute and pass:
  1. `test_postgres_multiple_analyses_and_relationships`
  2. `test_postgres_consent_history_withdrawal_and_regrant`
  3. `test_postgres_constraints_indexes_and_cascade`
  4. `test_postgres_rollback_and_persistence`

Warnings are pre-existing FastAPI `on_event` deprecation warnings only.

## 6. Behavioral differences observed (SQLite vs PostgreSQL)

| Area | SQLite | PostgreSQL | How the app handles it |
|---|---|---|---|
| Foreign keys | Disabled by default; enabled via `PRAGMA foreign_keys=ON` in `app/core/database.py` and `tests/conftest.py`. | Enforced by default. | Code is identical; pragma is no-op on Postgres. |
| Datetime tz-awareness | `TIMESTAMP WITH TIME ZONE` columns come back naive (UTC). | Come back tz-aware. | `operational_priority_service._aware()` normalizes both to aware UTC. |
| Date grouping SQL | `func.strftime("%Y-%m-%d", column)`. | `func.to_char(column, "YYYY-MM-DD")`. | `population_health_service._day_expression()` branches on `dialect.name`. |
| Boolean storage | Stored as 0/1 integers. | Native boolean. | SQLAlchemy `Boolean` abstracts; `server_default="0"` accepted by both. |
| JSON columns | Stored as text. | Native `json`. | SQLAlchemy `JSON` type handles serialization on both. |
| Case-insensitive search | `ilike` (SQLAlchemy). | `ilike` (SQLAlchemy). | Uses `User.email.ilike(...)` / `DoctorProfile.full_name.ilike(...)`; portable. |
| UUID primary keys | Stored as `String(36)`. | Stored as `String(36)` (not native uuid). | Same type on both; no native uuid dependency. |
| Autoincrement / sequences | Implicit rowid. | Sequences. | IDs are UUID strings generated in Python; no DB sequence reliance. |
| Transaction rollback | Supported. | Supported and verified (`test_postgres_rollback_and_persistence`). | Standard SQLAlchemy session. |
| Cascade deletes | Verified in tests. | Verified: deleting a report cascades to processing/extraction/analysis rows; consent keeps `report_id = NULL`. | Defined via `ondelete` in models/migrations. |
| Index uniqueness on NULLs | Allows multiple NULLs. | Allows multiple NULLs. | Consistent. |
| Concurrency / locking | Database-level file lock. | MVCC row-level. | Not exercised by tests; no code change needed. |

No test failures or behavioral regressions were observed on PostgreSQL. The only
dialect-specific code paths are the two documented above (`_aware` and
`_day_expression`), both of which already existed and were exercised.

## 7. Ruff / quality gate status after Phase 18

- `ruff check .`: All checks passed (0 errors).
- `ruff format --check .`: 106 files already formatted (0 to reformat).
- All 18 remaining Ruff errors (all `I001` import-block sorting, 6 in
  `alembic/versions/` and 12 in `app/` and `tests/`) were auto-fixed with
  `ruff check --fix`. The fixes touch only imports; migration and application
  logic is unchanged. `ruff check backend/` now reports 0 errors.
- `ruff format .` applied to 13 files (alembic versions, env.py, and a few
  app/test files) to make the format gate pass.

## 8. Files changed in Phase 18

- `backend/alembic/versions/*.py` (6 migration files): import sorting,
  `collections.abc.Sequence`, `X | Y` type annotations.
- `backend/alembic/env.py`: import formatting.
- `backend/app/api/v1/endpoints/patients.py`, `backend/app/services/population_health_service.py`,
  `backend/app/services/storage_service.py`, `backend/scripts/cleanup_sessions.py`,
  `backend/tests/test_admin_integration.py`, `backend/tests/test_phase16_security.py`,
  `backend/tests/test_phase17_gap_filling.py`: formatting only.
- `docs/PHASE_9_POSTGRESQL_VERIFICATION.md`: status updated from BLOCKED to
  VERIFIED (see Phase 18 report).
- `docs/PHASE_18_POSTGRESQL_VERIFICATION.md`: this file.

## 9. Remaining items

- E2E browser tests still not executed (environment/Vite command-lock blocker,
  unchanged from Phase 17).
- No production deployment, no CI/CD pipeline (Phase 19+).
- No Git commits or pushes made.

---

## Final Reconciliation Addendum (2027-01-02)

- Full PostgreSQL 17 suite re-run on an isolated database: 304 passed, 4 warnings, exit 0.
- Fresh PostgreSQL migration chain verified: upgrade head → downgrade `a7b8c9d0e1f2` → upgrade head; head is now `b8c9d0e1f2a3`.
- Encrypted backup/restore verified against an isolated synthetic PostgreSQL database with AES-256-GCM CBK1; schema, row counts, indexes and constraints matched after restore.
- Docker/container runtime remains externally blocked (Docker not installed).
