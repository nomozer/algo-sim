# Pre-Release Acceptance & Operational Readiness Report — Stages AC–AD (`simulation-sharing-export`)

- **Campaign:** `simulation-sharing-export` (Stages **AC–AD**: Pre-release Acceptance & Operational Readiness)
- **Reconciled Git Baseline (`HEAD` & `origin/main`):** `2864d1fb58693e8dac55649ab5af25cd405be6ff` (`2864d1fb5`, incorporating Candidate `166` merge `c97313f49` + Windows CRLF test normalization merge `2864d1fb5`)
- **Runtime Cache Contract (`backend/app/main.py:1164`):** `CACHE_VERSION = "166"`
- **Historical Frozen Candidate Audit:** `--verify-historical` exits `0` against historical commit `fa4a8f6dc` (`161` product files, tree prefix `fa81ee0b86a86211…`; verifies the frozen historical snapshot only — working tree changes remain uncommitted locally pending `P23`/`P25`)
- **Persistent Acceptance Environment (`AD1`):**
  - Acceptance Static Dist & API Proxy: `http://localhost:3001` (CORS + CSRF origin allowlist configured for `:3001`)
  - Acceptance FastAPI Backend: `http://127.0.0.1:8011` (`ALLOW_LIVE_AI=0`, `HYBRID_ROUTE_MODE=staging-replay`, `ALGOSIM_DISABLE_DOTENV=1`)
  - Acceptance PostgreSQL 16.6 Instance: `127.0.0.1:5439` (`algosim_accept`, Alembic head `f2c9a4e8b1d3`)
  - Frontend Vite Dev Server: `http://localhost:3000`
  - Seeded non-secret fixture metadata lives in `.superpowers/ad1-acceptance-env/seeded_fixtures.json`; local test credentials reside strictly outside git in `.superpowers/ad1-acceptance-env/LOCAL_TEST_CREDENTIALS.txt`.
- **Live DB Boundary:** Production/local `algo-sim-db-1` stays untouched at `c7e3a1f9d2b4`.
- **Resend Quota Boundary:** `1/4` preserved (`0` live emails sent in Stages AC–AD).
- **Physical Device Verification:** **`PHYSICAL_DEVICE_VERIFICATION — NOT RUN`** (verified via Playwright Chromium responsive + `hasTouch: true` emulation only; real iOS Safari / Android Chrome hardware verification awaits Owner check in [`OWNER_ACCEPTANCE_CHECKLIST.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/OWNER_ACCEPTANCE_CHECKLIST.md)).
- **Overall Gate Verdict:** **`P23 — OWNER ACCEPTANCE PENDING`**

---

## 1. Stage AC1 — Baseline Reconciliation & Merge Conflict Closure

1. **Repository State Reconciled:** Verified actual repo baseline is `HEAD = 2864d1fb5` (`CACHE_VERSION = "166"`, `alembic head = f2c9a4e8b1d3`) rather than earlier campaign snapshot `c7e3a1f9d2b4` / `CACHE_VERSION = "158"`.
2. **Pre-existing `UU` Merge Conflicts Closed:** Resolved all four `UU` conflicted files cleanly with `0` remaining conflict markers (`git grep -I -n "<<<<<<<"` matched only the detector literal inside `audit_receipts.py`):
   - `backend/tests/test_database_safety_closure.py`
   - `backend/tests/test_postgres_axo_history_migration.py` (dynamic `AXO_HEAD` resolution + `shared_simulations` and `saved_simulations` constraint/index verification)
   - `docs/CODE_INDEX.md` (preserving both Personal Library entries and Candidate 165/166 index rows, plus adding `backend/tests/test_personal_library_concurrency_pg.py`)
   - `frontend/src/components/AdminWorkspaceView.tsx`
3. **Protected Research Worktrees & Core Paths Untouched:** `git diff --name-only` confirms `0` modifications to `backend/app/simulation/**`, `backend/app/ai/**`, `frontend/src/simulations/domains/semantic/**`, `frontend/src/data/advanced-geometry-samples.json`, `docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json`, prior frozen campaign reports (`SHARING_EXPORT_ACCEPTANCE_REPORT.md`, `VISUAL_POLISH_ACCEPTANCE_REPORT.md`, `WORKSPACE_MOBILE_REFINEMENT_REPORT.md`, `PERSONAL_LIBRARY_WORKSPACE_FINALIZATION_REPORT.md`, `run.json`), and all four secondary worktrees (`geometry-model2-development`, `local-first-geometry-understanding`, `model1-development-optimization`, `model1-text-capability-performance`).

---

## 2. Stage AC2–AC6 Engineering Closure Summary

### 2.1 AC2 — Personal Library Visual & Keyboard Finalization (`LibraryView.tsx`, `library.ts`, `icons.tsx`, `family-icons.tsx`, `global.css`)
- **Roving `tabIndex` & Keyboard Tab Navigation:** `.lib-tab-btn` supports `ArrowLeft`, `ArrowRight`, `Home`, and `End` with `pendingTabFocusRef` focus transfer and explicit `:focus-visible` outlines.
- **Frameless States & No `"idle"` Flash:** Guest, Empty, Loading (with `.lib-saved-spinner`), Error, and Unavailable states render cleanly without boxed card borders; initial silent `fetchSavedLibrary` marks loading cleanly to prevent premature empty-state flashes.
- **Conditional `.lib-toolbar` & Independent `savedQuery`:** Search toolbar hides when `Đã lưu` is in Guest/Empty/Loading/Error states (`guestToolbarCount = 0`, `emptyToolbarCount = 0`); `Đã lưu` maintains its own `savedQuery` independent of `Bài mẫu` search/category filters.
- **Iconography & Unavailable Footer Distinction:** Exported monochrome `IconUnlink` (`32×32px`) for revoked/unavailable cards, capped `.lib-card-thumb > svg` fallback thumbnails at `<= 36px` (`34×34px`), mapped `"cube"` / `"hình lập phương"` to `"pyramid"` polyhedron family icon (avoiding fallback axis graphics on cube entries), and separated `"Đã thu hồi"` vs `"Không còn khả dụng"`.

### 2.2 AC3 — Narrow Viewport & Touch Finalization (`global.css`)
- **Badge Ellipsis (`320px+`):** `#canvas-mobile-prob-text` applies single-line ellipsis clamping (`max-width: calc(100% - 114px)`), eliminating collisions with top-right action buttons down to `320×568`.
- **Unified `44×44px` Touch Targets (`@media (pointer: coarse), (max-width: 768px)`):** Caught during live Playwright `320×568` measurement that base `.ws-more-menu-item` (`min-height: 34px`) previously shadowed the mobile `44px` override due to CSS source order; reordered `.ws-more-menu-item` before the `@media` rule so `btn-sim-more`, `btn-sim-share`, `btn-ws-manage-pin/save/study-info`, header drawer/nav/add/close buttons, `.tb-drag-grip::before`, `.ws-sheet-action-btn`, `.sb-item-more-btn`, and `.sb-action-menu-item` all measure `>= 44px`.
- **Landscape Overflow Menu:** `.ws-more-menu` constrains `max-height: calc(100% - 60px)` with vertical scroll (`fitsViewport: true`, `bottom: 246` inside `568×320`).

### 2.3 AC4 & AC6 — DP-1..DP-5 Gate Preservation, AuthGate, Live 4-State Modals & Consistency
- **Policy Baseline Preserved:** `DP-1..DP-5` remain strictly **`PENDING OWNER DECISION`** (`PERSONAL_LIBRARY_POLICY_DECISIONS.md`).
- **AuthGate Safety (`library.ts`, `App.tsx`):** Added `saveSimulationIdempotent` (`await` inside `try/finally` preserving `pendingKeys` concurrency lock), exact `public_sample` slug/id matching, unverified (`emailVerified === false`) or restricted account status (`suspended`, `pending_activation`, `pending_teacher`) redirect guard, and `useAuthStore.subscribe` clearing `pendingAuthSave` when `AuthGateModal` is dismissed without login.
- **Live Server-Verified 4-State DP-2 Delete Warnings (`LeftSidebar.tsx`, `SimulationWorkspace.tsx`, `library.ts`):** `inspectPersonalDeleteImpact` queries `/api/library/saved/status` plus active `history:*` and `edited-hist:*` share states concurrently with stale-request cancellation; `buildDeleteImpactWarning` renders exact distinct warnings across all four quadrants (`saved+shared`, `savedOnly`, `sharedOnly`, `neither`) with safe fallback wording only while checks are pending/unavailable.
- **Consistency (`AC6`):** `activateWorkspaceTab` guards against activating missing/inactive simulation tabs (`if (target.kind === "simulation" && !target.active) return {};`), and seeded AD1 statements align with catalog geometry data.

### 2.4 AC5 — Backend Data Lifecycle, PG16.6 Lock Ordering & Privacy (`library/`, `sharing/`, `accounts/router.py`)
- **Headers & Classification:** Added `"X-Robots-Tag": "noindex, nofollow"` to `_NO_CACHE_LIBRARY_HEADERS` on `/api/library/saved*` responses alongside `Cache-Control: no-store`; added `_infer_solid_family(scene_obj, title)`.
- **Serialization & Lock Hierarchy (`users -> shared_simulations -> saved_simulations`):** Standardized `lock_user_for_library_mutation(db, user_id) -> bool` using `.with_for_update()` on PostgreSQL across `library/service.py`, `sharing/service.py`, `sharing/router.py`, and `accounts/router.py` (`upsert_learning_history`, `touch_learning_history`, `delete_learning_history_item`, `clear_learning_history`), returning HTTP `401 SESSION_INVALID` cleanly if the user row is concurrently deleted (eliminating PG `ForeignKeyViolation` 500s).
- **Revoke & At-Rest DP-1 Scrubbing:** `save_simulation` uses `.with_for_update(read=True)` on `SharedSimulation` (non-SQLite); `scrub_saved_references_for_revoked_shares` locks saved rows in ascending `id` order; `delete_shares_for_user` scrubs referencing `saved_simulations` before deleting share rows (`admin_delete_user` orders `delete_shares_for_user` prior to `delete_saved_simulations_for_user`).
- **PG16.6 Concurrency Verification ([`CONCURRENCY_VERIFICATION_RESULTS.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/CONCURRENCY_VERIFICATION_RESULTS.json)):** `4 passed in 28.19s` (`-m postgres tests/test_personal_library_concurrency_pg.py`) covering save-vs-revoke race, DP-4 `99 -> 100 -> 101` + unavailable slot capacity, duplicate retry idempotency, save/unsave vs 30-item LRU race, and concurrent admin user deletion.

---

## 3. Stages AD1–AD5 Live Environment, Soak, Performance & Matrix Evidence

### 3.1 AD2 — Genuine 31-Minute Classroom Renderer Soak ([`CLASSROOM_SOAK_RESULTS.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/CLASSROOM_SOAK_RESULTS.json))
- **Method & Cleanup Finding:** Executed on `http://localhost:3001` in headless Chromium (`--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader --enable-precise-memory-info`) with CDP `HeapProfiler.collectGarbage` + `Performance.getMetrics` + `__geo3d_runtime_metrics` + `__geo3d_pool_stats`. During harness diagnostics, Playwright `waitForSelector`/`locator.click` retained unmounted `#view-library` subtrees via `DevTools console <- synthetic:(Global handles)`; switching soak automation to `waitForFunction`/`evaluate` eliminated the harness artifact completely (`domNodesDelta: 77` across 1-min smoke; `0` app leak).
- **31-Minute Run Results (`status: "PASS"`):**
  - Duration: `60.4s` baseline + **`1860.6s` (`31.01 min`)** soak (`t0`..`t30`..`t_final`), **`same_spa_document: true`** at all 8 checkpoints, **`75` total cycles**.
  - Three.js GPU Resources: **`geometries: 126` (`geometriesDelta: 0`), `textures: 1` (`texturesDelta: 0`), `renderCalls: 133`, `renderTriangles: 4885`**, pool **`creations: 1, reuses: 83, discards: 0, maxConcurrentMounts: 1`**.
  - DOM & Memory Stability: `live_dom_nodes` **`560`** and `cdp_dom_nodes` **`757`** constant across every checkpoint `t5` through `t_final` (`t5=300.5s`..`t_final=1860.6s`); `cdp_js_heap_used_bytes` settled cleanly (`t0: 19,447,032` -> `t5: 23,682,920` -> `t30: 25,943,796` -> `t_final: 25,866,068`, `+6,419,036` bytes total over 31m); `cdp_js_event_listeners` moved modestly `290 -> 384` (~`1.25`/cycle across 75 library/workspace cycles, recorded transparently without smoothing).
  - Stability & Recovery: **`soakConsoleErrorCount: 0`**, **`soakPageErrorCount: 0`**, `recoveryConsoleErrors: []`, `WEBGL_lose_context` recovery **`ok: true`**, `recoveredCanvasVisible: true` visually verified in [`17-renderer-recovery-post-soak.png`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ac_ad_screenshots/17-renderer-recovery-post-soak.png) showing `"Đã khôi phục mô hình 3D"` toast and crisp re-rendered pyramid section.

### 3.2 AD3 — Performance & Route Chunk Isolation (`ad3_ad4_results.json`)
- **Bundle Audit (`23` built assets):** Initial entry JS `index-DK8nXQC_.js` (`522,886` bytes), initial CSS `index-DoK63t5k.css` (`65,059` bytes); heavy chunks strictly lazy-split (`vendor-three-DHULwKLh.js` `568,241` bytes, `pdf-AVAxhmeW.js` `501,336` bytes, `pdf.worker.min-CIqJB0yW.mjs` `1,271,915` bytes, `SimulationWorkspace-6WybLnal.js` `922,452` bytes). `eager_leaks_in_index_html: []`, and `route_chunk_isolation` (`landing_loaded_heavy`, `login_loaded_heavy`, `library_loaded_heavy`) all **`[]`**.
- **Cold / Warm `n=5` Median Render Timings (`1440×900`, `http://localhost:3001`):**

| Route / Transition | Cold `n=5` Median (`max`) | Warm `n=5` Median (`max`) |
|---|---|---|
| `/` (`landing_interactive`) | `837.8 ms` (`901.6 ms`) | `493.8 ms` (`504.4 ms`) |
| `/login` (`login_interactive`) | `550.5 ms` (`590.5 ms`) | `512.7 ms` (`521.4 ms`) |
| `/library` (`library_ready`) | `1,150.1 ms` (`1,210.5 ms`) | `1,068.8 ms` (`1,103.5 ms`) |
| Sample -> Workspace Canvas Ready | `926.5 ms` (`977.6 ms`) | `943.7 ms` (`1,028.1 ms`) |

### 3.3 AD4 — 16-Viewport Matrix, Touch Audit, Student & DP-2 Flows (`17` PNGs + `3` Traces)
- **Responsive Matrix:** `16/16` viewports (`320×568`, `360×740`, `390×844`, `412×915`, `430×932`, `568×320`, `667×375`, `844×390`, `768×1024`, `820×1180`, `1024×768`, `1024×1366`, `1280×720`, `1280×800`, `1440×900`, `1920×1080`) passed with **`docOverflow: false`**, **`badgeActionOverlap: false`**, **`headerOverlap: false`**, `badgeEllipsisOk: true`.
- **Zoom, Reduced Motion & Fullscreen:** `zoom_125` and `zoom_150` on `1920×1080` passed (`overflowX: false`); `prefers-reduced-motion: reduce` returned `transitionDuration: 1e-05s`; fullscreen check on `#stage-3d-box` entered & restored cleanly (`entered: true, restored: true, canvasDuringFs: true, canvasAfterFs: true`).
- **Coarse Touch Audit:** `320×568` (`btn-sim-more`, `btn-sim-share`, `btn-ws-manage-pin/save/study-info`, `btn-mobile-open-ws`, `btn-ws-back/forward`, `btn-header-change-prob`, `ws-tab-close-btn`, `btn-sheet-toggle-expand`, `btn-sheet-close`, and `.tb-drag-grip::before`) and `390×844` sidebar menu (`moreBtn` + all 4 `menu-action-*` items) all measured `>= 44px`.
- **Authenticated Flows:** Student `/s/:shareId` cancel `AuthGateModal` did not auto-save (`cancelledWasSaved: false`); authenticated save -> Library `Đã lưu` showed `4` cards with `leakedRevokedSecret: false`, `0` `/api/analyze` calls, `X-Robots-Tag: noindex, nofollow` and `Cache-Control: no-store, no-cache, must-revalidate` on all HTTP 200 `/api/library/saved*` calls. Teacher DP-2 check rendered all 4 distinct states (`(T,T)`, `(T,F)`, `(F,T)`, `(F,F)`) with aligned statement length `404`.
- All **17 screenshots (`01`..`17`)** visually inspected via `read_file` and indexed alongside **3 Playwright traces** in [`SCREENSHOT_INDEX.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/SCREENSHOT_INDEX.md).

---

## 4. AD5 — Final Post-Edit Sequential Regressions & Governance Audits

| Check | Result | Exact Observed Metrics |
|---|---|---|
| `npx tsc -b && npm run build` | **PASS (`20.7s`)** | Exit `0`, `142` modules, `vite build` `9.94s`, `0` eager Three/PDF preloads |
| `npx vitest run --maxWorkers=2` | **PASS (`171.20s`)** | Exit `0`, **`210/210` files, `2,395/2,395` tests**, `0` failed, `0` skipped |
| `geometry-toolbar-interactions.test.tsx` (`3×`) | **PASS (`3/3`)** | Run 1: `12.90s` (`3/3`) · Run 2: `12.46s` (`3/3`) · Run 3: `12.81s` (`3/3`) |
| `npm audit --omit=dev` | **PASS (`1.44s`)** | Exit `0`, `0 vulnerabilities` |
| `npx vitest run src/code-index-sync.test.ts` | **PASS (`1.78s`)** | Exit `0`, `1/1` file (`3/3` tests) |
| Targeted 17-file backend pytest (SQLite union) | **PASS (`456.06s`)** | Exit `0`, **`203 passed, 1 deselected`** (`test_database_safety_closure` `@postgres` item covered below) |
| 4-file PG16.6 pytest (`-m postgres`) | **PASS (`82.66s`)** | Exit `0`, **`9 passed, 9 deselected`** (portable PG 16.6 ephemeral instances) |
| AD5.4 PG16.6 Backup/Restore/Migration Rehearsal | **PASS** | [`MIGRATION_READINESS.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/MIGRATION_READINESS.md) — `c7e3a1f9d2b4 -> e1b4c9d7a2f8 -> f2c9a4e8b1d3`, `0` drift, `9/9` table SHA-256 parity |
| `audit_docs_information_architecture.py` | **PASS** | Verified in [`REGRESSION_RESULTS.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/REGRESSION_RESULTS.json) (`0` broken links, `0` stale index paths, `0` secrets) |
| `freeze_evaluation_candidate.py --verify-historical` | **PASS** | Exit `0` (`fa4a8f6dc`, `161` files, `fa81ee0b86a86211…`) |
| `check_publication_safety.py` + working-tree scan | **PASS** | Exit `0`, `0` violations across Git objects and working tree |

---

## 5. Explicit Verification Boundaries & Open Gates (`P23`)

1. **`PHYSICAL_DEVICE_VERIFICATION — NOT RUN`:** Touch compositor, iOS Safari dynamic address bar, and Android virtual keyboard insets require Owner hands-on confirmation ([`OWNER_ACCEPTANCE_CHECKLIST.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/OWNER_ACCEPTANCE_CHECKLIST.md)).
2. **Firefox & WebKit — `NOT RUN`:** Playwright Firefox and WebKit browsers are not installed in this environment (Chromium headless + `--enable-unsafe-swiftshader` executed).
3. **Native `pg_dump` / `psql` CLI — `NOT RUN locally`:** `.superpowers/pgsql16/pgsql/bin` ships `initdb.exe`, `pg_ctl.exe`, `postgres.exe` without `pg_dump.exe`/`psql.exe`, and Docker Desktop service is stopped; backup/restore parity was proved via cold PGDATA snapshot copy + logical cross-DB psycopg2 verification ([`MIGRATION_READINESS.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/MIGRATION_READINESS.md)).
4. **Policy Decisions `DP-1..DP-5` — `PENDING OWNER DECISION`:** See [`PERSONAL_LIBRARY_POLICY_DECISIONS.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/PERSONAL_LIBRARY_POLICY_DECISIONS.md).
5. **Infrastructure / Production Blockers:** Production VPS/HTTPS API (`hoclieu.tech/api/*`) remains **`BLOCKED`** on infra provisioning; live `algo-sim-db-1` stays untouched at `c7e3a1f9d2b4` awaiting `P24`; Git push & Vercel release await `P25`; Resend live email check stays deferred (`1/4` quota preserved).

**NEXT CHECKPOINT:** **`P23 — OWNER ACCEPTANCE PENDING`** — No `git commit`, `git merge`, `git push`, live DB migration, or email send was executed.
