# AI Integration Architecture - CareBridge AI (Phase 12)

## 1. Purpose

This document describes the implemented, backend-only AI report-understanding
architecture. It replaces the earlier design-only version.

## 2. Components

| Component | File | Responsibility |
| --- | --- | --- |
| Document processing | `backend/app/services/document_processing.py` | PDF text extraction, optional OCR, visible failure states, persistence |
| Provider interface | `backend/app/services/ai/provider.py` | `AIProvider` abstraction |
| Gemini provider | `backend/app/services/ai/provider.py` | Official `google-genai` SDK, configurable model/timeout/retries |
| Simulated provider | `backend/app/services/ai/provider.py` | Explicit synthetic development provider |
| Consent service | `backend/app/services/ai/consent_service.py` | AI-specific consent grant/withdraw/check |
| Schema validator | `backend/app/services/ai/schemas.py` | Strict Pydantic validation, safety and evidence checks |
| Prompt module | `backend/app/services/ai/prompts.py` | Versioned system/user prompts and labels |
| Analysis service | `backend/app/services/ai/service.py` | Orchestration, status transitions, audit, history |
| Repository | `backend/app/services/ai/repository.py` | Latest/history reads and response serialization |
| Errors | `backend/app/services/ai/exceptions.py` | Safe typed error categories and HTTP mapping |
| API endpoints | `backend/app/api/v1/endpoints/ai.py` | REST endpoints with auth, CSRF, rate limiting |

## 3. Workflow

1. Patient uploads a report. Backend stores the file and runs text extraction safely.
2. Patient opens the report in the UI and reads the AI-consent explanation.
3. Patient explicitly posts `{"agree": true}` to grant AI consent for that report.
4. Patient requests AI explanation: `POST /api/v1/reports/{id}/ai/analyze`.
5. Backend checks: patient role + ownership, CSRF, rate limit, extraction success,
   active AI consent (not withdrawn), provider configuration.
6. Backend hashes the minimized extracted text and creates a `QUEUED` record.
7. Record transitions `QUEUED -> PROCESSING`. Backend calls the provider.
8. Backend validates output: JSON parsing, strict schema, safety rules, source
   references, value/reference-range evidence.
9. On success: `PROCESSING -> COMPLETED`, validated structured result stored, audit event.
10. On provider/validation failure: `PROCESSING -> FAILED`, safe `error_category`
    stored, no fabricated content, audit event.
11. Patient owner and assigned verified doctor can view latest result and history.
12. Admin has no AI content access (least privilege).

## 4. Status transitions

Allowed transitions are enforced in `ai/service.py`:

- `PENDING_CONSENT -> QUEUED | CANCELLED`
- `QUEUED -> PROCESSING | FAILED | CANCELLED`
- `PROCESSING -> COMPLETED | FAILED | CANCELLED`
- `COMPLETED`, `FAILED`, `CANCELLED` are terminal.

## 5. Provider isolation

The application depends only on the `AIProvider` interface (`analyze` returns raw
JSON text). `GeminiProvider` and `SimulatedProvider` implement it. A future provider
can be added without changing consent, schema, storage or endpoint logic.

## 6. Backend-only credentials

- `GEMINI_API_KEY` is read by `backend/app/core/config.py` only.
- No frontend code, response, log or error message contains the key.
- Gemini calls happen only from the backend through the official SDK.

## 7. Endpoints

- `POST /api/v1/reports/{report_id}/processing/extract` (patient owner, CSRF)
- `GET /api/v1/reports/{report_id}/processing` (patient owner / assigned verified doctor)
- `GET /api/v1/reports/{report_id}/ai/consent`
- `POST /api/v1/reports/{report_id}/ai/consent` (patient owner, CSRF, explicit agree)
- `POST /api/v1/reports/{report_id}/ai/consent/withdraw` (patient owner, CSRF)
- `POST /api/v1/reports/{report_id}/ai/analyze` (patient owner, CSRF, rate limited)
- `GET /api/v1/reports/{report_id}/ai/analysis` (latest)
- `GET /api/v1/reports/{report_id}/ai/analysis/history` (paginated history)

## 8. Data minimization

Only extracted text is sent to the provider, truncated to `AI_MAX_INPUT_CHARS`.
The original file, patient identifiers and contact data are not sent. A SHA-256
`input_hash` of the sent text is stored for audit. Full prompts and raw documents are
not logged.

## 9. Same-origin architecture

No Nginx or FastAPI routing architecture was changed. All AI calls go through
`/api/v1/...` on the backend.
