# Dynamic Step Quality & Scene3D Verification Report

**Run:** `geometry-construction-soundness-maturation`  
**Receipts:** [`SCENE3D_VERIFICATION_RECEIPTS.json`](SCENE3D_VERIFICATION_RECEIPTS.json)

## 1. Learner-Facing Naming & Text Hygiene Fixes

1. **`day_ABC` `(ABCH)` Fix (`graph.py::learner_display_names`):** Previously, when an auxiliary foot `H` lay in the base plane alongside `A, B, C`, plane naming included all 4 coplanar points (`(ABCH)`). Plane naming now prioritizes `given_on = [p for p in on if objs[p].origin == "GIVEN_OBJECT"]`, restoring canonical `(ABC)` on triangular bases and `(ABCD)` on quadrilateral bases.
2. **`sph_out` & Auxiliary Prefix Resolution (`graph.py`):** Added `sphere3` naming (`(S)`, `(S′)`, `(S″)`), `section` vertex naming, and prefix mappings (`sph_`, `sec_`, `ax_`, `bis_`, `O_base`, `I_meet`, `I_`, context-aware `M_` midpoint vs projection) in `_friendly_obj_name`.
3. **Constructive `GOAL` Readout (`state.py:857-876`):** Replaced raw internal strings (`intersection_line:ln(...)`, `section:4_vertices`) in `scene3d_render_hints["learner_text"]` on `GOAL` nodes with clean Vietnamese descriptions, keeping `kq_goal.role` free of machine tokens while leaving exact values intact in `exact_value`.
4. **Dynamic-Only Envelope Completeness (`integration.py:604-635`):** Populated `"config"` (`spec_version: "semantic-program/1"`, synchronized `frames` and `view_steps`) and clean human title `"Mô phỏng hình học không gian 3D"` on `dynamic-construction-analyze-text/1` responses so `semanticProgramModule.validateEnvelope` mounts Scene3D directly without falling back or leaking internal `case_id` tokens.
5. **Pedagogical Step Prompts (`planner.py::_generate_candidates`):** Upgraded candidate hints to describe action, geometric theorem/basis, and construction purpose in Vietnamese.

## 2. Scene3D Metric-to-World Verification (`S4-06` Non-Orthonormal Gram Chart)

- `frontend/src/simulations/domains/geometry/scene3d-chart.ts` (`veKhongGian` + `maTranKhung`) transforms exact affine chart coordinates (`anchor`, `rim_point`, `vertices`, `polygon`, `point`, `endpoints`, covector `normal`) via exact upper-triangular Cholesky `T` (`Tᵀ·T = G`) while preserving `radius_sq`.
- **Vitest (`scene3d-session2-dynamic-expansion.test.tsx` + `code-index-sync.test.ts`):** `7/7` tests passed, confirming Euclidean vertex equidistance `||T·v_k - T·c||² ≈ R² = 2` (within `1e-9` rational rounding bound) on non-orthonormal Gram chart `G = [[1,1,0],[1,2,0],[0,0,6]]`, `day_ABC == "(ABC)"`, `sph_out == "(S)"`, monotonic step visibility, `0 -> N -> 0` scrubbing, and multi-plan switching. `npm run build` (`tsc -b && vite build`) succeeded cleanly.

## 3. Isolated Zero-Port Headless Chromium WebGL Verification

Executed [`tools/verify_scene3d_playwright_isolated.mjs`](tools/verify_scene3d_playwright_isolated.mjs) via in-memory `context.route("https://axo-s2-isolated.local/**")` serving built `frontend/dist` (`ports_bound = 0`, `localhost_contacted = false`):

- **5 / 5 Interactive Scene3D Flows Passed:** non-orthonormal Gram circumsphere (`gram_s406_sphere`, 3 plans, switched plan, 7 forward + 6 backward steps), square pyramid circumsphere (`square_sphere`, 2 plans), dynamic cross-section (`dynamic_section`), plane intersection (`dynamic_intersection`), and parallel-plane distance (`parallel_planes_dp`, 3 plans).
- Zero WebGL failures, zero console/page errors, zero horizontal overflows, and **0 machine-ID leaks** in rendered DOM text across all tested cases.
