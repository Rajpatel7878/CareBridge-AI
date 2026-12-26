# Requirements Risk Register - CareBridge AI

## 1. AI Hallucinations

- Description: AI may generate unsupported medical content.
- Potential impact: Misleading patient or doctor information.
- Likelihood: Medium, because AI output depends on model behavior.
- Mitigation: Label AI output as explanation, show uncertainty, require doctor review, and prohibit diagnosis.
- Responsible workstream: AI and safety.
- Relevant future phase: Phase 9.

## 2. Incorrect OCR Extraction

- Description: OCR may misread scanned reports.
- Potential impact: Incorrect extracted facts.
- Likelihood: Medium, because scan quality varies.
- Mitigation: Show extraction status, preserve original file, allow manual review, and record failures.
- Responsible workstream: Document processing.
- Relevant future phase: Phase 8.

## 3. Unauthorized Medical-Record Access

- Description: A user may access records outside their scope.
- Potential impact: Privacy breach.
- Likelihood: Medium, because role checks must be implemented carefully.
- Mitigation: Role-based authorization, scope validation, audit events, and tests.
- Responsible workstream: Security.
- Relevant future phase: Phase 4.

## 4. Consent Failures

- Description: Processing may occur without valid consent.
- Potential impact: Legal and privacy risk.
- Likelihood: Medium, because consent state must be checked consistently.
- Mitigation: Consent state checks before processing and audit records.
- Responsible workstream: Privacy and workflow.
- Relevant future phase: Phase 7.

## 5. CSRF and Authentication Failures

- Description: Session or CSRF controls may fail.
- Potential impact: Unauthorized actions.
- Likelihood: Medium, because authentication is not yet implemented.
- Mitigation: Same-origin architecture, secure cookies, CSRF design, and tests.
- Responsible workstream: Security.
- Relevant future phase: Phase 4 and Phase 19.

## 6. Data Loss

- Description: Reports or records may be lost.
- Potential impact: Loss of important healthcare information.
- Likelihood: Low to medium, depending on storage design.
- Mitigation: Secure storage, backups, and recovery procedures.
- Responsible workstream: Infrastructure.
- Relevant future phase: Phase 19.

## 7. Database Migration Errors

- Description: Schema changes may fail or lose data.
- Potential impact: Application downtime or data corruption.
- Likelihood: Medium, because migrations will be introduced later.
- Mitigation: Migration testing, backups, and rollback plans.
- Responsible workstream: Data engineering.
- Relevant future phase: Phase 3.

## 8. External AI Service Unavailability

- Description: The AI provider may be unavailable.
- Potential impact: Delayed report understanding.
- Likelihood: Medium, because external services can fail.
- Mitigation: Safe failure messages, no fabricated findings, and retry strategy.
- Responsible workstream: AI integration.
- Relevant future phase: Phase 9.

## 9. Incomplete Localization

- Description: Translations may be missing or inconsistent.
- Potential impact: Reduced usability for Hindi users.
- Likelihood: Medium, because content will grow over time.
- Mitigation: Translation review and localization tests.
- Responsible workstream: Frontend and localization.
- Relevant future phase: Phase 18.

## 10. Inaccurate Operational Analytics

- Description: Metrics may be calculated incorrectly.
- Potential impact: Misleading operational decisions.
- Likelihood: Medium, because metric definitions depend on later data models.
- Mitigation: Clear metric definitions, tests, and documentation.
- Responsible workstream: Analytics.
- Relevant future phase: Phase 17.

## 11. Incomplete Audit History

- Description: Important events may not be recorded.
- Potential impact: Reduced accountability.
- Likelihood: Medium, because audit coverage must be maintained across features.
- Mitigation: Audit requirement in every workflow and acceptance criteria.
- Responsible workstream: Security and compliance.
- Relevant future phase: Phase 16 and Phase 19.

## 12. Unverified Regulatory Obligations

- Description: Legal requirements may not be fully understood.
- Potential impact: Compliance risk before real patient data use.
- Likelihood: High, because legal review has not yet occurred.
- Mitigation: Legal and compliance review before production use of real data.
- Responsible workstream: Governance.
- Relevant future phase: Phase 20.

## Confirmed Facts vs Assumptions

- Confirmed: Phase 1 foundation exists and checks pass.
- Confirmed: No real patient data is included.
- Assumption: The 20-phase roadmap order above is a planning baseline.
- Assumption: Indian data-protection and healthcare obligations require expert review.
- Decision required: Final file size limits, retention periods, and notification channels.
