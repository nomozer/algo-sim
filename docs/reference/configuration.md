# Configuration, Runtime & Database Operations Reference

> Single source of truth for effective release defaults, environment variables, Docker/cache staleness debugging, PostgreSQL Alembic/backup/restore operations, email diagnostics, and domain/brand reconfiguration. Minimal deployment template lives at [`../../backend/.env.example`](../../backend/.env.example) and orchestration overrides at [`../../docker-compose.yml`](../../docker-compose.yml).

---

## 1. Effective Release Defaults (`Hybrid /4`)

| Setting | Default Value | Authority / Owner | Notes |
|---|---|---|---|
| `HYBRID_ROUTE_MODE` | `"local-only-scoped"` | `backend/app/main.py` | `0` external cloud calls; cloud/legacy modes fail-closed HTTP `503 INVALID_HYBRID_ROUTE_MODE` |
| `CACHE_VERSION` | Read dynamically from `backend/app/main.py` (`backend/cache_identity.lock.json`) | `backend/app/main.py` | Tracked sync-lock via `test_finalization_hygiene.py` & `evaluation/reproducibility.md` |
| Model 1 (default SLM) | `qwen3-0.6b-axo-v9-q4_k_m` (`v9_dict`, profile `b2`) | `<model1 root>/active_model.json`, `runtime_paths.py` | Text-only extraction (`TEXT_ONLY_LOCAL_MODEL1`) |
| `DYNAMIC_CONSTRUCTION_MODE` | `"experimental"` | `backend/app/simulation/construction/integration.py` | Goal-directed symbolic planning active |
| `CONSTRUCTION_SEARCH_ENGINE` | `"optimized"` | `backend/app/simulation/construction/` | Multi-plan (`max_plans = 3`) |
| `CONSTRUCTION_EXECUTION` | `"process"` | `backend/app/simulation/construction/worker_pool.py` | Worker process isolation |
| `MODEL2_ADVISOR_MODE` | `"trained_policy"` | `backend/app/simulation/construction/model2_advisor.py` | Uses `v5_shipped` artifact (serving champion protected from unverified VACL mutation) |
| `VACL_MODE` | `"isolated_test"` | `backend/app/simulation/construction/vacl/__init__.py` | Controlled isolated continual learning (`"off"` = zero-I/O kill-switch; unknown values fail closed to `"off"`). `docker-compose.prod.yml` sets `"off"` unless the server settings name another value |
| `MODEL2_POLICY_PATH` | `app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json` | `policy.py` | `MODEL2_POLICY_SHA256 = "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb"` |
| `MODEL2_POLICY_FIRST_PLAN_ONLY` | `"1"` | `policy.py` | Guided first-plan convergence |
| `MODEL2_POLICY_STALL_EXPANSIONS` | `"24"` | `policy.py` | Bounded advisor fallback threshold |
| `MODEL2_POLICY_SHARE_OPERATOR_RESULTS` | `"1"` | `policy.py` | Operator cache reuse across plans |
| `CONSTRUCTION_ROUTES` | `"off"` | `backend/app/simulation/construction/router.py` | Production default route policy |

Settings lost their `AXO_` prefix in v1.0.0 (`AXO_STORAGE_ROOT` is now `STORAGE_ROOT`, and so on). The backend still accepts an old name when the new one is unset, and logs which names to change. This bridge (`backend/app/__init__.py`) is removed in v1.1.0. Compose variables, scripts and tests read only the new names. Model names, artifact names, browser storage keys and signing domains keep `axo`, because changing them would break published artifacts, saved work or sign-ins.

---

## 2. Deployment, Security & Research Environment Variables

- **Environment & Fail-Closed Core:** `ALGOSIM_ENV` (`development` | `production`), `ENABLE_API_DOCS` (`0`), `EXPOSE_RUNTIME_DIAGNOSTICS` (`0`), `ALGOSIM_DIAGNOSTICS_TOKEN`, `ALGOSIM_PUBLIC_APP_URL` (HTTPS non-loopback mandatory in production), `CORS_ALLOW_ORIGINS`, `TRUST_PROXY_HEADERS`, `UVICORN_FORWARDED_ALLOW_IPS`.
- **Storage & Model 1 location:** `STORAGE_ROOT` (shared storage root; Model 1 is then read from `<root>/models/model1`), `LOCAL_SLM_CACHE_DIR` (direct Model 1 folder, wins over the root), `LOCAL_SLM_MODEL_PATH` (single GGUF file, used by the container image). With none set, the runtime looks in `~/.cache/algo-sim/model1`. A missing or mismatching model, or an `active_model.json` that selects no known model, answers HTTP `503` with a reason code; no cloud model is tried, and a server log line that starts with `Model 1 is not available:` names the file or setting to fix. The Model 1 folder can be a read-only mount once it holds the unpacked llama.cpp runtime for the server's platform. If only the archive is there, the first start unpacks it and needs write access; unpack a Linux runtime on Linux. Server logs go to `axo-model1-logs` in the system temp folder. Folder layout: [`../development/storage.md`](../development/storage.md).
- **Database & Pool (PostgreSQL 16 + Alembic):** `DATABASE_URL` (local dev SQLite default; PostgreSQL mandatory when `ALGOSIM_ENV=production`), `POSTGRES_DB_NAME` (`algosim` default in `docker-compose.prod.yml`; passed to both `db` and `backend` for safe restore switchover), `DB_POOL_RECYCLE` (`1800`), `DB_POOL_SIZE` (`10`), `DB_MAX_OVERFLOW` (`20`), `ALGOSIM_DISABLE_DOTENV` (`1` in isolated tests/CLI). Both `docker-compose.yml` and `docker-compose.prod.yml` standardize on Compose project `algosim`, default PostgreSQL user `algosim`, default database `algosim`, and `ALGOSIM_DIAGNOSTICS_TOKEN` pass-through.
- **Auth, Session, OTP & Quota:** `ALGOSIM_OTP_SECRET`, `COOKIE_SECURE`, `COOKIE_SAMESITE` (`lax`), `AUTH_RATE_LIMIT_MAX_ATTEMPTS` (`15`), `AUTH_RATE_LIMIT_WINDOW_SECONDS` (`60`), `EMAIL_VERIFICATION_TOKEN_TTL_MINUTES` (`1440`), `PASSWORD_RESET_TOKEN_TTL_MINUTES` (`15`), `OTP_MAX_ATTEMPTS`, `PERSONAL_LIBRARY_MAX_ITEMS`.
- **Transactional Email (Resend & Legacy SMTP):** `EMAIL_PROVIDER` (`resend`), `EMAIL_ENABLED` (`false`), `RESEND_API_KEY` (server secret only), `EMAIL_FROM`, `EMAIL_MAX_PER_RECIPIENT_PER_HOUR` (`5`), `EMAIL_MAX_PER_HOUR` (`100`), `EMAIL_MAX_PER_DAY` (`100`, 1-worker RAM lock), plus legacy `ALGOSIM_SMTP_*`.
- **Branding & Public Domain:** `APP_BRAND_NAME` (`Axo`), `APP_BRAND_SLUG` (`axo`), `VITE_PUBLIC_SITE_URL` (`https://hoclieu.tech` — regenerate OpenGraph image via `npm --prefix frontend run og:generate` when changing public domain; `og:check` enforces build parity).
- **Controlled VACL Runtime & Isolation:** `VACL_MODE` (`"isolated_test"` default; `"off"` zero-I/O instant kill-switch; invalid values fail closed to `"off"`), `VACL_STATE_DIR` (durable isolated curator/registry dir, default `backend/data/vacl_state`, mounted via named volume `vacl_state` in `docker-compose.yml`), `ALGOSIM_VACL_SECRET` (domain-separated HMAC receipt/actor-digest signing key; required in `production` when `ALGOSIM_OTP_SECRET` is unset; per-process CSPRNG fallback in dev/tests).
- **Opt-In Research Flags (Off by Default):** Model 1 `Config B` (`p11-r2-mixed-q5_k_m`, profile `p4`, `capability_dual_v10_r2`), Model 2 comparator `Rel98` / `unified_rel98_consolidated`, `HYBRID_REPLAY_CORPUS`, `SEMANTIC_TELEMETRY`.
- Set `PIPELINE_PROFILE=1` to collect local pipeline timings. Profiling is disabled by default. Its stage names and timing fields stay stable across the environment-key rename.

---

## 3. Operational Runbook (Backend, Cache & PostgreSQL)

- **Four layers of stale backend output:** (1) Uvicorn running without `--reload` (must restart daemon / `docker compose restart backend` or use `DEV_RELOAD=1` with `WATCHFILES_FORCE_POLLING=1` for dev only — disable polling before running pytest), (2) skill/model cache in memory, (3) DB `simulation_cache` keyed by normalized text + `CACHE_VERSION` (`scripts/cache_clear.py --cu` or bump `CACHE_VERSION`), (4) frontend `localStorage` saved history (open a fresh analysis).
- **Admin bootstrap & check:**
  - Local Windows SQLite: `backend\.venv\Scripts\python.exe backend\scripts\manage_admin.py --check` (`--apply --create-if-missing` to initialize).
  - Docker/VPS Postgres: `docker compose exec backend python scripts/manage_admin.py --check`.
- **Safe PostgreSQL Backup, Restore & Compose/Volume Migration (`pg_restore`):**
  Never pipe binary `pg_dump -Fc` through Windows PowerShell stdin. Always copy the `.dump` file into the container (`docker compose cp`), verify matching SHA-256 hashes inside and outside `db`, terminate active connections, drop/recreate clean `algosim` DB (since `pg_restore --clean` does not drop newer tables), run `pg_restore --no-owner --no-privileges --role=algosim --exit-on-error`, and remove the temp dump. On hosts with pre-standardization `algo-sim_pgdata` or `axo_pgdata` volumes, follow the safe logical dump/restore migration procedure in [`../deployment/production.md`](../deployment/production.md) §5 so Compose never silently initializes an empty `algosim_pgdata` volume.
- **Email smoke verification:** `python scripts/email_smoke_test.py --check` (uses atomic quota reservation `_reserve_volume_slot`; `SENDING_ACCESS_KEY_ONLY` exits `0` safely without requiring `Full access`).
