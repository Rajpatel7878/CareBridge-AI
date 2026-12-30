# AI Failure Handling

## 1. Principles

- Never fabricate patient-specific content on failure.
- Never show malformed or unsafe output as valid analysis.
- Never return provider stack traces or secrets.
- Always record a safe error category and audit event.
- Keep extracted facts separate and intact.

## 2. Safe error categories

Defined in `backend/app/services/ai/exceptions.py`:

| Category | HTTP | Meaning |
| --- | --- | --- |
| `forbidden` | 403 | Not allowed to perform AI action |
| `consent_required` | 409 | No active AI consent |
| `consent_withdrawn` | 409 | Consent withdrawn |
| `consent_not_active` | 409 | Nothing to withdraw |
| `extraction_unavailable` | 409 | Extraction missing or failed |
| `ai_not_configured` | 503 | Missing `GEMINI_API_KEY` in real mode |
| `simulated_mode_forbidden` | 503 | Simulated mode enabled in production |
| `provider_timeout` | 504 | Provider timeout |
| `provider_unavailable` | 503 | Provider unavailable |
| `provider_invalid_key` | 503 | Provider rejected credentials |
| `provider_rate_limited` | 429 | Provider rate limit |
| `invalid_response` / `malformed_json` / `invalid_schema` / `empty_output` / `oversized_output` | 502 | Invalid provider output |
| `prohibited_diagnosis`, `prohibited_prescription`, `prohibited_prediction` | 422 | Safety boundary crossed |
| `invented_value`, `invented_reference_range`, `invalid_source_evidence`, `invalid_source_reference` | 422 | Unsupported content |
| `internal_error` | stored only | Unexpected failure, safe generic handling |
| `rate_limited` | 429 | Application rate limit reached |
| `rate_limit_unavailable` | 503 | Rate-limit backend unavailable |

## 3. Provider retry policy

- Timeout and unavailable errors are retried up to `AI_MAX_RETRIES` (default 1, max 2)
  with a short backoff.
- Invalid key, rate limit, malformed output and validation errors are not retried.
- Retry count is capped; there are no uncontrolled loops.

## 4. Workflow failures

- Extraction fails (unreadable PDF, blank scan, missing OCR): processing record gets
  `ocr_status=ocr_failed` or `extraction_failed`, `error_code`, `failure_reason`.
  AI analysis returns 409 `extraction_unavailable`.
- Provider/config error before a record is created: safe HTTP error, no fake record.
- Provider/validation error during analysis: record becomes `FAILED` with
  `error_category`, `structured_result=null`, `completed_at`, `duration_ms`;
  `DocumentProcessingRecord.ai_status="failed"`; audit event `ai.analysis.failed`
  with outcome `failure`. API returns the FAILED record so the UI can show a safe
  error and retry option.
- Malformed/unsafe output is rejected and never displayed as analysis.

## 5. Logging

- Logs contain status, provider, model, mode, duration and error category only.
- Full extracted text, full prompts, raw provider responses and API keys are not
  logged.
- Unexpected exceptions are logged without returning their details to clients.

## 6. Simulated mode safety

Simulated mode fails closed in production (`AISimulatedModeForbidden`). It never
falls back silently to simulated output for real reports.
