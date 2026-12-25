# Initial Project Audit - CareBridge AI

## Environment Information

- **Operating system**: Windows 10/11 (Git Bash)
- **Current working directory (at audit)**: D:/CareBridge AI (empty folder)
- **New project path**: D:/carebridge-ai
- **Node.js version**: v26.10.0
- **npm version**: 10.9.10
- **Python versions available**: 3.14.6 and 3.11.9 (via py.exe)
- **Python selected**: 3.11.9 (for ecosystem compatibility; 3.14 is too new for some packages)
- **Git version**: 2.55.0.windows.3
- **Docker**: Not installed / not available
- **Disk space**: D: drive 245G total, ~233G available

## Available Tools

- Git, Node.js, npm, Python (py.exe manager), pip, ruff, pytest, vite, eslint, prettier
- No Docker, no cloud CLI, no database server installed

## Existing Project Reference Findings

The previous CareBridge AI repository (https://github.com/Rajpatel7878/CareBridge-AI.git) was cloned to a temporary location for inspection. Findings:

- The repository contains only a LICENSE file (MIT, Copyright 2026 Raj Patel).
- No frontend, backend, or infrastructure code exists in the previous repository.
- No existing Nginx configuration, authentication approach, or project documentation.
- No old environment files, credentials, or patient data were found.
- No secrets were discovered; nothing was copied from the old repository.
- The old repository and the empty "CareBridge AI" folder remain untouched.

## Decisions for the New Project

1. Create a fresh, clean project directory named `carebridge-ai` (lowercase, hyphenated) at D:/carebridge-ai.
2. Initialize a fresh Git repository on branch `main`.
3. Use React + Vite + TypeScript + Tailwind CSS for the frontend.
4. Use FastAPI + Uvicorn + Python 3.11 for the backend.
5. Keep frontend and backend independently manageable.
6. Preserve the Nginx + FastAPI same-origin architecture as the future default (not implemented in Phase 1).
7. Use ESLint + Prettier (frontend) and Ruff (backend) for lint/format checks.
8. Use Vitest + React Testing Library (frontend) and Pytest + httpx (backend) for tests.
9. Use environment variables with safe development defaults; placeholders only in `.env.example`.
10. Do not implement authentication, database, Gemini, OCR, or healthcare workflows in Phase 1.

## Known Environment Limitations

- Docker is not available; production Docker Compose and Nginx deployment are deferred.
- Python 3.14.6 is installed but 3.11.9 is selected for compatibility with the Python ecosystem.
- Node.js v26.10.0 is very new; TypeScript was downgraded from 7.1.2 (scaffolded) to ~5.7.0 for compatibility with typescript-eslint.
- No database server is installed; PostgreSQL integration is deferred to a later phase.
- No real patient data is used; no credentials are stored.