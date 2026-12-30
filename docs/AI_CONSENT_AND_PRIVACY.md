# AI Consent and Privacy

## 1. Separate AI consent

General report-upload consent does NOT mean consent to external AI processing.
Phase 12 uses an explicit consent type:

- `consent_type = "external_ai_processing"`
- `purpose = "Allow CareBridge AI to send extracted report text to the external AI
  provider (Google Gemini) to produce a labelled explanation."`
- `policy_version = "ai-consent-v1"`

The `ConsentRecord` model is reused; no schema change was needed for consent. Existing
consent history preservation (Phase 7 foreign keys with `SET NULL`) is unchanged.

## 2. Granting

- Only the owning patient can grant AI consent (`POST
  /api/v1/reports/{id}/ai/consent`).
- The request must contain `{"agree": true}`. Anything else returns 400.
- The request requires authentication and CSRF protection.
- A doctor or admin cannot grant consent on behalf of a patient (403).
- The report must exist and belong to the authenticated patient.
- Grant is recorded with timestamp, recorder, policy version and audit event
  `consent.granted` (metadata includes consent type, report id, policy version).
- Grant is idempotent for an already active consent.

## 3. Enforcement before every provider call

`run_ai_analysis` calls `assert_ai_consent` before creating a provider request. It
checks:

1. Report-level consent of type `external_ai_processing` for the same patient and
   report.
2. Latest record status is `granted` and `withdrawn_at` is null.
3. Consent was recorded by the authenticated patient account.
4. The `consent_record_id` is stored on each `AIAnalysisRecord`.

Missing consent: HTTP 409 `consent_required`.
Withdrawn consent: HTTP 409 `consent_withdrawn`.
A consent of a different type (for example `report_upload`) does not satisfy the check.

## 4. Withdrawal

- Owning patient withdraws via `POST /api/v1/reports/{id}/ai/consent/withdraw`.
- All active AI consents for the report become `withdrawn` with `withdrawn_at` and
  `withdrawal_reason`.
- New AI analysis requests are blocked immediately.
- Existing consent rows and analysis records are NOT deleted. Audit events and
  historical analysis results remain available to authorized users.
- Audit event `consent.withdrawn` is recorded.

## 5. Data minimization

- Only machine-extracted text (truncated to `AI_MAX_INPUT_CHARS`) is sent to the
  provider.
- The original document binary, patient name/contact data, report metadata and user
  identifiers are not sent to the provider.
- A SHA-256 hash of the sent text is stored; raw prompts are not stored or logged.
- Provider logs contain only provider/model/mode/status/duration, no document text.

## 6. Access control for AI results

- Patient: own report only.
- Doctor: verified profile AND active assignment to the report's patient only.
- Unverified doctor, unassigned doctor, other patient: 403.
- Admin: 403 for AI content and extracted text (least privilege; operational
  visibility only).
- Only the owning patient can trigger extraction, grant consent, withdraw consent or
  request analysis.

## 7. Privacy notes

- No claim of regulatory compliance (for example HIPAA/GDPR certification) is made.
- Legal retention periods remain a product/legal decision; see
  `docs/AI_ANALYSIS_STORAGE_AND_RETENTION.md`.
- Real patient data must not be used with simulated mode or in tests.
