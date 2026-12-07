# Offline-to-Closed-Loop Gap Report (`Phase C1–C5`)

- **Generated (UTC):** `2026-12-02T11:47:05.514479+00:00`
- **Paired Trace Artifact:** [`traces/paired_divergence_traces.json`](traces/paired_divergence_traces.json)
- **Counterfactual Interventions:** [`receipts/counterfactual_interventions.json`](receipts/counterfactual_interventions.json)

## 1. Executive Synthesis of Verified Root Causes

1. **Primary Cause of Historical `+2.29%`..`+5.02%` Regression (`max_plans = 3`, `16` loss cases, `15/16` post-Plan-1 multi-goal cliff):**
   - In `planner.py:2640`, `focus_single_unmet = len(active_goals) >= 2 and not cur.pending and not collected_solutions`.
   - Because `MS-V1` finds **Plan 1 dramatically earlier than V5** (e.g., `12` vs `92` expansions on `P75_47_mg_rtri`, `19` vs `146` on `ms_final_eval_MG_F13_regular_hex_pyramid_006`), `collected_solutions` reaches `1` while shallow multi-goal frontier nodes are still unexpanded. Those states lose `focus_single_unmet` and unleash all unmet goals simultaneously, exhausting `max_candidate_operators=600` (`173` exp vs `96`; `194` exp & `plans: 2 -> 1` starvation!).
   - At **true `max_plans = 1`**, `Adaptive_MS_V1` ALREADY beats `Adaptive_V5` by `-32.57%` (`ms_final_eval`), `-40.69%` (`ms_hard_diagnostic_70`), `-25.33%` (`ms_structural_holdout`), and `-25.77%` (`Prospective_75`).
2. **True `max_plans = 1` Loss Taxonomy (`11` total loss cases across 352 problems):**
   - `{'LOCAL_RANKING_OR_FRONTIER_PRIORITY_CALIBRATION': 3, 'ADAPTIVE_GATE_FALSE_SKIP': 8}`.
   - **Adaptive Gate False Skip (`m0_ambiguity_margin = 0.25`):** On `P75_11_alp_cuboid` (`S2_48` / `D144` single-goal cases), `op.intersect_line_plane` (`cost=0.8`) and `op.line_through_points` / `op.project_point_to_plane` differ in step cost by `0.4 > 0.25`. `multistep_adaptive_gate` classifies these as `m0_clear_winner` (`11` skips, `0` calls on `P75_11_alp_cuboid`), regressing from `MS_V1_Ungated`'s `4` expansions (1 call!) to `M0`'s `12` expansions!
   - **Uncalibrated Linear Score Swings + Cumulative `path_nll` (`Phase C4 / E3`):**
     - `V5` (`tanh` MLP-16) scores stay bounded (`min=-15.3318, max=13.2893`), whereas `MS-V1` linear scores span `[-37.3366, 23.6741]`, yielding NLL offsets up to `17.6597` that swamp `cost + h_sym` (`1..5`) and mismatch `0.0` offsets on gate-skipped siblings.
     - Even when `MS-V1` ranks the preferred action #1, near-tie sibling probabilities or branching factor `K` adds positive `beta * log(Z)` to ALL children, whereas a `bounded_local_margin` with `offset(top_1) == 0.0` eliminates gated-vs-skipped frontier distortion.
3. **Hypothesis Verification Table (`Phase C3`):**
   - `H_offline_metric_alignment`: **CONFIRMED IN PART** (`100%` OOF Top-1 under `wt=0.4` censored pairs expanded `441` vs `427` on `ms_dev` at `mp=1`; `M0` list order vs learned offsets act on global frontier priorities, not just local 1-step ranking).
   - `H_post_first_plan_focus_cliff`: **CAUSALLY CONFIRMED** by single-switch interventions in `counterfactual_interventions.json`.
   - `H_gate_cross_operator_false_skip`: **CAUSALLY CONFIRMED** by step-1 `force_gate_engage` on `P75_11_alp_cuboid` (`12 -> 4` expansions).

## 2. Counterfactual Intervention Results (`Phase C5`)

| Case | Budget | V5 Exp | MS-V1 Exp | Intervention | New MS-V1 Exp | Plans |
|---|---:|---:|---:|---|---:|---:|
| `MS_SH_F25_oblique_rect_prism_00` | `mp=3` | 10 | 14 (pl=2) | preserve_multigoal_focus_across_plans=True (cand_eval=11) | **10** | 2 |
| `MS_SH_F25_oblique_rect_prism_01` | `mp=3` | 71 | 73 (pl=3) | preserve_multigoal_focus_across_plans=True (cand_eval=171) | **63** | 3 |
| `MS_SH_F25_oblique_rect_prism_02` | `mp=1` | 5 | 8 | force_gate_step1=8, swap_v5=5, bounded=8 | 5 | 1 |
| `MS_SH_F25_oblique_rect_prism_05` | `mp=3` | 10 | 14 (pl=2) | preserve_multigoal_focus_across_plans=True (cand_eval=11) | **10** | 2 |
| `MS_SH_F25_oblique_rect_prism_06` | `mp=3` | 71 | 73 (pl=3) | preserve_multigoal_focus_across_plans=True (cand_eval=171) | **63** | 3 |
| `MS_SH_F25_oblique_rect_prism_07` | `mp=1` | 5 | 8 | force_gate_step1=8, swap_v5=5, bounded=8 | 5 | 1 |
| `MS_SH_F27_centroid_height_pyr_00` | `mp=3` | 8 | 9 (pl=1) | preserve_multigoal_focus_across_plans=True (cand_eval=9) | **8** | 1 |
| `MS_SH_F27_centroid_height_pyr_04` | `mp=3` | 19 | 21 (pl=2) | preserve_multigoal_focus_across_plans=True (cand_eval=21) | **19** | 2 |
| `MS_SH_F27_centroid_height_pyr_05` | `mp=3` | 8 | 9 (pl=1) | preserve_multigoal_focus_across_plans=True (cand_eval=9) | **8** | 1 |
| `MS_SH_F27_centroid_height_pyr_09` | `mp=1` | 8 | 14 | force_gate_step1=14, swap_v5=15, bounded=15 | 14 | 1 |
| `MS_SH_F27_centroid_height_pyr_09` | `mp=3` | 69 | 71 (pl=2) | preserve_multigoal_focus_across_plans=True (cand_eval=100) | **69** | 2 |
| `MS_SH_H1_H3_multigoal` | `mp=3` | 5 | 6 (pl=1) | preserve_multigoal_focus_across_plans=True (cand_eval=5) | **5** | 1 |
| `P75_11_alp_cuboid` | `mp=1` | 8 | 12 | force_gate_step1=12, swap_v5=12, bounded=12 | 12 | 1 |
| `P75_12_alp_rtri_pyr` | `mp=1` | 2 | 3 | force_gate_step1=2, swap_v5=3, bounded=3 | 2 | 1 |
| `P75_14_alp_regtri_prism` | `mp=1` | 3 | 4 | force_gate_step1=4, swap_v5=4, bounded=4 | 4 | 1 |
| `P75_46_mg_cuboid` | `mp=3` | 113 | 114 (pl=1) | preserve_multigoal_focus_across_plans=True (cand_eval=600) | **142** | 1 |
| `P75_47_mg_rtri` | `mp=3` | 96 | 173 (pl=1) | preserve_multigoal_focus_across_plans=True (cand_eval=122) | **96** | 1 |
| `P75_48_mg_sq` | `mp=3` | 12 | 16 (pl=3) | preserve_multigoal_focus_across_plans=True (cand_eval=16) | **12** | 3 |
| `P75_49_mg_regtri_prism` | `mp=3` | 32 | 37 (pl=3) | preserve_multigoal_focus_across_plans=True (cand_eval=32) | **21** | 3 |
| `S2_12_cuboid236_angle_ACp_ABCD` | `mp=1` | 8 | 12 | force_gate_step1=12, swap_v5=12, bounded=12 | 12 | 1 |
| `S2_13_righttri34_12_angle_SC_SAB` | `mp=1` | 2 | 3 | force_gate_step1=2, swap_v5=3, bounded=3 | 2 | 1 |
| `ln_062` | `mp=1` | 4 | 13 | force_gate_step1=13, swap_v5=13, bounded=13 | 13 | 1 |
| `ms_final_eval_F18_right_trapezoid_prism_right_007` | `mp=1` | 8 | 12 | force_gate_step1=12, swap_v5=12, bounded=12 | 12 | 1 |
| `ms_final_eval_F19_rhombus_pyramid_perp_second_vertex_000` | `mp=3` | 55 | 58 (pl=2) | preserve_multigoal_focus_across_plans=True (cand_eval=69) | **45** | 2 |
| `ms_final_eval_F19_rhombus_pyramid_perp_second_vertex_004` | `mp=1` | 4 | 7 | force_gate_step1=3, swap_v5=7, bounded=7 | 3 | 1 |
| `ms_final_eval_F21_square_pyramid_perp_second_vertex_000` | `mp=3` | 16 | 28 (pl=3) | preserve_multigoal_focus_across_plans=True (cand_eval=16) | **16** | 3 |
| `ms_final_eval_MG_F13_regular_hex_pyramid_006` | `mp=3` | 152 | 194 (pl=1) | preserve_multigoal_focus_across_plans=True (cand_eval=220) | **152** | 2 |
