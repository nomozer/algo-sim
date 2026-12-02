# GEOMETRY_CAPABILITY_MATRIX.md — Session 2 Baseline Audit

- **Audit Baseline Commit:** `492fb758ca2e041961bb477b2ca345353c657588` (Session 1 immutable checkpoint, `CACHE_VERSION = "161"`)
- **Worktree / Branch:** `D:\Documents\projects\algo-sim\.superpowers\worktrees\dynamic-construction-planner-model2` on `feat/geometry-capability-expansion`
- **Offline Policy:** `ALLOW_LIVE_AI = 0` (static code + test + deterministic/local verification only; zero Gemini calls)

## Classification Legend

| Status | Meaning |
|---|---|
| `FULLY_SUPPORTED` | Raw Vietnamese local parser + TypedFactNext /2 + Source Gate + Hybrid /4 + Exact Kernel + Dynamic Construction + Scene3D + verified tests |
| `DYNAMIC_CONSTRUCTION_SUPPORTED` | Verified Dynamic Construction (`L0`–`L4` + `Scene3D`) works for bridged Typed Facts, but raw Vietnamese NLU or edge variants have gaps |
| `PARTIALLY_SUPPORTED` | Works on a subset of formulations or lacks dynamic construction / some variants fail closed |
| `STATIC_SIMULATION_ONLY` | Hybrid `/4` + Exact Kernel + static Scene3D work, while Dynamic Construction (`construction/`) drops or refuses the goal |
| `COMPUTATION_ONLY` | Kernel/Registry computation exists, without Dynamic Construction steps or full visual witnesses |
| `GEMINI_DEPENDENT` | TypedFactNext /2 + Kernel handle it if extracted, while local Vietnamese parser does not cover it natively |
| `UNSUPPORTED` | Not supported across Kernel / Registry / Construction |

---

## Group 1 — Polyhedral Geometry

| Capability | Text Understanding | Verified Facts | Hybrid Solve | Exact Kernel | Dynamic Plan | Dynamic Steps | Scene3D | Verification | Classification |
|---|---|---|---|---|---|---|---|---|---|
| Regular pyramid (tri/quad/hex) | `local_geometry_parser.py` `#1b` | `TypedFactNext /2` (`regular_pyramid`) | `planner.py`, `engine.py` | `metric.py` (Gram G) | `construction/state.py` | `presentation_adapter.py` | `solid` (`mesh`) | `test_dynamic_construction_runtime.py` | `FULLY_SUPPORTED` |
| Right/general pyramid (square/rect/right-tri/rhombus/trapezoid/parallelogram base) | `local_geometry_parser.py` `#1c`, `#2a–2h` | `SolidSpec` + `polygon_shape` | `engine.py` | `exact.py`, `metric.py` | `construction/state.py` | `presentation_adapter.py` | `solid` | `test_axo_construction_v2_integrity_and_integration.py` | `FULLY_SUPPORTED` |
| Pyramid with lateral face ⊥ base (`face_perpendicular_base`) | `local_geometry_parser.py` (`mặt bên ... vuông góc với đáy`) | `PremiseSpec("face_perpendicular_base")` | `engine.py` (`altitude-construction/1`) | `metric.py` | **DROPPED** in `bridge.py:150` allowlist | Missing premise trace | Static Scene3D only | `test_verified_construction_graph_and_planner` | `STATIC_SIMULATION_ONLY` (Gap → Slice 1) |
| Trirectangular tetrahedron (`tứ diện vuông`) | `OABC đôi một vuông góc` supported (`#3a`); `"tứ diện vuông OABC"` **MISSING** | `perpendicular_lines` / `right_angle` | `engine.py` | `exact.py` | Supported once `right_angle` bridged | `presentation_adapter.py` | `solid` | `test_model1_residual_phrasings.py` | `PARTIALLY_SUPPORTED` (Gap → Slice 1) |
| Regular tetrahedron | `local_geometry_parser.py` `#1d` | `regular_pyramid` | `engine.py` | `metric.py` | `construction/state.py` | `presentation_adapter.py` | `solid` | `test_verified_construction_graph_and_planner.py` | `FULLY_SUPPORTED` |
| Cube & rectangular cuboid | `local_geometry_parser.py` `#1e`, `#1e-2` | `prism` + `right` | `engine.py` | `exact.py` | `state.py` (`cube`/`prism`) | `presentation_adapter.py` | `solid` | `test_dynamic_construction_runtime.py` | `FULLY_SUPPORTED` |
| Right & regular prism | `local_geometry_parser.py` `#1f` | `prism` + `right`/`regular` | `engine.py` | `exact.py`, `metric.py` | `state.py` | `presentation_adapter.py` | `solid` | `test_axo_construction_v2_integrity_and_integration.py` | `FULLY_SUPPORTED` |
| Oblique prism (foot at vertex / centroid / midpoint, `altitude` / `perpendicular`) | `local_geometry_parser.py` `#1f` (explicit `chiều cao`/`⊥` mostly) | `prism` + `altitude` | `engine.py` | `metric.py` (Gram G) | `state.py` (verified 6/6 Gram) | `presentation_adapter.py` | `solid` | `test_axo_construction_v2_integrity_and_integration.py` | `DYNAMIC_CONSTRUCTION_SUPPORTED` |
| Lateral edge / face angle with base | `local_geometry_parser.py` `#3e` | `line_plane_angle`, `plane_plane_angle`, `dihedral_angle` | `engine.py` | `metric.py`, `trig_construction_certificates.py` | `plane_plane_angle` **DROPPED** in `bridge.py:150` | Missing in dynamic for `plane_plane_angle` | Static Scene3D | `test_angle_premise_and_dihedral_geometry.py` | `PARTIALLY_SUPPORTED` (Gap → Slice 1) |

## Group 2 — Intersection & Cross-Section

| Capability | Text Understanding | Verified Facts | Hybrid Solve | Exact Kernel | Dynamic Plan | Dynamic Steps | Scene3D | Verification | Classification |
|---|---|---|---|---|---|---|---|---|---|
| Line-line & line-plane intersection point | `local_geometry_parser.py` | `point_def` (`intersect_line_line`, `intersect_line_plane`) | `planner.py`, `engine.py` | `kernel.py::intersect_line_*` | `op.intersect_coplanar_lines`, `op.intersect_line_plane` | `presentation_adapter.py` | `point3` | `test_verified_construction_graph_and_planner.py` | `FULLY_SUPPORTED` |
| Plane-plane intersection line (`construct_intersection_line`) | `local_geometry_parser.py` (`giao tuyến của (P) và (Q)`) | `SimulationGoalSpecV2("construct_intersection_line")` | `planner.py::intersection_line` | `kernel.py::intersect_plane_plane` | **UNSUPPORTED** (`bridge.py` + `operators.py` lack `construct_intersection_line` goal) | No dynamic steps | `line3` (static only) | `test_adapter4_plane_section_certificate.py` | `STATIC_SIMULATION_ONLY` (Gap → Slice 2) |
| Cross-section by 3 points (`contains_points`) | `local_geometry_parser.py` `#7c-0c` | `DerivedPlaneSectionSpecV2` | `planner.py`, `engine.py` | `section.py::cross_section` | `section_area` only; pure `construct_section` simulation-only **MISSING** | Only when `section_area` asked | `section` | `test_axo_construction_v2_integrity_and_integration.py` | `PARTIALLY_SUPPORTED` (Gap → Slice 2) |
| Cross-section parallel to plane | `local_geometry_parser.py` | `through_point_parallel_plane` | `planner.py`, `engine.py` | `section.py::cross_section` | `op.plane_through_point_parallel_plane` + `op.polyhedron_plane_section` (only for `section_area`) | `presentation_adapter.py` | `section` | `test_verified_construction_graph_and_planner.py` | `PARTIALLY_SUPPORTED` (Gap → Slice 2) |
| Cross-section ⊥ line / ∥ two lines | `local_geometry_parser.py` | `through_point_perpendicular_line`, `through_point_parallel_two_lines` | `planner.py`, `engine.py` | `section.py::cross_section` | `perpendicular` **UNBRIDGED** in `bridge.py`; `parallel_two_lines` operator **MISSING** | Missing | Static Scene3D | `test_construction_through_point.py` | `STATIC_SIMULATION_ONLY` (Gap → Slice 2) |
| Cross-section area (`ask_section_area`) | `local_geometry_parser.py` `#7e` | `MathGoalSpec` (`area`) | `engine.py` | `measure.py::area_section` | `section_area` in `operators.py` | `presentation_adapter.py` | `section` + `quantity` | `test_axo_construction_v2_integrity_and_integration.py` | `FULLY_SUPPORTED` (for 3-pt & parallel-plane) |

## Group 3 — Projection, Distance & Angle

| Capability | Text Understanding | Verified Facts | Hybrid Solve | Exact Kernel | Dynamic Plan | Dynamic Steps | Scene3D | Verification | Classification |
|---|---|---|---|---|---|---|---|---|---|
| Orthogonal projection point → plane / line | `local_geometry_parser.py` | `point_def` (`orthogonal_projection`, `orthogonal_projection_line`) | `planner.py`, `engine.py` | `kernel.py::project_point_onto_*` | Operators exist, **UNBRIDGED** in `bridge.py:152-187` | Steps exist for aux | `point3` + `perpendicular_witness` | `test_verified_construction_graph_and_planner.py` | `PARTIALLY_SUPPORTED` (Gap → Slice 1) |
| Orthogonal projection of line → plane | `hình chiếu của đường thẳng XY lên (ABC)` **PARTIAL/MISSING** | `DescribedPointSpec` / `ask_angle_line_plane` implicit | `engine.py` | `kernel.py::project_point_onto_plane` | `op.project_line_to_plane` **MISSING** | Missing | Missing dedicated witness | `test_angle_construction.py` | `PARTIALLY_SUPPORTED` (Gap → Slice 3) |
| Distance point–plane & point–line | `local_geometry_parser.py` `#7i` | `MathGoalSpec("measurement", distance)` | `planner.py`, `engine.py` | `measure.py::distance_sq_point_*` | `distance_point_plane`, `distance_point_line` (aux foot + perp witness!) | `presentation_adapter.py` | `point3` + `segment3` + `perpendicular_witness` | `test_dynamic_construction_runtime.py` | `FULLY_SUPPORTED` |
| Distance skew lines & common perpendicular | `local_geometry_parser.py` `#7i` | `distance` (2-pt, 2-pt) | `planner.py`, `engine.py` | `kernel.py::common_perpendicular_feet`, `measure.py::distance_sq_skew_lines` | `op.common_perpendicular_skew_lines` + `distance_skew_lines` | `presentation_adapter.py` | `segment3` + `perpendicular_witness` | `test_axo_construction_v2_integrity_and_integration.py` | `FULLY_SUPPORTED` |
| Distance line–plane | `local_geometry_parser.py` `#7i` | `distance` (2-pt, 3-pt) | `planner.py`, `engine.py` | `measure.py::distance_sq_line_plane` | `distance_line_plane` + `op.deduce_parallel_line_plane_transfer` | `presentation_adapter.py` | `point3` + `segment3` + `perpendicular_witness` | `test_axo_construction_v2_integrity_and_integration.py` | `FULLY_SUPPORTED` |
| Distance between two parallel planes | `local_geometry_parser.py:4880` (`ask_distance_planes`) | `distance` (3-pt, 3-pt) | `engine.py` | `measure.py::distance_sq_planes` | **UNSUPPORTED** (`distance_planes` goal missing in `operators.py`/`planner.py`/`bridge.py`) | Missing | Static only | `test_compositional_planner_expansion.py` | `STATIC_SIMULATION_ONLY` (Gap → Slice 3) |
| Angle line–line, line–plane, plane–plane | `local_geometry_parser.py` `#7j` | `angle` | `planner.py`, `engine.py` | `measure.py::cos_sq_*`, `sin_sq_line_plane` | `angle_lines`, `angle_line_plane`, `angle_plane_plane` + `op.construct_dihedral_linear_angle` | `presentation_adapter.py` | `angle_construction` | `test_angle_construction.py` | `FULLY_SUPPORTED` |
| Dihedral angle `[P, XY, Q]` goal & clarity | `[P, XY, Q]` premise exists (`#3e`); `[P, XY, Q]` **goal** missing in parser | `dihedral_angle` | `engine.py` (`dihedral_angle`) | `measure.py` | `angle_plane_plane` treats undirected acute angle | `presentation_adapter.py` | `angle_construction` | `test_angle_premise_and_dihedral_geometry.py` | `PARTIALLY_SUPPORTED` (Gap → Slice 3) |

## Group 4 — Auxiliary Geometry

| Capability | Text Understanding | Verified Facts | Hybrid Solve | Exact Kernel | Dynamic Plan | Dynamic Steps | Scene3D | Verification | Classification |
|---|---|---|---|---|---|---|---|---|---|
| Midpoint, segment ratio (`divide_segment`), centroid, point reflection | `local_geometry_parser.py` | `point_def`, `segment_ratio`, `point_reflection` | `planner.py`, `engine.py` | `kernel.py` | `op.midpoint_segment`, `op.divide_segment_ratio`, `op.triangle_centroid`, `op.point_reflection` | `presentation_adapter.py` | `point3` | `test_verified_construction_graph_and_planner.py` | `FULLY_SUPPORTED` |
| Point translation (`translate_point`) | `local_geometry_parser.py` | `point_def("translate_point")` | `planner.py`, `engine.py` | `kernel.py::translate` | `op.translate_point_by_vector` exists, **UNBRIDGED** in `bridge.py` | `presentation_adapter.py` | `point3` | `test_verified_construction_graph_and_planner.py` | `PARTIALLY_SUPPORTED` (Gap → Slice 1) |
| Triangle circumcenter & orthocenter | `registry.py` `_MO_TA` supports unnamed descriptors; standalone `"Gọi H là trực tâm..."` / `"Gọi O là tâm đường tròn ngoại tiếp..."` **MISSING** in parser | `orthocenter` / `circumcenter` | `engine.py:6483-6484` | `kernel.py` / `predicates.py` | `op.triangle_circumcenter` & `op.triangle_orthocenter` **MISSING** | Missing | Missing | `test_compositional_planner_expansion.py` | `STATIC_SIMULATION_ONLY` (Gap → Slice 1) |
| Parallel line / plane, perpendicular plane, common perp, altitude foot | `local_geometry_parser.py` | `parallel`, `perpendicular`, `altitude` | `planner.py`, `engine.py` | `kernel.py` | `op.line_parallel_through_point`, `op.plane_through_point_parallel_plane`, `op.plane_through_point_perp_line`, `op.project_point_to_*` | `presentation_adapter.py` | `line3`, `plane3`, `segment3` | `test_axo_construction_v2_integrity_and_integration.py` | `FULLY_SUPPORTED` |
| Line perpendicular to plane through point (`op.line_perp_plane_through_point`) | Implicit in `altitude` / `perpendicular_line_plane` | `perpendicular` | `engine.py` | `metric.py::normal_vector` ($G^{-1}n$) | **MISSING** in `operators.py` (needed for circumsphere axis!) | Missing | `line3` | N/A | `PARTIALLY_SUPPORTED` (Gap → Slice 4) |

## Group 5 — Sphere Relations

| Capability | Text Understanding | Verified Facts | Hybrid Solve | Exact Kernel | Dynamic Plan | Dynamic Steps | Scene3D | Verification | Classification |
|---|---|---|---|---|---|---|---|---|---|
| Circumscribed sphere of polyhedra (radius, surface area, volume, center) | `#1h` only matches `"Gọi (S) là mặt cầu ngoại tiếp..."`; direct `"Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC"` emits `solid_id="sph"` without `SolidSpec`! `tứ diện` missing in `#1h`! | `SolidSpec(solid_type="sphere", circumscribes=...)` + `ask_radius`/`ask_surface_area`/`ask_curved_volume` | `engine.py:4320-4355` (`_dung_mat_cau_da_dien`) | `curved.py::circumscribed_sphere` (3 perp-bisector planes intersection + equal-distance check) | **UNSUPPORTED** (`operators.py`, `state.py`, `bridge.py`, `planner.py` reject spheres/curved solids) | Missing | Static `curved_solid` (`sphere`) in `adapter4_route.py` | `test_center_radius_ball.py` (Hybrid static only) | `STATIC_SIMULATION_ONLY` (Gap → Slice 4) |
| Inscribed sphere of polyhedra | `#1h` partial (`Gọi I là tâm...`) | `SolidSpec(inscribed_in=...)` | `engine.py:4356-4510` | `curved.py` | **UNSUPPORTED** in dynamic construction | Missing | Static `curved_solid` | `test_center_radius_ball.py` | `STATIC_SIMULATION_ONLY` (Deferred after Slice 4) |
| Sphere–plane intersection (`circle3`) & tangent plane | Partial in parser (`#1h` tangent plane) | `DerivedPlaneSectionSpec`, `tangent_to` | `engine.py` | `curved.py::intersect_plane_curved` | **UNSUPPORTED** in dynamic construction | Missing | `circle3` (static) | `test_curved_section.py` | `STATIC_SIMULATION_ONLY` |

## Group 6 — Curved Solids (Cone, Cylinder, Standalone Sphere)

| Capability | Text Understanding | Verified Facts | Hybrid Solve | Exact Kernel | Dynamic Plan | Dynamic Steps | Scene3D | Verification | Classification |
|---|---|---|---|---|---|---|---|---|---|
| Standalone sphere, cylinder, cone (volume, lateral/surface area, radius) | `local_geometry_parser.py` `#1g` | `SolidSpec(cylinder/cone/sphere)` | `engine.py` (`_dung_cong_*`) | `curved.py::KHOI_CONG` | `UNSUPPORTED` in dynamic construction | Static steps | `curved_solid` | `test_curved_foundation.py` | `STATIC_SIMULATION_ONLY` |
| Circular & elliptic sections of cylinder / cone | Partial in parser | `curved_section` | `engine.py` | `curved.py::intersect_plane_curved_ellipse` | `UNSUPPORTED` in dynamic construction | Static steps | `circle3`, `ellipse3` | `test_oblique_cylinder_ellipse.py`, `test_oblique_cone_section.py` | `STATIC_SIMULATION_ONLY` |
| Composite axial solid + inscribed/circumscribed sphere | `local_geometry_parser.py` `#1h` | `curved_solid` + `circumscribes`/`inscribed_in` | `engine.py:7075` (`_dung_cong_ghep`) | `curved.py` | `UNSUPPORTED` in dynamic construction | Static steps | `curved_solid` | `test_curved_foundation.py` | `STATIC_SIMULATION_ONLY` |
