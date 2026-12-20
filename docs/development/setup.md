# Development Setup

> Single living guide for running AlgoSim locally on Windows or Linux. Full configuration, Docker/Alembic, and PostgreSQL restore procedures are documented in [`../reference/configuration.md`](../reference/configuration.md).

## 1. Prerequisites

- **Python:** 3.12 with virtual environment at `backend/.venv`.
- **Node.js:** 22 (same major version as CI) with npm dependencies in `frontend/node_modules`.
- **Local Model 1 (optional for SLM inference tests / live SLM):** Resolves automatically via `backend/app/runtime_paths.py::resolve_local_slm_cache_dir()`:
  1. Explicit `LOCAL_SLM_CACHE_DIR` env var
  2. On Windows, the portable `%SystemDrive%\tmp\axo-slm` directory when it is a regular directory containing `models/` or `active_model.json`.
  3. `%LOCALAPPDATA%\axo-slm` (Windows) or `~/.cache/axo-slm` (Linux/macOS)

## 2. Backend Setup (`http://127.0.0.1:8000`)

Windows (PowerShell)

```powershell
Set-Location backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Linux and macOS

```bash
cd backend
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- Copy `backend/.env.example` only if customizing local env vars; never commit `.env`.
- `DATABASE_URL` defaults to SQLite for fast local dev/tests. Production requires PostgreSQL via Alembic migrations (`alembic upgrade head`).

## 3. Frontend Setup (`http://localhost:3000`)

```bash
cd frontend
npm ci
npm run dev   # strictPort: 3000, proxies /api -> http://localhost:8000
```

## 4. Docker Compose (Backend + PostgreSQL 16)

For isolated container development or PostgreSQL migration checks:

```bash
backend/.venv/Scripts/python.exe backend/scripts/dev_backend.py check
backend/.venv/Scripts/python.exe backend/scripts/dev_backend.py up
```

See [`../deployment/production.md`](../deployment/production.md) and [`../reference/configuration.md`](../reference/configuration.md) for container lifecycle, `DEV_RELOAD=1`, and PostgreSQL recovery rules.
