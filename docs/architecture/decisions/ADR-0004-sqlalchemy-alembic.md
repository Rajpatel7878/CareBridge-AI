# ADR-0004: SQLAlchemy and Alembic

## Decision Title
Use SQLAlchemy 2 with Alembic for ORM and migrations.

## Context
The backend needs an ORM and a migration strategy.

## Options Considered
- SQLAlchemy + Alembic (chosen).
- Tortoise ORM (less mature ecosystem).
- Prisma (Python support limited).

## Decision
Use SQLAlchemy 2 ORM and Alembic migrations.

## Reasoning
Mature; supports PostgreSQL and SQLite; standard migration tooling.

## Consequences
- Migration scripts must be reviewed.
- Destructive changes avoided.

## Risks
- Migration errors in production.

## Future Review Conditions
- If migration complexity grows, consider managed migration services.
