# Shared Contract & SS2 Integration Handoff — Model 1 Phase 12

- **Wave:** `AXO_SESSION1_MODEL1_LIVE_SEMANTIC_SIMULATION_INTEGRATION`
- **SS1 Branch / Base Commit:** `feat/model1-development-optimization` (`cccfca2262b2e948d699554505bdcfec15125acb` + Phase 12 root-cause fix commits pending owner review)
- **SS2 Reference Branch / Commits Tested:** `feat/geometry-model2-development`
  - Historical comparator: `fc9a4bf662` (archive SHA-256 `5ffac1e8b756a0c1260fadbc16525ac00f9763909329f68675fd9b3b2e287ea2`, 30 `goal_kinds`)
  - Latest verified SS2 HEAD: `9a7c73c5e11d100fd9c48d951cfd7ba3a0f86099` (archive SHA-256 `9b927ee0bfda54743c6815a8f9f13b5f7479a17e403a2d136137c67ada5e762f`, 30 `goal_kinds`, `default_search_engine = optimized`, `advisor_mode = trained_policy`, policy `policy-guided-best-first/1` SHA-256 `bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb`, `operator_contract_v2 = be5d09cbf387319c`)
- **Workspace Isolation Status:** `<REPO_SS2>`, `backend/app/simulation/**`, `backend/cache_identity.lock.json`, and `<AXO_SLM>/models/active_model.json` were **NOT modified**.
- **Scope Note:** Handoff findings below are derived from live Phase 12 execution, Workstream B/C/H audits, and dual-snapshot SS2 replay (`SS2_COMPATIBILITY_REPLAY.json`). Final acceptance gate status: `BLOCKED_PENDING_ROOT_CAUSE_CORRECTION` (`approval_state = OWNER_REVIEW`).

---

## 1. Neuro-Symbolic Responsibility Boundary (`TypedFactNext /2` ↔ `DynamicConstructionPlanner`)

| Component | Locked Version / Surface | Owned Responsibilities | Prohibited Responsibilities |
| :--- | :--- | :--- | :--- |
| **SS1 (Extraction & Grounding)** | `typed-fact-next/2`, `local-geometry-parser/3`, `adaptive-input-router/1`, `compact_clause_refs_v2` (`r2`), `Source Gate` | Vietnamese normalization, deterministic parsing, local SLM semantic extraction, verbatim clause quotes, stated entities/premises/relations/`math_goals`/`simulation_goals`, safe uncertainty/contradiction/out-of-scope refusal | Fabricating unstated auxiliary feet (e.g., hidden projection foot `H`), predicting answer keys, authoring solver code or construction sequences |
| **SS2 / Exact Kernel (Verification & Planning)** | `geometry-fact-planner/26`, `geometry-functions/33`, `geometry-function-engine/24`, `hybrid-simulation-adapter/4`, `DynamicConstructionPlanner` (`M0` / `Adaptive V5`) | Coordinate/Gram metric verification (`Fraction`, `Radical`), deriving unstated auxiliary construction objects, ordering `OPERATOR_SPECS`, L0–L4 geometric verification, continuity & Scene3D step formation | Overriding ungrounded user assumptions or emitting unverified numeric shortcuts to `student` clients |

### Goal-Family Readiness Summary (`SIMULATION_FIRST_SEMANTIC_CONTRACT.json`)

1. **Full Simulation & Kernel (`11` families):** `distance_point_line`, `distance_point_plane`, `distance_skew_lines`, `angle_line_line`, `angle_line_plane`, `angle_plane_plane`, `section_area` (with SS2 construction bridge handler), `pyramid_volume`, `prism_volume`, `circumscribed_sphere` (with SS2 construction bridge handler), `construct_intersection_line` (with SS2 construction bridge handler).
2. **Partial Contract / Kernel / Bridge (`4` families):**
   - `distance_line_plane`, `distance_plane_plane`: partial registry lowering (point-plane delegation); lack direct SS2 construction bridge handler & dedicated standalone `GoalSpec` beyond point-plane reduction.
   - `inscribed_sphere`: supports regular/tangency subsets; lacks general polyhedron coverage and SS2 construction bridge handler.
   - `construct_midpoint` (`highlight_geometry`): `SERVED` cleanly in Exact Kernel & Scene3D, but fails `8/8` in SS2 Dynamic Construction with `MISSING_GOAL` (`bridge.py:1061`).

---

## 2. Dual-Snapshot SS2 Compatibility Replay (`SS2_COMPATIBILITY_REPLAY.json`)

| Dataset | `tested` | `ss2_fc9a4bf662_historical` | `ss2_9a7c73c5e_latest_verified` | Notes |
| :--- | :---: | :--- | :--- | :--- |
| `p11_gold_positive` | `75` | `75 SERVED`, `75 answers_agree`, `75 dc_attached`, `75 dc_equivalent`, `75 same_scene_objects`, `75 scene_continuity`, `0 MISSING_GOAL` | `75 SERVED`, `75 answers_agree`, `75 dc_attached`, `75 dc_equivalent`, `75 same_scene_objects`, `75 scene_continuity`, `0 MISSING_GOAL` | Parity preserved cleanly (`75/75`) |
| `p11_gold_negative` | `25` | `25 REFUSED`, `25 answers_agree`, `25 same_scene_objects`, `0 MISSING_GOAL` | `25 REFUSED`, `25 answers_agree`, `25 same_scene_objects`, `0 MISSING_GOAL` | Safe refusal parity (`25/25`) |
| `p12_live_self_generated_served` | `10` | `9 SERVED`, `1 REFUSED`, `10 answers_agree`, `9 dc_attached`, `9 dc_equivalent`, `10 same_scene_objects`, `9 scene_continuity`, `0 MISSING_GOAL` | `9 SERVED`, `1 REFUSED`, `10 answers_agree`, `9 dc_attached`, `9 dc_equivalent`, `10 same_scene_objects`, `9 scene_continuity`, `0 MISSING_GOAL` | `P12L-PAR-01..04`, `SLM-03/04/08/09`, `CON-02` all attached & equivalent; `P12L-SLM-01` refused on uncached re-extraction variance in both SS1 & SS2 (`same_kernel_answers = true`) |
| `midpoint_7_plus_p12_m01` | `8` | `8 SERVED` (Kernel), `8 same_scene_objects`, `8 scene_continuity`, `0 dc_attached`, `8 MISSING_GOAL` | `8 SERVED` (Kernel), `8 same_scene_objects`, `8 scene_continuity`, `0 dc_attached`, `8 MISSING_GOAL` | Reproduces cleanly on latest verified `9a7c73c5e` |

---

## 3. Formal Integrated Handoff & Blocker Register

### Handoff 1 (`SS2-BRIDGE-01`): `MISSING_GOAL` on `highlight_geometry` / `midpoint_construction`
- **Severity:** Contract / Integration Gap (Confirmed across `fc9a4bf662` and `9a7c73c5e`).
- **Evidence:** `inputs/ss2_midpoint_missing_goal_fixtures.json` (`7` historical `P8L/P10H midpoint_construction` cases + `P12D-M01_midpoint_only_with_len`). Exact Kernel serves `8/8` (`same_scene_objects = 8`, `scene_continuity = 8`) with `simulation_goals: ["highlight_geometry"]`, while SS2 `construction/bridge.py:1061` raises `MISSING_GOAL` on `8/8` (`dc_attached = 0`).
- **Required Action (SS2 / Integrated):** Add `GoalSpec` mapping + operator lowering for standalone `highlight_geometry` / `midpoint_construction` (and evaluate common-perpendicular construction `WSC-G3-04` without requiring a numeric distance question).

### Handoff 2 (`HTTP-STUDENT-01`): Live Student Numeric Answer Disclosure (`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER`)
- **Severity:** **RELEASE BLOCKER** (Fails Product Simulation-First Mandate & Gate 7 disclosure audit).
- **Evidence (`STUDENT_ANSWER_DISCLOSURE_AUDIT.json`, `REAL_OUTPUT_QUALIFICATION.json`):**
  - On `POST /api/analyze` with `student` role, `9/10` served live positive cases returned numeric answers to the browser (`P12L-CON-02` only avoided disclosure because `intersection_line` has no numeric goal).
  - Leaked channels: `route_d.answers`, `route_d.answer_exact`, `scene3d.objects['kq_*']`, `FINAL_RESULT` steps / readouts, and `local_ai_ux` messages naming exact solutions.
  - Cross-role cache collision confirmed live (`_cache_lookup` keys only on `(cache_key, policy_version)` without role scoping: `student` miss -> `teacher` hit on identical row).
  - `/api/shares` inherits raw `analyze` payload without student redaction, and `/api/diagnostics/runtime` + `/api/diagnostics/semantic` both returned HTTP `200` to `student`.
  - SS2 already implements `student-construction-bundle/1` (`presentation_adapter.py:2374`), which is not yet integrated into SS1 / `backend/app/main.py`.
- **Required Action (Integrated SS1+SS2):** Enforce `student-construction-bundle/1` post-cache role projection on `/api/analyze`, `/api/shares`, and `/api/history`, segregate or post-project cached payloads so Teacher/Admin roles remain intact, keep Exact Kernel internal verification active server-side, and restrict diagnostics endpoints by role.

### Handoff 3 (`KERNEL-ADAPTER4-01`): `ADAPTER4_CUBE_SECTION_PREVIEW_INVALID` on `P12L-REC-02`
- **Severity:** High (Blocks valid prism/cube section rendering despite Exact Kernel success).
- **Evidence (`REAL_OUTPUT_QUALIFICATION.json`, `backend/app/ai/adapter4_route.py`):**
  - On `P12L-REC-02` (cube/prism section area), Exact Kernel solved `kq.answers = {'q1': '18a²'}` and returned a valid scene, yet `adapter4_route._validate_sections` rejected the autogenerated kernel boundary point ID (`section:td_sec:point:on:khoi_PQRS_P_primeQ_primeR_primeS_prime::edge:Q_prime-R_prime`) because `"_prime" in label`, turning a solved problem into `REFUSED (PREVIEW_RESULT_INVALID)`.
- **Required Action:** Update `adapter4_route._validate_sections` rule to allow kernel-generated primed vertex tokens (`_prime` inside canonical section boundary IDs) without relaxing fabrication checks on arbitrary non-grounded labels, then rebuild cache/golden verification under a dedicated integration task.

### Handoff 4 (`WSC-ILLUSTRATIVE-01`): Unitless & Construction-Only Illustrative Geometries
- **Severity:** Medium / Product Coverage Expansion (`QUALIFY_WITHOUT_NUMERIC_ANSWERS.json`).
- **Evidence:** On 12 Workstream C probes, `2/12` served (`WSC-G1-01` concrete numeric; `WSC-G2-02` `SIMILARITY_SCALE_ILLUSTRATIVE` angle on unitless cube), `2/2` Group 4 negatives safely refused (`0` fabricated facts), and `8/9` Group 2/3 construction/illustrative problems without numeric dimensions were refused (`MISSING_DIMENSION`, `AMBIGUOUS_FACT`, `WIRE_V2_REJECTED`).
- **Required Action:** Once Owner approves contract/kernel extensions beyond current strict numeric closure, coordinate `SS1` intent markers (`simulation_intent` / illustrative scale policy) with `SS2` canonical representative dimensions for construction-only / under-parameterized geometric exploration (cuboid section `G2-01`, unitless skew-line distance `G2-03`, bare midpoint segment `G2-04`, common perpendicular `G3-04`, qualitative angles `G3-03/G3-05`).

### Handoff 5 (`CONTRACT-C1-C5` & `SS1-M1-SLM`): Extraction & Kernel Scope Boundaries
1. **SS1 SLM Extraction Defects on Unseen Live Prompts (`7/20` failures in Gate 1):**
   - `P12L-SLM-02` (`right_polygon`), `P12L-SLM-05` (3-ref triangle on 4-ref base), `P12L-SLM-06` (duplicate `'sec'`), `P12L-CON-03` (false `u1` on `D'`), `P12L-CON-04` (hallucinated `'SDRACT'`) -> `WIRE_V2_REJECTED`.
   - `P12L-SLM-10` -> `SOURCE_OBJECT_MISMATCH`.
   - `P12L-CON-01` (hallucinated curved solid on pure-polyhedron construction) -> `BRIDGE_UNSUPPORTED_CURVED_COMPOSITE`.
   - Note: Grammar (`r2` GBNF), wire repair/validation, and targeted SLM corrective training on multi-solid / construction-only / prism / section prompts are required before re-evaluating Model 1 promotion.
2. **Locked Kernel / Contract Boundaries (`2/20` failures in Gate 1):**
   - `P12L-SLM-07`: `CONTRACT_C1_UNNAMED_CURVED_SOLIDS` (`BRIDGE_UNSUPPORTED_CURVED`).
   - `P12L-REC-01`: `CONDITIONAL_CLAUSE` (`"Giả sử..."` intentionally rejected by Source Gate; clarifies semantic boundary if future conditional parameterization is desired).
