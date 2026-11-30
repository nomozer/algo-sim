# Prototype Integration Contracts (Phase M — Pre-Integration Only)

- **Generated at:** `2026-11-30T19:23:45.683565+00:00`
- **Research subject commit:** `092e05d007d6cf8d7724ec8297524be6956b3fa0`
- **Owner Boundary:** Written AFTER Phase L verification. No changes to production `operator_contract_hash`, `registry.py`, `TypedFactNext /2`, `cache_identity.lock.json`, or Scene3D bundle schemas are applied in this campaign.

Each contract below specifies the 15 required dimensions prior to Coordinated Integration.

---

## Contract M1 — Sphere–Plane Intersection & Tangency

1. **Proposed `goal_kind` / Target Representation:** `sphere_plane_intersection_circle` (radius & circle center) and `sphere_plane_tangency_point` (witness point); reuses `Sphere3` / `Circle3` / `Point3`.
2. **Required `TypedFactNext /2` Input Facts:** `sphere(center, radius_expr)` (or `circumscribed_sphere`/`inscribed_sphere`), `plane(...)`, explicit intersection/tangency goal target.
3. **Reuse Strategy Over Existing Kernel & Operators:** Reuse existing `drop_perp_point_plane` (`Point3`, perpendicularity witness `perp_point_plane_witness`), `distance_point_plane` (`OH`), `curved.CurvedSolid`, and `curved.intersect_plane_curved` instead of re-implementing projection math.
4. **Atomic Operator Decomposition & Reused Intermediate Objects:**
   - Step 1: Resolve `sphere_center` `O` and `radius_sq` `R²`.
   - Step 2: Reuse existing `foot` `H` on cutting plane `P` if `d_sq == 0` (`O` lies on `P`, great circle) or an existing frame point equals `project_point_onto_plane(O, P)`; otherwise construct `H = drop_perp_point_plane(O, P)` + perpendicular radius segment `OH`.
   - Step 3: Branch atomically on `OH²` vs `R²` (`construct_sphere_tangent_point` if `OH² == R²`; `construct_secant_circle` with `r_c² = R² - OH²` if `OH² < R²`).
5. **Preconditions & Proof Invariants (L0–L4):** `R² > 0`; `P.signed_eval(H) == 0`; `H != O => plane_covector(O - H) x P.normal == 0`; `OH² == distance_sq(O, H)`; when secant, every circle generator point `(H + u)` with `M.norm_sq(u) = r_c²` & `P.normal . u = 0` satisfies `distance_sq(O, H + u) == R²`.
6. **Exact Algebraic Domain Limits (`Fraction` / `Radical`):** All coordinates in `Fraction^3`; `d_sq` and `r_c_sq` in `Fraction`; displayed radii `R.sqrt_rational(r_c_sq)` in exact `Radical`. Non-`Fraction` plane normals fail closed.
7. **Pedagogical Step & Why-Explanation Structure:** Show `(1)` identify center `O` & radius `R`, `(2)` project `O` onto plane `(P)` (or reuse existing `O`/`M`), `(3)` compute `d(O, (P))`, `(4)` compare `d` with `R`, `(5)` state tangent point `H` or section circle `(H, r_c = sqrt(R² - d²))`.
8. **Symbol Lifecycle Rules:** Must bind to existing point label (`O`, `M`, ...) when geometric point coincidence holds (`pt_eq`) so no duplicate `pt_H` node appears in ProofGraph or Scene3D.
9. **Fail-Closed Refusal Conditions:** `R² <= 0 -> NON_POSITIVE_RADIUS`; `OH² > R² -> PLANE_DOES_NOT_CUT_SPHERE`; non-rational oblique input -> `EXACT_DOMAIN_EXCEEDED`.
10. **ConstructionGraph & PresentationStepGraph Mapping:** Every intermediate `Point3` (`H`) and `Segment3` (`OH`) appears 1-to-1 in `ConstructionGraph` & `PresentationStepGraph`; tangency emits witness point + normal radius; secant emits center + `Circle3` + normal radius.
11. **Scene3D Geometry & Style Contract:** `sphere3` translucent shell + highlight ring `circle3` (secant) or tangent contact marker `point3` (tangent) + dashed perpendicular segment `OH` + center label matching Vietnamese step text.
12. **L0–L4 Verification Requirements:** Replay L0 schema, L1 object existence, L2 metric equality (`OH² + r_c² == R²`), L3 non-duplication check, L4 Scene3D step-to-entity referential integrity.
13. **Vietnamese Parser / Intent Integration Scope:** Owned jointly with Session 1 after integration: patterns `"mặt phẳng (P) cắt mặt cầu (S) theo giao tuyến là đường tròn"`, `"mặt phẳng tiếp xúc mặt cầu tại"`, `"tính bán kính đường tròn giao tuyến"`.
14. **Affected `registry.py` / `TypedFactNext` / `operator_contract` / Cache Surfaces:** Adds 2–3 new operator IDs (bumps `operator_contract_hash`, invalidating `v3_s1` 69/86-feature policy checkpoints until re-featurized), updates `CONSTRUCTION_GRAPH_CONTRACT_VERSION` / `SCENE3D` adapter schema.
15. **Blocking Integration Dependencies & Verification Gates:** Requires coordinated bump of `registry.py` (locked), Session 1 parser slots, `construction/policy.py` feature/operator hash bump, and `cache_identity.lock.json` update + Full T3 live end-to-end suite.

---

## Contract M2 — Cylinder & Cone Finite-vs-Infinite Plane Sections

1. **Proposed `goal_kind` / Target Representation:** `curved_section_classify`, `curved_section_area`, `curved_section_circle_radius`; outputs `Circle3`, bounded `SectionPolygon3` (rectangle / isosceles triangle), or unclipped `Ellipse3`.
2. **Required `TypedFactNext /2` Input Facts:** `cylinder(center_base, center_top/height, radius)` or `cone(apex, center_base, radius)`, cutting plane `(P)` via axis distance, angle to axis, or 3 points (`qua đỉnh S và cắt đáy...`).
3. **Reuse Strategy Over Existing Kernel & Operators:** Reuse `CurvedSolid`, `curved.intersect_plane_curved`, `curved.intersect_plane_curved_ellipse`, `curved.phan_xu_conic`, and polyhedron section polygon builders (`intersect_edge_plane`, `sort_coplanar_polygon`).
4. **Atomic Operator Decomposition & Reused Intermediate Objects:**
   - Step 1: Compute axis vector `u`, `n.u`, and distance from axis/base center to plane `(P)`.
   - Step 2: Run finite-height domain test (`t in [0, 1]` and clipped-cap boundary checks `t0² >= dt²`, `(1-t0)² >= dt²` for cylinder; apex incidence vs `d_base_trace > R` for cone).
   - Step 3: Dispatch to perpendicular circle, axis-parallel rectangle (`cylinder`), apex triangle (`cone`), or interior ellipse; refuse clipped ellipses/hyperbolas/parabolas cleanly.
5. **Preconditions & Proof Invariants (L0–L4):** `R² > 0`, `height_sq > 0`; bounded sections satisfy `2*sqrt(R² - d²) > 0` for chord width; parallel/perpendicular circle radii equal `R` (cylinder) or `R*(1 - t)` (cone).
6. **Exact Algebraic Domain Limits (`Fraction` / `Radical`):** Cylinder parallel rectangle chord `2*sqrt(R² - d²)` and area `h * chord`, cone apex triangle area `1/2 * chord * slant_h`, circular/elliptic squared semi-axes all exact in `Fraction` / `Radical` (`π` kept symbolic for circles/ellipses).
7. **Pedagogical Step & Why-Explanation Structure:** Distinguish clearly for THPT learners between `(a)` plane perpendicular to axis -> circle, `(b)` plane parallel to axis (cylinder) -> rectangle / through apex (cone) -> isosceles triangle, `(c)` oblique plane completely inside finite lateral surface -> ellipse, explaining why distance `d < R` is required.
8. **Symbol Lifecycle Rules:** Reuse axis endpoints `(O, O')` or `(S, O)` and named chord vertices `(A, B, C, D)` from input problem rather than allocating synthetic IDs.
9. **Fail-Closed Refusal Conditions:** Tangent generatrix (`d == R` -> line segment, `REFUSED_DEGENERATE_LINE_SECTION`), apex-only (`REFUSED_DEGENERATE_POINT`), exterior (`REFUSED_OUTSIDE_FINITE_SOLID`), clipped ellipse / parabola / hyperbola (`UNSUPPORTED_CLIPPED_CONIC_SECTION` / `UNSUPPORTED_OPEN_OR_CLIPPED_CONIC`).
10. **ConstructionGraph & PresentationStepGraph Mapping:** Multi-step: draw axis `OO'` / `SO`, project axis center `O` onto plane `(P)` -> `H` to obtain `d = OH`, construct chord `AB` in base disk, complete rectangle `ABB'A'` or triangle `SAB`, shade section face.
11. **Scene3D Geometry & Style Contract:** Finite cylinder/cone mesh (`open/capped` semi-transparent), highlighted section contour (`circle3` / `ellipse3` / `polygon3`), chord `AB` + apothem `OH` right-angle marker.
12. **L0–L4 Verification Requirements:** Exact L2 checks on `area_sq`, chord length, semi-axes (`a² = semi_major_sq`, `b² = semi_minor_sq`), plus strict finite-range bounds check against base & top disks.
13. **Vietnamese Parser / Intent Integration Scope:** Requires Session 1 extraction rules for `"thiết diện qua trục"`, `"mặt phẳng song song với trục hình trụ cách trục một khoảng"`, `"mặt phẳng đi qua đỉnh hình nón cắt đáy theo dây cung"`.
14. **Affected `registry.py` / `TypedFactNext` / `operator_contract` / Cache Surfaces:** `CurvedSolid` domain extensions in `construction/curved.py` + `construction/operators.py`, `Scene3D` ellipse/cylinder/cone finite clipping renderer fields, cache version bump + `operator_contract_hash` update.
15. **Blocking Integration Dependencies & Verification Gates:** Coordinated integration of `frontend/src/components` curved-section mesh clipping (React/Three.js verification), Session 1 curved-solid TypedFact parser slots, and full `CurvedSolid` L4 replay tests.

---

## Contract M3 — Inscribed Sphere of Convex Polyhedra

1. **Proposed `goal_kind` / Target Representation:** `inscribed_sphere_radius`, `inscribed_sphere_center`; reuses `Sphere3` centered at `I` with radius `r = sqrt(r_sq)`.
2. **Required `TypedFactNext /2` Input Facts:** Closed convex polyhedron `Polyhedron` (vertices + oriented planar faces) + strict interior seed or convex orientation check, with goal asking for mặt cầu nội tiếp / bán kính mặt cầu nội tiếp.
3. **Reuse Strategy Over Existing Kernel & Operators:** Reuse `Exact Polyhedron` volume/face areas (`area_polygon`, `_signed_tet_volume`), `Plane3.through`, `kernel.project_point_onto_plane`, `measure.distance_sq_point_plane`, while keeping fast-path `r = 3V / S_total` ONLY as a post-existence cross-check (NEVER sufficient alone — e.g. a `2x4x2` cuboid has `3V/S > 0` yet NO inscribed sphere!).
4. **Atomic Operator Decomposition & Reused Intermediate Objects:**
   - Step 1: Verify all faces planar, polyhedron non-flat, and compute interior half-space signs.
   - Step 2: Check normal-norm square ratios lie in `Q^2` (`R.sqrt_rational` rational check). If all rational, assemble 3 equidistant bisector planes from 4 non-parallel faces and solve exact `3x3` rational system for center `I`.
   - Step 3: Verify `I` lies strictly inside all face half-spaces, all `distance_sq(I, face_i)` equal `r_sq`, and every foot `H_i = project(I, face_i)` lies strictly inside finite polygon `face_i`.
5. **Preconditions & Proof Invariants (L0–L4):** `rank == 3`; `len(set(dists_sq)) == 1`; `sv * interior_sign > 0` on all faces; `_point_strictly_inside_convex_face(H_i, face_i)` holds on every face; when Cartesian areas are rational, `(3V / S_total)^2 == r_sq`.
6. **Exact Algebraic Domain Limits (`Fraction` / `Radical`):** Requires all pairwise ratios of face normal Euclidean norms (`||n_i|| / ||n_0||`) to be rational so the incenter `I` lies in `Q^3`. Arbitrary tetrahedra/pyramids where face slopes have irrational normal ratios (e.g., `(1,1,1)` orthogonal corner tetrahedron) exceed `Fraction^3` and MUST fail closed with `EXACT_COORDINATE_DOMAIN_LIMITATION` unless quadratic-extension coordinates are added in a future phase.
7. **Pedagogical Step & Why-Explanation Structure:** Show `(1)` prove existence condition (symmetry/bisector planes meet at equidistant `I` strictly inside all faces, contrasting general polyhedra where no insphere exists), `(2)` construct tangential contact feet `H_i` on representative faces, `(3)` derive `r` via equidistant equations or `V = 1/3 * r * S_total`.
8. **Symbol Lifecycle Rules:** Allocate at most `I` (or reuse `O`/`I` if given) and explicit contact feet labels on faces requested by goal/explanation without duplicating face vertices.
9. **Fail-Closed Refusal Conditions:** `DEGENERATE_FLAT_POLYHEDRON`, `NON_COPLANAR_FACE`, `NO_UNIQUE_INCENTER`, `NO_INSCRIBED_SPHERE` (e.g. cuboid `2x4x2`), `TANGENCY_OUTSIDE_FINITE_FACE`, `EXACT_COORDINATE_DOMAIN_LIMITATION` (`IRRATIONAL_INCENTER_COORDINATES`).
10. **ConstructionGraph & PresentationStepGraph Mapping:** Nodes for `inscribed_sphere_existence_check`, `construct_inscribed_sphere_center_and_radius`, and tangential contact `drop_perp_point_plane` nodes linked to face planes.
11. **Scene3D Geometry & Style Contract:** Translucent internal sphere `(I, r)` inside wireframe/translucent polyhedron + highlighted tangent points `H_i` on faces + normal radii segments `IH_i`.
12. **L0–L4 Verification Requirements:** Independently recompute all `distance_sq(I, plane(face_i))` and verify equality, strict positivity `r_sq > 0`, strict interior incidence on every face, and `3V / S` consistency where rational.
13. **Vietnamese Parser / Intent Integration Scope:** Distinguish `"mặt cầu nội tiếp hình chóp/lăng trụ/tứ diện"` (inscribed in faces — Contract M3) cleanly from existing `"mặt cầu ngoại tiếp"` (circumscribed through vertices) — currently Session 1 parser/TypedFactNext needs explicit discrimination.
14. **Affected `registry.py` / `TypedFactNext` / `operator_contract` / Cache Surfaces:** New operator `construct_inscribed_sphere` + goal `inscribed_sphere_radius`, new `TypedFactNext` distinction, `operator_contract_hash` & cache bump.
15. **Blocking Integration Dependencies & Verification Gates:** Requires coordinated integration of rational/radical coordinate policy decision (`Fraction^3` fail-closed vs quadratic-field `RadicalVec3`), Session 1 prompt/parser discrimination, and full L4 suite on negative non-inscribable cuboids & irregular pyramids.
