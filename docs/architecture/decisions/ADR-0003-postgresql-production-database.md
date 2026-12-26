# ADR-0003: PostgreSQL Production Database

## Decision Title
Use PostgreSQL as the production database.

## Context
The platform needs a robust relational store for users, records, and audit events.

## Options Considered
- PostgreSQL (chosen).
- MySQL (weaker JSON/full-text features).
- MongoDB (poor fit for relational data and integrity).

## Decision
Use PostgreSQL in production/staging; SQLite for local dev and tests.

## Reasoning
Strong consistency, constraints, ecosystem, SQLAlchemy support.

## Consequences
- Requires PostgreSQL server in staging/prod.
- Developers must test PostgreSQL compatibility.

## Risks
- No PostgreSQL available in dev environment now.

## Future Review Conditions
- If a managed NoSQL store becomes necessary for scale, revisit.
