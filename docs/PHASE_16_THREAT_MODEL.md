# Phase 16 — Threat Model

## Methodology

This threat model uses STRIDE (Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege) applied to CareBridge AI. It covers attack surfaces, trust boundaries, threats, existing controls, residual risks, and mitigation priorities.

## Assets

| Asset | Description | Sensitivity |
|-------|-------------|-------------|
| Patient identity and profile | Name, email, phone, address | High (PII) |
| Medical reports and extracted text | Uploaded files + OCR/PDF text | High (PHI) |
| Clinical notes and reviews | Doctor reviews/comments | High (PHI) |
| Appointments, referrals, follow-ups | Scheduling data | Medium (PHI) |
| Authentication credentials | Password hashes, session tokens | High (secrets) |
| CSRF tokens | Double-submit cookie values | Medium |
| AI consent records | Grant/withdrawal records | Medium |
| AI analysis output | Structured explanations | Medium (PHI) |
| Audit records | Security event log | Medium |
| Operational priority records | Queue scores | Medium |
| Population health aggregates | De-identified metrics | Low/Medium |
| Backend secrets | DB password, Redis URL, Gemini API key | Critical |
| Infrastructure config | Docker compose, Nginx, env vars | High |

## Trust boundaries

| Boundary | Description |
|----------|-------------|
| Browser ↔ Nginx | HTTP (port 8080 in compose); TLS should be terminated upstream |
| Nginx ↔ Backend | Internal Docker network; HTTP |
| Nginx ↔ Frontend | Internal Docker network; HTTP |
| Backend ↔ PostgreSQL | TCP; plaintext in compose |
| Backend ↔ Redis | TCP; plaintext, no auth |
| Backend ↔ Gemini API | HTTPS (external); API key in header |
| User ↔ Application | Session cookie + CSRF token |
| Patient ↔ Doctor | Role-based; assignment-gated |
| Doctor ↔ Admin | Role-based; admin-only routes |

## Threat actors

| Actor | Description | Motivation |
|-------|-------------|------------|
| Unauthenticated external attacker | No credentials; exploits public endpoints | Data theft, account takeover, DoS |
| Authenticated malicious patient | Valid patient account; attacks own/other data | Cross-patient data access, privilege escalation |
| Malicious/compromised doctor | Valid doctor account; may be unverified | Patient data access beyond assignments |
| Malicious/compromised administrator | Valid admin account | Mass data access, audit tampering |
| Compromised third-party AI provider | Gemini or simulated provider | Data leakage, prompt injection |
| Insider with inappropriate access | Staff with DB/container access | PHI exfiltration |
| Attacker exploiting vulnerable dependency/deployment | Supply chain or misconfiguration | Remote code execution, data breach |

## Attack scenarios (STRIDE)

### S — Spoofing

| ID | Threat | Existing controls | Residual risk |
|----|--------|-------------------|---------------|
| S-01 | Session theft via XSS | HttpOnly session cookie; no XSS vectors observed in React (auto-escaping) | Low |
| S-02 | Session fixation | New session created on login; old session not reused | Low |
| S-03 | Credential stuffing | Rate limiting (5 attempts/300s per IP); Argon2id hashing | Medium (no account-level lockout) |
| S-04 | Admin bootstrap credential leak | Env-based; no hardcoded secrets | Medium (if env file committed) |

### T — Tampering

| ID | Threat | Existing controls | Residual risk |
|----|--------|-------------------|---------------|
| T-01 | CSRF on state-changing requests | Double-submit cookie + session binding on all mutating routes (now including profile endpoints) | Low |
| T-02 | Mass assignment on profile update | Allow-listed fields; type validation added | Low |
| T-03 | SQL injection | SQLAlchemy ORM; no raw SQL with user input | Low |
| T-04 | Path traversal on file download | Server-generated UUID keys; containment check | Low |
| T-05 | Audit log tampering | Append-only in app; no update/delete endpoints | Medium (DB-level protection not configured) |
| T-06 | File content tampering | File hash stored; not verified on read | Medium |

### R — Repudiation

| ID | Threat | Existing controls | Residual risk |
|----|--------|-------------------|---------------|
| R-01 | Denied login attempt | Audit event `auth.login_failed` with IP/user agent | Low |
| R-02 | Denied report access | Not explicitly audited per request | Medium |
| R-03 | Denied AI analysis | Audit event `ai.analysis.failed` | Low |
| R-04 | Missing audit for file downloads | Download not explicitly audited | Medium |

### I — Information disclosure

| ID | Threat | Existing controls | Residual risk |
|----|--------|-------------------|---------------|
| I-01 | Cross-patient data access | Ownership checks on all report/AI/extraction routes | Low |
| I-02 | Cross-doctor data access | Active assignment check | Low |
| I-03 | Unverified doctor access | Verification status check on all doctor routes | Low |
| I-04 | Admin route access by non-admin | `require_roles("admin")` | Low |
| I-05 | Patient data in AI provider | Consent required; provider backend-only | Medium (PHI in extracted text) |
| I-06 | Patient data in logs | No passwords/tokens logged; email on failed login (flagged) | Low/Medium |
| I-07 | Extracted text exposed to unauthorized | Same auth as original report | Low |
| I-08 | File download by guessing ID | UUID keys; authorization check | Low |
| I-09 | Database exposure | Ports exposed in compose (intended for dev) | High (if deployed as-is) |
| I-10 | Backup disclosure | No backup procedure documented | High |

### D — Denial of service

| ID | Threat | Existing controls | Residual risk |
|----|--------|-------------------|---------------|
| D-01 | Oversized file upload | 10 MB limit; nginx `client_max_body_size 12m` | Low |
| D-02 | Large image OCR (pixel bomb) | `ocr_max_image_pixels` check | Low |
| D-03 | PDF page bomb | `extraction_max_pdf_pages`, `ocr_max_pages` | Low |
| D-04 | Login brute force | Rate limiting (5/300s per IP) | Medium (no account lockout) |
| D-05 | AI analyze flooding | Per-user rate limit (5/300s) | Low |
| D-06 | Resource exhaustion (memory) | Config limits; no Docker resource limits | Medium |

### E — Elevation of privilege

| ID | Threat | Existing controls | Residual risk |
|----|--------|-------------------|---------------|
| E-01 | Patient registers as admin | `payload.role == "admin"` → 403 | Low |
| E-02 | Unverified doctor accesses patient data | Verification check on all doctor routes | Low |
| E-03 | Reassigned doctor retains access | Active assignment check; deactivated assignments | Low |
| E-04 | Container escape (root user) | No `USER` directive; runs as root | Medium |
| E-05 | Session token in URL | Tokens in cookies only; not in URLs | Low |

## Attack surfaces

| Surface | Location | Controls |
|---------|----------|----------|
| Authentication | `/api/v1/auth/*` | Rate limit, Argon2id, CSRF on logout |
| Patient self-service | `/api/v1/patients/*` | Role check, ownership, CSRF on mutations |
| Doctor self-service | `/api/v1/doctors/*` | Role check, verification, CSRF on mutations |
| Admin operations | `/api/v1/admin/*` | `require_roles("admin")`, CSRF |
| Reports | `/api/v1/reports/*`, `/api/v1/patients/me/reports`, `/api/v1/doctors/me/reports` | Role + ownership/assignment |
| Document processing | `/api/v1/reports/{id}/processing/*` | Role + ownership/assignment |
| AI analysis | `/api/v1/reports/{id}/ai/*` | Patient-only for analyze/consent; read for assigned doctor |
| Appointments/referrals/follow-ups | `/api/v1/appointments/*`, `/referrals/*`, `/follow-ups/*` | Role checks, CSRF |
| Clinical notes | `/api/v1/clinical-notes/*` | Role checks, CSRF |
| Notifications | `/api/v1/notifications/*` | Role checks, CSRF |
| Operational priorities | `/api/v1/admin/operational-priorities/*` | Admin role, CSRF |
| Population health | `/api/v1/population-health/*` | Admin role |
| File storage | `./storage` (not web-served) | Auth-gated download |

## Trust boundaries and data flow

1. **Patient uploads report** → Nginx → Backend (validates MIME + magic bytes + size) → Storage (UUID key) → DB record → Extraction pipeline (PDF/OCR) → Extracted text in DB.
2. **Patient grants AI consent** → Backend stores `ConsentRecord` → Patient requests analysis → Backend checks consent → Sends extracted text to Gemini (HTTPS) → Validates output → Stores `AIAnalysisRecord`.
3. **Doctor accesses patient data** → Backend checks verification + active assignment → Returns report/AI/extraction data.
4. **Admin accesses all data** → Backend checks admin role → Returns data.

## Existing controls summary

- Authentication: Argon2id, random tokens, HTTP-only cookies, session expiry.
- Authorization: Role-based + object-level (ownership/assignment).
- CSRF: Double-submit cookie with session binding.
- File security: MIME + magic bytes, size limit, UUID keys, path traversal guard.
- AI: Consent opt-in, output validation, safety rules, simulated mode labelled.
- Audit: Comprehensive event logging.
- Rate limiting: Login (per IP), AI analyze (per user).
- Infrastructure: Nginx reverse proxy, Docker Compose, Redis fail-safe.

## Residual risks (top 10)

1. **R-INFRA-04**: No TLS termination (High).
2. **R-INFRA-02**: Exposed ports in compose (High).
3. **R-INFRA-01**: Testing environment in compose (High).
4. **R-PRIV-01**: No data retention policy (High).
5. **R-PRIV-02**: No data export endpoint (High).
6. **R-PRIV-03**: No data deletion endpoint (High).
7. **R-INFRA-05**: No backup/restore procedure (High).
8. **R-INFRA-07**: Hardcoded DB password (High).
9. **R-AI-03**: PHI in extracted text sent to provider (Medium).
10. **R-OPS-01**: Docker runtime unverified (Medium).

## Mitigation priorities

| Priority | Risk IDs | Action |
|----------|----------|--------|
| P1 (immediate) | R-INFRA-01, R-INFRA-02, R-INFRA-04, R-INFRA-07 | Do not deploy compose as-is; add TLS; remove exposed ports; use secrets |
| P1 (immediate) | R-PRIV-01, R-PRIV-02, R-PRIV-03 | Define retention; implement export/deletion |
| P2 (short-term) | R-AI-03, R-PRIV-07 | Evaluate PHI redaction before AI; enable DB encryption |
| P2 (short-term) | R-INFRA-03, R-INFRA-06, R-INFRA-08 | Non-root users; health endpoints; CORS config |
| P3 (medium-term) | R-OPS-01, R-OPS-02, R-OPS-05 | Verify Docker/Gemini/runtime |
| P3 (medium-term) | R-LEGAL-* | Legal review |

## Limitations

- Docker runtime not verified (host limitation).
- Real Gemini API calls not made (no authorized credential).
- Ruff has 17 pre-existing errors in legacy test files.
- Frontend lint has 10 pre-existing warnings.
- Phase 15 E2E used Vite proxy/SQLite, not full Docker/Nginx.