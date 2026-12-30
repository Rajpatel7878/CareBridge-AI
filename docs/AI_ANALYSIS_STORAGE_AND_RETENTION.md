# AI Analysis Storage and Retention

## 1. Database model

`AIAnalysisRecord` (`backend/app/models/ai_analysis_record.py`) stores each analysis
attempt:

| Field | Purpose |
| --- | --- |
| `id`, `report_id`, `patient_id` | Links to report and patient |
| `requested_by` | User who requested analysis |
| `processing_record_id` | Input document-processing record |
| `consent_record_id` | Consent that authorized the call |
| `model_provider`, `model_name` | Provider and model identifier |
| `analysis_mode` | `real` or `simulated` |
| `analysis_status` | `PENDING_CONSENT`, `QUEUED`, `PROCESSING`, `COMPLETED`, `FAILED`, `CANCELLED` |
| `structured_result` | Validated JSON output only |
| `input_hash` | SHA-256 of text sent to provider |
| `error_category` | Safe error code, no raw provider stack trace |
| `duration_ms` | Processing duration |
| `prompt_version`, `schema_version` | Versioning |
| `created_at`, `completed_at` | Timestamps |

Not stored: API keys, raw provider request/response logs, full prompts.

## 2. History and non-overwrite

- Migration `f1a2b3c4d5e6` removed the unique constraint on
  `ai_analysis_records.report_id` so multiple attempts per report are kept.
- Previous results are never overwritten. `force: true` creates a new record.
- Duplicate requests (same input hash, prompt version, schema version and mode)
  return the latest completed record with `reused: true` unless `force` is set.
- `GET .../ai/analysis` returns the latest record; `GET .../ai/analysis/history`
  returns all records newest first with pagination.

## 3. Retention and consent withdrawal

- Withdrawing consent blocks new processing only. Existing consent rows, analysis
  records and audit events are preserved.
- The exact legal retention period is not decided in Phase 12. The current
  implementation preserves records; deletion/anonymization policy needs legal and
  compliance approval before automatic deletion is added.
- Foreign keys use `ON DELETE CASCADE` from report to analysis and `SET NULL` from
  consent/processing/user references, matching existing schema conventions.

## 4. Access policy

| Role | Access |
| --- | --- |
| Owning patient | Read latest/history, grant/withdraw consent, trigger analysis |
| Verified doctor with active assignment | Read extraction, latest analysis, history; cannot grant consent or trigger analysis |
| Unverified/unassigned doctor | 403 |
| Other patient | 403 |
| Admin | 403 for AI/extraction content (least privilege) |

## 5. Migration test

- `alembic upgrade head` reached `f1a2b3c4d5e6 (head)` on the development SQLite DB.
- `test_alembic_upgrade_head_on_temp_sqlite` runs migrations on a fresh temporary
  SQLite DB and verifies new columns and the non-unique report index.
- PostgreSQL runtime migration was not executed in this environment (no PostgreSQL
  server installed).
