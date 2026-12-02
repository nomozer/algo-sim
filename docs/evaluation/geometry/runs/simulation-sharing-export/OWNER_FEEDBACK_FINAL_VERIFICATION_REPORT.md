# Owner Feedback & Final Verification Report — Stages AE–AF (`simulation-sharing-export`)

- **Campaign:** `simulation-sharing-export` · **Execution Stage:** **Stages AE1–AE6 (Owner Feedback Fixes) & AF1–AF5 (Final Verification)**
- **Reconciled Git Baseline (`HEAD` & `origin/main`):** `2864d1fb58693e8dac55649ab5af25cd405be6ff` (`2864d1fb5` — clean uncommitted working tree held strictly before `P25`)
- **Runtime Cache Contract (`backend/app/main.py`):** `CACHE_VERSION = "166"`
- **Target Alembic Head (`backend/alembic/versions/`):** `a4d7e2b9c5f1` (`c7e3a1f9d2b4 -> e1b4c9d7a2f8 -> f2c9a4e8b1d3 -> a4d7e2b9c5f1`)
- **Overall Gate Verdict:** **`P23 — OWNER ACCEPTANCE PENDING`**

---

## 1. Executive Summary & Overall Verdict

Stages **AE1–AE6** addressed all Owner-identified behavioral, UX, architectural, and stability gaps from direct inspection of Stages AC–AD, followed by full end-to-end **AF1–AF5** verification on frozen production build artifacts served through persistent PostgreSQL 16.6 (`http://localhost:3001`, API `:8011`, PG `:5439`, Alembic `a4d7e2b9c5f1`).

- **Engineering Fixes Closed (AE1–AE6 + AF3.1):**
  - **AE1:** Independent, non-cascading History deletion (`history_hidden_at` soft-hide when referenced by Saved Library or shares; hard-delete when unreferenced) + updated DP-2 confirmation copy.
  - **AE2:** Unified direct Auth V16 routing (`/login`, `/register`) with complete removal of `AuthGateModal` popup, strict Open Redirect blocklist, single-use post-login `pendingAuthSave` & state restoration (`libraryTab`, `activeTabId`, `sheetSnap`, `openShareDialog`), revoked-share refusal, and cross-account session scrubbing.
  - **AE3:** Isolated React `ErrorBoundary` regions (`sidebar`, `library`, `study-dock`, `main`, `root`), `autoRetryMax={1}`, delayed `"Đang khôi phục giao diện..."`, and frameless Light Mode `<AxoGlobalErrorState>` / `<AxoErrorExperience>` recovery.
  - **AE4:** Removal of redundant `"Đã khôi phục mô hình 3D"`, pin, duplicate rename, and duplicate `ShareSimulationDialog` copy/error toasts; normalized auto-dismiss durations (`3200ms` / `5000ms` / `6000ms`); Admin Notification Center preserved intact.
  - **AE5:** Restored collapsed `[Grip] [Icon] Công cụ [3D]` compact pill, completely removed `#tb-preserved-dots` and `[id^="p-dot-"]` colored indicators, and added live `ResizeObserver` `showCompact3dTag` collision detection against `#playback-pa-capsule`.
  - **AE6:** Top-right monochrome filled Bookmark toggle `#btn-lib-unsave-*` (`44×44` `::before` touch target) with footer `"Bỏ lưu"` removed, non-nested open trigger, 7-family `_infer_solid_family` (`cube` precedence over `PRISM_LIKE`), distinct Student personal cube fixture title, revoked tombstone without `"Mở →"`, and `:focus:not(:focus-visible)` pointer vs keyboard ring distinction.
  - **AF3.1:** Fixed Three.js `OrbitControls` `controlsRoot` detached-DOM `keydown`/`keyup` cleanup in `scene3d-view.tsx` and window drag listener cleanup in `AxoScrollbar.tsx`.
- **Gate Verdict:** **`P23 — OWNER ACCEPTANCE PENDING`** — No `git commit`, `git merge`, `git push`, live `algo-sim-db-1` migration, production deploy, or live Resend email (`1/4` quota preserved) was executed.

---

## 2. Git Baseline, Scope Integrity & Frozen Paths Audit

- **Base Commit:** `2864d1fb58693e8dac55649ab5af25cd405be6ff` (`origin/main == HEAD`).
- **Protected Paths Left Untouched (`0` modifications):**
  - Core simulation solver & AI extraction: `backend/app/simulation/**`, `backend/app/ai/**`
  - Semantic domain: `frontend/src/simulations/domains/semantic/**`
  - Frozen evaluation catalog & manifests: `frontend/src/data/advanced-geometry-samples.json`, `docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json`
  - Package manifests: `package.json`, `package-lock.json`
  - Admin workspace module: `frontend/src/components/AdminWorkspaceView.tsx`
  - Historical frozen campaign reports (`SHARING_EXPORT_ACCEPTANCE_REPORT.md`, `VISUAL_POLISH_ACCEPTANCE_REPORT.md`, `WORKSPACE_MOBILE_REFINEMENT_REPORT.md`, `PERSONAL_LIBRARY_WORKSPACE_FINALIZATION_REPORT.md`, `PRE_RELEASE_ACCEPTANCE_REPORT.md`) and all secondary research worktrees.
- **Documentation & Index Sync:** [`docs/CODE_INDEX.md`](file:///d:/Documents/projects/algo-sim/docs/CODE_INDEX.md) updated cleanly with `a4d7e2b9c5f1` and `auth-navigation-context.ts`; `src/code-index-sync.test.ts` verified **PASS (`3/3`)**.

---

## 3. Environment & Infrastructure Matrix

| Surface | Endpoint / Target | Config / Revision | Status |
|---|---|---|---|
| **AD1 Acceptance App** | `http://localhost:3001` | Built `frontend/dist` (`5.10s`, 142 modules) + Static Proxy | **RUNNING (`HTTP 200`)** |
| **AD1 FastAPI Backend** | `http://127.0.0.1:8011` | `ALLOW_LIVE_AI=0`, `HYBRID_ROUTE_MODE=staging-replay`, `ALGOSIM_DISABLE_DOTENV=1` | **RUNNING (`HTTP 200 /api/health`)** |
| **AD1 PostgreSQL 16.6** | `127.0.0.1:5439/algosim_accept` | Portable PG 16.6, Alembic head **`a4d7e2b9c5f1`** | **RUNNING & VERIFIED** |
| **Frontend Vite Dev Server** | `http://localhost:3000` | HMR dev server (`task-17186`) | **RUNNING (`HTTP 200`)** |
| **Live DB (`algo-sim-db-1`)** | Container untouched | Revision remains **`c7e3a1f9d2b4`** | **UNTOUCHED UNTIL `P24`** |
| **Production API (`hoclieu.tech/api/*`)** | Remote VPS / Managed PG | Infrastructure not provisioned | **`BLOCKED`** |
| **Resend Quota** | Live email verification | `0` live emails sent in Stages AE–AF | **DEFERRED (`1/4` preserved)** |

---

## 4. AE1 — Independent History Deletion & New DP-2 Implementation

- **Database Schema (`a4d7e2b9c5f1`):** Added nullable `history_hidden_at` (`TIMESTAMP WITHOUT TIME ZONE NULL`) to `learning_history_entries` via [a4d7e2b9c5f1_add_history_hidden_at_to_learning_history.py](file:///d:/Documents/projects/algo-sim/backend/alembic/versions/a4d7e2b9c5f1_add_history_hidden_at_to_learning_history.py).
- **Backend Mechanics ([`accounts/router.py`](file:///d:/Documents/projects/algo-sim/backend/app/accounts/router.py), [`library/service.py`](file:///d:/Documents/projects/algo-sim/backend/app/library/service.py)):**
  - `DELETE /api/history/{entry_id}` and bulk/clear history delete acquire `lock_user_for_library_mutation` cleanly, check active `SavedSimulation` (`source_type='personal_history'`) and unrevoked `SharedSimulation` (`history:<key>` / `edited-hist:<id>`) references: if referenced -> stamp `history_hidden_at = now` (`soft-hide`), else hard-delete row.
  - `GET /api/history` filters `history_hidden_at IS NULL`; LRU 30-item pruning counts only active (`history_hidden_at IS NULL`) entries; unsave/revoke cleanup prunes now-unreferenced hidden rows.
- **Frontend UI & Live Verification ([`LeftSidebar.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/LeftSidebar.tsx), [`SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx), [`store.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/state/store.ts)):**
  - Modal copy observed live in `:3001`: *"Bài toán “Thiết diện hình chóp S.ABCD cắt bởi mặt phẳng (MNP)” sẽ được xóa khỏi lịch sử của bạn. Các mô phỏng đã lưu trong thư viện và liên kết chia sẻ không bị ảnh hưởng. Tab đang mở của bài toán này cũng sẽ được đóng."* ([`07`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/07-ae1-dp2-delete-modal-saved-and-shared.png)).
  - Deleting `dp2-saved-and-shared` removed it immediately from sidebar (`historyPresentImmediately: 0`) and after `page.reload()` (`historyPresentAfterReload: 0`), closed its workspace tab ([`08`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/08-ae1-post-delete-history-and-tab-closed.png)), while preserving Teacher's Saved Library card (`savedPreservedCount: 1`, [`09`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/09-ae1-post-reload-library-and-share-preserved.png)) and active share (`sharedLinkStillActive: true`); deleting `dp2-neither` hard-deleted it (`neitherCountAfterReload: 0`, [`10`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/10-ae1-dp2-delete-modal-neither.png)).

---

## 5. AE2 — Unified Auth V16 Direct Routing & Single-Use Post-Login Restoration

- **Elimination of `AuthGateModal` Popup:** Unauthenticated save clicks on `/s/:shareId` or Library `Đã lưu` record `IntendedDestination` in [`auth-navigation-context.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/state/auth-navigation-context.ts) (`sessionStorage`-authoritative `peekIntendedDestination()`) and route straight to Auth V16 `/login` or `/register` ([`11`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/11-ae2-guest-share-direct-login-v16.png), `modalCountAtGuestSave: 0`, `modalCountAtLibrarySaved: 0`).
- **Live `:3001` Verified Behaviors ([`ae_af_browser_results.json`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/scratch/ae_af_browser_results.json)):**
  - Guest `/s/:shareId` -> Save -> `/login` V16 -> auto-return to `/s/:shareId`, single-use `pendingAuthSave` executes once, persists on reload without duplication (`duplicateSavedTitlesCount: 1`, [`12`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/12-ae2-post-login-share-restored-and-saved.png)).
  - Guest Library `Đã lưu` -> `Đăng nhập` -> `/login` -> returns cleanly to `/library` with `#lib-tab-saved` active (`savedTabSelectedAfterLogin: "true"`, [`13`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/13-ae2-post-login-restored-library-tab.png)).
  - Open Redirect sanitization: `/login?next=https://evil.com` -> `http://localhost:3001/app`, `/login?next=//evil.com/phish` -> `http://localhost:3001/app` (`openRedirectBlocked: true`).
  - Revoked share post-login refusal: Teacher revoked `tempShare` while Student paused on `/login` -> post-login refused save cleanly (`savedEvenThoughRevoked: false`).
  - Fresh `/register` flow from `/app` returns newly registered Student cleanly to `http://localhost:3001/app` ([`14`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/14-ae2-post-register-restored-workspace.png)).

---

## 6. AE3 — ErrorBoundary Isolation, Light-Mode Global Fallback & Chromium ES Module Cache Behavior

- **Architecture ([`ErrorBoundary.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/ErrorBoundary.tsx), [`App.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/App.tsx), [`shell-base.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/shell-base.css)):**
  - Isolated error boundaries cover `sidebar`, `library`, `study-dock`, `main`, and `root` with `autoRetryMax={1}`, `recoveringIndicatorDelayMs={260}`, `onBeforeRetry={resetFailedLazyChunks}`, delayed `"Đang khôi phục giao diện..."`, and frameless Light Mode `<AxoGlobalErrorState>` (`"Không thể hiển thị nội dung"` + safe contextual `"Quay lại"`) / `<AxoErrorExperience>`.
- **Real-Bundle Browser Findings (`:3001`):**
  - Aborting `**/assets/LibraryView-*.js` isolates crash cleanly to `mien="library"` (`"Không thể hiển thị thư viện / Đã xảy ra sự cố khi tải thư viện mô phỏng. / Thử lại"`) while `.axo-left-sidebar` stays live (`sidebarAliveDuringLibCrash: true`, [`15`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/15-ae3-local-library-boundary-recovery.png)); clicking `"Thử lại"` recovers via `window.location.reload()` (`recoveredLibraryViaRetryReload: true`).
  - Aborting `**/assets/SimulationWorkspace-*.js` isolates crash cleanly to `mien="main"` frameless Light Mode `<AxoErrorExperience>` (`"Không thể hiển thị mô hình 3D"`, `backBtnCount: 1`, `sidebarAliveDuringMainCrash: true`, [`16`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/16-ae3-main-error-experience-frameless.png)); clicking `"Quay lại"` recovers to `#library-cards-grid` (`recoveredAfterBack: true`).
  - **Chromium ES Module Map Observation:** Because Chromium's WHATWG ES Module Map caches failed dynamic `import()` URLs per Document (`libFetchCountDuringAbort: 1`), in-document `autoRetryMax={1}` heals React render faults in-place (verified across `error-boundary.test.tsx` & `axo-runtime-recovery.test.tsx`) while network-poisoned Vite ES module chunks cleanly escalate to manual `"Thử lại"` (`window.location.reload()`) or contextual `"Quay lại"`. Root-level `<AxoGlobalErrorState>` is additionally covered by Vitest (`error-boundary.test.tsx` & `axo-runtime-recovery.test.tsx`).

---

## 7. AE4 — Notification / Toast Restraint & Duration Normalization

- Removed redundant `"Đã khôi phục mô hình 3D"` toast on WebGL restore, `"Đã ghim"` / `"Bỏ ghim"` pin toasts, duplicate rename toast when unchanged, and duplicate `ShareSimulationDialog` copy/error toasts.
- Standardized auto-dismiss timings in [`TopNav.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/TopNav.tsx): `3200ms` standard (`5000ms` with action, `6000ms` error/warning). Admin Notification Center remains untouched.
- Verified live on reload (`observedRestoreToasts: []`, `forbiddenToastFound: false`, [`17`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/17-ae4-silent-restore-and-clean-toasts.png)) and immediately after 31-minute soak `WEBGL_lose_context` recovery ([`24`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/24-renderer-recovery-post-soak.png)).

---

## 8. AE5 — Restored Compact 3D Tools Pill & Dynamic Collision Detection

- Restored `[Grip] [Icon] Công cụ [3D]` collapsed pill in [`SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx) and [`global.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/global.css), deleted `#tb-preserved-dots` and all `#p-dot-*` elements (`hasPreservedDotsId: false`, `pDotCount: 0` across all 16 viewports).
- Replaced fixed width CSS suppression (`@container (max-width: 450px)`) with dynamic `ResizeObserver` `showCompact3dTag` measurement against `#playback-pa-capsule`:
  - `320×568` compact capsule (`capRect.right: 164`, `tbRect.left: 179`): displays `"Công cụ 3D"` cleanly (`width: 133px`, [`01`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/01-workspace-mobile-320x568-compact-tools.png)).
  - `320×568` with `#playback-pa-capsule` expanded (`capRect.right: 194`): dynamically hides `3D` badge (`pillText: "Công cụ"`, `tag3dVisible: false`, `width: 103px`, `tbRect.left: 209`, zero overlap).
  - Desktop `1440×900` supports toggling between default expanded tools ([`05`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/05-workspace-desktop-1440x900-expanded-tools.png)) and collapsed `[Grip][Icon] Công cụ [3D]` pill ([`04`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/04-workspace-desktop-1440x900-compact-tools.png)).

---

## 9. AE6 — Personal Library Bookmark Cards, 7-Family Icons & Focus Styling

- **Bookmark Toggle & Card Hierarchy ([`LibraryView.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/LibraryView.tsx), [`global.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/global.css)):**
  - Replaced footer `"Bỏ lưu"` buttons (`hasFooterUnsave: false`) with top-right monochrome filled Bookmark icon button `#btn-lib-unsave-*` (`30×30` visual, `44×44` `::before` touch area verified on `390×844`), separated from stretched card open button (`nestedInteractive: false`), present on both available & revoked cards.
  - Revoked card retains top-right Bookmark unsave control while omitting `"Mở →"` (`hasOpenControl: false`, `anyOpenText: false`, `leakedRevokedSecret: false`, [`19`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/19-ae6-library-saved-bookmark-icons-desktop.png), [`20`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/20-ae6-library-saved-mobile-390x844.png)).
- **7-Family Iconography & Student Fixture Parity ([`backend/app/library/service.py`](file:///d:/Documents/projects/algo-sim/backend/app/library/service.py), [`family-icons.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/geometry2d/family-icons.tsx)):**
  - Fixed `_infer_solid_family` to classify explicit `"lập phương"` and 8-vertex cube geometry ahead of Route D's `PRISM_LIKE` fallback; Student `Đã lưu` returns distinct families (`pyramid`, `prism`, `cube`, `None`) with distinct Student cube title `"Hình lập phương cá nhân — Ôn tập thiết diện (bản lưu riêng)"`.
- **Pointer vs Keyboard Focus:** `:focus:not(:focus-visible)` hides pointer click outlines (`matchesFocusVisible: false`, `outlineStyle: "none"`, [`21`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/21-ae6-library-pointer-click-no-focus-ring.png)) while keyboard `Tab`/`Arrow` preserves `:focus-visible` outlines (`matchesFocusVisible: true`, [`22`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/22-ae6-library-keyboard-focus-visible.png)).

---

## 10. AF3.1 — Listener Leak Remediation, V8 HeapSnapshot Retainer Proof & CDP 25-Cycle Diagnostic

- **Fixes Implemented:**
  - [`scene3d-view.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/scene3d-view.tsx): Attached `container.appendChild(renderer.domElement)` **before** instantiating `OrbitControls`, captured `controlsRoot`, and removed `_interceptControlDown`/`_interceptControlUp` on `controlsRoot` when `renderer.domElement.getRootNode() !== controlsRoot` inside `dispose()`.
  - [`AxoScrollbar.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/AxoScrollbar.tsx): Added unmount cleanup for `dragCleanupRef` window listeners and `hideTimerRef`.
- **Harness Retainer Discovery via V8 HeapSnapshot:** Initial Playwright runs (`page.locator().click()`) recorded `+480` listeners (`326 -> 941`) and `+15,015` nodes across 25 cycles; V8 HeapSnapshot BFS confirmed the retainer chain was Playwright's DevTools handle (`synthetic:(Global handles) --(internal:23 / DevTools console)--> native:<article class="lib-card">`). Switching `[7/7]` to pure DOM clicks (`el.click()`) eliminated the harness artifact completely:

| Cycle | `cdpNodes` | `jsEventListeners` | `windowListeners` | `documentListeners` | `canvasListeners` | `geometries` | `textures` | `pool_stats.reuses` |
|---|---|---|---|---|---|---|---|---|
| `c0` | `676` | `289` | `28` | `8` | `16` | `126` | `1` | `0` |
| `c5` | `767` | `304` | `28` | `8` | `16` | `173` | `1` | `5` |
| `c10` | `649` | `282` | `28` | `8` | `16` | `79` | `1` | `10` |
| `c15` | `678` | `287` | `28` | `8` | `16` | `130` | `1` | `15` |
| `c20` | `741` | `299` | `28` | `8` | `16` | `126` | `1` | `20` |
| `c25` | `767` | `304` | `28` | `8` | `16` | `173` | `1` | `25` |

- **Deltas (`c5 -> c25`):** **`listenersDelta5To25: 0`**, **`domNodesDelta5To25: 0`**, **`windowListenersDelta0To25: 0`**, **`documentListenersDelta0To25: 0`**, **`canvasListenersDelta0To25: 0`**, **`consoleErrors: []`**, **`pageErrors: []`**.

---

## 11. AF3.2 — Genuine 31-Minute (`1860s`) Classroom Soak & Post-Soak WebGL Recovery

Executed continuously on `http://localhost:3001` via `scratch/run_af_classroom_soak.mjs` (`SOAK_MINUTES=31`), telemetry written to [`CLASSROOM_SOAK_RESULTS.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/CLASSROOM_SOAK_RESULTS.json):

| Checkpoint | Elapsed (`s`) | `same_spa_document` | `cdp_js_heap_used_bytes` | `cdp_dom_nodes` | `dom_all_elements` | `cdp_js_event_listeners` | `geometries` | `textures` | `pool_stats.reuses` |
|---|---|---|---|---|---|---|---|---|---|
| `baseline_0s` | `0` | `true` | `16,156,372` | `676` | `488` | `289` | `126` | `1` | `0` |
| `baseline_60s` | `60` | `true` | `19,616,768` | `676` | `488` | `289` | `128` | `1` | `0` |
| `t0` | `0` | `true` | `19,559,640` | `676` | `488` | `289` | `126` | `1` | `1` |
| `t5` | `300` | `true` | `23,709,296` | `753` | `556` | `301` | `126` | `1` | `14` |
| `t10` | `600` | `true` | `24,107,604` | `753` | `556` | `301` | `126` | `1` | `27` |
| `t15` | `926` | `true` | `24,358,132` | `753` | `556` | `301` | `126` | `1` | `40` |
| `t20` | `1201` | `true` | `25,166,416` | `753` | `556` | `301` | `126` | `1` | `52` |
| `t25` | `1525` | `true` | `25,426,972` | `753` | `556` | `301` | `126` | `1` | `65` |
| `t30` | `1800` | `true` | `25,488,516` | `753` | `556` | `301` | `126` | `1` | `77` |
| `t_final` | `1860` | `true` | `25,570,656` | `753` | `556` | `301` | `126` | `1` | `81` |

- **Verdict:** **`PASS`** · **`73` total cycles** · **`analyze_api_calls: 0`** · **`geometriesDelta: 0`** · **`texturesDelta: 0`** · **`soakConsoleErrorCount: 0`** · **`soakPageErrorCount: 0`** · `t5..t_final` DOM nodes constant (`753`) & listeners constant (`301`) across all 26 minutes · `WEBGL_lose_context` recovery `ok: true, recoveredCanvasVisible: true` ([`24`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/24-renderer-recovery-post-soak.png)).

---

## 12. AF2.1–AF2.3 — Bundle Audit, Route Chunk Isolation & Cold/Warm Performance

- **Built Asset Footprint (`frontend/dist/assets`, `30` files total):**
  - Eager entry: `index-B6ghWGod.js` (`540,071` bytes) + `index-C64xPuYO.css` (`67,273` bytes)
  - Lazy workspace/heavy chunks: `SimulationWorkspace-BuhhP25G.js` (`922,847` bytes), `vendor-three-DHULwKLh.js` (`568,241` bytes), `pdf-AVAxhmeW.js` (`501,336` bytes), `pdf.worker.min-CIqJB0yW.mjs` (`1,271,915` bytes), `AdminWorkspaceView-DJSythFm.js` (`175,280` bytes)
- **Route Chunk Isolation (`forbidden = /vendor-three-|SimulationWorkspace-|pdf-|pdf\.worker/i`):**
  - `landing_loaded_heavy`: `[]` · `login_loaded_heavy`: `[]` · `library_loaded_heavy`: `[]`
- **Cold / Warm `n=5` Render Timings (`1440×900`, `http://localhost:3001`, `0` `/api/analyze` calls):**

| Route / Transition | Cold `n=5` Median (`p95`) | Warm `n=5` Median (`p95`) |
|---|---|---|
| `/` (`landing_interactive`) | `828.9 ms` (`874.0 ms`) | `507.9 ms` (`528.1 ms`) |
| `/login` (`login_interactive`) | `683.9 ms` (`1755.9 ms`) | `460.1 ms` (`469.5 ms`) |
| `/library` (`library_ready`) | `1,216.6 ms` (`1,374.9 ms`) | `1,360.0 ms` (`1,367.3 ms`) |
| Sample -> Workspace Canvas Ready | `919.9 ms` (`1,030.7 ms`) | `945.7 ms` (`1,014.1 ms`) |

---

## 13. AF2.4 — 16-Viewport Responsive Matrix, Zoom, Reduced Motion & Fullscreen

- **Responsive Matrix:** All **`16/16`** viewports (`320×568` through `1920×1080`) recorded **`docOverflow: false`**, **`badgeActionOverlap: false`**, **`badgeEllipsisOk: true`**, **`headerOverlap: false`**, **`overlapWithCapsule: false`**, **`hasPreservedDotsId: false`**, **`pDotCount: 0`** ([`MOBILE_INTERACTION_VERIFICATION.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/MOBILE_INTERACTION_VERIFICATION.md)).
- **Accessibility & Viewport Extensions:** `zoom125Overflow: false`, `zoom150Overflow: false` ([`06`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/06-workspace-desktop-1920x1080-zoom-150.png)), `reducedMotionPlayHidden: true`, `#stage-3d-box` `requestFullscreen()` -> `fsActive: true` + clean exit.

---

## 14. AF4.1 — Frontend Build, Full Vitest, `3×` Toolbar Stability & Security Audit

| Verification Command | Outcome | Verbatim Metrics |
|---|---|---|
| `cd frontend ; npx tsc -b && npm run build` | **PASS** | Exit `0`, `142 modules transformed`, built in `5.10s` |
| `cd frontend ; npx vitest run --maxWorkers=2` | **PASS** | Exit `0`, **`210 passed (210)` files, `2399 passed (2399)` tests, `0` failed, `143.36s`** |
| `npx vitest run src/components/geometry-toolbar-interactions.test.tsx --maxWorkers=1` (`3×`) | **PASS ×3** | Run 1: `3/3` (`18.57s`) · Run 2: `3/3` (`17.42s`) · Run 3: `3/3` (`13.62s`) |
| `npx vitest run src/code-index-sync.test.ts --maxWorkers=1` | **PASS** | Exit `0`, `1 passed (1)` (`3/3` tests, `53ms`) |
| `npm audit --omit=dev` | **PASS** | Exit `0`, `found 0 vulnerabilities` |

---

## 15. AF4.2 — Backend Targeted Regression Union & Ephemeral PG16 Suite

| Verification Command | Outcome | Verbatim Metrics |
|---|---|---|
| 17-file SQLite union (`pytest ... -q`, `task-18356`) | **PASS** | Exit `0`, **`204 passed, 1 deselected, 3 warnings in 672.12s (0:11:12)`** |
| 4-file PG16 suite (`pytest -m postgres ... -v`, `task-18440`) | **PASS** | Exit `0`, **`10 passed, 9 deselected, 2 warnings in 133.54s (0:02:13)`** |

---

## 16. AF3.3 & AC5 — PostgreSQL 16.6 Concurrency, Lock Ordering & At-Rest Privacy

Full telemetry in [`CONCURRENCY_VERIFICATION_RESULTS.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/CONCURRENCY_VERIFICATION_RESULTS.json): verified all 10 PG16 integration & concurrency tests including `test_af3_new_dp2_history_delete_concurrency_matrix` (AE1 `history_hidden_at` soft-hide + Saved/Share preservation + re-save key reuse + hard-delete cleanup after reference removal under `lock_user_for_library_mutation` with zero `40P01` deadlocks), `DP-4` `99->100->101` barrier, revoke at-rest scrub, `X-Robots-Tag: noindex, nofollow`, and concurrent Admin account deletions.

---

## 17. AF4.6 — Isolated PG16.6 Backup, Restore & Alembic Migration Rehearsal

Full report in [`MIGRATION_READINESS.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/MIGRATION_READINESS.md):
- `run_af_migration_rehearsal.py` (`PASS`): upgraded `c7e3a1f9d2b4 -> e1b4c9d7a2f8 -> f2c9a4e8b1d3 -> a4d7e2b9c5f1`, `alembic check` `true` after upgrade, `downgrade f2c9a4e8b1d3 -> upgrade head` + `alembic check` `true`, `9/9` pre-existing table SHA-256 parity verified, nullable `history_hidden_at` column verified.
- **`NATIVE_PG_DUMP_RESTORE_VERIFICATION — NOT RUN`:** Portable PG16.6 omits `pg_dump.exe` / `pg_restore.exe` / `psql.exe` and Docker Desktop service is stopped.

---

## 18. Policy Decisions Status (`DP-1..DP-5`)

Per [`PERSONAL_LIBRARY_POLICY_DECISIONS.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/PERSONAL_LIBRARY_POLICY_DECISIONS.md), **`DP-1` through `DP-5` remain strictly `PENDING OWNER DECISION`** awaiting Owner review at **`P23`**, including the Stage AE1 addendum implementing non-cascading History deletion (`DP-2`) via `history_hidden_at`.

---

## 19. Governance, Evaluation Candidate, Docs IA & Publication Safety Audits

| Audit Check | Outcome | Verbatim Observed Result |
|---|---|---|
| `backend/scripts/freeze_evaluation_candidate.py --verify-historical` | **PASS** | Exit `0` (`fa4a8f6dc`, `161` files, tree prefix `fa81ee0b86a86211…`, `git_head_provenance=True`) |
| `backend/scripts/audit_docs_information_architecture.py --json` | **PASS** | Exit `0`, `"STATUS": "PASS"` (`905` links checked / `0` broken, `1850` indexed paths / `0` stale, `leak_count: 0`, `unclassified: []`) |
| `backend/scripts/check_publication_safety.py --head` | **PASS** | Exit `0`, `SUMMARY scanned=35946 messages=0 violations=0 pending_exception=0 verdict=PASS` |
| `backend/scripts/check_publication_safety.py --range origin/main..HEAD` | **PASS** | Exit `0`, `SUMMARY scanned=0 messages=0 violations=0 pending_exception=0 verdict=PASS` |
| Working-tree `check_publication_safety.findings_in()` scan | **PASS** | `SCANNED_FILES: 99`, `VIOLATIONS: []` across modified/untracked files |

*(Tracked in machine summary [`REGRESSION_RESULTS.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/REGRESSION_RESULTS.json).)*

---

## 20. Screenshots (`24/24` PNGs) & Playwright Traces (`5/5` ZIPs) Visual Index

All **24 AE–AF PNG screenshots** and **5 Playwright `.zip` traces** are indexed with per-image visual verdicts in [`SCREENSHOT_INDEX.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/SCREENSHOT_INDEX.md).

---

## 21. Honest Verification Boundaries & Explicit `NOT RUN` / `BLOCKED` Summary

- **Chromium Headless + SwiftShader:** **`PASS`** (all automated metrics & screenshots measured on Chromium `151.0.7922.34`).
- **Firefox & WebKit:** **`NOT RUN`** (no Playwright Firefox/WebKit browser binaries installed in `%LOCALAPPDATA%\ms-playwright`).
- **Real Mobile Hardware:** **`PHYSICAL_DEVICE_VERIFICATION — NOT RUN`** (touch/responsive verified via Chromium `hasTouch: true` emulation only).
- **Native PG Backup CLI:** **`NATIVE_PG_DUMP_RESTORE_VERIFICATION — NOT RUN`** (verified via cold PGDATA snapshot copy + logical `psycopg2` cross-DB restore).
- **Resend Live Email E2E:** **DEFERRED** (`1/4` quota preserved, `0` live emails dispatched).
- **Production Backend (`hoclieu.tech/api/*`):** **`BLOCKED`** (VPS/managed PostgreSQL provisioning out of scope).

---

## 22. Physical Mobile Hardware & Live Operational Verification Checklist

See [`OWNER_ACCEPTANCE_CHECKLIST.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/OWNER_ACCEPTANCE_CHECKLIST.md) (`P23-01..P23-07` and `HW-01..HW-04`). Note: Step 4 AE1 verification deleted Teacher `dp2-saved-and-shared` & `dp2-neither` entries on PG16 `:5439`; run `owner_acceptance_env.py start --reseed` before repeating interactive Teacher AE1 walkthroughs if needed.

---

## 23. Release Gate Decision & Ordered Next Actions

- **Current Checkpoint:** **`P23 — OWNER ACCEPTANCE PENDING`** (Stop here cleanly).
- **`P24` (Upon Owner Authorization):** Capture & verify real `pg_dump -Fc` snapshot on `algo-sim-db-1`, run preflight, run `alembic upgrade head` (`c7e3a1f9d2b4 -> a4d7e2b9c5f1`), confirm `alembic check`.
- **`P25` (Upon Owner Authorization):** Allowlist-stage modified files (`git add <file>`), run final `check_publication_safety.py`, commit/push `origin/main`, verify Vercel deploy.

---

## 24. Appendix — Exact Machine Artifacts Index

- Browser Telemetry: [`ae_af_browser_results.json`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/scratch/ae_af_browser_results.json)
- 31m Soak Telemetry: [`CLASSROOM_SOAK_RESULTS.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/CLASSROOM_SOAK_RESULTS.json)
- PG16 Concurrency Ledger: [`CONCURRENCY_VERIFICATION_RESULTS.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/CONCURRENCY_VERIFICATION_RESULTS.json)
- Migration Rehearsal Script: [`run_af_migration_rehearsal.py`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/scratch/run_af_migration_rehearsal.py)
- Run Regression Summary: [`REGRESSION_RESULTS.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/REGRESSION_RESULTS.json)
- Acceptance Env Provisioner: [`owner_acceptance_env.py`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/scratch/owner_acceptance_env.py)
