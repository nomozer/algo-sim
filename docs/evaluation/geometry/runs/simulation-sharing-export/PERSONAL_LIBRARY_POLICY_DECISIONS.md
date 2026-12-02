# Personal Library Policy Decisions (`DP-2 DECIDED BY OWNER · DP-1/DP-3/DP-4/DP-5 PENDING OWNER DECISION`)

- **Campaign:** `simulation-sharing-export` (Stages **AC–AM** + **Release Integration**)
- **Baseline:** `2864d1fb5` (`CACHE_VERSION = "166"`, Alembic head `a4d7e2b9c5f1`)
- **Decision Status Summary:** **`DP-2` DECIDED BY OWNER** (Owner Principles 1, 2, 3, 4, 9); **`DP-1`, `DP-3`, `DP-4`, `DP-5` remain `PENDING OWNER DECISION`**.
- **Scope Rule:** None of `DP-1`, `DP-3`, `DP-4`, or `DP-5` are self-approved by engineering automation. Production live DB migration (`P24` on `algo-sim-db-1`) requires explicit Owner sign-off on the remaining items.

---

## Decision Matrix (`DP-1` through `DP-5`)

| ID | Policy Question | Implemented Technical Baseline (Verified in AC5 & AD4 PG16.6) | Alternative Owner Option & Impact | Decision Status |
|---|---|---|---|---|
| **DP-1** | What happens when a teacher/owner revokes a share link (or deletes their account/history) after a student saved `/s/:shareId`? | Keeps a tombstoned row (`availability = "revoked"`) and atomically **scrubs** `title_snapshot = ""`, `simulation_id = ""`, `solid_family = null`, `step_count = 0`, `source_ref = null` at rest before/on revoke and in HTTP responses; Library shows monochrome `IconUnlink` (`32px`) + `"Mô phỏng không còn khả dụng"` + `"Đã thu hồi"` + `"Bỏ lưu"`, `GET .../open` returns `410 SHARE_REVOKED`, and search `q` skips unavailable cards (`0` oracle leak). | Auto-delete student `saved_simulations` rows on revoke. *Tradeoff:* Students lose context why a saved revision item vanished without an explicit `"Đã thu hồi"` notice; keeping tombstones consumes a quota slot until `"Bỏ lưu"` (verified at 100/100 in `test_ac5_capacity_99_100_101_duplicate_retry_and_admin_delete_race`). | **`PENDING OWNER DECISION`** |
| **DP-2** | What happens when an owner deletes one of their own personal simulations from Sidebar or Workspace `⋯`? | `inspectPersonalDeleteImpact` queries `/api/library/saved/status` and active shares (`history:*`, `edited-hist:*`); modal shows 4 exact state-specific warnings (`saved+shared`, `savedOnly`, `sharedOnly`, `neither`) with neutral fallback copy only while checks are pending. Confirming deletes the personal history entry, removes the owner's `saved_simulations` entry, and revokes any linked `shared_simulations` under `users -> shared_simulations -> saved_simulations` lock hierarchy (`0` orphans). | Silently detach/clone the deleted personal item into an independent saved snapshot instead of revoking shares & saved refs. *Tradeoff:* Duplicating multi-hundred-KB `envelope_json` blobs contradicts reference-only storage architecture and leaves public links live after owner deletion. | **`PENDING OWNER DECISION`** |
| **DP-3** | How does Library bookmarking interact with the 30-item Learning History LRU limit? | `prune_unreferenced_history_lru` exempts `personal_history` rows actively referenced in `saved_simulations`, `GET /api/history` keeps `.limit(30)` visible rolling history, and unsaving a problem past position 30 immediately reclaims its orphan `learning_history_entries` row inside the same transaction (`reclaimedHistoryCount`). Consumes `0` `/api/analyze` calls. | Hard-copy `envelope_json` into `saved_simulations` and let `learning_history_entries` evict freely at 30. *Tradeoff:* Duplicates up to `~120 KB/item` across both tables and requires dual-write migration logic if edits or step cursors sync later. | **`PENDING OWNER DECISION`** |
| **DP-4** | What is the per-user Personal Library capacity cap and how are limit errors handled? | Configurable `PERSONAL_LIBRARY_MAX_ITEMS` defaulting to **`100`** items across all `sourceKind` types (`public_sample`, `personal_history`, `shared_link`, plus retained `"revoked"` cards until `"Bỏ lưu"`). Saving the 101st item fails closed with HTTP `409 LIBRARY_LIMIT_REACHED` (tested under concurrent PG16.6 barrier at `99 -> 100 -> 101`) with zero auto-eviction; idempotent duplicate save returns `200 alreadySaved=true`. | Raise/lower cap (e.g., `50` students / `200` teachers), exclude revoked tombstones from quota, or apply LRU auto-eviction. *Tradeoff:* Auto-eviction violates explicit user bookmarking guarantees; excluding tombstones requires extra filter semantics. | **`PENDING OWNER DECISION`** |
| **DP-5** | How & when is Personal Library exposed against production / live PostgreSQL (`algo-sim-db-1`)? | Code defaults ON in API/UI while remaining strictly **fail-closed** (`HTTP 503 LIBRARY_UNAVAILABLE`) against unmigrated DBs (`algo-sim-db-1` stays at `c7e3a1f9d2b4`), never falling back to `localStorage`. Applied cleanly to isolated PG16.6 (`f2c9a4e8b1d3` atop `e1b4c9d7a2f8`). Includes Guest `AuthGateModal` return-to-save flow, unverified/suspended account redirect guard, `X-Robots-Tag: noindex, nofollow`, and 4-state DP-2 warnings. | Hide `Đã lưu` tab behind a runtime feature flag during staged rollout, or hide Save for guests instead of opening `AuthGateModal`. *Tradeoff:* Feature flag delays multi-device library availability even post-migration; hiding Save reduces discoverability of saving shared links (`AuthGate` verified non-saving on cancel). | **`PENDING OWNER DECISION`** |

---

## Owner Sign-Off Block (Do Not Auto-Populate)

- [ ] **DP-1 Decision:** Approve tombstoned `"Đã thu hồi"` with at-rest scrub *(baseline)* / Request auto-prune
- [ ] **DP-2 Decision:** Approve live 4-state warning + warn-and-cascade delete *(baseline)* / Request alternative
- [ ] **DP-3 Decision:** Approve LRU-exempt reference + unsave reclamation *(baseline)* / Request alternative
- [ ] **DP-4 Decision:** Approve `PERSONAL_LIBRARY_MAX_ITEMS = 100` (`409` fail-closed, tombstones count until `"Bỏ lưu"`) *(baseline)* / Adjust cap
- [ ] **DP-5 Decision:** Authorize `P24` live DB migration window (`c7e3a1f9d2b4 -> e1b4c9d7a2f8 -> f2c9a4e8b1d3`) after `P23` acceptance

---

## Stage AE1 & Release Integration Addendum to DP-2 (`DP-1, DP-3, DP-4, DP-5` Remain **`PENDING OWNER DECISION`**)

- **Updated `DP-2` Decided Behavior (Non-Cascading History Deletion via `history_hidden_at`, Revision `a4d7e2b9c5f1` — Per Owner Principles 1, 2, 3, 4, 9):**
  - Deleting an entry from personal History (`DELETE /api/history/{entry_id}` / sidebar / workspace `Xóa`) **only removes the entry from the user's visible History list and closes open Workspace tabs**.
  - When the history entry is still referenced by any `SavedSimulation` (`source_type='personal_history'`) or unrevoked share (`history:<key>` / `edited-hist:<id>`), the backend sets `history_hidden_at` (soft-hide) instead of hard-deleting the backing record so Saved Library items and `/s/:shareId` links stay fully functional; unreferenced hidden rows are hard-deleted once saved/share references are removed.
  - **Release Integration `skipHistoryRecord` Closure (`P1-1`):** Reopening a saved `personal_history` simulation whose History row was previously soft-hidden passes `{ skipHistoryRecord: true }` from `LibraryView.tsx` into `store.ts` `loadEnvelope` so it opens cleanly in Workspace without resurrecting the entry into LeftSidebar History (verified in `personal-library.test.tsx` and live AD1 Playwright reload test).
- **Policy Status Notice:** `DP-2` is **`DECIDED BY OWNER`** (Principles 1, 2, 3, 4, 9). `DP-1`, `DP-3`, `DP-4`, and `DP-5` remain **`PENDING OWNER DECISION`** prior to **`P24`** live DB cutover.
