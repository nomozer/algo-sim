# GEOMETRY_EXPANSION_PLAN.md — Prioritized Vertical Expansion Slices

- **Run ID:** `geometry-capability-expansion`
- **Baseline:** `492fb758ca2e041961bb477b2ca345353c657588` (`CACHE_VERSION = "161"`, `ALLOW_LIVE_AI = 0`)
- **Ownership Scope:** Session 2 (`feat/geometry-capability-expansion` on `dynamic-construction-planner-model2`)

## Selection Criteria

From the Phase A inventory (`GEOMETRY_CAPABILITY_MATRIX.md`), the highest-leverage gaps in AXO are where **Vietnamese curriculum demand (Toán 11–12)** meets **incomplete end-to-end Dynamic Construction & NLU coverage** while preserving exact arithmetic (`Fraction`, `Radical`, Gram `Metric`) and avoiding over-broad out-of-scope curved-solid/symbolic-integration expansion.

Four vertical slices are selected in priority order:

---

### Slice 1 — Polyhedral Premise Closure & Exact Triangle Centers
- **Why Needed for AXO:** Trirectangular tetrahedra (*tứ diện vuông*) and pyramids with a lateral face perpendicular to the base (*mặt bên vuông góc với đáy*) are core Toán 11–12 problems, and circumcenters/orthocenters are fundamental auxiliary points used across altitudes, angles, and circumscribed spheres.
- **Current Support:** Hybrid `/4` solves `face_perpendicular_base`, `orthocenter`, and `circumcenter` statically, but `construction/bridge.py:150` drops 8 valid premise kinds and 5 `point_def` kinds; `local_geometry_parser.py` does not parse `"tứ diện vuông"` or standalone `"Gọi H là trực tâm..."` / `"Gọi O là tâm đường tròn ngoại tiếp..."`; Dynamic Construction has no `op.triangle_circumcenter` or `op.triangle_orthocenter`.
- **Missing Components:** Parser rules (`#1d`, named centers), Source Gate additive cue verification, `op.triangle_circumcenter` & `op.triangle_orthocenter` in `operators.py` + `verifier.py`, `bridge.py` premise/point_def expansion, `presentation_adapter.py` step copy.
- **Mathematical Risks:**
  - Non-Euclidean Gram charts ($G \neq I$) in oblique prisms: circumcenter and orthocenter equations must solve using $g_{11} = u \cdot_G u$, $g_{12} = u \cdot_G v$, $g_{22} = v \cdot_G v$ in exact `Fraction` rather than assuming Euclidean dot products.
  - Collinear vertices ($g_{11}g_{22} - g_{12}^2 = 0$) must fail closed with `DEGENERATE_COLLINEAR_POINTS`.
- **Acceptance Criteria:** End-to-end raw Vietnamese → Hybrid `/4` → Dynamic Construction (`L0`–`L4`) → Exact Answer Agreement (`EQUIVALENT`) + negative degeneracy tests + non-diagonal Gram test + vertex-renaming/scaling metamorphic invariance.

### Slice 2 — Dynamic Cross-Section & Plane-Plane Intersection
- **Why Needed for AXO:** Constructing cross-sections (*thiết diện*) and plane-plane intersection lines (*giao tuyến*) are central spatial-geometry learning tasks in Grade 11, where students primarily want step-by-step 3D construction rather than only a scalar area.
- **Current Support:** Hybrid `/4` + `section.py` + `adapter4_route.py` support sections and `construct_intersection_line` statically, but Dynamic Construction only supports `section_area` (for 3-point and parallel planes), drops `plane_relation == "perpendicular"`, lacks `op.plane_through_point_parallel_two_lines`, and has no `construct_section` or `construct_intersection_line` goal.
- **Missing Components:** `op.plane_through_point_parallel_two_lines`, `construct_section` & `construct_intersection_line` goals in `operators.py`/`planner.py`/`bridge.py`/`verifier.py`, honest non-scalar simulation agreement in `answer_equivalence.py` (no fabricated scalars!), and pedagogical step visibility/highlighting in `presentation_adapter.py`.
- **Mathematical Risks:**
  - Parallel direction lines in `op.plane_through_point_parallel_two_lines` ($d_1 \times d_2 = 0$) or parallel/coincident planes in `construct_intersection_line` must fail closed (`DEGENERATE_COLLINEAR_POINTS`, `DEGENERATE_PARALLEL_NO_INTERSECTION`, `DEGENERATE_CONTAINED_INFINITE_INTERSECTION`).
  - Weakening `answer_equivalence.py` must be avoided: `EQUIVALENT` for simulation-only goals is permitted ONLY when Hybrid has zero scalar `ask_*` calls and matching section/intersection witnesses.
- **Acceptance Criteria:** Pure simulation-only cross-sections, `section_area` across perpendicular/parallel-two-lines planes, plane-plane intersection lines (e.g., trapezoid base `(SAB) ∩ (SCD)`), closed polygon topology/coplanarity/ordering checks, and negative parallel/coincident refusals.

### Slice 3 — Parallel-Plane Distance, Line-to-Plane Projection & Dihedral Angle Clarity
- **Why Needed for AXO:** Distance between parallel planes, projecting a line onto a plane, and Grade 11–12 bracketed dihedral angles `[P, XY, Q]` frequently appear in exams and require clear auxiliary perpendicular/projection witnesses in Scene3D.
- **Current Support:** Hybrid `/4` computes `ask_distance_planes`, `dihedral_angle`, and line-plane angles, but Dynamic Construction lacks `distance_planes` and `op.project_line_to_plane`, and `local_geometry_parser.py` lacks `[P, XY, Q]` as a goal and `"hình chiếu của đường thẳng ... lên ..."` phrasing.
- **Missing Components:** Parser rules (`[P, XY, Q]` goal, line-to-plane projection), `op.project_line_to_plane`, `distance_planes` goal + multi-plan anchor enumeration in `planner.py`, `verifier.py` L2/L3 checks, `answer_equivalence.py` mapping, `presentation_adapter.py` step copy, and frontend Scene3D verification.
- **Mathematical Risks:**
  - Asking `distance_planes` on intersecting planes must fail closed (never return 0).
  - Projecting a line perpendicular to the target plane collapses to a single point and must fail closed (`DEGENERATE_COINCIDENT_POINTS`).
  - Directed dihedral angle `[P, XY, Q]` vs acute `angle_plane_plane` semantics must stay distinct in Hybrid `/4` and `answer_equivalence.py`.
- **Acceptance Criteria:** Parallel diagonal cube planes `(BDA')` & `(B'D'C)` (`a√3/3`) with multi-plan vertex anchors, line projection on orthogonal + oblique Gram charts, bracketed dihedral `[S, BC, A]` parsing and exact solve, and negative intersecting/perpendicular refusals.

### Slice 4 — Circumscribed Sphere of Polyhedra (End-to-End Dynamic Auxiliary Construction)
- **Why Needed for AXO:** Circumscribed spheres (*mặt cầu ngoại tiếp*) of pyramids, tetrahedra, and prisms are high-value Grade 12 problems where students struggle to see the auxiliary construction (base circumcenter $O$ → perpendicular axis $\Delta$ → edge midpoint $M$ → perpendicular bisector plane $\beta$ → center $I = \Delta \cap \beta$).
- **Current Support:** Hybrid `/4` solves circumscribed spheres statically via `curved.py::circumscribed_sphere`, but `local_geometry_parser.py` fails on direct queries (`"Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC"`) without a prior `"Gọi (S)..."` declaration, and Dynamic Construction rejects all sphere solids/goals.
- **Missing Components:** Direct-query parser support (+ `tứ diện` / `hộp chữ nhật` targets), `SphereWitness` in `objects.py`, `op.line_perp_plane_through_point` (using exact $G^{-1} n$ covector-to-vector map) and `op.circumscribed_sphere_polyhedron`, 3 sphere goals (`circumscribed_sphere_radius`, `circumscribed_sphere_surface_area`, `circumscribed_sphere_volume`) across `bridge.py`/`planner.py`/`verifier.py`/`answer_equivalence.py`/`presentation_adapter.py`, Scene3D sphere rendering verification, and Model 2 compatibility updates in `policy.py`.
- **Mathematical Risks:**
  - Non-cyclic bases (e.g., $60^\circ$ rhombus) or coplanar/skew edge-bisector failures must fail closed with `NO_CIRCUMSCRIBED_SPHERE` after checking exact $d_G^2(I, V_k) = R^2$ across **all** solid vertices.
  - Adding `op.*` and `SUPPORTED_GOAL_KINDS` changes `operator_contract_hash()` and `FEATURE_DIM`: `axo-construction-policy-v3_s1.json` MUST remain untouched and fail closed cleanly back to deterministic M0.
- **Acceptance Criteria:** Direct Vietnamese text → Hybrid `/4` → Dynamic Construction (multi-plan via distinct lateral edge bisectors!) → L0–L4 → Exact Answer Agreement (`EQUIVALENT` for radius, $4\pi R^2$, $\frac{4}{3}\pi R^3$) → Scene3D `curved_solid` (`sphere`) step navigation & Vitest + build PASS + non-cyclic negative refusal.
