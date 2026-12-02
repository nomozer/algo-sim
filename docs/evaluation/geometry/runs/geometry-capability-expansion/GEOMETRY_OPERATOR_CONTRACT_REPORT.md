# Geometry Operator Contract Report — Session 2

- **Run:** `geometry-capability-expansion`
- **Branch:** `feat/geometry-capability-expansion`
- **Baseline:** `492fb758ca2e041961bb477b2ca345353c657588`
- **Compliance check:** `verify_operator_contract_compliance()` → `compliant = True`, `missing_registry_ids = []`, `invalid_contracts = []`.

---

## 1. Contract Totals Before vs After Session 2

| Metric | Baseline (`492fb758c`) | Session 2 (`feat/geometry-capability-expansion`) |
|---|---:|---:|
| `OPERATOR_SPECS` count | 23 | 29 |
| `SUPPORTED_GOAL_KINDS` count | 14 | 20 |
| `OP_CATEGORIES` | 6 (`line, plane, point, relation, section, segment`) | 7 (+ `sphere`) |
| `WITNESS_RELATIONS` | 10 | 14 (+ `circumscribed_sphere_witness`, `line_plane_projection_witness`, `triangle_circumcenter_witness`, `triangle_orthocenter_witness`) |
| `FEATURE_DIM` (`policy.py`) | 70 | 86 |
| Registry `/33` `REGISTRY` entries | 64 | 64 |

**Compliance Breakdown (`29` operators):**
- `MAPPED_DIRECT` (`REGISTRY_33_DIRECT`): `14`
- `WRAP_COMPATIBLE_PRIMITIVE` (`EXACT_KERNEL_PRIMITIVE`): `3`
- `WRAP_DEDUCTIVE_THEOREM_CONTRACT` (`DEDUCTIVE_THEOREM_CERTIFICATE`): `3`
- `DEFER_PROPOSE_REGISTRY_ADDITION`: `9` (`6` `EXACT_KERNEL_PRIMITIVE` + `3` existing/new deferred contracts including `op.circumscribed_sphere_polyhedron` `DEDUCTIVE_THEOREM_CERTIFICATE`)

---

## 2. Six New Construction Operators Added

| Operator ID | Category | Inputs | Outputs | Exact Kernel & Gram Metric Verification | Degeneracy / Refusal Codes |
|---|---|---|---|---|---|
| `op.triangle_circumcenter` | `point` | `a: point3, b: point3, c: point3` | `point: point3` | Rational Gram formulas ($\alpha, \beta$ via $M.\text{dot}(u,u), M.\text{dot}(u,v), M.\text{dot}(v,v)$); verifies `point_on_plane(O, pl)` and `distance_sq(O,a) == distance_sq(O,b) == distance_sq(O,c) > 0` | `DEGENERATE_COLLINEAR_POINTS`, `UNVERIFIED_CONSTRUCTION` |
| `op.triangle_orthocenter` | `point` | `a: point3, b: point3, c: point3` | `point: point3` | Exact Gram altitude solve + `verify_point_on_plane(H, pl)` + `M.dot(H-A, C-B) == 0`, `M.dot(H-B, C-A) == 0` | `DEGENERATE_COLLINEAR_POINTS`, `UNVERIFIED_CONSTRUCTION` |
| `op.plane_through_point_parallel_two_lines` | `plane` | `point: point3, line1: line3, line2: line3` | `plane: plane3` | Normal covector $n = d_1 \times d_2$; verifies `signed_eval(pt) == 0` and $n \cdot d_1 = 0, n \cdot d_2 = 0$; classifies containment vs strict parallelism per line | `NON_UNIQUE_AUXILIARY`, `UNVERIFIED_CONSTRUCTION` |
| `op.project_line_to_plane` | `line` | `line: line3, plane: plane3` | `line: line3` | Rejects `sin_sq_line_plane == 1`; projects two distinct line points onto `pl` in `M.using(chart_metric)` and verifies both lie on `pl` | `DEGENERATE_PERPENDICULAR_LINE_PROJECTION` |
| `op.line_perp_plane_through_point` | `line` | `point: point3, plane: plane3` | `line: line3` | Exact dual-to-vector direction `axis_dir = M.normal_vector(pl.normal)` ($G^{-1}n$); verifies `verify_line_perp_plane_gram` and `verify_point_on_line` | `DEGENERATE_UNDEFINED_PLANE`, `IMPOSSIBLE_PERPENDICULARITY` |
| `op.circumscribed_sphere_polyhedron` | `sphere` | `solid: solid, axis: line3, edge_a: point3, edge_b: point3` | `center: point3, bisector_plane: plane3, sphere: sphere3` | Intersects base circumcenter axis with perpendicular bisector plane of `(edge_a, edge_b)`; proves `MS.distance_sq(center, v) == r_sq > 0` across **every** vertex of `solid` | `DEGENERATE_COINCIDENT_POINTS`, `NON_POSITIVE_DIMENSION`, `NO_CIRCUMSCRIBED_SPHERE` |

---

## 3. Six New Goal Witness Contracts in `SUPPORTED_GOAL_KINDS`

1. `construct_section`: Witnessed by a `Section` polygon (`len >= 3`) whose vertices satisfy `pl.signed_eval(v) == 0` for the target plane and `MS.area_section(sec) > 0`.
2. `construct_intersection_line`: Witnessed by `planes_intersection_line` on two distinct non-parallel planes (`pk1 != pk2`); parallel or coincident planes never satisfy the goal.
3. `distance_planes`: Witnessed by `MS.parallel_planes(p1, p2)` (`pk1 != pk2`) plus `perp_point_plane_witness` from an anchor vertex on one plane to the opposite plane with `d2 == distance_sq_point_plane > 0`. Enables multi-plan distinct-anchor derivations.
4. `circumscribed_sphere_radius` ($R$): Witnessed by `circumscribed_sphere_witness(ck, sk)` and full all-vertex equidistance against `solid_main`.
5. `circumscribed_sphere_surface_area` ($4\pi R^2$): Formats `R.times_rational(R.radical(1, 1, 1), 4 * r_sq)` with `dim = 2`, preserving exact symbolic $\pi$.
6. `circumscribed_sphere_volume` ($\frac{4}{3}\pi R^3$): Formats `R.multiply(R.times_rational(R.radical(1, 1, 1), Fraction(4, 3) * r_sq), MS.sqrt_rational(r_sq))` with `dim = 3`.
