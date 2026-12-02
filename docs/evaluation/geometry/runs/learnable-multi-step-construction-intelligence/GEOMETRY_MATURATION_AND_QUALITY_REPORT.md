# GEOMETRY MATURATION, PROVENANCE SECURITY & CONSTRUCTION QUALITY REPORT

**Campaign / Run ID:** `learnable-multi-step-construction-intelligence`  
**Worktree / Branch:** `.superpowers/worktrees/geometry-model2-development` (`feat/geometry-model2-development`)  
**Shared Contract Status:** `registry.py` (`geometry-functions/33`, `64` entries) & `CACHE_VERSION = "166"` **PRESERVED UNCHANGED** · `operator_contract_hash_v2 = "be5d09cbf387319c"` **UNCHANGED** · `operator_contract_hash (V1) = "a6dd514b48a50638"` **UNCHANGED**

---

## 1. Phase I1–I4: Maturation of H1 / H2 / H3 Geometry Capability Slices

### I1. H1 — Sphere–Plane Intersection & Tangency
- **Operators:** `op.sphere_plane_intersection` (section circle) and `op.sphere_plane_tangency` (tangent foot point), operating in general non-orthogonal Gram metrics (`M.using(chart_metric)`).
- **Verified Regimes (`test_advanced_geometry_slices.py` & `test_source_provenance_adversarial.py`):**
  1. Secant intersection ($0 < d^2 < R^2$): exact `Circle3Witness` with $r^2 = R^2 - d^2 > 0$, incidence verified under Gram metric.
  2. Plane through sphere center ($d^2 = 0$): maximum great-circle radius $r = R$.
  3. Tangency ($d^2 = R^2$): `op.sphere_plane_intersection` fails closed with `DEGENERATE_TANGENCY_NOT_CIRCLE`; `op.sphere_plane_tangency` succeeds with exact point projection on plane (`circle3` never conflated with single tangent point).
  4. Disjoint plane ($d^2 > R^2$): fails closed with `DEGENERATE_DISJOINT_NO_INTERSECTION`.
  5. Oblique Gram metric: non-identity Gram matrix verifies exact distance and circle radius (`3a` in oblique check).

### I2 & I3. H2 — Finite Cone/Cylinder Sections & Symbolic Radical Witness (`non_visual`)
- **Supported Finite Regimes (`op.curved_solid_plane_section`):**
  1. Cylinder parallel axial rectangle (`RECTANGLE_PARALLEL_TO_AXIS`): $\text{area}^2 = 4 H^2 (R^2 - d^2)$.
  2. Cone apex triangle (`ISOSCELES_TRIANGLE_THROUGH_APEX`): $\text{area}^2 = (R^2 - d_{\text{chord}}^2)(H^2 + d_{\text{chord}}^2)$.
  3. Perpendicular circle (`CIRCLE_PERP_AXIS`) -> Scene3D `type="circle3", render="circle"`.
  4. Interior oblique cylinder ellipse (`ELLIPSE_OBLIQUE_INTERIOR`) -> Scene3D `type="ellipse3", render="ellipse"`.
  5. Out-of-domain clipping/parabola/hyperbola/tangent generatrix/disjoint -> fails closed (`UNSUPPORTED_CLIPPED_OR_OPEN_CONIC`, `DEGENERATE_TANGENT_GENERATRIX`, `DEGENERATE_DISJOINT_NO_INTERSECTION`, `DEGENERATE_POINT_SECTION`).
- **I3 Closure (Symbolic Radical Witness Without Float Corruption):**
  - When a finite cylinder rectangle or cone apex triangle has exact area $\sqrt{A^2}$ in our quadratic radical readout, its base chord half-width $\lambda = \sqrt{(R^2 - d^2) / \|w\|^2}$ may lie outside $\mathbb{Q}$ (irrational radical in $\mathbb{Q}(\sqrt{q})$), preventing exact rational $\mathbb{Q}^3$ polygon vertex construction.
  - **Implemented Solution (`objects.py`, `operators.py`, `presentation_adapter.py`):**
    - `CurvedSectionWitness` now carries exact rational symbolic chord witnesses: `chord_midpoint`, `apex_or_top_foot`, `chord_dir`, and `half_chord_sq: Fraction | None` (also serialized deterministically via `serialize_exact_value`).
    - When `polygon_vertices is None` (irrational chord width), `presentation_adapter.py` **strictly keeps** `type="polygon3"`, `render="non_visual"`, `vertices=[]`, `vertex_ids=None` — **never** injecting float approximations into the Exact Kernel, `ProofGraph`, or `Scene3D` proof vertices — while attaching `exact_radical_witness` (`chord_midpoint`, `apex_or_top_foot`, `chord_dir`, `half_chord_sq`, `algebraic_field: "Q(sqrt(...))"`).
    - Verified end-to-end on `H2_CONE_APEX_IRR_CHORD` (`test_h2_irrational_chord_non_visual_carries_exact_radical_witness`): exact answer `2a²√34`, `render="non_visual"`, `exact_radical_witness.algebraic_field = "Q(sqrt(...))"`, and `verify_full_proof_and_scene(..., strict_node_replay=True).passed == True`.

### I4. H3 — Polyhedron Insphere Verification & `r = 3V/S` Non-Sufficiency Counterexamples
- **Mathematical Discipline:** We never treat the necessary identity $r = 3V/S$ as a sufficient condition for insphere existence. `op.inscribed_sphere_polyhedron` checks:
  1. $\ge 4$ vertices and $\ge 4$ coplanar convex faces with strictly interior centroid.
  2. Exact Gram dual normal-norm ratios $q_i = \|n_i^*\|_G^2 / \|n_0^*\|_G^2$: requires $\sqrt{q_i} \in \mathbb{Q}$ so the incenter lies strictly in $\mathbb{Q}^3$, otherwise failing closed with **`EXACT_DOMAIN_EXCEEDED`** (`H3_IRR`, verified — no float cast into $\mathbb{Q}^3$).
  3. 3×3 `Fraction` linear bisector solve, strict interior half-space orientation across all faces, finite polygon interior contact (`_point_strictly_inside_convex_face`), and equal positive squared distances across every face.
- **Explicit Counterexamples Verified (`test_h3_3V_over_S_insufficient_counterexamples_refused` & `H3_CUB_NO`):**
  - Cuboids `2a x 2a x 4a` (`H3_BOX_COUNTEREXAMPLE`, positive $3V/S = 6a/5$) and `2a x 3a x 6a` (`H3_CUB_NO`) both fail closed with **`CONTRADICTORY_CONSTRAINTS` / `NO_INSCRIBED_SPHERE`**.
  - Asymmetric off-center square pyramid (`H3_ASYM_PYR_COUNTEREXAMPLE`, `S=(1,0,4)` over `[-2,2]^2`) also fails closed (`NO_INSCRIBED_SPHERE` / `EXACT_DOMAIN_EXCEEDED`).

---

## 2. Phase I5: Classification of Remaining 6 Curved Scalar Cases (`lfa_nf_04..09`)

Direct inspection of `LOCAL_FIRST_ACCEPTANCE_MANIFEST.json` (`Bridged_D144_DC_and_LFA12`):

| Case ID | Problem Statement Summary | Direct Parser Status (`SS1`) | Bridged Planner Status (`SS2`) | Mathematical Classification & Disposition |
|---|---|---|---|---|
| `lfa_nf_04` | Hình nón `(N)`, $R=3a, h=4a \to$ diện tích toàn phần | `LOCAL_PARSE_UNSUPPORTED` | `MISSING_PRECONDITION` | **Direct scalar curved formula** ($\pi R(R+\sqrt{R^2+h^2})$). Does not require auxiliary 3D geometric construction; handle in exact curved scalar registry/kernel, not synthetic dummy steps. |
| `lfa_nf_05` | Hình nón `(N)`, $R=6a, h=8a \to$ diện tích xung quanh | `LOCAL_PARSE_UNSUPPORTED` | `MISSING_PRECONDITION` | **Direct scalar curved formula** ($\pi R\sqrt{R^2+h^2}$). Same disposition. |
| `lfa_nf_06` | Hình trụ `(T)`, $R=3a, h=7a \to$ diện tích xung quanh | `LOCAL_PARSE_UNSUPPORTED` | `MISSING_PRECONDITION` | **Direct scalar curved formula** ($2\pi R h$). Same disposition. |
| `lfa_nf_07` | Khối trụ `(T)`, $R=5a, h=4a \to$ thể tích | `LOCAL_PARSE_UNSUPPORTED` | `MISSING_PRECONDITION` | **Direct scalar curved formula** ($\pi R^2 h$). Same disposition. |
| `lfa_nf_08` | Mặt cầu `(S)`, $R=3a \to$ thể tích | `LOCAL_PARSE_UNSUPPORTED` | `MISSING_PRECONDITION` | **Direct scalar curved formula** ($\frac{4}{3}\pi R^3$). Same disposition. |
| `lfa_nf_09` | Mặt cầu `(S)`, $R=5a \to$ diện tích mặt cầu | `LOCAL_PARSE_UNSUPPORTED` | `MISSING_PRECONDITION` | **Direct scalar curved formula** ($4\pi R^2$). Same disposition. |

Conclusion for **I5**: Only `lfa_nf_10` (*bán kính mặt cầu nội tiếp chóp tứ giác đều*) is a genuine multi-object 3D construction slice (solved end-to-end as `3a/2`). Forcing `DynamicConstructionPlanner` to invent synthetic multi-step construction graphs solely to multiply $\pi R h$ or $\frac{4}{3}\pi R^3$ for `lfa_nf_04..09` would inject useless pedagogical steps; those 6 belong to a direct scalar witness / shared `Registry /33` curved scalar route if needed on Route D.

---

## 3. Phase I6: Coordinated Registry `/33` Specifications (`DEFER_PROPOSE_REGISTRY_ADDITION`)

Shared `backend/app/simulation/geometry_functions/registry.py` (`geometry-functions/33`, `64` entries) was **NOT modified**. Below are the exact coordination specifications required before adding any of the 4 planner operators to shared Route D:

1. **`op.sphere_plane_intersection`** (Priority 1 for Route D H1 natural Vietnamese support)
   - Inputs: `sphere: sphere3`, `plane: plane3` · Outputs: `center: point3`, `circle: circle3`
   - Witness/Error semantics: Gram distance $d^2 < R^2 \Rightarrow r^2 = R^2 - d^2$; fails closed on $d^2 = R^2$ (`DEGENERATE_TANGENCY_NOT_CIRCLE`) and $d^2 > R^2$ (`DEGENERATE_DISJOINT_NO_INTERSECTION`).
   - Source Gate & Version Impact: Requires `sphere_plane_intersection` / section quotes verified in `kiem_nguon`; bumping `Registry` requires coordinated bump of `CACHE_VERSION` and `cache_identity.lock.json` via Candidate gate.
2. **`op.sphere_plane_tangency`** (Priority 1 paired with H1)
   - Inputs: `sphere: sphere3`, `plane: plane3` · Outputs: `tangent_point: point3`
   - Witness/Error semantics: Enforces exact $d^2 = R^2$ (`DEGENERATE_NOT_TANGENT` otherwise).
3. **`op.curved_solid_plane_section`** (Priority 2 for H2 curved solids)
   - Inputs: `curved_solid: curved_solid3`, `plane: plane3` · Outputs: `section: curved_section3`
   - Requires `curved_solid3` declaration in `TypedFactNext /2` + `kiem_nguon` source quote binding for cylinder/cone axis/radius/height and secant plane; Euclidean metric guard + `UNSUPPORTED_CLIPPED_OR_OPEN_CONIC` fail-closed semantics.
4. **`op.inscribed_sphere_polyhedron`** (Priority 2 for H3 natural insphere support, e.g., `lfa_nf_10`)
   - Inputs: `solid: solid` · Outputs: `center: point3`, `sphere: sphere3`
   - Note: `lfa_nf_10` already traverses `bridge.py` (`has_inscribed_sphere`) when parsed; registering a standalone Route-D `registry.py` entry would unify Route D legacy call graphs with Dynamic Construction Planner, requiring coordinated `CACHE_VERSION` lock update.

---

## 4. Phase K3 & K4: Source Provenance Hardening and SS1 Boundaries

- **Pure-Stdlib Bridge Provenance Alignment (`bridge.py` `_verify_bridge_canonical_alignment`):**
  - Zero `app.ai.*` or `app.main` imports preserved (`test_construction_core_imports_zero_app_ai` passes).
  - Closes bypasses when `verified_canonical_source` is supplied (under BOTH `provenance_meta=None` and `provenance_meta={"safety_verified": True}`): enforces invariance of polarity/conditionals/yes-no/proof clauses, normalized quantity/unit/angle tokens (`4a` vs `4cm`, `60°` vs `30°`, `2a√3` vs `2a√2`), explicit entity-value bindings (`PQ=6a, PS=8a` swap detection), declared geometric vertex atoms (permitting standard derived-point symbols only when supported by raw keywords), goal-clause entity retention (`KF -> KE` swap detection), and goal semantic family (`nội tiếp -> ngoại tiếp`, `khoảng cách -> thể tích`).
  - Verified by `32 / 32` tests across `test_source_provenance_adversarial.py` (`15 x 2 = 30` attack variants + benign v4 normalizations) and `test_cycle1_closures_and_provenance.py`.
- **SS1 Boundary Tracker (Unchanged — External Ownership `backend/app/ai/*`):**
  - `AUD-S05` (`LOCAL_PARSE_PARTIAL REQUEST_NOT_ANSWERED`), `ln_099` (`BRIDGE_CONDITIONAL_CLAUSE`), `EXP-B4_given_H`, `EXP-C2-SH-midpoint-AB`, `lfa_nf_04..09` (`LOCAL_PARSE_UNSUPPORTED`), plus natural Vietnamese H1/H2 templates (sphere-plane circle/tangency & cone/cylinder plane section phrasings) remain cleanly attributed to Session 1 parser/extractor ownership with reproducible structured planner fixtures ready.

---

## 5. Phase J1–J5: Construction Quality, Dynamic Generation & Scene3D Integrity

- **Baseline Quality Denominators (`PEDAGOGICAL_QUALITY_SCORECARD.json` & Prior Cycle 4 AGV Receipts):**
  - Historical `180 / 211` scored-plan audit (`INTERNAL_PEDAGOGICAL_HEURISTIC_AUDIT`): `180 / 180` math gate pass, mean `30.31 / 32` (`min 28`, `max 32`).
  - Cycle 4 baseline (`agv_cycle4`): `26 / 26` across `L1`, `L2`, `L4`, `L5`, `L6` (`0 / 52` unused aux; `0.0` duplicate construction rate), and `184 / 184` plans on the `138`-case Vietnamese corpus (`mean_internal_rubric_32 = 30.86 / 32`, `0` doubled nouns, `0` machine ID leaks, `60 / 60` multi-plan distinct labels).
- **Current Campaign Live Re-Verification (`AUTOMATED_GEOMETRY_VALIDATION.json`, `wall_clock_sec = 488.83 s`, `wrong_served_total = 0`):**
  - **Portable Core AGV:** `smoke = 22/22` (`0.82 s`), `property_base_222 = 222/222`, `metamorphic_base_140 = 140/140`, `property_cycle3_36 = 36/36`, `metamorphic_cycle3_16 = 16/16`.
  - **Historical Corpora (`839` cases total):** `structured_701` (`665/665` solved + `12` invalid refused + `24` negative refused, `0` mismatches); `vietnamese_138` (`114/115` positive + `23/23` negative refused, `184/184` plans oracle & L4 strict replay passed, sole parser boundary gap `AUD-S05`).
  - **Construction Quality (`26` plans) & Scene3D (`26` plans):** `L1=26/26, L2=26/26, L4=26/26, L5=26/26, L6=26/26`, `layer3 = BEST_FOUND_UNDER_DEFINED_BUDGET`, `M07 = 2.0 aux/plan` (`52` total), `M08 unused_aux = 0.0 (0/52)`, `M09 transitive_closure_aux_rate = 1.0`, `M10 duplicate_rate = 0.0`, `M11 structural_explainability = 1.0`; Scene3D semantic checks `J1–J8 = 26/26` passed (`0` failures); `mean_internal_rubric_32 = 30.86 / 32` across `184/184` plans (`0` doubled nouns, `0` machine leaks, `0` step mismatches, `60/60` distinct multi-plan labels).
  - **Mutation Testing (`22` mutants isolated scratch sandbox):** **`22 / 22 KILLED` (`kill_score = 1.0`)**, including `MUT_C3_01` (H1) and `MUT_C3_02` (H3).
  - **Pytest Regression Suites (`0` failures, `0` skipped):**
    - `campaign_new_and_core_construction` (`7` suites): **`62 passed`**
    - `session2_construction_and_geometry_suites` (`59` suites): **`1,104 passed`**
    - `v2_integrity_pre_integration`: **`16 passed, 2 deselected`** (`test_cat14` expected C166 tree diff + `test_cat16` while uncommitted; re-verified after Commit 1 with `test_cat16` passing -> `17 passed, 1 deselected`)
    - `non_freeze_and_publication_safety` (`5` suites): **`50 passed`**
    - `router_hybrid_and_cache` (`6` suites): **`71 passed`**
    - `docs_information_architecture` (`2` suites): **`64 passed`**
  - **Scientific Traces (`traces/scientific_multistep_traces.json`):** `5 / 5` traces (`ms_final_eval_F10`, `ms_final_eval_F3`, `MS_SH_F25`, `MS_SH_F26`, `MS_SH_H1`) verified `all_l0_l4_passed = true`.
- **Dynamic Generation Preservation (`J3`) & Multi-Step Explainability (`J2`):**
  - Learned policy `axo-construction-policy-ms-v1-candidate` ONLY supplies priority offsets to `heapq` over valid symbolically generated candidates; it **never** bypasses preconditions, proof compilation, Exact Kernel execution, or `L0–L4` verification, and **never** uses case IDs or raw vertex names as features (`test_phase_k2_all_14_learning_fault_injections` #13–#14).
  - Each step in `ProofGraph` / `PresentationStep` preserves explicit mathematical validity (operator + exact inputs + `verification_evidence`), prerequisite role in goal transitive closure, and symbol ownership — completely separated from heuristic policy scores.
- **UI & Scope Note (`J5`):** Zero edits were made to `frontend/**`; historical desktop `1366x768` header `"Bài toán mới"` `26x26 px` tap-target size note remains in `SESSION2_INTEGRATION_HANDOFF.md` for the UI owner.
- **External Validation Boundary:** **`EXTERNAL_PEDAGOGICAL_VALIDATION = NOT_MEASURED`** · **`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`** · Plan optimality remains strictly **`BEST_FOUND_UNDER_DEFINED_BUDGET`**.
