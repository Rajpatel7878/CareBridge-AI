# ADR-0012: CI/CD Strategy

## Decision Title
GitHub Actions for CI; deployment pipeline in later phases.

## Context
The repository uses GitHub; automated checks on each PR.

## Options Considered
- GitHub Actions (chosen).
- GitLab CI, Jenkins (not needed; platform matches).

## Decision
Use GitHub Actions to run tests, lint, format, and build checks.

## Reasoning
Matches repository platform; easy configuration; integrates with CI checks.

## Consequences
- All PRs must pass checks.
- Manual deployment outside CI in early phases.

## Risks
- Runner availability; dependency version drift.

## Future Review Conditions
- Phase 20 will add deployment workflows; evaluate migration if platform changes.
