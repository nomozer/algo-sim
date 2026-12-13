# Goal-Scoped & Stage-Aware Adaptive Guidance Report (Cycle 1 / Phases D & E)

- Generated UTC: `2026-12-02T16:20:17.493431+00:00`
- Selected Candidate on Dev Corpus: **`Arm_C_MS_V1_scoped_OptionB`** (`stage_aware_d3_needed = False`)

## 1. D1 Diagnosis: `P75_70_m0_regtri_vol`

| Arm | Plans | Exp | CandOps | Calls B/A | Fallback/Stop | Failure |
|---|---:|---:|---:|---:|---|---|
| M0 | 3 | 165 | 534 | 0/0 | - | None |
| MS-V1 guide-all | 1 | 164 | 600 | 0/56 | POLICY_TIMEOUT | None |
| 93d guide-all | 3 | 156 | 444 | 0/87 | None | None |
| MS-V1 Option C (`goal_scoped`) | 3 | 165 | 534 | 0/0 | SWITCH_TO_M0_AFTER_FIRST_PLAN | None |
| 93d Option C (`goal_scoped`) | 3 | 165 | 534 | 0/0 | SWITCH_TO_M0_AFTER_FIRST_PLAN | None |

- **93d vs MS-V1 guide-all on `P75_70_m0_regtri_vol`:** `Ctrl_MS_V1_guideall` got 1 plan(s) (`cand=600`, `56` after-P1 calls), whereas `Ctrl_93d_guideall` got 3 plan(s) (`cand=444`, `87` after-P1 calls); per-case `Prospective_75` losses/gains vs V5 for 93d guide-all: 0 losses / 0 gains.

## 2. E1-E4 Development Corpus Ranking (`mp=3`: `Prospective_75 + Multi_goal_cohort + ms_dev + ms_final_eval`)

| Rank | Arm | Wrong | Solved | Plans | Losses vs V5 | Losses vs M0 | Exp | CandOps | After-P1 Calls | Wall ms |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `Arm_C_MS_V1_scoped_OptionB` | 0 | 359/360 | 666 | 0 | 0 | 8566 | 19696 | 1030 | 21013.17 |
| 2 | `Arm_C_MS_V1_scoped` | 0 | 359/360 | 666 | 0 | 0 | 8770 | 21080 | 1283 | 23299.64 |
| 3 | `Arm_D_scoped_OptionB_cap8` | 0 | 359/360 | 664 | 0 | 0 | 8401 | 21046 | 181 | 20748.57 |
| 4 | `Arm_D_scoped_OptionB_cap16` | 0 | 359/360 | 664 | 0 | 0 | 8485 | 20958 | 311 | 21595.809999999998 |
| 5 | `Arm_D_scoped_cap8` | 0 | 359/360 | 664 | 0 | 0 | 8559 | 22679 | 187 | 21209.03 |
| 6 | `Arm_D_scoped_cap16` | 0 | 359/360 | 664 | 0 | 0 | 8651 | 22554 | 326 | 21318.75 |
| 7 | `Arm_D_93d_scoped_OptionB` | 0 | 359/360 | 664 | 0 | 0 | 8821 | 20828 | 917 | 21934.32 |
| 8 | `Arm_D_93d_scoped` | 0 | 359/360 | 664 | 0 | 0 | 9301 | 22083 | 1260 | 23170.87 |
| 9 | `Arm_C_scoped_OptionB_cap16` | 0 | 359/360 | 663 | 0 | 0 | 8139 | 19828 | 283 | 19880.44 |
| 10 | `Arm_C_scoped_cap16` | 0 | 359/360 | 663 | 0 | 0 | 8196 | 21216 | 289 | 20157.13 |
| 11 | `Arm_C_scoped_OptionB_cap8` | 0 | 359/360 | 662 | 0 | 0 | 8115 | 19833 | 161 | 19744.54 |
| 12 | `Arm_C_scoped_cap8` | 0 | 359/360 | 660 | 0 | 0 | 8284 | 21782 | 172 | 20601.98 |
| 13 | `Arm_A_V5_optC_ctrl` | 0 | 357/360 | 662 | 0 | 0 | 8624 | 21081 | 1057 | 23172.25 |
| 14 | `Arm_A_V5_shipped` | 0 | 357/360 | 634 | 0 | 0 | 10121 | 29172 | 0 | 26975.39 |
| 15 | `Arm_B_V5_OptionB` | 0 | 357/360 | 634 | 0 | 0 | 10136 | 28748 | 0 | 27891.2 |
