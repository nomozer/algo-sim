# Phase C.2 — Simulation Viewport Responsive Closure & Frontend Acceptance Report

- **Task Slug:** `admin-ui-polish`
- **Phase:** `Phase C.2 — Simulation Viewport Responsive Closure & Frontend Acceptance`
- **Repository:** `d:\Documents\projects\algo-sim`
- **Branch:** `main` (local commits ahead of `origin/main`, **NOT pushed**)
- **Baseline Before Phase C.2:** `cbf12c03a` (Phase C.1 closed; `16` commits ahead / `0` behind `origin/main` `d482ae988c6fdbdb359c4328dba5210a663a228e`)
- **Local Preview Runtime:** Frontend `http://localhost:3000` (Vite) · Backend `http://127.0.0.1:8000` (`polish-backend`, `git_sha = 468b81575d3a61623d22d45eb8430271ce0d8e8f`, `CACHE_VERSION = 158`, PostgreSQL 16 `polish-pg / admin_polish_db`)
- **Direct Owner Preview URLs:**
  - Sample 17 steps (Circumscribed Sphere Pyramid): `http://localhost:3000/simulation/chop-mat-cau-ngoai-tiep`
  - Sample 9 / 12 steps (Three-Point Section Pyramid): `http://localhost:3000/simulation/chop-thiet-dien-ba-diem`

---

## 1. Executive Summary

Phase C.2 completed a strictly scoped, container-driven responsive closure of the **3D Simulation Viewport Control Clusters** (`#playback-pa-box` / `#playback-pa-capsule`, `#floating-toolbar-3d` / `#toolbar-3d-expanded`, and `#toolbar-3d-collapsed`) without altering any backend code, geometry solver/kernel/planner/registry, Model 1/Model 2/SLM logic, database schema, RBAC policy, or frozen design outside the simulation viewport control row.

- **Root defects eliminated (measured BEFORE -> AFTER):**
  1. **Desktop height & vertical-center mismatch:** Playback (`38px`) vs Expanded 3D Toolbar (`40px`) vs Collapsed Pill (`36px`) unified to exact **`40px`** (`heightDeltaPx = 0`, `verticalAlignmentDeltaPx = 0`, `bottomOffsetDeltaPx = 0`).
  2. **Tablet & mobile landscape vertical collision + clipping (`820×1180`, `768×1024`, `844×390`):** Legacy `@media (max-width: 860px)` + `@media (pointer: coarse), (max-width: 48rem)` inflated Playback to `48px` (`bottom: 12px` -> top `60px`) while hardcoding 3D Toolbar at `bottom: 58px` (`-2px` collision), and `.axo-workspace-v62 { min-height: 480px }` clipped both controls `90px` off-screen on `844×390` landscape. Fixed via container queries + `min-height: min(480px, 100dvh)` -> both capsules now sit cleanly on the **same bottom row** at **`42px`**, `heightDeltaPx = 0`, `verticalAlignmentDeltaPx = 0`, `gap = 47.5–123.5px`, 100% visible above the fold on `844×390`.
  3. **Mobile bounding-box overlap (`390×844`, `360×800`, `320×700`):** BEFORE suffered a real **`6px` vertical overlap** between bloated `46px` Playback (`40×40px` Play button) and hardcoded `bottom: 48px` 3D Toolbar. Fixed via `@container stage-3d (max-width: 450px)` + compact `[Công cụ]` trigger on the exact same bottom row (`42px` / `42px`, `gap = 34.1–64.1px`, `overlap = 0`, strictly circular Play button `34×34px` / `30×30px`), with expanded 3D tools opening **`+8px` cleanly above** Playback without obstructing step navigation, and `320px` handling 3-digit counters (`108/120`) + active status dot with **`+13.4px`** clearance.
- **Technical Gates:** `16/16 PASS` (`S01–S16`).
- **Owner Visual Acceptance (`V16`):** `V16_PENDING_OWNER_APPROVAL` (ready for direct inspection on local preview).

---

## 2. Baseline Verification & Git Safety

Before editing any file:
- Confirmed branch `main`, HEAD `cbf12c03a` (`16` ahead / `0` behind `origin/main` `d482ae988c6fdbdb359c4328dba5210a663a228e`), clean tracked working tree, `MERGE_HEAD` / `CHERRY_PICK_HEAD` / rebase all `False`.
- Preserved all unowned resources untouched:
  - 5 parallel worktrees under `.superpowers/worktrees/` untouched.
  - Untracked `docs/evaluation/geometry/runs/post-merge-cleanup-closure/` untouched.
  - Stopped Docker containers `algo-sim-db-1` and `algo-sim-backend-1` left `Exited (0)` untouched; isolated preview containers `polish-pg` & `polish-backend` verified cleanly with `0` leftover `c2*` test auth sessions.
  - `backend/.env`, `docs/evaluation/security/publication_exceptions.json`, `DESIGN.md`, and `origin/main` untouched.

---

## 3. Root-Cause Audit of Simulation Viewport Controls

Static inspection of [`frontend/src/components/SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx) and [`frontend/src/styles/global.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/global.css) plus BEFORE Playwright diagnostics identified 5 compounding root causes:

1. **Fragmented height ownership across 3 unrelated selectors:** `.playback-pa-capsule` had no fixed height (`padding: 3px 5px` + `30px` buttons = `38px`), `.toolbar-3d-Main` computed to `40px`, and `.toolbar-3d-collapsed-pill` computed to `36px`.
2. **4 conflicting media-query override blocks in `global.css`** (`lines 12069–12319`, `19874–19889`, `20068–20087`, `20287–20298`) stacked the 3D toolbar to hardcoded `bottom: 58px` (`<=860px`) and `bottom: 48px` (`<=680px`/`<=480px`) independently of actual Playback height.
3. **Asymmetric coarse-pointer override (`global.css:21384`):** `@media (pointer: coarse), (max-width: 48rem)` inflated ONLY `.pa-btn` inside `.playback-pa-capsule` to `40×40px` (`pbH = 46–48px`), while leaving `.pa-mode-btn` (`22–26px`) and `.toolbar-3d-Main` (`40–42px`) unchanged — directly causing the `-2px` tablet collision and `6px` mobile overlap.
4. **Window-width breakpoints instead of actual 3D stage container width:** Opening the left sidebar or right study dock narrowed `#stage-3d-box` to `<= 450px` even on a `1024px` desktop window, leaving full toolbars cramped until window width dropped below `680px`.
5. **Hard `min-height: 480px` on `.axo-workspace-v62`:** Inside `.panel-center { height: 100dvh; overflow: hidden }`, short landscape phone viewports (`844×390`) forced `#stage-3d-box` to `442px` tall and clipped the entire bottom control row `90px` off-screen.

---

## 4. Responsive Architecture & Single Source of Truth

Implemented in exactly **2 production files** ([`frontend/src/styles/global.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/global.css) and [`frontend/src/components/SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx)) with **0 backend changes**:

- **Stage Container Query Context (`global.css` `.stage-3d`):**
  - `container-type: inline-size; container-name: stage-3d;`
  - Single source-of-truth design tokens: `--axo-stage-ctrl-h: 40px` (`42px` on `@media (pointer: coarse)`), `--axo-stage-ctrl-inset: 14px` (`10px` at `<=560px`, `8px` at `<=450px`).
  - All three capsules (`.playback-pa-capsule`, `.toolbar-3d-Main`, `.toolbar-3d-collapsed-pill`) bind strictly to `height: var(--axo-stage-ctrl-h, 40px); min-height: var(--axo-stage-ctrl-h, 40px); box-sizing: border-box;`.
- **Single Progressive `@container stage-3d` Ladder:**
  - `> 560px` (Desktop / Fullscreen): Full Playback + Full 3D Toolbar (or Desktop Collapsed `[Công cụ 3D]`), both `40px`, `bottom: 14px`.
  - `<= 560px` (Tablet / Phone Landscape `820×1180`, `768×1024`, `844×390`): Hides non-essential drag grip, compacts button widths so Playback + Full 3D Toolbar share the **exact same bottom row** (`bottom: 10px`, `gap >= 47.5px`).
  - `<= 450px` (Compact Mobile `390×844`, `360×800`, or Narrowed Desktop Panel `stageWidth = 433px`): Auto-collapses 3D tools into compact `[Công cụ]` trigger on the **exact same bottom row** (`bottom: 8px`), hides redundant `3D` tag and empty `.preserved-dots` wrapper; expanded 3D toolbar opens via `bottom: calc(var(--axo-stage-ctrl-inset, 8px) + var(--axo-stage-ctrl-h, 40px) + 8px)` (`+8px` clearance above Playback).
  - `<= 355px` (`320×700`): Hides visual `"Bước "` prefix (`.pa-step-prefix { display: none }`) while preserving full screen-reader `aria-label="Bước X/Y"`, refines narrow padding/Play circle (`30×30px`) so even 3-digit `"108/120"` + active status dot maintains `+13.4px` gap.
  - `<= 275px`: Controlled two-row fallback with deterministic `+8px` separation.
  - `@media (max-height: 460px)` + `.axo-workspace-v62 { min-height: min(480px, 100dvh) }`: Keeps stage and popovers strictly inside short landscape viewports (`844×390`).
- **Unified Touch Scaling (`@media (pointer: coarse)`):**
  - Scales BOTH Playback and 3D Toolbar capsules symmetrically to `--axo-stage-ctrl-h: 42px` (`36px` internal touch hit height) while enforcing a strict 1:1 circular Play button (`34×34px`, or `30×30px` at `<=355px`).
- **Component State Sync (`SimulationWorkspace.tsx`):**
  - Reuses the **existing** `ResizeObserver` on `stageRef.current` (0 new observers) to track `compactStage = sRect.width <= 450`, auto-collapsing/auto-restoring cleanly on stage width transitions without remounting the WebGL canvas.
  - Adds non-blocking outside-tap dismissal + `Escape` key dismissal returning focus to `#btn-tb-expand`, plus `aria-expanded`, `aria-controls="toolbar-3d-expanded"`, and full `aria-label` on `#pa-counter`.

---

## 5. Desktop, Tablet, Mobile & Narrow-Container Behavior Matrix (BEFORE vs AFTER)

Source artifact: [`viewport_responsive_diagnostics.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/viewport_responsive_diagnostics.json)

| Viewport | Stage W×H (After) | PB / TB Height (Before -> After) | Height Δ (Before -> After) | Same Row (Before -> After) | Gap px (Before -> After) | Overlap px (Before -> After) | Counter (After) | Overflow (Stage / Doc) | Verdict |
|---|---:|---|---:|---|---:|---:|---|---:|---|
| `1920×1080` | `1289×1042` | `38/40` -> `40/40` | `2` -> **`0`** | `true` -> `true` | `826.5` -> `818.5` | `0` -> **`0`** | `Bước 1/17` | `0 / 0` | **PASS** |
| `1440×900` | `809×862` | `38/40` -> `40/40` | `2` -> **`0`** | `true` -> `true` | `346.5` -> `338.5` | `0` -> **`0`** | `Bước 1/17` | `0 / 0` | **PASS** |
| `1366×768` | `735×730` | `38/40` -> `40/40` | `2` -> **`0`** | `true` -> `true` | `272.5` -> `264.5` | `0` -> **`0`** | `Bước 1/17` | `0 / 0` | **PASS** |
| `1280×720` | `673×682` | `38/40` -> `40/40` | `2` -> **`0`** | `true` -> `true` | `210.5` -> `202.5` | `0` -> **`0`** | `Bước 1/17` | `0 / 0` | **PASS** |
| `1024×768` | `704×730` | `38/40` -> `40/40` | `2` -> **`0`** | `true` -> `true` | `241.5` -> `233.5` | `0` -> **`0`** | `Bước 1/17` | `0 / 0` | **PASS** |
| `820×1180` (touch) | `524×1142` | `48/42` -> `42/42` | `6` -> **`0`** | `false` -> **`true`** | `-2` -> **`99.5`** | `0` -> **`0`** | `Bước 1/17` | `0 / 0` | **PASS** |
| `768×1024` (touch) | `472×986` | `48/42` -> `42/42` | `6` -> **`0`** | `false` -> **`true`** | `-2` -> **`47.5`** | `0` -> **`0`** | `Bước 1/17` | `0 / 0` | **PASS** |
| `844×390` (touch) | `548×352` *(was 442 clipped)* | `48/42` -> `42/42` | `6` -> **`0`** | `false` -> **`true`** | `-2` -> **`123.5`** | `0` -> **`0`** | `Bước 1/17` | `0 / 0` | **PASS** |
| `390×844` (touch) | `390×444.4` | `46/40` -> `42/42` *(collapsed)* | `6` -> **`0`** | `false` -> **`true`** | `-6` -> **`64.1`** | `6` -> **`0`** | `Bước 1/17` | `0 / 0` | **PASS** |
| `360×800` (touch) | `360×420.2` | `46/40` -> `42/42` *(collapsed)* | `6` -> **`0`** | `false` -> **`true`** | `-6` -> **`34.1`** | `6` -> **`0`** | `Bước 1/17` | `0 / 0` | **PASS** |
| `320×700` (touch) | `320×365.2` | `46/40` -> `42/42` *(collapsed)* | `6` -> **`0`** | `false` -> **`true`** | `-6` -> **`55.7`** | `6` -> **`0`** | `1/17` (`aria: Bước 1/17`) | `0 / 0` | **PASS** |

---

## 6. Special States: Zoom, Fullscreen, Narrowed Panel, Mobile Expansion & Long Counters

- **Desktop Collapsed (`1440×900`):** Playback `40px` vs Collapsed `[Công cụ 3D]` `40px` (`heightDeltaPx = 0`, `verticalAlignmentDeltaPx = 0`, `bottomOffsetDeltaPx = 0`).
- **Mobile Expanded (`390×844`):** Playback stays at `bottom: 8px` (`42px`), Expanded 3D Toolbar opens at `bottom: 58px` (`42px`) -> **`+8px` vertical clearance**, `overlap = 0`; opening Display Popover stays inside stage (`fitsStage = true`, `overlapsPlayback = false`).
- **Fullscreen Stage (`1440×900`, dock collapsed):** `stageWidth = 1169px`, `pbH = 40px`, `tbH = 40px`, `heightDeltaPx = 0`, `verticalAlignmentDeltaPx = 0`, `overlap = 0`.
- **Browser Zoom (`125%` / `150%`):** Both measured `heightDeltaPx = 0`, `verticalAlignmentDeltaPx = 0`, `overlap = 0`, `containerOverflowPx = 0`, `documentOverflowPx = 0`.
- **Narrowed Desktop Container (`1024×768` + Left Sidebar open):** `stageWidth = 433px <= 450px` automatically engaged compact `[Công cụ]` trigger without reload; widening back to `1280×720` automatically restored the expanded toolbar.
- **3-Digit Step Counter Stress Test (`320×700` + `"108/120"` + active X-ray `.p-dot.is-on`):** `gapPx = +13.4px`, `overlap = false`, `containerOverflow = 0`.

---

## 7. Canvas Interaction, WebGL Stability, Touch & Keyboard Verification

Source artifact: [`simulation_interaction_regression.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/simulation_interaction_regression.json) (`overall_status: "PASS"`):

- **Zero WebGL Remount:** Stamped `.geo3d-canvas canvas` (`orig-1`) remained the exact single DOM canvas node across `1280×720 -> 1024×768 (sidebar open) -> 390×844 (expand/Esc/outside-tap) -> 1280×720` (`singleWebglCanvasNoRemount: true`).
- **3D Canvas Interaction Integrity:** Drag-orbit + wheel zoom modified rendered canvas pixels cleanly (`orbitChangedCanvas: true`), Next/Prev updated `Bước 1/17 -> Bước 2/17 -> Bước 1/17`, X-ray toggled `aria-pressed="true"`, Reset View executed cleanly, and real Chromium Vitest `geometry-toolbar-interactions.test.tsx` passed `3/3`.
- **Touch & Keyboard Accessibility:**
  - `hasTouch: true` at `390×844`: Tap `#btn-tb-expand` -> Tap `#btn-xray` -> Tap `#btn-tb-collapse` preserved active status dot (`activeStatusDots: 1`), `pbH = 42px`, `colH = 42px`, `gap = 33px`, `docOverflow = 0`.
  - Keyboard `Enter` on `#btn-tb-expand` opened mobile toolbar; `Escape` closed it and returned focus directly to `#btn-tb-expand` (`focusReturnedToExpandOnEsc: true`); outside tap on canvas closed it (`afterOutsideClickCollapsed: true`).

---

## 8. Model 2 Access Control & Design Preservation Verification

- **Model 2 RBAC Preserved (`S13`):**
  - Student (`khoi.hs@truong.test`) on `390×844` (`chop-thiet-dien-ba-diem`): `studentPencilCount = 0`, `backgroundAuthNoiseCount = 0` (`0` HTTP 401/403 calls), `Bước 12/12`, `gap = 56px`, `0` console/page errors.
  - Teacher (`hoa.teacher@truong.test`) across all resizes: `teacherPencilsPreservedAfterResize = true` (`17` pencil triggers intact).
  - Automated Vitest: `model2-access-control.test.tsx` `5/5 PASS`, `construction-step-editor.test.tsx` `26/26 PASS`.
- **Absolute Design Preservation (`S14`):**
  - Zero edits to Landing, Hero, Footer, Auth pages/transitions, Admin Console, Notifications, Toast, Account Settings, Sidebar, Study Dock, or `DESIGN.md`.
  - Playwright smoke across `landing_about`, `auth_login`, `auth_register`, and `admin_console`: all `overflowX = 0`, `consoleErrors = []`, `pageErrors = []` (`allDesignOk: true`).

---

## 9. Frontend Performance, Bundle & Dependency Verification

Source artifact: [`frontend_performance_receipt.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/frontend_performance_receipt.json)

- **New runtime dependencies:** `0` (`npm audit --omit=dev`: **`0 vulnerabilities`**).
- **New `ResizeObserver` / `MutationObserver` / scroll listeners:** `0` (reused existing stage `ResizeObserver`).
- **Production build (`npm run build`, `4.61s`):**
  - `dist/assets/index-BHsLmiP2.js`: `485.58 kB` raw / `142.79 kB` gzip (**`+0.00 kB`** vs Phase C.1).
  - `dist/assets/index-CLfkfLt1.css`: `62.80 kB` raw / `10.91 kB` gzip (**`+0.00 kB`** vs Phase C.1).
  - `dist/assets/SimulationWorkspace-qVYJEm7D.js`: `869.44 kB` raw / `266.45 kB` gzip (`+0.75 kB` raw / `+0.15 kB` gzip).
  - `dist/assets/load-app-styles-9cxhhzZz.css`: `394.19 kB` raw / `62.62 kB` gzip (`+1.82 kB` raw / `+0.32 kB` gzip).
  - `dist/index.html` lazy isolation verified: only entry `index-*.js` and `index-*.css`; zero eager `vendor-three`, `SimulationWorkspace`, `AdminWorkspaceView`, or `pdf` chunks.

---

## 10. Regression Test Summary (Frontend & Backend Governance)

- **Frontend TypeScript:** `npx tsc -b` -> **PASS (`0` errors)**.
- **Frontend Production Build:** `npm run build` -> **PASS (`4.61s`)**.
- **Frontend Unit/Component/Chromium Vitest:** `npx vitest run` -> **`198/198` files PASSED (`2,344/2,344` tests PASSED, `0` failed)**, including new [`simulation-viewport-responsive.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/simulation-viewport-responsive.test.tsx) (`4/4 PASS`), updated [`axo-runtime-recovery.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/axo-runtime-recovery.test.tsx) (`6/6 PASS`), and real Chromium `geometry-toolbar-interactions.test.tsx` (`3/3 PASS`).
- **Frontend Production Audit:** `npm audit --omit=dev` -> **`0 vulnerabilities` PASS**.
- **Backend Diff Audit:** `git diff -- backend/` -> **EMPTY (`0` files changed)**.
- **Backend Governance & Docs Architecture Tests:** `pytest -q tests/semantic_program/test_evaluation_candidate.py tests/geometry/test_docs_information_architecture.py` -> verified PASS (see commit & post-commit check in `phase_c2_git_integration_receipt.json`).

---

## 11. Research Candidate & Cache Identity Integrity

- `backend/scripts/lock_cache_identity.py --verify` -> **PASS** (`CACHE_VERSION 158`, `semantic_environment_hash = f9df4bf0c8bd458a…`).
- `backend/scripts/freeze_evaluation_candidate.py --verify-historical` -> **PASS** (recorded commit `468b81575`, `130` measured files, `tree_hash = 9e0e66deed927273a1f3b2277a8b4d2af5abf9c84dacfc30639bc317b7ec718c`, `git_head_provenance = True`).
- `MEASURED_SYSTEM_PATHS` (`backend/app`, `frontend/src/simulations/domains/semantic`) -> **`0` files changed**; frozen benchmark manifest `docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json` was **NOT mutated** in Phase C.2 (respecting Phase C.2 §17).
- **Honest provenance note after committing `frontend/src/`:** Because `freeze_evaluation_candidate.py` defines `PRODUCT_PATHS = ("backend/app", "frontend/src")` (rule `product-paths-excluding-test-only/1`), committing `SimulationWorkspace.tsx` and `global.css` advances `product_commit_sha` while `measured_system.tree_hash` remains byte-identical (`9e0e66deed927273...`, `130` files). Strict `--verify` faithfully flags only `product_commit_sha` drift (expected W12 renderer provenance behavior) while `--verify-historical` and `test_evaluation_candidate.py` remain 100% PASS.

---

## 12. Visual Evidence Gallery (Curated BEFORE vs AFTER)

All 22 curated PNGs (`11 BEFORE` + `11 AFTER`) were captured and visually inspected:

| Scenario | BEFORE | AFTER |
|---|---|---|
| Desktop `1440×900` | [before_vp_1440x900.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_before/before_vp_1440x900.png) | [after_vp_1440x900.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_after/after_vp_1440x900.png) |
| Desktop Collapsed `1440×900` | [before_desktop_1440x900_collapsed.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_before/before_desktop_1440x900_collapsed.png) | [after_desktop_1440x900_collapsed.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_after/after_desktop_1440x900_collapsed.png) |
| Desktop Compact `1024×768` | [before_vp_1024x768.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_before/before_vp_1024x768.png) | [after_vp_1024x768.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_after/after_vp_1024x768.png) |
| Tablet Portrait `768×1024` | [before_vp_768x1024.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_before/before_vp_768x1024.png) | [after_vp_768x1024.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_after/after_vp_768x1024.png) |
| Phone Landscape `844×390` | [before_vp_844x390.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_before/before_vp_844x390.png) | [after_vp_844x390.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_after/after_vp_844x390.png) |
| Mobile Portrait `390×844` | [before_vp_390x844.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_before/before_vp_390x844.png) | [after_vp_390x844.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_after/after_vp_390x844.png) |
| Mobile Expanded `390×844` | [before_mobile_390x844_expanded.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_before/before_mobile_390x844_expanded.png) | [after_mobile_390x844_expanded.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_after/after_mobile_390x844_expanded.png) |
| Mobile Android `360×800` | [before_vp_360x800.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_before/before_vp_360x800.png) | [after_vp_360x800.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_after/after_vp_360x800.png) |
| Mobile Small `320×700` | [before_vp_320x700.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_before/before_vp_320x700.png) | [after_vp_320x700.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_after/after_vp_320x700.png) |
| Fullscreen Stage `1440×900` | [before_fullscreen_stage_1440x900.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_before/before_fullscreen_stage_1440x900.png) | [after_fullscreen_stage_1440x900.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_after/after_fullscreen_stage_1440x900.png) |
| Student RBAC `390×844` (Sample 9) | [before_student_390x844_sample9.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_before/before_student_390x844_sample9.png) | [after_student_390x844_sample9.png](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/phase_c2_after/after_student_390x844_sample9.png) |

---

## 13. Acceptance Gates Matrix (`S01–S16` & `V16`)

Source artifact: [`simulation_controls_acceptance.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/simulation_controls_acceptance.json)

| Gate | Requirement | Status | Measured Proof |
|---|---|---|---|
| `S01` | Same-row height consistency (`<= 1px`) | **PASS** | `heightDeltaPx = 0` across 11/11 viewports (`40px` desktop, `42px` coarse touch) |
| `S02` | Same-row vertical alignment & bottom offset (`<= 1px`) | **PASS** | `verticalAlignmentDeltaPx = 0`, `bottomOffsetDeltaPx = 0` on 11/11 viewports |
| `S03` | Zero overlap across all viewports & states | **PASS** | `toolbarOverlapPx = 0` (fixed `-2px` tablet & `6px` mobile overlap) |
| `S04` | Zero stage & document horizontal overflow | **PASS** | `containerOverflowPx = 0`, `documentOverflowPx = 0` on 11/11 viewports + zoom + 320px 3-digit |
| `S05` | Compact mobile `[Công cụ]` preserves 3D canvas area | **PASS** | Auto-collapsed at `stage <= 450px`; `844×390` controls 100% visible above fold (`stageHeightPx = 352`) |
| `S06` | Mobile expanded toolbar opens cleanly above Playback | **PASS** | `+8px` clearance (`bottom: 58px` vs `pbTop: 50px`), Display popover `fitsStage = true` |
| `S07` | Step counter readable without wrapping/clipping | **PASS** | `Bước 1/17` (`>=360px`), `1/17` + `aria-label` (`320px`), `108/120` + active dot (`gap +13.4px`) |
| `S08` | Container-driven responsiveness on panel open/close | **PASS** | `1024×768` + sidebar (`stageWidth = 433px`) auto-switches to `[Công cụ]` without reload |
| `S09` | Fullscreen mode preserves alignment & exit | **PASS** | `fullscreen_stage_1440x900`: `pbH=40`, `tbH=40`, `hDelta=0`, `vAlign=0`, `overlap=0` |
| `S10` | 3D canvas & toolbar interactions intact | **PASS** | Orbit/zoom pixel delta, step prev/next, X-ray, Reset View, Chromium Vitest `3/3 PASS` |
| `S11` | Touch usability & keyboard/focus accessibility | **PASS** | `42px` touch capsules (`36px` hit height, circular Play), Enter/Escape focus return |
| `S12` | Zero WebGL remount, zero observer/bundle bloat | **PASS** | `singleWebglCanvasNoRemount = true`, `0` new deps, `0` new observers, `index.js +0.00 kB` |
| `S13` | Model 2 RBAC preserved (`0` unauthorized noise) | **PASS** | Student `0` pencils & `0` 401/403 calls; Teacher `17` pencils preserved; `31/31` RBAC tests PASS |
| `S14` | Non-target design strictly preserved | **PASS** | Landing/Login/Register/Admin `0` overflow & `0` errors; `DESIGN.md` untouched |
| `S15` | Full frontend regression suite PASS | **PASS** | `tsc -b`, `npm run build`, `vitest run` (`198/198`, `2,344/2,344`), `npm audit --omit=dev` (`0`) |
| `S16` | Backend untouched & Freeze/Cache governance intact | **PASS** | `git diff -- backend/` empty; `CACHE_VERSION 158`; `--verify-historical` PASS (`130` files) |
| `V16` | Owner Final Visual Acceptance | **PENDING_OWNER_APPROVAL** | Live preview active on `http://localhost:3000`; awaiting Owner sign-off |

---

## 14. Modified Files Inventory & Scope Proof

- **Production files modified (`2` files, `0` backend files):**
  1. [`frontend/src/components/SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx)
  2. [`frontend/src/styles/global.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/global.css)
- **Frontend test files added/updated (`2` files):**
  3. [`frontend/src/components/simulation-viewport-responsive.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/simulation-viewport-responsive.test.tsx) *(new — 4 contract tests)*
  4. [`frontend/src/components/axo-runtime-recovery.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/axo-runtime-recovery.test.tsx) *(updated obsolete `bottom: 58px/48px` regex assertion to verify unified container-query rules)*
- **Evidence artifacts & receipts (`docs/evaluation/geometry/runs/admin-ui-polish/`):**
  - `SIMULATION_VIEWPORT_RESPONSIVE_CLOSURE_REPORT.md`
  - `viewport_responsive_diagnostics.json`
  - `simulation_controls_acceptance.json`
  - `simulation_interaction_regression.json`
  - `frontend_performance_receipt.json`
  - `phase_c2_git_integration_receipt.json`
  - `screenshots/phase_c2_before/*.png` (`11` curated PNGs)
  - `screenshots/phase_c2_after/*.png` (`11` curated PNGs)

---

## 15. Local Git Integration & Publication Safety

- Explicit allowlist staging only (`git add -- <file>`), zero `git add .`, zero history rewrites, zero pushes to `origin/main`.
- `git diff --check` clean; `python backend/scripts/check_publication_safety.py --range origin/main..HEAD` verified **0 violations PASS** (exact SHAs recorded in [`phase_c2_git_integration_receipt.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/phase_c2_git_integration_receipt.json)).

---

## 16. Remaining Explicit Blockers Before Production Push / Deployment

1. **`V16_PENDING_OWNER_APPROVAL`:** Awaiting Owner visual inspection and sign-off on `http://localhost:3000`.
2. **Backend Production Deployment Compatibility:** `https://hoclieu.tech/api/*` still returns `404` until the backend service (with PostgreSQL migration `c7e3a1f9d2b4` and Phase C.1 RBAC endpoints) is deployed first; pushing `origin/main` before backend deployment would break production via Vercel auto-deploy.
3. **Pre-existing Publication Safety Exceptions:** `96` historical `PENDING_OWNER_DECISION` items across `17` already-public files on `origin/main` (`0` new violations from `admin-ui-polish`).
4. **Resend Custom Domain & Live C21 Evaluation:** Production Resend sender domain verification and live C21 benchmark evaluation (`ALLOW_LIVE_AI=0`) remain pending Owner authorization.

---

## 17. Exact Phase C.2 Closure Verdicts

- **`SIMULATION_VIEWPORT_RESPONSIVE_PASS`**
- **`FRONTEND_PHASE_READY_FOR_OWNER_ACCEPTANCE`**
- **`BACKEND_UNMODIFIED`**
- **`RESEARCH_CANDIDATE_INTACT`**
- **`GIT_LOCAL_COMMITTED_NOT_PUSHED`**
- **`V16_PENDING_OWNER_APPROVAL`**
- **`READY_FOR_NEXT_PHASE_BACKEND_PERFORMANCE_AFTER_V16`**
