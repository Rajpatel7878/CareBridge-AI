# CareBridge AI — Final External Blockers Register

**Date:** 2027-01-02

These items cannot be closed by code changes in this repository or environment. No legal, regulatory, or operational
approval is claimed. The system must not process real patient data until applicable items are closed.

| ID | Blocker | Why blocked | Exact evidence required to close | Status |
|---|---|---|---|---|
| EXT-01 | DPDP Act 2023 applicability and compliance assessment | Requires qualified legal/compliance review of the deployed roles, purposes, data categories, consent notice, and grievance process. | Signed compliance assessment from qualified counsel covering DPDP Act 2023 (and any Rules/notifications in force) mapped to CareBridge data flows. | BLOCKED EXTERNALLY |
| EXT-02 | IT Act and applicable SPDI requirements | Requires legal review of security practices, intermediaries, and sensitive personal data obligations. | Written legal opinion/checklist mapping IT Act and applicable SPDI rules to implemented controls and remaining gaps. | BLOCKED EXTERNALLY |
| EXT-03 | CERT-In applicability and incident-reporting obligations | Requires determination of whether CareBridge is in scope and incident-reporting timelines/contacts. | Documented applicability determination plus incident response policy with reporting timelines and designated contacts. | BLOCKED EXTERNALLY |
| EXT-04 | Healthcare record-retention policy (per data category) | Legal/clinical policy decision; current 30-day default is a technical default, not an approved period. | Approved retention schedule covering reports, extractions, processing records, AI analyses, consents, audit events, backups, and legal holds. | BLOCKED EXTERNALLY |
| EXT-05 | Consent and withdrawal policy (incl. historical AI records) | Legal/clinical decision on consent text, notice versioning, withdrawal effects on existing history. | Approved consent language/policy version and written rule for historical AI analyses after withdrawal and deletion. | BLOCKED EXTERNALLY |
| EXT-06 | AI provider data-processing agreement (Gemini) | Contractual/legal arrangement with provider. | Executed DPA/terms with Google covering data use, retention, sub-processors, security, and breach notification. | BLOCKED EXTERNALLY |
| EXT-07 | Cross-border data-processing approval | Requires assessment of data transfer outside India and applicable approvals. | Documented transfer impact assessment/approval (and any contractual safeguards) for the chosen AI provider and hosting region. | BLOCKED EXTERNALLY |
| EXT-08 | AI medical-device classification assessment | Regulatory determination needed for AI explanation feature. | Written classification assessment (e.g., under applicable medical device rules) and any registrations/constraints if in scope. | BLOCKED EXTERNALLY |
| EXT-09 | Breach response and notification SOP | Organizational process decision. | Approved breach response SOP with roles, triage, containment, notification timelines, and contact list. | BLOCKED EXTERNALLY (implementation added; SOP pending) |
| EXT-10 | Grievance and patient-support process | Organizational/legal requirement. | Published grievance officer/contact, intake process, SLAs, escalation path, and record-keeping process. | BLOCKED EXTERNALLY (implementation added; SOP pending) |
| EXT-11 | Production domain and trusted TLS certificate | Technical implementation complete in repository; external domain and certificate required. | Owned production domain, DNS A/AAAA records configured, Let's Encrypt ACME certificate issued and renewed, hostname validation verified, HTTPS handshake tested from external client, cert renewal automation verified. | PARTIALLY VERIFIED |
| EXT-12 | Docker runtime and deployment infrastructure | Docker is installed and running on WSL2; CareBridge AI stack verified; all 6 Docker reports produced; all acceptance criteria pass. | VERIFIED |
| EXT-13 | Authorized Gemini API credentials | No valid authorized key; previously exposed keys must never be reused. | Newly issued backend-only `GEMINI_API_KEY` stored in secret manager, synthetic-document live test, confirmation key is revoked/rotated per policy, and no key appears in logs/bundles. | BLOCKED EXTERNALLY |
| EXT-14 | External key manager (HashiCorp Vault / AWS KMS / Azure Key Vault) | Only fail-closed interfaces exist; no configured service/credentials. | Provisioned secret store, implemented adapter, integration test with rotation, least-privilege policy, and verified key retrieval without logging key material. | BLOCKED EXTERNALLY (environment integration pending) |
| EXT-15 | Monitoring, alerting, and legal-hold operating procedure | Operational infrastructure/ownership not provided. | Configured uptime/error/backup alerts, log retention/access controls, and documented procedure for creating/releasing `RetentionHold` records. | BLOCKED EXTERNALLY |

## Notes

- Destructive retention is implemented but **disabled by default** (`RETENTION_DRY_RUN=true`,
  `RETENTION_DELETION_APPROVED=false`) until EXT-04/EXT-05 are approved.
- Technical deletion/export endpoints do not establish legal compliance by themselves.
- No external service or infrastructure component is marked verified where it was not actually tested.
