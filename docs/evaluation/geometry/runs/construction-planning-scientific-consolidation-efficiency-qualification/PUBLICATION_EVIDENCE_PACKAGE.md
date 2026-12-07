# Publication Evidence Package: Learning-Guided Symbolic 3D Construction Planning (`Axo SS2 / CPSEQ`)

> Generated strictly programmatically from verified offline Cycle 0–5 JSON artifacts (`llm_calls = 0`, `ALLOW_LIVE_AI = 0`, zero local filesystem path leakage).

## J1 / Table 1: Isolated Stage-B Continuation Progress Window (`W128`) Attribution (`A2`)

| Pool | Common Solved | Stage-A `fp` Bit-Identical | Stage-B `W128 ON` Tot Mean | `W128 OFF` Tot Mean | Stage-B W / T / L | Wilcoxon `p` | Paired `r_rb` |
|---|---:|---|---:|---:|---|---:|---:|
| `development_185` | 171 | `True` | 22.4327 | 28.7544 | 12/159/0 | 0.000488281 | -1.0 |
| `Holdout150` | 120 | `True` | 12.9 | 12.9 | 0/120/0 | 1.0 | None |
| `Fresh64` | 52 | `True` | 8.2308 | 8.2308 | 0/52/0 | 1.0 | None |
| `Fresh38_planner` | 28 | `True` | 73.4286 | 113.0714 | 10/18/0 | 0.00195312 | -1.0 |
| `CSISV_Fresh48` | 42 | `True` | 7.381 | 7.381 | 0/42/0 | 1.0 | None |

## J1 / Table 2: Cycle 1 `O1+O2` Computational Efficiency & Exact Parity (`hard59`, `cProfile`, Clean Wall)

| Arm (`hard59`) | Clean Wall (ms) | Ratio vs B4 Reconciled | Speedup vs B5 Frozen CSISV | Heuristic Parity Checks | `max_abs_diff` | Clean Peak `tracemalloc` (MiB) |
|---|---:|---:|---:|---:|---:|---:|
| `B4_Reconciled_M0` | 3973.37 | 1.0000 | — | — | — | 2.827 |
| `B5_Frozen_CSISV_M0` | 2529.96 | 0.6367 | 1.0000 | — | — | 2.731 |
| **`B7_CPSEQ_O1_O2_M0`** | **2429.49** | **0.6114** | **1.0414x** | 8672 | 0.0 | 3.237 |

### Exact `cProfile` Component Breakdown (`hard59`, ms / calls)

| Hot Component | `B4 Reconciled` | `B5 Frozen CSISV` | **`B7 CPSEQ (O1+O2)`** |
|---|---:|---:|---:|
| `compute_strategy_aware_heuristic_fast` | 0.0 (0) | 0.0 (0) | 1050.602 (1751) |
| `compute_strategy_aware_heuristic` | 0.0 (0) | 1341.442 (1751) | 0.0 (0) |
| `build_strategy_aware_prerequisite_plan` | 0.0 (0) | 1004.166 (2068) | 292.425 (510) |
| `_is_goal_satisfied_fast` | 470.85 (3349) | 590.139 (2750) | 214.493 (2750) |
| `_resolve_line_obj_exact` | 0.0 (0) | 406.334 (1082) | 34.505 (716) |
| `_resolve_plane_obj` | 727.897 (5195) | 609.644 (4623) | 106.187 (2694) |
| `_resolve_object_by_ref` | 522.419 (4764) | 424.535 (4233) | 198.24 (4233) |
| `Plane3.signed_eval` | 1238.403 (55688) | 1086.281 (50211) | 891.196 (25839) |
| `Vec3.cross` | 290.927 (12032) | 548.651 (22260) | 342.336 (10254) |

## J1 / Table 3: Multi-Goal Construction Intelligence & Triangulation (`Phase C`)

| Suite & Arm | Pos Solved | Neg Refused | L0–L4 Clean | Student Zero-Leak | Shared Interm. Nodes | Stage-A `fp` Mean | Total `tot` Mean | Wall Sum (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Dev18 `MG_A_Base_NoShare_NoFocus` | 14/14 | 4/4 | 14/14 | 14/14 | 7/14 | 7.8571 | 19.0714 | 495.08 |
| Dev18 `MG_B_FocusOnly` | 14/14 | 4/4 | 14/14 | 14/14 | 7/14 | 7.8571 | 14.8571 | 443.69 |
| Dev18 `MG_C_Reconciled_ShareFocus` | 14/14 | 4/4 | 14/14 | 14/14 | 7/14 | 8.0 | 15.0 | 456.61 |
| Dev18 `MG_D_CPSEQ_M0_ShareFocus` | 14/14 | 4/4 | 14/14 | 14/14 | 7/14 | 5.1429 | 15.0 | 377.81 |
| Dev18 `MG_E_CPSEQ_Rel98_ShareFocus` | 14/14 | 4/4 | 14/14 | 14/14 | 7/14 | 4.2857 | 14.5 | 401.87 |
| `wl185` MG13 `MG_A_Base_NoShare_NoFocus` | 13/13 | — | 13/13 | 13/13 | — | 17.0769 | 59.0 | — |
| `wl185` MG13 `MG_B_FocusOnly` | 13/13 | — | 13/13 | 13/13 | — | 17.0769 | 58.0 | — |
| `wl185` MG13 `MG_C_Reconciled_ShareFocus` | 13/13 | — | 13/13 | 13/13 | — | 20.0 | 58.0769 | — |
| `wl185` MG13 `MG_D_CPSEQ_M0_ShareFocus` | 13/13 | — | 13/13 | 13/13 | — | 5.1538 | 51.4615 | — |
| `wl185` MG13 `MG_E_CPSEQ_Rel98_ShareFocus` | 13/13 | — | 13/13 | 13/13 | — | 4.2308 | 57.5385 | — |

## J2 / Table 4: Model 2 Non-Circular M0 Counterfactual & Stratified Long-Horizon Audit (`Phase D`)

- **Frozen `Rel98` (`hidden = 0`):** SHA-256 `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580` (`FROZEN_REL98_REMAINS_PREFERRED`, `no_additional_training_justified = True`).
- **Counterfactual 6-Class Oracle (pure M0 `guide=None`):** `50` groups, `73` pairs -> **70/73 (`0.9589`)**, collision rate `0.0`.
- **Long-Horizon Pairwise (`min_remaining >= 2` / `>= 3`):** `17/20 (0.85)` / `10/13 (0.7692)`.

| Pool / Stratum | Cases | Matched `M0` `fp` Mean | `Rel98` `fp` Mean | `M0` `tot` Mean | `Rel98` `tot` Mean | Stage-A W / T / L (`Rel98 vs M0`) | Mean Policy Calls |
|---|---:|---:|---:|---:|---:|---|---:|
| `development_185` / `all_solved` | 171 | 3.3509 | 3.117 | 21.7076 | 22.4327 | 19/152/0 | 1.5906 |
| `development_185` / `deep_horizon_fp_ge6` | 14 | 9.7143 | 7.5714 | 30.7857 | 30.0 | 9/5/0 | 7.5 |
| `development_185` / `non_trivial_fp_ge4` | 55 | 5.8 | 5.0727 | 17.2545 | 16.8727 | 19/36/0 | 2.6182 |
| `development_185` / `policy_invoked_multiaction` | 41 | 5.9756 | 5.0 | 26.9268 | 28.8537 | 19/22/0 | 6.6341 |
| `Holdout150` / `all_solved` | 120 | 9.0833 | 5.6417 | 14.575 | 12.9 | 59/61/0 | 2.175 |
| `Holdout150` / `deep_horizon_fp_ge6` | 61 | 14.2951 | 7.623 | 22.459 | 19.1639 | 53/8/0 | 3.8852 |
| `Holdout150` / `non_trivial_fp_ge4` | 98 | 10.551 | 6.3367 | 17.0 | 14.949 | 59/39/0 | 2.5714 |
| `Holdout150` / `policy_invoked_multiaction` | 81 | 11.5679 | 6.4691 | 19.1111 | 16.6296 | 59/22/0 | 3.2222 |

## J2 / Table 5: Curved Multi-Action & 98D Feature Representation Audit (`D4`–`D8`)

- **Curved Multi-Action E2E (`10` cases across 4 subfamilies):** solved `8/10` (`2` sphere-hosted pyramids hit `250`-state cap), `6` cases invoked `Rel98` (`30` total calls), L0–L4 & student zero-leak `8/8`. **Crucial negative/null E2E finding:** across all `8` solved curved cases, `cpseq_rel98_fp == cpseq_m0_fp` (`0` Stage-A E2E reduction -> `CURVED_DOMAIN_LEARNED_GAIN_NOT_ESTABLISHED`), even though pairwise counterfactual accuracy on curved slice is `6/6 (1.0)`.

- **98D Representation:** `48/98` state-constant (`rel_predicate_state` 18 dims `weight_l2=0.0`), `24/98` always zero; scale invariance `k=3` max diff `0.0` (poly) / `0.0` (curved).

| Semantic Group | Dims | Weight L2 | State-Varying Dims | Mean Firing Rate | Ablation $\Delta$Acc (All) | Ablation $\Delta$Acc (LH $\ge 2$) |
|---|---:|---:|---:|---:|---:|---:|
| `base_op_and_search` | 16 | 3.1421 | 7 | 0.5164 | -0.0137 | -0.05 |
| `cat_object_types` | 7 | 1.6449 | 6 | 0.1429 | -0.0137 | 0.0 |
| `g1_to_g4_goal_heuristic` | 29 | 4.4128 | 23 | 0.5236 | -0.0137 | 0.05 |
| `g6_prerequisite_dag` | 10 | 3.3994 | 6 | 0.5283 | -0.0548 | -0.05 |
| `rel_predicate_state` | 18 | 0.0 | 0 | 0.0928 | 0.0 | 0.0 |
| `v3_structural` | 8 | 3.0131 | 7 | 0.3347 | 0.0 | 0.0 |
| `v5_domain_and_metric` | 10 | 2.6968 | 1 | 0.3 | 0.0 | 0.0 |

## J3 / Table 6: Fresh 37-Pair Method Equivalence (`0` CSISV Overlap) & 147-Case Educational Quality (`Phase E`)

- **Adjudication Provenance:** `INTERNAL_MATHEMATICAL_ADJUDICATION_NOT_EXTERNAL_EXPERT_REVIEW` | Disjointness vs CSISV 28 pairs: `pair_id_overlap = 0`, `synthetic_sig_pair_overlap = 0`.
- **Accuracy (`37` pairs, `9` categories):** Pre-fix `35/37 (0.9459)` -> Post-fix **`36/37 (0.973)`**, `0` false splits, `0` false merges (single residual `CP_EQ_05_comm_centroid_3pts` is an expected symmetric `GIVEN`-role identity mapped identically both pre & post fix).

| Educational Quality Arm (`147` cases) | Solved | Plans | Uncached L0–L4 | Student Zero-Leak | Proof Aux | Suppressed Collinear Aux | Continuity Issues |
|---|---:|---:|---:|---:|---:|---:|---:|
| `B4b_Reconciled_Rel98` | 147/147 | 251 | 251/251 | 147/147 | 515 | 66 | 0 |
| `B5b_Frozen_CSISV_Rel98` | 147/147 | 251 | 251/251 | 147/147 | 514 | 65 | 0 |
| `B7_CPSEQ_M0` | 147/147 | 251 | 251/251 | 147/147 | 514 | 65 | 0 |
| `B7b_CPSEQ_Rel98` | 147/147 | 251 | 251/251 | 147/147 | 514 | 65 | 0 |

## J3 / Table 7: Multi-Pool 14-Arm Comparative Matrix (`all-input` & `common-solved`, Phase F)

| Pool | Arm | Solved / Input | All-Input `fp` Mean | Common-Solved `fp` Mean | Common-Solved `tot` Mean | Plans | Distinct V2 Methods |
|---|---|---:|---:|---:|---:|---:|---:|
| `development_185` | `B0_HeuristicDisabled_M0` | 171/185 | 5.7895 | 5.7895 | 22.3275 | 276 | 254 |
| `development_185` | `B1_Shipped_Optimized_M0` | 171/185 | 3.9649 | 3.9649 | 25.0292 | 277 | 257 |
| `development_185` | `B2_Shipped_V5_Guided` | 171/185 | 3.8187 | 3.8187 | 25.0819 | 277 | 257 |
| `development_185` | `B4b_Reconciled_W128_Rel98` | 171/185 | 3.2047 | 3.2047 | 22.3041 | 309 | 288 |
| `development_185` | `B5b_Frozen_CSISV_Rel98` | 171/185 | 3.117 | 3.117 | 22.4327 | 309 | 288 |
| `development_185` | `B7_CPSEQ_M0` | 171/185 | 3.3509 | 3.3509 | 21.7076 | 308 | 285 |
| `development_185` | `B7b_CPSEQ_Rel98` | 171/185 | 3.117 | 3.117 | 22.4327 | 309 | 288 |
| `Holdout150` | `B0_HeuristicDisabled_M0` | 120/150 | 15.0167 | 15.0167 | 17.7667 | 210 | 202 |
| `Holdout150` | `B1_Shipped_Optimized_M0` | 120/150 | 10.5583 | 10.5583 | 15.0083 | 210 | 202 |
| `Holdout150` | `B2_Shipped_V5_Guided` | 120/150 | 8.5 | 8.5 | 15.4167 | 210 | 202 |
| `Holdout150` | `B4b_Reconciled_W128_Rel98` | 120/150 | 7.55 | 7.55 | 14.2583 | 236 | 228 |
| `Holdout150` | `B5b_Frozen_CSISV_Rel98` | 120/150 | 5.6417 | 5.6417 | 12.9 | 236 | 228 |
| `Holdout150` | `B7_CPSEQ_M0` | 120/150 | 9.0833 | 9.0833 | 14.575 | 236 | 228 |
| `Holdout150` | `B7b_CPSEQ_Rel98` | 120/150 | 5.6417 | 5.6417 | 12.9 | 236 | 228 |
| `Fresh64` | `B0_HeuristicDisabled_M0` | 52/58 | 6.3077 | 6.3077 | 9.0577 | 80 | 73 |
| `Fresh64` | `B1_Shipped_Optimized_M0` | 52/58 | 4.9808 | 4.9808 | 7.8462 | 80 | 75 |
| `Fresh64` | `B2_Shipped_V5_Guided` | 52/58 | 4.4231 | 4.4231 | 8.1346 | 80 | 75 |
| `Fresh64` | `B4b_Reconciled_W128_Rel98` | 52/58 | 3.8654 | 3.8654 | 8.2308 | 86 | 82 |
| `Fresh64` | `B5b_Frozen_CSISV_Rel98` | 52/58 | 3.75 | 3.75 | 8.2308 | 86 | 82 |
| `Fresh64` | `B7_CPSEQ_M0` | 52/58 | 4.3077 | 4.3077 | 8.5192 | 86 | 79 |
| `Fresh64` | `B7b_CPSEQ_Rel98` | 52/58 | 3.75 | 3.75 | 8.2308 | 86 | 82 |
| `Fresh38_planner` | `B0_HeuristicDisabled_M0` | 28/31 | 30.4286 | 30.4286 | 73.0714 | 41 | 41 |
| `Fresh38_planner` | `B1_Shipped_Optimized_M0` | 28/31 | 12.4643 | 12.4643 | 80.5714 | 41 | 41 |
| `Fresh38_planner` | `B2_Shipped_V5_Guided` | 28/31 | 11.6071 | 11.6071 | 80.0357 | 41 | 41 |
| `Fresh38_planner` | `B4b_Reconciled_W128_Rel98` | 28/31 | 4.8214 | 4.8214 | 73.8929 | 53 | 49 |
| `Fresh38_planner` | `B5b_Frozen_CSISV_Rel98` | 28/31 | 4.0357 | 4.0357 | 73.4286 | 53 | 49 |
| `Fresh38_planner` | `B7_CPSEQ_M0` | 28/31 | 5.4286 | 5.4286 | 72.9286 | 53 | 49 |
| `Fresh38_planner` | `B7b_CPSEQ_Rel98` | 28/31 | 4.0357 | 4.0357 | 73.4286 | 53 | 49 |
| `CSISV_Fresh48` | `B0_HeuristicDisabled_M0` | 42/47 | 7.1905 | 7.1905 | 8.4762 | 59 | 55 |
| `CSISV_Fresh48` | `B1_Shipped_Optimized_M0` | 42/47 | 5.5952 | 5.5952 | 7.6667 | 59 | 56 |
| `CSISV_Fresh48` | `B2_Shipped_V5_Guided` | 42/47 | 4.7857 | 4.7857 | 8.381 | 59 | 56 |
| `CSISV_Fresh48` | `B4b_Reconciled_W128_Rel98` | 42/47 | 5.0238 | 5.0238 | 8.0714 | 64 | 61 |
| `CSISV_Fresh48` | `B5b_Frozen_CSISV_Rel98` | 42/47 | 4.0238 | 4.0238 | 7.381 | 64 | 61 |
| `CSISV_Fresh48` | `B7_CPSEQ_M0` | 42/47 | 5.119 | 5.119 | 8.2619 | 64 | 60 |
| `CSISV_Fresh48` | `B7b_CPSEQ_Rel98` | 42/47 | 4.0238 | 4.0238 | 7.381 | 64 | 61 |

## J3 / Table 8: Paired Unconfounded Attribution Contrasts (`Holdout150` & `Fresh38_planner` + Holm-Bonferroni)

| Pool | Contrast | Common `n` | Stage-A W/T/L | Wilcoxon `p_Holm` | Cluster Perm `p_Holm` | Paired `r_rb` | CLIFF `delta` (Unpaired) | Cluster Boot Mean Ratio `[95% CI]` |
|---|---|---:|---|---:|---:|---:|---:|---|
| `development_185` | `C1_CPSEQ_M0_vs_HeuristicDisabled` | 171 | 77/94/0 | 1.01557e-13 | 0.00079992 | -1.0 | -0.2758 | 0.5788 `[0.4275, 0.7556]` |
| `development_185` | `C2_CPSEQ_StrategyAware_M0_vs_Reconciled_M0` | 171 | 30/139/2 | 1.317e-05 | 0.00079992 | -0.9356 | -0.1114 | 0.6895 `[0.4745, 0.9198]` |
| `development_185` | `C3_Rel98_on_Reconciled_W128` | 171 | 35/136/0 | 9.31098e-07 | 0.00079992 | -1.0 | -0.1167 | 0.6594 `[0.4509, 0.8838]` |
| `development_185` | `C4_Rel98_on_CPSEQ` | 171 | 19/152/0 | 0.000322674 | 0.00079992 | -1.0 | -0.0227 | 0.9302 `[0.8898, 0.9666]` |
| `development_185` | `C5_CPSEQ_Rel98_vs_Reconciled_Rel98` | 171 | 14/154/3 | 0.276856 | 0.270264 | -0.4967 | -0.0223 | 0.9726 `[0.9422, 0.9982]` |
| `development_185` | `C6_W128_Isolated_with_CPSEQ_Rel98` | 171 | 0/171/0 | 1.0 | 1.0 | None | 0.0 | 1.0 `[1.0, 1.0]` |
| `development_185` | `C7_Novelty_on_StratAware_Rel98` | 171 | 0/171/0 | 1.0 | 1.0 | None | 0.0 | 1.0 `[1.0, 1.0]` |
| `development_185` | `C8_CPSEQ_vs_Frozen_CSISV_Rel98` | 171 | 0/171/0 | 1.0 | 1.0 | None | 0.0 | 1.0 `[1.0, 1.0]` |
| `Holdout150` | `C1_CPSEQ_M0_vs_HeuristicDisabled` | 120 | 72/48/0 | 9.83432e-13 | 0.0546875 | -1.0 | -0.1837 | 0.6049 `[0.4972, 0.7814]` |
| `Holdout150` | `C2_CPSEQ_StrategyAware_M0_vs_Reconciled_M0` | 120 | 43/77/0 | 5.40295e-08 | 0.15625 | -1.0 | -0.0961 | 0.7176 `[0.6063, 0.8832]` |
| `Holdout150` | `C3_Rel98_on_Reconciled_W128` | 120 | 66/54/0 | 9.05667e-12 | 0.03125 | -1.0 | -0.1833 | 0.5964 `[0.5313, 0.7138]` |
| `Holdout150` | `C4_Rel98_on_CPSEQ` | 120 | 59/61/0 | 1.17778e-10 | 0.0546875 | -1.0 | -0.167 | 0.6211 `[0.5173, 0.7826]` |
| `Holdout150` | `C5_CPSEQ_Rel98_vs_Reconciled_Rel98` | 120 | 17/101/2 | 0.00204347 | 1.0 | -0.9053 | -0.0486 | 0.7472 `[0.5368, 1.0128]` |
| `Holdout150` | `C6_W128_Isolated_with_CPSEQ_Rel98` | 120 | 0/120/0 | 1.0 | 1.0 | None | 0.0 | 1.0 `[1.0, 1.0]` |
| `Holdout150` | `C7_Novelty_on_StratAware_Rel98` | 120 | 0/120/0 | 1.0 | 1.0 | None | 0.0 | 1.0 `[1.0, 1.0]` |
| `Holdout150` | `C8_CPSEQ_vs_Frozen_CSISV_Rel98` | 120 | 0/120/0 | 1.0 | 1.0 | None | 0.0 | 1.0 `[1.0, 1.0]` |
| `Fresh64` | `C1_CPSEQ_M0_vs_HeuristicDisabled` | 52 | 13/38/1 | 0.00292969 | 0.00292969 | -0.9619 | -0.0762 | 0.6829 `[0.527, 0.9091]` |
| `Fresh64` | `C2_CPSEQ_StrategyAware_M0_vs_Reconciled_M0` | 52 | 9/43/0 | 0.0195312 | 0.0195312 | -1.0 | -0.0488 | 0.8582 `[0.7755, 0.9474]` |
| `Fresh64` | `C3_Rel98_on_Reconciled_W128` | 52 | 15/37/0 | 0.000488282 | 0.000488282 | -1.0 | -0.1017 | 0.7701 `[0.6637, 0.8844]` |
| `Fresh64` | `C4_Rel98_on_CPSEQ` | 52 | 13/39/0 | 0.00170899 | 0.00170899 | -1.0 | -0.0732 | 0.8705 `[0.8085, 0.9368]` |
| `Fresh64` | `C5_CPSEQ_Rel98_vs_Reconciled_Rel98` | 52 | 4/48/0 | 0.5 | 0.5 | -1.0 | -0.0237 | 0.9701 `[0.9412, 0.9949]` |
| `Fresh64` | `C6_W128_Isolated_with_CPSEQ_Rel98` | 52 | 0/52/0 | 1.0 | 1.0 | None | 0.0 | 1.0 `[1.0, 1.0]` |
| `Fresh64` | `C7_Novelty_on_StratAware_Rel98` | 52 | 0/52/0 | 1.0 | 1.0 | None | 0.0 | 1.0 `[1.0, 1.0]` |
| `Fresh64` | `C8_CPSEQ_vs_Frozen_CSISV_Rel98` | 52 | 0/52/0 | 1.0 | 1.0 | None | 0.0 | 1.0 `[1.0, 1.0]` |
| `Fresh38_planner` | `C1_CPSEQ_M0_vs_HeuristicDisabled` | 28 | 22/6/0 | 0.000323792 | 0.015625 | -1.0 | -0.5217 | 0.1784 `[0.0897, 0.7]` |
| `Fresh38_planner` | `C2_CPSEQ_StrategyAware_M0_vs_Reconciled_M0` | 28 | 6/22/0 | 0.15625 | 1.0 | -1.0 | -0.074 | 0.2108 `[0.1249, 1.0]` |
| `Fresh38_planner` | `C3_Rel98_on_Reconciled_W128` | 28 | 13/15/0 | 0.00170899 | 0.0546875 | -1.0 | -0.1569 | 0.1872 `[0.1081, 0.9247]` |
| `Fresh38_planner` | `C4_Rel98_on_CPSEQ` | 28 | 12/16/0 | 0.00292969 | 0.09375 | -1.0 | -0.1135 | 0.7434 `[0.6008, 0.9432]` |
| `Fresh38_planner` | `C5_CPSEQ_Rel98_vs_Reconciled_Rel98` | 28 | 4/24/0 | 0.5 | 1.0 | -1.0 | -0.0268 | 0.837 `[0.6942, 1.0]` |
| `Fresh38_planner` | `C6_W128_Isolated_with_CPSEQ_Rel98` | 28 | 0/28/0 | 1.0 | 1.0 | None | 0.0 | 1.0 `[1.0, 1.0]` |
| `Fresh38_planner` | `C7_Novelty_on_StratAware_Rel98` | 28 | 0/28/0 | 1.0 | 1.0 | None | 0.0 | 1.0 `[1.0, 1.0]` |
| `Fresh38_planner` | `C8_CPSEQ_vs_Frozen_CSISV_Rel98` | 28 | 0/28/0 | 1.0 | 1.0 | None | 0.0 | 1.0 `[1.0, 1.0]` |
| `CSISV_Fresh48` | `C1_CPSEQ_M0_vs_HeuristicDisabled` | 42 | 9/33/0 | 0.03125 | 0.125 | -1.0 | -0.0261 | 0.7119 `[0.5725, 0.9489]` |
| `CSISV_Fresh48` | `C2_CPSEQ_StrategyAware_M0_vs_Reconciled_M0` | 42 | 7/35/0 | 0.078125 | 0.3125 | -1.0 | -0.0147 | 0.7651 `[0.6357, 0.9752]` |
| `CSISV_Fresh48` | `C3_Rel98_on_Reconciled_W128` | 42 | 8/34/0 | 0.0546875 | 0.21875 | -1.0 | -0.0312 | 0.7509 `[0.6476, 0.9333]` |
| `CSISV_Fresh48` | `C4_Rel98_on_CPSEQ` | 42 | 8/34/0 | 0.0546875 | 0.21875 | -1.0 | -0.0278 | 0.786 `[0.6403, 0.958]` |
| `CSISV_Fresh48` | `C5_CPSEQ_Rel98_vs_Reconciled_Rel98` | 42 | 3/39/0 | 1.0 | 1.0 | -1.0 | -0.0062 | 0.8009 `[0.5932, 1.0]` |
| `CSISV_Fresh48` | `C6_W128_Isolated_with_CPSEQ_Rel98` | 42 | 0/42/0 | 1.0 | 1.0 | None | 0.0 | 1.0 `[1.0, 1.0]` |
| `CSISV_Fresh48` | `C7_Novelty_on_StratAware_Rel98` | 42 | 0/42/0 | 1.0 | 1.0 | None | 0.0 | 1.0 `[1.0, 1.0]` |
| `CSISV_Fresh48` | `C8_CPSEQ_vs_Frozen_CSISV_Rel98` | 42 | 0/42/0 | 1.0 | 1.0 | None | 0.0 | 1.0 `[1.0, 1.0]` |

## J4 / Table 9: Locked Fresh Structural Confirmatory Corpus (`56` Cases, `12` Regimes, `0/11` Overlap)

| Arm | Pos Solved | Analytic Exact | Neg Refused | Uncached L0–L4 | Student Zero-Leak | Stage-A `fp` Mean | Total `tot` Mean | Sum Wall (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `B0_HeuristicDisabled_M0` | 50/50 | 50/50 | 6/6 | 71/71 | 50/50 | 6.6 | 8.0 | 646.85 |
| `B1_Shipped_Optimized_M0` | 50/50 | 50/50 | 6/6 | 71/71 | 50/50 | 5.34 | 7.56 | 745.5 |
| `B2_Shipped_V5_Guided` | 50/50 | 50/50 | 6/6 | 71/71 | 50/50 | 4.66 | 8.16 | 939.62 |
| `B4b_Reconciled_W128_Rel98` | 50/50 | 50/50 | 6/6 | 76/76 | 50/50 | 4.62 | 8.18 | 824.4 |
| `B5b_Frozen_CSISV_Rel98` | 50/50 | 50/50 | 6/6 | 76/76 | 50/50 | 3.78 | 7.6 | 790.12 |
| `B7_CPSEQ_M0` | 50/50 | 50/50 | 6/6 | 76/76 | 50/50 | 4.7 | 8.34 | 723.02 |
| `CPSEQ_SELECTED` | 50/50 | 50/50 | 6/6 | 76/76 | 50/50 | 3.78 | 7.6 | 729.87 |

## J5 / Table 10: Windows 5-Round Latin-Square Runtime, `wl24` E2E Breakdown, Memory & Deadline Recovery (`Phase G`)

| Arm (`wl185`) | `mp=1` Mean Wall (ms) | `mp=3` Mean Wall (ms) | `mp=3` Hard59 Mean (ms) | `wl24` Plan (ms) | `wl24` E2E Verify+Proj (ms) | `wl24` Complete Bundle (ms) | Peak `tracemalloc` (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `B1_Shipped_V5_Optimized` | 1387.48 | 8559.18 | 2323.32 | 653.17 | 291.72 | 944.9 | 16.7113 |
| `B4b_Reconciled_W128_Rel98` | 1428.92 | 6314.33 | 2010.28 | 601.02 | 324.11 | 925.13 | 12.3735 |
| `B5b_Frozen_CSISV_Rel98` | 1385.55 | 6479.61 | 2150.2 | 608.88 | 319.3 | 928.17 | 12.1864 |
| `B7b_CPSEQ_Rel98` | 1275.42 | 5544.66 | 1899.86 | 562.87 | 349.89 | 912.76 | 12.4113 |

- **Host Contention & Linux Caveat:** `RUNTIME_NON_INFERIORITY_INCONCLUSIVE_ON_CONTENDED_HOST` (`quiet_host_cpu_le_15pct_all_rounds = False`, CPU samples observed `72.0%` max in `mp=1`, `43.0%` max in `mp=3`); `LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED` (`docker_daemon_available = False`).
- **Deadline Recovery:** tight `1ms` stopped at `SEARCH_TIMEOUT` (`3.22 ms`), followed immediately by clean normal recovery `GOAL_VERIFIED` (`336.0 ms`, `recovery_verified = True`).
- **PSAPI Working Set Limitation:** `ctypes.windll.psapi.GetProcessMemoryInfo` returned `None` (`UNKNOWN`/`NOT_RECOVERABLE`); heap profiling relies strictly on separate clean `tracemalloc` passes (`12.4113 MiB` peak vs `16.7113 MiB` `B1_Shipped`).


## J7–J8: Regression Gates, Primary Literature Scope & Reproducibility

- **Regression Gates (`raw/regression_receipts.json`):** `historical_freeze_11` rc=`0`, `cache_identity_166` rc=`0`, `targeted_cpseq_csisv_docs_ia` `58 passed in 29.51s`, `full_tests_geometry_candidate166_deselect11` `14058 passed, 6 skipped, 14 deselected, 13 xfailed, 2 warnings in 1498.25s (0:24:58)`.
- **Primary Literature Inspected:** `9` arXiv full-text HTML manuscripts + `AlphaGeometry` *Nature* DOI / `Xu 2009` JMLR / `Garrett 2016` IJCAI / `Kovács 2022` / `Quaresma 2024` abstract/metadata groups (exact details in `PRIMARY_SOURCE_RELATED_WORK_AND_NOVELTY_ASSESSMENT.md`).
- **Reproducibility:** `python tools/reproduce_cpseq.py --verify` checks `SHA256SUMS.txt` byte-for-byte, zero path leaks, and all Cycle 0–5 JSON gates without mutating evidence.
