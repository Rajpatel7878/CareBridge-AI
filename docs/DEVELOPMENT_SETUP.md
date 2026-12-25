# Development Setup - CareBridge AI

## Overview

This document describes how to set up the CareBridge AI development environment on Windows. The frontend and backend are independently manageable.

## Prerequisites

- **Node.js**: v22.x (or compatible v18+). Current: v26.10.0
- **npm**: v10.9.10
- **Python**: 3.11.9 (via `py -3.11`) - chosen over 3.14 for compatibility with the Python ecosystem
- **Git**: 2.55.0.windows.3
- **Docker**: Not available in this environment (optional, not used in Phase 1)

## Environment Audit

- Operating system: Windows 10/11 (Git Bash)
- Current working directory: D:/CareBridge AI (old, empty) → new project at D:/carebridge-ai
- Node.js version: v26.10.0
- npm version: 10.9.10
- Python version: 3.14.6 and 3.11.9 available via py.exe; 3.11.9 selected
- Git version: 2.55.0.windows.3
- Docker: Not installed
- Disk space: D: drive 245G total, ~233G available

## Frontend Setup

### Install Dependencies

```bash
cd frontend
npm install
```

### Run Development Server

```bash
cd frontend
npm run dev
```

- Frontend runs on http://localhost:5173
- Hot Module Replacement (HMR) enabled via Vite

### Run Tests

```bash
cd frontend
npm run test
```

### Run Lint

```bash
cd frontend
npm run lint
```

### Run TypeScript Check

```bash
cd frontend
npm run build
```

### Run Production Build

```bash
cd frontend
npm run build
```

### Format Code

```bash
cd frontend
npm run format:write
```

## Backend Setup

### Create Virtual Environment

```bash
cd backend
py -3.11 -m venv .venv
```

### Activate Environment (Windows)

```bash
cd backend
.venv\Scripts\activate
```

### Install Requirements

```bash
cd backend
.venv\Scripts\pip install -r requirements.txt
```

### Start Uvicorn

```bash
cd backend
.venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

- Backend API runs on http://localhost:8000
- OpenAPI docs at http://localhost:8000/docs

### Run Tests

```bash
cd backend
.venv\Scripts\python -m pytest
```

### Run Lint

```bash
cd backend
.venv\Scripts\ruff check .
```

### Run Format

```bash
cd backend
.venv\Scripts\ruff format .
```

## Suggested Development Ports

- Frontend: 5173
- Backend: 8000

## Environment Configuration

1. Copy `.env.example` to `.env`:

   ```bash
   copy .env.example .env
   ```

2. Edit `.env` with local values. All values are placeholders for development.

## Notes

- The frontend and backend are independently manageable.
- The backend must be started from the `backend/` directory so the `app` package is importable.
- No database is configured in Phase 1. PostgreSQL will be added in a later phase.