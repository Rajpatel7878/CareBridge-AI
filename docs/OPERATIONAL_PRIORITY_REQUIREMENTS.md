# Operational Priority Requirements - CareBridge AI

## 1. Purpose

Operational prioritization helps healthcare teams organize pending coordination work. It is not a clinical risk prediction system.

## 2. Clinical Risk Prediction vs Operational Prioritization

### Clinical Risk Prediction

A medical prediction requiring appropriate validation and governance. This is outside the scope of Phase 2 and must not be implemented as an unvalidated model.

### Operational Prioritization

Organizing work based on documented workflow conditions. This is the approved scope.

## 3. Operational Factors

Potential factors include:

- Pending doctor review.
- Overdue follow-ups.
- Documented coordination needs.
- Explicit review flags.
- Clinician-entered priority where supported.

## 4. Priority Result Requirements

Every priority result must include:

- Contributing factors.
- Explanation.
- Current status.
- History.
- Manual override.
- Mandatory override reason.
- Audit event.

## 5. Manual Override

- Authorized users may override priority.
- Override reason is mandatory.
- Override history must be preserved.
- Override must create an audit event.

## 6. Safety Boundaries

- Do not invent medical thresholds.
- Do not create clinical scoring formulas.
- Do not present operational priority as a diagnosis or treatment recommendation.
- Priority must be explainable in plain language.
- Priority must be reviewable by clinicians.

## 7. Queue Requirements

- Queue items must show status.
- Queue items must show reason for priority.
- Queue items must allow filtering by status.
- Queue items must preserve history.
