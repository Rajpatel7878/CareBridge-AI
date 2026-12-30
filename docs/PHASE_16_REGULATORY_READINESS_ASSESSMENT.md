# Phase 16 — Regulatory Readiness Assessment (Indian Laws)

## Disclaimer

This assessment identifies potentially applicable Indian laws and regulations and maps them to the application's technical controls. It does not constitute legal advice, compliance certification, or a determination that the application is compliant with any law. Qualified legal counsel must review all findings before any production deployment or real patient data use.

## 1. Digital Personal Data Protection Act, 2023 (DPDP Act)

- **Official source**: Ministry of Electronics and Information Technology (MeitY), Government of India. DPDP Act, 2023 (Act No. 22 of 2023), published in the Gazette of India on August 11, 2023.
- **Publication/version date**: August 11, 2023 (assent date); commencement/implementation notifications pending as of assessment date.
- **Applicability question**: Does CareBridge AI process "digital personal data" of data principals in India? Yes — patient names, emails, phone numbers, addresses, medical reports, and extracted text are personal data in digital form. The application is a healthcare coordination platform that may be offered to users in India.
- **Potential CareBridge AI impact**:
  - Patient identity data (email, name, phone, address) is collected and stored.
  - Medical reports and extracted text are sensitive personal data.
  - AI consent records involve sharing data with an external AI provider (Google Gemini).
  - Data is stored in SQLite (development) or PostgreSQL (production target).
  - Aggregated population health data may be considered anonymized if truly de-identified.
- **Existing technical controls**:
  - Role-based access (patient/doctor/admin).
  - Opt-in AI consent mechanism.
  - File validation and size limits.
  - Audit logging of access events.
  - Argon2id password hashing.
  - CSRF protection on state-changing routes.
- **Gaps**:
  - No documented data retention policy or deletion mechanism.
  - No data subject access/export endpoint.
  - No user-initiated data deletion endpoint.
  - Audit logs include PII (failed login email) without redaction.
  - No backup retention or destruction policy.
  - No privacy notice for patients or staff.
- **Action required**: Legal review required. Implement data subject rights (access, correction, erasure) before any real patient data use. Define retention periods with legal approval.
- **Qualified legal review needed**: Yes.

## 2. Information Technology Act, 2000 and applicable rules

- **Official source**: Information Technology Act, 2000 (as amended in 2008); Information Technology (Reasonable Security Practices and Procedures and Sensitive Personal Data or Information) Rules, 2011.
- **Publication/version date**: IT Act 2000 (as amended 2008); Rules 2011.
- **Applicability question**: Does the application collect, receive, store, or process "sensitive personal data or information" (SPDI) as defined in Rule 3 of the IT Rules 2011? Yes — medical reports, health information, and passwords are SPDI.
- **Potential CareBridge AI impact**:
  - Medical reports and extracted text clearly fall under SPDI.
  - Passwords are explicitly listed as SPDI under Rule 3.
  - Reasonable security practices (Rule 8) require documented security practices.
  - Privacy policy and grievance officer required for body corporates collecting SPDI.
- **Existing technical controls**:
  - Argon2id password hashing.
  - Role-based access controls.
  - CSRF protection.
  - File validation and size limits.
  - Audit logging.
  - Secure session management.
- **Gaps**:
  - No privacy policy document observed.
  - No grievance officer or complaint mechanism.
  - No documented "reasonable security practices and procedures" (e.g., ISO 27001, or other standard) formally adopted.
  - No data subject consent mechanism beyond AI processing (general data collection consent).
- **Action required**: Legal review required. Adopt a recognized security standard (e.g., ISO 27001) or document internal security practices. Appoint grievance officer. Publish privacy policy.
- **Qualified legal review needed**: Yes.

## 3. CERT-In directions

- **Official source**: CERT-In (Indian Computer Emergency Response Team) directions under Section 70B of the IT Act, 2000.
- **Publication/version date**: Various; most recent significant directions issued in 2022 (6-hour incident reporting, log retention 180 days, etc.).
- **Applicability question**: Does CareBridge AI fall under the category of "intermediaries" or "service providers" subject to CERT-In directions? Potentially, if operated from or targeting India and providing digital services.
- **Potential CareBridge AI impact**:
  - 6-hour incident reporting requirement for cyber incidents.
  - 180-day log retention requirement.
  - Synchronization of system clocks to NTP servers.
  - Registration of certain entities.
- **Existing technical controls**:
  - Audit logging of security events.
  - No observed NTP synchronization or log retention policy.
- **Gaps**:
  - No 180-day log retention policy.
  - No incident response procedure documented.
  - No NTP synchronization configuration observed.
  - No CERT-In registration assessment.
- **Action required**: Legal review to determine applicability. If applicable, implement log retention (180 days), incident response, and NTP sync.
- **Qualified legal review needed**: Yes.

## 4. Healthcare-sector requirements

- **Official source**: Various; National Medical Commission (NMC), National Health Authority (NHA), Ministry of Health and Family Welfare (MoHFW). No single comprehensive health data protection law currently in force in India (the Digital Information Security in Healthcare Act (DISHA) was proposed but not enacted as of assessment date).
- **Publication/version date**: N/A (no enacted health-specific data protection law).
- **Applicability question**: Are there healthcare-specific regulations that apply to a coordination platform handling medical reports and AI explanations?
- **Potential CareBridge AI impact**:
  - Telemedicine Practice Guidelines (2020) may apply if the platform facilitates doctor-patient consultations.
  - NMC guidelines on medical ethics may apply to doctors using the platform.
  - ABDM (Ayushman Bharat Digital Mission) standards may apply if integrated with national health infrastructure (not currently integrated).
- **Existing technical controls**: None specific to healthcare regulations.
- **Gaps**: No assessment of telemedicine guidelines applicability; no ABDM integration assessment.
- **Action required**: Legal review to determine if telemedicine guidelines apply. If the platform facilitates consultations, additional compliance measures may be needed.
- **Qualified legal review needed**: Yes.

## 5. Medical-device / clinical software regulatory considerations

- **Official source**: Medical Devices Rules, 2017 (under Drugs and Cosmetics Act, 1940); Central Drugs Standard Control Organization (CDSCO).
- **Publication/version date**: Medical Devices Rules, 2017 (amended).
- **Applicability question**: Does CareBridge AI's AI report-understanding functionality constitute a "medical device" or "in vitro diagnostic medical device"?
- **Potential CareBridge AI impact**:
  - The application provides AI-generated explanations of medical reports with an explicit disclaimer: "AI-generated explanation — not a diagnosis or substitute for professional medical advice."
  - AI output is strictly descriptive (summary, key findings, terminology, questions for doctor). It does not diagnose, prescribe, or predict.
  - If the product's intended functionality expands to include diagnosis, prediction, or treatment recommendations, it would likely enter medical device regulatory scope.
- **Existing technical controls**:
  - AI safety rules prohibit diagnosis, prescription, dose changes, and prediction.
  - AI output validated against source text; no invented values.
  - Simulated mode clearly labelled.
  - Disclaimer on every AI output.
- **Gaps**: No formal regulatory assessment of the AI functionality's classification. The disclaimer alone does not determine regulatory scope; intended use and claims matter.
- **Action required**: Specialist assessment by a regulatory affairs expert to determine if the AI functionality falls within medical device scope under the Medical Devices Rules, 2017.
- **Qualified legal/regulatory review needed**: Yes.

## Summary table

| Requirement | Applicability | Status | Legal review needed |
|-------------|---------------|--------|---------------------|
| DPDP Act 2023 | Likely applicable | Gaps identified | Yes |
| IT Act 2000 + Rules 2011 | Applicable (SPDI) | Gaps identified | Yes |
| CERT-In directions | Possibly applicable | Gaps identified | Yes |
| Healthcare-sector (telemedicine) | Possibly applicable | Not assessed | Yes |
| Medical device / clinical software | Possibly applicable | Not assessed | Yes |

## Distinguishing verified controls vs. gaps

### Verified technical controls (evidence in code)

1. Argon2id password hashing (`security.py`).
2. Random session tokens (32 bytes, `secrets.token_urlsafe`).
3. HTTP-only session cookie.
4. CSRF double-submit cookie with session binding.
5. Role-based access controls (patient/doctor/admin).
6. Object-level authorization on all relevant routes.
7. File MIME type + magic-byte validation.
8. File size limit (10 MB default).
9. UUID-based storage keys.
10. Path traversal guard on storage keys (Phase 16).
11. AI consent opt-in with grant/withdrawal.
12. AI consent checked immediately before provider call.
13. AI output validated against source text.
14. AI safety rules prohibiting diagnosis/prescription.
15. Simulated mode clearly labelled and rejected in production.
16. Provider credentials backend-only.
17. Audit logging of security events.
18. Session expiration (absolute + idle).
19. Rate limiting on login and AI analyze.
20. Redis fail-safe (no silent fallback in production).

### Documented policies and procedures

1. AI consent purpose and policy version (`ai-consent-v1`).
2. AI safety boundaries (system prompt, prohibited patterns).
3. Document processing failure handling (visible error statuses).
4. Operational priority rules (approved operational settings, not clinical thresholds).

### Unimplemented controls

1. Data retention policy (all categories).
2. Data subject access/export endpoint.
3. Data deletion/erasure endpoint.
4. PII redaction in audit logs.
5. Log retention (180 days for CERT-In).
6. Backup/restore procedures.
7. Privacy policy document.
8. Grievance officer / complaint mechanism.
9. Incident response procedure.
10. NTP synchronization.
11. Non-root container users.
12. TLS termination.

### Legal interpretation requiring qualified counsel

1. Whether the DPDP Act is currently in force (commencement notifications).
2. Whether the application is a "data fiduciary" under the DPDP Act.
3. Whether medical reports are "sensitive personal data" under the IT Rules 2011.
4. Whether the application is an "intermediary" under the IT Act.
5. Whether CERT-In directions apply.
6. Whether telemedicine guidelines apply.
7. Whether the AI functionality is a "medical device" under the Medical Devices Rules, 2017.
8. Whether a Data Processing Agreement with Google (Gemini provider) is required.

### Regulatory questions requiring specialist assessment

1. Data residency: Where will patient data be stored? Are there requirements to store health data within India?
2. Cross-border transfer: Does sending extracted text to Google Gemini constitute cross-border transfer of personal data? What safeguards are required?
3. Retention periods: What are the minimum and maximum retention periods for medical records, audit logs, and AI analysis under Indian law?
4. Minor patients: Does the application handle data of minors? What additional consent requirements apply?
5. Data breach notification: What are the notification obligations and timelines in case of a data breach?

## Recommendations

1. **Do not deploy with real patient data** until legal review is complete and unimplemented controls are addressed.
2. **Engage qualified legal counsel** to review DPDP Act, IT Act, CERT-In, and healthcare-specific applicability.
3. **Engage a regulatory affairs specialist** to assess medical device classification of the AI functionality.
4. **Implement data subject rights** (access, correction, erasure) as a prerequisite for any production use.
5. **Define and document retention periods** for each data category with legal approval.
6. **Publish a privacy policy** and appoint a grievance officer.
7. **Do not claim compliance** with any law until verified by qualified counsel.