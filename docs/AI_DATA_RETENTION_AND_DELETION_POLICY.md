# AI Data Retention and Deletion Policy

Status: **PROPOSED TECHNICAL POLICY — PENDING QUALIFIED LEGAL/COMPLIANCE APPROVAL.**

This document describes the current technical behavior and proposes retention
rules. It does not claim legal compliance, and it does not introduce automatic
deletion of audit history. Retention periods below are proposals for review, not
approved legal requirements.

## 1. Data categories and current behavior

| Data | Where stored | Current automatic behavior | Proposed retention (requires approval) |
| --- | --- | --- | --- |
| Original uploaded report | `MedicalReport` + file in `STORAGE_PATH` | Preserved unchanged; deleted only by explicit future deletion workflow or cascading report/patient deletion. | Keep while the patient account/record is active or until an approved deletion request is processed. Define a default inactive period before review. |
| Extracted text | `ReportExtraction.extracted_text` | Replaced on re-extraction; cascades when report is deleted. | Same lifecycle as the original report; delete/supersede with report deletion or extraction reset. |
| Processing status record | `DocumentProcessingRecord` | Cascades when report is deleted. | Same lifecycle as report; keep failure/status metadata for operational audit while report exists. |
| AI analysis history | `AIAnalysisRecord` rows (multiple per report) | Never overwritten on new analysis; cascades when report is deleted; consent/request/patient links set null on referenced deletion where configured. | Keep while report exists; propose a bounded history retention period after which older analyses may be removed by an approved job. No automatic deletion is implemented. |
| Consent history | `ConsentRecord` | History rows preserved on withdrawal; `report_id`/`patient_id`/`recorded_by` set null by FK on delete of those records. | Keep consent proof records as long as required for accountability; do not erase on withdrawal. Duration requires legal/compliance approval. |
| Audit events | `AuditEvent` | Append-only; no automatic deletion. | Keep according to approved audit retention policy (for example longer than clinical data if required). No automatic deletion is implemented. |
| API keys / secrets | Backend environment / secret manager only | Never stored in database, frontend, or logs. | Rotate and revoke per security procedure; no retention in application data. |
| Frontend artifacts/screenshots | Local test artifacts only (ignored) | Synthetic test data only; not production data. | Do not ship test artifacts to production storage. |

## 2. Consent withdrawal behavior

- Only the owning patient can grant or withdraw AI-processing consent.
- Withdrawal sets the active consent to `withdrawn`, records `withdrawn_at` and
  reason, and writes an audit event.
- New AI analysis requests are rejected with `consent_withdrawn`.
- Existing analysis history, extracted text, original report, and consent history
  are preserved (not deleted) on withdrawal. The UI shows history as preserved.
- Re-granting creates a new consent record; previous rows remain.

## 3. User deletion requests (proposed workflow)

No self-service account deletion endpoint exists in the current codebase. A
future approved workflow should:

1. Authenticate the patient and record a deletion request with audit trail.
2. Identify original files, extracted text, processing records, AI analyses, and
   consent records owned by the patient.
3. Delete or anonymize clinical content according to approved policy while
   preserving legally required audit/consent records or applying approved
   minimization.
4. Remove stored original files from `STORAGE_PATH` (including backups per
   approved backup policy).
5. Record deletion completion in audit events without copying sensitive content.

Deletion by foreign-key cascade is already configured for report -> processing
record/extraction/AI analyses, and patient profile deletion cascades reports.
This technical behavior is verified on PostgreSQL. It is not a substitute for an
approved user deletion procedure.

## 4. Backup retention considerations (proposed)

- Backups may contain original files, extracted text, AI analyses, and consent
  history even after active deletion.
- Backup retention, encryption, restore testing, and deletion propagation must be
  defined and approved by the project owner/legal/compliance.
- No backup automation or backup deletion job exists in this repository.

## 5. Data minimization and external AI boundaries

- Original reports and extracted text are never sent to the frontend AI provider
  directly; only extracted text (truncated to `AI_MAX_INPUT_CHARS`) is sent to
  Gemini after explicit consent.
- Only the owning patient can trigger AI analysis.
- Simulated mode does not call Gemini and is rejected in production.
- Logs avoid extracted text and credentials; audit events store metadata only.
- AI output is stored as structured JSON with explicit labels and cannot include
  invented values/ranges/quotes or prohibited diagnosis/prescription content.
- Retention for provider-side processing is governed by the external provider's
  terms and the project owner's configuration; not verified by this codebase.

## 6. Approval required

Before production use, legal/compliance must approve:

- retention periods for each data category;
- backup retention and deletion propagation;
- user deletion request workflow and verification of identity;
- audit/consent retention on account deletion;
- external AI provider data-processing terms and regional requirements.

No automatic deletion of audit history was added.

---

## 7. Implementation Update (2027-01-02)

The following technical changes were implemented after this policy was drafted. Legal approval is still required and
destructive retention stays disabled by default.

- **Patient deletion endpoint:** `POST/GET /api/v1/patients/me/deletion-requests` (patient-only, CSRF-protected,
  duplicate-open-request safe). Admin review: `GET /api/v1/admin/deletion-requests`,
  `POST .../approve`, `POST .../reject`.
- **Deletion execution:** transactional removal of patient clinical records and stored files; audit events
  preserved; consent history preserved (detached and marked withdrawn); sessions removed; account anonymised;
  storage failure rolls back DB, marks request `failed`, audits failure, and allows a new request. Active
  `RetentionHold` blocks deletion.
- **Retention metadata/model:** `RetentionHold` (active patient/report holds with reason, creator, release time).
- **Automated retention workflow:** `backend/app/services/retention_service.py` and `scripts/run_retention.py`.
  Dry-run is the default (`RETENTION_DRY_RUN=true`). Destructive apply requires both `RETENTION_DRY_RUN=false` and
  `RETENTION_DELETION_APPROVED=true`; without approval the run returns `blocked_unapproved` and deletes nothing.
  Active holds protect records. AI analysis deletion is opt-in via `RETENTION_AI_ANALYSIS_DAYS` (default 0 = disabled).
  Audit events and consent history are never deleted by this service.
- **Result:** export, deletion-request/admin workflow, retention holds, and approval-gated retention automation now
  exist and are tested. The 30-day default and all retention periods remain **proposals pending legal approval**.
