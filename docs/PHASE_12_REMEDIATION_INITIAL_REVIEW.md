# Phase 12 Remediation Initial Review

Date: 2026-12-27

## 1. Audit scope

Reviewed: `docs/PHASE_12_COMPLETION_REPORT.md`, existing Phase 11/12 docs, backend
`document_processing.py`, `services/ai/`, AI and report endpoints, models and
Alembic migrations, frontend `ReportAIPanel` and patient/doctor report pages,
backend/frontend tests, `.env.example`, config, Nginx configuration, and local
data/ignore state.

## 2. Issue classification

| # | Issue from completion report / task | Classification before remediation | Resolution / current status |
| --- | --- | --- | --- |
| 1 | Phase 11 documentation absent | Missing | Fixed and verified: 9 Phase 11 docs created from actual implementation. |
| 2 | Normal PDF text extraction | Implemented but not fully verified | Fixed and verified: pypdf extraction and page markers tested; 15 Phase 11 tests passed. |
| 3 | Scanned-PDF OCR pipeline and page rendering | Missing | Fixed and verified on this host: pypdfium2 rendering + Tesseract OCR; scanned/mixed/multi-page tests passed. |
| 4 | Image OCR success | Implemented but Tesseract unavailable | Fixed and verified on this host: Tesseract 5.4.0 installed; PNG OCR success test passed. |
| 5 | OCR page/resource limits | Missing | Fixed and verified: total page, OCR page, pixel, timeout and char limits implemented and tested. |
| 6 | OCR dependency unavailable failure | Partially implemented | Fixed and verified: `ocr_unavailable` visible failure; test passed. |
| 7 | Empty/corrupt/unsupported fixtures | Partially implemented | Fixed and verified: dedicated tests for empty PDF, corrupt PDF, unsupported type passed. |
| 8 | Original uploaded file safety | Implemented | Fixed and verified: OCR test confirms downloaded bytes equal uploaded bytes. |
| 9 | Processing history | Missing (current-state only) | Partially implemented: current processing record + audit events; no separate multi-run history table. Documented limitation. |
| 10 | Gemini real provider verification | Blocked by missing new key / unverified old key revocation | **Blocked by external user action.** No real request executed. Mock/provider error tests passed. |
| 11 | Gemini key security / no exposure | Implemented but not runtime rechecked | Fixed and verified: env unset, no `AIza...` pattern, no key in responses/logs tested, frontend never calls provider. Old key revocation cannot be verified here -> manual action. |
| 12 | Simulated mode rejected in production | Implemented | Fixed and verified: unit test passed (`AISimulatedModeForbidden`). |
| 13 | Missing key safe failure | Implemented | Fixed and verified: 503 `ai_not_configured` test passed; error body has no key wording. |
| 14 | PostgreSQL migration and tests | Not executed | Fixed and verified: isolated PostgreSQL 17.12 cluster; fresh and previous-revision migration passed; 71 relevant tests passed on PostgreSQL. |
| 15 | Nginx same-origin runtime | Not executed | Fixed and verified: real Nginx 1.31.11 proxy runtime; 25/25 checks passed. |
| 16 | Browser E2E and visual inspection | Missing | Fixed and verified: Playwright 1.66.1 + Chromium; 27/27 checks passed; desktop and 390px mobile screenshots inspected. |
| 17 | Session restore on page reload | Not known; found during browser E2E | Fixed and verified: `/auth/me` returns user directly; `AuthContext` handled only `{user}` wrapper. Fixed + regression test added. |
| 18 | Mobile horizontal overflow / doctor table clipping | Not known; found during visual inspection | Fixed and verified: `min-w-0` on layouts, grid-cols fix in doctor page, responsive TopNav; mobile width now exactly 390px. |
| 19 | Retention/deletion policy | Missing | Fixed as proposed technical policy: `AI_DATA_RETENTION_AND_DELETION_POLICY.md`, explicitly pending legal/compliance approval. |
| 20 | Frontend Prettier drift in 97 untouched files | Pre-existing baseline | Not changed intentionally (out of scope). Changed frontend files pass Prettier; lint 0 errors, 10 pre-existing warnings. |
| 21 | Local DB and synthetic uploads could be committed | Partially handled; `backend/carebridge.db` was tracked | Fixed: `.gitignore` updated; `git rm --cached backend/carebridge.db` untracked it without deleting the local file; storage/runtime/artifacts ignored. No commit created. |
| 22 | Tests must not be weakened | Requirement | New tests added (15 Phase 11 + 4 PostgreSQL + 1 frontend regression). Existing tests kept; one Phase 11 expectation updated from old `ocr_unavailable` blank-PDF result to the new `ocr_empty` result after OCR pipeline implementation. |

## 3. Critical blockers remaining after remediation

1. **Real Gemini request is unexecuted.** No newly issued key exists in this
   environment and revocation of the formerly exposed key cannot be verified by
   this agent. Project owner must revoke the old key manually, issue a new
   backend-only key, then run one controlled synthetic request.
2. **Other hosts need Tesseract installed.** Verified on this host; deployment
   environments must install the system OCR binary.
3. **Retention/deletion policy requires legal/compliance approval.** No automatic
   audit deletion was implemented.
