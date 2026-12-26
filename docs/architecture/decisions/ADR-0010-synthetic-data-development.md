# ADR-0010: Synthetic Data for Development

## Decision Title
Use only synthetic patient data during development and testing.

## Context
No real patient data may be included; all development must use non-identifiable data.

## Options Considered
- Synthetic data (chosen).
- Real patient data with anonymization (risky; legal review needed).

## Decision
Use synthetic demo data exclusively in development; real data only after privacy and legal review.

## Reasoning
Meets data minimisation and compliance; no patient data leaked.

## Consequences
- Development features must be simulated.
- Test data generation scripts may be needed.

## Risks
- Synthetic data may not surface all edge cases.

## Future Review Conditions
- If real data is required for a specific test, obtain legal and privacy approval first.
