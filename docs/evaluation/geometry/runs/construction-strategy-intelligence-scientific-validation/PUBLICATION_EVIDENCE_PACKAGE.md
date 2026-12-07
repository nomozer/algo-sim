# Publication Evidence Package: Strategy-Aware Goal-Directed 3D Geometry Construction

> **Generated programmatically from verified CSISV run JSONs (`llm_calls = 0`, `ALLOW_LIVE_AI = 0`).**

## 1. M0 Construction Strategy Intelligence & Method Equivalence (`B1`, `B6`)

- **Inventory (`B1`):** `35` declared operators (`33` v2 public, `2` research v3, `32` verified in regression pools); `40` declared goal kinds (`29` v2 public excl. unsupported, `10` research v3, `33` verified in pools).

- **Adjudicated Method Equivalence (`B6`, 28 pairs):** pre-fix `canonical_method_signature_v2` `19/28` (`0.6786`, `9` false splits) -> post-fix **`28/28` (`1.0000`)**, `0` false splits, `0` false merges.


## 2. 9-Arm Search Intelligence & Attribution Decomposition (`E1`–`E5`)

| Pool | Arm | Solved | Stage-A Mean Exp | Total Mean Exp | Cand Ops Mean | Plans | Distinct V2 Methods |
|---|---|---:|---:|---:|---:|---:|---:|
| `development_185` | `B0_V5_Optimized` | 171/185 | 3.8187 | 25.0819 | 73.9357 | 277 | 257 |
| `development_185` | `B_UCS_Matched` | 171/185 | 5.7895 | 22.3275 | 61.5789 | 276 | 254 |
| `development_185` | `B1_Symbolic_S2` | 171/185 | 3.9649 | 25.4444 | 68.0351 | 282 | 259 |
| `development_185` | `B2_M0_W128` | 171/185 | 4.8596 | 22.1637 | 51.076 | 308 | 285 |
| `development_185` | `B3_M0_Rel98_NoW128` | 171/185 | 3.2047 | 28.614 | 64.2573 | 309 | 288 |
| `development_185` | `B4_Reconciled_W128_Rel98` | 171/185 | 3.2047 | 22.3041 | 49.6667 | 309 | 288 |
| `development_185` | `B5_StrategyAware_M0` | 171/185 | 3.3509 | 21.7076 | 48.4561 | 308 | 285 |
| `development_185` | `B5_StrategyAware_Rel98` | 171/185 | 3.117 | 22.4327 | 48.6959 | 309 | 288 |
| `development_185` | `B5_StrategyAware_Novelty_Rel98` | 171/185 | 3.117 | 22.3626 | 49.3743 | 309 | 288 |
| `Holdout150` | `B0_V5_Optimized` | 120/150 | 8.5 | 15.4167 | 21.8 | 210 | 202 |
| `Holdout150` | `B_UCS_Matched` | 120/150 | 15.0167 | 17.7667 | 26.6083 | 210 | 202 |
| `Holdout150` | `B1_Symbolic_S2` | 120/150 | 10.5583 | 15.0083 | 20.1333 | 210 | 202 |
| `Holdout150` | `B2_M0_W128` | 120/150 | 12.6583 | 17.0167 | 26.7833 | 236 | 228 |
| `Holdout150` | `B3_M0_Rel98_NoW128` | 120/150 | 7.55 | 14.2583 | 19.45 | 236 | 228 |
| `Holdout150` | `B4_Reconciled_W128_Rel98` | 120/150 | 7.55 | 14.2583 | 19.45 | 236 | 228 |
| `Holdout150` | `B5_StrategyAware_M0` | 120/150 | 9.0833 | 14.575 | 19.4333 | 236 | 228 |
| `Holdout150` | `B5_StrategyAware_Rel98` | 120/150 | 5.6417 | 12.9 | 16.7667 | 236 | 228 |
| `Holdout150` | `B5_StrategyAware_Novelty_Rel98` | 120/150 | 5.6417 | 13.3167 | 17.4833 | 236 | 228 |
| `Fresh64` | `B0_V5_Optimized` | 52/58 | 4.4231 | 8.1346 | 11.4423 | 80 | 75 |
| `Fresh64` | `B_UCS_Matched` | 52/58 | 6.3077 | 9.0577 | 13.4615 | 80 | 73 |
| `Fresh64` | `B1_Symbolic_S2` | 52/58 | 4.9808 | 7.8462 | 10.1923 | 80 | 75 |
| `Fresh64` | `B2_M0_W128` | 52/58 | 5.0192 | 8.8077 | 12.1154 | 86 | 79 |
| `Fresh64` | `B3_M0_Rel98_NoW128` | 52/58 | 3.8654 | 8.2308 | 10.5577 | 86 | 82 |
| `Fresh64` | `B4_Reconciled_W128_Rel98` | 52/58 | 3.8654 | 8.2308 | 10.5577 | 86 | 82 |
| `Fresh64` | `B5_StrategyAware_M0` | 52/58 | 4.3077 | 8.5192 | 10.7115 | 86 | 79 |
| `Fresh64` | `B5_StrategyAware_Rel98` | 52/58 | 3.75 | 8.2308 | 10.3077 | 86 | 82 |
| `Fresh64` | `B5_StrategyAware_Novelty_Rel98` | 52/58 | 3.75 | 8.2885 | 10.5577 | 86 | 82 |
| `Fresh38_planner` | `B0_V5_Optimized` | 28/31 | 11.6071 | 80.0357 | 271.0714 | 41 | 41 |
| `Fresh38_planner` | `B_UCS_Matched` | 28/31 | 30.4286 | 73.0714 | 212.5357 | 41 | 41 |
| `Fresh38_planner` | `B1_Symbolic_S2` | 28/31 | 12.4643 | 78.3214 | 224.7143 | 51 | 47 |
| `Fresh38_planner` | `B2_M0_W128` | 28/31 | 25.75 | 83.6786 | 191.9643 | 53 | 49 |
| `Fresh38_planner` | `B3_M0_Rel98_NoW128` | 28/31 | 4.8214 | 112.7857 | 234.7143 | 53 | 49 |
| `Fresh38_planner` | `B4_Reconciled_W128_Rel98` | 28/31 | 4.8214 | 73.8929 | 161.0 | 53 | 49 |
| `Fresh38_planner` | `B5_StrategyAware_M0` | 28/31 | 5.4286 | 72.9286 | 161.5357 | 53 | 49 |
| `Fresh38_planner` | `B5_StrategyAware_Rel98` | 28/31 | 4.0357 | 73.4286 | 158.75 | 53 | 49 |
| `Fresh38_planner` | `B5_StrategyAware_Novelty_Rel98` | 28/31 | 4.0357 | 73.5357 | 161.0 | 53 | 49 |

### Holm-Bonferroni & 4000-Rep Cluster Bootstrap Contrasts

| Pool | Contrast | Common n | W / T / L (Stage-A) | Holm p | Cliff d | Boot Mean Ratio [95% CI] |
|---|---|---:|---|---:|---:|---|
| `development_185` | `C1_StratM0_vs_UCS` | 171 | 77/94/0 | 8.88622e-14 | -0.2758 | 0.5788 [0.4291, 0.7577] |
| `development_185` | `C2_StratM0_vs_W128M0` | 171 | 30/139/2 | 1.0975e-05 | -0.1114 | 0.6895 [0.4739, 0.9145] |
| `development_185` | `C3_Rel98_on_W128` | 171 | 35/136/0 | 7.98084e-07 | -0.1167 | 0.6594 [0.4516, 0.8828] |
| `development_185` | `C4_Rel98_on_StratM0` | 171 | 19/152/0 | 0.00025814 | -0.0227 | 0.9302 [0.8901, 0.9665] |
| `development_185` | `C5_CSISV_vs_Reconciled` | 171 | 14/154/3 | 0.207642 | -0.0223 | 0.9726 [0.9412, 0.9981] |
| `development_185` | `C6_W128_Effect_with_StratRel98` | 171 | 14/154/3 | 0.207642 | -0.0223 | 0.9726 [0.9412, 0.9981] |
| `development_185` | `C7_Novelty_vs_StratRel98` | 171 | 0/171/0 | 1.0 | 0.0 | 1.0 [1.0, 1.0] |
| `Holdout150` | `C1_StratM0_vs_UCS` | 120 | 72/48/0 | 8.60503e-13 | -0.1837 | 0.6049 [0.497, 0.7743] |
| `Holdout150` | `C2_StratM0_vs_W128M0` | 120 | 43/77/0 | 4.32236e-08 | -0.0961 | 0.7176 [0.6045, 0.8898] |
| `Holdout150` | `C3_Rel98_on_W128` | 120 | 66/54/0 | 7.76286e-12 | -0.1833 | 0.5964 [0.5328, 0.7202] |
| `Holdout150` | `C4_Rel98_on_StratM0` | 120 | 59/61/0 | 9.8148e-11 | -0.167 | 0.6211 [0.5155, 0.7865] |
| `Holdout150` | `C5_CSISV_vs_Reconciled` | 120 | 17/101/2 | 0.0015326 | -0.0486 | 0.7472 [0.5364, 1.014] |
| `Holdout150` | `C6_W128_Effect_with_StratRel98` | 120 | 17/101/2 | 0.0015326 | -0.0486 | 0.7472 [0.5364, 1.014] |
| `Holdout150` | `C7_Novelty_vs_StratRel98` | 120 | 0/120/0 | 1.0 | 0.0 | 1.0 [1.0, 1.0] |
| `Fresh64` | `C1_StratM0_vs_UCS` | 52 | 13/38/1 | 0.00244141 | -0.0762 | 0.6829 [0.529, 0.9094] |
| `Fresh64` | `C2_StratM0_vs_W128M0` | 52 | 9/43/0 | 0.015625 | -0.0488 | 0.8582 [0.7752, 0.9491] |
| `Fresh64` | `C3_Rel98_on_W128` | 52 | 15/37/0 | 0.000427246 | -0.1017 | 0.7701 [0.6647, 0.8837] |
| `Fresh64` | `C4_Rel98_on_StratM0` | 52 | 13/39/0 | 0.00146485 | -0.0732 | 0.8705 [0.8101, 0.9337] |
| `Fresh64` | `C5_CSISV_vs_Reconciled` | 52 | 4/48/0 | 0.375 | -0.0237 | 0.9701 [0.94, 0.9948] |
| `Fresh64` | `C6_W128_Effect_with_StratRel98` | 52 | 4/48/0 | 0.375 | -0.0237 | 0.9701 [0.94, 0.9948] |
| `Fresh64` | `C7_Novelty_vs_StratRel98` | 52 | 0/52/0 | 1.0 | 0.0 | 1.0 [1.0, 1.0] |
| `Fresh38_planner` | `C1_StratM0_vs_UCS` | 28 | 22/6/0 | 0.000283318 | -0.5217 | 0.1784 [0.0894, 0.7049] |
| `Fresh38_planner` | `C2_StratM0_vs_W128M0` | 28 | 6/22/0 | 0.125 | -0.074 | 0.2108 [0.124, 1.0] |
| `Fresh38_planner` | `C3_Rel98_on_W128` | 28 | 13/15/0 | 0.00146485 | -0.1569 | 0.1872 [0.1076, 0.9247] |
| `Fresh38_planner` | `C4_Rel98_on_StratM0` | 28 | 12/16/0 | 0.00244141 | -0.1135 | 0.7434 [0.5992, 0.9474] |
| `Fresh38_planner` | `C5_CSISV_vs_Reconciled` | 28 | 4/24/0 | 0.375 | -0.0268 | 0.837 [0.6912, 1.0] |
| `Fresh38_planner` | `C6_W128_Effect_with_StratRel98` | 28 | 4/24/0 | 0.375 | -0.0268 | 0.837 [0.6912, 1.0] |
| `Fresh38_planner` | `C7_Novelty_vs_StratRel98` | 28 | 0/28/0 | 1.0 | 0.0 | 1.0 [1.0, 1.0] |

## 3. Model 2 Stratified Efficiency, Counterfactual Ranking & 98D Representation Audit (`C1`–`C9`)

- **Selected Model 2 Disposition:** `FROZEN_REL98_REMAINS_PREFERRED` (Frozen Rel98 SHA-256 `efc30dde0009fd61...`).
- **Counterfactual & 98D Representation:** `32` multi-action groups (`20` poly, `12` curved), `46` pairs, within-group active features `46/98` (`52` state-constant), collision rate `0.0217`, Rel98 pairwise accuracy **`0.9783`** (curved: `1.0`), uniform k=3 scaling max abs diff `0.0`.


## 4. Educational Strategy Quality & Student-Safe Projection (`D1`–`D6`)

- **CICESQ 147-Case Quality Pool Preservation:** `147/147` solved, `251` plans, `514` proof auxiliaries -> `65` suppressed collinear duplicates -> `449` rendered scene aux (`3104` total scene objects), uncached L0-L4 `251/251`, leak-clean `251/251`, continuity issues `0`.


## 5. Independent Fresh Structural Corpus (`C1`–`C9`, 48 Cases) Generalization

| Arm | Pos Solved | Analytic Exact | Neg Refused | False Served | Stage-A Exp | Total Exp | L0-L4 Replay | Student Clean |
|---|---:|---:|---:|---:|---:|---:|---|---|
| `B_UCS_Matched` | 42/42 | 42/42 | 6/6 | 0 | 7.1905 | 8.4762 | not_applicable | not_applicable |
| `B1_Symbolic_S2` | 42/42 | 42/42 | 6/6 | 0 | 5.5952 | 7.6667 | not_applicable | not_applicable |
| `B2_M0_W128` | 42/42 | 42/42 | 6/6 | 0 | 6.6905 | 9.1667 | not_applicable | not_applicable |
| `B4_Reconciled_W128_Rel98` | 42/42 | 42/42 | 6/6 | 0 | 5.0238 | 8.0714 | not_applicable | not_applicable |
| `B5_StrategyAware_M0` | 42/42 | 42/42 | 6/6 | 0 | 5.119 | 8.2619 | not_applicable | not_applicable |
| `CSISV_SELECTED` | 42/42 | 42/42 | 6/6 | 0 | 4.0238 | 7.381 | 64/64 | 42/42 |

### Representative Examples Across Families (`C1`–`C9` Fresh Corpus)

| Cohort | Case ID | Status | Pred Answers | Expected Analytic Answers | Stage-A Exp | Total Exp | Plans | V2 Methods |
|---|---|---|---|---|---:|---:|---:|---:|
| `C1_oblique_polyhedra` | `CSISV_C1_OBLPYR_01` | `GOAL_VERIFIED` | `['35263a√65053/65053']` | `['35263a√65053/65053']` | 3 | 6 | 1 | 1 |
| `C2_deep_auxiliary_chains` | `CSISV_C2_PARSEC_01` | `GOAL_VERIFIED` | `['40723a²/4']` | `['40723a²/4']` | 4 | 4 | 1 | 1 |
| `C3_coupled_multigoal` | `CSISV_C3_MGPYR_01` | `GOAL_VERIFIED` | `['47959a√2/442', 'cos²=39601/97682', '10694857a³/3']` | `['47959a√2/442', 'cos²=39601/97682', '10694857a³/3']` | 7 | 14 | 3 | 3 |
| `C4_multistrategy_families` | `CSISV_C4_MSPYR_01` | `GOAL_VERIFIED` | `['57479a√115442/115442']` | `['57479a√115442/115442']` | 3 | 6 | 1 | 1 |
| `C5_hosted_sphere_sections` | `CSISV_C5_CIRCPYR_01` | `GOAL_VERIFIED` | `['3a√14611/2']` | `['3a√14611/2']` | 8 | 35 | 3 | 2 |
| `C6_curved_derived_solids` | `CSISV_C6_CSEC_01` | `GOAL_VERIFIED` | `['81π']` | `['81π']` | 4 | 4 | 1 | 1 |
| `C7_metric_chart_nonorth_isometric` | `CSISV_C7_GRAM_01` | `GOAL_VERIFIED` | `['2002a√6667665/444511']` | `['2002a√6667665/444511']` | 3 | 6 | 1 | 1 |
| `C8_invariance_transforms` | `CSISV_C8_SCALE_BASE` | `GOAL_VERIFIED` | `['40633a√83570/83570']` | `['40633a√83570/83570']` | 3 | 6 | 1 | 1 |
| `C9_negative_fail_closed` | `CSISV_C9_NEG_SPH_DISJ` | `DEGENERATE_CONSTRUCTION` | `[]` | `[]` | 1 | 1 | 0 | 0 |

## 6. Deterministic Work, Memory (`tracemalloc`) & Runtime Qualification (`G1`–`G6`)

- **Host Environment Probe (Non-Interference Observed):** Windows CPU load = `13.0%`, Docker daemon available = `False` (`failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; check if the path is correct and if the daemon is running: open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.`).
- **Deterministic Work & Memory Qualification:** `PASSED`.
- **Wall-Clock Non-Inferiority Verdict:** `RUNTIME_NON_INFERIORITY_INCONCLUSIVE` (Host Windows CPU load=13.0% (>15% idle ceiling or unavailable) and docker_daemon_available=False (failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; check if the path is correct and if the daemon is running: open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.) while SS1 Phase 9 runs undisturbed. Wall-clock non-inferiority cannot be overclaimed; deterministic work/memory metrics are strictly certified.).


| Runtime Arm (`wl185`, mp=3) | Solved | Sum FP Exp | Sum Tot Exp | Sum Cand Ops | Policy Calls / Skips | Peak tracemalloc KiB |
|---|---:|---:|---:|---:|---|---:|
| `shipped_v5_optimized` | 171/185 | 653 | 4100 | 12037 | 404 / 13 | 14364.74 |
| `exact_cicesq_rc` | 171/185 | 548 | 4158 | 9455 | 316 / 421 | 15032.9 |
| `reconciled_w128_cow_wu` | 171/185 | 548 | 3639 | 8157 | 281 / 408 | 11196.56 |
| `csisv_selected_candidate` | 171/185 | 533 | 3722 | 8130 | 255 / 459 | 12667.73 |
