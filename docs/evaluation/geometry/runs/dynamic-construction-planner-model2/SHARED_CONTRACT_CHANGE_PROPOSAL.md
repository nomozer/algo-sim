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

Instead of mutating locked shared routes or cache policy prematurely, Session 2 isolated all new runtime modules under `backend/app/simulation/construction/` and mounted dedicated additive endpoints under Session 2-owned `backend/app/simulation/step_edit_router.py` (`POST /api/simulation/construction/plan`, `POST /api/simulation/construction/step/select`, and `POST /api/simulation/construction/analyze-text`).

---

## 2. Proposed Changes for a Coordinated Post-Merge Integration Wave

### Proposal A — Wire `AXO_DYNAMIC_CONSTRUCTION_MODE` & `alternative_plans` into `backend/app/ai/adapter4_route.py`

When coordinated integration is authorized, apply the following minimal, flag-gated patch to `backend/app/ai/adapter4_route.py` (keeps `AXO_DYNAMIC_CONSTRUCTION_MODE="off"` by default and requires bumping `CACHE_VERSION` + re-locking `backend/cache_identity.lock.json`):

```diff
--- a/backend/app/ai/adapter4_route.py
+++ b/backend/app/ai/adapter4_route.py
@@ -424,6 +424,18 @@ def build_adapter4_response(result: KetQuaTuyen, problem_text: str) -> dict[str,
         texts += [s.get("learner_text", "") for s in scene["formation"]["steps"]]
         if any(_noi_chung_minh(t) for t in texts):
             raise PreviewInvalid("PREVIEW_PROOF_TEXT_INVALID")
+        from app.simulation.construction.integration import (
+            resolve_dynamic_construction_mode,
+            run_with_dynamic_construction_mode,
+        )
+        dyn_mode = resolve_dynamic_construction_mode()
+        if dyn_mode != "off" and getattr(result, "ai", None):
+            dyn_out = run_with_dynamic_construction_mode(
+                case_id="adapter4_integrated",
+                problem_text=problem_text,
+                raw_facts_payload=result.ai,
+                mode=dyn_mode,
+            )
+            if dyn_out.get("multiplan_bundle") and dyn_out.get("served_by") == "DYNAMIC_CONSTRUCTION_PLANNER_V2":
+                envelope["alternative_plans"] = dyn_out["multiplan_bundle"]["plans"]
         route.update(planner=planner, source_provenance=provenance, construction_trace=deepcopy(result.trace))
         return {"schema_version": ROUTE_D_SIMULATION_V4_SCHEMA_VERSION, "envelope": envelope, "route_d": route}
```

### Proposal B — Promote 9 Operators into `/33` `registry.py` (Per `REGISTRY_23_OPERATOR_CONTRACT_AUDIT.json`)

Full audit in `REGISTRY_23_OPERATOR_CONTRACT_AUDIT.json` verifies `23` construction operators against `64` functions in `Registry /33` (`verify_operator_contract_compliance()["compliant"] == True`):
- **`14` `MAPPED_DIRECT`** (`REGISTRY_33_DIRECT`)
- **`3` `WRAP_COMPATIBLE_PRIMITIVE`** (`op.connect_segment`, `op.line_through_points`, `op.plane_through_three_points`)
- **`1` `WRAP_DEDUCTIVE_THEOREM_CONTRACT`** (`op.deduce_parallel_line_plane_transfer`)
- **`5` `DEFER_PROPOSE_REGISTRY_ADDITION`** (`op.line_parallel_through_point`, `op.plane_through_point_parallel_plane`, `op.plane_through_line_parallel_line`, `op.plane_through_point_perp_line`, `op.common_perpendicular_skew_lines`)

Each unmapped operator specifies its `registry_gap_reason`, `exact_kernel_backing`, `proposed_registry_function_id`, `proposed_registry_signature`, precondition/degeneracy checks, and promotion criteria for coordinated review.

### Proposal C — Re-Freeze `EVALUATION_CANDIDATE.json` After Coordinated Integration

- **Current behavior (expected):** Because Session 2 adds product files under `backend/app/simulation/construction/` (`MEASURED_SYSTEM_PATHS`), `freeze_evaluation_candidate.py --verify-historical --json` returns **`PASS`** (recorded `/20` candidate at commit `4978ac01f` with `127` files intact), while `freeze_evaluation_candidate.py --verify` flags expected drift (`BLOCKED_BY_EXPECTED_FREEZE_DRIFT`).
- Per `docs/architecture/FREEZE_VERIFICATION_CONTRACT.md`, `EVALUATION_CANDIDATE.json` MUST NOT be rewritten during feature development; re-freezing belongs exclusively to the post-integration evaluation wave.
