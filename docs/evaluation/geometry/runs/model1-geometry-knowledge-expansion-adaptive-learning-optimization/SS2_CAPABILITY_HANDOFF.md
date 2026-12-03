# Session 1 -> Session 2 Capability Handoff (Model 1 Phase 3)

- **Campaign:** SESSION 1 — MODEL 1 GEOMETRY KNOWLEDGE EXPANSION, ADAPTIVE LEARNING & INFERENCE OPTIMIZATION — PHASE 3
- **Run ID:** `model1-geometry-knowledge-expansion-adaptive-learning-optimization`
- **Branch / Worktree:** `feat/model1-development-optimization` (`.superpowers/worktrees/model1-development-optimization`)
- **Boundary Declaration:** SS2 worktree, `backend/app/simulation/**`, `frontend/**`, Candidate 166 (`EVALUATION_CANDIDATE.json`, 161 files), and `active_model.json` (`qwen3-0.6b-axo-v9-q4_k_m`) remain strictly unchanged. No Candidate 167 was created.

---

## 1. Newly Supported in SS1 + Existing Deterministic Kernel (`NEWLY_SUPPORTED` in Matrix)

Under `LOCAL_SLM_P3_EXPANSION=1` (`LOCAL_SLM_RUNTIME_PROFILE=p3`), SS1 now deterministically parses, validates, lowers to `TypedFactNext /2`, passes Source Gate, and obtains exact Kernel answers (`45/51` routed match, `43/51` kernel oracle match, `0` regressions vs `34/51`) for:

1. **Named Curved Solids (`cylinder`, `cone`, `sphere`):**
   - `ENT_CYLINDER_NAMED`: Named cylinders e.g. `(H)`, `(T)`, axes `OO'` / `IJ` -> `volume`, `lateral_area`, total area.
   - `ENT_CONE_NAMED`: Named cones e.g. `(N)`, apex/center `(S, O)` -> `volume`, `lateral_area`, slant height, base radius/height relations.
   - `ENT_SPHERE_NAMED`: Named spheres `(S)` center `O`/`I` -> `volume`, `area`, circumscribed/radius relations.
2. **Curved Sections & Derived Quantities (`derived_sections` + `volume_ratio` + `residual_volume`):**
   - `SEC_CURVED_AXIAL`: Axial planar section of cylinder / cone (square/isosceles/right triangle cross-section).
   - `SEC_CONE_RATIO_SUBSOLID`: Cone cut parallel to base at height ratio -> `volume_ratio` and `residual_volume`.
   - `SEC_CURVED_PARALLEL_DIST`: Cylinder/cone plane section parallel to base at distance from base/apex.
   - `SEC_SPHERE_AT_DIST`: Sphere plane section at distance `d` from center (`at_distance_from_center`) -> section circle radius/area.
   - `SEC_SPHERE_THROUGH_CENTER`: Great-circle sphere plane section (`through_center`).
   - `GOAL_RESIDUAL_VOLUME`: Residual volume after planar cut (partial frustum).
   - `SEC_INTERSECTION_LINE`: Construction/grounding of intersection line of two planes (`giao tuyến của hai mặt phẳng`).
3. **Expanded Base Shapes:**
   - `BASE_RIGHT_TRAPEZOID`: Right trapezoid base (`hình thang vuông tại ...`) — handles both standard right-angle premises (such as `PROMPT_19`) and explicit `"đáy lớn ..., đáy nhỏ ..."` grounded `"trapezoid"` premises without triggering `ROLE_NOT_IN_QUOTE`.

---

## 2. Capabilities Needing SS2 Dynamic Construction Attachment (`dc_status = ABSENT`)

All probes below solved accurately in SS1 + Exact Kernel (`ss1_routed = SERVED`, `kernel = SERVED`), but **SS2 Dynamic Construction did not attach a dynamic construction plan (`dc_status = ABSENT`)** when probed in `GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json` (total `25/43` kernel-served probes had `dc_status = ATTACHED`):

- `ENT_CYLINDER_NAMED`, `ENT_CONE_NAMED`, `ENT_SPHERE_NAMED`
- `SEC_CURVED_AXIAL`, `SEC_CONE_RATIO_SUBSOLID`, `SEC_SPHERE_AT_DIST`, `SEC_SPHERE_THROUGH_CENTER`, `SEC_CURVED_PARALLEL_DIST`
- `GOAL_RESIDUAL_VOLUME`, `GOAL_LENGTH_RATIO`
- `ENT_OBLIQUE_PRISM`, `ENT_HOSTED_INSCRIBED_SPHERE`, `ENT_MULTI_SOLID`, `QTY_SEGMENT_RATIO`

**Handoff Action for SS2:** Add Dynamic Construction step synthesis / plan attachment in SS2 for curved solids, curved sections, residual volumes, inscribed spheres, oblique prisms, and ratio goals without breaking polyhedral construction plans (`23/24` attached in Linux `Model1+DC` benchmark).

---

## 3. Shared Contract Boundaries Requiring Coordinated SS1+SS2 Evolution (`WAITING_SS2_CONTRACT` / `NOT_SUPPORTED`)

These capabilities CANNOT be resolved inside SS1 alone without shared `TypedFactNext /2` / Source Gate / Kernel contract extensions owned collaboratively across SS1 and SS2:

| Probe ID / Case | Observed SS1 / Source Gate / Kernel Behavior | Root Cause & Shared Contract Gap |
|---|---|---|
| `CONT_SA_DAY_PARENS_SOURCE_GATE` | `ss1_routed=SERVED` (`a³√3/6` via SS1 normalizer); un-normalized gold payload `kernel=REFUSED` (`UNGROUNDED_VALUE`, `matches_expected=False`) | Read-only `registry.py` `_C_VUONG` L1842 requires `'đáy'` OR `'(ABC)'` (not combined `'đáy (ABC)'`) in sentence role-binding (`WAITING_SS2_CONTRACT`). |
| `FH_56` (`Fresh-Holdout-72`) / `CONT_KHI_BIET_SOURCE_GATE` | `REFUSED` (`CONDITIONAL_CLAUSE`) | Source Gate rejects premise clauses introduced with conditional marker `"khi biết ..."` unless distinguished from counterfactual hypotheses at contract level. |
| `QTY_CURVED_SLANT_AND_APEX_ANGLE` | `REFUSED` (`OUT_OF_SCOPE`, `k=NO_ORACLE_CONTRACT`) | Shared schema lacks standalone slant-generator / half-apex angle quantity fields (`l`, `2alpha`) for curved solids. |
| `REL_TANGENT_AT_POINT` | `REFUSED` (`BRIDGE_UNSUPPORTED_CURVED_COMPOSITE`) | Shared curved bridge/planner lacks contact-point tangent sphere-plane relation. |
| `ENT_CYLINDER_UNNAMED`, `ENT_CONE_UNNAMED`, `ENT_SPHERE_UNNAMED` | `REFUSED` (`OUT_OF_SCOPE` / `BRIDGE_UNSUPPORTED_CURVED`) | `TypedFactNext /2` & bridge require explicit solid notation/identifier (`(T)`, `(N)`, `(S)` or named axis/center). |
| `ENT_CONE_FRUSTUM`, `ENT_PYRAMID_FRUSTUM` | `REFUSED` (`OUT_OF_SCOPE` / `NO_ORACLE_CONTRACT`) | No standalone `cone_frustum` / `pyramid_frustum` solid type in `TypedFactNext /2` (only residual volume via planar section on full cone/pyramid is supported). |
| `SEC_OBLIQUE_ELLIPSE_REFUSAL` | `REFUSED` (`OUT_OF_SCOPE`, `NO_ORACLE_CONTRACT`) | Oblique elliptical curved sections are outside `TypedFactNext /2` & Exact Kernel scope. |
| `GOAL_PROOF_REFUSAL` | `REFUSED` (`OUT_OF_SCOPE`, `NO_ORACLE_CONTRACT`) | Pure proof goals remain fail-closed outside quantitative measurement/construction route. |

---

## 4. Machine-Verified Cross-References

- Capability Matrix (51 probes, 3-layer SS1 routed / SS1 isolated / Exact Kernel / SS2 DC): `GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json`
- Comparative Evaluation & Gate Verdicts: `MODEL1_PHASE3_COMPARISON.json`, `MODEL1_PHASE3_EXPERIMENT_RESULTS.json`
- Runtime & Linux 4c/4g DC Benchmarks: `MODEL1_PHASE3_RUNTIME_BENCHMARK.json`
- Experimental Identity (Candidate 166 frozen & untouched): `EXPERIMENTAL_CANDIDATE_IDENTITY.json`
