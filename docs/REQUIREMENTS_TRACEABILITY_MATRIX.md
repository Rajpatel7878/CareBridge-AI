# Requirements Traceability Matrix - CareBridge AI

## Planned Roadmap Baseline

The following 20-phase roadmap is used for planning. Phases 1 and 2 are complete. Later phases are planned and not yet implemented.

| Phase | Planned Focus |
|---|---|
| 1 | Foundation |
| 2 | Requirements and workflow definition |
| 3 | Data model and persistence |
| 4 | Authentication and authorization |
| 5 | Patient profiles |
| 6 | Report upload and storage |
| 7 | Consent management |
| 8 | PDF extraction and OCR |
| 9 | AI integration |
| 10 | Doctor review |
| 11 | Referrals |
| 12 | Appointments |
| 13 | Follow-ups |
| 14 | Administration and assignments |
| 15 | Operational prioritization |
| 16 | Notifications |
| 17 | Population analytics |
| 18 | Localization |
| 19 | Security hardening and deployment |
| 20 | Testing, QA, and release readiness |

## Traceability Matrix

| Requirement ID | Description | User Role | Priority | Dependencies | Future Phase | Acceptance Criterion | Security/Privacy Classification | Verification Method |
|---|---|---|---|---|---|---|---|---|
| PR-001 | Provide healthcare coordination platform for patients, doctors, and administrators | All | High | Phase 1 foundation | 5-17 | Product requirements | Operational | Documentation review |
| UR-001 | Patient can manage own profile | Patient | High | Authentication | 5 | Patient Profile | Health data | Automated test |
| UR-002 | Doctor can access authorized patients only | Doctor | High | Authentication, assignment | 4, 10 | Authorization | Health data | Automated test |
| UR-003 | Administrator manages users with least privilege | Administrator | High | Authentication | 4, 14 | Admin Assignment | Confidential | Automated test |
| RU-001 | Patient cannot access other patient records | Patient | High | Authorization | 4 | Authorization | Health data | Automated test |
| RU-002 | Doctor cannot access unassigned patients | Doctor | High | Assignment, authorization | 4, 14 | Authorization | Health data | Automated test |
| RU-003 | Administrator does not automatically receive full report contents | Administrator | High | Authorization | 4, 14 | Authorization | Health data | Documentation review |
| JU-001 | New patient journey is defined | Patient | Medium | Requirements | 5 | Patient Profile | Health data | Documentation review |
| JU-002 | Report upload journey is defined | Patient | High | Requirements | 6 | Report Upload | Health data | Documentation review |
| JU-003 | Consent journey is defined | Patient | High | Requirements | 7 | Consent | Health data | Documentation review |
| JU-004 | Report results viewing journey is defined | Patient | High | Requirements | 8, 9 | AI Explanation | Health data | Documentation review |
| JU-005 | Doctor review journey is defined | Doctor | High | Requirements | 10 | Doctor Review | Health data | Documentation review |
| JU-006 | Referral journey is defined | Doctor | Medium | Requirements | 11 | Referral | Health data | Documentation review |
| JU-007 | Appointment journey is defined | Doctor | Medium | Requirements | 12 | Appointment | Health data | Documentation review |
| JU-008 | Follow-up journey is defined | Doctor | Medium | Requirements | 13 | Follow-Up | Health data | Documentation review |
| JU-009 | Doctor verification journey is defined | Administrator | Medium | Requirements | 14 | Admin Assignment | Confidential | Documentation review |
| JU-010 | Patient assignment journey is defined | Administrator | Medium | Requirements | 14 | Admin Assignment | Confidential | Documentation review |
| JU-011 | Operational monitoring journey is defined | Administrator | Medium | Requirements | 17 | Population Analytics | Operational | Documentation review |
| WF-001 | Report upload and processing workflow is defined | Patient | High | Requirements | 6-9 | Report Upload, Consent, PDF Extraction, OCR, AI Explanation | Health data | Documentation review |
| WF-002 | Doctor review workflow is defined | Doctor | High | Requirements | 10 | Doctor Review | Health data | Documentation review |
| WF-003 | Referral workflow is defined | Doctor | Medium | Requirements | 11 | Referral | Health data | Documentation review |
| WF-004 | Appointment workflow is defined | Doctor | Medium | Requirements | 12 | Appointment | Health data | Documentation review |
| WF-005 | Follow-up workflow is defined | Doctor | Medium | Requirements | 13 | Follow-Up | Health data | Documentation review |
| WF-006 | Administrative assignment workflow is defined | Administrator | Medium | Requirements | 14 | Admin Assignment | Confidential | Documentation review |
| DC-001 | Support readable PDF input | System | High | Upload workflow | 8 | PDF Extraction | Health data | Automated test |
| DC-002 | Support scanned PDF input | System | High | Upload workflow | 8 | OCR | Health data | Automated test |
| DC-003 | Support medical report image input | System | Medium | Upload workflow | 8 | OCR | Health data | Automated test |
| DC-004 | Validate file type and size | System | High | Upload workflow | 6 | Report Upload | Health data | Automated test |
| DC-005 | Preserve original file | System | High | Upload workflow | 6 | Report Upload | Health data | Automated test |
| CN-001 | Require explicit consent before AI processing | Patient | High | Consent workflow | 7, 9 | Consent | Health data | Automated test |
| CN-002 | Record consent and withdrawal | Patient | High | Consent workflow | 7 | Consent | Health data | Automated test |
| CN-003 | Block processing after withdrawal | System | High | Consent workflow | 7, 9 | Consent | Health data | Automated test |
| AI-001 | Use backend-only AI credentials | System | High | AI integration | 9 | AI Explanation | Confidential | Code review |
| AI-002 | Distinguish extracted facts from AI explanations | All | High | AI integration | 9 | AI Explanation | Health data | Automated test |
| AI-003 | Do not fabricate findings when AI unavailable | System | High | AI integration | 9 | AI Explanation | Health data | Automated test |
| AI-004 | Do not diagnose or prescribe | System | High | AI integration | 9 | AI Explanation | Health data | Documentation review |
| OP-001 | Provide explainable operational prioritization | Doctor, Administrator | Medium | Workflow items | 15 | Operational Priority | Operational | Automated test |
| OP-002 | Require reason for priority override | Doctor, Administrator | Medium | Operational prioritization | 15 | Operational Priority | Operational | Automated test |
| NT-001 | Provide required notification events | All | Medium | Workflows | 16 | Acceptance criteria by event | Operational | Automated test |
| AU-001 | Record required audit events | System | High | Workflows | 4, 19 | Audit Log | Confidential | Automated test |
| AU-002 | Prevent silent audit edits | System | High | Audit storage | 3, 19 | Audit Log | Confidential | Automated test |
| PH-001 | Provide aggregate operational analytics | Administrator | Medium | Data model | 17 | Population Analytics | Operational | Automated test |
| PH-002 | Minimize PII in analytics | Administrator | High | Analytics design | 17 | Population Analytics | Privacy | Code review |
| LC-001 | Support English and Hindi | All | Medium | Localization | 18 | Language Switching | None | Automated test |
| NF-001 | Enforce role-based authorization | All | High | Authentication | 4 | Authorization | Confidential | Automated test |
| NF-002 | Protect secrets in environment variables | System | High | Configuration | 1, 19 | Security baseline | Confidential | Code review |
| NF-003 | Handle AI service failures safely | System | High | AI integration | 9 | AI Explanation | Health data | Automated test |
| NF-004 | Preserve audit history | System | High | Audit storage | 3, 19 | Audit Log | Confidential | Automated test |
