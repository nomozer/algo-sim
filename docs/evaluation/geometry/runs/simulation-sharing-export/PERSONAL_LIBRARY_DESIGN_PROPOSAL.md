# Personal Library & Saved Simulations — Architecture & Design Proposal (`DP-1..DP-5 PENDING OWNER DECISION`)

- **Campaign:** `simulation-sharing-export` (Updated for Stages V–X on top of Stage P)
- **Architecture Implementation Status:** **IMPLEMENTED & VERIFIED IN ISOLATED PG16 / SQLITE** (Option A `saved_simulations` + Alembic `f2c9a4e8b1d3` + `/api/library/saved*`)
- **Business Policy Decision Status:** **`DP-1..DP-5 PENDING OWNER DECISION`** (Prepared and tested against the Owner-discussion baseline DP-1..DP-5; formal Owner sign-off still required before P24 live deployment)
- **Live DB Scope Guard:** Live `algo-sim-db-1` stays untouched at Alembic `c7e3a1f9d2b4` (`PERSONAL_LIBRARY` degrades gracefully with HTTP `503 LIBRARY_UNAVAILABLE` if unmigrated; zero fake `localStorage` fallback).

---

## 1. Current Architecture Audit (Verified Baseline)

Inspection of backend persistence models, routers, Alembic head (`e1b4c9d7a2f8`), and frontend stores confirms the current system separates only two concepts and lacks a persistent authenticated Personal Library:

1. **Public Catalog (`frontend/src/data/sample-catalog-meta.ts` + `frontend/src/components/LibraryView.tsx`):**
   - `ALL_SAMPLE_META` contains 22 entries, of which **11** have `visibility: "public"` (`publicCatalogMeta()`).
   - `LibraryView.tsx` renders solely those static public samples (`Bài mẫu`). It makes zero API requests and has no `"Đã lưu"` collection.
2. **Learning History (`backend/app/persistence/classroom_models.py` → `learning_history_entries`):**
   - Columns: `id`, `user_id` (FK `users.id`), `history_key`, `sample_id`, `title`, `simulation_id`, `domain`, `envelope_json`, `original_input`, `last_cursor`, `step_count`, `visual_mode`, `created_at`, `updated_at`, `last_viewed_at`.
   - Hard-capped at **`_MAX_HISTORY_PER_USER = 30`** in `backend/app/accounts/router.py` (FIFO/LRU eviction ordered by `last_viewed_at`). Items user intentionally saved for revision would be silently evicted after opening 30 other simulations.
   - Contains zero `is_saved` or `is_pinned` columns.
3. **Browser-Local Pin Metadata (`frontend/src/state/history.ts`):**
   - `PROBLEM_META_KEY = "algosim.problem_meta.v1"` stores `{ pinned, pinnedAt, customTitle }` strictly in `localStorage`.
   - `togglePinProblem()` in `store.ts` never sends an HTTP request; pinned state does not roam across devices/browsers.
4. **Shared Simulation Snapshots (`backend/app/persistence/sharing_models.py` → `shared_simulations`):**
   - Stores immutable owner-created snapshots keyed by `share_id` with `access_state` (`"public_link"` | `"revoked"`), `revoked_at`, `source_key`, `source_history_key`, `source_sample_id`.
   - Designed strictly for creator-side sharing and recipient read-only `/s/:shareId` viewing (`GET /api/shares/{share_id}` returns `410 SHARE_REVOKED` once revoked). There is no recipient bookmark/reference table.

**Conclusion:** Distinguishing **Lịch sử** (automatic recent opens/runs, 30-item LRU) vs **Ghim** (quick Sidebar pin) vs **Đã lưu** (intentional cross-device Personal Library for public samples, personal problems, and shared links with live revocation enforcement) requires a new database table, additive Alembic migration, authenticated REST API, and Owner policy decisions on revocation/deletion edge cases.

---

## 2. Viable Architectural Options

### Option A — Dedicated Normalized Reference Table `saved_simulations` (Recommended)
- Add a lightweight reference table `saved_simulations` storing **references** (`source_kind`: `"public_sample"` | `"personal_history"` | `"shared_link"`, `source_ref`: slug / `history_key` / `share_id`) rather than duplicating multi-hundred-KB `envelope_json` / `scene3d` blobs.
- **Pros:** Zero 3D blob duplication; real-time revocation enforcement on every `GET` via join/lookup against `shared_simulations`; never evicted by the 30-item History LRU cap; clean `ON DELETE CASCADE` on `users.id`.
- **Cons:** Requires an additive Alembic migration (on top of `e1b4c9d7a2f8`) and Owner sign-off on deleted-source tombstone vs auto-prune policy.

### Option B — Boolean Column `is_saved` on `learning_history_entries`
- Add `is_saved` + `source_share_id` to `learning_history_entries` and exempt `is_saved = true` rows from LRU eviction.
- **Cons:** Conflates rolling history with bookmarked public samples & shared links; risks leaking private `envelope_json` snapshots after a creator revokes a share link unless live-checked/scrubbed everywhere; couples personal deletion with unsaving. **Not recommended.**

### Option C — Client-Only `localStorage` Personal Library
- Explicitly **rejected** by product rules: breaks multi-device continuity, cannot enforce server-side share revocation (`P4`), and creates fake state across logins.

---

## 3. Data Model (Option A — `saved_simulations`)

Alembic migration: `f2c9a4e8b1d3_add_saved_simulations_table.py` (`down_revision = "e1b4c9d7a2f8"`).

```sql
CREATE TABLE saved_simulations (
  id                SERIAL PRIMARY KEY,
  user_id           INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  source_kind       VARCHAR(24) NOT NULL,  -- 'public_sample' | 'personal_history' | 'shared_link'
  source_ref        VARCHAR(128) NOT NULL, -- canonical sample slug | learning_history_entries.history_key | shared_simulations.share_id
  title_snapshot    VARCHAR(240) NOT NULL DEFAULT '', -- scrubbed to '' automatically when shared link is revoked
  simulation_id     VARCHAR(80)  NOT NULL DEFAULT '',
  solid_family      VARCHAR(32)  NULL,
  step_count        INTEGER      NOT NULL DEFAULT 0,
  created_at        TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
  updated_at        TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
  CONSTRAINT uq_saved_sim_user_source UNIQUE (user_id, source_kind, source_ref)
);

CREATE INDEX ix_saved_sim_user_id      ON saved_simulations (user_id);
CREATE INDEX ix_saved_sim_user_updated ON saved_simulations (user_id, updated_at);
CREATE INDEX ix_saved_sim_source       ON saved_simulations (source_kind, source_ref);
```

- **No duplicated Scene3D JSON:**
  - `public_sample`: validated server-side against the canonical 11-entry public allowlist (`backend/app/library/catalog.py`, synced 1:1 with `frontend/src/data/sample-catalog-meta.ts`); opens directly from client sample catalog (`0` server payload bloat, `0` `/api/analyze`).
  - `personal_history`: validated for ownership (`LearningHistoryEntry.user_id == current_user.id`) and opened directly via its retained `LearningHistoryEntry` envelope (`0` `/api/analyze`).
  - `shared_link`: validated against active `SharedSimulation` (`access_state == 'public_link' AND revoked_at IS NULL`); re-checked live on every list/open (`410 SHARE_REVOKED` once revoked).
- **SQLite vs PostgreSQL Referential Integrity:** SQLite does not enable `PRAGMA foreign_keys = ON` in this codebase, so `_delete_user_records` (`backend/app/accounts/router.py`), `DELETE /api/history/*`, and `sharing/service.py` explicitly cascade/scrub `saved_simulations` rows inside application transactions in addition to PG `ON DELETE CASCADE`.
- **Storage Payload Sizing:** Because `saved_simulations` stores lightweight metadata references (~350–500 bytes/row + index overhead) rather than `envelope_json` (~40–180 KB per personal problem), storing `100` saved references adds `< 60 KB` per account in `saved_simulations`. Even in the worst case where an account saves `100` distinct `personal_history` problems and holds `30` unreferenced rolling history entries (`130` rows total), worst-case retained history storage per active user is bounded (`<= 130 * ~120 KB ≈ 15.6 MB`) instead of unbounded growth.

---

## 4. LRU Retention Resolution (Stage X2)

Prior review flagged a critical lifecycle flaw: storing `source_ref = history_key` while `POST /api/history` evicts any row past `_MAX_HISTORY_PER_USER = 30` would cause a student's saved personal simulation to silently disappear after opening 30 other problems.

Resolved inside SQL transactions across `POST /api/history`, `DELETE /api/history/*`, and `DELETE /api/library/saved/*`:

1. **Per-User Serialization:** Mutating operations (`POST /api/history`, `DELETE /api/history/*`, `POST /api/library/saved`, `DELETE /api/library/saved/*`) acquire a short row lock on PostgreSQL (`SELECT id FROM users WHERE id = :uid FOR UPDATE`) to eliminate races between concurrent saves, LRU eviction, unsave, share revocation, and explicit delete.
2. **Saved-Source Exemption in `_prune_unreferenced_history_lru`:** Eviction partitions the user's `learning_history_entries` into:
   - **Protected (`saved_keys`):** rows whose `history_key` is currently referenced by `saved_simulations(user_id=user.id, source_kind="personal_history")` — exempt from LRU eviction while saved.
   - **Rolling unreferenced history:** ordered by `(last_viewed_at DESC, id DESC)`; rows beyond index `_MAX_HISTORY_PER_USER = 30` are deleted.
3. **Display Limit Preserved (`GET /api/history`):** `GET /api/history` applies `.limit(30)`, keeping the visible rolling History UI and API payload strictly capped at 30 items even when saved personal sources stay retained behind the scenes.
4. **Immediate Unsave Reclamation (`DELETE /api/library/saved/*`):** When a user unsaves a `personal_history` item, `_prune_unreferenced_history_lru` runs in the same transaction: if the problem is still among the 30 most recent history entries, it stays in History; if it had already fallen past position 30, it is immediately evicted from `learning_history_entries`.

---

## 5. Proposed API Contract (Implemented)

All endpoints live under `/api/library` (`backend/app/library/router.py`), require authentication (`caller.require_user()` -> `401`), enforce `_SPOOFED_OWNER_KEYS` -> `403 OWNER_SPOOFING_REJECTED`, apply sliding-window rate limiting (`_consume_auth_rate_limit("library_mutate", ...)`), degrade cleanly when unmigrated (`503 LIBRARY_UNAVAILABLE`), consume `0` `/api/analyze` quota, and emit `Cache-Control: no-store, no-cache, must-revalidate` + `X-Content-Type-Options: nosniff`:

1. **`GET /api/library/saved?limit=100&offset=0&q=...`** — Paginated saved list (`total`, `limit`, `offset`, `hasMore`, `maxItems`, `items`). Live-resolves availability (`available` | `revoked` | `source_deleted`). For non-available rows, scrubs `title` -> `"Mô phỏng không còn khả dụng"`, `solidFamily` -> `null`, `stepCount` -> `0`, `sourceRef` -> `null`, `canOpen` -> `false`. Search query `q` excludes scrubbed unavailable rows so private titles cannot be inferred via search oracle.
2. **`GET /api/library/saved/status?sourceKind=...&sourceRef=...`** — Lightweight membership probe (`{ saved, savedId, sourceKind, sourceRef, availability }`).
3. **`POST /api/library/saved`** — Server-side authorization per `sourceKind` (`public_sample`, `personal_history`, `shared_link`). Handles duplicate & concurrent requests idempotently via `uq_saved_sim_user_source` + nested savepoint retry (`alreadySaved: true`). Enforces `PERSONAL_LIBRARY_MAX_ITEMS` (HTTP `409 LIBRARY_LIMIT_REACHED`, zero auto-eviction).
4. **`GET /api/library/saved/{saved_id}/open`** — Ownership check (`user_id == caller.id`) + live revocation re-check (`410 SHARE_REVOKED` if revoked, `404` if source deleted). Never leaks `ownerUserId` or allows editing a shared simulation.
5. **`DELETE /api/library/saved/{saved_id}`** and **`DELETE /api/library/saved/by-source?sourceKind=...&sourceRef=...`** — Deletes user's saved entry and triggers `_prune_unreferenced_history_lru` in the same DB transaction.

---

## 6. Policy Baseline DP-1 to DP-5 (`PENDING OWNER DECISION`)

> **Important:** Items DP-1 through DP-5 below represent the technical baseline implemented and tested in isolated environments per Stage X3 discussion instructions. **None are self-approved as final production policy; Owner sign-off is required before `P24`.**

| Policy Item | Implemented Technical Baseline | Decision Gate / Impact if Owner Chooses Alternative |
|---|---|---|
| **DP-1: Revoked Shared Simulation** | Keep tombstoned row (`availability: "revoked"`), **scrub** `title_snapshot`/`solid_family`/`step_count`/`source_ref` on revoke AND response (shows `"Mô phỏng không còn khả dụng"` + `"Bỏ lưu"` button; `0` thumbnail/statement/token leak; `/open` returns `410 SHARE_REVOKED`) | **Gate DP-1:** Approve tombstoned notice vs auto-deleting students' `saved_simulations` rows on teacher revoke |
| **DP-2: Explicit Delete of Personal Problem** | Warn in delete modal if problem is saved in Personal Library (`#ws-manage-delete-modal` / `#sb-problem-delete-modal`), revoke outgoing shares, delete owner's `personal_history` `saved_simulations` ref in transaction (`0` orphans); do NOT silently clone into an unlinked copy | **Gate DP-2:** Approve clean warn+cascade delete semantics for own personal simulations |
| **DP-3: Configurable Cap & Retention** | `PERSONAL_LIBRARY_MAX_ITEMS` env config defaulting to `100`; HTTP `409 LIBRARY_LIMIT_REACHED` + toast `"Thư viện đã đạt giới hạn lưu"`; zero auto-eviction of saved entries; saved `personal_history` exempt from 30-item History LRU while `GET /api/history` stays ≤ 30; `0` `/api/analyze` | **Gate DP-3:** Confirm numeric limit `100` (or alternative quota per tier) before P24 |
| **DP-4: Single-Route Library UI** | Single `/library` route with 2 tabs (`"Bài mẫu"` & `"Đã lưu"`); zero extra Sidebar nav items; zero changes to 11 public samples; reuses `.lib-card` + search + Notion Light Mode styling; `Đã lưu` supports loading/empty (`"Chưa có mô phỏng đã lưu"`)/ready/error/unavailable/unsave/reopen | **Gate DP-4:** Confirm `"Bài mẫu"` / `"Đã lưu"` tab placement in `LibraryView` |
| **DP-5: Guest Behavior** | Guests see `"Lưu vào thư viện"`; clicking opens `AuthGateModal` preserving return context (including `/s/:shareId` on mobile) and completes Save only after login + backend permission re-check; zero auto-created accounts and zero `localStorage` saved library | **Gate DP-5:** Confirm `AuthGateModal` guest UX vs hiding Save button for guests |

---

## 7. Migration Lock, Security, Backup & Rollback Assessment

- **Migration Impact & Lock Behavior:**
  - `f2c9a4e8b1d3` executes `CREATE TABLE saved_simulations` + 3 `CREATE INDEX` statements inside one DDL transaction on a **brand-new empty table**, plus adds an FK reference to `users(id)`. On PostgreSQL, the `REFERENCES users(id)` FK briefly acquires `SHARE ROW EXCLUSIVE` on `users` at commit while creating `saved_simulations`.
  - **Honest Downtime Assessment:** This migration **does NOT claim zero-downtime**; because of the brief metadata lock on `users`, run a short maintenance window or drain writes + verify pre-migration backup on P24.
  - Passes `backend/alembic/migration_preflight.py` (`ALGOSIM_STARTUP_MODE=1`) and `backend/tests/test_migration_drift.py` (`alembic check` -> `0` drift).
- **Backup & Safe Rollback Strategy:**
  1. Take a `pg_dump` snapshot before running `alembic upgrade head` in production/staging (`P24`).
  2. **Rollback prioritizes preserving user data & disabling the feature** (deploy previous app version or disable `/api/library` mount + frontend button) **without** automatically executing `DROP TABLE saved_simulations`.
  3. Only run `alembic downgrade e1b4c9d7a2f8` (`DROP TABLE saved_simulations`) during an explicit clean schema teardown where zero user library data is needed.
- **Verification Coverage:** Verified in Stages X, Z3, and AA5 across SQLite unit/API suites and disposable PostgreSQL 16 (migration upgrade/drift/downgrade/re-upgrade + Browser → FastAPI → PG16 → Browser E2E + LRU >30 eviction survival + revocation + IDOR/spoofing + account delete). Live `algo-sim-db-1` stays untouched at `c7e3a1f9d2b4` awaiting Owner P24 sign-off.
