# Mobile & Workspace Interaction Verification (`simulation-sharing-export` · Stages AE–AF & Historical W/Y/Z1/AA)

- **Measured Target (Latest Stages AE–AF):** `http://localhost:3001` (Production `dist` proxy + FastAPI `:8011` + PG16.6 `:5439`, Playwright Chromium `151.0.7922.34`)
- **Latest Diagnostic Output:** [`ae_af_browser_results.json`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/scratch/ae_af_browser_results.json) & [`CLASSROOM_SOAK_RESULTS.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/CLASSROOM_SOAK_RESULTS.json)
- **Cross-Browser Non-Chromium Status:** Firefox & WebKit **`NOT RUN`** (no Firefox/WebKit binaries installed in `%LOCALAPPDATA%\ms-playwright`)
- **Physical Device Status:** **`PHYSICAL_DEVICE_VERIFICATION — NOT RUN`** (Chromium touch emulation only; real device manual checklist in [`OWNER_ACCEPTANCE_CHECKLIST.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/OWNER_ACCEPTANCE_CHECKLIST.md))

---

## 1. Stage AE5, AE6 & AF2 Verification Highlights (`:3001` Production Build)

| Verification Area | Metric / Behavior Checked | Observed Result | Evidence |
|---|---|---|---|
| **AE5 Restored Compact 3D Tools Pill** | Collapsed `[Grip] [Icon] Công cụ [3D]` pill restored; `#tb-preserved-dots` and `[id^="p-dot-"]` completely removed (`0` DOM matches across all 16 viewports) | **PASS (`hasGrip: true`, `hasPreservedDotsId: false`, `pDotCount: 0`)** | [`01`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/01-workspace-mobile-320x568-compact-tools.png), [`04`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/04-workspace-desktop-1440x900-compact-tools.png), [`05`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/05-workspace-desktop-1440x900-expanded-tools.png) |
| **AE5 Dynamic Capsule Collision (`showCompact3dTag`)** | `320×568` compact capsule fits `"Công cụ3D"` (`width: 133px`); expanding `#playback-pa-capsule` hides `3D` tag dynamically to `"Công cụ"` (`tag3dVisible: false`, `width: 103px`, `overlapWithCapsule: false`); `360×740` hides `3D` tag (`capRect.right: 210, tbRect.left: 241`) | **PASS (`overlapWithCapsule: false` across 16/16)** | [`ae_af_browser_results.json`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/scratch/ae_af_browser_results.json) |
| **AE6 Top-Right Bookmark Hitbox (`390×844`)** | Top-right filled Bookmark icon button `#btn-lib-unsave-*` measures `30×30px` visual with `44×44px` `::before` coarse touch area; `0` footer `"Bỏ lưu"`, `0` nested interactive controls | **PASS (`beforeWidth: 44, beforeHeight: 44`, `docOverflow: false`)** | [`19`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/19-ae6-library-saved-bookmark-icons-desktop.png), [`20`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/20-ae6-library-saved-mobile-390x844.png) |
| **AE6 Pointer vs Keyboard Focus** | Pointer click on `#lib-tab-saved` yields `matchesFocusVisible: false`, `outlineStyle: "none"`; keyboard `ArrowLeft -> ArrowRight -> Tab` yields `matchesFocusVisible: true` | **PASS** | [`21`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/21-ae6-library-pointer-click-no-focus-ring.png), [`22`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/22-ae6-library-keyboard-focus-visible.png) |
| **Coarse Hitboxes (`320×568`) & Landscape Menu (`568×320`)** | `.ws-sim-action-btn` `44×44`, all 4 `.ws-more-menu-item` rows `216×44`, `#tb-drag-grip-collapsed` `::before` `20×44`; `568×320` `#ws-more-menu` `bottom: 292 <= 320` (`fitsViewport: true`) | **PASS** | [`01`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/01-workspace-mobile-320x568-compact-tools.png), [`03`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/03-workspace-mobile-568x320-landscape-menu.png), [`ae5-af2-matrix-trace`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_traces/ae5-af2-matrix-trace.zip) |
| **Zoom `125%`/`150%`, Reduced Motion, Fullscreen** | `zoom125Overflow: false`, `zoom150Overflow: false`, `reducedMotionPlayHidden: true`, `#stage-3d-box` `requestFullscreen()` -> `fsActive: true` + exit clean | **PASS** | [`06`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/06-workspace-desktop-1920x1080-zoom-150.png) |

---

## 2. Stage AF2.4 16-Viewport Responsive Matrix (`http://localhost:3001`)

| Viewport | `docOverflow` | `badgeActionOverlap` | `badgeEllipsisOk` | `headerOverlap` | `overlapWithCapsule` | `hasPreservedDotsId` |
|---|---|---|---|---|---|---|
| `mobile-320x568-portrait` | `false` | `false` | `true` | `false` | `false` | `false` |
| `mobile-360x740-portrait` | `false` | `false` | `true` | `false` | `false` | `false` |
| `mobile-390x844-portrait` | `false` | `false` | `true` | `false` | `false` | `false` |
| `mobile-412x915-portrait` | `false` | `false` | `true` | `false` | `false` | `false` |
| `mobile-430x932-portrait` | `false` | `false` | `true` | `false` | `false` | `false` |
| `mobile-568x320-landscape` | `false` | `false` | `true` | `false` | `false` | `false` |
| `mobile-667x375-landscape` | `false` | `false` | `true` | `false` | `false` | `false` |
| `mobile-844x390-landscape` | `false` | `false` | `true` | `false` | `false` | `false` |
| `tablet-768x1024-portrait` | `false` | `false` | `true` | `false` | `false` | `false` |
| `tablet-820x1180-portrait` | `false` | `false` | `true` | `false` | `false` | `false` |
| `tablet-1024x768-landscape` | `false` | `false` | `true` | `false` | `false` | `false` |
| `tablet-1024x1366-portrait` | `false` | `false` | `true` | `false` | `false` | `false` |
| `desktop-1280x720` | `false` | `false` | `true` | `false` | `false` | `false` |
| `desktop-1280x800` | `false` | `false` | `true` | `false` | `false` | `false` |
| `desktop-1440x900` | `false` | `false` | `true` | `false` | `false` | `false` |
| `desktop-1920x1080` | `false` | `false` | `true` | `false` | `false` | `false` |

---

## 3. AF3.1 CDP 25-Cycle Leak Proof & AF3.2 Genuine 31-Minute Soak

- **AF3.1 (`25` Workspace Open/Switch/Close Cycles):** Using pure DOM activation without Playwright `locator()` DevTools inspector handles (`c0 -> c5 -> c10 -> c15 -> c20 -> c25`): `domNodes: 676 -> 767 -> 649 -> 678 -> 741 -> 767` (**`domNodesDelta5To25: 0`**), `jsEventListeners: 289 -> 304 -> 282 -> 287 -> 299 -> 304` (**`listenersDelta5To25: 0`**), `windowListenersDelta0To25: 0`, `documentListenersDelta0To25: 0`, `canvasListenersDelta0To25: 0`, `consoleErrors: []`, `pageErrors: []`.
- **AF3.2 (`1860s` / `31 min` Classroom Soak + WebGL Recovery):** `60s` baseline + `1860s` soak (`73` cycles, `same_spa_document: true`, `analyze_api_calls: 0`), `pool_stats`: `creations: 1, reuses: 81, discards: 0, activeMounts: 1, maxConcurrentMounts: 1`, `geometries: 126 (delta 0)`, `textures: 1 (delta 0)`, `cdp_dom_nodes: 753` and `cdp_js_event_listeners: 301` constant across `t5`..`t_final`, `soakConsoleErrorCount: 0`, `soakPageErrorCount: 0`, `WEBGL_lose_context` recovery `recoveredCanvasVisible: true` without redundant toast ([`24`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/ae_af_screenshots/24-renderer-recovery-post-soak.png)).
