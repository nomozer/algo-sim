# Personal Library Integration Report (`simulation-sharing-export` · Stage X / Z3–Z4)

- **Scope:** Full-stack Personal Library (`saved_simulations`, Alembic `f2c9a4e8b1d3`, `/api/library/saved*`, History LRU exemption & unsave reclamation, DP-1 revocation privacy scrubbing, DP-2 delete warning/cascade, Admin delete orphan cleanup, `AuthGate` return flow, Library `Bài mẫu` & `Đã lưu` tabs).
- **Live DB Boundary:** Live `algo-sim-db-1` stays untouched at `c7e3a1f9d2b4`. All PG16 Alembic and Browser→FastAPI→PG16→Browser flows executed strictly against an ephemeral `postgres:16-alpine` container (`algo-sim-z3-pg16`, torn down after verification).
- **Overall Integration Verdict:** **`VERIFIED — PENDING P23`** (`DP-1..DP-5` remain `PENDING OWNER DECISION` before live migration `P24`).

---

## 1. Schema, Migration & Data Model

- **ORM Model:** [`library_models.py`](file:///d:/Documents/projects/algo-sim/backend/app/persistence/library_models.py) defines `SavedSimulation` (`saved_simulations`) with foreign key `user_id -> users.id ON DELETE CASCADE`, normalized `(user_id, source_kind, source_ref)` uniqueness, `source_kind` in `{"public_sample", "personal_history", "shared_link"}`, `title_snapshot`, `simulation_id`, `solid_family`, and timestamps.
- **Migration:** [`f2c9a4e8b1d3_add_saved_simulations_table.py`](file:///d:/Documents/projects/algo-sim/backend/alembic/versions/f2c9a4e8b1d3_add_saved_simulations_table.py) (`down_revision = "e1b4c9d7a2f8"`).
- **PG16 Rehearsal Results ([`stage_z3_results.json`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/scratch/stage_z3_results.json)):**
  - `alembic upgrade head` -> `f2c9a4e8b1d3`
  - `alembic check` -> `PASSED_0_DRIFT`
  - `alembic downgrade e1b4c9d7a2f8` -> `alembic upgrade head` -> `alembic check` -> `PASSED` (`0` drift)

---

## 2. Backend Security, Concurrency & Lifecycle Guarantees

| Capability / Guard | Implementation Location | Verified Proof |
|---|---|---|
| **Auth / Unmigrated Fail-Closed** | [`backend/app/library/router.py`](file:///d:/Documents/projects/algo-sim/backend/app/library/router.py), [`service.py`](file:///d:/Documents/projects/algo-sim/backend/app/library/service.py) | Unauthenticated requests return `401`; missing `saved_simulations` table returns `503 LIBRARY_UNAVAILABLE`; zero fake client `localStorage` fallback |
| **IDOR & Owner Spoofing Rejection** | `api_save_simulation`, `open_saved_simulation`, `delete_saved_simulation` | Cross-user open/delete returns `404` (`studentBSavedCount = 0`); body containing foreign `ownerUserId` / `userId` returns `403` |
| **PG16 Event-Loop Deadlock Fix & Dedup** | `_read_save_body` + sync `def api_save_simulation` + `lock_user_for_library_mutation` | 3 parallel `POST /api/library/saved` requests in Chromium -> all succeed without deadlock or duplicate rows (`1` row in DB) |
| **11-Sample Catalog Parity** | [`backend/app/library/catalog.py`](file:///d:/Documents/projects/algo-sim/backend/app/library/catalog.py) | `PUBLIC_SAMPLE_CATALOG` mirrors all 11 public entries in [`sample-catalog-meta.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/data/sample-catalog-meta.ts) |
| **Capacity Cap (`409`)** | `PERSONAL_LIBRARY_MAX_ITEMS` (default `100`, Pass B tested at `2`) | Pass B `capLimitEnforced: 2`: 3rd save returns HTTP `409 LIBRARY_LIMIT_REACHED` and renders Notion toast `"Thư viện đã đạt giới hạn lưu"` ([`18`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/finalization_screenshots/18-library-limit-reached-409-toast.png)) |
| **>30-Item History LRU Protection & Reclaim** | `accounts/router.py`, `library/service.py` (`prune_unreferenced_history_lru`) | Saving Problem A then creating `32` newer history entries keeps `GET /api/history` capped at `30` without Problem A, yet opening Problem A from `"Đã lưu"` in a fresh `BrowserContext` succeeds with `0` `/api/analyze`; unsaving returns `reclaimedHistoryCount: 1` leaving `29` student history rows |
| **DP-1 Share Revocation Privacy** | `sharing/service.py` (`scrub_saved_references_for_revoked_shares`) | Revoking share marks recipient saved card unavailable (`isAvailable = false`, cleared snapshot title), open returns `410 SHARE_REVOKED`, and `"Bỏ lưu"` remains clickable ([`17`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/finalization_screenshots/17-library-saved-revoked-share-tombstone.png)) |
| **DP-2 Personal Delete & Admin User Delete Cascade** | `accounts/router.py` (`delete_learning_history_item`, `_delete_user_records`), `LeftSidebar.tsx` | Deleting saved+shared problem shows warning modal ([`19`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/finalization_screenshots/19-personal-delete-saved-shared-warning-modal.png)) and removes `saved=0, shares=0, history=0`; Admin deleting User C leaves `0` orphan rows (`saved=0, history=0, shares=0, sessions=0, meta=0`); Admin S3 quota `22`/`95` & `400` errors preserved ([`20`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/finalization_screenshots/20-admin-dashboard-quota-preserved.png)) |

---

## 3. Frontend Integration & Playwright Trace Evidence

- **Frontend Store & UI:** [`library.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/state/library.ts), [`LibraryView.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/LibraryView.tsx), [`App.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/App.tsx) (`pendingAuthSave`), [`SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx).
- **Bug Fixed During E2E:** Removed `aria-disabled="true"` from `.lib-card.is-unavailable` (`LibraryView.tsx`) so assistive tech / Playwright never marks child `"Bỏ lưu"` buttons disabled; added `display: flex; flex-direction: column; gap: 24px` to `#library-samples-panel, #library-saved-panel` (`global.css`).
- **Playwright PG16 Traces & Unit Tests:**
  - `backend/tests/test_personal_library.py` (included in `203 passed` SQLite union)
  - `frontend/src/state/__tests__/personal-library.test.tsx` (`3/3 passed` Node SSR/store + PG16 Chromium live `"Đã lưu"` verification)
  - Traces: [`trace-01-save-unsave.zip`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/finalization_traces/trace-01-save-unsave.zip), [`trace-02-cross-context.zip`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/finalization_traces/trace-02-cross-context.zip), [`trace-03-revocation.zip`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/finalization_traces/trace-03-revocation.zip), [`trace-04-lru-retention.zip`](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/finalization_traces/trace-04-lru-retention.zip)
  - Monitors across both Pass A & Pass B: `pageErrors: []`, `analyzeCalls: []`, `server5xx: []`.
