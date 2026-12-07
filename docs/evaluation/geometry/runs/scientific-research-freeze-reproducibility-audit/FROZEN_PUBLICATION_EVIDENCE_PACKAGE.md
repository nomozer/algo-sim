# Frozen Publication Evidence Package (`SRFRA`)

- **Frozen Method:** `B7b_CPSEQ_Rel98` — **Learning-Guided Symbolic Construction Planning** (`M0 = optimized-s2-cpseq-stage-b-progress` + Exact Rational/Gram 3D Kernel + Frozen `Rel98` Linear Ranking Policy `architecture.hidden = 0`)
- **Evaluated Product Source Subject:** `28b0d933a92c3d0a899826cdff7d6ab0ae5faf54` (`backend/app` tree `38432de48f5cc07d807b57775e4b65928a67c39e`, unchanged through `HEAD`)
- **Scope Boundary:** Covers SS2 (`Construction Planning & Educational Simulation Projection`) ONLY; excludes integrated NL-to-DSL (`Model 1`), integrated HTTP response validation, sealed `H-1`, and classroom trials.

## I1. Exact Contribution Taxonomy (Algorithmic vs. Engineering vs. Infrastructure)
1. **Algorithmic Contributions (Core Planning Method):**
   - *Target-Resolved AND/OR Prerequisite Planning (`M0`):* Forward state-space construction over an exact rational/Gram coordinate kernel guided by lazy target-bound prerequisite subgoal graphs `G(S, Q)` (`prerequisites.py`) with strategy-aware multi-prerequisite scoring (`v14` formula documented in `FORMAL_CONSTRUCTION_PLANNING_METHOD.md`) and shared-prerequisite multi-goal focus (`MG-1`, `MG-2`).
   - *Stage-B Continuation Stagnation Window (`W128`):* Halts futile deep post-first-plan enumeration after 128 consecutive non-improving expansions without touching Stage-A first-plan optimality/effort.
   - *Commutative-Folded Method Equivalence (`canonical_method_signature_v2`):* Multi-plan structural deduplication normalizing commutative operand tuples (`_COMMUTATIVE_SLOTS_V2`) across alternative theorem families.
2. **Engineering Optimizations (Zero Mathematical Behavior Change):**
   - *O1 `ExactTargetKeyCache`* and *O2 `CompiledStrategyGoalContext`* (`planner.py`, `prerequisites.py`) + copy-on-write `MappingProxyType` state dictionaries — bit-identical heuristic outputs (`0.0` diff across 8,672 checks) and exact expansion parity with `B5_Frozen_CSISV` while accelerating inner resolution loops.
3. **Learned Guidance Contribution (`Rel98`):**
   - *98D Linear Pairwise Ranking (`architecture.hidden = 0`, softmax-NLL local preference offsets with `beta=0.75`, capped `work_units=4096`):* Bit-identically reproducible linear ordering over M0 candidates (`Stage-A fp`: `-37.9%` mean expansions on `Holdout150`, `-19.6%` on `Fresh56`), deliberately preserving frozen weights rather than unvalidated conditional fine-tuning.
4. **Educational Simulation Infrastructure (Product Mission Layer):**
   - Uncached strict `L0–L4` cryptographic/mathematical proof-graph & Scene3D replay + fail-closed `student-construction-bundle/1` projection removing numerical/symbolic answers prior to downstream delivery.

## I2. Core Research Questions (RQ1–RQ6)
- **RQ1 (Algorithmic Prerequisite Guidance vs. Uninformed M0):** Does target-resolved strategy-aware prerequisite planning reduce Stage-A expansions without reducing verified solve coverage?
- **RQ2 (Engineering vs. Algorithmic Attribution):** Do `O1/O2` preserve exact search/method parity with `B5_Frozen_CSISV` while reducing wall-clock compute?
- **RQ3 (Linear Learned Guidance Attribution & Reproducibility):** Is `Rel98` (`hidden=0`) bit-identically reproducible, and what is its unconfounded Stage-A contribution on polyhedral vs. curved multi-action domains?
- **RQ4 (Stage-B Stagnation Window `W128`):** Does `W128` reduce futile Stage-B expansions strictly on deep continuation problems while keeping Stage-A invariance?
- **RQ5 (Method-Equivalence & Multi-Goal Auxiliary Quality):** Does commutative-folded `canonical_method_signature_v2` distinguish equivalent vs. distinct derivations without increasing spurious auxiliaries or student answer leaks?
- **RQ6 (Operational Reliability & Runtime Tail Behaviour):** What layers explain residual failures (`HOSTED_SPH_1/2`, tight `1 ms` deadline), and what is the measured runtime/memory profile under a 4×4 Williams balanced design?

## I3. Frozen Publication Tables (`Table 1`–`Table 10`)

### Table 1 — Evaluation Corpora, Splits, Overlap Audit & Methodological Roles
| Corpus / Split | Cases | Pos / Neg | Rel98 Pool Overlap | Methodological Role (SRFRA Audit) |
|---|---:|---:|---:|---|
| `AMOCL pool_unified` (`agci_train` + `ms_dev_stage_a` + `3*agci_train_b`) | 200 uniq grps (788 pairs) | — | Train source | Supervised training source of Frozen `Rel98` (`7df41876`) |
| `development_185` (historical; 181 unique IDs) | 185 rows (181 uniq) | 171 solved (167 uniq) | Overlap (`ms_dev` in `pool_unified`) | Internal regression & `W128` testbed (**NOT independent for Rel98**) |
| `Holdout150` | 150 | 120 solved + 30 neg (13 fam clusters) | **0 overlap** | Historical held-out comparative & `Rel98` attribution pool |
| `Fresh64` | 58 | 52 solved + 6 neg | Not in AMOCL | Historical fresh structural slice |
| `Fresh38_planner` | 31 | 28 solved + 3 neg | Not in AMOCL | Deep Stage-B continuation stress slice (`W128`) |
| `CSISV_Fresh48` | 47 | 42 solved + 5 neg | Not in AMOCL | Historical CSISV confirmatory slice |
| `Fresh56` (`CPSEQ`) | 56 | 50 pos + 6 neg (12 regimes) | **0 overlap** | Built clean in CPSEQ Cycle 4; **now historical confirmatory corpus** |
| `Method Equivalence Gold` | 37 pairs | 20 Equiv / 17 Distinct | Post-fix internal ref | Internal mathematical post-fix regression benchmark (`37/37` bin, `36/37` sub) |
| `Curved Multi-Action + Hosted Sphere` | 10 | 8 solved + 2 depth-8 failures | Disjoint from Rel98 | Stress probe (`cone`, `frustum`, `cylinder`, `hosted sphere`) |

### Table 2 — Main Comparative Performance Across All 5 Evaluation Pools + `Fresh-56` (`Stage-A fp` & `Stage-B tot` Means)
| Corpus (All-Input Scope) | Arm | Solved / Pos | Neg False-Served | `fp_mean` | `tot_mean` | Plans Total | Distinct `method_v2` |
|---|---|---:|---:|---:|---:|---:|---:|
| `Holdout150` | `B0_HeuristicDisabled_M0` | 120/120 | 0 | 15.0167 | 17.7667 | 210 | 202 |
| `Holdout150` | `B1_Shipped_Optimized_M0` | 120/120 | 0 | 10.5583 | 15.0083 | 210 | 202 |
| `Holdout150` | `B4_Reconciled_W128_M0` | 120/120 | 0 | 12.6583 | 17.0167 | 236 | 228 |
| `Holdout150` | `B5b_Frozen_CSISV_Rel98` | 120/120 | 0 | 5.6417 | 12.9 | 236 | 228 |
| `Holdout150` | `B7_CPSEQ_M0` | 120/120 | 0 | 9.0833 | 14.575 | 236 | 228 |
| `Holdout150` | **`B7b_CPSEQ_Rel98` (Frozen)** | 120/120 | 0 | 5.6417 | 12.9 | 236 | 228 |
| `development_185` | `B7_CPSEQ_M0` | 171/185 | 0 | 3.3509 | 21.7076 | 308 | 285 |
| `development_185` | **`B7b_CPSEQ_Rel98`** | 171/185 | 0 | 3.117 | 22.4327 | 309 | 288 |
| `Fresh64` | `B7_CPSEQ_M0` | 52/58 | 0 | 4.3077 | 8.5192 | 86 | 79 |
| `Fresh64` | **`B7b_CPSEQ_Rel98`** | 52/58 | 0 | 3.75 | 8.2308 | 86 | 82 |
| `Fresh38_planner` | `B7_CPSEQ_M0` | 28/31 | 0 | 5.4286 | 72.9286 | 53 | 49 |
| `Fresh38_planner` | **`B7b_CPSEQ_Rel98`** | 28/31 | 0 | 4.0357 | 73.4286 | 53 | 49 |
| `Fresh56` | `B0_HeuristicDisabled_M0` | 50/50 | 0 (6/6 neg) | 6.6 | 8.0 | 71 | 67 |
| `Fresh56` | `B1_Shipped_Optimized_M0` | 50/50 | 0 (6/6 neg) | 5.34 | 7.56 | 71 | 68 |
| `Fresh56` | `B2_Shipped_V5_Guided` | 50/50 | 0 (6/6 neg) | 4.66 | 8.16 | 71 | 68 |
| `Fresh56` | `B4b_Reconciled_W128_Rel98` | 50/50 | 0 (6/6 neg) | 4.62 | 8.18 | 76 | 73 |
| `Fresh56` | `B7_CPSEQ_M0` | 50/50 | 0 (6/6 neg) | 4.7 | 8.34 | 76 | 72 |
| `Fresh56` | **`B7b_CPSEQ_Rel98` (Frozen)** | 50/50 | 0 (6/6 neg) | 3.78 | 7.6 | 76 | 73 |

### Table 3 — Unconfounded Causal Contrasts (`C1`–`C8`, `Stage-A fp` & `W128 tot`, Recomputed `p_Holm` Matrix)
| Contrast / Pool | Common N | W / T / L | Paired `p_Holm` (Wilcoxon) | Cluster Perm `p_Holm` | Paired `r_rb` | `Cliff d` (Unpaired) |
|---|---:|---|---:|---:|---:|---:|
| `C1` (`B7_M0` vs `B0`) on `Holdout150` (`fp`) | 120 | — | 9.834e-13 | 0.05469 | -1.0 | -0.1837 |
| `C2` (`B7_M0` vs `B4_M0`) on `Holdout150` (`fp`) | 120 | — | 5.403e-08 | 0.15625 | -1.0 | -0.0961 |
| `C4` (`B7b_Rel98` vs `B7_M0`) on `Holdout150` (`fp`) | 120 | 59/61/0 (raw p=1.963e-11) | 1.178e-10 | 0.05469 | -1.0 | -0.167 |
| `C5` (`B7b` vs `B4b`) on `Holdout150` (`fp`) | 120 | — | 0.002043 | 1.0 | -0.9053 | -0.0486 |
| `C8` (`B7b` vs `B5b_Frozen_CSISV`) on all 5 pools + `Fresh56` | 50–171 | 0/N/0 (exact parity) | 1.0 | 1.0 | — | 0.0 |
| `Fresh56` `B7b` vs `B0` (`fp`) | 50 | 13/37/0 | 0.001465 | 0.001465 | — | — |
| `Fresh56` `B7b` vs `B4b` (`fp`) | 50 | 3/47/0 | 0.5 | 0.5 | — | — |
| `Fresh56` `B7b` vs `B7_M0` (`fp`) | 50 | 8/42/0 | 0.0234375 | 0.0234375 | — | — |
| `W128` ON vs OFF (`tot`) on `development_185` | 171 (167 uniq) | 12/159/0 (12/155/0 dedup) | p=0.000488281 | — | -1.0 | — |
| `W128` ON vs OFF (`tot`) on `Fresh38_planner` | 28 | 10/18/0 | p=0.00195312 | — | -1.0 | — |

### Table 4 — `O1/O2` Engineering Cost Reduction & `cProfile` Hard-59 Attribution (`B4`, `B5_Frozen_CSISV`, `B7_CPSEQ`)
- **Clean Wall Time (`hard59`):** `B4_Reconciled` = **3973.37 ms**, `B5_Frozen_CSISV` = **2529.96 ms**, `B7_CPSEQ (O1+O2)` = **2429.49 ms** (**1.0414x** vs B5, **0.6114** ratio vs B4).

| Hot-Path Component (`cProfile hard59`) | `B4` cum ms (calls) | `B5_CSISV` cum ms (calls) | `B7_CPSEQ (O1+O2)` cum ms (calls) |
|---|---:|---:|---:|
| `compute_strategy_aware_heuristic_fast` | 0.0 (0) | 0.0 (0) | 1050.602 (1751) |
| `build_strategy_aware_prerequisite_plan` | 0.0 (0) | 1004.166 (2068) | 292.425 (510) |
| `_is_goal_satisfied_fast` | 470.85 (3349) | 590.139 (2750) | 214.493 (2750) |
| `_resolve_line_obj_exact` | 0.0 (0) | 406.334 (1082) | 34.505 (716) |
| `_resolve_plane_obj` | 727.897 (5195) | 609.644 (4623) | 106.187 (2694) |
| `_resolve_object_by_ref` | 522.419 (4764) | 424.535 (4233) | 198.24 (4233) |
| `Plane3.signed_eval` | 1238.403 (55688) | 1086.281 (50211) | 891.196 (25839) |

### Table 5 — Multi-Goal Shared Prerequisite Intelligence (`MG_A`..`MG_E`)
| Arm (`MG_dev18` / `wl13`) | `MG_dev18` Pos (`fp_mean` / `tot_mean`) | `wl13` Solved (`fp_mean` / `tot_mean`) | L0–L4 & Student Leak-Free |
|---|---:|---:|---:|
| `MG_A_Base_NoShare_NoFocus` | 14/14 (7.8571 / 19.0714) | 13/13 (17.0769 / 59.0) | 14/14 & 13/13 (0 leak) |
| `MG_B_FocusOnly` | 14/14 (7.8571 / 14.8571) | 13/13 (17.0769 / 58.0) | 14/14 & 13/13 (0 leak) |
| `MG_C_Reconciled_ShareFocus` | 14/14 (8.0 / 15.0) | 13/13 (20.0 / 58.0769) | 14/14 & 13/13 (0 leak) |
| `MG_D_CPSEQ_M0_ShareFocus` | 14/14 (5.1429 / 15.0) | 13/13 (5.1538 / 51.4615) | 14/14 & 13/13 (0 leak) |
| `MG_E_CPSEQ_Rel98_ShareFocus` | 14/14 (4.2857 / 14.5) | 13/13 (4.2308 / 57.5385) | 14/14 & 13/13 (0 leak) |

### Table 6 — Frozen `Rel98` Training Provenance, Feature Structure & Reproduction Verification
| Metric / Property | Frozen Original (`7df41876`) | SRFRA Bounded Reproduction (`raw/rel98_reproduced_scratch_receipt.json`) |
|---|---|---|
| Artifact & Weights SHA-256 | `efc30dde...` / `3417fb26...` | `3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca` (`match=True`) |
| Architecture & Optimizer | `98D linear (hidden=0)`, Adam `lr=0.035, epochs=38, l2=1e-3, seed=20261224` | Bit-identical replay in `1376.51 ms` (`max_abs_diff=0.0`, `cos=1.0`) |
| Training Corpus (`pool_unified`) | `agci_train_a` (23) + `ms_dev_a` (69) + `3*agci_train_b` (28) | Fresh56 Trajectory Match: **`50/50`**, 0 overlap w/ `Holdout150`/`Fresh56` |
| Long-Horizon & Conditional Check | `rel_predicate_state` 18/98 dims zero-weight; `rem>=2` acc `17/20 (0.85)` | Conditional finetune (30 pairs): `val_cf=1.0`, `dev_slice=54/54` tied -> **`promoted=False`** |

### Table 7 — Curved Multi-Action Suite & Hosted-Sphere Depth-Cap Attribution
| Case / Subset | Frozen `B7b` (`max_depth=8`) | Ablated `max_depth=12, exp=600` | Exact Reference Match |
|---|---|---|---|
| 8 Solved Curved (`cone`, `frustum`, `cylinder`) | 8/8 solved; `fp` identical to `B7_M0`; 0 leak | — | Independent cone cuts `28`, `45` exact match |
| `CPSEQ_HOSTED_SPH_1` (3 goals combined) | `SEARCH_RESOURCE_LIMIT` (`250 exp`; indiv goals `3–12 exp`) | **`GOAL_VERIFIED`** (`10 exp`, `9 steps`) | `2a√41`, `100πa²`, `24a√34/17` |
| `CPSEQ_HOSTED_SPH_2` (3 goals combined) | `SEARCH_RESOURCE_LIMIT` (`250 exp`; indiv goals `3–12 exp`) | **`GOAL_VERIFIED`** (`10 exp`, `9 steps`) | `5a√2`, `34πa²`, `120a√769/769` |

### Table 8 — Method-Equivalence (37 Pairs) & Auxiliary Quality Breakdown (`D1–D6`, 147 Cases)
- **37-Pair Equivalence (`Since the 37-pair benchmark informed validation of the _COMMUTATIVE_SLOTS_V2 fix, post-fix 36/37 and 37/37 must be labeled post-fix regression under INTERNAL_MATHEMATICAL_ADJUDICATION, NOT external blind accuracy.`):** Pre-fix `35/37 (0.9459) subtype, 35/37 (0.9459) binary (2 pre-fix false splits)` -> Post-fix regression **`37/37` binary (100%, 0 false splits/merges), `36/37` 4-class subtype (97.30%)** (`CP_EQ_05_comm_centroid_3pts` `TRIVIAL_REORDERING` vs `IDENTICAL_CORE_METHOD`).
- **Auxiliary Breakdown on 147 `D1–D6` Solved Cases (`251` plans, `B7b_CPSEQ_Rel98`):** `251/251` L0–L4 passed, `147/147` zero leak, `scalar_only_fake_aux_count = 0`, `continuity_issues = 0`, `suppressed_redundant = 65` (`1_ESSENTIAL_MATH_PREREQUISITE=337`, `2_REQUIRED_CONSTRUCTION=19`, `3_REQUIRED_VISUAL=81`, `4_PEDAGOGICALLY_USEFUL=10`, `5_EQUIVALENT_DUPLICATE=67`).

### Table 9 — Standalone Runtime (`4×4 Williams`), WL24 Phase-Profile, Windows Memory & Deadline Recovery
- **Host Environment:** `Windows-11-10.0.26100-SP0`, Python `3.12.10`, Docker available=`False`. Background Windows CPU ranged `54.0%–73.0%` (`mp=1`) and `6.0%–83.0%` (`mp=3`) -> **`RUNTIME_NON_INFERIORITY_INCONCLUSIVE`**, **`LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED`**.

| Arm (`4×4 Williams` Single Confirmatory + WL24 `phase_profile`) | `mp=1` Round Mean (ms) | `mp=3` Round Mean (ms) | `hard59` `mp=3` p95 (ms) | `wl24` First Plan / Total Bundle Sum (ms) | `K32` Peak WS / Tracemalloc Peak |
|---|---:|---:|---:|---:|---:|
| `B1_Shipped_V5` | 2118.05 | 9052.66 (std 575.06) | 251.2867 | 233.95 / 2606.34 (p95 487.784) | 91.195 MiB / 15.6942 MiB |
| `B4b_Reconciled` | 2143.51 | 8154.54 (std 2300.89) | 283.0093 | 260.03 / 2617.29 (p95 512.306) | 91.195 MiB / 9.375 MiB |
| `B5b_Frozen_CSISV` | 2157.37 | 7328.94 (std 1939.26) | 223.3954 | 274.61 / 2435.14 (p95 513.486) | 91.195 MiB / 12.0692 MiB |
| **`B7b_CPSEQ_Rel98`** | 2034.68 | 6553.44 (std 1480.73) | 200.7975 | 205.45 / 1928.14 (p95 382.863) | 91.195 MiB / 11.9247 MiB |
- **WL24 Internal Solver Breakdown (`B7b_CPSEQ_Rel98`, Diagnostic `phase_profile`):** `candidate_gen=315.45 ms`, `exact_exec_verify=356.74 ms`, `goal_compile_dedup=276.36 ms`, `policy_infer=4.41 ms`, `scene3d_compile=362.63 ms`, `uncached_L0_L4=210.45 ms`, `student_proj=125.8 ms`.
- **Deadline Recovery (`P75_47_mg_rtri`):** `1 ms` -> `SEARCH_TIMEOUT` in `2.2 ms` (cooperative loop polling), recovered cleanly `GOAL_VERIFIED` (`229.13 ms`).

### Table 10 — Verified Primary-Source Literature Comparison (Bounded Novelty vs. Prior Art)
| Reference | Primary Source Verified | Closest Mechanism | Boundary vs. Axo SS2 (`B7b_CPSEQ_Rel98`) |
|---|---|---|---|
| Xu, Fern & Yoon (JMLR 2009) | `xu09c.html` (HTTP 200) | Linear pairwise ranking for forward planning | Establishes linear LTR for beam/forward planning prior art; no 3D Gram geometry or student projection |
| Garrett et al. (IJCAI 2016) | `arXiv:1608.01302` (`FULL_TEXT_HTML_VERIFIED`) | Ranking planning heuristics from features | Establishes LTR heuristic synthesis prior art |
| iGeoTutor (Wang & Su, IJCAI 2015) / AGPT (2017) | OpenAlex `W2282070325` + `arXiv:1711.07154` | Educational 2D auxiliary tutoring (`n=78` study) | Establishes answer-free interactive tutoring prior art in 2D; lacks 3D Gram kernel + Stage-B multi-method equivalence |
| AlphaGeometry / AG2 (2024–2025) / TongGeometry (`2412.10673`) | Crossref Nature DOI + `arXiv:2502.03544` | 2D Olympiad DDAR + neural LLM search | Not educational 3D K–12 multi-strategy bundle; cross-wall-clock comparison prohibited |
| Geoint-R1 (`2508.03173`), Hilbert-Geo (`2605.16385`), Omni-Geo (`2610.04280`) | `FULL_TEXT_HTML_VERIFIED` | 3D solid auxiliary construction + `Lean 4`/CDL | Solver-centric (`RL`/`VLM`); does not isolate lightweight `98D` linear LTR + commutative Stage-B multi-plan projection |
| SolidGeo (`2505.21177`), NeSyGeo (`2505.17121`), GeoGebra (`2201.07362`) | `FULL_TEXT_HTML_VERIFIED` | 3D spatial benchmark / multimodal / 2D DGS ATP | Complementary benchmarks / DGS environments |

## I4. Ten Worked Real Construction Examples (Captured Live on `B7b_CPSEQ_Rel98`)
| # | Case ID | Status (`exp fp/tot`, ms) | Plans / Methods | Verified Internal Result | `student-construction-bundle/1` Note |
|---:|---|---|---:|---|---|
| 1 | `P75_01_dpp_rect_pyr` | `GOAL_VERIFIED` (`2/20`, 26.49 ms) | 2 | `P1:{'q1': '12a/5'}; P2:{'q1': '12a/5'}` | No `answer`/`answers` key (`student-construction-bundle/1`; pres_steps=3, 5) |
| 2 | `S2_22_cuboid236_prism_volume` | `GOAL_VERIFIED` (`2/130`, 239.62 ms) | 1 | `P1:{'q1': '36a³'}` | No `answer`/`answers` key (`student-construction-bundle/1`; pres_steps=3) |
| 3 | `P75_35_proj_rhomb_lineplane` | `GOAL_VERIFIED` (`1/1`, 4.45 ms) | 1 | `P1:{'q1': '45°'}` | No `answer`/`answers` key (`student-construction-bundle/1`; pres_steps=2) |
| 4 | `P75_31_proj_sq_foot` | `GOAL_VERIFIED` (`2/2`, 4.18 ms) | 1 | `P1:{'q1': '2a√2'}` | No `answer`/`answers` key (`student-construction-bundle/1`; pres_steps=3) |
| 5 | `P75_12_alp_rtri_pyr` | `GOAL_VERIFIED` (`2/11`, 21.26 ms) | 2 | `P1:{'q1': 'cos²=37/55'}; P2:{'q1': 'cos²=37/55'}` | No `answer`/`answers` key (`student-construction-bundle/1`; pres_steps=3, 4) |
| 6 | `P75_29_sec_cube_construct` | `GOAL_VERIFIED` (`3/3`, 6.92 ms) | 1 | `P1:{'q1': 'section:3_vertices'}` | No `answer`/`answers` key (`student-construction-bundle/1`; pres_steps=6) |
| 7 | `P4_C4_CONE_CIRCUM_EXPLICIT_CENTER` | `GOAL_VERIFIED` (`2/2`, 1.76 ms) | 1 | `P1:{'q1': '25/8'}` | No `answer`/`answers` key (`student-construction-bundle/1`; pres_steps=3) |
| 8 | `P75_47_mg_rtri` | `GOAL_VERIFIED` (`9/137`, 271.07 ms) | 1 | `P1:{'q1': '12a√17/17', 'q2': 'cos²=1/17', 'q3': '13a/2'}` | No `answer`/`answers` key (`student-construction-bundle/1`; pres_steps=12) |
| 9 | `P75_70_m0_regtri_vol` | `GOAL_VERIFIED` (`2/129`, 177.87 ms) | 3 | `P1:{'q1': '18a³√2'}; P2:{'q1': '18a³√2'}; P3:{'q1': '18a³√2'}` | No `answer`/`answers` key (`student-construction-bundle/1`; pres_steps=3, 8, 8) |
| 10 | `CPSEQ_HOSTED_SPH_1` | `SEARCH_RESOURCE_LIMIT` (`None/250`, 791.29 ms) | 0 | `NO_PLAN (budget exhausted at depth 8)` | Fail-closed (no leaked plan) |

## I5. Standardized Bilingual Scientific Terminology Glossary (VI / EN)
| Concept ID | Standardized English Term | Standardized Vietnamese Term |
|---|---|---|
| SS2 Subsystem | Learning-Guided Symbolic Construction Planning | Lập kế hoạch dựng hình ký hiệu có học hướng dẫn |
| M0 Planner | Target-Resolved AND/OR Prerequisite Planner | Bộ lập kế hoạch điều kiện tiên quyết phân giải đích AND/OR |
| Rel98 | 98-Feature Linear Ranking Policy (`hidden = 0`) | Chính sách xếp hạng tuyến tính 98 đặc trưng (`hidden = 0`) |
| Stage A / Stage B | First Verified Plan Search / Multi-Strategy Continuation | Tìm phương án đúng đầu tiên / Mở rộng đa phương pháp |
| W128 | Stage-B Stagnation Progress Window (`128` states) | Cửa sổ ngưỡng dừng đình trệ Giai đoạn B (`128` trạng thái) |
| `O1/O2` | Exact Target-Key Cache & Compiled Goal Context | Bộ nhớ đệm khóa đích chính xác & ngữ cảnh mục tiêu biên dịch |
| Exact Kernel | Exact Rational/Radical Chart-Metric Gram Kernel | Hạt nhân hình học chính xác hữu tỉ/căn thức theo mêtric Gram |
| `L0–L4` | Strict Uncached Multi-Layer Proof & Scene Verification | Kiểm chứng độc lập không cache đa tầng L0–L4 |
| Student Bundle | Answer-Free Interactive Construction Bundle (`student-construction-bundle/1`) | Gói hướng dẫn dựng hình không lộ đáp số cho học sinh |

## I6. Complete Threats to Validity & Methodological Limitations
1. **Dataset & Exposure Threats:** `ms_dev_stage_a` is inside `Rel98` training `pool_unified`, invalidating `development_185` as an out-of-sample `Rel98` test; `Holdout150`, `Fresh64`, `Fresh38`, and `Fresh56` have all been inspected during prior development cycles (`0` uninspected blind pools left in SS2 standalone).
2. **Method Equivalence Adjudication Threat:** The 37-pair suite is an internal mathematical post-fix regression test without an external panel of mathematics educators.
3. **Statistical Unit Threat:** Within `Holdout150`, `120` problems cluster into only `13` base structural templates (`cluster_perm p_Holm = 0.03125–1.0`); strong case-level significance does not imply large cluster-level sample size.
4. **Model 2 Domain & Capacity Limits:** `Rel98` is strictly linear (`hidden = 0`) with 18 zero-weight `rel_predicate_state` features, `3/20` long-horizon misranks on `P75_05_dpp_rhomb`, and `NOT_ESTABLISHED` end-to-end gain on curved solids.
5. **Operational Search & Deadline Bounds:** `max_depth=8` rejects valid >=9-step hosted-sphere combinations, and cooperative `planner.py:3325` polling gives ~1–3 ms timeout overshoot.
6. **Runtime & Systems Limits:** Windows qualification is inconclusive due to 6%–83% background CPU contention and hard59 p95 CI95 upper 1.2241; Linux `4c/4g` is `NOT_MEASURED`; integrated HTTP student answer disclosure blocker and H-1 end-to-end validation remain outside standalone SS2.
