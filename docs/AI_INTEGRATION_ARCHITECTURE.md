# AI Integration Architecture - CareBridge AI

## 1. Purpose

This document defines the safe, backend-only AI integration architecture for CareBridge AI.

## 2. Workflow

```
Consent Verification
  |
  v
Backend AI Service
  |
  v
Gemini API
  |
  v
Structured Response Validation
  |
  v
Clearly Labelled AI Explanation
  |
  v
Doctor Review
```

## 3. AI Service Boundaries

- AI runs only in the backend; no frontend calls to Gemini.
- AI receives only consented, minimized extracted text.
- AI output is stored as an explanation record, never as a diagnosis.
- Doctor review is required before any clinical use.

## 4. Gemini API Communication

- Use the official Python SDK or HTTPS.
- API key from environment variable `GEMINI_API_KEY`.
- Configure model name via `GEMINI_MODEL`.
- Set request timeout (e.g., 30 seconds).
- Use structured output / JSON mode where supported.

## 5. Backend Secret Management

- API key only in environment variables; never in code or frontend.
- Validated at startup in production; missing key disables AI gracefully.
- Secrets masked in logs.

## 6. Consent Verification

- AI processing requires explicit consent with scope including external AI.
- Check consent record before every AI call.
- If consent withdrawn, block new processing.
- Record consent timestamp in processing record.

## 7. Data Minimization

- Send only extracted text, not full file or patient identifiers where possible.
- Strip patient name, contact, and other PII before sending where feasible.
- Hash input for audit trail; store input hash.

## 8. Prompt Design Responsibilities

- Prompts are versioned and stored in backend code/config.
- Prompt instructs the model to explain, not diagnose.
- Prompt requires uncertainty statements.
- Prompt forbids inventing values or reference ranges.
- Prompt forbids treatment recommendations.

## 9. Structured Response Schema

AI output must conform to a Pydantic schema, e.g.:

- summary (string)
- key_findings (list of {label, value, note})
- uncertainty (string)
- limitations (list of string)
- disclaimer (string)

Reject responses that do not match.

## 10. Response Validation

- Parse JSON; validate with Pydantic.
- On validation failure, mark status `ai_unavailable` or `failed`.
- Never store unvalidated output as a result.
- Log validation failures without raw patient data.

## 11. Timeout Behavior

- Request timeout enforced (e.g., 30s).
- On timeout, mark AI unavailable; do not retry indefinitely.

## 12. Retry Policy

- Retry transient network errors up to 2 times with backoff.
- Do not retry on validation failures or 4xx errors.
- Total attempts capped.

## 13. API Unavailable Behavior

- Return a clear "AI analysis unavailable" status.
- Do not fabricate patient-specific findings.
- Simulated mode (dev only) must be visibly labelled as simulated.

## 14. Invalid Response Behavior

- Mark processing as failed.
- Preserve extracted facts separately.
- Allow manual review.

## 15. Logging Restrictions

- Do not log patient text or AI output content.
- Log status, latency, model, prompt version, and correlation ID.

## 16. Simulated Mode

- Development may use simulated AI with synthetic demo data.
- Simulated responses must be clearly labelled as simulated.
- Simulated mode must never be used for real patient data.
- Production must disable simulated mode.

## 17. Separation of Concepts

Three distinct concepts must never be mixed or displayed as equivalent:

1. Information extracted from the medical report (extracted facts).
2. AI-generated explanations (labelled, with uncertainty).
3. Doctor-authored clinical decisions (professional judgment).

UI and data model keep these separate. AI output is never presented as a diagnosis or as equivalent to a doctor's decision.

## 18. Implementation Boundary

Phase 3 designs only. AI integration occurs in Phase 9. No Gemini service is claimed as operational.
