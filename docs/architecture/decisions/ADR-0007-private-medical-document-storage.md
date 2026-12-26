# ADR-0007: Private Medical Document Storage

## Decision Title
Store uploaded documents in private storage accessed only through backend authorization.

## Context
Documents must not be publicly accessible; access controlled by roles.

## Options Considered
- Private backend storage (chosen).
- Public S3 bucket with ACLs and signed URLs (possible later).

## Decision
Store files outside web roots; serve through FastAPI with auth and authorization checks.

## Reasoning
Meets least-privilege; avoids accidental public URLs; aligns with consent and role boundaries.

## Consequences
- All access goes through backend.
- No direct download links.

## Risks
- Backend must enforce access checks at every entry point.

## Future Review Conditions
- If CDN with signed URLs is mandated, evaluate migration path with auth preserved.
