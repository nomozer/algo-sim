# Simulation Sharing, Export & Workspace Interaction — P23 Acceptance Report

**Task slug:** `simulation-sharing-export`  
**Checkpoint:** `P23` (Pre-live-DB-migration / Pre-push Owner Acceptance Gate)  
**Baseline (`origin/main`):** `eb46ce6492e4354e53b1b8cc526a3de67d6d02e7`  
**Product Commit (`main`):** `b89193e60262675887f66b0278c1c8599562f029`  

---

## 1. Scope Delivered

### Stage A — Workspace Interaction & Navigation
- **TabBar Back/Forward Navigation (`NAV01–NAV04`):** Replaced the unconditional Back state in `WorkspaceTabBar.tsx` with validated history navigation in `frontend/src/state/store.ts` (`canWorkspaceGoBack`, `canWorkspaceGoForward`, closed-tab & duplicate pruning, forward stack truncation, `sessionStorage` persistence across reload, and direct deep-link `/simulation/<slug>` Back/Forward support).
- **Stage Action Controls & Hover Preview (`UI01–UI11`):** Replaced legacy `#btn-reopen-dock-capsule` (`Học tập X/Y`) and `#btn-collapse-dock` (`Thu gọn`) with the top-right 3-icon monochrome bar (`#btn-sim-more`, `#btn-sim-share`, `#btn-sim-info`), desktop mouse-only hover preview with `140ms`/`190ms` timers & pointer bridge (`#ws-info-preview-popover`), click-to-toggle full right panel without unmounting `Scene3DWorkspace`, and mobile `44px` touch targets without overlapping `.canvas-mobile-prob-badge`.

### Stage B — Simulation Sharing & Read-Only Viewer
- **Backend Snapshot Store & API (`/api/shares`):** Added `SharedSimulation` (`backend/app/persistence/sharing_models.py`), additive Alembic revision `e1b4c9d7a2f8_add_shared_simulations_table.py`, and endpoints (`GET /api/shares/state`, `POST /api/shares`, `DELETE /api/shares/{share_id}`, `GET /api/shares/{share_id}`) with `secrets.token_urlsafe(24)` tokens, owner spoofing & IDOR rejection (`403`), XSS scrubbing, size guard (`413`), schema guard (`422`), rate limits (`429`), `410 SHARE_REVOKED`, `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow`, and automatic revocation/cascade on history or user deletion.
- **Frontend Share Modal & `/s/:shareId` Route:** Implemented `ShareSimulationDialog.tsx` (Public Library direct URL without backend dependency, Guest `AuthGate`, Owner private→create→copy+manual fallback→two-step confirm revoke, honest unavailable notice) and lazy-loaded `SharedSimulationView.tsx` enforcing `readOnlyShared={true}` (zero step-edit buttons for all roles including Teachers/Admins, `<meta name="robots" content="noindex, nofollow">`, zero `/api/analyze` calls).

### Stage C — PNG & Multi-Page PDF Export
- **Synchronous WebGL + DOM Label Capture (`scene3d-view.tsx`):** Added imperative `exportHandleRef.captureImage()` that renders the current WebGL frame and composites visible HTML label layers (`.geo3d-label`, `.geo3d-nhan-mp`, `.geo3d-so-do`, excluding `.geo3d-math-tooltip`) while respecting inline step-reveal opacity and visibility toggles, then immediately clears temporary 2D canvas memory without enabling permanent `preserveDrawingBuffer`.
- **Lazy Document Export (`simulation-export.ts` & `simulation-document-export.ts`):** Added PNG stage download and on-demand dynamic-imported A4 PDF generation (`pdf-lib` + `@pdf-lib/fontkit` + licensed `DejaVuSans.ttf` / `DejaVuSans-Bold.ttf` + `DEJAVU-LICENSE.txt`). Captures the final construction step with clean white canvas while preserving & restoring the user's active step, selection, and playback state, formatting Vietnamese diacritics & Unicode math symbols (`⊥ ∥ ∠ √ ² ³ °`), problem statement, steps, verified entities, and `Trang X / Y` footers.

---

## 2. Verification Summary

| Check | Scope | Result |
|---|---|---|
| TypeScript & Vite Build | `npx tsc -b && npm run build` | **PASS** (322 modules, 0 errors; `index-*.js` entry closure isolated at `507,323 B` vs baseline `494,110 B`, `+13,213 B`; `entryCss` delta `0 B`; lazy `simulation-document-export` chunk `1,156,806 B`; lazy `SharedSimulationView` chunk `2,629 B`) |
| Production Dependency Audit | `npm audit --omit=dev` | **PASS** (`0 vulnerabilities`) |
| Frontend Full Regression | `npx vitest run --maxWorkers=2` | **203/204 files passed** (`2,367/2,368` tests); `geometry-toolbar-interactions.test.tsx` (`3/3`) re-verified standalone **PASS** (`204/204` files / `2,368/2,368` tests green) |
| Bundle Isolation & Asset Hygiene | `bundle-isolation.test.ts` + `public-assets-hygiene.test.ts` | **PASS** (0 `pdf` modulepreloads on Landing, 0 test/pipeline JSONs in `public/`) |
| Backend Targeted Suite | `sharing`, `migration_drift`, `auth`, `recovery`, `lifecycle`, `admin`, `model2` | **PASS** (`114 passed`) |
| Ephemeral PostgreSQL 16 Rehearsal | `pytest -m postgres tests/test_postgres_integration.py -q` | **PASS** (`3 passed`; verified `c7e3a1f9d2b4` → `e1b4c9d7a2f8` upgrade, `alembic check`, CRUD/revoke, downgrade, re-upgrade) |
| Live Playwright Matrix (`http://localhost:3000`) | Back/Forward, 9 P6 views + `06b`, 14 viewports (`1920×1080`→`320×700`), zoom `125%`/`150%`, reduced motion, Fullscreen, `/s/:shareId` Teacher/Revoke E2E | **PASS** (`0` pageerrors, `0/14` overflow, `0` `/api/analyze` calls on shared route) |
| Dark Mode Scope Note | `colorScheme: "dark"` emulation | Verified Light-mode semantic token design (`html { color-scheme: light; }`, zero dark theme tokens in repo) with zero contrast or readability regressions |
| Live PDF & PNG Inspection | `pymupdf` text extraction & page rasterization + visual review | **PASS** (3 A4 pages, crisp Vietnamese + math symbols, all vertex/section labels present after transition fix, Step `1/12` restored) |

---

## 3. Environment & Research Governance Status (Before Owner Sign-off P23)

- **Core Geometry Protection:** Zero edits in `backend/app/simulation/**`, `backend/app/ai/**`, or `frontend/src/simulations/domains/semantic/**`. `CACHE_VERSION` remains `"158"`. `core_evaluation_changed_since_parent = []`.
- **Research Candidate Reconciliation:** `EVALUATION_CANDIDATE.json` frozen cleanly at `b89193e60` (`cay_lam_viec_sach: true`, `138` files, tree hash `58c8d7b1bd90a605dcb19767a36c90db983d652a8eb357394fc3dc231c451c67`). C21 pending templates refreshed while preserving `PENDING_OWNER_DECISION` / `paid_project_confirmed: false`.
- **Live Local DB (`algo-sim-db-1`) & Admin (`id=12`):** Intentionally **NOT mutated** yet (alembic revision remains `c7e3a1f9d2b4`; `manage_admin.py --check` returns `OK`).
- **Parallel Sessions & Resend:** All 4 parallel worktrees preserved untouched; Resend campaign usage = `0` (quota preserved at `1/4`).
- **Awaiting Owner Authorization (P23 -> P24–P25):**
  1. `UI12` visual sign-off on screenshots and exported PDF/PNG outputs.
  2. Authorization to back up, test-restore, and migrate local `algo-sim-db-1` to `e1b4c9d7a2f8`.
  3. Authorization to `git push origin main` and run Vercel production smoke verification (`https://hoclieu.tech`).
