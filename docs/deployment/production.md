# Production & Deployment Readiness

> How to deploy AlgoSim (**Axo**) on one Linux server (4 vCPU / 4 GB RAM) behind Nginx, with the frontend on Vercel (`https://hoclieu.tech`). Architecture boundaries live in [`../architecture/overview.md`](../architecture/overview.md); every environment variable is described in [`../reference/configuration.md`](../reference/configuration.md).

## 1. Status & External Blockers

Nothing in this file says the production backend is running. Release status lives in [Current state](../CURRENT_STATE.md); measured test results live in [Evaluation results](../evaluation/results.md). The production backend counts as verified only after every check in section 7 passes on the real server.

- **Standardized technical identifiers:** product brand `Axo` (UI/logo/copy) · project `AlgoSim` · Compose project / default PostgreSQL user / default PostgreSQL database `algosim` · images `algosim-backend:<sha>` (and package `algosim-frontend`) · public domain `hoclieu.tech` / backend `api.hoclieu.tech` · functional service names `db`, `backend`. Historical model, candidate, schema, and research identifiers (`Qwen3-0.6B-AxoV9-Q4_K_M.gguf`, `axo-construction-policy-v5.json`, Alembic revisions, `algosim_session`) stay unchanged for artifact and data compatibility.
- **External blockers before first production deployment:** (1) Owner acceptance and approval to merge, push, and tag `v1.0.0` (plus optional GitHub repo slug rename `algo-sim` → `algosim`), (2) provisioned Linux server (4 vCPU / 4 GB RAM minimum), (3) DNS records for `api.hoclieu.tech` (and optional Resend SPF/DKIM/DMARC sender domain), (4) TLS certificate for `api.hoclieu.tech`, (5) off-server backup storage target, (6) production credentials/secrets generated on the server, and (7) live staging/production verification of section 7 (including real visitor IP preservation behind Vercel).

## 2. Architecture & Security Boundaries

| Part | File | Notes |
|---|---|---|
| Frontend | [`frontend/vercel.json`](../../frontend/vercel.json) | Vercel root directory `frontend`, build `npm run build`, output `dist`, public domain `https://hoclieu.tech`. Emits `/build-provenance.json` (`must-revalidate`). Never put a backend secret in a `VITE_*` variable. |
| Backend and PostgreSQL 16 | [`docker-compose.prod.yml`](../../docker-compose.prod.yml) | Compose project `algosim` (`algosim_pgdata`, `algosim_vacl_state`). Used on its own, never merged with `docker-compose.yml` (development only). |
| Backend image | [`backend/Dockerfile`](../../backend/Dockerfile), then [`backend/Dockerfile.model1`](../../backend/Dockerfile.model1) | Pinned base digest (`python:3.12-slim@sha256:...`), non-root `app` user, pinned `constraints.txt`. Layer 2 adds the SHA-256-verified Linux `llama.cpp` runtime under `/opt/algosim/model1`. The 397 MB GGUF model is mounted read-only, never baked into the image. |
| Reverse proxy & TLS | [`nginx.conf`](nginx.conf) | Runs on host (`/etc/nginx/conf.d/algosim.conf`). Redirects HTTP → HTTPS (TLS 1.2/1.3, HSTS), publishes only `/api/` (`/` returns `404`), proxies to `127.0.0.1:8000` with `client_max_body_size 36m`, `proxy_read_timeout 180s`, and JSON gzip. |

Hardening and resource invariants enforced by `docker-compose.prod.yml` and tested in `backend/tests/test_deployment_security.py`:

- **Single worker & isolation:** backend runs as non-root `app` on `read_only: true`, `cap_drop: ["ALL"]`, `no-new-privileges:true`, `/tmp` tmpfs `256m`, `stop_grace_period: 30s`, and **one** Uvicorn worker (step editing and VACL keep locks in memory; multi-worker topologies fail closed HTTP `503 UNSUPPORTED_MULTI_WORKER_TOPOLOGY`).
- **Network exposure:** PostgreSQL has no published port. Backend binds loopback only (`127.0.0.1:8000`). Only the fixed Docker bridge gateway (`172.30.87.1`) is trusted in `UVICORN_FORWARDED_ALLOW_IPS` (`TRUST_PROXY_HEADERS=1`).
- **Resource limits & logging:** `backend` `3.5` CPU / `3g` RAM, `db` `0.5` CPU / `512m` RAM (fits inside 4 vCPU / 4 GB). Both containers use bounded Docker `json-file` rotation (`max-size: 10m`, `max-file: 5`, max 50 MB each); Model 1 logs stay in `/tmp/axo-model1-logs` inside the 256 MB tmpfs; host Nginx logs rotate via system `logrotate`. No secrets, raw tracebacks, or `.env` values may be logged.
- **VACL default:** `VACL_MODE` defaults to `off` in `docker-compose.prod.yml` (zero-I/O kill-switch; unknown values fail closed to `off`) even though local dev code defaults to `isolated_test`. Production never stores teacher learning feedback unless the Owner explicitly sets `VACL_MODE=isolated_test`.

## 3. First Installation

A clean layout is `/srv/algosim/app` for the checkout, `/srv/algosim/model1` for the GGUF model, `/srv/algosim/build` for the `llama.cpp` archive, and `/srv/algosim/algosim.env` for server secrets and settings.

1. Copy `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (397 MB) from `<storage_root>/models/model1/models/qwen3-0.6b-axo-v9-q4_k_m/` into `/srv/algosim/model1`, and `llama-b12470-bin-ubuntu-x64.tar.gz` from `<storage_root>/models/model1/archives/` into `/srv/algosim/build`. Nothing else from `<storage_root>` belongs on the server. The build verifies the archive SHA-256, and the backend verifies model size and SHA-256 before the first answer.
2. Build an immutable commit-tagged image (never `latest`):

   ```bash
   cd /srv/algosim/app && SHA=$(git rev-parse --short HEAD)
   docker build -t algosim-backend:base-$SHA \
     --build-arg GIT_SHA=$(git rev-parse HEAD) \
     --build-arg BUILD_TIME=$(date -u +%FT%TZ) backend
   docker build -f backend/Dockerfile.model1 --build-arg BASE_IMAGE=algosim-backend:base-$SHA \
     --build-context llama=/srv/algosim/build -t algosim-backend:$SHA backend
   ```

   Record the resulting image digest (`docker image inspect --format '{{.Id}}' algosim-backend:$SHA`).

3. Create `/srv/algosim/algosim.env` and restrict permissions (`chmod 600 /srv/algosim/algosim.env`). Missing required keys fail closed at `docker compose` startup; legacy `AXO_*` names are accepted only by the backend compatibility bridge until `v1.1.0` and must not be used in new server configs.

   | Name | Value |
   |---|---|
   | `BACKEND_IMAGE` | `algosim-backend:<sha>` (or pinned `@sha256:...` digest) |
   | `MODEL1_DIR` | `/srv/algosim/model1` |
   | `POSTGRES_PASSWORD`, `ALGOSIM_OTP_SECRET`, `ALGOSIM_VACL_SECRET` | three independent values from `openssl rand -hex 32` |
   | `ALGOSIM_PUBLIC_APP_URL` | `https://hoclieu.tech` (mandatory non-loopback HTTPS origin in production) |
   | `POSTGRES_DB_NAME` | optional; `algosim` by default, overridden only after a restore switchover (section 5) |
   | `ALGOSIM_DIAGNOSTICS_TOKEN` | optional (`>= 16` chars) if monitoring probes `/api/diagnostics/runtime` without an Admin session |
   | `EMAIL_ENABLED`, `EMAIL_FROM`, `RESEND_API_KEY` | optional; without them, mail-dependent features report unavailable cleanly |
   | `VACL_MODE` | optional; `off` by default (zero VACL I/O). Set `isolated_test` only with Owner approval; never auto-promotes serving champion `v5_shipped` |

   Keep `ALGOSIM_VACL_SECRET` stable once enabled: rotating it withdraws stored teacher feedback whose sender digest can no longer be matched ([data contracts](../reference/data-contracts.md)).

4. Start the stack and create the administrator account:

   ```bash
   docker compose -f docker-compose.prod.yml --env-file /srv/algosim/algosim.env up -d
   docker compose -f docker-compose.prod.yml --env-file /srv/algosim/algosim.env exec backend \
     python scripts/manage_admin.py --apply --create-if-missing --email <address>
   ```

   The container entrypoint runs `python alembic/migration_preflight.py --startup && alembic upgrade head` before Uvicorn binds port `8000` (blocking destructive DDL, downgrades, unstamped populated DBs, or schema drift with exit `23`). Run `manage_admin.py --check` afterward to verify without modifying data.

5. Configure DNS (`api.hoclieu.tech` A/AAAA → server IP), provision TLS certificates (e.g. Certbot for `api.hoclieu.tech`), install [`nginx.conf`](nginx.conf) at `/etc/nginx/conf.d/algosim.conf`, run `nginx -t`, and reload Nginx.

## 4. Frontend Connectivity & Vercel Auto-Deploy Safeguards

- **Auto-deploy & empirical GitHub/Vercel verification finding:** Empirical inspection confirms `nomozer/algo-sim` is currently public (`private: false`, `license: null`), `origin/main` is unprotected (`protected: false`) at `4ad07ee63`, and `https://hoclieu.tech/build-provenance.json` currently serves `4ad07ee63` (`cache_version = "169"`, while `https://hoclieu.tech/api/health` returns `404` because `frontend/vercel.json` defines no `/api/*` rewrite yet). `frontend/vercel.json` defines no `git.deploymentEnabled` block and no `ignoreCommand`, and `.github/workflows/ci.yml` runs CI checks only (no GitHub Actions deploy job). Because `https://hoclieu.tech` is connected via Vercel's native GitHub integration (`VERCEL_ENV` / `VERCEL_GIT_COMMIT_SHA` in `frontend/vite.config.ts`), **pushing to `origin/main` triggers an automatic Vercel Production deployment to `https://hoclieu.tech`** unless disabled in Vercel Project Settings.
- **Mandatory safeguards against unapproved production deploys:**
  1. Never merge or push to `origin/main` without explicit Owner approval. Enable GitHub Branch Protection on `main` (require PR review + passing `CI` workflow; block direct pushes and force-pushes).
  2. Test frontend changes on a non-`main` branch (Vercel Preview deployment) or configure Vercel **Ignored Build Step** / `"git": { "deploymentEnabled": { "main": false } }` (with Owner approval) and promote deliberately via Vercel Dashboard / `vercel --prod`.
  3. After any authorized Vercel deploy, verify `https://hoclieu.tech/build-provenance.json` (`git_sha`, `branch`, `cache_version`, `test_hooks: false`).
  4. **Instant frontend rollback:** use Vercel Dashboard → Deployments → **Instant Rollback** to the prior verified deployment, then re-check `/build-provenance.json`.
- **Connecting `/api/*` to the backend:** the browser sends `/api/*` to the frontend origin (`https://hoclieu.tech`), and `frontend/vercel.json` currently has no `/api/*` upstream rewrite. Before opening production, add a staging rewrite `/api/:path*` → `https://api.hoclieu.tech/api/:path*` and test sign-in, `Secure; HttpOnly; SameSite=Lax` cookies, role-gated requests, and one analysis. Inspect the client IP logged by the backend in staging: if Vercel's egress IP masks visitors, per-IP rate limits (240 sign-ins, 240 share opens, 40 registrations, 20 password recoveries/min) would aggregate across all users — resolve by routing `/api/` directly to Nginx on the domain or forwarding the verified visitor IP header from the edge host only.

## 5. Backup, Restore & Safe Compose / Volume Migration

Take both backups before every update and store encrypted copies off the server. Verify SHA-256 hashes of every dump file.

```bash
C="docker compose -f docker-compose.prod.yml --env-file /srv/algosim/algosim.env"
STAMP=$(date +%F-%H%M%S)
# Database (consistent online custom-format dump; single quotes expand $POSTGRES_DB_NAME inside `db`;
# on Windows never pipe binary dumps through PowerShell stdin)
$C exec -T db sh -c 'pg_dump -U algosim -d "$POSTGRES_DB_NAME" -Fc' > "algosim-${STAMP}.dump"
sha256sum "algosim-${STAMP}.dump" > "algosim-${STAMP}.dump.sha256"

# VACL state (only needed if VACL_MODE != off; stop backend first because SQLite files are open)
$C stop backend
docker run --rm -v algosim_vacl_state:/s:ro alpine tar -C /s -cf - . > "vacl-${STAMP}.tar"
$C start backend
```

Rehearse restore into a separate database and verify schema head, row counts, and role privileges before relying on a backup:

```bash
$C exec -T db createdb -U algosim -O algosim algosim_restore
$C cp "algosim-${STAMP}.dump" db:/tmp/restore.dump
$C exec -T db pg_restore -U algosim -d algosim_restore --no-owner --no-privileges --role=algosim --exit-on-error /tmp/restore.dump
$C exec -T db rm -f /tmp/restore.dump
$C exec -T db psql -U algosim -d algosim_restore -c "SELECT version_num FROM alembic_version;"
$C exec -T db psql -U algosim -d algosim_restore -c "SELECT tablename, tableowner FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;"
```

### Safe Migration When Changing Compose Project, Volume, User, or Database Name

Docker Compose names volumes `<project>_pgdata` and `<project>_vacl_state`, and PostgreSQL applies `POSTGRES_USER` / `POSTGRES_DB` only during initial `initdb` on an empty directory. Therefore:
- Changing `name:` (`algo-sim` → `algosim` or `axo` → `algosim`) without migrating causes Docker Compose to **silently create a brand-new empty `algosim_pgdata` volume** while user data remains orphaned in the old volume.
- Mounting an old `axo_pgdata` volume under `POSTGRES_USER=algosim` fails closed on auth/healthcheck because role `algosim` does not exist inside the old PGDATA.

On any host with an existing pre-standardization volume (`docker volume ls` shows `algo-sim_pgdata` or `axo_pgdata`), follow this exact sequence (NEVER run `docker compose down -v`):

1. Inspect `docker volume ls` and record row counts + `alembic_version` from the running old stack.
2. Take a verified `pg_dump -Fc` using the old stack's `POSTGRES_USER` and `POSTGRES_DB` (either legacy `axo` or `algosim`) and record its SHA-256; stop the old `backend` and tar the old `vacl_state` volume.
3. Stop the old stack cleanly (`docker compose -p <old_project> stop`, keeping old volumes intact as rollback safety).
4. Start only `db` on the new `algosim` compose stack (`$C up -d db`), which initializes clean PostgreSQL 16 owned by `algosim` in `algosim_pgdata`.
5. Copy the dump into `db`, verify SHA-256, restore with `pg_restore --no-owner --no-privileges --role=algosim --exit-on-error -U algosim -d algosim`, and verify exact table row counts, `alembic_version`, `tableowner = 'algosim'`, and sequence values.
6. Restore `vacl_state` into `algosim_vacl_state` (if used), start `backend` (`$C up -d backend`), and verify section 7 checks before ever retiring old volumes.

### Rollback After an Incompatible Migration

Stop `backend`, restore the matching pre-upgrade dump into `algosim_restore` as above, and restore the matching `vacl_state` tarball (if `VACL_MODE != off`):

```bash
$C stop backend
docker run --rm -i -v algosim_vacl_state:/s alpine sh -c 'find /s -mindepth 1 -delete && tar -C /s -xpf -' < "vacl-${STAMP}.tar"
```

Set `POSTGRES_DB_NAME=algosim_restore` and the prior `BACKEND_IMAGE` in `/srv/algosim/algosim.env`, run `$C up -d`, and verify health and data before reopening writes. Never run an older backend image against a newer Alembic schema (and note PostgreSQL transactionally refuses narrowing `simulation_cache.policy_version` when populated with wide `> 16`-char keys — production rollback always restores the pre-upgrade dump rather than downgrading a live populated DB). Subsequent backups use `${POSTGRES_DB_NAME}` (`algosim_restore`) automatically.

*Verified in Docker Linux `4c/4G` Gate E (`algosim-backend:28ef96dfa`, `postgres:16-alpine` `16.16`):* real `pg_dump -Fc` / `pg_restore` (`25/25` tables `100%` SHA-256 parity + sequence continuity), `POSTGRES_DB_NAME=algosim_restore` switchover, startup/guarded downgrade blocks, and `axo → algosim` fail-closed unmigrated-volume detection plus migrated parity all passed ([Evaluation results](../evaluation/results.md)).

## 6. Update & Image Rollback

1. Take both backups (section 5). Record current `BACKEND_IMAGE`, image digest, and `$C exec -T backend alembic current`.
2. Build the new commit-tagged `algosim-backend:<new-sha>` image, update `BACKEND_IMAGE` in `/srv/algosim/algosim.env`, and run `$C up -d`. Active sessions survive restart; the first Model 1 request after restart warms the local runtime.
3. If any check in section 7 fails and the Alembic head did **not** change, revert `BACKEND_IMAGE` to the prior tag/digest and run `$C up -d`. If the Alembic head changed, execute the full schema + state rollback in section 5.

## 7. Production Verification Checks & Overload Behavior

- **Health & readiness:** `curl -s https://api.hoclieu.tech/api/health` returns HTTP `200` with `ok: true`, `dbConnected: true`, `db: "postgresql"`, `routeMode: "local-only-scoped"`, `localSlmReady: true`, `aiAvailable: true`, `maintenanceMode: false`. Container `HEALTHCHECK` (`backend/Dockerfile`) reports `healthy`. When PostgreSQL is unreachable, `/api/health` fails closed HTTP `503` without stack traces.
- **Diagnostics gate:** unauthenticated `GET https://api.hoclieu.tech/api/diagnostics/runtime` returns HTTP `403`; Admin session or valid `X-AlgoSim-Diagnostics-Token` returns `200` with matching `git_sha` and `cache_version`.
- **TLS & network boundary:** plain HTTP `301` redirects to HTTPS; paths outside `/api/` return `404`; ports `5432` and `8000` are unreachable externally.
- **Core workflows & RBAC:** sign in as student and teacher (student cannot edit steps; teacher can); solve one parser-only problem and one Model 1 problem ([Evaluation results](../evaluation/results.md)); save, reopen, share (`/s/<id>` read-only, no answer leak), restart `backend`, and reopen saved history.
- **Resource headroom:** `docker stats` stays within `3 GiB` for `backend` and `512 MiB` for `db`.
- **Model 1 degradation & overload protection:** if Model 1 fails to start, requests needing it return HTTP `503` (never cloud fallback) while parser-only problems continue succeeding, and `docker compose logs backend` logs `Model 1 is not available: <cause>`. Under burst load on 4 CPUs (~4.6–5.5 s per Model 1 problem), 6–8 concurrent Model 1 requests fit inside the 45 s budget; excess requests that cannot finish in time are refused immediately with HTTP `503 LOCAL_SLM_BUSY` (consuming no learner quota, leaving queued requests undisturbed), while HTTP `504 LOCAL_SLM_TIMEOUT` is reserved for a single stalled inference. Scaling concurrent Model 1 capacity requires more CPU, not a longer timeout. Parser-only problems bypass the Model 1 queue.
