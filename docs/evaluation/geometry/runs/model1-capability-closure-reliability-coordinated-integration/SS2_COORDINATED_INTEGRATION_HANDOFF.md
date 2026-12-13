# Session 1 -> Session 2 Coordinated Integration Handoff (Model 1 Phase 4)

- **Campaign:** SESSION 1 — MODEL 1 CAPABILITY CLOSURE, RELIABILITY & COORDINATED INTEGRATION — PHASE 4
- **Run ID:** `model1-capability-closure-reliability-coordinated-integration`
- **SS1 Branch:** `feat/model1-development-optimization`
- **SS2 Read-Only Target Inspected:**
  - **Branch:** `feat/geometry-model2-development`
  - **Baseline Commit Inspected at Phase 4 Start:** `4d589ed55d184233fbf424e312d1e439b1a27cfe` (`dcp(cycle4)`)
  - **Live HEAD Snapshotted in Verification Run (`verify_ss1_ss2_cross_compatibility.py`):** `21d1b3547e897b8ed8c22fe98b3f47740fb7d766`
  - **Snapshot Method:** `git_archive_tempdir_no_worktree_writes` (immutable read-only `git archive` with `PYTHONDONTWRITEBYTECODE=1`; zero writes to SS2 worktree, `backend/app/simulation/**`, `frontend/**`, Candidate 166 `EVALUATION_CANDIDATE.json`, or shared `active_model.json`).
- **Evidence JSON:** `docs/evaluation/geometry/runs/model1-capability-closure-reliability-coordinated-integration/SS1_SS2_CROSS_COMPATIBILITY.json`

---

## 1. Cross-Worktree Compatibility Summary (SS1 Phase 4 -> Live SS2 HEAD `21d1b3547e897b8ed8c22fe98b3f47740fb7d766`)

- **SS2 Default & Advisor Configuration Observed:**
  - `default_search_engine`: `optimized`
  - `advisor_mode`: `trained_policy`
  - `trained_policy_cache_identity`: `trained_policy|policy-guided-best-first/1|AXO_MODEL2_POLICY_SHA256=bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb|AXO_MODEL2_POLICY_BETA=0.5|AXO_MODEL2_POLICY_FIRST_PLAN_ONLY=1|AXO_MODEL2_POLICY_STALL_EXPANSIONS=24|AXO_MODEL2_POLICY_WARMUP_EXPANSIONS=0|AXO_MODEL2_POLICY_RESTART=1|AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS=1`
  - `supported_goal_kinds_count`: `30`

Across all **27** compatibility test cases (`8` core polyhedral controls + `14` Phase 3 unattached probes + `5` Phase 4 C2/C3/C4 expansion probes):

| SS2 Search Engine | Total Cases | SS1 Routed Served | SS2 Kernel Served | SS1 <-> SS2 Answer Agreement | Dynamic Construction `ATTACHED` | DC `EQUIVALENT` | `Scene3D` Valid |
|---|---:|---:|---:|---:|---:|---:|---:|
| `optimized` (default `v5_shipped`) | 27 | 27 | 27 | 27 / 27 | 11 | 11 | 27 / 27 |
| `optimized-prereq` | 27 | 27 | 27 | 27 / 27 | 11 | 11 | 27 / 27 |
| `optimized-s2-prereq` | 27 | 27 | 27 | 27 / 27 | 11 | 11 | 27 / 27 |
| `optimized-deep-prereq` | 27 | 27 | 27 | 27 / 27 | 11 | 11 | 27 / 27 |
| `optimized-s2-deep-prereq` | 27 | 27 | 27 | 27 / 27 | 11 | 11 | 27 / 27 |

**Key Integration Finding:**
- **Zero breaking regressions:** `27/27` canonical `TypedFactNext /2` payloads emitted by SS1 execute cleanly in SS2's Exact Kernel with `100%` answer agreement and valid `Scene3D` across all 5 qualified SS2 engines.
- **Confirmed SS2 Progress on Earlier Unattached Probes:** Two Phase 3 unattached polyhedral/hosted probes (`ENT_OBLIQUE_PRISM`, `ENT_HOSTED_INSCRIBED_SPHERE`) and one Phase 4 C4 expansion (`P4_C4_HOSTED_POLY_EXPLICIT_CENTER`) are **now `ATTACHED` (`EQUIVALENT`, 8/9/17 construction steps)** in live SS2 HEAD `21d1b3547e897b8ed8c22fe98b3f47740fb7d766` across all 5 engines.

---

## 2. Ten-Stage Pipeline Ownership & Failure-Attribution Matrix (G4 Boundary)

| Stage # | Pipeline Stage | Primary Module(s) | Owner Session | Input Contract | Output / Verification Gate | Failure / Attribution Boundary |
|---:|---|---|---|---|---|---|
| 1 | Vietnamese NLU & Surface Normalization | `adaptive_input_router.py`, `slm_verified_normalizer.py` | **SS1** (`app/ai/`) | Raw Vietnamese problem text | Normalized clauses, source span coverage | SS1 owns discourse stripping, clause splitting, typo/synonym repair without adding ungrounded geometry |
| 2 | Semantic Fact Extraction | `local_geometry_parser.py`, `local_slm_extractor.py` | **SS1** (`app/ai/`) | Normalized text | `compact_tuple_v10` / `v9_dict` -> draft facts + goals + quotes | SS1 owns parser fast-path, Model 1 SLM extraction, bounded retry, and ungrounded atom rejection |
| 3 | Curved / Hosted Sphere Local Lowering | `local_curved_sphere_lowering.py` | **SS1** (`app/ai/`) | Normalized text & partial parse | Verified `TypedFactNext /2` payload OR `CONTRACT_C1..C5` refusal | SS1 lowers unambiguous named curved / C2 / C3 / hosted-polyhedral cases; holds C1–C5 boundaries fail-closed |
| 4 | Source Gate & Schema Validation | `geometry_functions/registry.py`, `typed_fact_next.py` | **Shared Contract** (SS2 frozen tree during Phase 4) | `TypedFactNext /2` JSON + raw `problem_text` | Exact substring quote check, role binding, `CONDITIONAL_CLAUSE` check | `verification_gap` (`QUOTE_NOT_IN_SOURCE`, `ROLE_NOT_IN_QUOTE`) or `CONTRADICTORY_DATA` |
| 5 | Deterministic Planning & Registry Execution | `geometry_functions/planner.py` (`/26`), `registry.py` (`/33`) | **Shared Exact Core** (frozen during Phase 4) | Verified `TypedFactNext /2` facts | Symbolic construction plan & function call DAG | `CAPABILITY` (`UNSUPPORTED_CAPABILITY`, `NO_ORACLE_CONTRACT`) vs `MISSING_DATA` |
| 6 | Exact Algebraic Kernel | `geometry_function_engine` (`/24`), `adapter4_route.py` | **Shared Exact Core** (frozen during Phase 4) | Symbolic plan & Gram coordinates | Exact `Fraction` / `Radical` / `π` answers + relation certificates | Authoritative mathematical answer oracle for both SS1 routing & SS2 verification |
| 7 | Construction Bridge (`TypedFactNext -> DC Input`) | `construction/bridge.py` | **SS2** (`app/simulation/construction/`) | Verified `TypedFactNext /2` facts + `problem_text` | Typed `SolidSpec`, `GoalSpec`, `PendingConstruction` | `unsupported_goal` (`missing_operator`) or single-solid / unsupported entity (`missing_representation`) |
| 8 | Dynamic Construction Search & Policy | `construction/planner.py`, `model2_advisor.py`, `policy.py`, `operators.py` | **SS2** (`app/simulation/construction/`) | `BridgeResult` + `AXO_CONSTRUCTION_SEARCH_ENGINE` | Multi-step auxiliary construction plan(s) | `missing_planner_rule` / budget exhaustion / `missing_attachment` |
| 9 | DC Verification & Answer Equivalence | `construction/verifier.py`, `answer_equivalence.py`, `integration.py` | **SS2** + **Integration** | DC state + Exact Kernel answers | `dc_status` (`ATTACHED` vs `ABSENT`), `answer_agreement == EQUIVALENT` | Separates SS2 DC attachment (`ABSENT` / mismatch) from Model 1 semantic accuracy |
| 10 | `Scene3D`, Continuity & Identity Locks | `construction/presentation_adapter.py`, `runtime_identity.py`, `cache_identity.lock.json` | **Shared Product Wrapper** | Served kernel + optional DC plan | Valid `Scene3D` + continuous steps + `CACHE_VERSION` + SHA locks | `scene3d_limitation` vs isolated SS1 dev preset locks |

---

## 3. Exact Classification of All 14 Phase 3 Unattached Probes & Phase 4 C2/C3/C4 Probes

Strictly classifying unattached capabilities using the six allowed categories:
`missing_operator`, `missing_representation`, `missing_planner_rule`, `missing_attachment`, `unsupported_construction`, `scene3d_limitation`.

| Probe ID | Group | SS1 Routed & Exact Kernel | Live SS2 HEAD `21d1b3547` (`optimized`..`s2-deep-prereq`) | Bridge / Goal Observation in SS2 `21d1b3547` | Classification & Evidence Note |
|---|---|---|---|---|---|
| `ENT_OBLIQUE_PRISM` | Phase 3 14-probe | `SERVED` (`3a³`) | **`ATTACHED` (`EQUIVALENT`, 8 steps)** | `bridge_accepted=True`, `goals=['solid_volume']` | Resolved in live SS2 HEAD `21d1b3547` (historically unattached in Phase 3 snapshot; no longer unattached in SS2). |
| `ENT_HOSTED_INSCRIBED_SPHERE` | Phase 3 14-probe | `SERVED` (`a`) | **`ATTACHED` (`EQUIVALENT`, 9 steps)** | `bridge_accepted=True`, `goals=['inscribed_sphere_radius']` | Resolved in live SS2 HEAD `21d1b3547` via `bridge.py:615-619` + `policy.py:2606`. |
| `ENT_CYLINDER_NAMED` | Phase 3 14-probe | `SERVED` (`36πa³`) | `ABSENT` (kernel `SERVED`, `scene3d_valid=True`, 3 steps) | `bridge_accepted=True`, `goals=['unsupported_goal']` | `missing_operator` (also `missing_representation` in `construction/objects.py` for standalone curved cylinder volume/area operators). |
| `ENT_CONE_NAMED` | Phase 3 14-probe | `SERVED` (`15π`) | `ABSENT` (kernel `SERVED`, `scene3d_valid=True`, 3 steps) | `bridge_accepted=True`, `goals=['unsupported_goal']` | `missing_operator` (no standalone curved cone DC volume/lateral-area operator in `SUPPORTED_GOAL_KINDS`). |
| `ENT_SPHERE_NAMED` | Phase 3 14-probe | `SERVED` (`36πa²`, `36πa³`) | `ABSENT` (kernel `SERVED`, `scene3d_valid=True`, 4 steps) | `bridge_accepted=True`, `goals=['unsupported_goal', 'unsupported_goal']` | `missing_operator` (standalone sphere surface/volume goals map to `unsupported_goal` in `bridge.py:631`). |
| `SEC_CURVED_AXIAL` | Phase 3 14-probe | `SERVED` (`24`) | `ABSENT` (kernel `SERVED`, `scene3d_valid=True`, 5 steps) | `bridge_accepted=True`, `goals=['unsupported_goal']` | `missing_operator` (axial plane section of curved cylinder/cone not bridged into DC `section_area`). |
| `SEC_CONE_RATIO_SUBSOLID` | Phase 3 14-probe | `SERVED` (`1/8`) | `ABSENT` (kernel `SERVED`, `scene3d_valid=True`, 9 steps) | `bridge_accepted=True`, `goals=['unsupported_goal']` | `missing_operator` (`volume_ratio` / cone sub-solid ratio goal unbridged in `bridge.py:631`). |
| `SEC_SPHERE_AT_DIST` | Phase 3 14-probe | `SERVED` (`16π`) | `ABSENT` (kernel `SERVED`, `scene3d_valid=True`, 5 steps) | `bridge_accepted=True`, `goals=['unsupported_goal']` | `missing_operator` (`bridge.py` & `policy.py:2618-2620` cover hosted sphere sections on polyhedra; standalone sphere cut unattached). |
| `SEC_SPHERE_THROUGH_CENTER` | Phase 3 14-probe | `SERVED` (`16π`) | `ABSENT` (kernel `SERVED`, `scene3d_valid=True`, 5 steps) | `bridge_accepted=True`, `goals=['unsupported_goal']` | `missing_operator` (standalone great-circle `through_center` section unbridged). |
| `SEC_CURVED_PARALLEL_DIST` | Phase 3 14-probe | `SERVED` (`9π`) | `ABSENT` (kernel `SERVED`, `scene3d_valid=True`, 5 steps) | `bridge_accepted=True`, `goals=['unsupported_goal']` | `missing_operator` (curved parallel-plane cross-section area unbridged). |
| `GOAL_RESIDUAL_VOLUME` | Phase 3 14-probe | `SERVED` (`42π`) | `ABSENT` (kernel `SERVED`, `scene3d_valid=True`, 9 steps) | `bridge_accepted=True`, `goals=['unsupported_goal']` | `missing_operator` (`residual_volume` after planar cut lacks DC synthesis operator). |
| `GOAL_LENGTH_RATIO` | Phase 3 14-probe | `SERVED` (`1/2`) | `ABSENT` (kernel `SERVED`, `scene3d_valid=True`, 8 steps) | `bridge_accepted=True`, `goals=['unsupported_goal']` | `missing_operator` (`length_ratio` absent from `SUPPORTED_GOAL_KINDS`, mapped to `unsupported_goal`). |
| `ENT_MULTI_SOLID` | Phase 3 14-probe | `SERVED` (`4a³/3`) | `ABSENT` (kernel `SERVED`, `scene3d_valid=True`, 8 steps) | `bridge_accepted=True`, `goals=['solid_volume']` | `missing_representation` (`bridge.py:297` extracts only a single primary `solid_fact`; composite sub-solid state is unrepresented in `BridgeResult`). |
| `QTY_SEGMENT_RATIO` | Phase 3 14-probe | `SERVED` (`4a³`) | `ABSENT` (kernel `SERVED`, `scene3d_valid=True`, 5 steps) | `bridge_accepted=True`, `goals=['solid_volume']` | `missing_planner_rule` (bridged with `op.divide_segment_ratio` pending, but planner does not attach segment-ratio prerequisite dependency into DC `ATTACHED`). |
| `P4_C2_AXIS_POINT_SECTION` | Phase 4 C2 | `SERVED` (`4π`) | `ABSENT` (kernel `SERVED`, `scene3d_valid=True`, 5 steps) | `bridge_accepted=True`, `goals=['unsupported_goal']` | `missing_operator` (cone axis-point parallel section derived radius/area unbridged). |
| `P4_C2_AXIS_RATIO_FRUSTUM` | Phase 4 C2 | `SERVED` (`76π`) | `ABSENT` (kernel `SERVED`, `scene3d_valid=True`, 9 steps) | `bridge_accepted=True`, `goals=['unsupported_goal']` | `missing_operator` (`residual_volume` frustum sub-solid goal unbridged). |
| `P4_C3_CONE_RIM_HEIGHT_RADIUS_SEG` | Phase 4 C3 | `SERVED` (`90π`) | `ABSENT` (kernel `SERVED`, `scene3d_valid=True`, 7 steps) | `bridge_accepted=True`, `goals=['unsupported_goal']` | `missing_operator` (cone total surface area from named axis/rim segment unbridged). |
| `P4_C4_CONE_CIRCUM_EXPLICIT_CENTER` | Phase 4 C4 | `SERVED` (`25/8`) | `ABSENT` (kernel `SERVED`, `scene3d_valid=True`, 4 steps) | `bridge_accepted=True`, `goals=['unsupported_goal']` | `missing_operator` (`bridge.py:607` requires polyhedral `len(base_vertices) >= 3`; cone-hosted sphere unbridged). |
| `P4_C4_HOSTED_POLY_EXPLICIT_CENTER` | Phase 4 C4 | `SERVED` (`5√2/2`) | **`ATTACHED` (`EQUIVALENT`, 17 steps)** | `bridge_accepted=True`, `goals=['circumscribed_sphere_radius']` | Already supported & `ATTACHED` in SS2 HEAD `21d1b3547` (`circumsphere` + `circumscribed_sphere_radius`). |

*(Note: No tested capability exhibited `unsupported_construction` or `scene3d_limitation` on kernel-served SS1 outputs — `27/27` produced valid `Scene3D` objects in SS2.)*

---

## 4. Shared Capability Contracts C1–C5 (12 Mandatory Fields Each)

> **Naming Alignment Note:** In SS1 product code (`backend/app/ai/local_curved_sphere_lowering.py`), `WAITING_CONTRACT_IDS` implements the exact canonical identifiers `CONTRACT_C1_UNNAMED_CURVED_SOLIDS`, `CONTRACT_C2_STANDALONE_FRUSTUMS`, `CONTRACT_C3_CURVED_QUANTITIES`, `CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS`, and `CONTRACT_C5_SOURCE_GATE_PHRASINGS`. Where Phase 4 design summaries refer to C2/C3/C4 scope (e.g., frustum/derived subsolid, curved quantities & tangency, multi-solid & hosted sphere), each contract below states its exact implemented SS1 ID, covered semantics, and fail-closed boundary.

### Contract C1: `CONTRACT_C1_UNNAMED_CURVED_SOLIDS`

1. **Capability ID:** `CONTRACT_C1_UNNAMED_CURVED_SOLIDS`
2. **Mathematical definition:** Representation of a standalone curved solid (cylinder, cone, sphere) whose algebraic geometry is completely determined by scalar dimensions ($R, h$ or $R$) without explicit user-assigned symbolic point labels (no vertex/axis letters like `O`, `O'`, `S`, `(T)`, `(N)`, `(H)` in the prompt).
3. **Semantic entity types:** `cylinder`, `cone`, `sphere` (canonical synthetic identifiers e.g. `cyl1`/`(T)`, `cone1`/`(N)`, `sph1`/`(S)` with `notation` / `axis` / `center` descriptors).
4. **Premise types:** `curved_solid_radius` (`R`), `curved_solid_height` (`h`), `diameter`, `axial_section_type` (optional square/isosceles triangle).
5. **Quantity types:** Scalar symbolic/numeric radius, height, diameter, slant generator ($l = \sqrt{R^2 + h^2}$), surface area, volume.
6. **Goal types:** `volume`, `lateral_area`, `total_area`, `surface_area`, `radius`, `height`, `slant_height`.
7. **Required Source Gate behavior:** Currently `registry.kiem_nguon` + `typed_fact_next.py` require an explicit identifier substring in `problem_text` (`notation`/`quote` grounding). Until shared Source Gate accepts explicit type-bound anonymous curved solids without fabricated synthetic labels, SS1 must keep unnamed standalone curved solids fail-closed (`reason_code="BRIDGE_UNSUPPORTED_CURVED"`, `waiting_contract_id="CONTRACT_C1_UNNAMED_CURVED_SOLIDS"`, `detail="unnamed_curved_solid_requires_shared_contract"` or `"missing_unnamed_curved_dimension"`).
8. **Canonical examples:**
   - *"Cho hình trụ có bán kính đáy R = 4 và chiều cao h = 6. Tính thể tích khối trụ."* -> fail-closed `CONTRACT_C1_UNNAMED_CURVED_SOLIDS`.
   - *"Cho hình nón có bán kính đáy bằng 3a và chiều cao bằng 4a. Tính diện tích xung quanh khối nón."* -> fail-closed `CONTRACT_C1_UNNAMED_CURVED_SOLIDS`.
   - Contrast (currently supported when explicitly named): *"Cho hình trụ (T) có trục OO', bán kính đáy R = 3a và chiều cao OO' = 4a..."* (`SERVED`).
9. **Negative examples:**
   - *"Cho hình trụ có bán kính đáy R = 4. Tính thể tích."* (underdetermined height `h` -> `missing_unnamed_curved_dimension`, must NEVER guess `h`).
   - *"Cho hình trụ và hình nón có cùng bán kính R = 3..."* (`multiple_unnamed_curved_solids`, must refuse fail-closed).
10. **Compatibility requirements:** Additive extension to `TypedFactNext /2` entity schema + `registry.kiem_nguon` anonymous-entity grounding; must remain 100% backward-compatible with named curved solids (`(T)`, `(N)`, `(S)`, `S.O`, `OO'`).
11. **Ownership:** **Shared Contract (`TypedFactNext /2` + `registry.kiem_nguon` + Kernel + SS2 `bridge.py`)**; SS1 owns deterministic NLU lowering + SLM extraction once contract opens, currently owning fail-closed interception (`analyze_unnamed_curved_solid_request`).
12. **Blocking dependency:** Approval to extend read-only `registry.py` / `typed_fact_next.py` to ground synthetic anonymous curved solid IDs and SS2 `construction/bridge.py` support for standalone curved solids.

### Contract C2: `CONTRACT_C2_STANDALONE_FRUSTUMS` *(covering derived subsolids & standalone frustums)*

1. **Capability ID:** `CONTRACT_C2_STANDALONE_FRUSTUMS`
2. **Mathematical definition:** Geometric specification of (a) derived sub-solids & frustums obtained by slicing a named parent cone/pyramid parallel to the base at a ratio $k \in (0, 1)$ along its axis (`h' = k h`, `R' = k R`, $V_{\text{sub}} = k^3 V$, $V_{\text{frustum}} = (1 - k^3) V$) — **already supported in SS1+Kernel** — and (b) standalone frustums (`nón cụt`, `chóp cụt`) specified directly by $r_1, r_2, h$ with $V = \frac{1}{3}\pi h (r_1^2 + r_1 r_2 + r_2^2)$ or polyhedral base areas ($B_1, B_2, h$) — **awaiting shared contract**.
3. **Semantic entity types:**
   - Currently supported in SS1+Kernel: parent `cone` / `pyramid` + `derived_sections` (`parallel_to_base` via `axis_ratio` or `axis_point_ratio`).
   - Awaiting C2 contract: standalone `cone_frustum`, `pyramid_frustum`.
4. **Premise types:**
   - Supported today: `parallel_to_base` section cutting axis segment at explicit ratio (`SM/SO = 1/3`, `tỉ lệ 2/3 tính từ đỉnh`), yielding derived subsolid circle section area or frustum residual volume (`P4_C2_AXIS_POINT_SECTION`, `P4_C2_AXIS_RATIO_FRUSTUM`).
   - Waiting contract: `frustum_radii` ($r_1, r_2$), `frustum_bases`, `frustum_height` ($h$), `frustum_slant_height` ($l$).
5. **Quantity types:** Ratio $k$, height $h$, radii $r_1, r_2$, section area, small-cone volume, residual/frustum volume, lateral/total frustum area.
6. **Goal types:** `section_area`, `volume_ratio`, `residual_volume` (supported in Kernel, `missing_operator` in SS2 DC); `frustum_volume`, `frustum_lateral_area`, `frustum_total_area` (awaiting shared contract).
7. **Required Source Gate behavior:** Must keep standalone `nón cụt` / `chóp cụt` prompts strictly fail-closed (`reason_code="OUT_OF_SCOPE"` / `BRIDGE_UNSUPPORTED_FRUSTUM`, `waiting_contract_id="CONTRACT_C2_STANDALONE_FRUSTUMS"`) without fabricating a synthetic parent apex cone, while allowing derived subsolid sections anchored to an explicitly grounded parent cone.
8. **Canonical examples:**
   - Positive (already supported via SS1+Kernel): *"Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 6 và chiều cao h = 9. Mặt phẳng (P) song song với đáy và cắt trục SO tại M sao cho SM/SO = 1/3 cắt hình nón theo một đường tròn. Tính diện tích thiết diện."* (`4π`).
   - Waiting contract (refused fail-closed): *"Cho khối nón cụt có bán kính hai đáy lần lượt bằng 2 và 5, chiều cao bằng 4. Tính thể tích khối nón cụt."* -> `CONTRACT_C2_STANDALONE_FRUSTUMS`.
9. **Negative examples:**
   - *"Cho nón cụt có bán kính đáy lớn bằng 5, đáy nhỏ bằng 5, chiều cao 4."* (degenerate $r_1 = r_2$ -> cylinder, not proper frustum).
   - *"Mặt phẳng cắt trục SO tại M theo tỉ lệ 3/2 tính từ S."* ($k \ge 1$ cut outside solid -> degenerate / invalid cut).
   - *"Cắt hình chóp cụt có đáy là tứ giác tùy ý chỉ biết hai diện tích..."* without valid height/orientation.
10. **Compatibility requirements:** Standalone frustum entities must not perturb existing `derived_sections` (`parallel_to_base` + `residual_volume`) answers in `registry.py` & `engine.py`.
11. **Ownership:** SS1 owns deterministic derived axis-point section lowering (`_try_lower_standalone_curved`) and standalone frustum interception (`analyze_standalone_frustum_request`); **Shared Contract / Kernel / SS2** own standalone frustum entity types and SS2 DC `residual_volume` / `volume_ratio` / `section_area` operators.
12. **Blocking dependency:** Shared `TypedFactNext /2` entity + `registry.py` + `engine.py` support for `cone_frustum`/`pyramid_frustum`, and SS2 `bridge.py`/`operators.py` support for curved derived sections & frustum steps.

### Contract C3: `CONTRACT_C3_CURVED_QUANTITIES` *(covering curved geometric quantities & rim/generator relations)*

1. **Capability ID:** `CONTRACT_C3_CURVED_QUANTITIES`
2. **Mathematical definition:** Relationships among curved solid generators ($l$), axis height ($h$), base radius ($R$), rim points ($A, B$ on base circle, e.g. `OB = 5`, `SO = 12`), apex angle ($2\alpha$, half-apex $\alpha$), generator-base inclination ($\varphi$), and derived curved measures ($l = \sqrt{R^2 + h^2}$, $S_{xq} = \pi R l$, $S_{tp} = \pi R (l + R)$).
3. **Semantic entity types:** Named `cone`, `cylinder`, `sphere`, named axis endpoints (`S`, `O`, `O'`), and base-circle rim points (`B`, `M`).
4. **Premise types:**
   - Supported today via SS1 lowering (`P4_C3_CONE_RIM_HEIGHT_RADIUS_SEG`): named axis height segment (`SO = 12`) + base rim point radius segment (`OB = 5`, `B thuộc đường tròn đáy`), slant segment (`SB = l`).
   - Waiting contract (`analyze_unsupported_curved_quantity_request`): `half_apex_angle` / `góc ở đỉnh`, `generator_base_angle` / `góc giữa đường sinh và đáy`, `unfolded_sector_angle` / `hình quạt`, standalone curvature quantities (`chu vi đáy` when paired with missing direct radius/height grounding in `_CAU_CONG`).
5. **Quantity types:** `radius`, `height`, `slant_height`, `base_circumference`, `lateral_area`, `total_area`, `volume`, `apex_angle`, `inclination_angle`.
6. **Goal types:** `volume`, `lateral_area`, `total_area`, `slant_height`, `radius`, `height` (supported for named `OB`/`SO` forms in SS1+Kernel); trig/angle-derived curved goals & standalone generator/sector goals await C3 shared contract (`BRIDGE_UNSUPPORTED_CURVED`).
7. **Required Source Gate behavior:** Existing `_CAU_CONG` in `registry.py` binds curved quantities strictly to grounded substrings and rejects standalone apex angles / generator inclinations not in the frozen registry schema. SS1 lowers valid named rim+axis segments (`SO`, `OB`) verbatim into grounded facts and refuses angle/sector curved quantities cleanly with `waiting_contract_id="CONTRACT_C3_CURVED_QUANTITIES"`.
8. **Canonical examples:**
   - Positive (supported in SS1+Kernel): *"Cho hình nón đỉnh S, đáy là đường tròn tâm O, điểm B thuộc đường tròn đáy, chiều cao SO = 12, bán kính đáy OB = 5. Tính diện tích toàn phần của hình nón."* (`90π`).
   - Waiting contract (refused fail-closed): *"Cho hình nón (N) đỉnh S tâm đáy O có bán kính đáy bằng 3 và góc ở đỉnh bằng 60°. Tính diện tích xung quanh hình nón (N)."* -> `CONTRACT_C3_CURVED_QUANTITIES`.
9. **Negative examples:**
   - *"Hình nón có góc ở đỉnh bằng 180°."* (degenerate flat cone $\alpha = 90^\circ$).
   - *"Điểm B nằm trên đường tròn đáy có SA = 5, AB = 3"* without identifying axis/height or radius consistency.
10. **Compatibility requirements:** Additions to curved angle/generator predicates must preserve all existing Phase 3/4 named cylinder/cone `volume` / `lateral_area` / `total_area` / `slant_height` certificates.
11. **Ownership:** SS1 owns deterministic lowering of named rim/axis segments & interception of unsupported curved quantities; **Shared Contract (`registry.py`, `engine.py`, `typed_fact_next.py`) & SS2 (`bridge.py`)** own trig/angle curved premises and DC attachment for curved quantities.
12. **Blocking dependency:** Shared curved-solid predicate schema for apex/inclination angles in `registry.py` / `engine.py` and curved `GoalSpec` operators in SS2 `bridge.py` & `operators.py`.

### Contract C4: `CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS` *(multi-solid composites, curved-solid hosted spheres & tangency)*

1. **Capability ID:** `CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS`
2. **Mathematical definition:** Multi-solid geometric relations combining a host solid and hosted solid or tangent sub-solids:
   - Polyhedron-hosted sphere with explicit center (`I` circumscribing/inscribing `S.ABC`, etc.) — **now supported in BOTH SS1+Kernel AND SS2 DC (`ATTACHED`, `EQUIVALENT`, 9/17 steps)**;
   - Cone-hosted circumscribed sphere (`S.O` circumscribed by `(I)`, $R_{\text{sph}} = \frac{h^2 + R^2}{2h}$, `P4_C4_CONE_CIRCUM_EXPLICIT_CENTER`) — **supported in SS1+Kernel**, `missing_operator` in SS2 DC;
   - Multi-solid composites (`hình trụ nội tiếp hình nón`, spheres tangent externally/internally `tiếp xúc ngoài`/`tiếp xúc trong`, sphere tangent to all generators + base of a cone, similarity/ratio of composite areas) — **awaiting C4 shared contract & multi-solid representation**.
3. **Semantic entity types:** Multi-element `solids[]` with host/hosted linkage (`circumscribes`, `inscribes`, `center`), composite cylinder-cone, tangent sphere-plane / sphere-sphere pairs.
4. **Premise types:** `circumscribes`, `inscribes`, `explicit_center`, `tangent_sphere_generators`, `tangent_sphere_plane`, `external_tangent`, `internal_tangent`, `cylinder_inscribed_in_cone`.
5. **Quantity types:** Host radius/height/edges, hosted sphere radius/surface area/volume, inter-center distance $d = R_1 + R_2$ or $|R_1 - R_2|$, composite residual/ratio quantities.
6. **Goal types:** `circumscribed_sphere_radius`, `inscribed_sphere_radius`, `circumscribed_sphere_volume`, `surface_area`, `volume`, `volume_ratio`.
7. **Required Source Gate behavior:** Polyhedral/cone circumsphere explicit-center phrases ground via `"ngoại tiếp"`/`"nội tiếp"` quotes in `registry.kiem_nguon`; composite curved relations (`tiếp xúc ngoài`, `hình trụ nội tiếp hình nón`, `tỉ số diện tích`, `đồng dạng`) remain fail-closed with `reason_code="BRIDGE_UNSUPPORTED_CURVED_COMPOSITE"`, `waiting_contract_id="CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS"`.
8. **Canonical examples:**
   - Positive (SS1+Kernel + SS2 DC `ATTACHED`): *"Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B với AB = 3, BC = 4, SA vuông góc với (ABC) và SA = 5. Gọi (I) là mặt cầu có tâm I ngoại tiếp hình chóp S.ABC. Tính bán kính mặt cầu (I)."* (`5√2/2`, 17 steps in SS2).
   - Positive (SS1+Kernel; SS2 DC awaiting curved hosted sphere op): *"Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 3 và chiều cao h = 4. Gọi (I) là mặt cầu có tâm I ngoại tiếp hình nón S.O. Tính bán kính mặt cầu (I)."* (`25/8`).
   - Waiting contract (refused fail-closed): *"Cho hình nón (N) có mặt cầu nội tiếp tiếp xúc với mặt đáy và tất cả các đường sinh của hình nón, biết bán kính mặt cầu nội tiếp bằng 2 và chiều cao nón bằng 6. Tính thể tích khối nón."*
9. **Negative examples:**
   - *"Mặt cầu nội tiếp hình hộp chữ nhật có các cạnh 2, 3, 4."* (incompatible side lengths — no inscribed sphere touches all 6 faces -> `NO_INSCRIBED_SPHERE`).
   - *"Hai mặt cầu bán kính 3 và 5 tiếp xúc ngoài có khoảng cách tâm bằng 6."* ($d = 6 < 3 + 5$ -> contradictory).
10. **Compatibility requirements:** SS2 `construction/bridge.py:297` (`solid_fact`) must evolve from single-solid extraction to multi-solid `BridgeResult` without regressing single-polyhedron DC plans or existing hosted polyhedral insphere/circumsphere plans.
11. **Ownership:** **SS1** owns deterministic hosted-sphere NLU/SLM lowering & composite curved refusal; **SS2** owns multi-solid `BridgeResult` representation (`ENT_MULTI_SOLID`) and curved-hosted-sphere DC operators; **Shared Core** owns multi-solid tangency certificates in `registry.py` & `engine.py`.
12. **Blocking dependency:** Shared tangency/composite predicates in `registry.py` + `engine.py`, plus multi-solid `BridgeResult` & curved-sphere DC synthesis in SS2 `bridge.py` / `operators.py`.

### Contract C5: `CONTRACT_C5_SOURCE_GATE_PHRASINGS`

1. **Capability ID:** `CONTRACT_C5_SOURCE_GATE_PHRASINGS`
2. **Mathematical definition:** Source-grounding and syntactic phrasing rules distinguishing valid unconditional geometric assertions from genuine counterfactual/conditional hypotheses (`CONDITIONAL_CLAUSE`) and normalizing surface variants (e.g., `"đáy (ABC)"` vs `"mặt phẳng (ABC)"`, conditional qualifiers `"nếu"`, `"giả sử"`, `"với điều kiện"`, `"khi biết ..."`).
3. **Semantic entity types:** All supported polyhedral and curved `SolidSpec` entries referenced within premise clauses (`(ABC)`, `(ABCD)`, `(N)`, `(T)`, `(S)`).
4. **Premise types:** Surface phrasing variants (`perpendicular_line_plane` `"vuông góc đáy (ABC)"`, parenthetical base bindings, ratio/mid-clause connectives) vs guarded conditional/hypothetical premises (`"khi biết ..."`, `"nếu ..."`, `"giả sử ..."`, `"với điều kiện ..."`).
5. **Quantity types:** Length, angle, area, volume bounds paired with premise bindings (`all_positive` vs conditional inequality predicates).
6. **Goal types:** All standard measurement/ratio goals whose supporting premises pass Source Gate without spurious `ROLE_NOT_IN_QUOTE`, `UNGROUNDED_VALUE`, or unsafe relaxation of `CONDITIONAL_CLAUSE`.
7. **Required Source Gate behavior:**
   - **Strict safety invariant (never relax silently):** Conditional clauses (`"nếu"`, `"giả sử"`, `"với điều kiện"`, `"khi biết ..."`) that assert counterfactual or inequality-conditioned scenarios MUST continue failing closed (`CONDITIONAL_CLAUSE` -> `waiting_contract_id="CONTRACT_C5_SOURCE_GATE_PHRASINGS"`).
   - **Surface canonicalization:** Pure syntactic variants that preserve exact mathematical meaning (`"vuông góc đáy (ABC)"` vs `"vuông góc với (ABC)"`) are safely normalized only when quotes remain verbatim substrings in SS1 (`slm_verified_normalizer.py` + `local_geometry_parser.py`) or coordinated cleanly in frozen `registry.py` (`_C_VUONG` L1842).
8. **Canonical examples:**
   - Refused fail-closed (`CONDITIONAL_CLAUSE` safety): *"Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, SA vuông góc (ABC), AB = 3, BC = 4, SA = 5 khi biết thể tích khối chóp S.ABC lớn hơn 10. Tính khoảng cách từ A đến (SBC)."* (`FH_56` class -> must stay `REFUSED`, never guess).
   - Curved conditional fail-closed: *"Cho hình nón (N) bán kính đáy R = 3; nếu chiều cao gấp đôi bán kính thì tính thể tích."* -> `CONDITIONAL_CLAUSE`, `CONTRACT_C5_SOURCE_GATE_PHRASINGS`.
9. **Negative examples:**
   - Accepting `"nếu ..."` or `"khi biết thể tích > 10"` as an ordinary unconditional equality fact (`WRONG_SERVED` hallucination risk).
   - Fabricating a synthetic `quote` string not present verbatim in raw `problem_text` (`QUOTE_NOT_IN_SOURCE`).
10. **Compatibility requirements:** Any coordinated `registry.py` update (such as `_C_VUONG` handling `"đáy (ABC)"` alongside `"đáy"` / `"(ABC)"`) must keep Source Gate strict substring verification intact (`registry.kiem_nguon` `100%` fail-closed on ungrounded values).
11. **Ownership:** **Shared Source Gate Owner (`registry.py`, `typed_fact_next.py`)** governs canonical grounding rules; **SS1 (`slm_verified_normalizer.py`, `local_curved_sphere_lowering.py`)** owns conservative pre-extraction phrasing alignment and conditional curved interception.
12. **Blocking dependency:** Explicit joint Source Gate contract sign-off before modifying frozen `registry.py` (`_C_VUONG`, `CONDITIONAL_CLAUSE` boundary) or `typed_fact_next.py`.

---

## 5. SS2 Next Action Checklist (Read-Only Summary)

1. Retain exact backward compatibility (`27/27` kernel agreement verified at `21d1b3547`).
2. When opening coordinated C1–C5 work post-Phase 4, prioritize SS2 DC attachment for the **12 still-unattached kernel-served Phase 3 probes** + **4 new unattached Phase 4 curved/frustum probes** (`missing_operator` on curved solids/sections/ratios/residual volumes, `missing_representation` on `ENT_MULTI_SOLID`, `missing_planner_rule` on `QTY_SEGMENT_RATIO`).
3. Maintain shared schema coordination before altering `registry.py` (`CONTRACT_C5_SOURCE_GATE_PHRASINGS`) or adding standalone unnamed curved / frustum / curved-angle / composite contracts (`CONTRACT_C1`–`CONTRACT_C4`).
