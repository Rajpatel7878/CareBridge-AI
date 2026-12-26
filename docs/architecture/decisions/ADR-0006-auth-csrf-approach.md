# ADR-0006: Authentication and CSRF Approach

## Decision Title
Session cookie + readable CSRF cookie with header validation.

## Context
Same-origin architecture; frontend must read CSRF cookie and send as header.

## Options Considered
- Double-submit cookie + header (session cookie HttpOnly, CSRF cookie readable).
- JWT in localStorage + header (discarded for cookie approach).
- Separate domains with CORS (discarded).

## Decision
Use session cookie (HttpOnly, Secure, SameSite=Lax) and readable CSRF cookie (Secure, SameSite=Lax). Frontend reads CSRF cookie and sends X-CSRF-Token header.

## Reasoning
Preserves expected cookie behavior; simple JS read; compatible with Nginx same-origin.

## Consequences
- CSRF cookie must not be HttpOnly.
- Session cookie HttpOnly.

## Risks
- If domain splitting occurs later, redesign needed.

## Future Review Conditions
- If JWT adoption is mandated, evaluate migration path.
