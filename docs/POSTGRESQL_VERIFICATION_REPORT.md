# PostgreSQL Verification Report

Date: 2026-12-27

## 1. Environment

- PostgreSQL 17.12 (Windows x64). The existing local PostgreSQL directory was
  incomplete (missing server/client binaries), so the full PostgreSQL 17 package
  was installed with winget `PostgreSQL.PostgreSQL.17`. The complete
  `postgres.exe`/`psql.exe` became available.
- An **isolated temporary cluster** was initialised under the ignored path
  `backend/.runtime/pgdata` with `initdb -U postgres -A trust --encoding=UTF8
  --no-locale` and started on loopback `127.0.0.1:55432`.
- The default PostgreSQL service/database (if any) and the development
  `backend/carebridge.db` were not modified or used for these tests.
- Databases created only for verification:
  `carebridge_verify` (fresh migration + schema inspection),
  `carebridge_upgrade` (upgrade from previous revision),
  `carebridge_tests` (pytest tests).
- Python driver: `psycopg 3.3.11` (`psycopg[binary]` added to requirements).

## 2. Migrations executed

### Fresh database: initial -> head

Command:

```
cd backend
DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/carebridge_verify \
ENVIRONMENT=testing .venv/Scripts/python.exe -m alembic upgrade head
```

Observed migration chain:

```
Running upgrade  -> 38389878869f, initial auth schema
Running upgrade 38389878869f -> c6c40bdf8b4e, phase 6 database architecture
Running upgrade c6c40bdf8b4e -> 4461efd8e40f, phase 7 consent history preservation
Running upgrade 4461efd8e40f -> 8f33355c0ccf, phase 8 patient profile contact fields
Running upgrade 8f33355c0ccf -> f1a2b3c4d5e6, phase 12 ai analysis history and metadata
```

`alembic current`: `f1a2b3c4d5e6 (head)`.

### Upgrade from previous Phase 11 revision to Phase 12 head

On `carebridge_upgrade`:

```
alembic upgrade 8f33355c0ccf   -> head 8f33355c0ccf
alembic upgrade head           -> Running upgrade 8f33355c0ccf -> f1a2b3c4d5e6
alembic current                -> f1a2b3c4d5e6 (head)
```

Both commands exited 0.

## 3. Schema inspection after migration (`carebridge_verify`)

### `ai_analysis_records` foreign keys

```
ai_analysis_records_consent_record_id_fkey | FOREIGN KEY (consent_record_id) REFERENCES consent_records(id) ON DELETE SET NULL
ai_analysis_records_processing_record_id_fkey | FOREIGN KEY (processing_record_id) REFERENCES document_processing_records(id) ON DELETE SET NULL
ai_analysis_records_report_id_fkey | FOREIGN KEY (report_id) REFERENCES medical_reports(id) ON DELETE CASCADE
fk_ai_analysis_records_patient_id | FOREIGN KEY (patient_id) REFERENCES patient_profiles(id) ON DELETE SET NULL
fk_ai_analysis_records_requested_by | FOREIGN KEY (requested_by) REFERENCES users(id) ON DELETE SET NULL
```

### Indexes

```
ai_analysis_records_pkey (unique, id)
ix_ai_analysis_records_analysis_mode
ix_ai_analysis_records_analysis_status
ix_ai_analysis_records_consent_record_id
ix_ai_analysis_records_patient_id
ix_ai_analysis_records_processing_record_id
ix_ai_analysis_records_report_id   -- non-unique (history allowed)
ix_ai_analysis_records_requested_by
```

### Added / verified columns

`patient_id`, `requested_by`, `error_category`, `duration_ms`,
`prompt_version`, `schema_version` exist with expected nullable types; JSON
column `structured_result` is `json` (nullable); timestamps are
`timestamp with time zone`.

## 4. Tests executed against PostgreSQL

Command:

```
cd backend
TEST_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/carebridge_tests \
DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/carebridge_tests \
ENVIRONMENT=testing .venv/Scripts/python.exe -m pytest \
  tests/test_phase11_document_processing.py tests/test_phase12_ai.py tests/test_phase12_postgresql.py -q
```

Observed result:

```
71 passed, 4 warnings in 58.79s
```

Included PostgreSQL-specific tests (`test_phase12_postgresql.py`, 4 passed):

1. multiple analyses per report, patient/requesting-user/consent/processing
   relationships, history list;
2. consent history + withdrawal + re-grant + audit events;
3. index uniqueness, FK targets and delete actions, report delete cascade
   (processing/extraction/analysis removed; consent kept with `report_id = NULL`);
4. transaction rollback and persistence through a brand-new engine connection
   (simulating application restart).

All 52 Phase 12 AI tests and 15 Phase 11 processing tests passed against
PostgreSQL as well.

## 5. Result

PostgreSQL migration and runtime compatibility are **verified** on this isolated
PostgreSQL 17.12 instance. The temporary cluster is for verification only; target
deployment still needs its own PostgreSQL configuration and normal migration run.
