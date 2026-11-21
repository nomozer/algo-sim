# SHARED_CONTRACT_CHANGE_PROPOSAL — Deferred Coordinated Integration

**Status:** PROPOSAL ONLY (Zero locked shared contracts modified during Session 2)  
**Branch:** `feat/dynamic-construction-planner-model2`  
**Baseline Commit:** `08b40cc3cff9c2a66adec60dfa0b5b3808f82a62`

---

## 1. Locked Shared Contracts Kept Untouched in Session 2

During Session 2 (`feat/dynamic-construction-planner-model2`), all shared contracts below remained **byte-identical** to baseline `08b40cc3c`:

- `backend/app/ai/adapter4_route.py` (`hybrid-simulation-adapter/4`)
- `backend/app/simulation/geometry_functions/registry.py` (`geometry-functions/33`)
- `backend/app/simulation/geometry_functions/planner.py` (`geometry-fact-planner/26`)
- `backend/app/simulation/geometry_functions/engine.py` (`geometry-function-engine/24`)
- `backend/app/simulation/geometry_functions/typed_fact_next.py` & `typed_fact_next_bridge.py`
- `backend/app/main.py` (`CACHE_VERSION = "158"`)
- `backend/app/ai/{local_geometry_parser.py, local_slm_extractor.py, adaptive_input_router.py, slm_verified_normalizer.py, ...}` (Session 1 / Model 1 owned)
- `docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json`
- `backend/cache_identity.lock.json`
- `backend/experimental/construction_planner/**` and frozen `/1` & `/2` run artifacts

Instead of mutating locked shared routes or cache policy prematurely, Session 2 isolated all new runtime modules under `backend/app/simulation/construction/` and mounted dedicated additive endpoints under Session 2-owned `backend/app/simulation/step_edit_router.py` (`/api/simulation/construction/plan` and `/api/simulation/construction/step/select`).

---

## 2. Proposed Changes for a Coordinated Post-Merge Integration Wave

When Session 1 (`Model 1`) and Session 2 (`Dynamic Construction Planner + Model 2`) are reviewed and integrated together in a dedicated coordinated contract wave:

### Proposal A — Wire `AXO_DYNAMIC_CONSTRUCTION_MODE` & `alternative_plans` into `adapter4_route.py`
1. Invoke `app.simulation.construction.integration.run_with_dynamic_construction_mode` behind `AXO_DYNAMIC_CONSTRUCTION_MODE = "off" | "shadow" | "experimental"` inside `adapter4_route.build_adapter4_response` (maintaining `"off"` as initial default until soak-tested).
2. Expose optional `alternative_plans` in the envelope JSON payload so `SimulationWorkspace.tsx` renders `<ConstructionPlanSwitcher>` directly on `/api/analyze` responses whenever `>= 2` verified plans exist.
3. Bump `CACHE_VERSION` cleanly and re-lock `backend/cache_identity.lock.json` alongside any envelope schema change.

### Proposal B — Promote 9 `KERNEL_PRIMITIVE_MISSING_CONTRACT` / `PROTOTYPE_DEDUCTIVE_COMPOSITION` Operators into `/33` `registry.py`
`14 / 23` operators in `app.simulation.construction.operators.OPERATOR_SPECS` already map cleanly to `/33` `registry.REGISTRY` function IDs (`midpoint`, `divide_segment`, `centroid`, `point_reflection`, `translate_point`, `orthogonal_projection_line`, `orthogonal_projection`, `intersect_line_line`, `intersect_line_plane`, `intersection_line`, `section`, `perpendicular_line_plane`, `dihedral_angle`, `perpendicular_lines`).  
The remaining `9 / 23` operators currently backed cleanly by `app.simulation.geometry.{exact, kernel, measure}` have `registry_function_id = None`:
- `op.connect_segment`
- `op.line_through_points`
- `op.line_parallel_through_point`
- `op.plane_through_three_points`
- `op.plane_through_point_parallel_plane`
- `op.plane_through_line_parallel_line`
- `op.plane_through_point_perp_line`
- `op.common_perpendicular_skew_lines`
- `op.deduce_parallel_line_plane_transfer`

Adding typed contracts for these 9 operators to `registry.py` / `planner.py` / `engine.py` in a coordinated wave will unify `/33` Registry coverage across both static and dynamic planning.

### Proposal C — Re-Freeze `EVALUATION_CANDIDATE.json` After Coordinated Integration
- **Current behavior (expected):** Because Session 2 adds `13` product files under `backend/app/simulation/construction/` (`MEASURED_SYSTEM_PATHS`), `freeze_evaluation_candidate.py --verify-historical --json` returns **`PASS`** (recorded `/20` candidate at commit `4978ac01f` with `127` files intact), while `freeze_evaluation_candidate.py --verify` detects the added product files (`140` vs `127`).
- Per `docs/architecture/FREEZE_VERIFICATION_CONTRACT.md`, `EVALUATION_CANDIDATE.json` MUST NOT be rewritten during feature development; re-freezing belongs exclusively to the post-integration evaluation wave.
