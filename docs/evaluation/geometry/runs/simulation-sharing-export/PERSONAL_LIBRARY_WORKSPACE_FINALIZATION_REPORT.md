# Personal Library & Workspace Finalization — Stage V–AB Acceptance Report

- **Campaign:** `simulation-sharing-export` (Stages **V–AB**: Personal Library & Workspace Finalization)
- **Baseline Commit:** `d5db916ebe3b5d919afa616beafeafb4c66497d2` (`main`, 0 new commits / merges / pushes executed)
- **Origin/Main Commit:** `eb46ce6492e4354e53b1b8cc526a3de67d6d02e7`
- **Live Frontend Application:** `http://localhost:3000` (HTTP `200` kept alive for Owner inspection)
- **Live DB Boundary:** `algo-sim-db-1` intentionally **untouched** at Alembic revision `c7e3a1f9d2b4` (migration `f2c9a4e8b1d3` on top of `e1b4c9d7a2f8` rehearsed exclusively in isolated SQLite & disposable PG16 containers)
- **Historical Frozen Candidate Boundary:** [`EVALUATION_CANDIDATE.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json) unmodified (`cache_version = "158"`, historical commit `b89193e60` verified via `--verify-historical`; does not claim live working tree inherits frozen candidate hashes)
- **Resend Quota Preserved:** `1/4` (`0` emails sent)
- **Subordinate Run Artifacts:**
  - [`PERSONAL_LIBRARY_INTEGRATION_REPORT.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/PERSONAL_LIBRARY_INTEGRATION_REPORT.md)
  - [`MOBILE_INTERACTION_VERIFICATION.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/MOBILE_INTERACTION_VERIFICATION.md)
  - [`SCREENSHOT_INDEX.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/SCREENSHOT_INDEX.md) (30 PNGs + 8 Playwright traces for Stages V–AB, plus preserved L–U / E–K indexes)
  - [`ACCEPTANCE_CONTRACT.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/ACCEPTANCE_CONTRACT.md)
  - [`PERSONAL_LIBRARY_DESIGN_PROPOSAL.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/PERSONAL_LIBRARY_DESIGN_PROPOSAL.md) (`DP-1..DP-5 PENDING OWNER DECISION`)
- **Historical Reports Preserved Untouched:**
  - [`SHARING_EXPORT_ACCEPTANCE_REPORT.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/SHARING_EXPORT_ACCEPTANCE_REPORT.md) (Stages A–D)
  - [`VISUAL_POLISH_ACCEPTANCE_REPORT.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/VISUAL_POLISH_ACCEPTANCE_REPORT.md) (Stages E–K)
  - [`WORKSPACE_MOBILE_REFINEMENT_REPORT.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/WORKSPACE_MOBILE_REFINEMENT_REPORT.md) (Stages L–U)
- **Physical Device Gate:** **`PHYSICAL_DEVICE_VERIFICATION — NOT RUN`** (verified only via headless Chromium touch emulation; Owner manual checklist in Section 7)
- **Overall Gate Verdict:** **`P23 — OWNER ACCEPTANCE PENDING`**

---

## 1. Stage V2 Discrepancy Provenance & Scope Reconciliation

Prior frozen reports (`SHARING_EXPORT_ACCEPTANCE_REPORT.md`, `VISUAL_POLISH_ACCEPTANCE_REPORT.md`, `WORKSPACE_MOBILE_REFINEMENT_REPORT.md`) remain byte-identical. Stage **V2** reconciled historical contradictions cleanly in [`ACCEPTANCE_CONTRACT.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/ACCEPTANCE_CONTRACT.md):

| Domain | Earlier Stage L–U State | Stage V–AB Refinement | Rationale & Continuity |
|---|---|---|---|
| **Construction Info Access** | Toggle `#btn-tb-study-dock` inside Geometry Toolbar (`N1`, `O`) | Removed `#btn-tb-study-dock` from Geometry Toolbar; unified into `#ws-more-menu` (`Hiện/Ẩn thông tin dựng hình`, shortcut `I`); mobile toolbar dots decoupled from `isStudyInfoOpen`; kept `#canvas-mobile-prob-badge` (`scrollTop = 0`) | Keeps Geometry Toolbar strictly for 3D scene controls while eliminating permanent mobile bottom opener chrome (`W2`) |
| **Shared View `/s/:shareId` More Menu** | `#btn-sim-more` hidden completely on `/s/:shareId` | `#btn-sim-more` rendered on `/s/:shareId` with strictly permitted recipient actions (`Lưu/Bỏ lưu vào thư viện`, `Hiện/Ẩn thông tin dựng hình`); zero rename/pin/delete/revoke controls | Enables students to bookmark teacher-shared lessons directly into their Personal Library without mutating creator state (`W3`, `X3`) |
| **Personal Library** | Gated in Stage P (`PERSONAL_LIBRARY_PENDING_OWNER_DECISION`; screenshot `#24` omitted) | Implemented full-stack Option A (`saved_simulations`, Alembic `f2c9a4e8b1d3`, `/api/library/saved*`, History LRU protection, `AuthGate` context preservation, Library `Bài mẫu` & `Đã lưu` tabs) | Verified in SQLite & disposable PG16 (`12` PG16 PNGs + `4` traces); `DP-1..DP-5` stay `PENDING OWNER DECISION` before live DB deployment (`P24`) |
| **Intentionally Unrestored UI** | Removed `#btn-sim-info`, quick-preview hover popup, PNG/PDF export triggers, 3rd Action Bar icon | Remain omitted (`V3`, `Y4`); exporter utilities & DejaVu fonts remain lazy-isolated in source | Preserves Notion Light Mode restraint and zero eager bundle overhead |

---

## 2. Executive Summary of Delivered Engineering Changes (Stages W–Z)

### 2.1 Stage W — Workspace & Sidebar Menus, Toolbar Cleanup & Menu-Scoped Shortcuts
- **Compact 2-Icon Action Bar & Unified Notion Menus (`W1`, `W3`):** Built shared helper utilities in [`management-menu-utils.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/management-menu-utils.tsx) shared across [`SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx) (`#ws-more-menu`) and [`LeftSidebar.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/LeftSidebar.tsx) (`#sb-problem-action-menu`): Notion Light Mode monochrome Lucide icons, zero divider hairlines, zero section headers, subtle right-aligned shortcut hints hidden cleanly on coarse touch-only devices, crimson hover/text styling reserved solely for `Xóa` (`#btn-ws-manage-delete` / `#btn-sb-manage-delete`), and `var(--shadow-elevated)` token elevation.
- **Toolbar Cleanup & Dot Decoupling (`W2`):** Removed `#btn-tb-study-dock` across desktop and mobile Tools menus; mobile collapsed pill indicators (`.tb-compact-3d-tag` / `#p-dot-xray`) now respond purely to active 3D tool overrides (`xray`, `showAxes`, custom params).
- **Menu-Scoped Keyboard Navigation (`W4`):** Added menu-open-and-focused keyboard handlers (`P` Ghim/Bỏ ghim, `R` Đổi tên, `S` Lưu/Bỏ lưu, `I` Hiện/Ẩn thông tin dựng hình, `Esc`, `ArrowUp`/`ArrowDown`, `Home`/`End`, `Enter`/`Space`, `Tab` dismissal) with strict guards rejecting `isComposing`, IME key `229`, input/textarea/contenteditable targets, modifier keys (`ctrl`/`meta`/`alt`), `repeat`, and open modal dialogs — with **zero keyboard shortcut bound to `Xóa`**.

### 2.2 Stage X — Personal Library Full-Stack Implementation & Lifecycle Integrity
- **ORM & Additive Migration (`f2c9a4e8b1d3`):** Created [`library_models.py`](file:///d:/Documents/projects/algo-sim/backend/app/persistence/library_models.py) (`SavedSimulation`) and [`f2c9a4e8b1d3_add_saved_simulations_table.py`](file:///d:/Documents/projects/algo-sim/backend/alembic/versions/f2c9a4e8b1d3_add_saved_simulations_table.py) (`down_revision = "e1b4c9d7a2f8"`), wired into [`db.py`](file:///d:/Documents/projects/algo-sim/backend/app/persistence/db.py) and [`alembic/env.py`](file:///d:/Documents/projects/algo-sim/backend/alembic/env.py).
- **Backend Service & API (`backend/app/library/`):** Added 11-entry public catalog allowlist ([`catalog.py`](file:///d:/Documents/projects/algo-sim/backend/app/library/catalog.py)), service logic ([`service.py`](file:///d:/Documents/projects/algo-sim/backend/app/library/service.py)), and `/api/library/saved*` FastAPI router ([`router.py`](file:///d:/Documents/projects/algo-sim/backend/app/library/router.py)), mounted in [`main.py`](file:///d:/Documents/projects/algo-sim/backend/app/main.py).
  - Enforces auth (`401`), ownership/IDOR isolation (`404`), owner spoofing rejection (`403`), configurable capacity `PERSONAL_LIBRARY_MAX_ITEMS` default `100` (`409 LIBRARY_LIMIT_REACHED`), idempotent duplicate saves via unique `(user_id, source_kind, source_ref)` + `FOR UPDATE` user lock, and `0` `/api/analyze` calls.
  - Solves 30-item History LRU eviction cleanly: `prune_unreferenced_history_lru` exempts `personal_history` rows still saved in `saved_simulations`, `GET /api/history` keeps `.limit(30)` (`accounts/router.py`), and unsave reclaims orphaned history rows beyond the 30-item cap returning `reclaimedHistoryCount`.
  - **DP-1 Revocation Privacy:** When creator revokes a share link or deletes the underlying history entry (`sharing/service.py`), `scrub_saved_references_for_revoked_shares` clears `title_snapshot` / snapshot title and marks saved cards unavailable (`isAvailable = false`, `"Liên kết đã bị thu hồi"`, open returns `410 SHARE_REVOKED`) while permitting `"Bỏ lưu"`.
  - **DP-2 Deletion Cascade & User Cleanup:** Deleting a saved personal problem prompts confirmation with linked save/share impact and removes associated `saved_simulations` and `shared_simulations` rows; admin single/bulk user deletion calls `delete_saved_simulations_for_user` leaving `0` orphan rows.
- **Frontend State & Library UI:** Implemented [`library.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/state/library.ts) (`usePersonalLibraryStore`), integrated dual-tab `Bài mẫu` (11 cards) and `Đã lưu` (guest sign-in CTA, authenticated empty state, search/filter, badge/unavailable cards, `"Bỏ lưu"`) in [`LibraryView.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/LibraryView.tsx), synchronized `AuthGate` return (`pendingAuthSave` in [`App.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/App.tsx) staying on `/s/:shareId` and completing auto-save), and handled delete warning flows in `LeftSidebar.tsx` / `SimulationWorkspace.tsx`.

### 2.3 Stage Y — Mobile Bottom Sheet, Empty State, DPR Grid & WebGL Resource Safety
- **Y1 Bottom Sheet Top-Alignment:** Opening active step via `#ws-more-menu` scrolls active row cleanly near top of `.dock-scroll`; opening via `#canvas-mobile-prob-badge` resets `scrollTop = 0` showing `ĐỀ BÀI`; manual scroll listener (`userManuallyScrolledSheetRef`) avoids fighting user scrolling.
- **Y2 Empty State Centering:** Desktop and mobile empty workspace (`"Chưa có mô phỏng"`) verified centered (`deltaX = 0`, `deltaY = 0`).
- **Y3 Uniform 1× / 2× DPR Background Grid:** Background grid renders uniform `28px 28px` pitch across both 1× and 2× DPR captures ([`07`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/finalization_screenshots/07-background-grid-dpr1-desktop.png), [`08`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/finalization_screenshots/08-background-grid-dpr2-retina.png)).
- **Z1 `netDay` Disposal & Pool Reuse:** [`scene3d-view.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/scene3d-view.tsx) disposes `netDay` (`rimSegMap`) cleanly across unmounts/switches and exposes pool metrics (`creations: 1, reuses: 31, discards: 0, maxConcurrentMounts: 1`, `heapDeltaBytes: 0` across 11 samples + 16 SPA switches).

---

## 3. Real Defects Caught & Fixed During Verification

| Defect Caught | Layer / Root Cause | Verified Fix Applied |
|---|---|---|
| **Zustand v5 SSR `getServerSnapshot`** | `zustand/esm/react.mjs` binds `api.getInitialState()` in `renderToString`, ignoring test `setState` overrides | Retained Node store/SSR checks in [`personal-library.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/state/__tests__/personal-library.test.tsx) and verified live authenticated `"Đã lưu"` state in Chromium (`stage_z3`) |
| **PG16 Parallel `POST /api/library/saved` Deadlock** | `async def api_save_simulation` ran synchronous `SELECT ... FOR UPDATE` directly on AnyIO event loop, blocking `get_caller` cleanup across 3 parallel requests | Extracted `async def _read_save_body` and converted `api_save_simulation` to sync `def` ([`backend/app/library/router.py`](file:///d:/Documents/projects/algo-sim/backend/app/library/router.py)); verified with 3 parallel requests on live PG16 |
| **Concurrent `POST /api/shares` SQLite Lock** | Same FastAPI anti-pattern (`async def api_create_share` doing sync DB writes) triggered `database is locked` under 4-thread `ThreadPoolExecutor` | Extracted `async def _read_share_body` and converted `api_create_share` to sync `def` ([`backend/app/sharing/router.py`](file:///d:/Documents/projects/algo-sim/backend/app/sharing/router.py)); full union + standalone sharing test now PASS |
| **ARIA Disabled Inheritance on Unavailable Card** | `aria-disabled="true"` on `<article class="lib-card is-unavailable">` inherited to child `<button>` `"Bỏ lưu"`, blocking assistive click | Removed `aria-disabled="true"` from non-interactive `<article>` in [`LibraryView.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/LibraryView.tsx) |
| **Library Samples Panel Spacing Collapse** | `#library-samples-panel` lacked `flex-direction: column; gap: 24px`, causing filter bar margins to hug toolbar | Added `#library-samples-panel, #library-saved-panel` flex column gap (`global.css`); visually verified fixed [`12`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/finalization_screenshots/12-library-samples-tab-11-cards.png) |
| **Popover Shadow Token & Step Scroll Regex** | Full Vitest caught 3 literal `box-shadow` values in [`global.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/global.css) (`tokens.test.ts`) and expanded comment pushing deps past `{0,1600}` (`construction-step-editor.test.tsx:1204`) | Switched `.ws-more-menu`, `.sb-filter-popover`, `.sb-action-menu-popover` to `var(--shadow-elevated)` and compacted `lastStepScrollContextRef` effect in [`SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx) |
| **Stale Hardcoded Alembic Head in Old Migrations Tests** | `test_database_safety_closure.py` & `test_postgres_axo_history_migration.py` hardcoded prior head `"c7e3a1f9d2b4"` instead of resolving current script head (`f2c9a4e8b1d3`) | Updated both tests to discover Alembic script/`alembic_version` head dynamically and verify `shared_simulations` + `saved_simulations` (`203` SQLite + `5` PG16 PASS) |

---

## 4. Stage AA5 Verification Summary (Exact Observed Runs After Final Edits)

### 4.1 Frontend Build, Suite & Security Audit
| Check Command | Exact Result | Key Observations |
|---|---|---|
| `cd frontend ; npx tsc -b && npm run build` | **PASS (exit `0`, `4.99s`)** | `140` modules transformed; `dist/index.html` (`0.94 kB`) contains **`0` eager Three/PDF preloads**; initial entry `index-BgQbBrh9.js` (`518.95 kB` / gzip `150.81 kB`); `vendor-three-DHULwKLh.js` (`568.24 kB`), `pdf-AVAxhmeW.js` (`501.34 kB`), `pdf.worker.min-CIqJB0yW.mjs` (`1,271.92 kB`), `SimulationWorkspace--h-leK44.js` (`915.93 kB`) |
| `cd frontend ; npx vitest run --maxWorkers=2` | **PASS (`207/207` files, `2,382/2,382` tests, `113.16s`)** | `0` failed, `0` skipped; includes `personal-library.test.tsx` (`3`), `management-menu-shortcuts.test.tsx` (`2`), `tokens.test.ts` (`15`), `construction-step-editor.test.tsx` (`26`), `code-index-sync.test.ts` (`3`) |
| `npx vitest run src/components/__tests__/geometry-toolbar-interactions.test.tsx` *(3× sequential)* | **PASS (`3/3` consecutive runs)** | Run 1: `12.65s` (`3/3`) · Run 2: `12.25s` (`3/3`) · Run 3: `12.13s` (`3/3`) |
| `cd frontend ; npm audit --omit=dev` | **PASS (exit `0`)** | `found 0 vulnerabilities` |

### 4.2 Backend Coverage Reconciliation (`114` / `159` / `98` / Current Union `203 + 5`)
| Campaign Checkpoint | Command Scope | Exact Count | Delta Explained |
|---|---|---|---|
| Stages A–D (`SHARING_EXPORT`) | Focused sharing/auth/history slice | `114 passed` | Baseline prior to Stage F–S expansions |
| Stages E–K (`VISUAL_POLISH`) | Expanded regression batch | `159 passed` | Included broader auth/admin tests |
| Stages L–U (`WORKSPACE_MOBILE`) | Targeted 9-file slice (`test_simulation_sharing`, `test_learning_history_api`, `test_account_lifecycle_regression`, admin/auth/migration) | `98 passed, 1 deselected` (`+3 -m postgres`) | Excludes standalone KDF/guest/ledger/db-safety tests to isolate Stage S regressions |
| **Stages V–AB (Current Union)** | **17 files sequentially:** `test_auth_api`, `test_auth_account_recovery`, `test_auth_otp_security`, `test_account_lifecycle_regression`, `test_admin_bulk_actions`, `test_admin_notifications_and_activation`, `test_v28_admin_account`, `test_analysis_usage_ledger`, `test_guest_trial`, `test_kdf_cost`, `test_learning_history_api`, `test_simulation_sharing`, `test_migration_drift`, `test_deployment_security`, `test_db_ownership`, `test_database_safety_closure`, `test_personal_library` | **`203 passed, 1 deselected` (`118.47s`)** | Deselected item is `@pytest.mark.postgres` in `test_database_safety_closure.py`, executed directly below |
| **Stages V–AB (`-m postgres` Isolated PG16)** | `pytest -m postgres tests/test_postgres_integration.py tests/test_postgres_axo_history_migration.py tests/test_database_safety_closure.py -q` | **`5 passed, 9 deselected` (`50.03s`)** | Covers throwaway PG16 containers only (`live algo-sim-db-1` untouched); tests non-PG items cleanly deselected by `-m postgres` |

### 4.3 Live PG16 & Playwright End-to-End Suites (`Z1`, `Z3`, `AA`)
- **Stage Z3 Disposable PG16 Alembic + Real Browser->FastAPI->PG16->Browser E2E ([`stage_z3_results.json`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/scratch/stage_z3_results.json)):**
  - Alembic cycle on disposable `algo-sim-z3-pg16`: `upgrade head` (`f2c9a4e8b1d3`) -> `check` (`0` drift) -> `downgrade e1b4c9d7a2f8` -> `upgrade head` -> `check` (`0` drift).
  - Pass A (`cap=100`): Mobile guest `/s/:shareId` (`#ws-more-menu`: Save + Study Info only) -> `AuthGateModal` -> login staying on `/s/:shareId` -> auto-save toast -> Library `"Đã lưu"` -> F5 -> logout -> fresh `BrowserContext` reopen -> unsave -> 3 parallel `POST /api/library/saved` concurrency dedup -> >30-item LRU (`32` newer items, `GET /api/history` length `30` without Problem A, reopen Problem A from `"Đã lưu"` with `0` `/api/analyze`, unsave `reclaimedHistoryCount = 1`, remaining student rows `29`) -> IDOR `404` & spoofing `403` -> Teacher revoke (`410 SHARE_REVOKED`, DP-1 tombstone + `"Bỏ lưu"`) -> DP-2 delete warning modal + cascade (`0` saved/shares/history rows) -> Admin S3 (`22`/`95` persisted across F5, duplicate `400`, invalid `400`, Admin delete User C -> `0` orphan rows).
  - Pass B (`PERSONAL_LIBRARY_MAX_ITEMS=2`): 3rd save returned HTTP `409 LIBRARY_LIMIT_REACHED` + toast `"Thư viện đã đạt giới hạn lưu"`.
  - Monitors: `pageErrors: []`, `analyzeCalls: []`, `server5xx: []`; live `algo-sim-db-1` untouched at `c7e3a1f9d2b4`.
- **Stage Z1 & AA Playwright Matrix (`http://localhost:3000`, [`stage_z1_aa_results.json`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/scratch/stage_z1_aa_results.json)):**
  - `16/16` viewports (`320×568`..`1920×1080`) PASS (`docOverflow: false`, `barInView: true`), zoom `150%` PASS (`29`), menu-scoped keyboard shortcuts PASS (`stageWMenuAndShortcuts: "PASSED"`), Y1 Bottom Sheet scroll (`scrollTop: 453`, badge `scrollTop <= 2`), Y2 Empty Center (`deltaX: 0, deltaY: 0`), Y3 Grid `28px 28px` across 1× & 2× DPR, Z1 timed soak `51110ms` across `11` samples + `16` extra SPA switches (`creations: 1, reuses: 31, discards: 0, maxConcurrentMounts: 1, heapDeltaBytes: 0`, `webglRecovery.supported: true, frameSeq: 1, settled: true`), `pageErrors: []`, `analyzeCalls: []`.
- **Visual Inspection:** All **30 PNGs (`01`..`30`)** + post-CSS-fix updates (`02`, `03`, `24`) opened and verified via `read_file`; **8 Playwright traces (`trace-01`..`trace-08`)** indexed in [`SCREENSHOT_INDEX.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/SCREENSHOT_INDEX.md).

### 4.4 Governance & Publication Safety Audits
- `audit_docs_information_architecture.py`: **PASS (exit `0`)** — `0` broken links, `0` stale `CODE_INDEX.md` paths, `0` secret leaks, `0` unclassified root docs.
- `freeze_evaluation_candidate.py --verify-historical`: **PASS (exit `0`)** — Historical candidate at `b89193e60` intact (`138` files, `58c8d7b1bd90a605…`, `git_head_provenance=True`; explicitly scoped to historical snapshot only).
- `check_publication_safety.py --range origin/main..HEAD` + working-tree `findings_in()` scan: **PASS (`0` violations)** across range (`48` blobs, `2` commit messages) and all working-tree modified/untracked files.

---

## 5. Policy Decisions Pending Owner Sign-Off (`DP-1..DP-5`)

Implemented defaults follow [`PERSONAL_LIBRARY_DESIGN_PROPOSAL.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/PERSONAL_LIBRARY_DESIGN_PROPOSAL.md) and remain **`PENDING OWNER DECISION`** prior to `P24` live DB migration:

1. **DP-1 — Share Link Revocation Privacy:** Implemented default scrubs creator title/snapshot and shows unavailable tombstone (`"Liên kết đã bị thu hồi"`) permitting `"Bỏ lưu"`.
2. **DP-2 — Personal Problem Deletion Cascade:** Implemented default warns user and deletes linked `saved_simulations` + revokes `shared_simulations`.
3. **DP-3 — History 30-Item LRU Exemption:** Implemented default exempts referenced `personal_history` rows in DB, keeps `GET /api/history` `.limit(30)`, and reclaims orphaned rows upon unsave.
4. **DP-4 — Personal Library Capacity:** Configurable `PERSONAL_LIBRARY_MAX_ITEMS` defaulting to `100` (`409 LIBRARY_LIMIT_REACHED` tested with both `100` and `2`).
5. **DP-5 — Live DB Cutover Timing (`P24`):** Applying Alembic `e1b4c9d7a2f8` + `f2c9a4e8b1d3` onto live `algo-sim-db-1` (`c7e3a1f9d2b4`) requires explicit Owner approval after `P23`.

---

## 6. Live Database vs Isolated PG16 Boundary & Protected Invariants

- **Localhost (`algo-sim-db-1`):** Untouched at `c7e3a1f9d2b4`. Calling `/api/library/saved*` against an unmigrated DB intentionally fails closed (`HTTP 503 LIBRARY_UNAVAILABLE`) with zero fake `localStorage` saved library.
- **Protected Paths & Worktrees:** `0` changes to `backend/app/simulation/**`, `backend/app/ai/**`, `frontend/src/simulations/domains/semantic/**`, `frontend/src/data/advanced-geometry-samples.json`, `EVALUATION_CANDIDATE.json`, prior frozen reports, or the 4 parallel research worktrees (`e9edbd969`, `38c6efbdb`, `c05c1c886`, `a202b79bd`).
- **Git & Release Discipline:** `0` `git commit`, `git merge`, `git push`, `git reset`, `git rebase`, or Vercel deploys executed.

---

## 7. Owner Physical-Device Manual Verification Checklist (`PHYSICAL_DEVICE_VERIFICATION — NOT RUN`)

Playwright Chrome touch emulation cannot verify OS compositor quirks on real hardware. Before `P24`/`P25`, Owner verification on physical iOS Safari & Android Chrome should confirm:
1. Opening Bottom Sheet via `#canvas-mobile-prob-badge` shows `ĐỀ BÀI` cleanly at top without iOS rubber-band bounce hiding the header.
2. Dragging `.dock-scroll` on iOS Safari / Android Chrome scrolls steps smoothly without triggering dynamic Safari URL bar jank or sheet collapse.
3. Opening `#btn-sim-more` on touch screen hides keyboard hints cleanly (`pointer: coarse`) and dismisses cleanly on outside tap.
4. Dragging the floating mobile toolbar (`#tb-drag-grip-collapsed`) avoids OS bottom home indicator / safe-area insets.
5. Opening a `/s/:shareId` link on a logged-out mobile browser -> Save -> Login returns cleanly to `/s/:shareId` and completes saving to `"Đã lưu"`.

---

**GATE STATUS:** **`P23 — OWNER ACCEPTANCE PENDING`** — Implementation, isolated PG16 E2E, Playwright UI/soak verification, sequential regressions, Docs IA, and Publication Safety are complete. Awaiting Owner review before `P24` (live DB migration) and `P25` (git commit/push & production release).
