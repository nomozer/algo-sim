# Release Integration & Functional Completion Report — `simulation-sharing-export`

- **Campaign:** `simulation-sharing-export` (Stages **A–AM** + **Release Integration & Functional Completion**)
- **Date:** `2026-12-02`
- **Repository Baseline Before Commits:** `2864d1fb58693e8dac55649ab5af25cd405be6ff` -> **Pushed Integration Commits:** `39d8c9cbc` (Backend) -> `7693f3958` (Frontend) -> `ed125dde2` (Docs/Reports; full SHA `ed125dde20a51b6d2be389b912fc784a258169e4`), plus live Vercel verification receipt commit recorded on `main`
- **Runtime Identity Preserved:** `CACHE_VERSION = "166"` (`lock_cache_identity.py --verify` **PASS**; `freeze_evaluation_candidate.py --verify-historical` **PASS** at `fa4a8f6dc` / `161` files)
- **Alembic Target Head (Working Tree & Isolated PG16):** `a4d7e2b9c5f1` (`c7e3a1f9d2b4 -> e1b4c9d7a2f8 -> f2c9a4e8b1d3 -> a4d7e2b9c5f1`)
- **Live `algo-sim-db-1` State:** **`c7e3a1f9d2b4` (UNTOUCHED SCHEMA, RESTORED TO STOPPED — `P24` BLOCKED PENDING OWNER AUTHORIZATION ON `DP-1`, `DP-3`, `DP-4`, `DP-5`)**

---

## A. Repository Integration

1. **Pre-Integration Git Index Cleanup (`RE-RUN PASS`):**
   - `git fetch origin` confirmed `HEAD == origin/main == 2864d1fb5` (`0` ahead, `0` behind).
   - Cleared 4 stale `UU` index entries (`backend/tests/test_database_safety_closure.py`, `backend/tests/test_postgres_axo_history_migration.py`, `docs/CODE_INDEX.md`, `frontend/src/components/AdminWorkspaceView.tsx`) using mixed `git reset` without touching working tree edits (`CONFLICT_MARKER_HITS=0` across all modified/untracked campaign files).
2. **Allowlisted Clean Commits on `main` (Verified Before & After Staging):**
   - Strict explicit `git add <file>` allowlists used (zero `git add .`/`-A`).
   - Integration commits pushed cleanly (FF `2864d1fb5..ed125dde2`):
     - Backend (`26` files): `39d8c9cbc` (`feat(sharing,library,auth): complete backend sharing, personal library, and auth hardening`)
     - Frontend (`50` files): `7693f3958` (`feat(workspace,library,auth): complete frontend workspace, personal library, sharing, and auth flows`)
     - Docs/Reports (`26` files): `ed125dde2` (`docs(release): publish release integration and functional completion report`, `ed125dde20a51b6d2be389b912fc784a258169e4`)
   - Protected out-of-scope paths preserved untouched:
     - `docs/evaluation/geometry/runs/admin-ui-polish/**`
     - `docs/evaluation/geometry/runs/post-merge-cleanup-closure/**`
     - `backend/.tmp/**`, `.superpowers/**`
     - `docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json`, `backend/cache_identity.lock.json`
     - Protected core geometry/AI directories (`backend/app/simulation/{geometry,geometry_functions,semantic_program,construction}/`, `backend/app/ai/`)
   - Commit SHAs and post-push Vercel verification receipt are recorded in `run.json` and appended upon `git push origin main` completion in Phase 6.
3. **4 Protected Core Geometry Worktrees Preserved Untouched:**
   - `.superpowers/worktrees/geometry-model2-development` -> `981aa629a` (`feat/geometry-model2-development`)
   - `.superpowers/worktrees/local-first-geometry-understanding` -> `38c6efbdb` (`feat/local-first-geometry-understanding`)
   - `.superpowers/worktrees/model1-development-optimization` -> `105e70e3b` (`feat/model1-development-optimization`)
   - `.superpowers/worktrees/model1-text-capability-performance` -> `c05c1c886` (`feat/model1-text-capability-performance`)
4. **Repository Safety & Structural Gates (`RE-RUN PASS`):**
   - `check_publication_safety.py`: `FINDINGS_COUNT: 0` pre-commit scan; `--range origin/main..HEAD` gate verified (`violations=0`).
   - `audit_docs_information_architecture.py --json`: `PASS` (`valid=true` across all 11 documentation domains & `DOCS_LAYOUT`).
   - `lock_cache_identity.py --verify`: `PASS` (`CACHE_VERSION 166`).
   - `freeze_evaluation_candidate.py --verify-historical --json`: `PASS` (`fa4a8f6dc`, `161` files).

---

## B. Policy & Database (`DP-1..DP-5`, Native `pg_dump -Fc` / `pg_restore`, Migration Readiness)

### 1. Owner Principles Reconciliation (`DP-1`..`DP-5`)
- **DP-2 — DECIDED BY OWNER (Principles 1, 2, 3, 4, 9):**
  - Deleting an entry from personal History (`DELETE /api/history/{entry_id}`) only hides/removes the item from the user's visible History list (`history_hidden_at` in `learning_history_entries` when referenced by `SavedSimulation` or active `SharedSimulation`) and closes any open tab.
  - Saved Library items and active `/s/:shareId` links remain intact.
  - **Gap closed in this pass (`P1-1 DP-2`):** Reopening a saved `personal_history` item from Library `Đã lưu` whose History entry was previously deleted now checks `historyStore.list().some(...)` and calls `loadEnvelope(..., { skipHistoryRecord: !inVisibleHistory })`, preventing silent local/server History resurrection (`RE-RUN PASS` in Vitest & live AD1 Playwright).
- **DP-1 (`PENDING_OWNER_DECISION`):** Tombstoned `availability="revoked"` + at-rest scrub + quota slot retention until `"Bỏ lưu"` vs automatic deletion on revoke.
- **DP-3 (`PENDING_OWNER_DECISION`):** 30-item History LRU exemption for referenced `personal_history` rows vs snapshot duplication in `saved_simulations`.
- **DP-4 (`PENDING_OWNER_DECISION`):** `PERSONAL_LIBRARY_MAX_ITEMS = 100` (`409 LIBRARY_LIMIT_REACHED`, revoked tombstones counted until `"Bỏ lưu"`).
- **DP-5 (`PENDING_OWNER_DECISION`):** Live `algo-sim-db-1` cutover schedule (`P24` window).

### 2. Native `pg_dump -Fc` / `pg_restore` & Isolated Migration/Rollback Drill (`RE-RUN PASS`)
Because `DP-1`, `DP-3`, `DP-4`, and `DP-5` remain pending Owner sign-off, live `algo-sim-db-1` was **NOT migrated** and remains at revision **`c7e3a1f9d2b4`**.
- **Pre-drill container state:** `algo-sim-db-1` stopped (`Exited (255)`), `algo-sim-backend-1` stopped (`Exited (255)` — **never started**).
- **Live Backup Extraction (`NATIVE_PG_DUMP_RESTORE_VERIFICATION — RE-RUN PASS`):**
  - Started **only** `algo-sim-db-1`, confirmed `alembic_version == c7e3a1f9d2b4`, and recorded exact row counts across all 23 `public` tables (including `users=11`, `auth_sessions=1360`, `learning_history_entries=4`, `classrooms=1`, `assignments=1`, `class_memberships=2`, `admin_audit_logs=17`, `simulation_cache=4`, `simulation_patterns=9`, `reuse_metrics=4`).
  - Executed native `pg_dump -Fc -U algosim -d algosim -f /tmp/pre_p24_live_backup.dump` inside `algo-sim-db-1` and copied to local non-git backup `.superpowers/db-safety-backups/2026-12-02-release-integration/algo-sim-db-1_pre_p24.dump` (`203,403` bytes).
  - Container SHA-256 == Host SHA-256 (`9B4E135B55C755245E38F940CB7B3B39933ADC00FE183453B17DC2625EDCDA20`); `pg_restore --list` exited `0` (`233` TOC lines).
- **Isolated `postgres:16-alpine` Drill (`algosim-p24-verify-pg` on `127.0.0.1:5441`):**
  - Restored dump with `pg_restore --no-owner --no-privileges` -> verified SHA-256 match, `RESTORED_PRE_REV=c7e3a1f9d2b4`, and exact 23/23 table row-count parity.
  - `alembic/migration_preflight.py --startup`: `PASS` (`SAFE_NO_DESTRUCTIVE_OPERATIONS`, exit `0`).
  - `alembic upgrade head`: `c7e3a1f9d2b4 -> e1b4c9d7a2f8 -> f2c9a4e8b1d3 -> a4d7e2b9c5f1` (exit `0`).
  - `alembic check`: `No new upgrade operations detected.` (exit `0`, `0` drift).
  - Schema verified: `shared_simulations`, `saved_simulations` (`uq_saved_sim_user_source`, FKs, indexes), `learning_history_entries.history_hidden_at` (`timestamp without time zone NULL`), and 0 rows lost across all 23 pre-existing tables.
  - **Rollback Drill:** `DROP DATABASE` + `CREATE DATABASE` + `pg_restore --no-owner --no-privileges` -> `ROLLBACK_REV=c7e3a1f9d2b4`, `ROLLBACK_EXACT_MATCH=True`.
  - Cleanup: removed throwaway `algosim-p24-verify-pg`, verified `algo-sim-db-1` remained at `c7e3a1f9d2b4`, and stopped `algo-sim-db-1`.
- **PostgreSQL 16 Concurrency & Migration Tests (`RE-RUN PASS`):**
  - `pytest -m postgres tests/test_personal_library_concurrency_pg.py tests/test_postgres_axo_history_migration.py -q` -> **`6 passed`** (exit `0`).

---

## C. Production Infrastructure (`hoclieu.tech` & `hoclieu.tech/api/*`)

- **Vercel Frontend (`https://hoclieu.tech`):**
  - Live DNS: `hoclieu.tech` -> Vercel (`64.29.17.65`, `216.198.79.65`, `ns1/ns2.vercel-dns.com`).
  - Auto-deploys `frontend/` on `git push origin main` (`frontend/vercel.json`, GitHub `"Vercel"` status integration active).
  - Local build produced from current code: `/assets/index-BMd9uqKx.js` and `/assets/index-jLw02VIc.css`.
  - Pre-push Vercel `/api/* -> 404` simulation on built `frontend/dist` (`RE-RUN PASS`): `/`, `/login`, `/register`, `/library` (11 samples), `/simulation/chop-thiet-dien-ba-diem` (3D canvas + toolbar `3D` -> modified blue dot), `/app` composer, `/s/nonexistent` graceful error view, `/admin` fail-closed, mobile `390×844` `0px` horizontal overflow, `0` `pageErrors`.
  - *Live `https://hoclieu.tech` post-push verification status is recorded in Section C.3 / `run.json` after Phase 6 push.*
- **Backend API (`https://hoclieu.tech/api/*` & `https://api.hoclieu.tech`):** **`BLOCKED` (`PRODUCTION_BACKEND_NOT_DEPLOYED`)**
  - Observed live probe: `https://hoclieu.tech/api/*` (`/api/health`, `/api/auth/me`, `/api/library/saved`, `/api/shares/nonexistent`) returns Vercel `404 NOT_FOUND` because `frontend/vercel.json` excludes `/api/*` and no production FastAPI backend or Managed PostgreSQL is provisioned yet; `https://api.hoclieu.tech` resolves to Vercel (`64.29.17.1`, `216.198.79.1`) returning `404 DEPLOYMENT_NOT_FOUND`. `vercel` CLI is not installed and `gh` CLI is not authenticated locally.
  - **Minimum Owner/Ops Steps to Activate Production API:**
    1. Provision Linux VPS or Managed container + Managed PostgreSQL 16 (`>= 16`).
    2. Set production `backend/.env` secrets (`DATABASE_URL`, `ALGOSIM_OTP_SECRET`, `RESEND_API_KEY`, `CORS_ALLOW_ORIGINS=https://hoclieu.tech`, `COOKIE_SECURE=1`, `COOKIE_SAMESITE=lax`, `TRUST_PROXY_HEADERS=1`, `ALGOSIM_PUBLIC_APP_URL=https://hoclieu.tech`), and note `docker-compose.yml` no longer shadows `.env` with dev defaults.
    3. Restore/migrate production DB with native `pg_dump -Fc` + `alembic/migration_preflight.py` + `alembic upgrade head` (`a4d7e2b9c5f1`).
    4. Attach TLS reverse proxy (`api.hoclieu.tech` or rewrite `/api/(.*)` in `frontend/vercel.json` to the production FastAPI HTTPS origin).

### C.3 Post-Push Live `hoclieu.tech` Verification Receipt (`RE-RUN PASS`)
- **Remote `origin/main` Pushed SHA:** `ed125dde20a51b6d2be389b912fc784a258169e4` (`2864d1fb5..ed125dde2`)
- **GitHub Commit Status (`Vercel`):** `success` (`Deployment has completed` — `https://vercel.com/pham-dung-s-projects/algo-sim/HAyaapPNxLx3yr1Yw7nGvxYqgpmc`)
- **Live Bundle Asset Match (`https://hoclieu.tech/`):** `/assets/index-BMd9uqKx.js` and `/assets/index-jLw02VIc.css` (exact match with local `frontend/dist/index.html`)
- **Read-Only Non-Destructive Playwright Smoke on `https://hoclieu.tech` (`RE-RUN PASS`):**
  - `/` (`homeOk: true`), `/login` (`loginOk: true`), `/library` (`11` sample cards visible), `/simulation/chop-thiet-dien-ba-diem` (`simulationCanvasOk: true`, toolbar `3D` pill -> toggle label checkbox -> `.tb-modified-dot` visible)
  - `/api/health` -> `HTTP 404` (`PRODUCTION_BACKEND_NOT_DEPLOYED`); `/assets/nonexistent.js` -> `HTTP 404`
  - `/admin` -> fail-closed (`adminFailClosed: true`, zero admin table leak)
  - Mobile `390×844` horizontal overflow: `0px` (`mobile390OverflowPx: 0`)
  - Console/Runtime errors & live AI calls: `pageErrors: []`, `analyzeRequests: 0`

---

## D. Resend Verification (Zero Live Emails Consumed in This Pass)

- **Configuration Read-Only Check (`RE-RUN PASS`):** `scripts/email_smoke_test.py --check` -> `provider: "resend"`, `enabled: true`, `available: true`, `issues: []`, `senderDomain: "mail.hoclieu.tech"`, `publicAppUrl: "http://localhost:3000"`, `resendApiKeyPresent: true`.
- **DNS Records Verified Read-Only (`PASS`):** `send.mail.hoclieu.tech` CNAME `send.forge.rmta.net` (SPF + MX), `resend._domainkey.mail.hoclieu.tech` DKIM TXT, `_dmarc.mail.hoclieu.tech` DMARC TXT.
- **Quota & Status:** Strict **`1/4` budget preserved** (`0` live emails sent in Stages L–AM and Release Integration). Querying prior smoke ID `01a22f29-d376-7be5-9d5a-58089dcedd40` returns `unsupported_by_key_scope` (`SENDING_ACCESS_KEY_ONLY`, HTTP `401`) due to least-privilege sending-only API key.
- **Deferred Live Gates Requiring Owner Inbox/Browser Action:** **`A14`** (confirm Smoke #1 receipt in Owner inbox), **`A15`** (live sign-up verification email), **`A16`** (live password recovery email), **`A17-LIVE`** (live batch activation invitation email; `A17-TECH` passes in `test_admin_notifications_and_activation.py`).

---

## E. Functional Completion Matrix (Fixed Gaps + Verified Intentional Contracts)

| ID / Area | Root Cause Fixed or Contract Verified | Status | Verification Evidence |
|---|---|---|---|
| **P0-1 Sharing Session Invalid 401** | Fixed swapped `SnapshotValidationError(detail, error_code)` args in `backend/app/sharing/service.py` so stale-user share calls fail closed with HTTP `401 SESSION_INVALID` instead of HTTP `500` | **`RE-RUN PASS`** | `test_simulation_sharing.py::test_create_share_invalid_session_returns_401_not_500` |
| **P0-2 Deferred Verify & Expired Link UX** | Fixed `#btn-verify-continue` wiring across verify states (`allowDeferredVerify: true`), cleared stale `lastVerificationStatus`, removed `pending_teacher` login trap in `landing-geometry-data.ts`, switched expired link resend in `AuthPageView.tsx` to 6-digit OTP mode, updated `already_verified` state in `auth.ts` | **`RE-RUN PASS`** | `landing-auth-navigation.test.tsx` (`8/8`), AD1 `/verify-email` smoke |
| **P0-3 CORS Custom Headers** | Added `"Idempotency-Key"` and `"X-Axo-Client-Session"` to `CORSMiddleware` `allow_headers` in `backend/app/main.py` | **`RE-RUN PASS`** | `test_deployment_security.py` preflight test |
| **P1-1 DP-2 Reopen Without Resurrection** | Added `{ skipHistoryRecord?: boolean }` in `store.ts` `loadEnvelope`; `LibraryView.tsx` passes `skipHistoryRecord: !inVisibleHistory` for deleted personal history reopened from `Đã lưu` | **`RE-RUN PASS`** | `personal-library.test.tsx` (`6/6`), live AD1 Playwright delete->reload->reopen->reload check (`dp2-saved-and-shared` absent from Sidebar, `/s/:shareId` HTTP `200`) |
| **P1-2 `mustChangePassword` & Reset Routing** | Guarded brand exit while `mustChangePassword` is true, cleared stale `authResetEmail`, added `/reset-password` route in `AxoErrorExperience.tsx`, keyed `LazyAuthPageView` by `effectiveAuthView`, added `history` logout cleanup and `/account` unauthenticated redirect in `App.tsx` | **`RE-RUN PASS`** | `auth-account-recovery.test.tsx` (`8/8`), `axo-error-experience.test.tsx` (`7/7`), `tsc -b` + `vite build` |
| **P1-3 Sharing Public Read Lock** | Changed `read_public_share` lock in `backend/app/sharing/service.py` to `with_for_update(read=True)` while preserving exclusive `with_for_update()` in `revoke_share` | **`RE-RUN PASS`** | `test_simulation_sharing.py` + `test_personal_library_concurrency_pg.py` (`4/4` PG16) |
| **Auth CWE-384 Session Fixation & Recovery Hardening** | Rotated `auth.token` on `attach_user` in `accounts/service.py` + refreshed cookie on `register`/`login`; added `change-password` rate limit, forced `reset-password` session/token revocation & audit/email notification, `verify-email` `suspended`/`pending_activation` block + OTP lock, and forwarded `request` to `set_session_cookie` across `update_profile`/`main.py` | **`RE-RUN PASS`** | `test_auth_api.py` (`test_session_token_rotates_on_register_and_login_cwe384`, `test_change_password_rate_limit`), `test_auth_account_recovery.py` (`45/45`), live AD1 Playwright cookie rotation check (`cookieAfter !== cookieBefore`) |
| **Library & Sharing UX Consistency** | Idempotent `404` handling on unsave + accurate sync error on save `404 && !historySynced` (`library.ts`/`history.ts`); auto-refresh Saved Library on tab focus & revoke (`App.tsx`, `LibraryView.tsx`, `ShareSimulationDialog.tsx`); shared `cameraPose` preservation (`SharedSimulationView.tsx`, `SimulationWorkspace.tsx`) | **`RE-RUN PASS`** | `personal-library.test.tsx` (`6/6`), `simulation-sharing.test.tsx`, `geometry-toolbar-interactions.test.tsx` (`4/4`) |
| **Deployment Env Shadowing & OTP Secret Doc** | Removed dev defaults in `docker-compose.yml` that silently shadowed `.env` TLS/CORS/cookie settings; documented `ALGOSIM_OTP_SECRET=` in `backend/.env.example` | **`RE-RUN PASS`** | Config audit + `test_deployment_security.py` + `test_step_editor_integration_closure` pattern compatibility |
| **Intentional Contracts Verified (Not Bugs)** | `/history -> home` redirect (`phase-b-views.test.tsx`); `POST /api/input/prepare` returning `503 LOCAL_ONLY_CLOUD_VISION_DISABLED` on images/scanned PDFs (fail-closed local-native mode without external AI/Vision); `TABBAR — VERIFIED, NO CHANGE REQUIRED` (`WorkspaceTabBar.tsx` unchanged since Stage J) | **`RE-RUN PASS` / `NOT APPLICABLE`** | `phase-b-views.test.tsx`, route/local-native boundary inspection |

---

## F. Testing Efficiency Summary (Change-Based & Risk-Based Accounting)

| Suite / Verification | Status Class | Measured Scope & Result | Notes |
|---|---|---|---|
| **Backend Targeted 11-File Pytest Suite** | **`RE-RUN PASS`** | `167 passed` (`task-21117`) + `45 passed` re-run of `test_auth_account_recovery.py` after fixing `_extract_otp` test typo -> all 11 files PASS | Covers `test_auth_api`, `test_auth_account_recovery`, `test_auth_otp_security`, `test_account_lifecycle_regression`, `test_admin_notifications_and_activation`, `test_deployment_security`, `test_guest_trial`, `test_personal_library`, `test_simulation_sharing`, `test_migration_drift`, `test_database_safety_closure` |
| **Backend PostgreSQL 16 Real DB Suite** | **`RE-RUN PASS`** | `6 passed` (`2m 06s`, `-m postgres`) | `test_personal_library_concurrency_pg.py` (`4`) + `test_postgres_axo_history_migration.py` (`2`) |
| **Native `pg_dump -Fc` / `pg_restore` + Migration/Rollback Drill** | **`RE-RUN PASS`** | `SHA_MATCH=True`, `pg_restore --list` `233` lines, `23/23` table parity, `alembic check` `0` drift, rollback `c7e3a1f9d2b4` exact match | Live `algo-sim-db-1` untouched at `c7e3a1f9d2b4` |
| **Frontend Build & Typecheck** | **`RE-RUN PASS`** | `npx tsc --noEmit` exit `0`; `npm run build` (`tsc -b && vite build`) exit `0` | Produced `/assets/index-BMd9uqKx.js`, `/assets/index-jLw02VIc.css` |
| **Frontend Targeted 13-File Vitest Suite** | **`RE-RUN PASS`** | `13/13` files, `96/96` tests PASS (`58.87s`, `--maxWorkers=1`) | Covers every modified/added frontend module & route |
| **Live AD1 (`:3001`/`:8011`) + Vercel `/api/* -> 404` Playwright Smoke** | **`RE-RUN PASS`** | All assertions PASS (`0` `pageErrors`, `0` `/api/analyze`, `0px` mobile `390×844` overflow) | Proved CWE-384 live cookie rotation, live DP-2 reopen without Sidebar resurrection, `/s/:shareId` `200`, 11 Library samples, Toolbar `3D` -> blue dot, `/admin` fail-closed |
| **Resend Config & Governance Audits** | **`RE-RUN PASS`** | `email_smoke_test.py --check` (`available: true`), `check_publication_safety`, `audit_docs_information_architecture`, `lock_cache_identity`, `freeze_evaluation_candidate --verify-historical` | `0` live emails consumed (`1/4` preserved) |
| **Full 210-File Vitest (`2,402/2,402`), 20-Viewport, Cross-Browser (Chromium/Firefox/WebKit), 30-Cycle GC** | **`INHERITED EVIDENCE`** | Verified on frozen AK–AM build prior to minimal Release Integration functional fixes (no visual/layout/Three.js lifecycle redesign in Release Integration) | `FINAL_ACCEPTANCE_CLOSURE_REPORT.md` & `REGRESSION_RESULTS.json` |
| **1,860s Classroom Soak & Backend 17-File SQLite (`208`)** | **`INHERITED EVIDENCE`** | Verified in AG–AH (`geometriesDelta=0`, `texturesDelta=0`, no Three.js resource allocation paths altered since) | Preserved without wasteful rerun |
| **Real Physical Hardware Devices (`HW-01..HW-04`)** | **`NOT RUN`** | `PHYSICAL_DEVICE_VERIFICATION — NOT RUN` | Emulated `390×844` overflow check passed; physical hardware spot check remains Owner action |
| **Live Resend E2E Emails (`A14`–`A16`, `A17-LIVE`)** | **`NOT RUN`** | Protected by email budget (`1/4` preserved) | Owner inbox/browser check required |
| **Production Backend (`hoclieu.tech/api/*`) & Live DB `P24`** | **`BLOCKED`** | `PRODUCTION_BACKEND_NOT_DEPLOYED` (`404`); `P24` gated on `DP-1`, `DP-3`, `DP-4`, `DP-5` | Requires infra provisioning & Owner policy sign-off |

---

## G. Remaining Blockers Requiring Owner Action

1. **Policy Sign-Off (`DP-1`, `DP-3`, `DP-4`, `DP-5` -> `P24` Live DB Cutover):**
   - Approve/choose `DP-1`, `DP-3`, `DP-4`, `DP-5` in [`PERSONAL_LIBRARY_POLICY_DECISIONS.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/PERSONAL_LIBRARY_POLICY_DECISIONS.md) (`DP-2` already aligned & implemented per Principles 1–4 & 9) and authorize the `P24` maintenance window on `algo-sim-db-1` (`c7e3a1f9d2b4 -> a4d7e2b9c5f1`).
2. **Production Backend Infrastructure (`hoclieu.tech/api/*`):**
   - Provision VPS / Managed Container + Managed PostgreSQL 16 and configure `/api/*` HTTPS routing (minimum steps listed in Section C).
3. **Resend Live Delivery Confirmation (`A14`–`A16`, `A17-LIVE`):**
   - Confirm Smoke #1 email arrival (`A14`), run live register/reset checks (`A15`, `A16`) using the remaining `3/4` Resend budget, and authorize `A17-LIVE` batch test when ready.
4. **Physical Mobile/Tablet Check (`HW-01..HW-04`):**
   - Confirm touch/viewport behavior on real hardware (`PHYSICAL_DEVICE_VERIFICATION — NOT RUN`).
