# Development Setup

> Single living guide for running AlgoSim locally on Windows or Linux. Full configuration, Docker/Alembic, and PostgreSQL restore procedures are documented in [`../reference/configuration.md`](../reference/configuration.md).

## 1. Prerequisites

- **Python:** 3.12 with virtual environment at `backend/.venv`.
- **Node.js:** 22 (same major version as CI) with npm dependencies in `frontend/node_modules`.
- **Local Model 1 (needed for live SLM extraction and SLM inference tests):** resolved from configuration only by `backend/app/runtime_paths.py::resolve_local_slm_cache_dir()`, in this order:
  1. `LOCAL_SLM_CACHE_DIR`: the Model 1 folder itself.
  2. `AXO_STORAGE_ROOT`: the storage root; Model 1 is `<storage_root>/models/model1`.
  3. `~/.cache/axo/model1`, where `backend/scripts/provision_local_slm.py` installs when neither is set.

  A missing or unverified model fails closed with `MODEL_RUNTIME_UNAVAILABLE` and names these variables. On Windows, set the root once per user with `setx AXO_STORAGE_ROOT "<storage_root>"` and reopen the terminal. Tests also find a `storage/` folder with a `storage-manifest.json` beside an ancestor of the checkout.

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
