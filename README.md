
# CareBridge AI

### AI-Assisted Population Health Management & Care Coordination Platform

CareBridge AI is a healthcare coordination platform designed to help patients, doctors, and administrators manage care workflows through a unified digital experience. It brings together patient-facing services, clinician workflows, administrative operations, document processing, and population-level insights in one application.

> **Project Status:** Active Development — Technical implementation and automated verification are progressing. External legal, regulatory, provider, domain, and production-operational approvals remain outstanding.

<p align="center">
  <strong>Patient Experience</strong> ·
  <strong>Doctor Workspace</strong> ·
  <strong>Admin Operations</strong> ·
  <strong>Population Health Insights</strong>
</p>

---

## Table of Contents

- [Overview](#overview)
- [Project Vision](#project-vision)
- [Key Features](#key-features)
- [User Roles](#user-roles)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Installation and Setup](#installation-and-setup)
- [Running with Docker](#running-with-docker)
- [Environment Configuration](#environment-configuration)
- [Testing](#testing)
- [Security and Privacy](#security-and-privacy)
- [AI Integration](#ai-integration)
- [Deployment Strategy](#deployment-strategy)
- [Project Documentation](#project-documentation)
- [Future Improvements](#future-improvements)
- [Contributing](#contributing)
- [Disclaimer](#disclaimer)
- [License](#license)

---

## Overview

Healthcare journeys often involve disconnected records, delayed communication, manual coordination, and limited visibility across care teams.

CareBridge AI aims to address these challenges through a unified digital platform that connects patients, doctors, and healthcare administrators.

The platform provides role-based dashboards, care coordination workflows, document processing, AI-assisted functionality, and population-level analytics.

CareBridge AI is designed to improve healthcare workflow coordination, operational visibility, and accessibility while keeping privacy and security considerations central to its engineering.

## Project Vision

Our vision is to build a connected healthcare ecosystem where patients, doctors, and administrators can collaborate more effectively through a secure and intelligent digital platform.

### Primary Objectives

- Simplify healthcare coordination.
- Improve communication between patients and doctors.
- Provide centralized patient-facing workflows.
- Support document processing and information extraction.
- Enable data-driven population health insights.
- Improve administrative workflow management.
- Implement strong authentication and authorization.
- Build a scalable and maintainable architecture.

---

## Key Features

### 1. Patient Management

- Patient dashboard.
- Patient profile management.
- Access to supported care-coordination workflows.
- Appointment and referral workflows.
- Patient data export functionality.
- Deletion-request workflow.
- Patient grievance submission and tracking.

### 2. Doctor Dashboard

- Doctor workspace.
- Patient-related workflow access based on authorization.
- Care coordination functionality.
- Relevant patient information and workflow visibility.

### 3. Admin Dashboard

- Administrative dashboard.
- User and workflow management.
- Operational oversight.
- Grievance management.
- Security incident tracking.
- Population health analytics.

### 4. AI-Powered Document Processing

- PDF document processing.
- OCR-based text extraction.
- AI provider integration.
- Structured output validation.
- Consent-aware external AI processing.
- Prompt-injection security protections.

### 5. Population Health Analytics

- Aggregate population-level insights.
- Operational indicators.
- Privacy-aware aggregation.
- Small-group suppression to reduce disclosure risk.
- No unrestricted patient-level analytics exports.

### 6. Security and Privacy

- Role-Based Access Control (RBAC).
- Secure password hashing using Argon2.
- Session management.
- CSRF protection.
- Rate limiting.
- Audit logging.
- Sensitive information redaction.
- Backup encryption.
- Retention safeguards.

### 7. Infrastructure and DevOps

- Docker containerization.
- Docker Compose orchestration.
- PostgreSQL database.
- Redis integration.
- Nginx reverse proxy.
- Health checks.
- CI/CD automation.
- Automated testing and security scanning.

---

## User Roles

| Role | Responsibilities |
|---|---|
| Patient | Access permitted patient workflows, appointments, referrals, grievances and data requests. |
| Doctor | Access authorized doctor workspace and care coordination functionality. |
| Administrator | Manage supported administrative workflows, grievances, incidents and operational information. |

All sensitive authorization decisions are enforced on the backend.

---

## System Architecture

CareBridge AI follows a modular client-server architecture.

```text
                  ┌──────────────────────────┐
                  │       Web Browser        │
                  │    React + TypeScript    │
                  └────────────┬─────────────┘
                               │
                               ▼
                  ┌──────────────────────────┐
                  │       Nginx Proxy        │
                  │   Routing / TLS / Headers│
                  └────────────┬─────────────┘
                               │
                               ▼
                  ┌──────────────────────────┐
                  │       FastAPI API        │
                  │ Authentication / RBAC    │
                  │ Business Logic / Services│
                  └──────────┬───────────────┘
                             │
                   ┌─────────┴─────────┐
                   ▼                   ▼
          ┌────────────────┐  ┌────────────────┐
          │   PostgreSQL   │  │     Redis      │
          │   Database     │  │ Cache / Limits │
          └────────────────┘  └────────────────┘

                  Backend-managed storage
                  Backend-mediated AI services
```

---

## Technology Stack

### Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- React Router
- React i18next

### Backend

- Python
- FastAPI
- Pydantic
- SQLAlchemy
- Alembic
- Argon2

### Database and Infrastructure

- PostgreSQL
- SQLite
- Redis
- Docker
- Docker Compose
- Nginx

### Testing and Code Quality

- Pytest
- Playwright
- ESLint
- Ruff
- TypeScript
- Prettier
- Dependency security scanning

---

## Project Structure

```text
CareBridge-AI/
│
├── backend/
│   ├── app/
│   ├── tests/
│   ├── alembic/
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
│
├── docs/
│   ├── Architecture Documentation
│   ├── Security Reports
│   ├── Technical Audit Reports
│   ├── Deployment Documentation
│   └── Testing Reports
│
├── scripts/
│
├── nginx/
│
├── .github/
│   └── workflows/
│
├── docker-compose.yml
├── .gitignore
└── README.md
```

---

## Installation and Setup

### Prerequisites

Make sure you have installed:

- Git
- Python
- Node.js and npm
- Docker Desktop
- Docker Compose

### Step 1: Clone the Repository

```bash
git clone https://github.com/Rajpatel7878/CareBridge-AI.git
```

### Step 2: Navigate to the Project

```bash
cd CareBridge-AI
```

### Step 3: Configure Environment Variables

Review the environment examples and configuration documentation.

Create the required local environment files and configure your development secrets.

**Never commit API keys, passwords, private keys, or `.env` files.**

---

## Running with Docker

Build and start the application:

```bash
docker compose up --build -d
```

Check running containers:

```bash
docker compose ps
```

View application logs:

```bash
docker compose logs --tail=100
```

Stop the application:

```bash
docker compose down
```

To remove persistent volumes as well:

```bash
docker compose down -v
```

**Warning:** The last command deletes persisted local database and service data.

Use the appropriate Compose configuration and environment instructions for your selected development or production environment.

---

## Environment Configuration

The application uses environment-based configuration.

Important configuration areas include:

| Variable / Setting | Purpose |
|---|---|
| DATABASE_URL | Database connection |
| Redis configuration | Redis connectivity |
| APP_DOMAIN | Application domain |
| ACME_EMAIL | Certificate renewal contact |
| TLS_MODE | TLS configuration |
| PUBLIC_BASE_URL | Public application URL |
| AI provider configuration | Backend AI integration |
| External AI consent | Controls eligible external AI processing |

Actual variable names and required values should be checked against the current configuration files.

> Never expose backend secrets through frontend `VITE_*` variables. These variables are included in client-side builds.

---

## Testing

CareBridge AI uses automated testing and code-quality tools to improve reliability.

### Backend Tests

```bash
cd backend
pytest
```

Run linting:

```bash
ruff check .
```

Check formatting:

```bash
ruff format --check .
```

### Frontend Tests

```bash
cd frontend
npm test
```

Run ESLint:

```bash
npm run lint
```

TypeScript validation:

```bash
npx tsc --noEmit
```

Production build:

```bash
npm run build
```

### End-to-End Testing

Playwright is used for browser-based integration and end-to-end verification.

Run it using the test commands and environment documented in the repository.

Refer to the latest test reports for current verified test counts.

---

## Security and Privacy

Security and privacy are important engineering priorities in CareBridge AI.

Implemented technical controls reported during development include:

- Secure password hashing.
- Role-based authorization.
- Session and CSRF protections.
- Rate limiting.
- Audit logging.
- Sensitive log-data redaction.
- Patient-scoped data export.
- Deletion-request workflows.
- Retention safeguards.
- Encrypted backup and restore mechanisms.
- Hardened Docker configurations.
- Nginx security headers.

### Data Protection Principles

- Use synthetic data during development and demonstrations.
- Do not expose real patient information.
- Protect credentials and encryption keys.
- Apply least-privilege access.
- Maintain audit trails for sensitive operations.
- Review retention and deletion requirements.
- Obtain applicable legal and security approvals before production use.

Passing automated tests does not independently establish legal compliance.

---

## AI Integration

CareBridge AI includes an AI integration architecture designed to support document-related and workflow assistance.

### AI Capabilities

- Backend-mediated AI provider communication.
- Document text extraction.
- Structured AI response validation.
- Consent-aware external processing.
- Prompt-injection protections.
- Simulated AI provider for development and testing.

The AI functionality is designed as an assistance layer, not as an independent clinical authority.

**AI-generated information must not be treated as a diagnosis, prescription, emergency assessment, or substitute for qualified medical professionals.**

---

## Deployment Strategy

The planned frontend hosting platform is **AWS Amplify**.

The complete production architecture will require additional services and configuration.

| Component | Planned Direction |
|---|---|
| Frontend | AWS Amplify |
| Backend API | AWS application/container hosting |
| Database | Managed PostgreSQL |
| Cache | Redis-compatible managed service |
| Document storage | Secure object storage |
| Secrets | Managed secrets and key management |
| Networking | Secure private networking |
| Domain | Custom domain and DNS |
| TLS | Publicly trusted certificates |
| Monitoring | Centralized logs, metrics and alerts |

Deployment must include proper CORS, CSRF, secure-cookie, secrets, networking, backup and recovery configuration.

No production deployment or paid AWS resources are implied by this repository.

---

## Project Documentation

The `docs/` directory contains project implementation and verification records.

Documentation areas include:

- Technical architecture.
- Phase implementation reports.
- Security audit reports.
- Privacy and consent documentation.
- Docker deployment reports.
- TLS and domain configuration.
- AI integration verification.
- Backup and recovery reports.
- CI/CD documentation.
- AWS Amplify deployment readiness.

Always consult the latest reports for the current verification status of a feature.

---

## Future Improvements

The project roadmap includes further work in:

- AWS Amplify frontend deployment.
- Secure backend cloud deployment.
- Production domain and trusted TLS verification.
- Monitoring and alerting integration.
- Independent penetration testing.
- Operational incident-response readiness.
- Further accessibility improvements.
- Expanded automated integration testing.
- Production backup and recovery exercises.
- Completion of applicable regulatory and provider approvals.

---

## Contributing

Contributions are welcome!

If you would like to improve CareBridge AI:

1. Fork the repository.
2. Create a new feature branch.
3. Implement your changes.
4. Add or update tests.
5. Run the relevant quality checks.
6. Submit a pull request with a clear description.

Please do not include real patient records, secrets, private keys, database dumps, or local installation artifacts in contributions.

---

## Disclaimer

CareBridge AI is a software development and healthcare workflow coordination project.

It is not a certified medical device, does not provide a substitute for professional medical advice, and should not be used for independent diagnosis or treatment decisions.

The project must not be represented as legally compliant, clinically validated, or production-ready solely because automated tests pass.

Production use requires applicable legal, regulatory, clinical, security, provider, and operational approvals.

---

## License

No license is currently specified.

Unless a license is added to the repository, standard copyright restrictions apply.

---

<p align="center">
  <strong>CareBridge AI</strong>
  <br/>
  Building more connected, secure and privacy-conscious healthcare workflows.
  <br/><br/>
  <strong>Developed with a vision to make healthcare coordination smarter.</strong>
</p>
