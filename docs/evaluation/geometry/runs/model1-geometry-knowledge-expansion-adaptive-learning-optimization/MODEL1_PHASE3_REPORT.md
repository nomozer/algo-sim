# Model 1 Phase 3 Technical Report — Geometry Knowledge Expansion, Adaptive Learning & Inference Optimization

- **Campaign:** SESSION 1 — MODEL 1 GEOMETRY KNOWLEDGE EXPANSION, ADAPTIVE LEARNING & INFERENCE OPTIMIZATION — PHASE 3
- **Run ID:** `model1-geometry-knowledge-expansion-adaptive-learning-optimization`
- **Branch / Worktree:** `feat/model1-development-optimization` (`.superpowers/worktrees/model1-development-optimization`)
- **Base Phase 2 Commit:** `9a7fa854978cf1dd5d4150bd39315b1e4947e19a`
- **External AI Calls / Spend:** `0` calls / `$0.00` (`ALLOW_LIVE_AI=0`, `GEMINI_API_KEY=""`, `ALGOSIM_DISABLE_DOTENV=1`)

---

## 1. Acceptance Classification (Honest Four-Tier Status)

| Acceptance Tier | Status | Scope & Caveat |
|---|---|---|
| **Development acceptance** | `PASS` | All Phase 1/2/3 tests, cache isolation checks, lifecycle validation, and 6-arm comparative suites pass on `feat/model1-development-optimization`. |
| **Capability acceptance** | `PASS_WITH_CONTRACT_BOUNDARIES` | Capability matrix expanded from `34/51` to `45/51` (`+11`, `0` regressions); single-shot `Phase3-Capability-Holdout-88` rose from `64/88` (`P2-C`) to `83/88` (`P3-L`, `0` wrong-served). Contract-gated items remain honestly refused (`WAITING_SS2_CONTRACT` / `NOT_SUPPORTED`). |
| **Model promotion acceptance** | `PENDING_OWNER_REVIEW` | `P3-C` selects `P3-L` (`qwen3-0.6b-axo-v10r-q4_k_m`, `p3`, `p3_expansion=1`, `compact_tuple_v10`) as opt-in candidate; `AxoV9` (`active_model.json`) stays active primary and Original `AxoV10` stays preserved until Owner Review. `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`. |
| **Integrated release acceptance** | `BLOCKED_PENDING_SS2_COORDINATED_FREEZE` | Candidate 166 (`EVALUATION_CANDIDATE.json`, `161` files) remains frozen and verified; no Candidate 167 created, no merge to `main`, no push, no SS2 edits (`backend/app/simulation/**` untouched). |

> **Honesty Guardrails:** `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`. No automated artifact asserts `APPROVED_BY_USER`.

---

## 2. Geometry Capability Expansion Report

All 51 capability probes from `GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json` (comparing pre-Phase-3 `ss1_routed` baseline `34/51` against Phase 3 `45/51` under `LOCAL_SLM_P3_EXPANSION=1`, `LOCAL_SLM_RUNTIME_PROFILE=p3`, zero regressions):

| Capability | Before | After | SS1 Extraction | Contract | SS2 Execution | Verdict |
|---|---|---|---|---|---|---|
| `ENT_PYRAMID`: General pyramid S.ABC / S.ABCD | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `ENT_REGULAR_PYRAMID`: Regular pyramid (tam giác đều / tứ giác đều) | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `ENT_TETRAHEDRON`: General & regular tetrahedron | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `ENT_RIGHT_PRISM`: Right / regular prism | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `ENT_OBLIQUE_PRISM`: Oblique prism | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ABSENT | IMPROVED_EXISTING |
| `ENT_CUBE`: Cube (hình lập phương) | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `ENT_RECT_BOX`: Rectangular box (hình hộp chữ nhật) | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `ENT_CYLINDER_NAMED`: Cylinder (named (T) / OO') | REFUSED | SERVED | ok=False (curved lowering; SERVED) | TypedFactNext /2 + Kernel SERVED | ABSENT | NEWLY_SUPPORTED |
| `ENT_CYLINDER_UNNAMED`: Cylinder (unnamed standalone) | REFUSED | REFUSED | ok=False (OUT_OF_SCOPE) | Bridge requires named solid | NOT_SERVED | NOT_SUPPORTED |
| `ENT_CONE_NAMED`: Cone (named (N) / đỉnh S tâm O) | REFUSED | SERVED | ok=False (curved lowering; SERVED) | TypedFactNext /2 + Kernel SERVED | ABSENT | NEWLY_SUPPORTED |
| `ENT_CONE_UNNAMED`: Cone (unnamed standalone) | REFUSED | REFUSED | ok=False (OUT_OF_SCOPE) | Bridge requires named solid | NOT_SERVED | NOT_SUPPORTED |
| `ENT_SPHERE_NAMED`: Sphere (named (S) / tâm O) | REFUSED | SERVED | ok=False (curved lowering; SERVED) | TypedFactNext /2 + Kernel SERVED | ABSENT | NEWLY_SUPPORTED |
| `ENT_SPHERE_UNNAMED`: Sphere (unnamed standalone) | REFUSED | REFUSED | ok=False (OUT_OF_SCOPE) | Bridge requires named solid | NOT_SERVED | NOT_SUPPORTED |
| `ENT_CONE_FRUSTUM`: Standalone cone frustum (hình nón cụt) | REFUSED | REFUSED | ok=False (OUT_OF_SCOPE) | Out of scope without full cone | NOT_SERVED | IMPROVED_EXISTING |
| `ENT_PYRAMID_FRUSTUM`: Pyramid frustum (hình chóp cụt) | REFUSED | REFUSED | ok=False (OUT_OF_SCOPE) | NO_ORACLE_CONTRACT | NO_ORACLE_CONTRACT | NOT_SUPPORTED |
| `ENT_HOSTED_CIRCUM_SPHERE`: Hosted circumscribed sphere | SERVED | SERVED | ok=False (hosted lowering; SERVED) | TypedFactNext /2 + Kernel SERVED | ATTACHED | IMPROVED_EXISTING |
| `ENT_HOSTED_INSCRIBED_SPHERE`: Hosted inscribed sphere (polyhedron) | SERVED | SERVED | ok=False (hosted lowering; SERVED) | TypedFactNext /2 + Kernel SERVED | ABSENT | IMPROVED_EXISTING |
| `ENT_MULTI_SOLID`: Derived sub-solid sharing host vertices | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 + Kernel SERVED | ABSENT | IMPROVED_EXISTING |
| `BASE_RIGHT_TRAPEZOID`: Right / isosceles / general trapezoid base | REFUSED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 + Kernel SERVED | ATTACHED | NEWLY_SUPPORTED |
| `BASE_RHOMBUS`: Rhombus & parallelogram base | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `BASE_PARALLELOGRAM`: Parallelogram base | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `BASE_ISOSCELES_TRAPEZOID`: Isosceles trapezoid base | SERVED | SERVED | ok=False (parser lowering; SERVED) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `QTY_DIHEDRAL`: Dihedral angle [P, XY, Q] | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `QTY_FACE_AREA`: Face area & solid volume premise | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `QTY_SOLID_VOLUME`: Solid volume premise (V = val) | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `QTY_HEIGHT_STANDALONE`: Standalone solid height premise | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `QTY_SEGMENT_RATIO`: Segment ratio premise (SA / AB = k) | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 + Kernel SERVED | ABSENT | IMPROVED_EXISTING |
| `QTY_CURVED_SLANT_AND_APEX_ANGLE`: Curved solid diameter / slant height / apex angle | REFUSED | REFUSED | ok=False (OUT_OF_SCOPE) | NO_ORACLE_CONTRACT | NO_ORACLE_CONTRACT | NOT_SUPPORTED |
| `REL_POINT_REFLECTION`: Point reflection (đối xứng qua điểm) | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `REL_ORTHO_PROJ_LINE`: Orthogonal projection onto line | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `REL_ORTHOCENTER_DESC`: Triangle orthocenter / circumcenter (named & described) | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `REL_TANGENT_STANDALONE`: Sphere tangent to plane (underdetermined standalone) | REFUSED | REFUSED | ok=False (AMBIGUOUS_FACT) | Fail-closed refusal verified | NOT_SERVED | IMPROVED_EXISTING |
| `REL_TANGENT_AT_POINT`: Sphere tangent_to plane with named center & contact point | REFUSED | REFUSED | ok=False (BRIDGE_UNSUPPORTED_CURVED_COMPOSITE) | Curved bridge unsupported | NOT_SERVED | NOT_SUPPORTED |
| `SEC_POLY_PAR_PLANE`: Polyhedral plane section (through point \|\| plane) | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `SEC_CURVED_AXIAL`: Curved axial section (cylinder/cone) | REFUSED | SERVED | ok=False (curved lowering; SERVED) | TypedFactNext /2 + Kernel SERVED | ABSENT | NEWLY_SUPPORTED |
| `SEC_CONE_RATIO_SUBSOLID`: Curved section at ratio + volume_ratio / residual_volume | REFUSED | SERVED | ok=False (curved lowering; SERVED) | TypedFactNext /2 + Kernel SERVED | ABSENT | NEWLY_SUPPORTED |
| `SEC_SPHERE_AT_DIST`: Sphere plane section (`at_distance_from_center`) | REFUSED | SERVED | ok=False (curved lowering; SERVED) | TypedFactNext /2 + Kernel SERVED | ABSENT | NEWLY_SUPPORTED |
| `SEC_INTERSECTION_LINE`: Construct intersection line of two planes | REFUSED | SERVED | ok=False (parser lowering; SERVED) | TypedFactNext /2 | ATTACHED | NEWLY_SUPPORTED |
| `GOAL_DIST_LINE_PLANE`: Distance between line and plane | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `GOAL_DIST_PLANES`: Distance between parallel planes | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `GOAL_LENGTH_RATIO`: Length ratio & polygon area ratio goals | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 + Kernel SERVED | ABSENT | IMPROVED_EXISTING |
| `GOAL_MULTI_3`: Multi-goal extraction (2-3 goals in one prompt) | SERVED | SERVED | ok=False (multi-clause lowering; SERVED) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `GOAL_ANGLE_TRIG_COS`: Trigonometric angle goal wrapper | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `SEC_SPHERE_THROUGH_CENTER`: Sphere section through center (`through_center`) | REFUSED | SERVED | ok=False (curved lowering; SERVED) | TypedFactNext /2 + Kernel SERVED | ABSENT | NEWLY_SUPPORTED |
| `SEC_POLY_PERP_LINE`: Polyhedral plane section (through point ⊥ line) | SERVED | SERVED | ok=True (LOCAL_DETERMINISTIC_HYBRID) | TypedFactNext /2 | ATTACHED | IMPROVED_EXISTING |
| `GOAL_RESIDUAL_VOLUME`: Residual volume after section cut (partial frustum) | REFUSED | SERVED | ok=False (curved lowering; SERVED) | TypedFactNext /2 + Kernel SERVED | ABSENT | NEWLY_SUPPORTED |
| `SEC_CURVED_PARALLEL_DIST`: Curved section parallel to base at distance | REFUSED | SERVED | ok=False (curved lowering; SERVED) | TypedFactNext /2 + Kernel SERVED | ABSENT | NEWLY_SUPPORTED |
| `CONT_SA_DAY_PARENS_SOURCE_GATE`: Source Gate phrase `'vuông góc với đáy (ABC)'` | SERVED | SERVED | ok=True (normalized SERVED; raw gold REFUSED) | Registry `_C_VUONG` L1842 gap | NOT_SERVED | WAITING_SS2_CONTRACT |
| `SEC_OBLIQUE_ELLIPSE_REFUSAL`: Oblique elliptical curved section refusal | REFUSED | REFUSED | ok=False (OUT_OF_SCOPE) | NO_ORACLE_CONTRACT | NO_ORACLE_CONTRACT | NOT_SUPPORTED |
| `GOAL_PROOF_REFUSAL`: Pure proof goal honest refusal | REFUSED | REFUSED | ok=False (OUT_OF_SCOPE) | NO_ORACLE_CONTRACT | NO_ORACLE_CONTRACT | NOT_SUPPORTED |
| `CONT_KHI_BIET_SOURCE_GATE`: Source Gate conditional phrase `'khi biết'` | REFUSED | REFUSED | ok=True (`CONDITIONAL_CLAUSE`) | Registry conditional gate | NOT_SERVED | IMPROVED_EXISTING |

**Summary:** `34/51 -> 45/51` (`+11` `NEWLY_SUPPORTED`: `3` named curved solids, `1` right-trapezoid base, `5` curved/sphere sections & intersection line, `2` residual/parallel curved goals; `ss2_attached=25/43` kernel-served probes; `0` regressions).

---

## 3. Final 6-Arm Comparative Evaluation & Selection (`P3-C -> P3-L`)

- **Gate Verdicts vs `P2-C` (`MODEL1_PHASE3_EXPERIMENT_RESULTS.json`):**
  - `P2-T` (Original `AxoV10`): **FAILED** (`regression:LFCA-120:162<163 [P3M01 REFUSED SOURCE_PREMISE_UNREAD]`, `regression:LFCA-80:103<104 [P4N13 REFUSED SOURCE_PREMISE_UNREAD]`, `regression:Fresh-Holdout-72:38<39`).
  - `P3-K` (`AxoV9`, `p2`, `p3_expansion=1`), `P3-R` (`AxoV9`, `p3`, `p3_expansion=1`), and **`P3-L` (`AxoV10-R`, `p3`, `p3_expansion=1`, `compact_tuple_v10`)**: **ALL PASSED** (`0` mandatory regressions, `0` net `wrong_served`, `0` new `IP3-41` hallucinations, `0` `Phase3-Capability-Holdout-88` wrong-served, `0` isolated `M1GI-64` end-to-end negative wrong-served).
- **Mandatory Zero-Regression Suites (`P3-L` & `P3-R` vs `P2-C`):**
  - `D-144`: `144/144` (`0` ws)
  - `lfa_nf_12`: `12/12` (`0` ws)
  - `Prospective-28`: `28/28` (`0` ws)
  - `SLM_V9_UNSEEN_40_STRATIFIED`: `40/40` (`0` ws)
  - `SLM_V9_UNSEEN_110_REMAINDER`: `109/110` (`0` ws)
  - `LFCA-120`: `163/164` (`0` ws, `1` adjudicated fixed `Z3C04`)
  - `LFCA-80`: `104/104` (`0` ws)
  - `IP-3_188`: `187/188` (`0` ws, `1` adjudicated fixed `IP3NM11`)
  - `Model1-Gen-Invariance-64`: `64/64` (`50/50` pos, `14/14` neg, `0` ws)
  - `Stress_11_Clauses`: `3/3` (`0` ws)
  - *(Reference non-gating `Prospective-75_text`: `24/54` identical across `P2-C`, `P2-T`, `P3-R`, `P3-L`).*
- **Trade-off Transparency (`P3-L` vs `P3-R`):**
  - `P3-L` won on primary Phase 3 ranking (`Phase3-Capability-Holdout-88`: `83/88` vs `P3-R 82/88` via `PH3_27`, and `30.5%`–`38.0%` faster SLM latency + `40%` lower Linux CPU/req).
  - `P3-R` scored `65/72` on `Fresh-Holdout-72` while `P3-L` scored `63/72` (`P3-L` fail-closed refused `FH_05` [`MISSING_DIMENSION`] and `FH_32` [`UNGROUNDED_VALUE`]; `0` wrong-served difference). On `IP3-41`, both `P3-R` and `P3-L` scored `40/41` (`P2-C`/`P2-T`: `41/41`).

| Metric | Phase 2 P2-C | Original AxoV10 | Phase 3 Selected | Delta | Verdict |
|---|---|---|---|---|---|
| Geometry entity coverage | 12/18 matrix (`66.7%`); Phase3-88 curved 0/14 | 12/18 matrix (`p3_expansion=0`); Phase3-88 curved 0/14 | 15/18 matrix (`83.3%`); Phase3-88 curved 14/14, hosted spheres 7/8 | +3 matrix entity probes; +14/14 curved on Phase3-88 | IMPROVED |
| Quantity coverage | 5/6 matrix (`83.3%`) | 5/6 matrix (failed `P3M01`/`P4N13` in LFCA) | 5/6 matrix (`243` V11 quantity rows; `QTY_CURVED_SLANT_AND_APEX_ANGLE` contract-gated) | 0/6 regression vs P2-C; fixed V10 LFCA drops | PRESERVED_AT_CONTRACT_BOUNDARY |
| Relation coverage | 4/5 relation + 3/4 base_shape; Phase3-88 rel/sec 10/12 | 4/5 relation; Phase3-88 rel/sec 10/12 | 4/5 relation + 4/4 base_shape (`BASE_RIGHT_TRAPEZOID`); Phase3-88 rel/sec 11/12 | +1 base_shape +1 Phase3-88 rel/sec | IMPROVED |
| Goal coverage | 5/6 goal + 2/8 section; Phase3-88 goals 17/20 | 5/6 goal; Phase3-88 goals 17/20 | 6/6 goal + 8/8 section (`SEC_*`, `GOAL_RESIDUAL_VOLUME`); Phase3-88 goals 18/20 | +7 goal/section matrix probes; +1 Phase3-88 goal | IMPROVED |
| Strict semantic F1 | 0.9675 (`IP3-41`); 0.8776 (`val_v11`) | 0.9675 (`IP3-41`); 0.9780 (`val_v11`) | 0.9594 (`IP3-41`, P3-R 0.9640); 1.0000 (`val_v11`) | -0.0081 on `IP3-41`; +0.1224 vs P2-C on `val_v11` | PASS_COMPACT_TRADE_OFF |
| Entailed semantic F1 | 1.0000 (`IP3-41`); 0.8776 (`val_v11`) | 1.0000 (`IP3-41`); 0.9780 (`val_v11`) | 0.9919 (`IP3-41`); 1.0000 (`val_v11`) | -0.0081 on `IP3-41`; +0.1224 vs P2-C on `val_v11` | PASS_COMPACT_TRADE_OFF |
| Isolated SLM Source Gate | 47/50 (`M1GI`); 41/41 (`IP3-41`); 58/67 (`val_v11`) | 48/50 (`M1GI`); 41/41 (`IP3-41`); 63/67 (`val_v11`) | 47/50 (`M1GI`); 40/41 (`IP3-41`); 67/67 (`val_v11`) | Equal on `M1GI`; -1 `IP3-41`; +9/67 on `val_v11` | PASS |
| M1GI regression | 64/64 routed (`14/14` neg, `0` ws) | 64/64 routed (`14/14` neg, `0` ws) | 64/64 routed (`14/14` e2e neg, `0` ws) | 0 regression across all 64 cases | PASS |
| Fresh-72 regression | 39/72 (`24/56` pos, `15/16` neg, `1` ws `FH_62`) | 38/72 (**FAILED** `38<39`) | 63/72 (`48/56` pos, `15/16` neg, `1` ws `FH_62`; P3-R 65/72) | +24/72 (+33.3 pts vs P2-C); +25/72 vs P2-T | IMPROVED |
| New independent internal holdout | 64/88 (`40/64` pos, `24/24` neg, `0` ws; `H-1` = NOT_MEASURED) | 65/88 (`41/64` pos, `24/24` neg, `0` ws) | 83/88 (`59/64` pos, `24/24` neg, `0` ws; beats P3-R 82/88) | +19/88 (+21.6 pts vs P2-C); +18/88 vs P2-T | IMPROVED |
| Wrong served | 0 mandatory / 0 Phase3-88 (`1` `FH_62` gold defect) | 0 mandatory / 0 Phase3-88 (`1` `FH_62`; failed positive gates) | 0 mandatory / 0 Phase3-88 (`1` `FH_62` gold defect) | 0 net new wrong-served | PASS |
| Observed corrective experiences | 23 (`datasets_v10`, 408 total rows) | 23 (`datasets_v10`) | 33 (`datasets_v11`, +10 newly harvested, 434 total rows) | +10 observed experiences (+43.5%); 0/11 quarantined promoted | IMPROVED |
| Model weights selected | `qwen3-0.6b-axo-v9-q4_k_m` (`AxoV9`) | `qwen3-0.6b-axo-v10-q4_k_m` (held back) | `qwen3-0.6b-axo-v10r-q4_k_m` (`AxoV10-R` opt-in; `AxoV9` stays active primary) | LoRA r=16 on `datasets_v11` (`best_epoch=2`, `val_loss=0.0160`) | SELECTED_CANDIDATE |
| Inference p50 | 6456.77 ms (Win common n=23) / 3308.81 ms (`IP3-41`) | 4510.70 ms (Win n=23) / 2265.01 ms (`IP3-41`) | 4000.35 ms (Win n=23) / 2299.99 ms (`IP3-41`) | -2456.42 ms (-38.0% Win) / -1008.82 ms (-30.5% `IP3-41`) | IMPROVED |
| Inference p95 | 6744.89 ms (Win common n=23) / 3863.68 ms (`IP3-41`) | 5196.52 ms (Win n=23) / 2602.79 ms (`IP3-41`) | 4210.26 ms (Win n=23) / 2704.37 ms (`IP3-41`) | -2534.63 ms (-37.6% Win) / -1159.31 ms (-30.0% `IP3-41`) | IMPROVED |
| Output tokens | 123.2 (Win `slm_24`) / 93.9 (`val_v11`) | 87.0 (Win) / 67.8 (`val_v11`) | 88.0 (Win `slm_24`) / 72.5 (`val_v11`) | -35.2 tokens (-28.6% Win) vs P2-C | IMPROVED |
| Linux Model1+DC p95 | 6192.00 ms (`n=23/24` common; p50=5812.50 ms) | Not measured in Phase 3 Linux (P3-R=5661.59 ms) | 3705.82 ms (`n=23/24` common; p50=3422.84 ms) | -2486.18 ms (-40.2% vs P2-C) | IMPROVED |
| Successful SLM throughput | 13.76 req/min (`c=4`, 0 503/504) | 20.28 req/min (`c=4`, 0 503/504) | 22.86 req/min (`c=4`, 0 503/504) | +9.10 req/min (+66.1% vs P2-C) | IMPROVED |
| Queue waiting | `c=4` p50=10208.94 ms / p95=15770.55 ms | `c=4` p50=8977.86 ms / p95=9687.75 ms | `c=4` p50=7998.52 ms / p95=8519.59 ms | -2210.42 ms p50 (-21.7%) / -7250.96 ms p95 (-46.0%) | IMPROVED |
| CPU time/request | 36110.42 ms (Win) / 20415.00 ms (Linux) | 26352.08 ms (Win) / NA (Linux) | 23388.75 ms (Win) / 12241.25 ms (Linux) | -35.2% Win / -40.0% Linux vs P2-C | IMPROVED |
| Peak RAM | 1088.50 MiB (Win TreeSampler) / 1225.04 MiB (Linux cgroup) | 1199.30 MiB (Win TreeSampler) | 1179.60 MiB (Win TreeSampler) / 1171.43 MiB (Linux cgroup) | +91.10 MiB Win / **-53.61 MiB (-4.4%) Linux cgroup** (`ctx=1536`) | IMPROVED_LINUX_BOUNDED |
| Model size | 396,704,736 B (378.33 MiB Q4_K_M) | 396,704,736 B (378.33 MiB Q4_K_M) | 396,704,704 B (378.33 MiB Q4_K_M) | -32 B (~0%) | PRESERVED |

---

## 4. `Fresh-Holdout-72` 34-Failure Attribution & `AxoV10` Regression Closure

1. **`Fresh-Holdout-72` 34 Phase 2 Failure Attribution (Verified Live Across Arms):**
   - **Deterministic SS1 Phase 3 (`P3-K` / `P3-R` / `P3-L`):** `26/34` (`P2-C 39/72 -> P3-K/P3-R 65/72`) resolved via Phase 3 deterministic expansion (plus `FH_07` solved via SLM tier in BOTH `P3-R` and `P3-L`, while `P3-R` vs `P3-L` differed by `FH_05`/`FH_32` where `P3-L` fail-closed refused `MISSING_DIMENSION`/`UNGROUNDED_VALUE`, giving `P3-L = 63/72` net `+24/72`).
   - **Remaining Unsolved SLM-Tier Positives (`3/34`):** `FH_11` (`SOURCE_OBJECT_MISMATCH`), `FH_13` (`UNGROUNDED_VALUE`), `FH_14` (`SOURCE_OBJECT_MISMATCH`) — all fail-closed cleanly, `0` hallucinated `wrong_served`.
   - **Shared Contract (`1/34`):** `FH_56` (`CONDITIONAL_CLAUSE`, `"khi biết"`, requires coordinated SS1+SS2 Source Gate update).
   - **Adjudicated Gold Label Defect (`1/34`):** `FH_62` (`SERVED` `3a√3/2` on all arms — mathematically certified height-invariant in `FH_62_ADJUDICATION.json`; frozen Phase 2 holdout kept unmutated).
2. **`AxoV10` (`P2-T`) Regressions & `AxoV10-R` Remediation (`datasets_v11`):**
   - Original `AxoV10` (`P2-T`) failed mandatory gates due to `LFCA-120` `P3M01` (`SOURCE_PREMISE_UNREAD`), `LFCA-80` `P4N13` (`SOURCE_PREMISE_UNREAD`), and `Fresh-Holdout-72` (`38<39`).
   - `datasets_v11` (`434` rows: `345` train, `89` val, `64` families, `134` split groups, `0` holdout leakage across 21 suites, `0/11` quarantined records promoted) added `+10` newly harvested `OBSERVED_MODEL_FAILURE` rows (`AxoV10`+`AxoV9`) and `+23` verified Phase 3 synthetic rows.
   - `AxoV10-R` training (LoRA `r=16`, `torch.float32`, masked `lm_head`, gradient checkpointing, GTX 1650 `3053.6 MiB` peak VRAM, full `trainer_state.pt` saved) reached `best_epoch=2`, `val_loss=0.0160`, scored `67/67 (100%)` pos & `22/22 (100%)` end-to-end neg on `val_v11`, and eliminated every mandatory LFCA regression (`LFCA-120 163/164`, `LFCA-80 104/104`). Note: on `val_v11` and `M1GI-64` isolated, evaluating negative safety purely at `ext.ok` misses cases where the model accurately emits unresolved tags `"u": [[cid, "ambig"|"contra"]]` that `run_hybrid_offline` then cleanly refuses (`22/22` and `14/14` e2e refusals, `0 wrong_served`).

---

## 5. Adaptive Inference, Concurrency & Resource Efficiency (`MODEL1_PHASE3_RUNTIME_BENCHMARK.json`)

- **Separated Workloads:** Cold start, warm start, parser-only fast path (`32`), genuine SLM cold cache (`24`, with common-success `n=23` separated from coverage), prompt-cache warm (`16`), extraction cache hit (`16`), SQLite `/api/analyze` simulation cache hit (`16`), mixed realistic traffic (`c=1,4`), and SLM-only concurrency sweep (`c=1,2,4,8` × 3 reps) excluding `503`/`504` from served throughput/latency.
- **Adaptive Ctx & HTTP 400 Overflow (`p3`):** `P3_ADAPTIVE_CTX_LADDER=(1536, 2048, 3072)` and `P3_ADAPTIVE_N_PREDICT_LADDER=(192, 256, 384, 512)`. Verified live on `P3-R` & `P3-L`: oversized payload at `ctx=1536` raises `LOCAL_SLM_CONTEXT_OVERFLOW` (`status_code=422`), steps cleanly to `3072` (`step_up_active_ctx=3072`), and normal extraction recovers immediately (`post_overflow_normal_extraction_ok=true`).
- **Overload Admission (`P3-L`):** Under tight deadline with 10 concurrent SLM workers: `completed_ok=1`, `rejected_503_local_slm_busy=8`, `rejected_504_local_slm_timeout=1`, `post_overload_recovery_ok=true`.
- **Linux `4c/4g --network none` (`Docker 29.9.2 linux`):** All three arms (`P2-C`, `P3-R`, `P3-L`) matched at `23/24` served & `dc_attached=23/24` after the `# 2e` right-trapezoid fix (`PROMPT_19` `SERVED` across all arms); `P3-L` reduced common-success p95 by `-40.2%` (`6192.00 ms -> 3705.82 ms`), CPU/req by `-40.0%` (`20415.0 ms -> 12241.25 ms`), and cgroup peak RAM by `-53.61 MiB` (`1225.04 MiB -> 1171.43 MiB`).

---

## 6. Completion Contract (28 Mandatory Flags)

| Flag | Status | Evidence |
|---|---|---|
| `PHASE2_BASELINE_RECONCILED` | `PASS` | `P2-C` reconciled against Phase 3 comparator (`MODEL1_PHASE3_EXPERIMENT_RESULTS.json`) |
| `RUNTIME_IDENTITY_RESOLVED` | `PASS` | `backend/cache_identity.lock.json` (`ecde6975300fcb3d...`), `EXPERIMENTAL_CANDIDATE_IDENTITY.json` |
| `GEOMETRY_CAPABILITY_INVENTORY_COMPLETE` | `PASS` | 51-probe matrix (`GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json`) |
| `GEOMETRY_SEMANTIC_COVERAGE_EXPANDED` | `PASS` | `34/51 -> 45/51` matrix (`0` regressions); `Phase3-88` `64/88 -> 83/88` |
| `GEOMETRY_ENTITY_COVERAGE_EVALUATED` | `PASS` | Entity group `12/18 -> 15/18`; curved solids `14/14` in `Phase3-88` |
| `GEOMETRY_QUANTITY_COVERAGE_EVALUATED` | `PASS` | Quantity group `5/6`; `243` `datasets_v11` quantity rows |
| `GEOMETRY_RELATION_COVERAGE_EVALUATED` | `PASS` | Relation `4/5`, `BASE_RIGHT_TRAPEZOID` (`SERVED`), `Phase3-88` rel/sec `11/12` |
| `GEOMETRY_GOAL_COVERAGE_EVALUATED` | `PASS` | Goal `5/6 -> 6/6`, Section `2/8 -> 8/8`, `dist_line_plane`/`dist_planes` quote fix |
| `FRESH72_FAILURES_ATTRIBUTED` | `PASS` | `P3-K/R` `65/72`, `P3-L` `63/72`, `FH_07` solved, `FH_56` contract, `FH_62` in `FH_62_ADJUDICATION.json` |
| `WRONG_SERVED_CLOSURE_VERIFIED` | `PASS` | `0` net new wrong-served across all 12 benchmark & holdout suites |
| `NEW_HOLDOUT_EVALUATED` | `PASS` | Single-shot locked `Phase3-Capability-Holdout-88` (`sha256` verified before & after) |
| `CAPABILITY_DRIVEN_DATASET_DEVELOPED` | `PASS` | `datasets_v11` (`434` rows, `0` leakage, `MODEL1_DATASET_V11_MANIFEST.json`) |
| `CORRECTIVE_LEARNING_IMPROVED` | `PASS` | 7-class Phase 3 lifecycle, `+10` observed failures, `0/11` quarantined promoted |
| `AXOV10_REGRESSIONS_ATTRIBUTED` | `PASS` | `P2-T` failures (`P3M01`, `P4N13`, `Fresh-72`) attributed & closed by `AxoV10-R` |
| `MODEL_TRAINING_DECISION_EVIDENCE_BACKED` | `PASS` | `AxoV10-R` GTX 1650 `val_v11` (`67/67`, `1.0` F1) + `MODEL1_DATASET_AND_LEARNING_REPORT.json` |
| `MODEL_SELECTION_EVIDENCE_BACKED` | `PASS` | `P3-C -> P3-L` selected by hard promotion gates (`MODEL1_PHASE3_COMPARISON.json`) |
| `ADAPTIVE_INFERENCE_EVALUATED` | `PASS` | `p3` adaptive `1536->2048->3072` & live HTTP 400 overflow verified (`MODEL1_PHASE3_RUNTIME_BENCHMARK.json`) |
| `CONCURRENCY_POLICY_EVALUATED` | `PASS` | `c=1,2,4,8` sweep with `503`/`504` excluded from served metrics + tight-deadline overload |
| `LINUX_RUNTIME_EVALUATED` | `PASS` | Docker `4c/4g --network none` Model1+DC (`23/24` identical, `-40.2%` p95) |
| `RESOURCE_EFFICIENCY_EVALUATED` | `PASS` | Windows CPU `-35.2%`, Linux CPU `-40.0%`, Linux peak RAM `-53.61 MiB` (`1171.43 MiB`) |
| `CACHE_ISOLATION_VERIFIED` | `PASS` | `LOCAL_SLM_P3_EXPANSION` isolated in semantic config, parser key & `cache_identity.lock.json` |
| `MANDATORY_ACCEPTANCE_GATES_PASSED` | `PASS` | All pytest suites, `freeze_evaluation_candidate.py`, and `lock_cache_identity.py --verify` |
| `SS2_CAPABILITY_HANDOFF_COMPLETE` | `PASS` | `SS2_CAPABILITY_HANDOFF.md` (`25/43` DC attached, `ABSENT` & `WAITING_SS2_CONTRACT` itemized) |
| `SHARED_CONTRACTS_PRESERVED` | `PASS` | Zero changes to `TypedFactNext /2`, Planner `/26`, Registry `/33`, Kernel `/24` |
| `MODEL2_UNCHANGED` | `PASS` | Empty diff on `backend/app/simulation/**` vs `9a7fa854978cf1dd5d4150bd39315b1e4947e19a` |
| `HISTORICAL_BASELINES_PRESERVED` | `PASS` | `AxoV9`, `AxoV10`, `AxoV7`, `active_model.json`, `datasets_v9`, `datasets_v10`, Candidate `166` SHA-256 unchanged |
| `ROLLBACK_AVAILABLE` | `PASS` | Unset opt-in `LOCAL_SLM_MODEL` / set `LOCAL_SLM_P3_EXPANSION=0`, `LOCAL_SLM_RUNTIME_PROFILE=p2` to revert instantaneously to `P2-C` (`AxoV9`) |
| `SESSION1_PHASE3_COMPLETE` | `PASS` | Committed on `feat/model1-development-optimization`; stopped cleanly at Owner Review |
