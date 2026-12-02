# GEOMETRY CAPABILITY AND OPERATOR CONTRACT — Session 2

**Run:** `learnable-construction-policy-geometry-intelligence`  
**Branch / Head:** `feat/geometry-model2-development` (commit `e3065835bbafb323394946bac88e942c65bd39b0`)  
**Scope:** Session 2 Owned Modules (`backend/app/simulation/construction/**`), preserving `registry.py` (`geometry-functions/33`, `64` entries) and `local_geometry_parser.py` immutable.

---

## 1. Contract Summary

| Metric | C166 Baseline | Current HEAD (`e3065835b`) |
|---|---:|---:|
| Active Construction Operators (`OPERATOR_SPECS`) | `29` | **`33`** (`+4`: H1×2, H2×1, H3×1) |
| Supported Goal Kinds (`SUPPORTED_GOAL_KINDS`, total) | `20` | **`30`** (`29` implemented + `unsupported_goal`) |
| Implemented Goal Kinds (excl. `unsupported_goal`) | `19` | **`29`** (`+10` H1/H2/H3 goals) |
| Witness Types (`objects.py`) | `point3, segment3, line3, plane3, solid, section, sphere3, vector3` | `+ circle3 (Circle3Witness), curved_solid3 (CurvedSolidWitness), curved_section3 (CurvedSectionWitness)` |
| `verify_operator_contract_compliance()` | `compliant = True` (`29`) | **`compliant = True` (`33`)** |
| V1 Policy Domain Pin (`V1_OPERATOR_IDS` / `FEATURE_DIM` / hash) | `29` ops / `86` dims / `a6dd514b48a50638` | **Unchanged (`29` / `86` / `a6dd514b48a50638`)** |
| V2 Policy Representation (`POLICY_FEATURE_SCHEMA_V2`) | N/A | `construction-policy-features/2` (`133` raw dims / `130` compact) |

---

## 2. Four New Cycle 3 Operators & Mathematical Semantics

### H1 — Sphere–Plane Intersection & Tangency
1. **`op.sphere_plane_intersection`** (`category="section"`, inputs: `sphere3, plane3`, outputs: `point3, circle3`)
   - **Metric Authority:** Exact Gram metric `m` (`MS.distance_sq_point_plane(sph.center, pl)`, `K.project_point_onto_plane`).
   - **Exact Verifier:** Computes $d^2$, enforces $d^2 < R^2$, sets $r_{\text{circle}}^2 = R^2 - d^2 \in \mathbb{Q}_{>0}$.
   - **Fail-Closed Refusals:** `DEGENERATE_DISJOINT_NO_INTERSECTION` ($d^2 > R^2$), `DEGENERATE_TANGENCY_NOT_CIRCLE` ($d^2 = R^2$).
   - **Goals Supported:** `sphere_plane_section_radius`, `sphere_plane_section_area`, `sphere_plane_section_circumference`, `construct_sphere_plane_circle`.
   - **Registry Classification:** `KERNEL_PRIMITIVE_MISSING_CONTRACT` / `DEFER_PROPOSE_REGISTRY_ADDITION`.
2. **`op.sphere_plane_tangency`** (`category="sphere"`, inputs: `sphere3, plane3`, outputs: `point3`)
   - **Exact Verifier:** Verifies exact tangency $d^2 = R^2$ under Gram metric and projects exact foot `T` on plane.
   - **Fail-Closed Refusals:** `DEGENERATE_NOT_TANGENT` ($d^2 \ne R^2$).
   - **Goals Supported:** `sphere_plane_tangent_point`.
   - **Registry Classification:** `KERNEL_PRIMITIVE_MISSING_CONTRACT` / `DEFER_PROPOSE_REGISTRY_ADDITION`.

### H2 — Finite Cone & Cylinder Plane Sections
3. **`op.curved_solid_plane_section`** (`category="section"`, inputs: `curved_solid3, plane3`, outputs: `curved_section3`)
   - **Metric Authority:** Orthonormal Euclidean metric guard (`_is_euclidean_metric_or_none(m)` -> `EXACT_DOMAIN_EXCEEDED` otherwise) + `geometry.curved`.
   - **Supported Closed-Form Exact Regimes:**
     - Cylinder parallel rectangle (`RECTANGLE_PARALLEL_TO_AXIS`): $\text{area}^2 = 4 H^2 (R^2 - d^2)$.
     - Cone apex isosceles triangle (`ISOSCELES_TRIANGLE_THROUGH_APEX`): $\text{area}^2 = (R^2 - d_{\text{chord}}^2)(H^2 + d_{\text{chord}}^2)$.
     - Cone/Cylinder perpendicular circular section (`CIRCLE_PERP_AXIS`): `CV.intersect_plane_curved`.
     - Cylinder strictly interior oblique ellipse (`ELLIPSE_OBLIQUE_INTERIOR`): `CV.intersect_plane_curved_ellipse`, $\text{area}^2 = a^2 b^2$ with $\pi$ factor.
   - **Scene3D Closure (`e3065835b`):** Emits canonical `circle3` (`render="circle"`), `ellipse3` (`render="ellipse"`), or closed `section` (`render="polygon"`, `closed=True`) when rectangle/triangle vertices are rational in $\mathbb{Q}^3$ (otherwise `render="non_visual"` without float approximation).
   - **Fail-Closed Refusals:** `UNSUPPORTED_CLIPPED_OR_OPEN_CONIC` (clipped ellipse, parabola, hyperbola), `DEGENERATE_TANGENT_GENERATRIX`, `DEGENERATE_DISJOINT_NO_INTERSECTION`, `DEGENERATE_POINT_SECTION`.
   - **Goals Supported:** `curved_section_area`, `construct_curved_section`.

### H3 — Inscribed Sphere of Convex Polyhedron
4. **`op.inscribed_sphere_polyhedron`** (`category="sphere"`, inputs: `solid`, outputs: `point3, sphere3`)
   - **Exact Verifier:**
     - Checks $\ge 4$ vertices & $\ge 4$ coplanar convex faces, strictly interior centroid.
     - Computes exact Gram dual normal squared ratios $q_i = \|n_i^*\|_G^2 / \|n_0^*\|_G^2$; requires $\sqrt{q_i} \in \mathbb{Q}$ so incenter lies strictly in $\mathbb{Q}^3$ (otherwise fails closed with **`EXACT_DOMAIN_EXCEEDED`**!).
     - Solves linear bisector 3×3 `Fraction` system, verifies strict interior half-space signs, verifies strict finite interior contact (`_point_strictly_inside_convex_face`), and verifies equal positive `MS.distance_sq_point_plane` across all faces.
   - **Fail-Closed Refusals:** `NO_INSCRIBED_SPHERE` (e.g., `2x3x6` cuboid), `EXACT_DOMAIN_EXCEEDED` (irrational incenter), `DEGENERATE_SOLID`.
   - **Goals Supported:** `inscribed_sphere_radius`, `inscribed_sphere_surface_area`, `inscribed_sphere_volume`.
   - **End-to-End Vietnamese Slice:** `lfa_nf_10` (*hình chóp tứ giác đều cạnh đáy 6a, chiều cao 4a*) solves end-to-end via `local_geometry_parser` -> `bridge` -> `DynamicConstructionPlanner` -> `L4` Scene3D -> **`3a/2`**.

---

## 3. Cycle 1 & LFA-12 Slice Disposition

- **`ln_057..ln_064` (8 orthogonal projection cases):** **CLOSED (`8/8` `GOAL_VERIFIED`)** via `bridge.py` + `state.build_initial_frame` preserving premise-defined coordinates (`point_def`, `midpoint`, `intersect`, `centroid`) for dynamic construction.
- **`Prospective_75` (`P75_23`, `P75_34`, `P75_47`):** **CLOSED (`75/75`)**.
- **`lfa_nf_10`:** **CLOSED (`3a/2`)** inside `Bridged_D144_DC_and_LFA12` (`82/88`).
- **`lfa_nf_04..lfa_nf_09` (6 curved scalar cone/cylinder/sphere formula cases):** Remain **`MISSING_PRECONDITION` (`6/88`)** inside `Bridged_D144_DC_and_LFA12` because `verified-typed-facts-bridge/1` and `DynamicConstructionPlanner` do not bypass Hybrid Exact Kernel for standalone curved scalar formulas without plane-section or polyhedral witnesses. Zero regression and zero wrong-served (`0/88`).

---

## 4. V1 Policy Domain Compatibility Safeguard (`policy.py`)

Added `check_v1_domain_compatible(operator_id, goal_kind)` on `PolicyGuide` when loaded with a `construction-policy-features/1` (`v5`) artifact: candidates involving Cycle 3 operators/goals safely return neutral score `0.0` recorded under `guide.skip_reasons["out_of_v1_action_domain"]` without crashing or altering V5's 86-dim contract (`a6dd514b48a50638`). Verified by `test_cycle3_contract_compliance_and_v5_policy_domain_pin`.
