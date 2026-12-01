# Primitive Construction Graph & Goal-Directed Planning Report

**Run:** `geometry-construction-soundness-maturation`  
**Branch:** `feat/geometry-capability-expansion`

## 1. Circumsphere Primitive-Chain Decomposition

In Wave 1 (`28ff53c92`), circumscribed-sphere construction ran directly as a monolithic single operator (`op.circumscribed_sphere_polyhedron`). In Wave 2 (`operators.py` & `planner.py`), while preserving `OPERATOR_SPECS` metadata (`FEATURE_DIM = 86`, `29` operators) for exact Model 2 backward schema compatibility, candidate generation (`_generate_candidates`) decomposes circumsphere construction into explicit, independently verified primitive steps:

1. `op.triangle_circumcenter` -> determines base circumcenter (`O_base`), or reuses an already-present point on the base plane equidistant from the base triangle vertices.
2. Early cyclicity check (`len(base_all) > 3`): rejects non-cyclic polygonal bases (e.g. `S4-09` rhombus with `BAD = 60°`) immediately with `NO_CIRCUMSCRIBED_SPHERE` before emitting edge bisectors.
3. `op.line_perp_plane_through_point` -> constructs circumaxis `ax_circ` through `O_base` perpendicular to the base plane (or reuses an existing witnessed perpendicular axis).
4. `op.line_through_points` + `op.midpoint_segment` -> selects non-orthogonal lateral edge `(tid, bid)` (bounded to `edge_pairs[:3]` to avoid combinatorial blow-up and locking active edge stage once started) and reuses existing midpoint when present.
5. `op.plane_through_point_perp_line` -> constructs orthogonal bisector plane `bis_<tid>_<bid>`.
6. `op.intersect_line_plane` -> intersects `ax_circ` with the bisector plane to obtain circumcenter `I_sph` (**skipped cleanly when `mid_id` already lies on `ax_circ`**).
7. `op.circumscribed_sphere_polyhedron` (`params={"primitive_chain": True}`) -> verifies exact rational equidistance across every vertex in `poly.vertices` and emits `sph_out`.

## 2. Demonstrated Premise Reuse & Step Skipping

- On `S4-01` / `PRIM_SPH` (`S.ABCD` square side `2a`, `SA = 2a`), diagonal lateral edge `SC` has midpoint `M_S_C = (a, a, a)` directly on the circumaxis `ax_circ` through `O_base = (a, a, 0)`. The planner detects `distance_sq_point_line(pts[mid_id], ax_ln) == 0`, binds `ctr_id = mid_id`, and **skips `op.intersect_line_plane` in the shortest verified plan** (5 primitive steps), while still enumerating full 6-primitive alternative branches (`S-A` / `S-B`, or when `SA = 4a` where `M_S_C ∉ ax_circ`).
- Multi-plan branching is preserved across polyhedral circumspheres (`S4-01`..`S4-08`: 2–3 distinct verified plans each), parallel planes (`S3-01`..`S3-03`), distances (`S1-01`..`S1-06`), and dihedral angles (`S3-04`, `S3-05`).

## 3. Reconciliation of Historical Traces (73 -> 75 Verified Traces)

- In Wave 1, `S3-04` and `S3-05` generated depth-3 fallback dihedral candidates that failed L3 replay (`UNVERIFIED_CONSTRUCTION`) — accounting for the `73 / 75` gap.
- Root cause: `evaluate_goal_if_witnessed("angle_plane_plane")` in `operators.py` required the perpendicular projection witness without confirming `src_pk` lay on `plp_k` and without appending `src_pk` to `witness_keys`, leaving `op.project_point_to_line` disconnected in `dependency_ids`.
- Fix (`operators.py`): enforced `("point_on_plane", (src_pk, plp_k))` and `(fk, plp_k)` and added `src_pk` to `witness_keys`. Both `S3-04` (`45°`) and `S3-05` (`60°`) now yield `2` L0–L4 verified plans.
