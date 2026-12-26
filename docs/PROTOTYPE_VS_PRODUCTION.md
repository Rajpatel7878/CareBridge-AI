# Prototype vs Production - CareBridge AI

## 1. Prototype

- Uses synthetic demo data.
- Demonstrates core workflows.
- Uses clearly labelled simulated AI mode.
- Runs in local development.
- Uses a test database.
- Uses demo-safe document processing.
- Does not process real patient data.

## 2. Production

- Requires approved infrastructure.
- Requires PostgreSQL persistence.
- Requires secure secret management.
- Requires verified authentication and CSRF.
- Requires private document storage.
- Requires backup and recovery.
- Requires monitoring.
- Requires privacy and legal review.
- Requires verified AI consent and external processing.
- Requires operational ownership.

## 3. Compliance Boundary

Building these requirements alone does not make the product legally compliant. Applicable Indian data-protection and healthcare obligations must be reviewed by qualified legal and compliance personnel before real patient data is used.
