# Final Acceptance Closure Report — Stages AK–AM (`simulation-sharing-export`)

- **Campaign:** `simulation-sharing-export` · **Latest Stage:** **AK1–AK3 (Responsive Action Feedback & TabBar Audit)** + **AL1–AL5 (Semantic Toolbar State Feedback)** + **AM1–AM5 (Final Verification & Acceptance Closure)** extending completed **AI–AJ** & **AG–AH** baselines
- **Target Gate:** **`P23 — OWNER ACCEPTANCE PENDING`**
- **Repository Baseline (`HEAD` & `origin/main`):** `2864d1fb58693e8dac55649ab5af25cd405be6ff` (`2864d1fb5` on branch `main`, held uncommitted before `P25`)
- **Runtime Cache & Schema Contracts:** `CACHE_VERSION = "166"` (`backend/app/main.py`) · Target Alembic head `a4d7e2b9c5f1` (`c7e3a1f9d2b4 -> e1b4c9d7a2f8 -> f2c9a4e8b1d3 -> a4d7e2b9c5f1`)
- **Built Bundle Verification Target:** Integrated PG16.6 acceptance environment `http://localhost:3001` (FastAPI `:8011`, PG16.6 `:5439/algosim_accept`, `ALLOW_LIVE_AI=0`, `HYBRID_ROUTE_MODE=staging-replay`) alongside Vite dev server `http://localhost:3000`

---

## Executive Closure Status Distinction

| Closure Dimension | Status | Scope & Evidence Basis |
|---|---|---|
| **Implementation complete** | **YES (Scope AG1–AG6 + AI1–AI7 + AK–AM)** | Stages AK–AM modified strictly **2 product files** ([`SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx), [`global.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/global.css)) + **2 test files** ([`geometry-toolbar-interactions.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/__tests__/geometry-toolbar-interactions.test.tsx), [`simulation-action-controls.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/__tests__/simulation-action-controls.test.tsx)). `WorkspaceTabBar.tsx` verified clean without edits (**`TABBAR — VERIFIED, NO CHANGE REQUIRED`**). Zero edits to `backend/**`, core geometry/AI, public sample math, `package.json`, `package-lock.json`, `CACHE_VERSION`, historical frozen reports, or 4 parallel worktrees; frozen `frontend/dist` (`142` modules, `28` assets) verified live on `:3001` |
| **Verification complete (`RE-RUN PASS` vs `INHERITED EVIDENCE` vs `NOT RUN` vs `BLOCKED`)** | **YES (Environment-Bounded)** | **`RE-RUN PASS` (post-final AK–AM):** `tsc --noEmit` exit `0`, Vitest `--maxWorkers=2` **`210/210` files, `2,402/2,402` tests (`197.28s`)**, targeted `6/6` (`49/49`, `26.49s`), `3×` toolbar `4/4` PASS (`19.88s`, `18.51s`, `17.97s`), `code-index-sync` `3/3` (`63ms`), `npm audit --omit=dev` `0` vulns, Chromium `151.0` / Firefox `153.0` / Playwright WebKit `26.5` **3/3 PASS** (`0` pageErrors, `0` `/api/analyze`), `20/20` viewports + `125%`/`150%` zoom + reduced motion + fullscreen + Oxyz default check + tab isolation/reload + LeftSidebar sync, `30`-cycle Playwright & `30`-cycle in-app GC stress + `10` resizes (`domNodesDeltaAppGc: 0` `776->776`, `listenersDeltaAppGc: 0` `433->433`, `resize10Delta: 0/0`), `5 BEFORE + 18 AFTER PNGs` inspected via `read_file`, repo integrity audits PASS. **`INHERITED EVIDENCE`:** AI–AJ targeted backend library+sharing pytest (`18 passed`); AG–AH SQLite 17-file (`208 passed, 1 deselected`), PG16 `-m postgres` (`10 passed, 9 deselected`), isolated PG16 rehearsal (`9/9` SHA-256 parity), 31m classroom soak (`1860s`, `75` cycles, `geometriesDelta: 0`, `texturesDelta: 0`). **`NOT RUN`:** `PHYSICAL_DEVICE_VERIFICATION — NOT RUN`, `NATIVE_PG_DUMP_RESTORE_VERIFICATION — NOT RUN`. **`BLOCKED`:** `hoclieu.tech/api/*` VPS/PG provisioning |
| **Owner acceptance pending** | **`P23 — OWNER ACCEPTANCE PENDING`** | Requires Owner inspection of `:3001`, `:3000`, [`ak_am_screenshots/`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots) (`before/01..05` + `01..16`), [`ai_aj_screenshots/`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ai_aj_screenshots), [`ag_ah_screenshots/`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ag_ah_screenshots), and explicit sign-off on **`DP-1..DP-5`** before `P24`/`P25` |
| **Release blocked** | **`BLOCKED` (Pre-Sign-Off & Infra)** | Blocked on: (1) Owner acceptance at `P23` & policy decisions `DP-1..DP-5`; (2) `P24` native `pg_dump -Fc` + live `algo-sim-db-1` migration (`c7e3a1f9d2b4 -> a4d7e2b9c5f1`); (3) `P25` authorized `git commit`/`push` to `origin/main` & Vercel verify; (4) `hoclieu.tech/api/*` VPS/managed PG provisioning (`BLOCKED`); (5) live Resend E2E (`1/4` preserved) |

---

## Stages AK–AM Closure Report: Interaction State Refinement & Final Acceptance

### 1. Baseline Thực Tế Trước Triển Khai (`AK1` & `AK3` Live Audit vs `AI–AJ` Baseline)

- **Git & Runtime Baseline:** `HEAD = origin/main = 2864d1fb58693e8dac55649ab5af25cd405be6ff`, `CACHE_VERSION = "166"`, Alembic head `a4d7e2b9c5f1` on isolated AD1 (`:5439/algosim_accept`, `:8011`, `:3001`) while live Docker `algo-sim-db-1` stays untouched at `c7e3a1f9d2b4`.
- **AI–AJ Benchmark Reference:** Frontend `210/210` files (`2,401/2,401` tests), targeted backend `18 passed`, Chromium/Firefox/WebKit `PASS`, `20/20` viewports, initial JS `541,888 B` raw / `155,030 B` gzip.
- **Live BEFORE Measurements (`ak_am_before_metrics.json`, `ak_am_screenshots/before/01..05`):**
  - Mobile `390×844` (`before/01`, `before/02`) & Tablet `768×1024` (`before/03`): `.ws-sim-action-btn` painted hover/active/pressed background directly on the `44×44px` button (`beforeContent: "none"`, `bg: rgba(15, 23, 42, 0.06)` / `0.11`), making the gray pressed plate oversized (`1,936 px²`) compared to desktop (`30×30px`, `900 px²`).
  - Desktop `1440×900` Toolbar (`before/05`): collapsed pill stayed `"Công cụ 3D"` (`150.8px`, `hasBlueModifiedDot: false`) even with X-Ray, `#chk-shell`, and `#slider-shell-opacity` changed; expanded `#btn-display-pop` showed zero modified badge (`tb-btn`); `#btn-geo-custom-pop` rendered an orange `rgb(221, 91, 0)` dot instead of Axo accent blue (`#0075de`), and popover triggers turned blue `.is-active` merely from being open.
  - **AK3 TabBar Live Baseline Audit:** Verified `12`-tab overflow (`overflowing: true`, `activeInStripView: true`), ordered `‹`/`›` navigation & boundary disabled states, `+` new draft tab, closing all closeable tabs -> Composer (`0` page errors), Library Error TabBar (`mainW: 1169, headerW: 1169, top: 0`), mobile `320`/`390`/`568` & tablet `768` (`headerOverflow: false`, `mobToBackGap: 2px`), `0` `/api/analyze` calls -> **`TABBAR — VERIFIED, NO CHANGE REQUIRED`**.

### 2. Những Yêu Cầu Owner Đã Chốt Trong AK–AM

1. **AK2 Compact Visual Pressed/Active Surface With `>= 44×44px` Touch Hitbox:** Keep `#btn-sim-more` & `#btn-sim-share` touch hitbox at `44×44px` on phone/tablet (`<= 768px` / `pointer: coarse`), separate visual hover/pressed/active surface onto a centered `::before` pseudo-element (`30×30px r=7px` on `<= 480px`, `32×32px r=8px` on `481..768px`/coarse, `30×30px r=6px` desktop preserved untouched), keep neutral gray fill (never blue, never border-only), scope `:hover` inside `@media (hover: hover)` to prevent sticky touch hover, zero neighbor spillover, zero menu shift, zero layout shift, crisp `:focus-visible`.
2. **AK3 TabBar Verification Before Edit:** Reproduce thoroughly first; touch `WorkspaceTabBar.tsx` only if a concrete visual/functional defect exists -> no defect found (`TABBAR — VERIFIED, NO CHANGE REQUIRED`).
3. **AL1–AL5 Semantic Toolbar State Feedback:**
   - Default collapsed pill remains `[Grip][Icon] Công cụ [3D]` (`3D` hidden only on ultra-narrow widths when tight vs `#playback-pa-capsule`).
   - Modified collapsed pill completely replaces `"3D"` with a single `7×7px` Axo accent blue (`#0075de` / `rgb(0, 117, 222)`) dot — **never** `"3D"` and dot together, never orange/red/green, never counter/tinted capsule, never `#tb-preserved-dots` / `#p-dot-*`; keep stable pill width where `showCompact3dTag` is visible and prioritize showing the dot on `320px` without Playback overlap or horizontal overflow; auto-restore `"3D"` when all settings revert to scene defaults.
   - Single-source-of-truth derivation (`deriveToolbarSemanticState`) across all 13 display settings (including scene-aware `defaultShowAxes = isExplicitOxyzCoordinateScene(day)`); transient actions never set modified state.
   - Expanded toolbar per-control semantics: toggle `#btn-xray` uses `.is-active` light blue (`#e8f2fd`) + `aria-pressed`; configuration popover triggers `#btn-display-pop` and `#btn-geo-custom-pop` use neutral `.is-pop-open` when open (never blue for merely opening) and `6×6px` Axo blue `.is-dirty::after` dot when modified; `#btn-reset-pos` stays momentary; grip and collapse chevron never enter modified state.
4. **AM1–AM5 Preservation, Verification & Stop Gate:** Preserve all previously accepted surfaces, `0` unintended toasts, `0` `/api/analyze`, inspect all screenshots visually, distinguish `RE-RUN PASS` vs `INHERITED EVIDENCE` vs `NOT RUN` vs `BLOCKED`, and hard-stop at **`P23 — OWNER ACCEPTANCE PENDING`**.

### 3. Phạm Vi Tệp Thay Đổi (AK–AM)

- **Product Code (`2` files only):**
  - [`frontend/src/components/SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx) — exported `DEFAULT_SHELL_OPACITY_PCT = 12`, `DEFAULT_PLANE_OPACITY_PCT = 8`, `ToolbarDisplayState`, `ToolbarSemanticState`, `deriveToolbarSemanticState(state, defaultShowAxes)`; computed `defaultShowAxes = useMemo(() => isExplicitOxyzCoordinateScene(day), [day])` and `toolbarSemantic`; replaced `isGeoParamsDirty` with `toolbarSemantic.isGeoParamsModified`; added `data-toolbar-modified`, `.tb-compact-status-slot`, `.tb-modified-dot` replacing `.tb-compact-3d-tag` when modified, `.is-narrow-dot` compact slot on narrow `320px`, neutral `.is-pop-open`, `.is-dirty`, `data-modified`, and modified `aria-label`/`title`.
  - [`frontend/src/styles/global.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/global.css) — moved `.ws-sim-action-btn` visual surface to centered `::before` (`30×30` desktop / `32×32 r=8px` tablet & coarse / `30×30 r=7px` `<= 480px`) with `@media (hover: hover)` guard while keeping `44×44` touch hitbox and `prefers-reduced-motion`; added `.tb-btn:active:not(:disabled)` and neutral `.tb-btn.is-pop-open`; updated `.tb-btn.is-dirty::after` to `var(--primary, #0075de)`; added `.tb-compact-status-slot`, `.is-narrow-dot`, `.tb-modified-dot` (`7×7px var(--primary, #0075de)`), `min-width: 26px` on `.tb-compact-3d-tag`, and `.tb-collapse-btn:focus:not(:focus-visible)`. Zero `.preserved-dots` / `.p-dot` / `#tb-preserved-dots` / `#p-dot-*` added.
- **Frontend Tests (`2` files only):**
  - [`frontend/src/components/__tests__/geometry-toolbar-interactions.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/__tests__/geometry-toolbar-interactions.test.tsx) — added `deriveToolbarSemanticState` unit tests for all 13 settings + Oxyz `showAxes` + partial/full reverts, real Chromium assertions for collapsed default/modified/reverted/drag/open-popover/dirty-dots/width stability, injected `${tokensCss}\n${globalCss}`, and added `160ms` `.tb-btn` CSS transition settle wait before pixel comparison frames `firstOff22Png`/`fifthOff22Png` (keeping strict `Buffer.compare(...) === 0`).
  - [`frontend/src/components/__tests__/simulation-action-controls.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/__tests__/simulation-action-controls.test.tsx) — added real Chromium assertions for desktop `30×30` `::before`, mobile `390×844` `44×44` hitbox + `30×30` `::before` active/pressed + `0px` shift, and tablet `768×1024` `44×44` hitbox + `32×32` `::before` active.
- **Untouched Protected Scope Verified by Mtime/Diff:** `WorkspaceTabBar.tsx`, `backend/**`, `frontend/src/simulations/**`, `frontend/src/data/**`, `docs/CODE_INDEX.md`, `package.json`, `package-lock.json`, `CACHE_VERSION = "166"`, all historical frozen reports, and all 4 parallel geometry worktrees.

### 4. Những Gì Đã Sửa Trong AK–AM

1. **AK2 Compact Top-Right Action Surfaces:** Decoupled touch hitbox (`44×44px`) from centered visual feedback plate (`::before`: `30×30px r=7px` `<= 480px`, `32×32px r=8px` `<= 768px`/coarse, `30×30px r=6px` desktop), isolated `:hover` to `@media (hover: hover)`, eliminated oversized gray block on mobile/tablet while keeping `0px` center offset and `0px` layout shift.
2. **AL1–AL5 Semantic Toolbar State Feedback:** Derived `hasModifiedSettings` purely from existing 13 state values vs scene defaults (`defaultShowAxes`), replaced `"3D"` cleanly with single `7×7px` `#0075de` `.tb-modified-dot` in collapsed pill, switched popover triggers from `.is-active` blue to neutral `.is-pop-open` + top-right `6×6px` `#0075de` `.is-dirty::after` dot, changed `#btn-geo-custom-pop` dirty dot from orange `rgb(221, 91, 0)` to `#0075de`, and wired scene-aware Oxyz `showAxes` default.

### 5. Bảng State Semantics Đầy Đủ Của Thanh Công Cụ 3D

| Control / Action | Control Role | Default State | Open / In-Use (Transient) | Modified Non-Default Visual State | Triggers Collapsed Blue Dot? |
|---|---|---|---|---|---|
| **Collapsed `#toolbar-3d-collapsed` / `#btn-tb-expand`** | Compact pill | `[Grip][Icon] Công cụ [3D]` (`3D` auto-hidden when tight at `<=360px`), `data-toolbar-modified="false"` | Neutral hover / `:focus-visible` (`aria-expanded="false" -> "true"`) | Replaces `"3D"` completely with single `7×7px` `#0075de` `.tb-modified-dot` (`data-toolbar-modified="true"`, updated `aria-label`/`title`) | Mirrors `hasModifiedSettings` |
| **X-Ray (`#btn-xray`)** | Binary Toggle | `xray = false` (`aria-pressed="false"`, transparent) | Hover neutral (`var(--canvas-soft)`) | `#e8f2fd` light blue fill + blue icon + `.is-active` + `aria-pressed="true"` | **YES** (`isXrayModified`) |
| **Display Popover (`#btn-display-pop`)** | Configuration Trigger | `showShell=true`, `showVertexLabels=true`, `showDimensionLabels=true`, `showPlane=true`, `showSection=true`, `hinhPhu=false`, `luoi=true`, `showRightAngles=true`, `showDashedHidden=true`, `showAxes = defaultShowAxes` (`true` on Oxyz scenes, `false` otherwise) | `.is-pop-open`: neutral gray `rgba(15, 23, 42, 0.08)` (`rgb(246, 245, 244)` over white stage), `aria-expanded="true"`, **never blue `.is-active`** | `.is-dirty::after`: single `6×6px` `#0075de` (`rgb(0, 117, 222)`) dot top-right + `data-modified="true"` + modified `aria-label`/`title` | **YES** (`isDisplayOptsModified`) |
| **Geo Custom Popover (`#btn-geo-custom-pop`)** | Configuration Trigger | `shellOpacityPct = 12`, `planeOpacityPct = 8` | `.is-pop-open`: neutral gray `rgba(15, 23, 42, 0.08)` (`rgb(246, 245, 244)`), `aria-expanded="true"`, **never blue `.is-active`** | `.is-dirty::after`: single `6×6px` `#0075de` (`rgb(0, 117, 222)`) dot top-right + `data-modified="true"` + modified `aria-label`/`title` | **YES** (`isGeoParamsModified`) |
| **Reset View (`#btn-reset-pos`)** | Momentary Action | Transparent idle | Hover neutral / `:active` pressed flash only | None (momentary camera & toolbar position reset) | **NEVER** |
| **Drag Grips (`#tb-drag-grip-collapsed`, `#tb-drag-grip`)** | Layout Handle | Neutral grip dots | Pointer drag (`left`/`top` clamped inside stage) | None | **NEVER** |
| **Collapse Chevron (`#btn-tb-collapse`)** | View Toggle | Transparent idle | Hover neutral | None | **NEVER** |
| **Other Transient Actions** | Navigation / Camera | Expand/collapse toolbar, open/close popovers unchanged, Orbit/Pan/Zoom, Step `<`/`>`/Play, Fullscreen, Tab switch, WebGL lose/restore | Preserved | Never alters derived settings | **NEVER** |

### 6. BEFORE vs AFTER — More & Share Action Bar (`ak_am_before_metrics.json` vs `ak_am_browser_results.json`)

| Viewport & State | Hitbox (`w×h`) | BEFORE Visual Surface | AFTER Visual Surface (`::before`) | Center Delta / Layout Shift | Gap (`badge -> more -> share`) | Proof |
|---|---|---|---|---|---|---|
| **Mobile `390×844` More Active** | `44×44px` (`44×44` preserved) | `44×44px` on `<button>` (`1,936 px²`, `beforeContent: none`) | **`30×30px, r=7px`** (`900 px²`, **`-53.5%` area**), `rgba(15, 23, 42, 0.08)`, own `bg: transparent` | `0px` center / `0px` shift | `10px -> 2px`, menu unchanged (`190.6×228 @ l:193.4, t:96`) | [B1](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/before/01-mobile-390-more-pressed-before.png) -> [01](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/01-mobile-390-more-pressed-after.png) |
| **Mobile `390×844` Share Pressed** | `44×44px` (`44×44` preserved) | `44×44px` on `<button>` (`1,936 px²`, `rgba(15, 23, 42, 0.11)`) | **`30×30px, r=7px`** (`900 px²`, **`-53.5%` area**), `rgba(15, 23, 42, 0.11)`, own `bg: transparent` | `0px` center / `0px` shift | `2px` gap preserved, `0` bleed | [B2](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/before/02-mobile-390-share-pressed-before.png) -> [02](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/02-mobile-390-share-pressed-after.png) |
| **Tablet `768×1024` More Active** | `44×44px` (`44×44` preserved) | `44×44px` on `<button>` (`1,936 px²`) | **`32×32px, r=8px`** (`1,024 px²`, **`-47.1%` area**), `rgba(15, 23, 42, 0.08)`, own `bg: transparent` | `0px` center / `0px` shift | `281.9px -> 2px`, menu unclipped | [B3](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/before/03-tablet-768-more-pressed-before.png) -> [03](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/03-tablet-768-more-pressed-after.png) |
| **Mobile Landscape `568×320` More Active** | `44×44px` (`44×44` preserved) | `44×44px` on `<button>` | **`32×32px, r=8px`**, `rgba(15, 23, 42, 0.08)` | `0px` center / `0px` shift | `2px` gap, menu fits cleanly (`bottom <= 320`) | [B4](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/before/04-mobile-568x320-landscape-before.png) -> [11](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/11-mobile-landscape-568x320-after.png) |
| **Desktop `1440×900` Fine Pointer** | `30×30px` (preserved) | `30×30px` hover/active | **`30×30px` (`::before`, `r=6px`)** — identical appearance & hitbox | `0px` center / `0px` shift | `2px` gap preserved | [04](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/04-desktop-toolbar-default.png), [14](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/14-keyboard-focus-visible.png) |

### 7. BEFORE vs AFTER — 3D Toolbar (`ak_am_before_metrics.json` vs `ak_am_browser_results.json`)

| Condition / State | BEFORE Stage AK–AL | AFTER Stages AK–AM | Proof |
|---|---|---|---|
| **Desktop Collapsed Default (`1440×900`)** | `"Công cụ 3D"` (`150.8×38`) | **`"Công cụ 3D"` (`150.8×38`, `data-toolbar-modified="false"`, `modDotCount: 0`)** | [04](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/04-desktop-toolbar-default.png) |
| **Desktop Collapsed Modified (Single or Multi Change)** | Still `"Công cụ 3D"` (`hasBlueModifiedDot: false`) | **Single `7×7px` `rgb(0, 117, 222)` dot replacing `"3D"` (`has3dTag: false`, `pillW: 150.8` -> `0px` shift, `#tb-preserved-dots: false`)** | [05](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/05-desktop-toolbar-modified.png) |
| **Desktop Expanded Active / Popovers Open** | `#btn-display-pop` no dirty indicator (`"tb-btn"`); `#btn-geo-custom-pop` orange `rgb(221, 91, 0)` dot & `.is-active` blue on open | **X-Ray `.is-active` `#e8f2fd`; Display/Geo open neutral `.is-pop-open` (`rgb(246, 245, 244)`, NOT blue) + `6×6px` `rgb(0, 117, 222)` `.is-dirty::after` dot on modified** | [B5](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/before/05-desktop-1440-toolbar-before.png) -> [06](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/06-desktop-toolbar-expanded-active.png) |
| **Desktop Reverted (Partial -> Full Revert)** | Collapsed indicator stayed static | **Partial revert keeps dot while `#btn-geo-custom-pop.is-dirty` clears; full revert auto-restores `"Công cụ 3D"` (`150.8×38`)** | [07](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/07-desktop-toolbar-reverted-default.png) |
| **Mobile `390×844` Default -> Modified -> Expanded** | No modified dot | **Default `141.8px` `"Công cụ 3D"` -> Modified `141.8px` (`0px` shift) with single blue dot replacing `"3D"`, `29.9px` gap to Playback; expanded clean** | [09](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/09-mobile-390-toolbar-default.png), [09b](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/09b-mobile-390-toolbar-modified.png), [10](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/10-mobile-390-toolbar-expanded.png) |
| **Ultra-Narrow `320×568` Default -> Modified** | Auto-hid `"3D"` on both states (zero modified indication) | **Default hides `"3D"` (`102.9px`, `45.2px` gap); Modified keeps single `7×7` blue dot visible (`114.9px`, `+12px`) while maintaining `33.2px` Playback clearance, `0` overlap/overflow** | [08](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/08-mobile-320-toolbar-default.png), [08b](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/08b-mobile-320-toolbar-modified.png) |
| **Oxyz Scene (`oxyz-line-plane-intersection`) Default** | — | **`#chk-axes` starts `true` YET `data-toolbar-modified="false"` (`3D` visible, `0` dot); unchecking `#chk-axes` shows dot; re-checking restores `3D`** | Verified live on `:3001` & in unit test |
| **Tab Isolation, Reload & WebGL Recovery** | — | **Cube modified -> Prism `data-toolbar-modified="false"` -> Back to Cube retains dot -> `reload()` retains dot -> `WEBGL_lose_context` restore preserves dot with `0` toasts** | [15](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/15-webgl-recovery-modified-preserved.png) |

### 8. Kết Quả Kiểm Tra TabBar (`AK3`)

- **Verdict: `TABBAR — VERIFIED, NO CHANGE REQUIRED`** (`WorkspaceTabBar.tsx` completely untouched).
- **Verified Behaviors (BEFORE & AFTER Frozen Dist):**
  - `11`/`12`-tab horizontal strip overflow (`overflowing: true`, `activeInStripView: true` in [16-tabbar-overflow-and-nav.png](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/16-tabbar-overflow-and-nav.png)).
  - Ordered `‹` Back / `›` Forward navigation with accurate start/end boundary disabled states; `+` opens draft composer tab; closing all closeable tabs routes cleanly to Composer (`/app`, `remainingTabs: 1`) with `0` page errors.
  - Library Error State keeps full-width TabBar (`mainW: 1169, headerW: 1169, top: 0` on `1440×900`; `1009px` across Chromium/Firefox/WebKit on `1280×800`).
  - LeftSidebar `.sb-problem-item.is-current` syncs across clicks and TabBar `‹`/`›` (`cube -> prism -> Back: cube -> Fwd: prism`, `allSynced: true`).
  - Mobile (`320`, `390`, `568`) and Tablet (`768`) header layout shows `headerOverflow: false` and `mobToBackGap: 2px`, `0` `/api/analyze` requests.

### 9. Kết Quả Responsive & Accessibility (`AM3` + `AK2` + `AL5`)

- **20/20 Viewports Matrix (`320×568` through `1920×1080`, all `12` required viewports + `8` supplementary):** `0` horizontal overflow, `0` menu clipping, `0` header overlap, `0` Playback↔Toolbar overlap (`min gap = 14.9px` at `375×667`, `33.2px` modified at `320×568`), `44×44px` hitboxes on all mobile/touch viewports (`320..844`), `0px` toolbar width shift on `375px..1920px` (intentional `+12..13px` only on `320px`/`360px` to keep `.tb-modified-dot` visible when default `"3D"` is hidden).
- **Desktop Zoom `125%` (`1152×720`) & `150%` (`960×600`):** `horizontalOverflow: false`, `menuClipped: false`, `headerOverlap: false`.
- **Tablet Touch vs Tablet Keyboard (`768×1024`):** Touch (`hasTouch: true`) hides `.axo-menu-kbd-hint` and keeps `44×44` action bar + `32×32` visual tile ([12](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/12-tablet-768-toolbar-and-actions.png)); Keyboard/Mouse (`hasTouch: false`) displays aligned `P/R/S/I/Del` hints cleanly.
- **Fullscreen (`#stage-3d-box.requestFullscreen()`):** `fullscreenEnabled: true`, `fullscreenActive: true`, modified dot visible cleanly ([13](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/13-fullscreen-toolbar-and-stage.png)).
- **Motion & Focus-Visible Accessibility:** `prefers-reduced-motion: reduce` collapses transition duration to `1e-05s`; keyboard Tab navigation renders crisp `:focus-visible` outline (`2px solid #0075de` in [14](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/14-keyboard-focus-visible.png)); `#btn-xray` maintains `aria-pressed`; `#btn-tb-expand`, `#btn-display-pop`, `#btn-geo-custom-pop` update `aria-expanded`, `title`, and `aria-label` semantically.

### 10. Kết Quả Regression, Bundle & Stress (`AM5 — RE-RUN PASS` vs `AI–AJ` Baseline)

- **TypeScript, Audit & Code-Index Sync (`RE-RUN PASS`):** `npx tsc --noEmit` exit `0` · `npm audit --omit=dev --json` `0` vulnerabilities · `code-index-sync.test.ts` `1/1 files, 3/3 tests` PASS (`63ms` test, `382ms` total).
- **3× Consecutive Toolbar Flake Check (`--maxWorkers=1`, `RE-RUN PASS`):** Run 1 `4/4 passed` (`19.88s`), Run 2 `4/4 passed` (`18.51s`), Run 3 `4/4 passed` (`17.97s`).
- **Targeted Tests (`6/6` files, `49/49` tests, `26.49s`, `RE-RUN PASS`):** `simulation-action-controls.test.tsx`, `management-menu-shortcuts.test.tsx`, `simulation-viewport-responsive.test.tsx`, `phase-b-views.test.tsx`, `axo-runtime-recovery.test.tsx`, `simulation-error-recovery.test.tsx`.
- **Full Frontend Vitest (`--maxWorkers=2`, `RE-RUN PASS`):** **`210 passed (210)` files, `2,402 passed (2,402)` tests (`0` failed, `197.28s`)** vs AI–AJ baseline `210/210`, `2,401/2,401` (`+1` new test in `geometry-toolbar-interactions.test.tsx`). *(Diagnostic note: an initial `--maxWorkers=2` run prior to adding a `160ms` `.tb-btn` CSS transition settle wait caught a pixel-buffer timing race at `geometry-toolbar-interactions.test.tsx:420` even though `--maxWorkers=1` passed `210/210` (`2,402/2,402`); after adding the `160ms` transition wait with strict `Buffer.compare(...) === 0` preserved, `--maxWorkers=2` passed `210/210`, `2,402/2,402` cleanly.)*
- **Frozen `frontend/dist` (`142` modules, `28` asset files, `6,278,330 B` raw / `2,019,338 B` gzip, `index.html = 659 B`):**
  - Entry JS `index-moHsdDq8.js`: `541,888 B` (`155,028 B` gzip) vs AI–AJ baseline `541,888 B` (`155,030 B` gzip) — `0 B` raw growth.
  - Entry CSS `index-jLw02VIc.css`: `67,736 B` (`11,562 B` gzip, `0 B` delta); App styles `load-app-styles-BLkrfNpg.css`: `415,196 B` (`65,623 B` gzip); Lazy `SimulationWorkspace-CC059r6m.js`: `926,088 B` (`281,790 B` gzip); Lazy `vendor-three-DHULwKLh.js`: `568,241 B` (`0 B` delta).
  - **Route Chunk Isolation (`[]` heavy chunks):** `landing_loaded_heavy = login_loaded_heavy = library_loaded_heavy = []`.
  - **Cold / Warm Latency Medians (`n=5`, `:3001`):** `/` Cold `855.5 ms` / Warm `458.2 ms` · `/login` Cold `611.5 ms` / Warm `656.0 ms` · `/library` Cold `1,299.8 ms` / Warm `1,180.6 ms` · Workspace Canvas Cold `1,251.9 ms` / Warm `1,108.5 ms`.
- **Focused Stress & Leak Verification (`run_ak_am_stress_and_sync.mjs`, `RE-RUN PASS`):**
  - `30` Playwright cycles (toolbar settings, display/geo popovers, opacity sliders, collapse/expand, tab switching, `1440<->390` resize + `5×` WebGL recovery) + `30` post-warmup in-app UI cycles + `10` resizes: **`domNodesDeltaAppGc: 0` (`776 -> 776`)**, **`listenersDeltaAppGc: 0` (`433 -> 433`)**, **`resize10Delta: { nodes: 0, listeners: 0 }`**, **`toastsCount: 0`**, **`pageErrorCount: 0`**, **`analyzeApiCalls: 0`**.

### 11. Kết Quả Kiểm Chứng Đa Trình Duyệt (`ak_am_cross_browser_results.json`)

| Engine | Version | Status | WebGL | Page Errors | `/api/analyze` | Verified Flows |
|---|---|---|---|---|---|---|
| **Chromium** | `151.0.7922.34` | **`PASS`** | `true` | `0` | `0` | Login V16, AL2–AL5 semantic toolbar lifecycle + WebGL recovery, AK2 `44×44` / `30×30` compact More/Share + `0px` shift, Bookmark 500 rollback, Sidebar `Del` modal + non-cascading delete (`0` toast), Library Error full-width TabBar (`1009px`) |
| **Firefox** | `153.0` | **`PASS`** | `true` | `0` | `0` | Same complete cross-browser verification suite |
| **Playwright WebKit** | `26.5` | **`PASS`** | `true` | `0` | `0` | Same complete cross-browser verification suite *(waits cleanly for `/app` initial `/api/health` settle before navigation)* |
| **Physical Hardware (iOS / Android / macOS)** | — | **`PHYSICAL_DEVICE_VERIFICATION — NOT RUN`** | — | — | — | Browser emulation only; manual Owner checklist `HW-01..04` in `OWNER_ACCEPTANCE_CHECKLIST.md` |

### 12. Những Giao Diện Được Bảo Toàn (`AM1`)

LeftSidebar & problem history (`is-current` sync), Workspace `#ws-more-menu` & Sidebar `#sb-problem-action-menu` (Notion density, `P/R/S/I/Del`, zero dividers), Share (`/s/:shareId` read-only + active links intact across history deletion), `LibraryView` (`Bài mẫu` 11 samples & `Đã lưu`), Bookmark unsave & rollback on HTTP 500, Auth V16 & dedicated `/login` page, Composer, Empty/Error states (Root/Library/Simulation, Library Error full-width TabBar), Mobile Bottom Sheet, Playback P-A capsule, Admin Workspace, and Notion Light Mode toast rules (zero redundant delete/unsave/recovery success toasts; admin quota save & error alerts preserved).

### 13. Phân Định Bằng Chứng (`RE-RUN PASS` vs `INHERITED EVIDENCE` vs `NOT RUN` vs `BLOCKED`)

- **`RE-RUN PASS` (Fresh AK–AM Frozen Build):** `tsc --noEmit`, `npm audit --omit=dev`, `code-index-sync`, `3×` toolbar, targeted `6` files (`49/49`), full Vitest `--maxWorkers=2` (`210/210`, `2,402/2,402`), Chromium/Firefox/WebKit 3/3 cross-browser, `20/20` viewports + `125%`/`150%` zoom + reduced motion + fullscreen + Oxyz default + tab isolation + reload + WebGL recovery, `30`-cycle stress + `10` resizes GC `0/0`, bundle isolation & `n=5` latency, `5 BEFORE + 18 AFTER` visual screenshots, and 3 repo integrity/publication safety audits.
- **`INHERITED EVIDENCE` (No backend, migration, pool lifecycle, or geometry engine edits in AK–AM):**
  - From **AI–AJ**: Targeted backend library + sharing pytest (`18 passed, 3 warnings` in `73.92s`).
  - From **AG–AH**: Backend 17-file SQLite suite (`208 passed, 1 deselected`), 4-file PG16 `-m postgres` (`10 passed, 9 deselected`), isolated PG16.6 rehearsal (`9/9` SHA-256 parity), genuine `1860s` (`31 min`, `75` cycles) classroom soak (`geometriesDelta: 0`, `texturesDelta: 0`, `soakConsoleErrors: 0`).
- **`NOT RUN`:** `PHYSICAL_DEVICE_VERIFICATION — NOT RUN` · `NATIVE_PG_DUMP_RESTORE_VERIFICATION — NOT RUN`.
- **`BLOCKED` / `PENDING OWNER DECISION`:** `DP-1..DP-5 — PENDING OWNER DECISION` · `hoclieu.tech/api/*` VPS/managed PG provisioning (`BLOCKED`) · `P24` live DB migration · `P25` git/deploy authorization · Resend live E2E (`1/4` quota preserved).

### 14. Các Giới Hạn & Blocker Còn Tồn Tại

1. `DP-1..DP-5 — PENDING OWNER DECISION` (`PERSONAL_LIBRARY_POLICY_DECISIONS.md`).
2. `PHYSICAL_DEVICE_VERIFICATION — NOT RUN` (manual iOS Safari / Android Chrome pass still required before `P25`).
3. `NATIVE_PG_DUMP_RESTORE_VERIFICATION — NOT RUN` (`pg_dump`/`pg_restore`/`psql` absent on host; required during `P24` against live `algo-sim-db-1`).
4. `P24` live DB migration (`algo-sim-db-1` remains untouched at `c7e3a1f9d2b4`, head `a4d7e2b9c5f1` awaits authorization).
5. `P25` git commit/push & Vercel deployment (working tree held uncommitted locally).
6. Production backend (`https://hoclieu.tech/api/*` VPS / managed PG `BLOCKED`) and Resend live E2E (`1/4` quota preserved).

### 15. Trạng Thái Cuối Cùng & Trả Lời 12 Câu Hỏi Bàn Giao Owner (`P23 — OWNER ACCEPTANCE PENDING`)

1. **Nền pressed của More và Share đã nhỏ gọn hơn trên mobile/tablet nhưng vẫn giữ vùng chạm tối thiểu `44×44px` chưa?** **Có (`RE-RUN PASS`).** Vùng chạm `<button>` giữ đúng **`44×44px`** trên toàn bộ mobile/tablet (`<= 768px`/coarse), trong khi nền phản hồi chuyển vào `::before` căn giữa: **`30×30px` (`r=7px`, giảm `53.5%` diện tích)** trên phone `<= 480px` và **`32×32px` (`r=8px`, giảm `47.1%`)** trên tablet/landscape (`390`: [01](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/01-mobile-390-more-pressed-after.png), [02](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/02-mobile-390-share-pressed-after.png); `768`: [03](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/03-tablet-768-more-pressed-after.png)).
2. **Desktop có giữ nguyên thiết kế đã được Owner chấp thuận không?** **Có (`RE-RUN PASS`).** Trên desktop (`> 768px`, fine pointer), `#btn-sim-more` / `#btn-sim-share` giữ `30×30px` và `[Grip][Icon] Công cụ [3D]` mặc định (`150.8×38px`), mở rộng `217×38px` giữ nguyên cấu trúc ([04](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/04-desktop-toolbar-default.png)).
3. **Toolbar mặc định có giữ đúng `Công cụ 3D` không?** **Có (`RE-RUN PASS`).** Bao gồm cả bài toán Oxyz (`oxyz-line-plane-intersection`), mặc dù `Trục Oxyz` khởi tạo `true` theo đề, thanh thu gọn vẫn là `Công cụ [3D]` (`data-toolbar-modified="false"`, `modDotCount: 0`); chỉ khi `<= 360px` không đủ chỗ mới tự ẩn `"3D"` thành `"Công cụ"`.
4. **Khi có thiết lập khác mặc định, chữ `3D` có được thay thế hoàn toàn bằng chấm xanh không?** **Có (`RE-RUN PASS`).** Chỉ hiển thị **một chấm tròn xanh Axo `#0075de` (`7×7px`)** thay thế hoàn toàn chữ `"3D"` (`has3dTag: false`, `modDotCount: 1`), giữ nguyên bề rộng `150.8px` trên desktop / `141.8px` trên mobile `390px` (`0px` shift), tự hiển thị gọn trên `320px` với khoảng hở `33.2px` tới Playback, và tuyệt đối không có `#tb-preserved-dots` / `#p-dot-*` ([05](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/05-desktop-toolbar-modified.png), [08b](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/08b-mobile-320-toolbar-modified.png), [09b](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/09b-mobile-390-toolbar-modified.png)).
5. **Khi mở rộng toolbar, từng chức năng có phản ánh đúng trạng thái thực tế không?** **Có (`RE-RUN PASS`).** `#btn-xray` dùng `.is-active` (`#e8f2fd`, `aria-pressed="true"`); `#btn-display-pop` và `#btn-geo-custom-pop` dùng nền xám trung tính `.is-pop-open` khi mở popover (không xanh oan) và chấm tròn xanh `.is-dirty::after` (`6×6px` `#0075de`) khi có tùy chọn/thông số khác mặc định; `#btn-reset-pos` chỉ phản hồi nhấn tạm thời ([06](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/06-desktop-toolbar-expanded-active.png), [10](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/10-mobile-390-toolbar-expanded.png)).
6. **Các thao tác tạm thời có tạo indicator sai không?** **Không (`RE-RUN PASS`).** Mở/đóng toolbar, mở/đóng popover không đổi checkbox/slider, kéo thả toolbar, xoay/pan/zoom 3D, đổi bước Playback, và `#btn-reset-pos` đều giữ nguyên `data-toolbar-modified="false"`.
7. **Sau khi khôi phục mặc định, indicator có tự biến mất không?** **Có (`RE-RUN PASS`).** Hoàn nguyên từng phần giữ chấm tổng trong khi tắt chấm mục đã khôi phục; hoàn nguyên toàn bộ (kể cả qua `Khôi phục hiển thị` / `Đặt lại`) tự động tắt chấm xanh và trả lại `"Công cụ [3D]"` ([07](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/07-desktop-toolbar-reverted-default.png)).
8. **Toolbar có giữ nguyên khả năng kéo, responsive và trạng thái qua các vòng đời liên quan không?** **Có (`RE-RUN PASS`).** Drag/double-click reset vị trí hoạt động bình thường; `20/20` viewport, `125%`/`150%` zoom, fullscreen ([13](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/13-fullscreen-toolbar-and-stage.png)), tách biệt theo tab (`Cube <-> Prism`), lưu bền sau `reload()`, và bảo toàn trạng thái sau `WEBGL_lose_context` restore ([15](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/15-webgl-recovery-modified-preserved.png)).
9. **TabBar có lỗi thực tế không? Nếu không, có được giữ nguyên hoàn toàn không?** **Không có lỗi (`TABBAR — VERIFIED, NO CHANGE REQUIRED`).** `WorkspaceTabBar.tsx` được giữ nguyên hoàn toàn sau khi kiểm chứng đủ 12-tab overflow ([16](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ak_am_screenshots/16-tabbar-overflow-and-nav.png)), `‹`/`›`, `+`, đóng tab cuối, Library Error full-width `1169px`, LeftSidebar `.is-current`, và mobile/tablet spacing.
10. **Các quyết định thiết kế trước đây có bị regression không?** **Không (`RE-RUN PASS`).** Full Vitest `210/210` (`2,402/2,402`), Chromium/Firefox/WebKit `3/3 PASS`, Bookmark rollback, xóa lịch sử không xóa Library/Share link, menu `P/R/S/I/Del`, ErrorBoundaries, Auth V16, và Admin đều bảo toàn.
11. **Có phát sinh toast thừa, lỗi console, overflow, layout shift hoặc request AI không cần thiết không?** **Không (`RE-RUN PASS`).** `0` toast khi chỉnh/khôi phục toolbar hoặc WebGL recovery; `0` `pageErrors`; `0` `consoleErrors`; `0` horizontal overflow / clipping across `20/20` viewports; `0px` More/Share layout shift & `0px` toolbar shift trên `375px..1920px`; `0` `/api/analyze` requests.
12. **Các điều kiện còn thiếu trước P24/P25 là gì?** (1) Nghiệm thu P23 của Owner + chốt `DP-1..DP-5`; (2) Kiểm thử trên thiết bị vật lý (`PHYSICAL_DEVICE_VERIFICATION — NOT RUN`); (3) P24 native `pg_dump -Fc` + `alembic upgrade head` trên `algo-sim-db-1` (`NATIVE_PG_DUMP_RESTORE_VERIFICATION — NOT RUN`); (4) P25 cấp quyền commit/push `origin/main` + xác minh Vercel; (5) Hạ tầng backend VPS/PG (`hoclieu.tech/api/*` `BLOCKED`) & Resend live E2E (`1/4` preserved).

---

## Stages AI–AJ Addendum: Final Interaction Polish, Traceability & Final Delivery Answers (Historical Preserved)

### A1. Stage AI1–AI7 Traceability Matrix

| Item | Scope & Owner Concern | Status | Evidence & Metrics |
|---|---|---|---|
| **AI1** | Baseline, running daemons, BEFORE baseline capture & decision reconciliation | **`FIXED & VERIFIED`** | Baseline `2864d1fb5`, `:3000` Vite & `:3001`/`:8011`/`:5439` AD1 verified active; `6` BEFORE PNGs + `scratch/ai_aj_before_metrics.json` recorded prior to edits |
| **AI2** | Collapsed-by-default 3D toolbar (`[Grip][Icon] Công cụ 3D`, narrow auto-hide `3D`) | **`PRESERVED — OWNER ACCEPTED`** | `tbCollapsed` `151×38` desktop/mobile, expands `217×38`, stays collapsed post-WebGL restore (`RE-RUN PASS`); `3×` consecutive toolbar `3/3 PASS` (`10.814s`, `10.000s`, `9.911s`) |
| **AI3** | Responsive Management Menu Density (`#ws-more-menu`, `#sb-problem-action-menu`) on tablet/mobile without breaking `44×44` hitboxes or desktop fine-pointer sizing | **`FIXED & VERIFIED`** | Removed duplicate `.sb-action-menu-popover` `12px` override (`global.css:23699` now canonical `min-width: 176px; border-radius: 10px; --shadow-elevated`); compact tablet/mobile rules (`max-width: 768px`, `max-width: 480px`, `max-height: 420px`) keep `min-height: 44px` items & internal scroll (`lastItemVisibleWithoutClip: true` on `568×320`), hide hints strictly on `(hover: none) and (pointer: coarse)`, keep `Del/P/R/S/I` hints visible on keyboard tablets (`18-tablet-768-keyboard-hints.png`), eliminate blue pointer click ring (`mouseClickFocusVisible: false`) with crisp `:focus-visible` (`keyboardArrowFocusVisible: true`); `BEFORE -> AFTER` metrics below |
| **AI4** | Menu-scoped `Delete` shortcut (`Del` neutral gray right-aligned hint, confirmation modal `"Xóa khỏi lịch sử?"`, zero delete before confirm, strict guards) | **`FIXED & VERIFIED`** | `"delete"` in `management-menu-utils.tsx`; `#btn-ws-manage-delete` & `#menu-action-delete` expose `aria-keyshortcuts="Delete"` + neutral `rgba(55, 53, 47, 0.45)` `Del` hint aligned identically to `P/R/S/I`; `Delete` opens modal with `deleteApiCallsBeforeConfirm: 0`; Cancel closes silently; confirm emits `0` success toast & preserves Saved Library + `/s/:shareId`; guards block closed menu, repeat, Shift/Ctrl/Meta/Alt, editable/IME targets, blocking modal, guest/sample/shared read-only; verified by `management-menu-shortcuts.test.tsx` (`RE-RUN PASS`) & Chromium/Firefox/WebKit (`RE-RUN PASS`) |
| **AI5** | TabBar navigation/spacing audit + real **Library Error TabBar Narrowing Bug** fix | **`FIXED & VERIFIED`** | TabBar `‹`/`›`/add/close & `11`-tab smooth horizontal overflow verified (`RE-RUN PASS`); Library Error TabBar bug reproduced BEFORE (`mainW: 920px`, `headerW: 872px`, `headerTop: 28px`, Shot `B6`) and fixed via `.app-single:has(> .axo-header.ws-axo-header)` + fallback `:has()` rules (`shell-base.css`, `global.css`) -> AFTER matches normal Library `mainW: 1169px, headerW: 1169px, headerTop: 0` (Shots `09`, `11`) + `axo-runtime-recovery.test.tsx` (`RE-RUN PASS`) |
| **AI6** | Preserved Owner-accepted surfaces (ErrorBoundaries, Silent Success, Non-Cascading Delete, Bookmark unsave/rollback, Auth V16, Composer, Card layout, Bottom Sheet, Playback, Geometry, Admin) | **`PRESERVED — OWNER ACCEPTED`** | Verified visually & functionally in Chromium `151.0`, Firefox `153.0`, WebKit `26.5` (`RE-RUN PASS`, `0` `/api/analyze`, `0` `pageErrors`) and backend `18/18` (`RE-RUN PASS`) |
| **AI7** | Open policy/infra/hardware boundaries (`DP-1..DP-5`, real phones, native `pg_dump`, `hoclieu.tech/api/*`, Resend) | **`PENDING OWNER DECISION` / `NOT RUN` / `BLOCKED`** | `DP-1..DP-5`: `PENDING OWNER DECISION`; Physical hardware: `PHYSICAL_DEVICE_VERIFICATION — NOT RUN`; Native dump/restore: `NATIVE_PG_DUMP_RESTORE_VERIFICATION — NOT RUN`; Prod HTTPS API: `BLOCKED`; Resend: `1/4` preserved |

### A2. BEFORE vs AFTER Measurable UI Comparison (`ai_aj_before_metrics.json` vs `ai_aj_browser_results.json`)

| Surface / Viewport | BEFORE Stage AI | AFTER Stage AI–AJ (Frozen Dist) | Visual Proof |
|---|---|---|---|
| `mobile320_ws` (`320×568`) | `228×240 px` (`32.76%` stage) | **`190.6×228 px` (`26.01%` stage)**, `minItemH: 44 px`, `contained: true` | [B1](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ai_aj_screenshots/before/01-mobile-320-ws-menu-before.png) -> [05](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ai_aj_screenshots/05-mobile-320-ws-menu-after.png) |
| `mobile390_ws` (`390×844`) | `228×240 px` (`17.58%` stage) | **`190.6×228 px` (`13.96%` stage)**, `minItemH: 44 px`, `contained: true` | [B2](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ai_aj_screenshots/before/02-mobile-390-ws-menu-before.png) -> [06](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ai_aj_screenshots/06-mobile-390-ws-menu-after.png) |
| `mobile390_sidebar` (`390×844`) | `179.4×194 px`, conflicting `border-radius: 12px` | **`160.8×184 px`, unified `border-radius: 9px`**, `minItemH: 44 px` | [B5](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ai_aj_screenshots/before/05-mobile-390-sidebar-menu-before.png) -> [17](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ai_aj_screenshots/17-mobile-390-sidebar-menu-after.png) |
| `landscape568_ws` (`568×320`) | `228×214 px`, red `Xóa` half-clipped in screenshot | **`197.4×224 px` (`scrollHeight: 224`)**, `lastItemVisibleWithoutClip: true`, `minItemH: 44 px` | [B3](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ai_aj_screenshots/before/03-mobile-568x320-ws-menu-before.png) -> [07](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ai_aj_screenshots/07-mobile-landscape-568x320-menu-after.png) |
| `tablet768_ws` (`768×1024`) | `228×240 px` (`7.29%` stage) | Touch: **`199.4×228 px` (`6.05%`)**, Keyboard tablet: **`221.8×228 px`** (`Del/P/R/S/I` visible at `right: 748`) | [B4](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ai_aj_screenshots/before/04-tablet-768-ws-menu-before.png) -> [08](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ai_aj_screenshots/08-tablet-768-menu-after.png), [18](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ai_aj_screenshots/18-tablet-768-keyboard-hints.png) |
| Library Error TabBar (`1440×900`) | `mainW: 920 px`, `headerW: 872 px`, `headerTop: 28 px` | **`mainW: 1169 px`, `headerW: 1169 px`, `headerTop: 0 px`** (`headerOverflow: false`, matches normal Library) | [B6](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ai_aj_screenshots/before/06-desktop-1440-library-error-tabbar-before.png) -> [09](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ai_aj_screenshots/09-tabbar-normal.png), [11](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ai_aj_screenshots/11-tabbar-library-error-after.png) |

### A3. Stage AJ Bundle, Latency, Cross-Browser, Stress & Regression Summary (`RE-RUN PASS` on Final Frozen Code)

- **Frozen `frontend/dist` (`142` modules, `28` asset files, `6,275,287 B` raw / `2,018,745 B` gzip, `index.html = 659 B`, `0` eager Three.js/PDF preloads, `landing_loaded_heavy = login_loaded_heavy = library_loaded_heavy = []`):**
  - Entry JS `index-Dp2HRhHX.js`: `541,888 B` (`155,030 B` gzip) · Entry CSS `index-jLw02VIc.css`: `67,736 B` (`11,562 B` gzip)
  - App styles CSS `load-app-styles-bmKxvnQQ.css`: `414,005 B` (`65,413 B` gzip)
  - Lazy chunks: `SimulationWorkspace-HCFFtmO2.js` (`924,236 B` / `281,389 B` gzip), `LeftSidebar-ClJ0RGBM.js` (`44,438 B`), `WorkspaceTabBar-DUVooYwE.js` (`8,845 B`), `LibraryView-dRMMkJGi.js` (`66,841 B`), `vendor-three-DHULwKLh.js` (`568,241 B`), `pdf-AVAxhmeW.js` (`501,336 B`), `pdf.worker.min-CIqJB0yW.mjs` (`1,271,915 B`), `AdminWorkspaceView-g8woflY1.js` (`175,280 B`)
- **Cold / Warm Navigation Median (`n=5`, `1440×900`, `http://localhost:3001`):**
  - `/` (`landing_interactive`): Cold `751.1 ms` (`p95 765.8`) · Warm `438.2 ms` (`p95 451.4`)
  - `/login` (`login_interactive`): Cold `677.3 ms` (`p95 1,294.7`) · Warm `483.1 ms` (`p95 670.0`)
  - `/library` (`library_ready`): Cold `1,184.9 ms` (`p95 1,208.6`) · Warm `1,262.8 ms` (`p95 1,359.0`)
  - Workspace Canvas Ready: Cold `1,084.7 ms` (`p95 1,112.6`) · Warm `1,076.0 ms` (`p95 1,119.2`)
- **30-Cycle In-App GC + 5× WebGL Recovery Stress (`stressTest`):** `inAppGcCyclesCompleted: 30`, `webglRecoveryCycles: 5`, `domNodesDeltaAppGc: 0` (`4,042 -> 4,042`), `listenersDeltaAppGc: 0` (`543 -> 543`), `toastsCount: 0`, `pageErrorCount: 0`, `analyzeApiCalls: 0`. *(Plus `INHERITED EVIDENCE` AG–AH `1860s` / `75`-cycle soak `PASS`.)*
- **AJ5 Frozen Suites (`RE-RUN PASS`):** `npx tsc --noEmit` exit `0`, `npm audit --omit=dev` `0` vulns, `code-index-sync` `3/3` (`47ms`), `3×` toolbar `PASS` (`10.814s`, `10.000s`, `9.911s`), full Vitest `210/210` (`2,401/2,401`, `124.56s`), targeted backend `test_personal_library.py + test_simulation_sharing.py` (`18 passed, 3 warnings` in `73.92s`). *(Plus `INHERITED EVIDENCE` AG–AH SQLite `208` pass, PG16 `10` pass, rehearsal `9/9` SHA-256 parity.)*

### A4. Ten Final Delivery Questions (Factual Answers at `P23`)

1. **Responsive management menu density verified on all desktop/tablet/mobile viewports without breaking `44×44px` hitboxes or desktop fine-pointer usability?** **YES (`RE-RUN PASS`)** — verified across `20/20` viewports (`320×568`..`1920×1080`) + `125%`/`150%` zoom + landscape (`568×320`), `minItemH: 44 px` on all touch/mobile viewports, unified `9px` radius on mobile sidebar, desktop untouched (`228×190` / `206.6×154` with `min-width: 176px`).
2. **Keyboard hints shown cleanly only where appropriate and `Del` matches `P/R/S/I`?** **YES (`RE-RUN PASS`)** — desktop & keyboard-equipped tablet (`18-tablet-768-keyboard-hints.png`) display aligned neutral gray `rgba(55, 53, 47, 0.45)` `P/R/S/I/Del` hints; pure touch screens (`hover: none` and `pointer: coarse`) hide `.axo-menu-kbd-hint`.
3. **Menu-scoped `Delete` confirms first and never deletes immediately?** **YES (`RE-RUN PASS`)** — `Delete` triggers `"Xóa khỏi lịch sử?"` with `deleteApiCallsBeforeConfirm: 0`, Escape/Cancel `0` deletes, confirm `0` toast, and Saved Library + `/s/:shareId` remain intact; all repeat/modifier/IME/editable/closed-menu/blocking-modal/read-only guards pass in `management-menu-shortcuts.test.tsx`.
4. **3D toolbar remains collapsed by default (`[Grip][Icon] Công cụ 3D`)?** **YES (`RE-RUN PASS`)** — `tbCollapsed` `151×38px` (`hasPreservedDotsId: false`, `pDotCount: 0`), `3D` hides dynamically on `320px` when needed, stays collapsed post-WebGL recovery, `3×` consecutive toolbar tests pass.
5. **Library Error TabBar narrowing fixed and normal TabBar navigation preserved?** **YES (`RE-RUN PASS`)** — BEFORE `mainW: 920px / headerW: 872px @ top: 28` -> AFTER `mainW: 1169px / headerW: 1169px @ top: 0` matching normal Library; `11`-tab overflow strip & `‹`/`›`/`+`/close pass.
6. **Preserved features/surfaces verified without regressions?** **YES (`RE-RUN PASS` + `INHERITED EVIDENCE`)** — ErrorBoundaries, silent success policy, non-cascading history delete, Bookmark unsave/rollback, Auth V16, Composer, Cards, Bottom Sheet, Playback, Geometry, Admin, and protected backend/core paths verified intact.
7. **Bundle size & navigation performance clean?** **YES (`RE-RUN PASS`)** — `6,275,287 B` (`2,018,745 B` gzip) across `28` asset files (`142` modules), `0` heavy chunk leaks on `/`, `/login`, `/library`, cold/warm `n=5` medians verified.
8. **Cross-browser compatibility verified?** **YES (Desktop Engines) / `NOT RUN` (Real Phones)** — `Chromium 151.0.7922.34`, `Firefox 153.0`, `Playwright WebKit 26.5` all `PASS` (`0` `pageErrors`, `0` `/api/analyze`); physical devices recorded strictly as `PHYSICAL_DEVICE_VERIFICATION — NOT RUN`.
9. **Stress/memory stability & regressions clean?** **YES (`RE-RUN PASS` + `INHERITED EVIDENCE`)** — `30` in-app GC cycles + `5` WebGL restores (`domNodesDeltaAppGc: 0`, `listenersDeltaAppGc: 0`), Vitest `210/210` (`2,401/2,401`), `tsc --noEmit` exit `0`, `npm audit` `0`, `code-index-sync` `3/3`, backend `18/18` `RE-RUN PASS` (+ AG–AH `208` SQLite, `10` PG16, `31m` soak `INHERITED EVIDENCE`).
10. **Stop status & exact pending blockers?** **HARD STOP at `P23 — OWNER ACCEPTANCE PENDING`** — Pending: Owner visual sign-off + **`DP-1..DP-5`**, `PHYSICAL_DEVICE_VERIFICATION — NOT RUN`, `P24` native `pg_dump -Fc` + live `algo-sim-db-1` migration (`c7e3a1f9d2b4 -> a4d7e2b9c5f1`), `P25` authorized commit/push/Vercel verify, `hoclieu.tech/api/*` VPS/PG provisioning (`BLOCKED`), live Resend E2E (`1/4` preserved).

---

## Baseline Detail — Stages AG1–AG6 & AH1–AH5 (Inherited Reference Record)

---

## 1. Baseline Repository Thực Tế

- **Branch & Commit:** Branch `main` at `HEAD = 2864d1fb58693e8dac55649ab5af25cd405be6ff` (`origin/main = 2864d1fb58693e8dac55649ab5af25cd405be6ff`), local uncommitted working tree preserved for Owner review at `P23`.
- **Parallel Research Worktrees Untouched (`git worktree list`):**
  - `.superpowers/worktrees/geometry-model2-development` -> `b5b0829db` (`[feat/geometry-model2-development]`)
  - `.superpowers/worktrees/local-first-geometry-understanding` -> `38c6efbdb` (`[feat/local-first-geometry-understanding]`)
  - `.superpowers/worktrees/model1-development-optimization` -> `105e70e3b` (`[feat/model1-development-optimization]`)
  - `.superpowers/worktrees/model1-text-capability-performance` -> `c05c1c886` (`[feat/model1-text-capability-performance]`)
- **Index & Merge State Observation:** `git status --short` contains 4 pre-existing unmerged index entries (`UU`) on `backend/tests/test_database_safety_closure.py`, `backend/tests/test_postgres_axo_history_migration.py`, `docs/CODE_INDEX.md`, and `frontend/src/components/AdminWorkspaceView.tsx`. Direct scan confirmed `0` git conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`) in any file, and working-tree content passes all suites; git index was not altered per `P23` freeze rules.
- **Database State Separation:**
  - **Live Docker DB (`algo-sim-db-1`):** Untouched at `c7e3a1f9d2b4` (requires `P24` authorization).
  - **Isolated AD1 Acceptance PG16.6 (`127.0.0.1:5439/algosim_accept`):** Migrated cleanly to `a4d7e2b9c5f1`, freshly re-seeded post-testing via `owner_acceptance_env.py seed`.
- **Protected Paths Left Untouched:** `backend/app/simulation/**`, `backend/app/ai/**`, `frontend/src/simulations/domains/semantic/**`, `frontend/src/data/advanced-geometry-samples.json`, `docs/evaluation/geometry/EVALUATION_CANDIDATE.json`, `package.json`, `package-lock.json`, `frontend/src/data/sample-catalog-meta.ts`, historical frozen reports (`SHARING_EXPORT_ACCEPTANCE_REPORT.md`, `VISUAL_POLISH_ACCEPTANCE_REPORT.md`, `WORKSPACE_MOBILE_REFINEMENT_REPORT.md`, `PERSONAL_LIBRARY_WORKSPACE_FINALIZATION_REPORT.md`, `PRE_RELEASE_ACCEPTANCE_REPORT.md`, `OWNER_FEEDBACK_FINAL_VERIFICATION_REPORT.md`), and frozen `CLASSROOM_SOAK_RESULTS.json`.

---

## 2. Các Quyết Định Owner Được Áp Dụng (AG–AH)

1. **Unified Light-Mode Error Experience & Bounded Recovery (AG2):** Center Library error state cleanly inside main content (keeping Sidebar + TabBar intact; partial Saved API failure keeps `Bài mẫu` usable); streamline Simulation error copy (`"Không thể hiển thị mô hình 3D"`), hide `"Thử lại"` when WebGL is genuinely unsupported while scoping error to canvas; remove legacy `"Ứng dụng gặp lỗi hiển thị"` / `"Khôi phục giao diện"` root card; apply bounded exponential backoff (`autoRetryMax`, `recoveringIndicatorDelayMs`) without reload loops or `/api/analyze` replay.
2. **Silent Success Notification Policy (AG3):** Eliminate success toasts where immediate visual DOM feedback already confirms completion (history deletion `"Đã xóa bài toán"`, Bookmark unsave, pin/unpin, rename, tab/panel/tool/step/camera toggles, UI & WebGL auto-recovery). Retain high-value confirmation toasts (share link copy, library save without clear in-place indicator, admin quota/config saves, failure/rollback alerts, access/data warnings) and preserve Admin Notification Center untouched.
3. **Collapsed-by-Default 3D Toolbar & Responsive Camera Fit (AG4):** Default floating `#floating-toolbar-3d` to collapsed `[Grip] [Icon] Công cụ [3D]` on desktop and mobile when no prior explicit user state exists; hide `3D` dynamically when horizontal clearance against `#playback-pa-capsule` is insufficient; adjust default/reset camera distance (`tinhHeSoThuNhoKhungKhiTran`) when narrow/short/zoomed viewports would clip projected vertices while strictly honoring `if (userAdjustedCamera) return;` across resize and step changes.
4. **Personal Library Step-Count Reconciliation & Icon Clarity (AG5):** Preserve Bookmark unsave in top-right without confirmation modal, page reload, or success toast; roll back cleanly on API failure; reconcile `stepCount` across all 5 sources (`public_sample`, `personal_history`, `shared_link`, saved snapshot, reopened workspace) without hardcoding or modifying Planner; prioritize 8-vertex geometry coordinate check ahead of title fallback in `_infer_solid_family` and distinguish standing triangular prism SVG from cube.
5. **Non-Cascading History Deletion Copy & Semantics (AG6):** Deleting from Sidebar or Workspace `⋯` removes only the personal history entry (and closes any open tab for that problem), keeping Saved Library cards and active `/s/:shareId` links functional; modal title simplified to `"Xóa khỏi lịch sử?"` with explicit non-impact copy and zero success toast.
6. **Policy Boundary:** Adopting these AG1–AG6 behavioral fixes does **not** self-approve **`DP-1..DP-5`**, which remain strictly **`PENDING_OWNER_DECISION`** at `P23`.

---

## 3. Kết Quả AG1–AG6

| Stage | Scope | Status | Verification Proof |
|---|---|---|---|
| **AG1** | Repo/git/worktree preflight & AE–AF backlog reconciliation | **`PASS`** | Confirmed `2864d1fb5`, 4 worktrees intact, `CACHE_VERSION = "166"`, `a4d7e2b9c5f1`, `0` conflict markers |
| **AG2** | Unified Light-Mode Error States (Library, Simulation, Root) & bounded recovery | **`PASS`** | Vitest (`axo-runtime-recovery.test.tsx`, `axo-error-experience.test.tsx`, `error-boundary.test.tsx`, `simulation-error-recovery.test.tsx`), Chromium `:3001` shots `01`–`04`, WebGL unsupported no-retry probe |
| **AG3** | System-wide toast audit & silent-success removal | **`PASS`** | Zero toast on delete (`[]`), bookmark unsave (`[]`), and WebGL recovery (`[]`); Admin save toast (`"Đã lưu cấu hình hạn mức sử dụng mặc định."`, shot `21`) & unsave HTTP 500 rollback toast (`"Không thể bỏ lưu mô phỏng"`, shot `14`) verified |
| **AG4** | Default-collapsed 3D toolbar, drag/touch/kbd, 2-icon bar, camera responsive fit & orbit preservation | **`PASS`** | `geometry-toolbar-interactions.test.tsx` (`3× PASS`), `simulation-viewport-responsive.test.tsx` (`7/7`), `phase-b-views.test.tsx` (`26/26`), `20/20` viewports `fitsCleanly: true` & `overflow: false`, `125%`/`150%` zoom, landscape, orbit preserved, shots `06`–`12`, `18`, `20` |
| **AG5** | Bookmark optimistic unsave/rollback, 5-source `stepCount` reconciliation, prism icon & `_infer_solid_family`, Auth V16 regression | **`PASS`** | Backend `test_personal_library.py` + `test_simulation_sharing.py` (`18/18`), Frontend `personal-library.test.tsx` (`5/5`), `:3001` shots `13a`, `13b`, `14`, `17a`, `17b`, `19`, Cross-Browser `"12 bước dựng 3D"` / `"11 bước dựng 3D"` + `"Bước 11/11"` match |
| **AG6** | History deletion independence (`4`-state matrix, public sample vs personal, modal copy, zero toast) | **`PASS`** | Backend PG16 & SQLite suites, `:3001` shots `05`, `15`, `16`, post-reload Library (`1`) & share preservation (`true`), modal copy `"Xóa khỏi lịch sử?"` |
| **DP-1..DP-5** | Multi-device Personal Library & History/Revoke/Quota policy sign-off | **`PENDING_OWNER_DECISION`** | Baseline implemented & verified in isolated PG16; awaits explicit Owner decision at `P23` |

---

## 4. Kết Quả AH1–AH5

| Stage | Scope | Status | Summary Outcome |
|---|---|---|---|
| **AH1** | Visual & `DESIGN.md` consistency audit | **`PASS`** | All **23 Chromium PNGs** (`01`–`21` incl. `13a/13b`, `17a/17b` + post-soak `22`) visually inspected via `read_file`; Login V16, New Problem Composer, Bottom Sheet, More Menu, Admin UI intact |
| **AH2** | Targeted & frozen functional regression invariants | **`PASS`** | `0` `/api/analyze` calls across all browser runs; `0` reload loops; `0` forbidden toasts; ErrorBoundary isolation, toolbar persistence, step count match, and delete independence confirmed |
| **AH3.1** | 20-viewport matrix (`320×568`..`1920×1080`) + real DPR `125%`/`150%` zoom + mobile landscape | **`PASS`** | `20/20` viewports `overflow: false` & `fitsCleanly: true`; `125%`/`150%` zoom `fitsCleanly: true`; `844×390` & `568×320` landscape `fitsCleanly: true`; `userOrbitPreservedResize: true`, `userOrbitPreservedStep: true` |
| **AH3.2** | Cross-Browser (`Chromium 151.0`, `Firefox 153.0`, `WebKit 26.5`) + Keyboard/Touch/Reduced-Motion/Fullscreen | **`PASS`** | All 3 desktop Playwright browser engines `PASS` (`webglSupported: true`, `pageErrors: []`, `analyzeCalls: 0`); Physical Hardware: **`PHYSICAL_DEVICE_VERIFICATION — NOT RUN`** |
| **AH4** | Bundle isolation, cold/warm `n=5` timings, CDP 25-cycle leak check, fresh `31m` soak + post-soak WebGL recovery | **`PASS`** | `0` heavy chunks leaked on `/`, `/login`, `/library`; CDP `25`-cycle `listenersDelta5To25: 0`, `domNodesDelta5To25: 0`; `1860s` soak (`75` cycles) `geometriesDelta: 0`, `texturesDelta: 0`, DOM flat at `753`, listeners flat at `301`, `0` soak errors, zero-toast WebGL recovery |
| **AH5** | Frozen full regressions, security, PG16 concurrency & isolated PG16 migration rehearsal | **`PASS`** | Frontend `tsc --noEmit` exit 0, `npm audit` `0`, `code-index-sync` `3/3`, `3×` toolbar `3/3`, full Vitest `210/210` (`2,401/2,401`), SQLite `208` pass, PG16 `-m postgres` `10` pass, rehearsal `9/9` SHA-256 parity (`NATIVE_PG_DUMP_RESTORE_VERIFICATION — NOT RUN`) |

---

## 5. Nguyên Nhân Gốc Của Các Lỗi Phát Hiện

1. **Fragmented Error Boundaries & Legacy Recovery Messaging (AG2):**
   - Library boundary fallback (`"Không thể hiển thị thư viện"`) lacked centered frameless alignment inside content slot, failed-chunk state could hide `Bài mẫu` on Saved API error in edge paths, Root boundary rendered legacy boxed copy (`"Ứng dụng gặp lỗi hiển thị"` / `"Khôi phục giao diện"`), and genuine WebGL-unsupported stages risked exposing a futile retry button.
   - Unified under [`AxoErrorExperience.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/AxoErrorExperience.tsx), [`ErrorBoundary.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/ErrorBoundary.tsx), [`App.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/App.tsx), [`LibraryView.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/LibraryView.tsx), and [`shell-base.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/shell-base.css).
   - **Follow-up Test Drift Caught in AH5:** `ErrorBoundary.tsx:240-250` upgraded auto-retry scheduling to bounded exponential backoff (`delay = retryCount > 0 ? Math.min(2000, baseDelay * 2^retryCount) : baseDelay`) with a `260ms` delayed recovering indicator (`hienDangKhoiPhuc: true`), while pre-AG2 unit test `simulation-error-recovery.test.tsx:132` still advanced `vi.advanceTimersByTime(180)` for Crash 2 (requiring `360ms`). Updated only the stale timer expectation (adding strict assertions at `180ms`, `260ms`, and `360ms`), zero product change.
2. **Residual Success Toasts (AG3):**
   - History delete still emitted `"Đã xóa bài toán"` while Bookmark unsave / pin / rename / recovery paths risked redundant confirmation noise despite clear immediate DOM changes. Removed redundant success toasts in [`LeftSidebar.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/LeftSidebar.tsx), [`SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx), [`store.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/state/store.ts), [`library.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/state/library.ts), and [`TopNav.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/TopNav.tsx).
3. **Default-Expanded 3D Toolbar & 150%-Zoom/Compact Cube Clipping (AG4):**
   - `SimulationWorkspace.tsx` previously initialized `tbCollapsed` to `false` on desktop, showing the full bar immediately on new/reset sessions instead of collapsed `[Grip] [Icon] Công cụ [3D]`.
   - When the viewport shrunk vertically/horizontally (e.g., `150%` browser zoom or narrow/short windows), initial camera framing and resize guard (`baoVeTranKhungKhiDoiCo`) lacked projected vertex bounding checks against stage height and `#playback-pa-box`. Adding `tinhHeSoThuNhoKhungKhiTran` in [`scene3d-camera.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/scene3d-camera.ts) & [`scene3d-view.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/scene3d-view.tsx) backs the camera strictly along the current view ray only while `!userAdjustedCamera`.
   - **Browser Probe Root Cause Found & Fixed During AH3:** Initial Chromium run reported `userOrbitPreservedResize: false` / `userOrbitPreservedStep: false` because `OrbitControls` damping continued coasting past a fixed `250ms` wait, causing `camAfterOrbit` to be sampled mid-coast (`~0.5` unit drift after capture). Polling `window.__geo3d_camera_snapshot?.position` until damping settled (`< 0.005` delta) proved exact preservation (`camAfterOrbit === camAfterResize === camAfterStep`, both `true`). Similarly, a cross-browser WebKit step-6 timeout stemmed from reusing the same `BrowserContext` where Step 3 had cached `LibraryView-*.js` in memory/HTTP cache; running the abort probe in a fresh uncached `BrowserContext` confirmed WebKit renders `#btn-library-error-retry` with `0` page errors.
4. **Personal Library Step-Count Discrepancy (`25`/`23` vs `12`/`11`) & Prism Icon Ambiguity (AG5):**
   - **Root Cause:** Raw construction operation logs / semantic DAG event arrays contain ~23–25 fine-grained primitives, whereas pedagogical workspace presentation (`tong`) groups/presents `11` or `12` learning steps. Personal history / save / snapshot paths previously persisted inconsistent or missing `step_count` values vs Workspace `tong`, causing Library cards to diverge from what Workspace rendered when reopened.
   - **Fix:** Propagated authoritative displayed `stepCount` through [`snapshot.py`](file:///d:/Documents/projects/algo-sim/backend/app/sharing/snapshot.py), [`router.py`](file:///d:/Documents/projects/algo-sim/backend/app/library/router.py), [`service.py`](file:///d:/Documents/projects/algo-sim/backend/app/library/service.py) (`_fallback_construction_step_count`, `_valid_positive_steps`, 5-source reconciliation), [`sharing.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/state/sharing.ts), [`ShareSimulationDialog.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/ShareSimulationDialog.tsx), [`library.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/state/library.ts), and `SimulationWorkspace.tsx` (syncing displayed `tong` via `touchServerHistory` once per active history/step count, fixing a TDZ ordering bug on `tong` before declaration). Never hardcoded step counts or altered Planner.
   - **Family Icon Fix:** In `_infer_solid_family`, 8-vertex title keyword fallback previously preempted `_is_cube_by_points(pts)`, and [`family-icons.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/geometry2d/family-icons.tsx) rendered `prism` overly square like `cube`. Reordered geometry check ahead of title fallback and redesigned `GEOMETRY_FAMILY_ICONS.prism` as a standing triangular prism with a distinct triangular top face.
5. **History Deletion Modal Copy Precision (AG6):**
   - Simplified modal title in [`LeftSidebar.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/LeftSidebar.tsx) and [`SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx) to `"Xóa khỏi lịch sử?"` with explicit statement `"Mô phỏng đã lưu và liên kết chia sẻ không bị ảnh hưởng."`, matching `history_hidden_at` non-cascading persistence.

---

## 6. Danh Sách File Thực Sự Thay Đổi

### 6.0. Thay Đổi Trong Stages AI–AJ (So Với Trạng Thái AG–AH)

- **Frontend Production & Styles (`5` files — zero backend, core geometry/AI, public sample, or `package.json` mutations):**
  - [`frontend/src/components/management-menu-utils.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/management-menu-utils.tsx) (added `"delete"` key + `hasBlockingModalOpen` + strict repeat/modifier/IME/editable/closed-menu guards)
  - [`frontend/src/components/SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx) (wired `delete` shortcut to `#ws-more-menu` modal opener + neutral `Del` hint + `aria-keyshortcuts="Delete"`)
  - [`frontend/src/components/LeftSidebar.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/LeftSidebar.tsx) (viewport-clamped compact menu sizing + wired `delete` shortcut to `#sb-problem-action-menu` modal opener + neutral `Del` hint + `aria-keyshortcuts="Delete"`)
  - [`frontend/src/styles/shell-base.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/shell-base.css) (`.app-single:has(> .axo-header.ws-axo-header), .app-single:has(> .ws-home-mobile-tabbar), .app-single:has(> .axo-local-error-slot)` full-width layout rule)
  - [`frontend/src/styles/global.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/global.css) (removed conflicting `12px` `.sb-action-menu-popover` override & restored canonical `min-width: 176px; border-radius: 10px; --shadow-elevated`; added compact mobile/tablet/landscape menu density with `min-height: 44px` touch items & scroll clamping; scoped hint hiding strictly to `(hover: none) and (pointer: coarse)`; kept neutral `Del` color inside `.is-danger`; extended `.app-single:has(...)`; added `.sb-action-menu-item:focus:not(:focus-visible)`)
- **Frontend Tests (`2` files):**
  - [`frontend/src/components/__tests__/management-menu-shortcuts.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/__tests__/management-menu-shortcuts.test.tsx) (`Delete` shortcut modal flow, zero pre-confirm DELETE calls, zero toast, sample/shared permissions, IME/editable/repeat/modifier/blocking-modal guards, `390×844` `>= 44px` hitboxes)
  - [`frontend/src/components/axo-runtime-recovery.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/axo-runtime-recovery.test.tsx) (Library Error full-width `:has()` CSS contract assertions)
- **Existing Acceptance Docs Updated (`9` files under `docs/evaluation/geometry/runs/simulation-sharing-export/`):** `FINAL_ACCEPTANCE_CLOSURE_REPORT.md`, `ACCEPTANCE_CONTRACT.md`, `OWNER_ACCEPTANCE_CHECKLIST.md`, `SCREENSHOT_INDEX.md`, `REGRESSION_RESULTS.json`, `verification_metrics.json`, `backlog_status.json`, `RELEASE_READINESS.md`, `run.json`.

### 6A. Thay Đổi Trong Stages AG–AH (So Với Trạng Thái AE–AF)

- **Backend Production & Tests:**
  - [`backend/app/library/router.py`](file:///d:/Documents/projects/algo-sim/backend/app/library/router.py) (`stepCount` validation & propagation on `POST /api/library/saved`)
  - [`backend/app/library/service.py`](file:///d:/Documents/projects/algo-sim/backend/app/library/service.py) (`_infer_solid_family` 8-vertex precedence, `_fallback_construction_step_count`, `_valid_positive_steps`, 5-source `stepCount` reconciliation)
  - [`backend/app/sharing/snapshot.py`](file:///d:/Documents/projects/algo-sim/backend/app/sharing/snapshot.py) (validated `canonical["stepCount"]`)
  - [`backend/tests/test_personal_library.py`](file:///d:/Documents/projects/algo-sim/backend/tests/test_personal_library.py) (AG5.2/AG5.3/AG6.1/AG6.3 tests)
  - [`backend/tests/test_simulation_sharing.py`](file:///d:/Documents/projects/algo-sim/backend/tests/test_simulation_sharing.py) (snapshot `stepCount` preservation test)
- **Frontend Production, Styles & Tests:**
  - [`frontend/src/App.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/App.tsx) (unified Library/Global error fallbacks, `libraryTabOpen` fix)
  - [`frontend/src/components/AxoErrorExperience.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/AxoErrorExperience.tsx) (streamlined Simulation error copy, hide retry when WebGL unsupported)
  - [`frontend/src/components/ErrorBoundary.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/ErrorBoundary.tsx) (bounded exponential backoff + recovering indicator delay)
  - [`frontend/src/components/LibraryView.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/LibraryView.tsx) (partial Saved error handling keeping `Bài mẫu` usable)
  - [`frontend/src/components/SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx) (default-collapsed 3D toolbar, silent delete/recovery/bookmark toast restraint, `tong` history sync, `displayedStepCount` to share dialog, modal copy)
  - [`frontend/src/components/LeftSidebar.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/LeftSidebar.tsx) (`"Xóa khỏi lịch sử?"` modal copy & silent delete)
  - [`frontend/src/components/ShareSimulationDialog.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/ShareSimulationDialog.tsx) (`displayedStepCount` forwarding)
  - [`frontend/src/components/geometry2d/family-icons.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/geometry2d/family-icons.tsx) (distinct standing triangular `prism` SVG)
  - [`frontend/src/simulations/domains/geometry/scene3d-camera.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/scene3d-camera.ts) (`tinhHeSoThuNhoKhungKhiTran`)
  - [`frontend/src/simulations/domains/geometry/scene3d-view.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/scene3d-view.tsx) (`baoVeTranKhungKhiDoiCo` with `if (userAdjustedCamera) return;`)
  - [`frontend/src/state/library.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/state/library.ts) (`stepCount` across `PendingLibrarySave` & silent unsave + rollback)
  - [`frontend/src/state/sharing.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/state/sharing.ts) (`stepCount` in snapshot payload)
  - [`frontend/src/styles/shell-base.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/shell-base.css) (centered frameless error layout styling)
  - Frontend tests updated for AG2–AG6 contracts: `axo-error-experience.test.tsx`, `axo-runtime-recovery.test.tsx`, `geometry-toolbar-interactions.test.tsx`, `phase-b-views.test.tsx`, `simulation-viewport-responsive.test.tsx`, `visual-polish-stages-f-g-h-i.test.tsx`, `personal-library.test.tsx`, `simulation-error-recovery.test.tsx`.

### 6B. Tổng Quan Working Tree Chưa Commit (`git status --short` So Với `2864d1fb5`)

- **Modified (`M`/`MM`/`UU`):** Backend (`backend/alembic/env.py`, `backend/app/accounts/router.py`, `backend/app/main.py`, `backend/app/persistence/classroom_models.py`, `backend/app/persistence/db.py`, `backend/app/sharing/{router,service,snapshot}.py`, `backend/tests/{test_database_safety_closure,test_postgres_axo_history_migration,test_simulation_sharing}.py`); Docs (`docs/CODE_INDEX.md`, `docs/evaluation/geometry/runs/simulation-sharing-export/{run.json,verification_metrics.json}`); Frontend (`App.tsx`, `AdminWorkspaceView.tsx`, `AuthPageView.tsx`, `AxoErrorExperience.tsx`, `AxoScrollbar.tsx`, `ErrorBoundary.tsx`, `HistoryView.tsx`, `LeftSidebar.tsx`, `LibraryView.tsx`, `ProblemInput.tsx`, `ShareSimulationDialog.tsx`, `SimulationWorkspace.tsx`, `TopNav.tsx`, `WorkspaceTabBar.tsx`, `geometry2d/family-icons.tsx`, `icons.tsx`, `landing/landing-geometry-data.ts`, `scene3d-camera.ts`, `scene3d-semantic-policy.ts`, `scene3d-view.tsx`, `learner-recovery-snapshot.ts`, `sharing.ts`, `store.ts`, `workspace-tab-identity.ts`, `global.css`, `shell-base.css`, `simulation-document-export.ts`, plus 11 `.test.ts`/`.test.tsx` files).
- **Untracked (`??`) In Current Campaign Scope:** `backend/alembic/versions/{f2c9a4e8b1d3,a4d7e2b9c5f1}_*.py`, `backend/app/library/`, `backend/app/persistence/library_models.py`, `backend/tests/{test_personal_library,test_personal_library_concurrency_pg}.py`, `frontend/src/components/{management-menu-utils.tsx,__tests__/management-menu-shortcuts.test.tsx,__tests__/visual-polish-stages-f-g-h-i.test.tsx}`, `frontend/src/state/{auth-navigation-context.ts,library.ts,__tests__/personal-library.test.tsx}`, and campaign docs under `docs/evaluation/geometry/runs/simulation-sharing-export/`. *(Pre-existing `docs/evaluation/geometry/runs/admin-ui-polish/` and `post-merge-cleanup-closure/` untracked artifacts were left untouched.)*

---

## 7. Phạm Vi Giao Diện Được Bảo Toàn

Visually and structurally verified unchanged across Chromium `151.0`, Firefox `153.0`, WebKit `26.5`, and [`ag_ah_screenshots/`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ag_ah_screenshots):
- LeftSidebar navigation, visual-order TabBar `‹`/`›` controls, New Problem Composer ([`20-new-problem-composer-untouched.png`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ag_ah_screenshots/20-new-problem-composer-untouched.png)), Auth V16 + Concept B dedicated `/login` ([`19-login-v16-dedicated-page.png`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ag_ah_screenshots/19-login-v16-dedicated-page.png)), Notion Light Mode palette & typography tokens, Toast component styling, Library card layout & top-right Bookmark placement, Mobile Bottom Sheet ([`11-mobile-bottom-sheet.png`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ag_ah_screenshots/11-mobile-bottom-sheet.png)), 2-icon `#ws-sim-action-bar` (`⋯`, Share — [`12-mobile-more-menu.png`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ag_ah_screenshots/12-mobile-more-menu.png)), Playback P-A capsule, Admin Notification Center, and 3D geometry rendering rules. Export UI triggers remain omitted; Study Info remains in `#ws-more-menu`.

---

## 8. Notification Policy Trước Và Sau (AG3)

| Action / Event | Before (Prior to AG3) | After (AG3–AH Verified) | Evidence |
|---|---|---|---|
| Delete item from History | Emitted `"Đã xóa bài toán"` toast | **No success toast** (immediate Sidebar removal + count update) | `pubSampleDeleteToasts: []`, `personalDeleteToasts: []`, Shot `05`, `XB` all 3 engines `true` |
| Unsave Bookmark on `Đã lưu` | Suppressed or risked feedback noise | **No success toast** (immediate card removal + tab count decrement) | `toastsAfterUnsave: []`, Shot `13b` |
| Unsave API HTTP 500 failure | Rollback + error alert | **Error toast preserved** (`"Không thể bỏ lưu mô phỏng"`) + state restored | `countBeforeFail=4 -> countAfterRollback=4`, Shot `14` |
| WebGL context restore / UI auto-recovery | Previously `"Đã khôi phục mô hình 3D"` in early stage, suppressed in AE4/AG2 | **No success toast** post-recovery (`0` toasts in AG2 & post-31m soak) | `postRecToasts: []`, `postSoakRecoveryToasts: []`, Shots `04`, `22` |
| Pin / Unpin, Rename, Tab/Dock/Tool/Step/Camera | Silent / no noise | **No success toast** (`toolbarInteractionToasts: []`) | `ag4.toolbarInteractionToasts: []` |
| Admin valid quota save | Success confirmation toast + Notification Center | **Preserved** (`"Đã lưu cấu hình hạn mức sử dụng mặc định."`) | Shot `21`, `ag6AndAg3.adminValidToasts` (`1` valid status toast) |

---

## 9. Error Recovery Verification (AG2 & AH2)

Observed in `ag_ah_browser_results.json` (`ag2`) and Vitest (`axo-runtime-recovery.test.tsx`, `axo-error-experience.test.tsx`, `error-boundary.test.tsx`, `simulation-error-recovery.test.tsx`):
- **Library Error State (`01-library-error-state-new.png`):** Center-aligned frameless inside `<main>`, `sidebarAlive: true`, `hasIconLibrary: true`, title `"Không thể tải thư viện"`, description `"Đã xảy ra sự cố khi tải thư viện mô phỏng."`, primary `#0075de` `"Thử lại"`, `legacyCopyPresent: false`. Partial Saved API `HTTP 500` keeps `Bài mẫu` grid functional with all `11` samples (`partialSavedErrOk: true`, `samplesUsableAfterSavedApiFail: true`).
- **Simulation Error State (`02-simulation-error-state-new.png`):** Frameless `"Không thể hiển thị mô hình 3D"` / `"Đã xảy ra sự cố khi hiển thị mô hình."`, primary `"Thử lại"` + secondary `"Quay lại"`, preserving Sidebar & Study Dock. When WebGL is genuinely unavailable (`HTMLCanvasElement.prototype.getContext` returns `null`), failure stays canvas-scoped inside `#stage-3d-box` with **`retryButtonHidden: true`**, `studyDockAlive: true`, `sidebarAlive: true`.
- **Root Error State (`03-root-error-state-new.png`):** Triggered real `ErrorBoundary(mien="root")` -> `<AxoGlobalErrorState>` (`framelessCardCount: 0`), `"Không thể hiển thị nội dung"` / `"Đã xảy ra sự cố khi tải giao diện."`, `#0075de` `"Thử lại"`, `hasLegacyBuggyCopy: false`.
- **Automatic Recovery (`04-auto-recovery-no-toast.png`):** `WEBGL_lose_context` lose + restore recovers cleanly with `zeroRecoveryToast: true`, `toolbarRemainedCollapsed: true`, `0` `/api/analyze` calls, `0` reload loops, and preserved bounded exponential backoff verified by updated unit tests (`180ms` hold -> `260ms` `hienDangKhoiPhuc: true` -> `360ms` retry #2 -> `soLanThuLai: 2` cap).

---

## 10. Toolbar & Responsive Verification (AG4 & AH3)

- **Default Collapsed Pill & Persistence (`06`, `07`, `08`, `09`):** Desktop `1440×900` opens collapsed `[Grip][Icon] Công cụ 3D` (`tbInitial.isCollapsed: true`, `hasPreservedDotsId: false`, `pDotCount: 0`, `overlapWithCapsule: false`), staying collapsed across step change (`afterStepCollapsed: true`), resize (`afterResizeCollapsed: true`), Study Dock toggle (`afterDockToggleCollapsed: true`), and WebGL recovery (`toolbarRemainedCollapsed: true`). Once user expands (`#btn-tb-expand`), it stays expanded across steps (`staysExpandedAfterStep: true`).
- **Narrow 320px `3D` Tag Auto-Hide (`08-mobile-toolbar-auto-hide-3d.png`):** At `320×568` when Playback P-A capsule expands (`capRect.right: 194`), collapsed pill automatically drops `"3D"` (`pillText: "Công cụ"`, `tag3dVisible: false`, `tbRect.left: 209`, `overlapWithCapsule: false`). At `390×844` (`07`), full `"Công cụ3D"` shows cleanly (`tag3dVisible: true`).
- **Drag, Touch, Keyboard, Fullscreen, Reduced Motion:**
  - Mouse drag on `#tb-drag-grip` (`10-toolbar-dragged-position.png`): `dragStaysInStage: true`, `cameraUnmovedByToolbarDrag: true`, `toolbarInteractionToasts: []`.
  - Touch pointer drag (`hasTouch: true`): `touchDragMoved: true`, `cameraUnmovedByTouchDrag: true`.
  - Keyboard (`Enter`/`Escape`): `kbExpanded: true`, `kbCollapsed: true`, `moreMenuOpenAndEscapeClosed: true`.
  - Mobile Action Bar (`12`): `count: 2` (`#btn-sim-more`, `#btn-sim-share`), `44×44px` hitboxes.
  - Fullscreen API probe (`#stage-3d-box.requestFullscreen()`): `fullscreenEnabled: true`, `requested: true`, `entered: true`, `error: null` (`hasDedicatedFsBtn: false` intentional).
  - Reduced motion (`reducedMotion: "reduce"`): `matchesReduce: true`, `canvasPresent: true`, `toolbarCollapsed: true`, `pageErrorCount: 0`.
- **20-Viewport Matrix (`vpMatrix`):** **`20/20` viewports** (`mobile-320x568` through `desktop-1920x1080`) passed with **`overflow: false`**, **`toolbarCollapsed: true`**, **`overlapWithCapsule: false`**, and **`fitsCleanly: true`**.

---

## 11. Camera Fitting Verification (AG4.4 & AH3)

- **`tinhHeSoThuNhoKhungKhiTran` & `baoVeTranKhungKhiDoiCo`:**
  - `20/20` viewports measured projected 3D vertices against stage bounds & `#playback-pa-box` (`topClip = botClip = clipX = overPa = false`, `fitsCleanly: true` on all `20` viewports).
  - **Mobile Bottom Sheet Open (`390×844`, `11`):** `mobile390BoundsWithSheet.fitsCleanly: true` (`minY: 171..maxY: 358` within `stageTop: 46..paTop: 473`).
  - **Mobile Landscape:** `844×390` (`landscape844Bounds.fitsCleanly: true`) and `568×320` (`landscape568Bounds.fitsCleanly: true`).
  - **Real DPR Zoom Equivalence:**
    - `1280×720 @ 1.5x` (`zoom150_1920`, Shot `18`): `fitsCleanly: true`, `minY: 148, maxY: 564 <= paTop: 668`.
    - `960×600 @ 1.5x` (`zoom150_1440`): `fitsCleanly: true`.
    - `1024×640 @ 1.25x` (`zoom125_1280`): `fitsCleanly: true`.
  - **User Orbit Preservation (After OrbitControls Damping Settled):**
    - `camBeforeOrbit`: `[-7.550, 13.381, 8.928]`
    - `camAfterOrbit` (settled): `[0.945, 18.242, 3.958]`
    - `camAfterResize` (`1280×720 -> 1024×768`): `[0.945, 18.242, 3.958]` -> **`userOrbitPreservedResize: true`**
    - `camAfterStep` (`#pa-prev`): `[0.945, 18.242, 3.958]` -> **`userOrbitPreservedStep: true`**

---

## 12. Library Step-Count Reconciliation & Family Icons (AG5)

- **5-Source Reconciliation (`public_sample`, `personal_history`, `shared_link`, saved snapshot, reopened workspace):**
  - `backend/app/library/service.py` + `snapshot.py` + `router.py` + `frontend/src/state/{library,sharing}.ts` + `SimulationWorkspace.tsx` preserve valid per-simulation pedagogical step counts across every persistence/share boundary without hardcoding `12` or altering `Planner`.
  - Live AD1 Student `Đã lưu 4` verified in Chromium `17a`/`17b` and across Chromium/Firefox/WebKit (`steps: ["Đã thu hồi", "12 bước dựng 3D", "11 bước dựng 3D", "12 bước dựng 3D"]`): Student prism item shows `"11 bước dựng 3D"` in Library and opens to **`"Bước 11/11"`** in Workspace (`ag5.wsPrismStepCounter: "Bước 11/11"`).
- **Bookmark Unsave, Rollback & Prism Icon:**
  - `13a -> 13b`: Clicking top-right `#btn-lib-unsave-*` removes available and revoked cards immediately (`revokedUnsavedOk: true`, `toastsAfterUnsave: []`) without opening simulation, modal, or reload.
  - `14`: Injected `DELETE /api/library/saved/*` HTTP 500 cleanly rolls back card count (`4 -> 4`) with error toast `"Không thể bỏ lưu mô phỏng"`.
  - Distinct standing triangular `prism` SVG (`polygon points="4.8,5.4 19.2,5.4 12,9.8"`) verified rendered distinctly from `cube` (`hasCube: true`, `hasPrism: true`).

---

## 13. History Deletion & Data Independence Verification (AG6)

- **Modal Copy (`15-history-delete-modal.png`):** Title `"Xóa khỏi lịch sử?"`, body `"Bài toán “Thiết diện hình chóp S.ABCD cắt bởi mặt phẳng (MNP)” sẽ được xóa khỏi lịch sử của bạn. Mô phỏng đã lưu và liên kết chia sẻ không bị ảnh hưởng. Tab đang mở của bài toán này cũng sẽ được đóng."`.
- **Independence Matrix Verified (`ag6AndAg3`, `test_personal_library.py`, `test_personal_library_concurrency_pg.py`):**
  1. `saved + shared` (`dp2-saved-and-shared`): history deleted from Sidebar (`deletedGoneAfterReload: true`), open Workspace tab closed, Teacher Saved Library (`libPreservedCount: 1`) and public `/s/:shareId` (`sharePreserved: true`, Shot `16`) remain completely functional, `personalDeleteToasts: []`.
  2. `saved only` / `shared only` / `neither` (`dp2-neither`): all 4 combinations tested in Python unit/PG16 tests (`history_hidden_at` set when referenced; hard-deleted when unreferenced; public sample history deletion allowed without deleting system sample or saved copy — verified `pubSampleDeleteToasts: []`).

---

## 14. Browser & Physical Device Coverage

| Target Environment | Version / Mode | Result | Notes & Boundaries |
|---|---|---|---|
| **Chromium Desktop + Emulation** | `151.0.7922.34` (SwiftShader WebGL) | **`PASS`** | Full AH1–AH4 + `20` viewports + `125%`/`150%` zoom + `23` PNGs + `31m` soak + `XB` suite |
| **Mozilla Firefox Desktop** | `153.0` (`webglSupported: true`) | **`PASS`** | Login V16, toolbar default collapsed/toggle, step playback, Study Info, Library `12`/`11` step counts & cube/prism SVG, rollback, share view, history delete (`0` toast), `LibraryErrorState`, `0` pageErrors, `0` `/api/analyze` |
| **Apple WebKit (Playwright Windows)** | `26.5` (`webglSupported: true`) | **`PASS`** | All `XB` checks `PASS` (`0` pageErrors, `0` `/api/analyze`) after isolating Step 6 chunk-abort check to uncached `BrowserContext` |
| **Physical Hardware (iOS Safari, Android Chrome, macOS Safari)** | Real touch devices | **`PHYSICAL_DEVICE_VERIFICATION — NOT RUN`** | No physical device lab attached; manual Owner verification checklist included in [`OWNER_ACCEPTANCE_CHECKLIST.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/OWNER_ACCEPTANCE_CHECKLIST.md) |

---

## 15. Performance Comparison (AG–AH vs AE–AF Baseline)

- **Production Bundle Comparison (`frontend/dist/assets`, `30` files, `index.html = 659 B`, `0` eager Three.js/PDF preloads):**

| Chunk / Asset | AE–AF Baseline (Raw) | AG–AH Frozen (Raw / Gzip) | Delta Raw |
|---|---|---|---|
| Entry JS (`index-Cz7StJ1I.js`) | `540,071 B` (`index-B6ghWGod.js`) | `541,888 B` / `155,034 B` | `+1,817 B` |
| Entry CSS (`index-W0HAGD1O.css`) | `67,273 B` (`index-C64xPuYO.css`) | `67,566 B` / `11,528 B` | `+293 B` |
| Lazy Workspace (`SimulationWorkspace-C90GuOqD.js`) | `922,847 B` (`BuhhP25G.js`) | `924,102 B` / `281,357 B` | `+1,255 B` |
| Lazy Library (`LibraryView-CZYOc6AN.js`) | — | `66,841 B` / `16,697 B` | Isolated |
| Lazy Three (`vendor-three-DHULwKLh.js`) | `568,241 B` | `568,241 B` / `141,704 B` | `0 B` |
| Lazy PDF (`pdf-AVAxhmeW.js`) | `501,336 B` | `501,336 B` / `149,260 B` | `0 B` |
| Lazy PDF Worker (`pdf.worker.min-CIqJB0yW.mjs`) | `1,271,915 B` | `1,271,915 B` / `378,377 B` | `0 B` |
| Lazy Admin (`AdminWorkspaceView-0rHd6HRK.js`) | `175,280 B` | `175,280 B` / `40,438 B` | `0 B` |

- **Route Chunk Isolation:** `landing_loaded_heavy: []`, `login_loaded_heavy: []`, `library_loaded_heavy: []`.
- **Navigation Latency (`n=5`, `1440×900`, `http://localhost:3001`):**
  - `/` (`landing_interactive`): Cold `772.3 ms` (`p95 777.7 ms`) · Warm `455.3 ms` (`p95 475.2 ms`)
  - `/login` (`login_interactive`): Cold `651.4 ms` (`p95 1,124.0 ms`) · Warm `475.1 ms` (`p95 663.4 ms`)
  - `/library` (`library_ready`): Cold `1,187.0 ms` (`p95 1,362.7 ms`) · Warm `1,233.4 ms` (`p95 1,355.2 ms`)
  - Sample -> Workspace Canvas Ready: Cold `1,147.6 ms` (`p95 1,150.1 ms`) · Warm `1,172.3 ms` (`p95 1,204.9 ms`)
- **AH4 CDP 25-Cycle Leak Check (`ag_ah_browser_results.json`):** `listenersDelta5To25: 0` (`304 -> 304`), `domNodesDelta5To25: 0` (`767 -> 767`), `windowListeners: 28` flat, `documentListeners: 8` flat, `canvasListeners: 16` flat, `pool_stats: creations=1, discards=0, maxConcurrentMounts=1, reuses=25`, `consoleErrors: []`, `pageErrors: []`.
- **AH4 Fresh 31-Minute Classroom Soak (`1860s` / `75` cycles via `run_ag_ah_classroom_soak.mjs`, `ag_ah_soak_results.json`, `22-post-soak-webgl-recovery-no-toast.png`):**
  - **Metrics Observed:** `status: "PASS"`, `same_spa_document: true`, `analyze_api_calls: 0`, `geometriesDelta: 0` (`126` constant `t0..t_final`), `texturesDelta: 0` (`1` constant `t0..t_final`), `cdp_dom_nodes` flat at `753` across `t5..t_final` (`+77` initial warmup `t0->t5`), `cdp_js_event_listeners` flat at `301` across `t5..t_final` (`+12` initial warmup `t0->t5`), `pool_stats: creations=1, discards=0, reuses=1->83`, `soakConsoleErrorCount: 0`, `soakPageErrorCount: 0`, `webglRecovery: { ok: true, recoveredCanvasVisible: true, toolbarRemainedCollapsed: true, zeroRecoveryToast: true }`.
  - **Honest Heap Trend Disclosure:** `cdp_js_heap_used_bytes` measured `19,557,276 B` (`t0`) -> `23,745,180 B` (`t5`) -> `24,104,180 B` (`t10`) -> `24,338,056 B` (`t15`) -> `25,164,920 B` (`t20`) -> `25,502,672 B` (`t25`) -> `25,699,372 B` (`t30`) -> `25,583,368 B` (`t_final`) (net `+6,026,092 B` / `+5.75 MiB`, tapering with `-116,004 B` drop `t30 -> t_final`). While flat GPU resources, DOM nodes, and listeners demonstrate stability across 75 cycles on Chromium SwiftShader, a single 31-minute session does not constitute a universal proof of zero memory leak across all engines/workloads.

---

## 16. Frontend & Backend Regression (AH5 — Frozen Code)

| Suite / Check | Exact Outcome |
|---|---|
| `cd frontend ; npx tsc --noEmit` | **PASS** (exit `0`) |
| `cd frontend ; npx npm audit --omit=dev` | **PASS** (exit `0`, `found 0 vulnerabilities`) |
| `cd frontend ; npx vitest run src/code-index-sync.test.ts --maxWorkers=1` | **PASS** (`1 passed (1)`, `3 passed (3)` in `69ms`) |
| `3× npx vitest run src/components/__tests__/geometry-toolbar-interactions.test.tsx --maxWorkers=1` | **PASS ×3** (`3/3` in `19.34s`, `3/3` in `18.37s`, `3/3` in `18.34s`) |
| `cd frontend ; npx vitest run --maxWorkers=2` | **PASS** (`210 passed (210)` files, **`2,401 passed (2,401)`** tests, `0` failed, `132.53s`) |
| `cd backend ; .venv\Scripts\python.exe -m pytest <17 SQLite files> -q` | **PASS** (exit `0`, **`208 passed, 1 deselected, 3 warnings`** in `855.74s`) |
| `cd backend ; .venv\Scripts\python.exe -m pytest -m postgres <4 PG16 files> -q` *(solo, `TEST_POSTGRES_URL` unset)* | **PASS** (exit `0`, **`10 passed, 9 deselected, 2 warnings`** in `204.14s`) |

---

## 17. Data Integrity & Security

- Ownership, IDOR resistance (`404`/`403` across non-owner reads/opens/unsaves/shares), account isolation, revoked share at-rest scrubbing (`title_snapshot = ""`, `simulation_id = ""`, `solid_family = null`, `step_count = 0`, `source_ref = null`), `X-Robots-Tag: noindex, nofollow`, `Cache-Control: no-store`, Open Redirect sanitization on Auth V16 `/login`/`/register`, concurrent PG16 lock hierarchy (`users -> shared_simulations -> saved_simulations` + `lock_user_for_library_mutation`, `0` deadlocks across `10/10` PG16 tests), `0` migration drift, `0` runtime `npm` vulnerabilities, and publication safety verified cleanly via Section 4 audits below.

---

## 18. Migration Readiness

- **Isolated PostgreSQL 16.6 Rehearsal (`run_af_migration_rehearsal.py`, exit `0`, `PASS`):**
  - `alembic/migration_preflight.py`: exit `0` (`SAFE_NO_DESTRUCTIVE_OPERATIONS`).
  - Upgrade chain `c7e3a1f9d2b4 -> e1b4c9d7a2f8 -> f2c9a4e8b1d3 -> a4d7e2b9c5f1`, `alembic check`: `true` (`0` drift).
  - Downgrade to `f2c9a4e8b1d3` -> re-upgrade to `a4d7e2b9c5f1`, `alembic check`: `true`.
  - Cold PGDATA copy & logical cross-DB `psycopg2` snapshot/restore parity: `true`, with `9/9` populated table SHA-256 parity.
  - Confirmed on host PATH (`Get-Command pg_dump, pg_restore, psql`) and portable `.superpowers/pgsql16/pgsql/bin` that native PostgreSQL client binaries (`pg_dump`, `pg_restore`, `psql`) are absent locally; therefore recorded strictly as **`NATIVE_PG_DUMP_RESTORE_VERIFICATION — NOT RUN`**. Live `algo-sim-db-1` stays untouched at `c7e3a1f9d2b4` awaiting `P24`.

---

## 19. Các Quyết Định Chính Sách Còn Pending

- **`DP-1..DP-5` (`PENDING_OWNER_DECISION`):** Refer to [`PERSONAL_LIBRARY_POLICY_DECISIONS.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/PERSONAL_LIBRARY_POLICY_DECISIONS.md) (revoked share tombstone vs prune, non-cascading history delete `DP-2`, 30-item LRU exemption `DP-3`, `PERSONAL_LIBRARY_MAX_ITEMS = 100` cap `DP-4`, fail-closed exposure at `P24` `DP-5`).
- **Operational Deferrals:** Resend live email verification (`1/4` quota preserved, `0` live emails sent), Admin CSV activation live email (`A17-LIVE`), Owner Inbox check (`A14`–`A16`).

---

## 20. Blocker & Hạn Chế Còn Tồn Tại + Hand-Off Next Steps

- **Current Hard Stop Gate:** **`P23 — OWNER ACCEPTANCE PENDING`**.
- **Active Blockers Before Full Production Rollout:**
  1. Owner acceptance sign-off on AG–AH UX/functional closure + explicit **`DP-1..DP-5`** policy approvals (`P23`).
  2. Real mobile device verification (`PHYSICAL_DEVICE_VERIFICATION — NOT RUN`).
  3. Native `pg_dump -Fc` + `pg_restore` verification + authorized live `algo-sim-db-1` migration `c7e3a1f9d2b4 -> a4d7e2b9c5f1` (`P24`).
  4. Authorized `git add <allowlist>`, commit, `push origin main`, and Vercel deploy verification (`P25`).
  5. Production HTTPS backend infrastructure (`hoclieu.tech/api/*`) provisioning (`BLOCKED`, outside current local scope).
  6. Resend live E2E confirmation when authorized by Owner (`1/4` budget preserved).

### Verification Endpoints & Repo Audits

- **Integrated PG16.6 Acceptance App:** `http://localhost:3001` (FastAPI `http://127.0.0.1:8011/api/health`, PG16.6 `127.0.0.1:5439/algosim_accept`, freshly re-seeded)
- **Vite Frontend Dev Server:** `http://localhost:3000`
- **Artifacts:** [`SCREENSHOT_INDEX.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/SCREENSHOT_INDEX.md), [`REGRESSION_RESULTS.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/REGRESSION_RESULTS.json), [`verification_metrics.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/verification_metrics.json), [`OWNER_ACCEPTANCE_CHECKLIST.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/OWNER_ACCEPTANCE_CHECKLIST.md)
