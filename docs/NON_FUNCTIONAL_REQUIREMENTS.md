# Non-Functional Requirements - CareBridge AI

## 1. Security

- Authentication must be implemented in a later phase.
- Authorization must enforce role-based access.
- CSRF protection must be designed for same-origin deployment.
- Secure cookies must be used where applicable.
- Secrets must be stored in environment variables.
- Document access must be private.
- API communication must be secure.
- Auditability must be maintained.

## 2. Privacy

- Data minimization must be applied.
- Informed consent must be required for processing.
- Access transparency must be provided.
- Retention and deletion policies must be defined before production.
- Consent withdrawal must be supported.
- Synthetic data must be used in development.

## 3. Reliability

- Errors must be handled gracefully.
- Service availability must be monitored in production.
- Database integrity must be maintained.
- Backup and restoration must be planned.
- AI service failure must not corrupt data or create fabricated findings.

## 4. Performance

- The interface must be responsive.
- Document handling must be efficient.
- API response expectations will be finalized and measured later.
- No unsupported numerical performance claims are made.

## 5. Usability

- Patient experience must be beginner-friendly.
- Status messages must be clear.
- Design must be responsive.
- Accessibility must be considered.

## 6. Localization

- English support is required.
- Hindi support is required.
- Translated content must be consistent.
- Language selection must not change underlying records.

## 7. Maintainability

- Frontend and backend must remain modular.
- APIs must be documented.
- Automated testing must be maintained.
- CI/CD readiness must be considered.
- Code must follow project conventions.
