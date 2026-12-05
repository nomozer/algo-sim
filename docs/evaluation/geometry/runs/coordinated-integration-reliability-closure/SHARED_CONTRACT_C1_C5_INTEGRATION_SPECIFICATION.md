# Shared Contract C1–C5 Integration Specification

- **Campaign:** `coordinated-integration-reliability-closure` (CIRC, Session 2)
- **Scope:** Specification-only. Zero edits to Shared Core (`backend/app/simulation/geometry_functions/**`, `backend/app/simulation/semantic_program/**`), SS1 (`backend/app/ai/local_*`), MAIN (`backend/app/main.py`), or `frontend/**` are performed inside CIRC.
- **Evidence Basis:**
  - `SS1_SS2_COMPATIBILITY_AND_FAILURE_ATTRIBUTION.json` (Cycle 4 reproduction at SS1 parser `7b5e1d3131ebea9d508459bf8a1d7f8f9fb8c53c` & SS1 record `a4bacf65fdb796bd93fd3f159d543453e464d0e0`, zero LLM/SLM calls).
  - `cycle4/fixtures/ss1_phase7_compatibility_fixtures.json`.
  - `backend/app/simulation/construction/research_contracts_c1_c5.py` (SS2 internal readiness matrix `export_shared_contract_c1_c5_matrix()`).
  - `backend/app/ai/local_curved_sphere_lowering.py` (`WAITING_CONTRACT_IDS` on SS1).

---

## 1. Boundary Clarification & Cycle 4 Closure Summary

### 1.1 SS2-Owned Compatibility Bugs (Closed in CIRC Cycle 4)

Three SS1 Phase 7 hook failures (`P7_D02`, `P7_D03`, `P7_D04`) previously reported in SS1's matrix (`a4bacf65`) were reproduced deterministically against SS2 baseline `7c92106e8` and fixed inside SS2-owned files (`bridge.py`, `answer_equivalence.py`, covered by `backend/tests/geometry/test_circ_ss1_compatibility_hooks.py`):

1. **`P7_D02` (`NO_PLAN_FOUND_WITHIN_BUDGET` -> `ATTACHED`)**: `_emit_described_term` in `backend/app/simulation/construction/bridge.py` previously read `seq` after nested recursive emission, causing outer `orthogonal_projection` and inner `midpoint` to emit the same `req_id` (`pend_2`), so `planner.py` dropped the outer pending step. Saving per-call `sid = seq` before recursion closes `P7_D02` across `optimized` (M0), `optimized + v5_shipped`, and the selected candidate (`optimized-s2-deep-prereq-certified-stage-b-progress + unified_rel98_consolidated`).
2. **`P7_D03` (`UNSUPPORTED_OPERATOR` -> `ATTACHED`)**: Nested `point_tree.arg_items` inside `midpoint`/`centroid`/`orthocenter`/`circumcenter`, plus `orthogonal_projection_line` with described line endpoints and `intersect_line_line`/`intersect_line_plane`, are now lowered into ordered `PendingConstruction` steps.
3. **`P7_D04` (`ANSWER_UNKNOWN` -> `ATTACHED`)**: `_build_hybrid_provenance_context` in `backend/app/simulation/construction/answer_equivalence.py` now reads 3-vertex `d_args["polygon"]` alongside `triangle`/`points` for `centroid`/`orthocenter`/`circumcenter`, matching Hybrid's `centroid(point=G, polygon=["A","B","S"])`.

### 1.2 Attributed Non-SS2 Refusals (Shared Core / SS1 / C1–C5 Coordinated Closure Required)

| Probe | Matrix / Recorded Outcome | Deterministic Reproduction in CIRC | First Failing Layer | Owner |
|---|---|---|---|---|
| `P7_D06`, `P7_D07`, `P7_D08` | Negative boundary probes (`REFUSED`) | `P7_D06`/`P7_D08`: `LOCAL_PARSE_UNSUPPORTED`; `P7_D07`: Kernel `SERVED`, `bridge.accepted=False` (`GOAL_CLAUSE_NOT_PREMISE`) | Expected fail-closed behavior | SS1 + Shared Source Gate + SS2 Bridge |
| `FH_56` | `REFUSED (CONDITIONAL_CLAUSE)` | Kernel refuses premise `p2` with `CONDITIONAL_CLAUSE` (exact text probe, zero SLM) | Shared Source Gate (`registry.py::_vai_tro_tai` sees `"khi"` in `_DIEU_KIEN_SAU` after solid phrase) | Shared Core + C5 |
| `SYNC_H04` | `REFUSED (SOURCE_OBJECT_MISMATCH)` | SS1 `local_curved_sphere_lowering.py` emits `goal_type="area", target={"solid":"s1"}` with `derived_sections=[]` -> `bridge_v2` maps to `ask_surface_area` -> Kernel `SOURCE_OBJECT_MISMATCH` | SS1 lowering (`local_curved_sphere_lowering.py`) + Shared C3 spec (SS2 already passes canonical axial curved sections on `P6_AXIAL_1`, `P6_AXIAL_2`) | SS1 + Shared C3 |
| `P75_70_m0_regtri_vol` (`"Tính V(W.EFG)."`) | `LOCAL_SLM_FALLBACK` -> `SOURCE_OBJECT_MISMATCH` | Deterministic SS1 router returns `LOCAL_PARSE_PARTIAL` (`UNPARSED_GOAL_CANDIDATE`); direct canonical probe (`quote="Tính V(W.EFG)"`) proves `registry.py::ask_volume` rejects `V(` followed by `(`. SLM fallback stage: `NOT_REPRODUCED_NO_SLM_IN_CIRC` | SS1 parser + Shared Source Gate (`registry.py`) | SS1 + Shared C5 |
| `P6_INLINE_SECTION` (`"Dựng thiết diện ... qua A, B và trung điểm của SC."`) | `LOCAL_SLM_FALLBACK` -> `UNGROUNDED_VALUE` | Deterministic SS1 router returns `LOCAL_PARSE_PARTIAL` before Kernel/SS2 receive any payload. SLM stage: `NOT_REPRODUCED_NO_SLM_IN_CIRC` | SS1 local parser + SLM extractor | SS1 + Shared C5 |

---

## 2. Detailed Coordinated Contracts (`CONTRACT_C1` – `CONTRACT_C5`)

### 2.1 `CONTRACT_C1_UNNAMED_CURVED_SOLIDS`

- **Current State:** SS1 (`analyze_unnamed_curved_solid_request`) identifies unnamed single curved solids and fails closed cleanly (`MISSING_DIMENSION` when dimensions are absent, `AMBIGUOUS_REFERENCE` when multiple unnamed solids coexist, `BRIDGE_UNSUPPORTED_CURVED` otherwise). SS2 `research_contracts_c1_c5.py` has internal schema stubs (`unnamed_curved_solid` / synthetic canonical label policy) marked not yet wired across Shared Core.
- **Required Coordinated Interface:**
  1. **Schema (`TypedFactNext /2` + SS1 Lowering):** Unnamed standalone curved solid declarations (`"Cho hình nón có bán kính đáy ..."` without `(Q)` or `S.O`) must normalize deterministically to a canonical `solid_id="s1"` with explicit `center` / `top` placeholders (e.g. `"O"`, `"S_ax"`), zero fabricated dimensions, and exact `quote` citing the noun phrase.
  2. **Fail-Closed Guardrails:**
     - Two or more unnamed curved solids of the same or distinct families without unique symbolic identifiers MUST fail closed as `AMBIGUOUS_REFERENCE` (never merged or guessed).
     - Missing required scalar dimensions (`radius`/`diameter` + `height`/`slant_height` for cone/cylinder; `radius`/`diameter` for sphere) MUST fail closed as `MISSING_DIMENSION`.
  3. **Source Gate & Bridge:** `registry.kiem_nguon` must verify that synthesized symbolic defaults (`center="O"`, `top="S_ax"`) do not invent geometric facts beyond the quoted solid declaration; `bridge.py` consumes canonical `solid_id` and `center`/`top` cleanly.

### 2.2 `CONTRACT_C2_STANDALONE_FRUSTUMS`

- **Current State:** SS1 (`analyze_standalone_frustum_request`) recognizes `"nón cụt"` / `"chóp cụt"` and rejects with `BRIDGE_UNSUPPORTED_CURVED` (`CONTRACT_C2_STANDALONE_FRUSTUMS`), unless explicitly framed as a split-subsolid derived from a full cone cut parallel to its base (`_CONE_SPLIT_SUBSOLID_RE`).
- **Required Coordinated Interface:**
  1. **Typed Primitives (Shared `TypedFactNext /2`, `registry.py`, Exact Kernel):** Introduce dedicated `frustum_cone` (top radius `r_top`, bottom radius `r_bot`, height `h` or slant height `l`) and `frustum_pyramid` (top/bottom bases or ratio + height) only across all three layers atomically (`TypedFactNext /2` -> `registry.py` Source Gate -> `geometry/` + `construction/`).
  2. **Degenerate & Equality Guards:** Enforce exact validation `r_top > 0`, `r_bot > 0`, `h > 0`, and `l > |r_bot - r_top|` (for slant height); when `r_top == r_bot` (`h > 0`), fail closed or normalize strictly per specification without division-by-zero in truncated apex recovery.
  3. **Fail-Closed Until Coordinated Cutover:** Keep `BRIDGE_UNSUPPORTED_CURVED` until Shared Core, SS1, and SS2 land together.

### 2.3 `CONTRACT_C3_CURVED_QUANTITIES` (Closes `SYNC_H04`)

- **Current State:** SS1 `local_curved_sphere_lowering.py` handles basic axial sections only when phrased as `"Mặt phẳng (P) qua trục cắt hình trụ/nón..."` (`_AXIAL_SECTION_RE`). On `SYNC_H04` (`"Cho hình nón (Q) có bán kính đáy bằng 8a và chiều cao bằng 9a. Tính diện tích thiết diện qua trục của hình nón (Q)."`), `_AXIAL_SECTION_RE` fails to match the inline phrasing inside the question sentence, so SS1 emits `math_goals[0].goal_type = "area", target = {"solid": "s1"}` with `derived_sections = []`, which Shared Source Gate (`bridge_v2` + `registry.kiem_nguon`) refuses as `SOURCE_OBJECT_MISMATCH`.
- **Required Coordinated Interface:**
  1. **Inline Axial Section Lowering (SS1 + `TypedFactNext /2`):**
     - SS1 (`local_curved_sphere_lowering.py`) must detect inline axial-section phrases (`"thiết diện qua trục (của hình nón/trụ ...)"`, with or without an explicit plane name `(P)`) inside goal sentences, emit a deterministic `derived_sections` entry (`section_id="td"`, `plane_kind="axial_section"`, `target_solid_id="s1"`, `plane_name="P"` synthetic or parsed, exact `quote`), emit `construct_plane_section` in `simulation_goals`, and target `math_goals[0]` to `{"section_id": "td"}` with `goal_type="section_area"` (matching `P6_AXIAL_1` / `P6_AXIAL_2` which SS2 already solves cleanly).
  2. **Semantic Precision Rules (Preserve Fail-Closed):**
     - Bare unqualified `"diện tích hình nón"` / `"diện tích hình trụ"` (not `"diện tích xung quanh"`, not `"diện tích toàn phần"`, not `"diện tích đáy"`, not `"diện tích thiết diện"`) MUST remain ambiguous/refused (`PREDICATE_NOT_IN_QUOTE`), never silently mapped to total surface area.
     - Valid curved quantity extensions (`lateral_area`, `total_surface_area`, `base_area`, `section_area`, `slant_height`, `radius`, `diameter`, `height`, `volume`, and canonical `kπa^2` / `kπa^3` exact expressions) must round-trip across SS1 -> `TypedFactNext /2` -> `registry.py` -> Exact Kernel -> SS2 `answer_equivalence.py`.
  3. **Cache Trigger:** Updating `registry.py` cues or `TypedFactNext /2` contracts requires a coordinated `CACHE_VERSION` bump (`166` -> `167`).

### 2.4 `CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS`

- **Current State:** Hosted spheres (`ENT_HOSTED_CIRCUM_SPHERE` etc.) already pass when lowered cleanly; composite curved-plus-curved tangency, inscribed cylinder/cone in sphere, and similarity/subsolid ratio queries currently return `BRIDGE_UNSUPPORTED_CURVED_COMPOSITE` (`analyze_unsupported_composite_request`) on SS1 or `UNSUPPORTED_CAPABILITY` on Shared Core.
- **Required Coordinated Interface:**
  1. **Shared Relation Vocabulary:** Only admit explicitly specified tangency / inscribed / circumscribed composite predicates (e.g., sphere inscribed in regular pyramid/prism/cube/cone/cylinder, cylinder/cone inscribed in sphere with stated height/radius constraint) once both Exact Kernel (`geometry/curved.py` + `semantic_program`) and SS2 (`operators.py` + `verifier.py`) support symbolic tangent-point witness construction.
  2. **Fail-Closed Rule:** Unspecified tangency positions or underdetermined composite solids MUST fail closed with `UNDERDETERMINED_POINT`, `MISSING_DIMENSION`, or `BRIDGE_UNSUPPORTED_CURVED_COMPOSITE`. No heuristic coordinate guessing.

### 2.5 `CONTRACT_C5_SOURCE_GATE_PHRASINGS` (Closes `FH_56`, `P75_70`, `P6_INLINE_SECTION` Boundary)

- **Current State & Three Distinct Failure Modes Observed in Cycle 4:**
  1. **False Positive Conditional Classification (`FH_56`):**
     - *Root Cause:* In Shared Core `backend/app/simulation/geometry_functions/registry.py`, `_vai_tro_tai` + `_DIEU_KIEN_SAU` classify `"khi"` following the polyhedron noun phrase as `CONDITIONAL_CLAUSE` even when `"khi"` functions as a structural/defining phrase rather than an `"nếu ... thì ..."` hypothetical branch. Notice SS2 `bridge.py` (`_BRIDGE_CONDITIONAL_RE` at line 37) already uses a scoped lookahead (`khi(?!\s+(?:đó|(?:bị\s+|đã\s+)?cắt|bỏ|loại\s+bỏ|lấy\s+đi|dựng|quay|chiếu))`).
     - *Required Coordinated Fix:* Align Shared Core `registry.py::_DIEU_KIEN_SAU` negative lookahead carefully with geometric cutting/transformative `"khi"` phrases while keeping genuine hypothetical `"nếu"`, `"khi đó"`, `"giả sử"`, `"với điều kiện"` strictly fail-closed as `CONDITIONAL_CLAUSE`. Add paired adversarial conditional-vs-descriptive regression tests (minimum 10 positive + 10 genuine conditional refusals).
  2. **Shorthand Volume Notation (`P75_70_m0_regtri_vol`: `"Tính V(W.EFG)."`):**
     - *Root Cause:* SS1 `local_geometry_parser` fails to parse `V(W.EFG)` (`LOCAL_PARSE_PARTIAL` -> `UNPARSED_GOAL_CANDIDATE`), AND even when manually canonicalized to `ask_volume`, `registry.py::ask_volume` (`line ~5975`) rejects `V` followed by `(` with `SOURCE_OBJECT_MISMATCH` (reserved for `V_ratio` disambiguation).
     - *Required Coordinated Fix:* Explicitly allow `V(<solid_notation>)` (single solid token matching declared `solid.notation`, no division `/` or underscore `_` ratio operator) in both SS1 deterministic parser (`local_geometry_parser.py`) and Shared Source Gate (`registry.py::ask_volume`), while preserving strict separation from `ask_volume_ratio` (`V(S1)/V(S2)`, `V_1/V_2`).
  3. **Inline Described-Point Section Goals (`P6_INLINE_SECTION`):**
     - *Root Cause:* Sentences combining an unnamed section plane and inline point descriptions (`"Dựng thiết diện của hình chóp qua A, B và trung điểm của SC"`) cause `local_geometry_parser` to return `LOCAL_PARSE_PARTIAL`, forcing escalation to SLM extraction which produced an ungrounded quote (`UNGROUNDED_VALUE`).
     - *Required Coordinated Fix:* Extend SS1 deterministic section-goal grammar (`Dựng/Xác định thiết diện ... qua <point_or_described_point_list>`) to emit grounded `described_points` + synthetic plane section citing the exact sentence quote, matching the canonical `TypedFactNext /2` structure that SS2 `bridge.py` and `planner.py` already solve cleanly.

---

## 3. Verification & Acceptance Criteria for Coordinated Integration

Before closing any `CONTRACT_C1..C5` item in the integration branch:
1. **Cross-Layer Reproduction Suite:** Add `test_shared_contracts_c1_c5_integration.py` covering `P7_D01..P7_D08`, `FH_56`, `SYNC_H04`, `P75_70 ("Tính V(W.EFG)")`, `P6_INLINE_SECTION`, plus at least 2 fail-closed negative probes per contract (`CONDITIONAL_CLAUSE`, `NEGATED_CLAUSE`, `UNGROUNDED_VALUE`, `PREDICATE_NOT_IN_QUOTE`, `MISSING_DIMENSION`, `AMBIGUOUS_REFERENCE`).
2. **Zero False Acceptance Guarantee:** Every genuine conditional/negated/ungrounded variant derived from `FH_56`, `SYNC_H04`, and `P75_70` MUST continue returning `REFUSED`.
3. **Cache Identity Discipline:** Any change touching `registry.py`, `typed_fact_next_bridge.py`, or `runtime_identity.py` MUST verify `semantic_environment_fingerprint()` shift and execute the coordinated bump `CACHE_VERSION = "166" -> "167"` (`CACHE_IDENTITY_AND_COMPATIBILITY_MIGRATION_PLAN.md`).
