# COORDINATED INTEGRATION HANDOFF (SS1 <-> SS2)

**Run ID:** `model2-integration-runtime-qualification`  
**Status:** `SESSION2_MODEL2_RUNTIME_QUALIFICATION_AND_COORDINATED_INTEGRATION_REVIEW`  
**Authority Receipts:** [`BASELINE_AND_OWNERSHIP_RECEIPT.json`](BASELINE_AND_OWNERSHIP_RECEIPT.json) · [`CROSS_SESSION_CONTRACT_COMPATIBILITY.json`](CROSS_SESSION_CONTRACT_COMPATIBILITY.json) · [`FINAL_MODEL2_ADOPTION_DECISION.json`](FINAL_MODEL2_ADOPTION_DECISION.json)

---

## 1. Cross-Session Git Ownership & Overlap Audit

Since Candidate 166 (`2864d1fb58693e8dac55649ab5af25cd405be6ff`):

| Repository / Worktree | Branch | Base HEAD Recorded at Preflight | Dirty State Constraint | Modified `backend/app/` Scope | Overlap with `SS2_WT` |
|---|---|---|---|---|---|
| `MAIN` | `main` | `753745ebfba4bd09d0d09c0a9ae6b91e45329b0c` | User dirty tree preserved untouched | `accounts/`, `library/`, `main.py`, `persistence/`, `sharing/` | **`0` files** |
| `SS1_WT` | `feat/model1-development-optimization` | `9a7fa854978cf1dd5d4150bd39315b1e4947e19a` | Clean (`dirty=0`) | `ai/adaptive_input_router.py`, `ai/local_slm_extractor.py`, `ai/local_slm_runtime.py`, `ai/slm_verified_normalizer.py` | **`0` files** |
| `SS2_WT` | `feat/geometry-model2-development` | Prior `ec392caf0` + Commit 1 `fa53d5934` + `policy.py` worker-parity fix | SS2 only | Exclusively `backend/app/simulation/construction/` (`policy.py`, `planner.py`, `presentation_adapter.py`, `operators.py`, `verifier.py`, `bridge.py`, `graph.py`, `objects.py`, `state.py`, `answer_equivalence.py`, `integration.py`, `policy_artifacts/{v6,ms-v1}`) | N/A |

---

## 2. Shared Contract Coordination Items Required at Merge Window

### 2.1 Coordinated `backend/cache_identity.lock.json` Re-Lock (`SHARED_CONTRACT_COORDINATION_REQUIRED`)
Inspecting `SS1_WT/backend/cache_identity.lock.json` vs `SS2_WT/backend/cache_identity.lock.json`:
- **Identical across both sessions (7 of 9 components):** `prompts`, `grammar_card`, `synthesis_schema`, `analyze_schema`, `capability`, `typed_fact_next_surface`, and **`dynamic_construction_surface`** (`98aef82d362b8dd9808fde6e97a76e4287605b7248ae5827548536795edb0e7c`).
- **Diverged in `SS1_WT` only (2 components):**
  - `model1_semantic_fingerprint`: `fedaa866…965cfe` (`C166`/`SS2`) -> `f98fc421…1803b` (`SS1`)
  - `hybrid_route_surface`: `46ed973b…5005d293` (`C166`/`SS2`) -> `217ca6bd…a218a4` (`SS1`)
  - Resulting `semantic_environment_hash`: `e47b13a2da5acda475f5abbfe8fb825956b01614997d909098d4d965423f6521` (`C166`/`SS2`) -> `73c110dc260fea48765851709e6914a2b82c02127f0a0aeb3c97dfa61e80dcfc` (`SS1`).
- **Required Action:** Keep `CACHE_VERSION = "166"` frozen during independent work; execute `lock_cache_identity.py` re-lock **once** jointly inside the Owner-approved SS1+SS2 integration merge branch (updating `CACHE_VERSION` / `EVALUATION_CANDIDATE.json` if shipping).

### 2.2 Shared `registry.py` vs Dynamic Construction Capabilities
All 4 Session 2 capabilities below remain **unregistered** in shared [`registry.py`](../../../../../backend/app/simulation/geometry_functions/registry.py) (`geometry-functions/33`, `64` entries):
- `op.sphere_plane_intersection`
- `op.sphere_plane_tangency`
- `op.curved_solid_plane_section`
- `op.inscribed_sphere_polyhedron`

**Required Action:** When exposing any of these through `TypedFactNext` extraction and `bridge_v2` on `POST /api/analyze`, coordinate jointly across `SS1` (extraction prompts/local parser/Source Gate cues in `registry.py`) and `SS2` (`bridge.py` / `operators.py`) so Hybrid /4 authority and Dynamic Construction remain aligned.

### 2.3 Product Envelope Contract (`top-level scene3d` & Option D First-Plan Helper)
- Removing top-level wrapper `scene3d` (~`19.2%`–`21.07%` of wrapper JSON bytes, e.g., `23,129 B` / `120,456 B` and `36,040 B` / `171,073 B`) is **blocked without frontend coordination** (`SimulationWorkspace.tsx:420,4500` plus `176` frontend files reference `scene3d`).
- Internal Option D helper `presentation_adapter.compile_single_verified_plan_payload` emits valid `FIRST_VERIFIED_PLAN_READY` (`29,235 B` / `46,861 B`, `contract_ready=True`, Plan 1 unchanged after incremental attachment), ready when transport streaming is scheduled.

### 2.4 Default Runtime Promotion Prerequisites (`CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED`)
1. Default `v5_shipped` stays untouched (`AXO_MODEL2_POLICY_PROFILE` unset -> `v5_shipped`).
2. `ms_v1_scoped` is wired and AGV-verified for **opt-in deployment/testing**; promoting it (or `domain_aware_93d_scoped_cap8` if promoted in-tree) to default requires:
   - Quiescent Windows + Linux confirmation (`idle_host_cpu <= 15.0%` continuously, `llama-server` stopped; currently `TARGET_LINUX_PROFILE_NOT_MEASURED` and `max_background_cpu_pct = 67.68%`),
   - Passing M4 critical-cohort CI95 upper bounds (`<= 1.10`) alongside already-passing representative CI95 bounds (`<= 1.05`).

---

## 3. End-to-End Compatibility Verification Summary (`CROSS_SESSION_CONTRACT_COMPATIBILITY.json`)
- **Product route (`adapter4_route.run_typed_fact_next_v2_route` + `integration.verified_construction_for_served_result`):** `10/10` solvable (incl. multi-goal) cases served with `EQUIVALENT` answers; `2/2` refusal cases kept untouched `route_d.status` & `error_code` with zero DC attachment; `3/3` fault cases (`fault_unknown_profile`, `fault_bad_sha`, `fault_missing_path`) fell back cleanly (`ARTIFACT_FALLBACK`) with deterministic M0 answers identical to `off`.
- **H1/H2/H3 Preservation via `plan_for_advisor_mode`:** `8/8` probes passed across `off`, `v5_shipped`, `ms_v1_scoped`, `domain_aware_93d_scoped_cap8`, including `H2_CONE_APEX_IRR_CHORD` (`2a²√34`, `scene3d_render="non_visual"`, `scene3d_vertices=[]`, `l4_strict_replay_passed=True`) and `J1_H3_BOX_COUNTEREXAMPLE` (`CONTRADICTORY_CONSTRAINTS`).

## 4. Recommended Owner Decision Sequence
1. Review [`FINAL_MODEL2_ADOPTION_DECISION.json`](FINAL_MODEL2_ADOPTION_DECISION.json) and [`FINAL_MASTER_REPORT.md`](FINAL_MASTER_REPORT.md).
2. Open coordinated SS1–SS2 integration window to merge `SS2_WT` (keeping `v5_shipped` default, `ms_v1_scoped` opt-in) alongside `SS1_WT` and jointly re-lock `cache_identity.lock.json`.
3. Schedule an idle-host (`<= 15%` background CPU, `llama-server` stopped) + Docker/Linux confirmation pass before any default switch from `v5_shipped` to `ms_v1_scoped`.
