# Advanced Geometry Prototype Report (Phase L — Isolated Lab)

- **Generated at:** `2026-11-30T19:23:45.683565+00:00`
- **Research subject commit:** `092e05d007d6cf8d7724ec8297524be6956b3fa0`
- **Isolation guarantee:** 100% isolated under `D:\tmp\axo-session2-planner-robustness-adaptive-policy\prototypes`; zero modifications to `WT2/backend/app/simulation/construction/{operators,registry,state,planner}.py`, `registry.py`, schemas, or cache identity locks (`PRODUCTION_INTEGRATION = DEFERRED_UNTIL_COORDINATED_INTEGRATION`).

---

## 1. Prototype Summary Matrix

| Prototype | File | Cases Verified | Status | Existing Kernel Primitives Reused | Key Mathematical Hardening Proven |
|---|---|---|---|---|---|
| L1: Sphere–Plane Intersection & Tangency | `prototypes/sphere_plane_intersection_and_tangency.py` | `10` / `10` | `PROTOTYPE_VERIFIED` | `geometry.curved.{CurvedSolid, intersect_plane_curved, ERR_TIEP_XUC}`, `geometry.kernel.project_point_onto_plane`, `geometry.measure.distance_sq_point_plane`, `geometry.metric.using` | Non-duplicate reuse when foot matches center `O` (`O_center`) or existing point `M`; exact Gram metric perpendicularity check; tangency discrimination (`OH^2 == R^2`) vs `CV.ERR_TIEP_XUC`; radical secant circle radius `sqrt(R^2 - d^2)`; negative `R^2 <= 0` & disjoint refusal. |
| L2: Curved Cone/Cylinder Sections | `prototypes/curved_cone_cylinder_sections.py` | `11` / `11` | `PROTOTYPE_VERIFIED` | `geometry.curved.{CurvedSolid, intersect_plane_curved, intersect_plane_curved_ellipse, phan_xu_conic}`, `geometry.measure.distance_sq_point_plane` | Explicit finite-domain clipping vs infinite-surface boundary: rejects truncated/clipped oblique ellipses hitting cylinder/cone base caps (`UNSUPPORTED_CLIPPED_CONIC_SECTION`, `UNSUPPORTED_OPEN_OR_CLIPPED_CONIC`), refuses exterior slices outside `[0, 1]`, proves bounded rectangle (`parallel to cylinder axis`) & isosceles apex triangle sections, rejects hyperbolas/parabolas fail-closed. |
| L3: Inscribed Sphere of Polyhedron | `prototypes/inscribed_sphere_polyhedron.py` | `8` / `8` | `PROTOTYPE_VERIFIED` | `geometry.exact.Plane3`, `geometry.kernel.project_point_onto_plane`, `geometry.measure.{area_polygon, distance_sq_point_plane}` | Multi-face half-space orientation check (`interior_point` strictly inside), equal distance solve over 3 linearly independent equidisant bisector equations (`rank == 3`), strict interior face tangency check (`_point_strictly_inside_convex_face`), exact cross-check against `r = 3V / S_total` on cube/tetrahedra/square pyramid, fail-closed refusal on non-circumscribable `2x4x2` cuboid (`NO_INSCRIBED_SPHERE`) and flat tetrahedron (`DEGENERATE_FLAT_POLYHEDRON`), and explicit `EXACT_COORDINATE_DOMAIN_LIMITATION` when normal norm ratios fall outside `Q` (e.g. `(1,1,1)` orthogonal tetrahedron). |

---

## 2. Detailed Case Evidence

### L1 — Sphere–Plane Intersection & Tangency (`10` cases)

| Case ID | Relation | Status | Exact Result | Reused Existing Point |
|---|---|---|---|---|
| `great_circle_through_O_no_dup` | `SECANT_CIRCLE` | `PROVED_SECANT_CIRCLE` | `5` | `True` (`O_center`) |
| `tilted_secant_3_4_5` | `SECANT_CIRCLE` | `PROVED_SECANT_CIRCLE` | `4` | `False` (`H`) |
| `secant_radical_radius_sqrt7` | `SECANT_CIRCLE` | `PROVED_SECANT_CIRCLE` | `√7` | `False` (`H`) |
| `secant_reuses_existing_foot_M` | `SECANT_CIRCLE` | `PROVED_SECANT_CIRCLE` | `√11` | `True` (`M`) |
| `tangent_point_axis_R5` | `TANGENT` | `PROVED_TANGENT_POINT` | `Vec3(x=Fraction(0, 1), y=Fraction(0, 1), z=Fraction(5, 1))` | `False` (`H`) |
| `tangent_point_tilted_2_3_6` | `TANGENT` | `PROVED_TANGENT_POINT` | `Vec3(x=Fraction(6, 7), y=Fraction(9, 7), z=Fraction(18, 7))` | `False` (`H`) |
| `disjoint_exterior_plane` | `DISJOINT` | `REFUSED_DISJOINT` | `-` | `False` (`-`) |
| `degenerate_zero_radius` | `-` | `REFUSED` | `-` | `False` (`-`) |
| `degenerate_neg_radius` | `-` | `REFUSED` | `-` | `False` (`-`) |
| `oblique_gram_metric_secant` | `SECANT_CIRCLE` | `PROVED_SECANT_CIRCLE` | `√174/9` | `False` (`H`) |

### L2 — Cylinder & Cone Finite-vs-Infinite Sections (`11` cases)

| Case ID | Solid & Domain | Section Classification | Status | Exact Measure | `curved.py` Native Closure |
|---|---|---|---|---|---|
| `cyl_perp_inside_h` | `cylinder` (finite=True) | `CIRCLE_PERP_AXIS` | `PROVED_CIRCLE_SECTION` | `25π` | `True` |
| `cyl_perp_outside_finite_refused` | `cylinder` (finite=True) | `OUTSIDE_HEIGHT_RANGE` | `REFUSED_OUTSIDE_FINITE_SOLID` | `-` | `-` |
| `cyl_parallel_rect_clipped` | `cylinder` (finite=True) | `RECTANGLE_PARALLEL_TO_AXIS` | `PROVED_RECTANGLE_SECTION` | `80` | `False` |
| `cyl_oblique_fully_interior_ellipse` | `cylinder` (finite=True) | `ELLIPSE_OBLIQUE_INTERIOR` | `PROVED_ELLIPSE_SECTION` | `625/16` | `True` |
| `cyl_oblique_clipped_by_base_refused` | `cylinder` (finite=True) | `CLIPPED_OBLIQUE_ELLIPSE` | `UNSUPPORTED_CLIPPED_CONIC_SECTION` | `-` | `-` |
| `cyl_tangent_generatrix` | `cylinder` (finite=True) | `TANGENT_GENERATRIX` | `REFUSED_DEGENERATE_LINE_SECTION` | `-` | `-` |
| `cone_through_apex_triangle` | `cone` (finite=True) | `ISOSCELES_TRIANGLE_THROUGH_APEX` | `PROVED_TRIANGLE_SECTION` | `12√17` | `False` |
| `cone_parallel_base_circle` | `cone` (finite=True) | `CIRCLE_PARALLEL_BASE` | `PROVED_CIRCLE_SECTION` | `25/4π` | `True` |
| `cone_oblique_interior_ellipse` | `cone` (finite=True) | `CONIC_ELLIPSE_INTERIOR` | `PROVED_INTERIOR_ELLIPSE_CLASSIFIED` | `-` | `-` |
| `cone_oblique_clipped_ellipse_base_hit` | `cone` (finite=True) | `CLIPPED_ELLIPSE_HITS_BASE` | `UNSUPPORTED_OPEN_OR_CLIPPED_CONIC` | `-` | `-` |
| `cone_hyperbola_unsupported` | `cone` (finite=True) | `CONIC_HYPERBOLA` | `UNSUPPORTED_OPEN_OR_CLIPPED_CONIC` | `-` | `-` |

### L3 — Inscribed Sphere of Polyhedra (`8` cases)

| Case ID | Status | Exact Radius / Refusal Code | Interior To All Faces | Contact Inside Finite Faces | `3V / S` Cross-Check `r²` |
|---|---|---|---|---|---|
| `cube_2x2x2` | `PROVED_INSCRIBED_SPHERE` | `1` | `True` | `True` | `1` |
| `cube_6x6x6` | `PROVED_INSCRIBED_SPHERE` | `3` | `True` | `True` | `9` |
| `regular_tetrahedron_r_sqrt3_over_3` | `PROVED_INSCRIBED_SPHERE` | `√3/3` | `True` | `True` | `None` |
| `pythagorean_quad_tet_1_1_2` | `PROVED_INSCRIBED_SPHERE` | `1/4` | `True` | `True` | `1/16` |
| `rational_incenter_square_pyramid_r3` | `PROVED_INSCRIBED_SPHERE` | `3` | `True` | `True` | `9` |
| `negative_cuboid_2x4x2` | `REFUSED` | `NO_INSCRIBED_SPHERE` | `-` | `-` | `-` |
| `degenerate_flat_tetrahedron` | `REFUSED` | `DEGENERATE_FLAT_POLYHEDRON` | `-` | `-` | `-` |
| `irrational_incenter_limitation` | `EXACT_COORDINATE_DOMAIN_LIMITATION` | `IRRATIONAL_INCENTER_COORDINATES` | `-` | `-` | `-` |

---

## 3. Architectural Conclusion for Phase M

1. **Exact Kernel Readiness:** `backend/app/simulation/geometry/curved.py` already handles sphere–plane secant circles (`intersect_plane_curved`), oblique infinite-cylinder ellipses (`intersect_plane_curved_ellipse`), and cone conic classification (`phan_xu_conic`) over Cartesian `Fraction` metrics, while `kernel.py` + `measure.py` + `metric.py` handle arbitrary Gram metrics accurately.
2. **Primary Gaps Before Product Promotion:**
   - **L1:** Needs dynamic operator wrapping over `drop_perp_point_plane` + `construct_circle3` with point-coalescence check (`O == foot` or `P_existing == foot`), NOT an isolated monolithic rule.
   - **L2:** Needs finite-height domain checks before calling `curved.py` infinite-surface helpers, plus closed rectangular/triangular section polygon emission into `SectionPolygon3` / `Scene3D`.
   - **L3:** Any polyhedron with irrational bisector normal ratios (including regular-looking asymmetric tetrahedra whose face normal norms are incommensurable radicals) cannot be represented in `Vec3(Fraction, Fraction, Fraction)` without field-extension coordinates; production must either construct coordinate frames adapted to rational incenter charts or fail closed with `EXACT_DOMAIN_EXCEEDED`.
