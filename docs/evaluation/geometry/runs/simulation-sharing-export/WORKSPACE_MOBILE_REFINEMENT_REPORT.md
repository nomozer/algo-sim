# Workspace & Mobile Experience Refinement — Stage L–U Acceptance Report

- **Campaign:** `simulation-sharing-export` (Stages **L–U**: Workspace & Mobile Experience Refinement, Architecture Audit, Math Presentation S1, Admin State Honesty S2, Real PG16 Browser E2E S3, Full Verification T1–T4, Visual Audit U1–U3)
- **Baseline Commit:** `d5db916ebe3b5d919afa616beafeafb4c66497d2` (`main`, 0 new commits / merges / pushes executed)
- **Origin/Main Commit:** `eb46ce6492e4354e53b1b8cc526a3de67d6d02e7`
- **Live Frontend Application:** `http://localhost:3000` (HTTP `200` kept alive for Owner inspection)
- **Live DB State:** `algo-sim-db-1` untouched at Alembic revision `c7e3a1f9d2b4` (ephemeral PG16 migration `e1b4c9d7a2f8` tested exclusively in disposable containers)
- **Cache Version:** `CACHE_VERSION = "158"` · **Resend Quota Preserved:** `1/4` (`0` emails sent in this campaign)
- **Historical Reports Preserved Untouched:**
  - [`SHARING_EXPORT_ACCEPTANCE_REPORT.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/SHARING_EXPORT_ACCEPTANCE_REPORT.md) (Stages A–D)
  - [`VISUAL_POLISH_ACCEPTANCE_REPORT.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/VISUAL_POLISH_ACCEPTANCE_REPORT.md) (Stages E–K)
- **Reconciled Scope Contract:** [`ACCEPTANCE_CONTRACT.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/ACCEPTANCE_CONTRACT.md)
- **Overall Gate Status:** **`P23 — OWNER ACCEPTANCE PENDING`** (Awaiting explicit Owner sign-off before `P24` live DB migration or `P25` git commit/push/Vercel release)

---

## 1. Executive Summary & Architectural Decisions

Following Owner feedback on Stages A–K, Stages **L–U** refined the Workspace experience around **mobile-first canvas clarity**, **Notion Light Mode simplicity**, **real functional state honesty**, and **strict separation of unapproved multi-device library features**:

1. **Compact 2-Icon Action Bar & Unified Notion Light Mode Management Menu (Stage M):**
   - [`SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx) now renders a clean 2-icon top-right `#ws-sim-action-bar` (`#btn-sim-more` and `#btn-sim-share`), removing `#btn-sim-info`, Quick-preview hover/touch overlays, and PNG/PDF UI triggers (`#btn-export-png`, `#btn-export-pdf`) from `#ws-more-menu`.
   - Backend-isolated exporter code ([`simulation-export.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/utils/simulation-export.ts), [`simulation-document-export.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/utils/simulation-document-export.ts)) and DejaVu font assets remain preserved and strictly lazy-loaded (`0` eager preloads in [`dist/index.html`](file:///d:/Documents/projects/algo-sim/frontend/dist/index.html)), with full unit tests passing in `simulation-export.test.ts`.
   - `#ws-more-menu` enforces strict ownership/view permissions: **Personal history item** shows `Ghim ↔ Bỏ ghim`, `Đổi tên`, and crimson-only `Xóa` (`#btn-ws-manage-delete.is-danger`); **Public catalog sample** shows `Ghim ↔ Bỏ ghim` only; **Shared read-only `/s/:shareId`** hides `#btn-sim-more` completely and renders full-bleed viewport width (`.app-single:has(.axo-workspace-v62)` fix eliminating 920px box clipping on desktop & mobile).
   - Fixed a critical `useAppStore` unstable-selector loop (`React #185` on `/s/:shareId` when `readOnlyShared === true`) via `EMPTY_READONLY_TABS` at [`SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx).

2. **Container-Aware Study Dock (Desktop) & 3-State Bottom Sheet (Mobile/Tablet) (Stage N):**
   - Desktop keeps Study Dock (`#ws-dock`) open by default and toggles cleanly via Tools (`#btn-tb-expand` → `#btn-tb-study-dock`).
   - Mobile/portrait tablet (`<= 900px`) starts **canvas-first** (`data-sheet-snap="closed"`, preserving `canvasFirst = inWorkspace && hopLeScene3D` in [`App.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/App.tsx)), and opens via either `#btn-tb-study-dock` or tapping the clickable top-left problem badge `#canvas-mobile-prob-badge`.
   - Bottom Sheet supports three snap states (`closed`, `partial`, `expanded`) with pointer drag on `#ws-sheet-header`, explicit button fallback (`#btn-sheet-toggle-expand`, `#btn-sheet-close`), fullscreen auto-collapse, scrollable `#ws-dock .dock-scroll` without snap hijack, and independent 3D `<canvas>` orbit without triggering sheet expansion.
   - Bottom Sheet styling in [`global.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/global.css) uses compositor-only `transform` + `opacity` transitions (no CSS layout `height` animation on `.stage-3d` or `.study-dock.is-sheet-mode`), keeping [`transition-semantics.test.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/transition-semantics.test.ts) clean without adding layout exceptions.

3. **Movable Mobile Floating Toolbar (Stage O):**
   - Preserves Notion toolbar styling while adding `"Thông tin dựng hình"` (`#btn-tb-study-dock`) and compact drag grips (`#tb-drag-grip-collapsed`, `#tb-drag-grip`) on mobile.
   - Distinguishes tap vs >5px drag, handles `pointercancel`/multi-touch safely, clamps dynamically inside `#stage-3d-box` avoiding TabBar, Action Bar, badge, Playback capsule, and Bottom Sheet, persists per-session ratio under `sessionStorage["axo:toolbar-pos:v1"]`, and resets on double-click.

4. **Personal Library Architecture Audit & Governance Gate (Stage P — No Fake Local Library):**
   - Audited all 18 ORM models and backend routers: current schema (`learning_history_entries` capped at 30 LRU rows, `shared_simulations`, client `PROBLEM_META_KEY`) has no multi-device saved collection table, API, or shared-link revocation propagation.
   - Delivered [`PERSONAL_LIBRARY_DESIGN_PROPOSAL.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/PERSONAL_LIBRARY_DESIGN_PROPOSAL.md) with status **`PERSONAL_LIBRARY_PENDING_OWNER_DECISION`**. Zero `"Lưu vào thư viện"` UI controls or fake `localStorage` saved collections were added, and Screenshot `#24` is explicitly marked **`PENDING_OWNER_DECISION / NOT_APPLICABLE`**.

5. **Empty Workspace, Sidebar Sync & Uniform Centering (Stage Q):**
   - Navigating directly to `/workspace` or emptying active simulations cleanly stays on `/workspace` and renders `#ws-empty-state` (`"Chưa có mô phỏng"`) centered horizontally (`deltaX = 0px` desktop & mobile) via [`App.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/App.tsx), [`store.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/state/store.ts), [`SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx), and [`global.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/global.css), with `0` stale `.sb-problem-item.is-current` highlights on tab close or deletion.
   - WebGL recovery overlay (`.geo3d-recovery-center-wrap` wrapping `AxoViewerRecoverySurface` across both [`SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx) and [`scene3d-view.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/scene3d-view.tsx)) centers with `0px` X/Y offset inside `#stage-3d-box` on both `1280×800` desktop and `390×844` mobile.

6. **Mathematical Presentation, Admin State Honesty & Real PG16 Browser E2E (Stage S):**
   - **Stage S1 ([`scene3d-semantic-policy.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts)):** Tightened exact rational polygon convexity & hexagon `120°` classification (`hasDistinctFracVecs`, `isStrictlyConvexSimplePolygon`), tightened base metric certification (`hasUncertifiedParallelBase`, `hasAnyUncertifiedBase`), and fixed `selectedId` epistemic badge leakage (`98 files / 1417 tests PASS` in `src/simulations/domains/geometry/`).
   - **Stage S2 ([`AdminWorkspaceView.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/AdminWorkspaceView.tsx)):** `fetchAdminUsers()` now returns `Promise<boolean>`, post-mutation notifications route through `notifyAfterAdminRefresh(...)` so refresh failures never emit contradictory success toasts, and failed loads display `—` / explicit server-unavailable alerts across Overview, Accounts, Analytics, Audit, and Quota Settings modal (`8/8 PASS` in `admin-functional-refinement.test.tsx`).
   - **Stage S3 (Real Ephemeral PG16 + FastAPI + Chromium E2E):** Verified against a disposable `postgres:16-alpine` container migrated to `e1b4c9d7a2f8` (with live `algo-sim-db-1` untouched at `c7e3a1f9d2b4`): Admin quota `22` / `95` persisted across F5 reload, duplicate user `POST /api/admin/users` returned HTTP `400` + inline alert with `0` success toasts, invalid `PUT /api/admin/settings` returned HTTP `422`; Teacher saved history via `POST /api/history`, created public share via `POST /api/shares`, Incognito Guest mobile `390×844` rendered `/s/:shareId` HTTP `200` (`X-Robots-Tag: noindex, nofollow`, `0` `#btn-sim-more`, `0` `/api/analyze`), and Teacher revoke resulted in HTTP `410 SHARE_REVOKED` on Guest reload.

---

## 2. Verification Summary (All Measured Metrics & Commands)

### 2.1 Frontend & Full-Stack Automated Gates
| Verification Command / Suite | Result | Details |
|---|---|---|
| `cd frontend ; npx tsc -b && npm run build` | **PASS (`0` errors)** | `138` modules transformed (`8.77s`), entry JS `index-DtF20uZp.js` (`510.21 kB` / gzip `148.75 kB`), `0` eager `pdf`/`three`/`SimulationWorkspace`/`AdminWorkspaceView` preloads in `dist/index.html` |
| `cd frontend ; npx vitest run --maxWorkers=2` *(solo)* | **PASS (`205/205` files)** | **`2,377 / 2,377` tests PASS** (`138.20s`), `0` skipped regressions, `0` failed tests (includes `simulation-viewport-responsive.test.tsx` 7/7 & `transition-semantics.test.ts` 5/5 after Stage N updates) |
| `npx vitest run src/components/__tests__/geometry-toolbar-interactions.test.tsx` *(3×)* | **PASS (`3/3` consecutive runs)** | Run 1: `16.31s` (`3/3`) · Run 2: `15.52s` (`3/3`) · Run 3: `15.64s` (`3/3`) — zero flakiness |
| `cd frontend ; npm audit --omit=dev` | **PASS** | `found 0 vulnerabilities` |
| Backend targeted `pytest` *(9 test files)* | **PASS (`98 passed`)** | `test_simulation_sharing.py`, `test_learning_history_api.py`, `test_account_lifecycle_regression.py`, `test_admin_bulk_actions.py`, `test_admin_notifications_and_activation.py`, `test_auth_account_recovery.py`, `test_v28_admin_account.py`, `test_migration_drift.py`, `test_postgres_axo_history_migration.py` (`98 passed, 1 deselected`, `56.03s`) |
| `pytest -m postgres tests/test_postgres_integration.py -q` | **PASS (`3 passed`)** | Isolated PG integration passed (`25.11s`) without modifying live `algo-sim-db-1` |
| `audit_docs_information_architecture.py` | **PASS (exit `0`)** | 0 broken internal links, 0 secret leaks, 0 unclassified root docs, test reconciliation balanced |
| `freeze_evaluation_candidate.py --verify` | **PASS (exit `0`)** | `138` candidate system files match frozen hash `58c8d7b1bd90a605…` |
| `check_publication_safety.py --range origin/main..HEAD` + `cps.findings_in()` | **PASS (`0` violations)** | Range scan (`48` files, `0` violations) + working-tree bytes scan across `251` modified/untracked files (`0` violations) |

### 2.2 Live Playwright Mobile-First Matrix (`http://localhost:3000`, Chromium Headless)
Measured in [`matrix_results.json`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/scratch/matrix_results.json) (`analyzeRequestsCount = 0`, `consoleErrorCountNormalFlows = 0`, `consoleErrorCountWebglLossPhase = 0`, `pageErrorCount = 0`):
- **16 Viewports (`320×568` through `1920×1080`):** **16/16 PASS** (`0` horizontal overflows, `0` control collisions, `canvasWidth > 100 && canvasHeight > 100` on every size).
- **Zoom (`125%` from `1280×800`, `150%` from `1440×900`):** **2/2 PASS** (`0` overflow, `0` badge/toolbar collision).
- **Action Bar & Management Menu:** Sample shows `[Ghim]` only (`btn-sim-info` count `0`); Personal item shows `[Ghim, Đổi tên, Xóa]` (crimson only on `#btn-ws-manage-delete`); Rename syncs Sidebar + TabBar; Delete clears item, closes tab, and leaves `0` stale `.sb-problem-item.is-current` highlights.
- **Mobile Bottom Sheet & Drag Toolbar (`390×844`):** Canvas-first initial (`closed`), badge click -> `partial`, inner `.dock-scroll` scroll (`736 -> 140`) keeps `partial`, expand -> `expanded`, header pointer drag `partial -> expanded`, canvas orbit drag keeps `closed`, `844×390` landscape PASS, `prefers-reduced-motion: reduce` PASS, `#tb-drag-grip-collapsed` drag clamps within stage bounds, persists `sessionStorage["axo:toolbar-pos:v1"]` across reload, and resets on `dblclick`.
- **Fullscreen (`#stage-3d-box` `requestFullscreen()` on real click):** Granted in Chromium (`fullscreenElementActive: true`), Study Dock auto-collapsed (`dockCollapsedOnFullscreen: true`).
- **11 Public Catalog Samples Lifecycle:** **11/11 PASS** (`firstFrameMs` range `530ms`–`1483ms`, median rAF frame interval `16.7ms`, p95 `16.7ms`–`16.8ms`).
- **WebGL Recovery (`WEBGL_lose_context`):** Auto-restores across rounds 1–2 and renders `.geo3d-recovery-center-wrap .axo-viewer-recovery` on round 3 centered at `deltaCenterX = 0px, deltaCenterY = 0px` on both `1280×800` and `390×844`.

### 2.3 Visual Inspection Summary (Stage U1)
- **25 captured screenshots (`01`–`23`, `25`, `26`)** were opened and visually inspected via `read_file` with **0 layout overlaps, 0 clipped labels, and 0 Notion Light Mode regressions**.
- **Screenshot `#24` (`24-personal-library-saved.png`):** Intentionally **omitted (`PENDING_OWNER_DECISION / NOT_APPLICABLE`)** per Stage P5 / M3 rules.
- Full visual catalog & verdicts: [`SCREENSHOT_INDEX.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/SCREENSHOT_INDEX.md).

---

## 3. Honest Limitations & Untouched Boundaries

- **Emulated Mobile vs Physical Hardware:** Touch drag, pointercancel, viewport `320×568` / `390×844` / `844×390`, and safe-area layout were verified using **Chromium headless with Playwright touch emulation**, which is **not** a substitute for physical iOS Safari / Android Chrome hardware testing (particularly rubber-band bounce and Safari URL bar collapse dynamics).
- **Protected Paths & Environment Invariants Verified Untouched:**
  - `0` modifications to `backend/app/simulation/**`, `backend/app/ai/**`, `frontend/src/simulations/domains/semantic/**`, `frontend/src/data/advanced-geometry-samples.json`, `prior` reports (`admin-ui-polish`, `post-merge-cleanup-closure`, Stage D/K reports), or the 4 parallel research worktrees (`e9edbd969`, `38c6efbdb`, `c05c1c886`, `779d5f679`).
  - No `git commit`, `git merge`, `git push`, `git reset`, `git rebase`, live Resend sends, or live DB migrations performed.

---

## 4. Owner Acceptance Checkpoint (`P23 — OWNER ACCEPTANCE PENDING`)

Work pauses cleanly here for Owner inspection against live `http://localhost:3000`, screenshots, and [`PERSONAL_LIBRARY_DESIGN_PROPOSAL.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/PERSONAL_LIBRARY_DESIGN_PROPOSAL.md). Only after explicit Owner sign-off at `P23`:
- **`P24` (if authorized):** Live `algo-sim-db-1` backup + migration from `c7e3a1f9d2b4` to `e1b4c9d7a2f8`.
- **`P25` (if authorized):** Commit approved changes, push to `origin/main`, and verify production Vercel deployment (`https://hoclieu.tech`).
- **Separate Decision Needed:** Approve/revise [`PERSONAL_LIBRARY_DESIGN_PROPOSAL.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/PERSONAL_LIBRARY_DESIGN_PROPOSAL.md) before any authenticated Saved Library implementation starts.
