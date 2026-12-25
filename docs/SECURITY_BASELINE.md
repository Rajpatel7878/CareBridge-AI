# Security Baseline - CareBridge AI

## Secret Handling

- All secrets and credentials are stored in environment variables.
- `.env` files are excluded from Git via `.gitignore`.
- `.env.example` contains placeholders only; never real values.
- No API keys, passwords, or tokens are hardcoded in source code.
- No secrets are printed in application logs.
- The previous (compromised) Gemini API key is never reused or stored.

## Environment Configuration

- Configuration is loaded from environment variables with safe development defaults.
- The backend `app/core/config.py` uses `os.getenv` with defaults for non-sensitive settings.
- Frontend environment variables use the `VITE_` prefix and are loaded by Vite.
- Production values must be provided through the deployment environment, not committed.

## Git Exclusion Rules

The following are excluded from Git (see `.gitignore`):

- `.env`, `.env.local`, `.env.production`
- `node_modules/`
- `backend/.venv`
- Build outputs (`frontend/dist`, backend coverage)
- IDE and OS files

## Sensitive Information Handling

- No real patient data is included anywhere in the repository.
- No patient records, medical reports, or PII are committed.
- Logs must not contain secrets, tokens, or patient identifiers.
- Error messages must not leak internal details in production (to be enforced in later phases).

## Development Data Policy

- Use only synthetic, non-identifiable data for development and testing.
- Never use real patient data in development environments.
- Test fixtures must not contain real PII.
- Any future data imports must be de-identified and reviewed before use.

## Security Checks (Phase 1)

- `.gitignore` exists and excludes `.env`.
- `.env.example` contains placeholders only.
- No credentials are hardcoded in source.
- No patient data is included.
- No secrets appear in logs (logging configured to stdout with safe format).