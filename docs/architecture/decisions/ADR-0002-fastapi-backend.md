# ADR-0002: FastAPI Backend

## Decision Title
Use FastAPI for the backend API.

## Context
The backend must expose a REST API with validation, auth, and async support.

## Options Considered
- FastAPI (chosen).
- Django REST Framework (heavier; ORM coupled).
- Flask (less type-driven; manual validation).

## Decision
Use FastAPI + Pydantic + Uvicorn.

## Reasoning
Already in Phase 1; automatic OpenAPI; Pydantic integration; async support; good performance.

## Consequences
- Async discipline required.
- Blocking calls must be offloaded.

## Risks
- Misuse of sync code in async handlers.

## Future Review Conditions
- If a full admin framework is needed, reconsider Django.
