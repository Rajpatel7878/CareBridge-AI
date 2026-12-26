# ADR-0005: Nginx Same-Origin Reverse Proxy

## Decision Title
Serve frontend and API under one origin via Nginx.

## Context
CSRF cookie behavior depends on same-origin routing. Splitting domains breaks expected cookie behavior.

## Options Considered
- Nginx same-origin (chosen).
- Separate frontend/backend domains (would require CSRF redesign).

## Decision
Use Nginx as reverse proxy serving frontend assets and routing /api/* to FastAPI under one public origin.

## Reasoning
Preserves cookie-based CSRF; simplifies CORS; standard production pattern.

## Consequences
- Nginx config must be tested.
- Only Nginx exposes public ports.

## Risks
- Misconfiguration can break CSRF or routing.

## Future Review Conditions
- If a CDN or separate domain is required, redesign CSRF deliberately.
