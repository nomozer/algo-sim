# Cache Identity and Compatibility Migration Plan

- **Campaign:** `coordinated-integration-reliability-closure` (CIRC, Session 2)
- **Scope:** Specification & migration plan only. Inside CIRC, `CACHE_VERSION` remains **`"166"`**, `backend/cache_identity.lock.json` is never modified or re-locked, no `Candidate 167` artifact or migration is executed, and all product defaults remain unchanged (`DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, `operator_contract_hash_v2() = "be5d09cbf387319c"`).

---

## 1. Current Cache & Runtime Identity Invariants (Locked at `166`)

1. **`CACHE_VERSION = "166"`** (`backend/app/main.py`) locks exact request cache rows in `SimulationCache` (`simulation_cache.policy_version`).
2. **Route D policy suffix (`_effective_route_d_cache_policy()` in `backend/app/main.py`)**:
   - When `AXO_DYNAMIC_CONSTRUCTION_MODE` is off (product default), `dynamic_cache_policy_suffix()` (`backend/app/simulation/construction/integration.py`) returns `""`, producing `"166:route-d"`.
   - When `AXO_DYNAMIC_CONSTRUCTION_MODE="experimental"` is enabled at startup, the suffix isolates dynamic construction caches into `"166:route-d:dyn:<engine>:<profile>:<ver>"` so experimental runs never poison default cached envelopes.
   - Requests whose `dynamic_construction.status == "DEFERRED"` (`_dynamic_construction_deferred(response)`) are explicitly bypassed by `_store_route_d` so transient skips are never pinned in cache.
3. **Machine-Verified Cache Lock (`backend/scripts/lock_cache_identity.py --verify`)**:
   - `backend/cache_identity.lock.json` pins `semantic_environment_fingerprint()` (`backend/app/runtime_identity.py`), which hashes:
     - `prompts` (`skills/*.md`), `grammar_card` (default & `"hinh_hoc"`), `synthesis_schema`, `analyze_schema`,
     - `capability` (`stable_capability_hash()` over IR signatures, measure obligations, checkers),
     - `model1_semantic_fingerprint` (`resolve_local_slm_model_spec` + `compute_model1_semantic_fingerprint`),
     - `dynamic_construction_surface` (`mode`, `advisor_mode`, `search_engine`, `trained_policy_identity`, `integration_version`, `operator_contract_hash`).
   - Verified cleanly before and during CIRC (`all checks passed`, locked at `CACHE_VERSION = "166"`), alongside historical Candidate-166 freeze verification (`11/11` in `backend/scripts/run_historical_freeze_verification.py`).
4. **Why CIRC Keeps `166` Unchanged:**
   - All SS2 code edits in CIRC (`EXPOSURE-SBRC-1` parallel-line domain handling in `operators.py`/`planner.py`/`graph.py`, opt-in `PolicyGuide.timeout_mode` in `policy.py`, `P7_D02`–`P7_D04` bridge/provenance fixes in `bridge.py`/`answer_equivalence.py`) keep all product defaults (`DEFAULT_SEARCH_ENGINE`, `DEFAULT_MODEL2_POLICY_PROFILE`, `operator_contract_hash_v2`) and `semantic_environment_fingerprint()` identical to locked `166`.

---

## 2. Why Coordinated Integration Requires a Bump (`166` -> `167`)

When MAIN, SS1, and SS2 are integrated under Owner authorization, **four** independent compatibility boundaries change simultaneously and require a coordinated `CACHE_VERSION` bump to `"167"` (never before Owner approval):

1. **HTTP Student Answer Projection (`SimulationCache` invalidation):**
   - Existing `SimulationCache` rows cached under `"166:route-d"` or `"166:route-d:dyn:*"` store full serialized envelopes (`envelope_json`) containing `route_d.answers`, `route_d.answer_exact`, `dynamic_construction.answer/answers`, `alternative_plans[*].answer/answers`, and `scene3d.objects["kq_*"]`.
   - Without bumping `CACHE_VERSION` to `"167"`, `POST /api/analyze` cache hits (`_cache_lookup` -> `_served_route_d`) would continue returning unprojected `166` payloads directly to student clients.
2. **Engine / Policy Promotion & Bridge/Domain Semantics (`EXPOSURE-SBRC-1` + `P7_D02`–`P7_D04` + Candidate Default Cutover):**
   - Switching active dynamic construction defaults (e.g. from `optimized` + `v5_shipped` to the CIRC-qualified Stage-B + Rel98 + deterministic-budget configuration, and activating SS2 construction improvements on `/api/analyze`) changes `dynamic_construction_surface` (`search_engine`, `trained_policy_identity`, `advisor_mode`) and changes specific edge outcomes (`SB_F6_SKEW_2`, `P7_D02`–`P7_D04` from refused/skipped to solved/attached).
3. **SS1 Parser/Lowering + Shared `registry.py` C1–C5 Contract Changes (`CACHE_VERSION` Discipline):**
   - Updating SS1 `local_geometry_parser.py` / `local_curved_sphere_lowering.py` and Shared Core `registry.py` (for `C1–C5`: e.g. `FH_56` `"khi"` disambiguation, `SYNC_H04` inline axial section lowering, `P75_70` `V(...)` shorthand) flips previously refused requests to served (and updates refusal preciseness) — shifting `model1_semantic_fingerprint` and/or `capability`.
4. **`runtime_identity.py` Alignment Between MAIN, SS1, and SS2:**
   - `build` diff inspection against SS1 (`a4bacf65`) shows SS1 modifies `backend/app/runtime_identity.py` (`resolve_ss1_dev_baseline_enabled()`). Integrated runtime must unify SS1's `default_ptr` resolution and SS2's `dynamic_construction_surface` fingerprint before running `lock_cache_identity.py --relock` for `167`.

---

## 3. Non-Cache Persistent Storage Migration (`LearningHistoryEntry`, `SavedSimulation`, `SharedSimulation`)

Bumping `CACHE_VERSION` from `"166"` to `"167"` **only invalidates `SimulationCache` lookups on `/api/analyze`**. Three persistent user-facing tables store serialized snapshots/envelopes outside `SimulationCache` and **cannot rely on `CACHE_VERSION` alone**:

| Table / Service | Stored Payload | Leakage Risk on Old `166` Rows | Required Migration / Read-Path Rule |
|---|---|---|---|
| `SimulationCache` (`persistence/db.py`, `main.py`) | `envelope_json` keyed by normalized text + `policy_version` | Contains `route_d.answers`, `dynamic_construction.answer`, `alternative_plans[*].answer` | Automatic MISS after `CACHE_VERSION = "167"`; optionally purge stale `< "167"` rows in batch maintenance |
| `LearningHistoryEntry` (`persistence/db.py`, read by `main.py` & `library/service.py`) | Historical `envelope_json` (`original_input`, `title`, `scene3d`, `alternative_plans`, `route_d`) | `open_saved_simulation` (`library/service.py:874+`) parses `hist.envelope_json` and returns it directly (`"envelope": envelope`) without consulting `SimulationCache` | **Server-side read-path sanitizer / re-projection (`project_student_facing_envelope`)**: strip all prohibited answer keys and `kq_*` answer-value overlays unless role/auth explicitly permits teacher/internal view |
| `SavedSimulation` (`persistence/library_models.py`) | Foreign-key style ref (`source_kind`: `public_sample` / `personal_history` / `shared_link`) | When `source_kind == "personal_history"`, opens via `LearningHistoryEntry.envelope_json` | Covered automatically once `library/service.py` enforces server-side read-path projection on `hist.envelope_json` and share snapshots |
| `SharedSimulation` (`sharing/snapshot.py`, `sharing/service.py`) | `snapshot_json` (`scene3d`, sanitized snapshot fields) | `snapshot.py` selects from `base_env.get("alternative_plans")`, `base_env.get("scene3d")`, or `client_data.get("scene3d")` | Enforce student-safe strip on `snapshot.py` output & `route_d_simulation` metadata so shared student links never expose `kq_*` numeric answers or hidden `answer` fields |

---

## 4. Candidate `167` Execution & Verification Sequence (Post-Approval Only)

Candidate `167` MUST NOT be started before Owner approves the coordinated integration window (`OWNER_INTEGRATION_APPROVAL_PENDING`). When authorized:

1. **Freeze Pre-Integration Point:** Confirm `MAIN`, `SS1`, and `SS2` commit hashes match the handoff manifest (`COORDINATED_INTEGRATION_EXECUTION_PLAN.md`).
2. **Synchronize `runtime_identity.py` & Bump Constant:** Merge `SS1` and `SS2` `runtime_identity.py` changes cleanly; update `CACHE_VERSION = "167"` in `backend/app/main.py`.
3. **Update Cache Invalidation & Historical Freeze Handling:**
   - Replace/update the Candidate-166 freeze assertions (the 11 `Candidate-166` deselected test nodes from SBRC/CIRC remain deselected under `166` and are retired/updated explicitly for `167` in the integration commit per Owner direction — never silently deleted without an explicit `167` replacement test!).
   - Add `test_cache_candidate_167_invalidation.py` proving: (a) cached `166:route-d*` rows MISS under `167`, (b) `dynamic_cache_policy_suffix()` isolates active search engine + Rel98 profile cleanly, (c) `_dynamic_construction_deferred` responses never enter `simulation_cache`.
   - Run `python backend/scripts/lock_cache_identity.py --relock` (explicitly committing the new `backend/cache_identity.lock.json` matching `167`), then run `lock_cache_identity.py --verify`.
4. **Verify Read-Path Re-Projection Over Legacy DB Fixtures:** Seed SQLite test fixtures containing raw `166`-era `LearningHistoryEntry.envelope_json` and `SharedSimulation.snapshot_json` payloads with embedded answers, and verify `library/service.py` + `sharing/snapshot.py` strip every prohibited field cleanly while preserving `steps`, `scene3d` structural objects, and `answer_parity_verified`.
5. **Rollback Rule:** Any rollback after `167` deployment MUST either (a) deploy a forward `168` cache bump (`167 -> 168`) or (b) revert to the pre-cutover Git tag with an explicit DB cache-row eviction of `"167:*"` rows so `"166"` pods never read `"167"` payloads (and vice versa).
