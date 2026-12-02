# Release Readiness Gate Matrix — `simulation-sharing-export` (Release Integration & Functional Completion)

- **Campaign:** `simulation-sharing-export` (incorporating Stages **AE–AM** + **Release Integration & Functional Completion**)
- **Repository Baseline Before Commits:** `2864d1fb58693e8dac55649ab5af25cd405be6ff` (`2864d1fb5`)
- **Runtime Cache Contract:** `CACHE_VERSION = "166"` · **Target Alembic Head:** `a4d7e2b9c5f1` (`algo-sim-db-1` untouched at `c7e3a1f9d2b4`)
- **Authoritative Release Integration Report:** [`RELEASE_INTEGRATION_AND_FUNCTIONAL_COMPLETION_REPORT.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/simulation-sharing-export/RELEASE_INTEGRATION_AND_FUNCTIONAL_COMPLETION_REPORT.md)
- **Current Gate:** **`FRONTEND_MAIN_INTEGRATION_READY · LIVE_DB_P24_AND_PROD_BACKEND_BLOCKED`**

---

## 1. Go / No-Go Readiness Scorecard

| Gate Area | Status | Evidence & Metrics | Open Condition Before Next Stage |
|---|---|---|---|
| **AK2 Compact Action Bar Pressed Surface** | **READY (`RE-RUN PASS`)** | `#btn-sim-more` & `#btn-sim-share` keep `44×44px` touch hitboxes (`<= 768px`/coarse) with centered `::before` visual plates (`30×30 r=7px` `<=480px`, `-53.5%` area; `32×32 r=8px` `<=768px`, `-47.1%` area; desktop `30×30` unchanged), `@media (hover: hover)` isolation, `0px` shift | Owner visual review & `HW-01..04` (`P23`) |
| **AK3 TabBar Navigation Audit** | **READY (`RE-RUN PASS`)** | `TABBAR — VERIFIED, NO CHANGE REQUIRED` (`WorkspaceTabBar.tsx` untouched): `11`/`12`-tab overflow, `‹`/`›` boundary disable, `+`, close last tab -> Composer, LeftSidebar `.is-current` sync, Library Error `1169px @ top:0` | Owner visual review (`P23`) |
| **AL1–AL5 Semantic Toolbar State Feedback** | **READY (`RE-RUN PASS`)** | Single-source `deriveToolbarSemanticState` across 13 settings (incl. Oxyz `showAxes` default): default `[Grip][Icon] Công cụ [3D]`, modified replaces `3D` completely with single `7×7` `#0075de` `.tb-modified-dot` (`0px` shift desktop/`390`, `33.2px` clearance `320px`), expanded `.is-active` / neutral `.is-pop-open` / blue `.is-dirty::after`, transient actions inert, tab isolation + reload persistence + WebGL restore preservation (`0` toasts), auto-restore `3D` on revert | Owner visual review (`P23`) |
| **AI2–AI5 Preserved Interaction Polish** | **READY (`INHERITED` + `RE-RUN`)** | Compact menus (`>=44px` touch items), menu-scoped `P/R/S/I/Del` + `"Xóa khỏi lịch sử?"` modal, full-width Library Error TabBar verified in cross-browser & responsive tests (`RE-RUN PASS`; dedicated menu screenshots from AI–AJ) | Owner visual review (`P23`) |
| **AG2 Error Experience & Recovery** | **READY (`INHERITED` + `RE-RUN`)** | Centered frameless Library/Simulation/Root fallbacks, WebGL unsupported hides Retry, partial Saved API keeps `Bài mẫu`, bounded exponential backoff (`axo-runtime-recovery.test.tsx` `RE-RUN PASS`; full `ag_ah` matrix `INHERITED EVIDENCE`) | Owner visual review (`P23`) |
| **AG3 Silent Success & Admin Toast** | **READY (`RE-RUN PASS`)** | Zero `"Đã xóa bài toán"` on modal confirm/Cancel (`confirmDeleteToasts: []`), zero Bookmark unsave toast, zero WebGL recovery toast (`[]`); Admin valid quota save toast & rollback alerts preserved | Owner visual review (`P23`) |
| **AG5 Personal Library `stepCount` & Prism Icon** | **READY (`INHERITED` + `RE-RUN`)** | Bookmark rollback (`3/3` cross-browser `RE-RUN PASS`); backend `test_personal_library.py` + `test_simulation_sharing.py` (`18/18` `INHERITED EVIDENCE` from AI–AJ); `11/12` `stepCount` & prism icon (`INHERITED EVIDENCE`) | Owner review & `DP-1..DP-5` (`P23`) |
| **AG6 History Delete Independence** | **READY (AWAITING OWNER SIGN-OFF)** | `"Xóa khỏi lịch sử?"` modal, `4`-state independence preserving Saved Library & active `/s/:shareId` (`3/3` cross-browser `RE-RUN PASS`; backend tests `INHERITED EVIDENCE`) | Explicit Owner approval of **`DP-1..DP-5`** (`P23`) |
| **AM3 Cross-Browser (`Chromium`/`Firefox`/`WebKit`)** | **READY (`RE-RUN PASS`)** | `Chromium 151.0.7922.34`, `Firefox 153.0`, `Playwright WebKit 26.5` ALL `PASS` (`webglSupported: true`, `pageErrors: 0`, `analyzeCalls: 0`); `20/20` viewports + `125%`/`150%` zoom + reduced motion + fullscreen `PASS` | Real hardware check (`HW-01..HW-04`) |
| **AM5 Perf & Stress Stability + AH4 31m Soak** | **READY (`RE-RUN` + `INHERITED`)** | `RE-RUN PASS`: `0` heavy chunks on `/`, `/login`, `/library`, `n=5` timings, `30` Playwright + `30` in-app GC cycles + `10` resizes (`domNodesDeltaAppGc: 0` `776->776`, `listenersDeltaAppGc: 0` `433->433`, `resize10Delta: 0/0`, `0` errors). `INHERITED EVIDENCE`: AG–AH `1860s` (`75`-cycle) classroom soak (`geometriesDelta: 0`, `texturesDelta: 0`) | None locally |
| **AM5 Frozen Regressions & Integrity Audits** | **READY (`RE-RUN` + `INHERITED`)** | `RE-RUN PASS`: `tsc --noEmit` exit `0`, `npm audit` `0`, `code-index-sync` `3/3` (`63ms`), `3×` toolbar `4/4` (`19.88s`, `18.51s`, `17.97s`), targeted `6/6` (`49/49`), Vitest `210/210` (`2,402/2,402` `--maxWorkers=2`, `197.28s`), Candidate/Docs IA/Publication Safety PASS. `INHERITED EVIDENCE`: AI–AJ backend `18/18`; AG–AH SQLite `208` + PG16 `10` + rehearsal `9/9` SHA-256 parity; **`NATIVE_PG_DUMP_RESTORE_VERIFICATION — NOT RUN`** | Native `pg_dump -Fc` required at `P24` |
| **Release Integration Functional & Security Hardening (P0–P2, CWE-384, DP-2 `skipHistoryRecord`)** | **READY (`RE-RUN PASS`)** | Backend 11-file pytest (`167 passed` + `test_auth_account_recovery` `45/45` PASS), Frontend `tsc --noEmit` + `npm run build` (`index-BMd9uqKx.js`), targeted 13-file Vitest (`96/96`), AD1 + Vercel-404 Playwright smoke (`0 pageErrors`, `0 /api/analyze`) | Push to `origin/main` & live Vercel verification (Phase 6) |
| **Native `pg_dump -Fc` / `pg_restore` & Isolated PG16 Migration/Rollback (`MIGRATION_READINESS.md`)** | **READY (`RE-RUN PASS`)** | Real dump `203,403` B (`SHA_MATCH=True`), `algosim-p24-verify-pg` restore + `preflight` + `upgrade head` (`a4d7e2b9c5f1`) + `alembic check` (`0` drift) + rollback `c7e3a1f9d2b4` (`ROLLBACK_EXACT_MATCH=True`), PG16 `-m postgres` `6 passed`; `algo-sim-db-1` untouched at `c7e3a1f9d2b4` | Owner approval on `DP-1`, `DP-3`, `DP-4`, `DP-5` for `P24` |
| **Real Hardware Touch Verification** | **NOT RUN** | Chromium/Firefox/WebKit emulation verified | **`PHYSICAL_DEVICE_VERIFICATION — NOT RUN`** |
| **Resend Live Email E2E** | **DEFERRED** | `email_smoke_test.py --check` (`RE-RUN PASS`); quota preserved at `1/4` (`0` emails sent) | Owner `A14`–`A16` & `A17-LIVE` |
| **Production Backend (`hoclieu.tech/api/*`)** | **BLOCKED** | `PRODUCTION_BACKEND_NOT_DEPLOYED` (`404 NOT_FOUND`) | Owner VPS / Managed PG16 provisioning |

---

## 2. Mandatory Remaining Owner Gates

1. **`DP-1`, `DP-3`, `DP-4`, `DP-5` & `P24` (Live `algo-sim-db-1` Cutover):** Owner signs off on the remaining `PERSONAL_LIBRARY_POLICY_DECISIONS.md` items (`DP-2` already aligned & verified) and authorizes `P24` maintenance window (`pg_dump -Fc` -> `alembic upgrade head` -> `a4d7e2b9c5f1`).
2. **Production Backend Infrastructure (`hoclieu.tech/api/*`):** Provision FastAPI + PostgreSQL 16 server and wire `/api/*` HTTPS routing.
3. **Owner Physical Hardware (`HW-01..HW-04`) & Live Resend Confirmation (`A14`–`A16`, `A17-LIVE`).**
