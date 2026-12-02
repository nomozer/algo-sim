# SCIENTIFIC EVIDENCE MATRIX — Phase R

**Topic (VN):** *"Phương pháp tự động sinh chuỗi bước dựng hình không gian 3D dựa trên lập kế hoạch hướng mục tiêu và kiến trúc Neuro-Symbolic."*  
**Topic (EN):** *"Automatic Generation of 3D Geometric Construction Sequences Using Goal-Directed Neuro-Symbolic Planning."*  
**Honesty Rule:** Clearly separate deterministic symbolic contributions from Model 2 learned policy contributions, distinguish internal structural metrics from unmeasured human evaluation, and bound every optimality statement to `BEST_FOUND_UNDER_DEFINED_BUDGET`.

---

## Phase R Evidence Matrix (10 Pillars)

| # | Pillar | Implemented Mechanism | Empirical Evidence (Observed) | Primary Artifact(s) | Explicit Non-Claims / Bounds |
|---|---|---|---|---|---|
| **1** | **Goal-Directed Candidate Generation** | `DynamicConstructionPlanner` matches `GoalSpec` witnesses & unmet prerequisites (`planner.py`, `operators.py` `33` ops / `30` goals) | `P75`: `72/75 -> 75/75`; `Bridged_D144_DC_and_LFA12`: `73/88 -> 82/88`; `114/115` parser-complete Vietnamese corpus | `DYNAMIC_CONSTRUCTION_INTELLIGENCE_REPORT.md`, `GEOMETRY_FAILURE_CLOSURE.json` | Does not generate arbitrary creative theorems outside `33`-operator library |
| **2** | **Prerequisite Reasoning** | Backward plane/projection/bisector dependency synthesis & pending premise alignment (`ln_057..064`, `P75_34`) | `P75_34_proj_cuboid_foot` closed; `ln_057..064` `8/8` solved (`MISSING_PRECONDITION` -> `GOAL_VERIFIED`) | `GEOMETRY_FAILURE_CLOSURE.json`, `test_cycle1_closures_and_provenance.py` | Bounded by `SearchBudget(max_depth=8, max_expanded_states=250)` |
| **3** | **State-Dependent Action Selection** | V2 `construction-policy-features/2` (`133d` raw / `130d` compact) resolves `action_id` & goal/dependency/multi-goal state collisions (`G1–G4`) | Historical `vc79`: collisions `58 -> 27`, conflict pairs `13 -> 2`, Bayes ceiling `0.9211 -> 0.9825`; `dev_v6`: `58 -> 48` | `MODEL2_REPRESENTATION_ABLATION.json`, `policy.py` | `2` conflict pairs & `20` irreducible collision groups remain under `133d` |
| **4** | **Auxiliary Construction Reuse** | Canonical geometric key deduplication (`reusable = next(...)`) + `prune_to_goal_closure` (`P75_23`, `P75_47`) + `EXP-B1..B7` | `agv_cycle4` `M08` unused aux = `0/52` (`0.0%`), `M10` dup rate = `0.0`; `EXP-B1b` & `24/24` explainability probes pass; `MUT_G2_04` killed | `CONSTRUCTION_QUALITY_AND_SCENE3D_REPORT.md`, `AUTOMATED_GEOMETRY_VALIDATION.json` | Does not eliminate every conceivable suboptimal detour globally |
| **5** | **Multi-Step Composition** | Multi-goal ordering (`P75_47`), insphere linear solver + face contact (`lfa_nf_10`), finite conic classification (`H2`), multi-plan enumeration (`144` plans on `P75`) | `P75` multi-plan `>=2`: `41/75` (`144` plans); `indep_eval_v6`: `34/94` (`150` plans); `138` corpus: `60/60` multi-plan distinct labels | `MATCHED_POLICY_PERFORMANCE.json`, `VERIFIED_EXPERIENCE_AND_LEARNING_RESULTS.json` | Always-3-plan count is not forced (`M4`); valid problems may have `1–2` plans |
| **6** | **Learned Search Guidance** | Model 2 V6 linear candidate trained with K6 counterfactual + correction loss (`axo-construction-policy-v6-candidate.json`, `10,466` B) under identical planner | Matched `P75`: `Arm_4` `fp_exp 5.7333 -> 4.1467` (`9W/0L p=0.00391`), `Arm_5_Adaptive` `5.7333 -> 5.0133` (`8W/0L p=0.00781`); `indep_eval_v6`: `8W/0L p=0.00781` | `MATCHED_POLICY_PERFORMANCE.json`, `VERIFIED_EXPERIENCE_AND_LEARNING_RESULTS.json` | Adaptive V6 is an opt-in Owner-checkpoint candidate; default runtime stays unchanged until approved |
| **7** | **Verified Experience** | Strict isolation of `dev_v6` (`84` problems) vs `eval_v6` (`94` problems) with `0` family/cluster/geometry signature overlap; `BUDGET_EXHAUSTED` excluded from negative labels | `K6 Arm 4` improves online `eval_v6` `fp_exp` `3.2021 -> 2.9149` (`max 35 -> 23`) and `Arm 4` improves `P75` max exp `92 -> 27` | `VERIFIED_EXPERIENCE_AND_LEARNING_RESULTS.json`, `run_model2_v6_campaign.py` | Compact MLP16 (`2.9681`) did not beat linear `133d` (`2.9043`) — no neural escalation justified |
| **8** | **Mathematical Correctness** | Exact `Fraction`/`Radical` Gram kernel, zero LLM execution, L0–L4 strict replay + independent pure-`Fraction` oracle | `0` wrong-served across ALL runs (`701` hist, `222+36` prop, `140+16` meta, `138` VN, `P75`, `S2_48`, `D144`, `eval_v6`); `22/22` mutants killed (`1.0`) | `AUTOMATED_GEOMETRY_VALIDATION.json`, `MATCHED_POLICY_PERFORMANCE.json` | No symbolic authority bypass (`G1=true`) |
| **9** | **Construction Explainability** | Cycle 1 `presentation_l5_and_method_labels.patch` + Cycle 4 H2 Scene3D closure (`e3065835b`) + Vitest + Chromium WebGL | `agv_cycle4`: `L5=26/26`, `L6=26/26`, `J1–J8=26/26`; `138` corpus: `mean_internal_rubric=30.86/32`; `5/5` Vitest (`116/116`); `20/20` Playwright WebGL | `CONSTRUCTION_QUALITY_AND_SCENE3D_REPORT.md` | **`EXTERNAL_PEDAGOGICAL_VALIDATION = NOT_MEASURED`**; **`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`** |
| **10** | **Performance & Efficiency** | Exclusive L1 timers (`policy_gate_ms`, `policy_feature_ms`, `policy_score_ms`), fused sparse V2 dot product, single-candidate skip | `Arm_5_Adaptive_Learned_V6` on `P75`: `0.448ms` total policy overhead (`0.0025 + 0.0 + 0.4453`), `p95=269.426ms`, `full_ms_median_delta = -0.6615ms` vs M0 (`144` plans) | `MATCHED_POLICY_PERFORMANCE.json`, `policy.py`, `planner.py` | On `D144_DC` (`n=82`), Adaptive V6 `p95=418.254ms` > M0 `303.163ms` when full multi-plan search dominates |

---

## Attribution Discipline Summary

- **Attributed strictly to deterministic symbolic / engineering work (Cycles 1, 3, 4):**
  - `Prospective_75` solve rate `72/75 -> 75/75`
  - `Bridged_D144_DC_and_LFA12` solve rate `73/88 -> 82/88`
  - `L5` explainability `21/26 -> 26/26`
  - `H1`, `H2` (incl. `e3065835b` Scene3D fix), `H3` capabilities
- **Attributed strictly to Model 2 Representation & Policy Learning (Cycle 2):**
  - `vc79` collision reduction `58 -> 27`, conflict pairs `13 -> 2`
  - Expansion efficiency improvements on `Prospective_75` (`8W/0L` adaptive, `9W/0L` full, `p < 0.01`), `eval_v6` (`8W/0L p=0.00781`), `S2_48`, and `Bridged_D144_DC_and_LFA12` while keeping `100%` answer equivalence and `L0–L4` parity with `M0`.
- **Unclaimed / Future Coordination:** Live HTTP product acceptance (`PRODUCTION_DEPLOYMENT_VERIFIED = NO`), human teacher evaluation (`NOT_MEASURED`), and independent `H-1` validation (`NOT_MEASURED`).
