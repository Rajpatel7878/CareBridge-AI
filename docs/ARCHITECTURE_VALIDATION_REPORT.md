# Architecture Validation Report - CareBridge AI

## 1. Purpose

This document records the validation of the Phase 3 architecture against requirements and identifies inconsistencies, gaps, and risks.

## 2. Checks Performed

### 2.1 Phase 2 Requirements Coverage
- Role permissions documented and consistent across user journeys and workflows.
- AI and OCR boundaries consistent.
- Consent requirements enforced before AI processing.
- Notification and audit requirements covered.
- Population analytics design addresses PII minimization.

Result: PASS (all requirements mapped to architecture).

### 2.2 Three Roles Represented
- Patient: own profile, own reports, own consent; cannot access others.
- Doctor: assigned patients only; review, referrals, appointments, follow-ups; cannot access outside scope.
- Administrator: user management, assignments; not automatic full medical access.

Result: PASS (all three roles represented with appropriate boundaries).

### 2.3 Patient Data Isolation
- Every patient-owned entity includes patient_id in the entity-relationship design.
- All repository queries filter by patient_id where the role is patient.
- Doctor queries go through assignments.
- No cross-patient joins at the API layer without authorization.

Result: PASS (isolation addressed in design; implementation later).

### 2.4 Consent Enforced Before External AI Processing
- Architecture documents require explicit consent before Gemini calls.
- Backend-only AI integration with consent check.
- Simulated mode must be labelled and use synthetic data.
- Failure path: AI unavailable without fabricated findings.

Result: PASS (consent enforced in design; implementation to validate).

### 2.5 AI and Doctor Decisions Clearly Separated
- Three concepts defined: extracted facts, AI explanations, doctor decisions.
- UI and data model keep them separate.
- AI output labelled as explanation, not diagnosis.

Result: PASS (separation documented).

### 2.6 Nginx Same-Origin Routing Preserved
- System architecture and ADR-0005 document same-origin routing.
- CSRF architecture preserves cookie behavior.
- Separate domains not default.

Result: PASS.

### 2.7 CSRF Behavior Technically Coherent
- Authentication architecture documents CSRF cookie (readable) and header.
- FastAPI validates via constant-time comparison.
- Nginx routes on same origin; no cross-domain cookie issues.
- CSRF cookie not HttpOnly; design explicit.

Result: PASS (design coherent; implementation later).

### 2.8 PostgreSQL Is the Production Database
- Database architecture specifies PostgreSQL for production; SQLite for local dev and tests.
- SQLAlchemy 2 and Alembic design included.

Result: PASS (design only; not deployed).

### 2.9 Document Storage Is Private
- Document storage architecture specifies private backend storage outside web roots.
- Access controlled by role; no public URLs.

Result: PASS (design only).

### 2.10 Sensitive Information Minimized
- Privacy and security architecture defines sensitive data categories and minimization.
- No patient identifiers in logs.
- AI input minimized before sending.

Result: PASS (design intent; implementation to verify).

### 2.11 Audit Events Considered
- Audit events entity in ER diagram.
- Append-only design.
- Audit access role-scoped.

Result: PASS.

### 2.12 Development and Production Configurations Distinct
- Environment configuration doc specifies differences: DEBUG, COOKIE_SECURE, AI_SIMULATED_MODE, DATABASE_URL, CORS.
- Fail-safe defaults when missing.

Result: PASS.

### 2.13 Future Phases Can Implement Without Contradictory Decisions
- ADRs and stack decisions are consistent with roadmap phases 4-20.
- No decisions block later implementation (all are deferrable/gateable).

Result: PASS.

## 3. Requirements Covered Summary

| Area | Status |
|---|---|
| Phase 2 requirements | PASS |
| Three roles | PASS |
| Patient data isolation | PASS |
| Consent before AI | PASS |
| AI/explanation separation | PASS |
| Same-origin routing | PASS |
| CSRF coherence | PASS |
| PostgreSQL prod database | PASS |
| Private document storage | PASS |
| Sensitive info minimized | PASS |
| Audit events | PASS |
| Dev/prod config distinct | PASS |
| Future phase compatibility | PASS |

## 4. Architectural Inconsistencies

None identified. All design decisions are consistent with documented requirements.

## 5. Unresolved Decisions and Risks

1. **No PostgreSQL/Gemini/Docker available in this environment** - cannot verify runtime behavior; design assumed.
2. **OCR accuracy unknown** - depends on scan quality; limitations documented.
3. **Legal and compliance review not yet performed** - Indian data-protection/healthcare obligations are design constraints only; qualified review needed before real patient data.
4. **Final file size, retention, and deletion periods** - open questions recorded in risk register.
5. **Exact CSRF cookie design trade-off** - readable CSRF cookie has security implications if domain model changes later; documented and accepted.

## 6. Recommended Resolutions

- Install and test PostgreSQL with SQLAlchemy before Phase 4 to validate migration scripts.
- Create a simulated Gemini integration test to verify the consent + call + validation flow.
- Run OCR test suite with synthetic scanned reports to document accuracy limits.
- Obtain legal/compliance review before any production deployment with real data.
- Finalize file size limits, retention, and deletion policies with product and legal stakeholders.
- Document CSRF cookie policy in onboarding for future engineers.

## 7. Overall Assessment

The Phase 3 architecture is consistent, covers all required areas, and defers implementation appropriately. No critical inconsistencies found. Unresolved items are documented as assumptions and risks, not hidden.

Result: PASS (architecture valid for Phase 3; implementation risks remain as expected).
