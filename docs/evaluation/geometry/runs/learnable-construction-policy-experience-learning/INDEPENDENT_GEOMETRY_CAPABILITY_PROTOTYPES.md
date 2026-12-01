# Independent Geometry Capability Prototypes (Phase N)

**Status:** `RESEARCH_PROTOTYPE_ONLY` (Isolated outside repository under `D:\tmp\axo-session2-model2-experience-learning\prototypes\`)  
**Scope Guard:** Strictly separated from frozen Model 2 research subject `b1ccecd70110267b97b54c3dd386a2977572286b`. Does NOT modify production `OPERATOR_SPECS`, `SUPPORTED_GOAL_KINDS`, `FEATURE_DIM=86`, shared Registry `/33`, or Local Parser. NOT claimed production-ready.

---

## Summary of 3 Verified Isolated Prototypes

All 3 prototypes execute in exact rational/radical arithmetic (`Fraction`, `Radical`, `Exact Kernel` `metric.py`/`measure.py`/`curved.py`) and were verified via `D:\tmp\axo-session2-model2-experience-learning\prototypes\prototypes_results.json`:

| Prototype | Script (`LAB_DIR\prototypes\`) | Exact Mathematical Oracle & Kernel Reuse | Verified Cases (Positive / Negative / Degenerate) | Production Integration Dependencies |
|---|---|---|---|---|
| **1. Inscribed Sphere of Polyhedra** | `inscribed_sphere_polyhedron.py` | Normal-system equidistant incenter solve `r² = d²(I, face_i)` verified against every face (`MS.distance_sq_point_plane`) + independent volume/area oracle `r = 3V / S_total` | `5/5`: `cube_side_2` (`r=1`), `regular_tetrahedron_side_2` (`r²=1/6`), `pythagorean_quad_tetrahedron_3_2_1` (`r=1/3`), negative asymmetric `negative_cuboid_2x4x2` (`NO_INSCRIBED_SPHERE`), degenerate `degenerate_flat_tetrahedron` (`DEGENERATE_FLAT_POLYHEDRON`) | Requires Registry `/33` `inscribed_sphere` function + Parser goal wording + new `op.construct_inscribed_sphere` (post-integration; irrational `√can` face ratios need `Q(√d)` vector coordinates for general pyramids) |
| **2. Sphere-Plane Intersection & Tangency** | `sphere_plane_intersection_and_tangency.py` | Classifies `d² < R²` (secant circle `r_c² = R² - d²`), `d² == R²` (unique tangent witness `H = project_point_onto_plane(O, pl)`), `d² > R²` (disjoint), reusing `curved.py::intersect_plane_curved` & `ERR_TIEP_XUC` | `6/6`: `great_circle_R5` (`r_c=5`), `tilted_secant_3_4_5` (`r_c=4`), `tangent_plane_exact_witness` (`(2,1,2)`, `ERR_TIEP_XUC` confirmed), `disjoint_plane_negative` (`REFUSED_DISJOINT`), `degenerate_zero_radius`, `oblique_metric_secant` (`r_c²=8`) | `curved.py` ALREADY computes secant `Circle3`; Registry/Operator layer lacks `op.sphere_plane_intersection` & `op.sphere_tangent_witness` and Dynamic/Scene3D `circle3` emission |
| **3. Curved Cone & Cylinder Sections** | `curved_cone_cylinder_sections.py` | Reuses `curved.py` (`Circle3`, `Ellipse3`, `phan_xu_conic`) for perpendicular/oblique sections, plus adds missing parallel-to-axis rectangle sections (`chord²=4(R²-d²)`, `Area=chord·h`) on cylinders and apex-chord isosceles triangles on cones | `6/6`: `cyl_parallel_axis_rect` (`Area=48`), `cyl_perp_axis_circle` (`25π`), `cyl_disjoint_parallel_axis` (`REFUSED_DISJOINT`), `cone_through_apex_chord_triangle` (`Area=20`), `cone_parallel_base_circle` (`r²=25/4`), `cone_tangent_generatrix` (`REFUSED_DEGENERATE_LINE_SECTION`) | `curved.py` already covers `Circle3` & `Ellipse3` natively; missing in shared Registry & Dynamic Planner are axial/parallel-to-axis quad/triangle chord section operators and curved Scene3D mesh adapters |

---

## Dynamic Step Sketch & Scene3D Feasibility

- **Dynamic Step Sketch:**
  - *Inscribed Sphere:* (1) Verify non-degenerate polyhedron & positive face normals -> (2) Intersect equidistant interior angle-bisector planes / verify `d(I, F_i) = const` -> (3) Derive radius `r = √(d²)` and construct inscribed sphere object.
  - *Sphere-Plane:* (1) Project center `O -> H` onto plane `(P)` -> (2) Compare `OH²` vs `R²` -> (3a) if `<`, emit secant `Circle3(H, n, R²-d²)`; (3b) if `=`, emit tangency witness `H`; (3c) if `>`, refuse disjoint.
  - *Cylinder/Cone Chord Sections:* (1) Classify plane-axis angle (`⊥` vs `∥` vs through apex vs conic) -> (2) Drop axis-to-plane foot `H` and compute chord half-width `√(R² - d²)` -> (3) Form rectangle (cylinder) or isosceles triangle through apex (cone).
- **Coordinated Integration Recommendation:** Prototype 2 (`Circle3` & tangency) and Prototype 3 (parallel-to-axis/apex curved chord sections) can directly leverage existing `geometry/curved.py` once shared Registry `/33`, Local Parser curved wording, and coordinated `OPERATOR_SPECS` expansion are unlocked after Session 1 + Session 2 merge. Prototype 1 requires choosing between rational-normal polyhedra in `ℚ³` or quadratic-extension `Q(√d)` coordinates for arbitrary pyramids.
