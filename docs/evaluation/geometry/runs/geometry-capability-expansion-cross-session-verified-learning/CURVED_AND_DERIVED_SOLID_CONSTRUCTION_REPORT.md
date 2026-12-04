# Curved, Derived-Solid & Hosted Geometry Construction Report (Cycle 1)

- **Run ID:** `geometry-capability-expansion-cross-session-verified-learning`
- **Generated At (UTC):** `2026-12-04T13:47:35.949276+00:00`
- **V2 Contract Preserved:** `len(OPERATOR_SPECS)=33`, `len(SUPPORTED_GOAL_KINDS)=30`, `operator_contract_hash_v2=be5d09cbf387319c`
- **Research V3 Additions:** `RESEARCH_V3_OPERATOR_SPECS=2` (`op.circumscribed_sphere_cone`, `op.derive_cone_subsolid_from_section`), `RESEARCH_V3_GOAL_KINDS=10`

## 1. Before / After Cycle 1 D4 Metrics

| Suite | Metric | Cycle 0 Baseline | Cycle 1 Closure | Notes |
|---|---|---:|---:|---|
| 62-Probe Matrix | Kernel SERVED | 45 / 62 | 45 / 62 | Preserved read-only SS1 kernel boundary (`CONT_SA_DAY_PARENS_SOURCE_GATE` remains SS1-only C5 delta) |
| 62-Probe Matrix | DC `ATTACHED` (`optimized-deep-prereq`) | 28 / 45 | 45 / 45 | Closed all 17 constructible gaps |
| 62-Probe Matrix | Student-Facing 0-Leakage (`valid=True`) | — | 45 / 45 | Zero final-answer leakage in `learner_text` and `scene3d.objects[*].role` |
| 27-Case Cross-Compat | Kernel SERVED | 27 / 27 | 27 / 27 | 100% SS1–SS2 exact answer agreement |
| 27-Case Cross-Compat | DC `ATTACHED` (`optimized-deep-prereq`) | 11 / 27 | 27 / 27 | Zero `dc_absent_ids` remaining (0 absent) |

## 2. D3 Applicability & Per-Probe Closure (Curved, Derived & Hosted Cone)

| Probe ID | D3 Applicability | Goal Kind(s) | DC Status | Aux Steps | Plans | Answer Equiv | Zero Answer Leak |
|---|---|---|---|---:|---:|---|---|
| `ENT_CYLINDER_NAMED` | `scalar_formula_problem` | `curved_solid_volume` | `ATTACHED` | 0 | 1 | `True` | `True` |
| `ENT_CONE_NAMED` | `scalar_formula_problem` | `curved_solid_lateral_area` | `ATTACHED` | 0 | 1 | `True` | `True` |
| `ENT_SPHERE_NAMED` | `scalar_formula_problem` | `curved_solid_surface_area,curved_solid_volume` | `ATTACHED` | 0 | 1 | `True` | `True` |
| `SEC_CURVED_AXIAL` | `geometric_construction_problem` | `curved_section_area` | `ATTACHED` | 0 | 1 | `True` | `True` |
| `SEC_CONE_RATIO_SUBSOLID` | `derived_object_construction_problem` | `curved_volume_ratio` | `ATTACHED` | 0 | 1 | `True` | `True` |
| `SEC_SPHERE_AT_DIST` | `geometric_construction_problem` | `sphere_plane_section_area` | `ATTACHED` | 0 | 1 | `True` | `True` |
| `SEC_SPHERE_THROUGH_CENTER` | `geometric_construction_problem` | `sphere_plane_section_area` | `ATTACHED` | 0 | 1 | `True` | `True` |
| `GOAL_RESIDUAL_VOLUME` | `derived_object_construction_problem` | `curved_residual_volume` | `ATTACHED` | 0 | 1 | `True` | `True` |
| `SEC_CURVED_PARALLEL_DIST` | `derived_object_construction_problem` | `curved_section_area` | `ATTACHED` | 0 | 1 | `True` | `True` |
| `P4_C2_AXIS_POINT_SECTION` | `derived_object_construction_problem` | `curved_section_area` | `ATTACHED` | 0 | 1 | `True` | `True` |
| `P4_C2_AXIS_RATIO_FRUSTUM` | `derived_object_construction_problem` | `curved_residual_volume` | `ATTACHED` | 0 | 1 | `True` | `True` |
| `P4_C3_CONE_RIM_HEIGHT_RADIUS_SEG` | `scalar_formula_problem` | `curved_solid_surface_area` | `ATTACHED` | 0 | 1 | `True` | `True` |
| `P4_C3_CYLINDER_RIM_HEIGHT_RADIUS_SEG` | `scalar_formula_problem` | `curved_solid_volume` | `ATTACHED` | 0 | 1 | `True` | `True` |
| `P4_C4_CONE_CIRCUM_EXPLICIT_CENTER` | `geometric_construction_problem` | `curved_circumscribed_sphere_radius` | `ATTACHED` | 0 | 1 | `True` | `True` |

## 3. Product Mission & D3 Fidelity Guarantees

- **Scalar-formula curved solids (`aux=0`):** Named standalone cylinders/cones/spheres (`ENT_CYLINDER_NAMED`, `ENT_CONE_NAMED`, `ENT_SPHERE_NAMED`, `P4_C3_*`) do **not** invent synthetic auxiliary points/planes; they place exact coordinates in the Euclidean frame and verify exact kernel witnesses directly (`aux_count == 0`).
- **Multi-step curved sections & derived subsolids:** Axis-point parallel cuts (`P4_C2_AXIS_POINT_SECTION`, `SEC_CURVED_PARALLEL_DIST`) execute genuine multi-step constructions (`op.divide_segment_ratio` along axis -> `op.plane_through_point_parallel_plane` -> `op.curved_solid_plane_section` -> `op.derive_cone_subsolid_from_section`).
- **Cone circumsphere center regimes:** `op.circumscribed_sphere_cone` computes exact `t = (h^2 - r^2) / (2h^2)` along the cone axis without assuming the sphere center lies strictly inside the cone.
- **Zero answer leakage:** Removed the `: {ans_txt}` leak from `state.py` `GOAL` hints and enforced token-aware scanning in `validate_student_facing_no_answer_leakage`.
