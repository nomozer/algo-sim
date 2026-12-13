# Production & Deployment Readiness

> Consolidates frontend deployment on Vercel (`https://hoclieu.tech`) and backend/PostgreSQL VPS readiness. Detailed low-level procedures remain referenced in [`../architecture/VERCEL_FRONTEND_DEPLOYMENT_RUNBOOK.md`](../architecture/VERCEL_FRONTEND_DEPLOYMENT_RUNBOOK.md) and [`../OPERATIONS.md`](../OPERATIONS.md).

## 1. Current Deployment Status

- **Frontend Production (`https://hoclieu.tech`):** `FRONTEND_PRODUCTION_VERIFIED = YES` (Vercel serves SPA static bundle with `build-provenance.json`, `must-revalidate` on `/index.html` and provenance, `immutable` on hashed chunks, SPA rewrites excluding `/api/*` and `/assets/*`, and full security headers).
- **Backend & PostgreSQL Production:** `BACKEND_DEPLOYMENT_PENDING = true`, `PRODUCTION_DEPLOYMENT_VERIFIED = NO`. No production backend VPS, managed PostgreSQL instance, TLS API subdomain (`api.hoclieu.tech`), or Nginx reverse proxy has been cut over yet.

## 2. Deployment Architecture Boundary

- **Frontend (`frontend/vercel.json`):** Vercel Root Directory = `frontend`, Build = `npm run build` (`tsc -b && vite build`), Output = `dist`. Never store backend secrets in `VITE_*` variables.
- **Backend (`backend/Dockerfile`):** Runs as non-root user `app` (`DEV_RELOAD=0`, `ALGOSIM_STARTUP_MODE=1`), single Uvicorn worker (`--host 0.0.0.0 --port 8000` bound to `127.0.0.1` behind Nginx), executing `migration_preflight.py --startup && alembic upgrade head`.
- **Linux Native SLM Requirement:** Windows bundles use `llama-server.exe`; Linux VPS production requires extracting the verified Ubuntu runtime (`llama-b12470-bin-ubuntu-x64.tar.gz`) directly inside the target Linux image so ELF `.so` symlinks are preserved cleanly.

## 3. Remaining Prerequisites Before Production Backend Cutover

1. Complete Owner Live Acceptance on `http://localhost:3000`.
2. Authorize pushing pending finalization/CI fixes to `main` and confirm green GitHub Actions CI run.
3. Run Docker Linux `4c/4G` Gate E on Candidate `169` once Docker daemon is started with Administrator privilege.
4. Provision target VPS (Ubuntu 22.04/24.04, Nginx TLS, PostgreSQL 16 backup/restore drill, DNS `api.hoclieu.tech`, CORS & HTTPS cookie smoke check).

For detailed Vercel troubleshooting & rollback steps, see [`../architecture/VERCEL_FRONTEND_DEPLOYMENT_RUNBOOK.md`](../architecture/VERCEL_FRONTEND_DEPLOYMENT_RUNBOOK.md). For PostgreSQL backup/restore and `manage_admin.py` commands, see [`../OPERATIONS.md`](../OPERATIONS.md).
