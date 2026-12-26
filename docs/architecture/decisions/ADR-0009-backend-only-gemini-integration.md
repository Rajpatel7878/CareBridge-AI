# ADR-0009: Backend-Only Gemini Integration

## Decision Title
Gemini API accessed only from the backend; never exposed to the frontend.

## Context
AI integration requires backend credentials; security architecture prohibits key exposure.

## Options Considered
- Backend-only (chosen).
- Frontend calls via proxy (adds latency and complexity).
- Client-side SDK (would expose API key).

## Decision
Backend-only integration. API key in environment variable. Frontend never sees Gemini key.

## Reasoning
Security architecture; prevents key leakage; aligns with design docs.

## Consequences
- All AI calls server-side.
- Latency added by inter-process call.

## Risks
- If frontend needs AI features, redesign required.

## Future Review Conditions
- If client-side AI is mandated, evaluate trusted proxy approach.
