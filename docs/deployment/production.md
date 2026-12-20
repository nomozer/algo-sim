# Production & Deployment Readiness

> Consolidates frontend deployment on Vercel (`https://hoclieu.tech`) and backend/PostgreSQL VPS readiness. Architecture boundaries live in [`../architecture/overview.md`](../architecture/overview.md); environment and PostgreSQL backup/restore procedures live in [`../reference/configuration.md`](../reference/configuration.md).

## 1. Current Deployment Status

The release status and backend cutover blocker are tracked in [Current state](../CURRENT_STATE.md). The Vercel frontend, local qualification and production backend have separate evidence in [Evaluation results](../evaluation/results.md).

## 2. Deployment Architecture Boundary

- **Frontend (`frontend/vercel.json`):** Vercel Root Directory = `frontend`, Build = `npm run build` (`tsc -b && vite build`), Output = `dist`. Never store backend secrets in `VITE_*` variables.
- **Backend (`backend/Dockerfile`):** Runs one non-root Uvicorn worker with `DEV_RELOAD=0` and `ALGOSIM_STARTUP_MODE=1`. It runs `migration_preflight.py --startup` and `alembic upgrade head` before listening on port 8000. The VPS must bind the host port to loopback for Nginx. The checked-in Compose file uses development credentials, an application source bind mount and a public host port.
- **Linux Native SLM Requirement:** Windows bundles use `llama-server.exe`; Linux VPS production requires extracting the verified Ubuntu runtime (`llama-b12470-bin-ubuntu-x64.tar.gz`) directly inside the target Linux image so ELF `.so` symlinks are preserved cleanly.

## 3. Remaining Prerequisites Before Production Backend Cutover

1. Complete Owner acceptance for the release subject identified in [Current state](../CURRENT_STATE.md).
2. Authorize pushing pending finalization/CI fixes to `main` and confirm green GitHub Actions CI run.
3. Run Docker Linux `4c/4G` Gate E once Docker Desktop Linux engine (`dockerDesktopLinuxEngine`) is started cleanly by host Owner.
4. Provision the VPS, managed PostgreSQL 16 and DNS for `api.hoclieu.tech`. Stage the backend image by recorded Git SHA and image digest. The [Model 1 Dockerfile](../../backend/Dockerfile.model1) checks the Linux runtime archive and takes the model from a read-only mount.
5. Stage `ALGOSIM_ENV=production`, the managed `DATABASE_URL`, the HTTPS public app URL, the trusted proxy addresses and the release model flags using the backend's secret store. Keep the backend diagnostics and API docs disabled. Confirm the memory and CPU limits, restricted logs, rotation, and health checks on the staged service. [Configuration reference](../reference/configuration.md)
6. Route browser `/api/*` requests through the production frontend origin. The Vite proxy supplies that path locally. The Vercel configuration currently excludes `/api/*` from the SPA rewrite and has no upstream mapping. Verify an approved upstream mapping in staging with `/api/health`, session cookies, a role-gated request and a local Model 1 analysis.

## 4. Staging Checks and Rollback

- Run `nginx -t` against the staged configuration. The TLS proxy must preserve the `/api/` path and forward the original scheme. Verify health from the reverse proxy and the frontend origin. The backend health payload should show `dbConnected=true`, `db=postgresql`, `localSlmReady=true` and `routeMode=local-only-scoped`.
- Take a PostgreSQL backup and rehearse restoration to a separate database before applying migrations. Record the migration head, image digest and previous frontend deployment ID. Verify `alembic current` after startup and run a saved-scene reopen and share flow. [Backup and restore procedure](../reference/configuration.md)
- If post-cutover checks fail, pause writes and route traffic to the previous verified deployment if its schema is compatible. For an incompatible migration, restore the verified backup to a separate database and confirm the previous backend against it before redirecting traffic. Confirm the restored deployment's health and session flow before reopening writes.
