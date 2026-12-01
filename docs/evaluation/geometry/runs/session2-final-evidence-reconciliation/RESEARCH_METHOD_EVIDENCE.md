# Research Method Evidence: Goal-Directed Dynamic 3D Geometry Construction (P6)

- **Run ID:** `session2-final-evidence-reconciliation`
- **Branch:** `feat/geometry-capability-expansion`
- **Scope Boundary Note:** All claims below are grounded in offline `ALLOW_LIVE_AI=0` execution of the Exact Kernel, `dynamic-construction-planner/2`, and isolated `Scene3D` compilation on the 96-case internal corpus.

---

## A. Goal-Directed Operator Composition

`DynamicConstructionPlanner` links problem goals directly to verified exact geometric witnesses rather than unconstrained forward chaining:
1. **Verified Premise Loading (`bridge.py`, `state.py`):** `TypedFactNext /2` facts and `frame.pending_constructions` enter an immutable `PlannerSearchState` (`MappingProxyType` mappings + order-independent `canonical_state_signature()`).
2. **Goal-Directed Candidate Generation (`planner.py`):** At each frontier expansion, unmet `GoalSpec` goals (`19` implemented geometric goal kinds, excluding meta `unsupported_goal`) propose type-safe candidate actions across the `29`-operator `OPERATOR_SPECS` inventory, checking preconditions (`_check_op_preconditions`) before step execution.
3. **Exact Kernel Execution & Replay (`operators.py`, `verifier.py`):** Every step runs over exact rational `Vec3` / `Fraction` coordinates in metric `chart_metric` (`M.using(frame.chart_metric)`), recording explicit input-output dependencies (`ConstructionNode`) until `evaluate_goal_if_witnessed` verifies witness satisfaction and `verify_full_proof_and_scene` passes **L0–L4** strict node replay (`79/79` positive cases).

## B. Primitive-Level Construction vs. Composite Final Witness Assembly

Session 2 decomposed polyhedral circumscribed sphere construction into explicit Euclidean auxiliary steps rather than a monolithic black-box oracle:
- **Primitive construction chain:**
  1. `op.triangle_circumcenter` (`O_base` — Registry `circumcenter` / `MAPPED_DIRECT`) or `op.midpoint_segment` / `op.triangle_centroid`.
  2. `op.line_perp_plane_through_point` (`ax_circ` through `O_base` perpendicular to base plane).
  3. `op.midpoint_segment` (`M_edge` on a lateral/slanted edge).
  4. `op.plane_through_point_perp_line` (`bis_edge` perpendicular bisector plane through `M_edge`).
  5. `op.intersect_line_plane` (`I_sph`, exact circumcenter intersecting `ax_circ` and `bis_edge`).
- **Explicit honesty distinction (composite assembly step):** Final goal emission still executes `op.circumscribed_sphere_polyhedron` (`sph_out` of kind `"sphere3"`), which is a **composite witness-assembly operator** (`DEFER_PROPOSE_REGISTRY_ADDITION`) that consumes the primitive witnesses `(solid_main, ax_circ, edge_endpoints, mid_edge, bis_edge, I_sph)`, verifies exact equidistance across all solid vertices in Gram metric `G`, and attaches `SphereWitness`. The graph preserves full primitive provenance without mislabeling `op.circumscribed_sphere_polyhedron` itself as a pure single-primitive step.
- Likewise, among the `29` operators: `3` are `WRAP_DEDUCTIVE_THEOREM_CONTRACT` (`op.deduce_line_perp_plane_two_lines`, `op.parallel_line_plane_from_planar_parallel`, `op.three_perpendiculars_theorem`), `14` are `MAPPED_DIRECT` to Registry `/33`, `3` are `WRAP_COMPATIBLE_PRIMITIVE`, and `9` are `DEFER_PROPOSE_REGISTRY_ADDITION`. Goal nodes (`GOAL`) and Scene3D presentation projections (`PresentationStepGraph`) are strictly separated from constructive `CONSTRUCTION` nodes.

## C. Premise Reuse & Dynamic Variation

Observed dynamically across the `96`-case corpus (`REPRODUCIBLE_SEARCH_ABLATION.json`, `test_session2_final_reconciliation.py`):
1. **Given / Pre-constructed Midpoint Reuse on 4th Lateral Edge (`SD`):** On `S.ABCD` (`SA ⊥ (ABCD)`, given `M = midpoint(SD)`), `_edge_stage` sorting prioritizes `SD` before `edge_pairs[:3]` truncation; `Plan 1` constructs `op.plane_through_point_perp_line(M, ln_S_D)` directly, whereas `Plan 2` and `Plan 3` derive `M_S_A` and `M_S_B` autonomously to showcase distinct valid perpendicular-bisector strategies (`129` total plans across `79` positive cases; multi-plan alternatives generated cleanly).
2. **Non-Orthonormal Gram Metric Equivariance (`S4-06` vs. `S.ABC 60°`):** Both `S4-06` (`OABC`, `G = [[5, 1, 0], [1, 5, 0], [0, 0, 2/3]]`, `R² = 9/4`, `9πa²`) and oblique `S.ABC 60°` (`G = [[1, 1, 0], [1, 2, 0], [0, 0, 6]]`, `R² = 2`, `8πa²`) preserve exact vertex equidistance through Cholesky `L^T v` transformation to Euclidean 3D coordinates in headless Chromium WebGL.
3. **Deduplication & Root-Action Pruning:** `canonical_state_signature()` collapses commutative permutation states, and `optimized-s2` cuts 96-case expanded states from `1,255` (`optimized` default) to `807` (`1.92x` faster) with **zero lost valid plans (`129 == 129`)**.

## D. Methodological Scope & Empirical Limits

- **Not a general unconstrained theorem prover:** Candidate generation is template-guided per goal family (`SUPPORTED_GOAL_KINDS`), with bounded search (`max_depth=5, max_expanded_states=120, max_candidate_operators=600, max_wall_clock_ms=2000.0`) and lateral-edge branching cap (`[:3]` after sorting).
- **Non-blind internal evaluation only:** The `96`-case corpus (`26` Wave 1 + `30` Dev + `40` Internal Eval) is author-constructed (`BENCHMARK_PROVENANCE = AUTHOR_CONSTRUCTED_INTERNAL_NON_BLIND_96_CASES`); `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`.
- **Experience dataset readiness (`EXPERIENCE_DATA_READINESS_REPORT.json`):** The persisted `1,451`-row JSONL across `76` expanding positive cases (`21/29` operators, `14/19` goals, `403` states, `0` duplicate `(case_id, state_sig, action_id, candidate_goal_kind)` rows, `86`-dim finite vectors) is suitable for offline exploratory analysis and schema verification, **not** standalone generalization training claims (`79` non-blind problems, requiring group splits by problem family to prevent train/test leakage).
