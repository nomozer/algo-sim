# Configuration Reference

> Single reference for environment variables, effective release defaults, and opt-in research flags. Template file for backend deployment lives at [`../../backend/.env.example`](../../backend/.env.example).

## 1. Effective Release Defaults (`Candidate 169`)

| Setting | Default Value | Authority / Owner | Notes |
|---|---|---|---|
| `HYBRID_ROUTE_MODE` | `"local-only-scoped"` | `backend/app/main.py` | 0 external cloud calls; cloud/legacy modes fail-closed HTTP `503 INVALID_HYBRID_ROUTE_MODE` |
| `CACHE_VERSION` | `"169"` | `backend/app/main.py`, `backend/cache_identity.lock.json` | Locked against semantic surface hashes |
| Model 1 (default SLM) | `qwen3-0.6b-axo-v9-q4_k_m` (`v9_dict`, profile `b2`) | `<local_slm_cache>/active_model.json`, `runtime_paths.py` | Text-only extraction (`TEXT_ONLY_LOCAL_MODEL1`) |
| `AXO_DYNAMIC_CONSTRUCTION_MODE` | `"experimental"` | `backend/app/ai/adapter4_route.py` | Goal-directed symbolic planning active |
| `DEFAULT_SEARCH_ENGINE` | `"optimized"` | `backend/app/simulation/construction/` | Multi-plan (`max_plans = 3`) |
| `DEFAULT_MODEL2_POLICY_PROFILE` | `"v5_shipped"` | `backend/app/simulation/construction/policy.py` | Selective learned guide (`AXO_VACL_MODE = "off"`) |

## 2. Deployment & Security Environment Variables

- **Environment & URL:** `ALGOSIM_ENV` (`development` | `production`), `ALGOSIM_PUBLIC_APP_URL` (HTTPS non-loopback mandatory in production), `CORS_ALLOW_ORIGINS`, `TRUST_PROXY_HEADERS`, `UVICORN_FORWARDED_ALLOW_IPS`.
- **Database:** `DATABASE_URL` (SQLite default in local dev; PostgreSQL mandatory when `ALGOSIM_ENV=production` — Alembic only).
- **Auth & Sessions:** `ALGOSIM_OTP_SECRET`, `COOKIE_SECURE`, `COOKIE_SAMESITE` (`lax`), `AUTH_RATE_LIMIT_*`, `EXPOSE_RUNTIME_DIAGNOSTICS` (`0` default — Admin/token required for `/api/diagnostics/runtime`).
- **Transactional Email:** `EMAIL_PROVIDER` (`resend`), `EMAIL_ENABLED` (`false`), `RESEND_API_KEY` (secret, server-only), `EMAIL_FROM`, token/OTP TTLs.
- **Branding:** `APP_BRAND_NAME` (`Axo`), `APP_BRAND_SLUG` (`axo`), `VITE_PUBLIC_SITE_URL` (`https://hoclieu.tech`).

## 3. Opt-In Research Flags (Disabled by Default)

- **Model 1 research (`Config B`):** `p11-r2-mixed-q5_k_m` (`capability_dual_v10_r2`, profile `p4`) — opt-in only via explicit environment/evaluation harness flags, never release default.
- **Model 2 comparator / VACL:** `Rel98` linear comparator (`rel98`), `ms_v1_scoped`, `AXO_VACL_MODE` (`"off"` in production/default; continual learning remains unestablished).

For container and PostgreSQL operational details, see [`../OPERATIONS.md`](../OPERATIONS.md) and [`../deployment/production.md`](../deployment/production.md).
