# Adaptive Objective-Aware Planning Report (Cycle 1)

- **Generated UTC:** `2026-12-04T03:32:54.809129+00:00`
- **Stage-Policy Switching Verdict:** `STAGE_POLICY_SWITCHING_NO_REPRODUCIBLE_GAIN` (best single frozen/V4: `DCP_V4_full151` `12.31`, best switched: `StageAware_DCP_V4_then_93d` `13.983`)
- **Frontier Re-Key Bug Fix:** Fixed `planner.py` to re-key frontiers with exact `_state_h` instead of `_compute_heuristic` when disabling/switching policies under prerequisite heuristics.

## 1. Counterfactual Continuation From Frozen Plan-1 Checkpoints (Phase D6)

### Fresh-140 Multi-Plan Checkpoints (Origin: `M0_deep` vs `DCP_V4_full151`)

| Checkpoint Origin | Continuation Guide | Checkpoints | Mean Cont Exp | Mean Wall (ms) | Plans Valid | Plans Lost |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `M0_deep_fresh140` | `Continue_M0` | 116 | 4.698 | 18.951 | 200 | 0 |
| `M0_deep_fresh140` | `Continue_MS_V1` | 116 | 3.836 | 13.372 | 200 | 0 |
| `M0_deep_fresh140` | `Continue_93d` | 116 | 3.836 | 12.718 | 200 | 0 |
| `M0_deep_fresh140` | `Continue_DCP_V4_full151` | 116 | 3.828 | 13.541 | 200 | 0 |
| `M0_deep_fresh140` | `Continue_93d_cap8` | 116 | 3.836 | 14.219 | 200 | 0 |
| `DCP_V4_fresh140` | `Continue_M0` | 116 | 8.603 | 24.444 | 200 | 0 |
| `DCP_V4_fresh140` | `Continue_MS_V1` | 116 | 7.233 | 19.743 | 200 | 0 |
| `DCP_V4_fresh140` | `Continue_93d` | 116 | 7.0 | 16.522 | 200 | 0 |
| `DCP_V4_fresh140` | `Continue_DCP_V4_full151` | 116 | 7.121 | 18.058 | 200 | 0 |
| `DCP_V4_fresh140` | `Continue_93d_cap8` | 116 | 7.0 | 16.86 | 200 | 0 |
| `M0_deep_agci_dev` | `Continue_M0` | 40 | 4.175 | 10.713 | 85 | 0 |
| `M0_deep_agci_dev` | `Continue_MS_V1` | 40 | 4.175 | 9.734 | 85 | 0 |
| `M0_deep_agci_dev` | `Continue_93d` | 40 | 4.175 | 9.92 | 85 | 0 |
| `M0_deep_agci_dev` | `Continue_DCP_V4_full151` | 40 | 4.175 | 11.436 | 85 | 0 |
| `M0_deep_agci_dev` | `Continue_93d_cap8` | 40 | 4.175 | 9.947 | 85 | 0 |
| `DCP_V4_agci_dev` | `Continue_M0` | 40 | 7.025 | 11.279 | 85 | 0 |
| `DCP_V4_agci_dev` | `Continue_MS_V1` | 40 | 7.075 | 12.919 | 85 | 0 |
| `DCP_V4_agci_dev` | `Continue_93d` | 40 | 7.075 | 12.439 | 85 | 0 |
| `DCP_V4_agci_dev` | `Continue_DCP_V4_full151` | 40 | 7.075 | 12.009 | 85 | 0 |
| `DCP_V4_agci_dev` | `Continue_93d_cap8` | 40 | 7.075 | 11.487 | 85 | 0 |

## 2. Closed-Loop Stage-Aware Strategy Matrix (`dcp_fresh_140` & `agci_dev`, `max_plans=3`)

| Cohort | Strategy | Pos Solved | Valid Plans | C_first Mean | C_continue Mean | Pos-Attempt Mean | All-Input Mean | Multi-Method Cases | Rekey ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `agci_dev` | `M0_deep` | 40/40 | 85 | 8.075 | 3.696 | 12.25 | 12.25 | 17 | 0.0 |
| `agci_dev` | `Frozen_MS_V1` | 40/40 | 85 | 6.1 | 4.565 | 11.825 | 11.825 | 17 | 0.0 |
| `agci_dev` | `Frozen_93d` | 40/40 | 85 | 7.35 | 4.13 | 11.75 | 11.75 | 17 | 0.0 |
| `agci_dev` | `DCP_V4_full151` | 40/40 | 85 | 5.225 | 4.652 | 11.85 | 11.85 | 17 | 0.0 |
| `agci_dev` | `DCP_V4_stop_to_M0_fixed_rekey` | 40/40 | 85 | 5.225 | 5.348 | 12.25 | 12.25 | 17 | 0.0 |
| `agci_dev` | `DCP_V4_goal_scoped_stop_to_M0` | 40/40 | 85 | 5.225 | 4.565 | 11.8 | 11.8 | 17 | 0.0 |
| `agci_dev` | `StageAware_DCP_V4_then_93d` | 40/40 | 85 | 5.225 | 5.435 | 12.3 | 12.3 | 17 | 9.702 |
| `agci_dev` | `StageAware_DCP_V4_then_93d_cap8` | 40/40 | 85 | 5.225 | 5.435 | 12.3 | 12.3 | 17 | 10.151 |
| `agci_dev` | `StageAware_MS_V1_then_93d` | 40/40 | 85 | 6.1 | 5.391 | 12.3 | 12.3 | 17 | 11.898 |
| `dcp_fresh_140` | `M0_deep` | 116/116 | 200 | 10.75 | 8.571 | 15.448 | 15.836 | 20 | 0.0 |
| `dcp_fresh_140` | `Frozen_MS_V1` | 116/116 | 200 | 7.543 | 9.19 | 13.422 | 14.157 | 19 | 0.0 |
| `dcp_fresh_140` | `Frozen_93d` | 116/116 | 200 | 9.086 | 5.667 | 13.009 | 13.814 | 16 | 0.0 |
| `dcp_fresh_140` | `DCP_V4_full151` | 116/116 | 200 | 6.983 | 5.929 | 12.31 | 13.236 | 14 | 0.0 |
| `dcp_fresh_140` | `DCP_V4_stop_to_M0_fixed_rekey` | 116/116 | 200 | 6.983 | 14.976 | 15.586 | 15.95 | 20 | 0.0 |
| `dcp_fresh_140` | `DCP_V4_goal_scoped_stop_to_M0` | 116/116 | 200 | 6.983 | 7.381 | 12.836 | 13.671 | 16 | 0.0 |
| `dcp_fresh_140` | `StageAware_DCP_V4_then_93d` | 116/116 | 200 | 6.983 | 10.548 | 13.983 | 14.621 | 20 | 47.471 |
| `dcp_fresh_140` | `StageAware_DCP_V4_then_93d_cap8` | 116/116 | 200 | 6.983 | 10.548 | 13.983 | 14.621 | 20 | 39.809 |
| `dcp_fresh_140` | `StageAware_MS_V1_then_93d` | 116/116 | 200 | 7.543 | 11.548 | 14.276 | 14.864 | 20 | 75.487 |

## 3. Adaptive Objective-Aware M0 Selection Summary (Zero Plan Loss)

| Cohort | Engine | Valid Plans | Pos-Attempt Mean | All-Input Mean | Plans Lost vs M0_deep |
| --- | --- | ---: | ---: | ---: | ---: |
| `AGCI_ALL_240` | `M0_optimized` | 357 | 17.218 | 14.858 | 35 |
| `AGCI_ALL_240` | `M0_prereq` | 410 | 13.146 | 11.363 | 0 |
| `AGCI_ALL_240` | `M0_deep_prereq` | 410 | 13.102 | 11.325 | 0 |
| `AGCI_ALL_240` | `M0_dcp_adaptive` | 408 | 12.811 | 11.075 | 2 |
| `AGCI_ALL_240` | `M0_objective_aware_selector` | 410 | 13.102 | 11.325 | 0 |
| `dcp_fresh_140` | `M0_optimized` | 168 | 26.922 | 22.614 | 22 |
| `dcp_fresh_140` | `M0_prereq` | 188 | 15.345 | 13.021 | 6 |
| `dcp_fresh_140` | `M0_deep_prereq` | 200 | 15.448 | 15.836 | 0 |
| `dcp_fresh_140` | `M0_dcp_adaptive` | 188 | 15.009 | 12.743 | 6 |
| `dcp_fresh_140` | `M0_objective_aware_selector` | 200 | 15.448 | 15.836 | 0 |
| `Prospective_75` | `M0_optimized` | 142 | 21.36 | 21.36 | 15 |
| `Prospective_75` | `M0_prereq` | 160 | 25.613 | 25.613 | 0 |
| `Prospective_75` | `M0_deep_prereq` | 160 | 26.013 | 26.013 | 0 |
| `Prospective_75` | `M0_dcp_adaptive` | 159 | 24.027 | 24.027 | 1 |
| `Prospective_75` | `M0_objective_aware_selector` | 160 | 26.013 | 26.013 | 0 |
| `S2_48` | `M0_optimized` | 58 | 26.029 | 18.583 | 4 |
| `S2_48` | `M0_prereq` | 64 | 26.088 | 18.646 | 0 |
| `S2_48` | `M0_deep_prereq` | 64 | 26.088 | 18.646 | 0 |
| `S2_48` | `M0_dcp_adaptive` | 64 | 23.971 | 17.146 | 0 |
| `S2_48` | `M0_objective_aware_selector` | 64 | 26.088 | 18.646 | 0 |
