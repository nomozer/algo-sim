# Verified Corrective Learning & Model 2 Comparative Report (`phase9`)

- **Run:** `semantic-grounding-adaptive-construction`
- **External AI Calls:** `0` (`ALLOW_LIVE_AI = 0`)
- **Dataset & Family Counts:** `train_v1` = `1859` (`4` families), `dev_v1` = `845` (`2` families), `dev2_labels` = `1134` (`3` families), bounded corrective `Iter-1` (`dev`) = `48` deduplicated states, `Iter-2` (`dev2`) = `80` deduplicated states, stratified non-error control = `128` family-matched states, combined `full9_corr` = `3966` states across **`9`** distinct training families (`Candidate C threshold >= 2000 & >= 8 families`: **`True`**).
- **`dev2` Exposure Disclosure:** `dev2` (`F11_right_tri_prism`, `F12_cube`, `F15_rect_pyramid_perp_second_vertex`) participated in Iter-2 corrective sampling and selected `(best_seed, warmup_k)`; zero `test2` or `test3` problems entered any training, corrective, or hyperparameter selection step.
- **Unseen `test3` Freeze:** `120` problems (`103` structural fingerprints, `25%` multi-goal across `F16_rhombus_prism_right`, `F17_right_trapezoid_pyramid_perp_edge`, `F18_right_trapezoid_prism_right`, seed `20261128`, SHA-256 `07eb911b4ace7aa8b1eac52ac9636a965fa449cefda4f7c635a1f709c0634329`).

## 1. Corrective Learning Trajectory (`dev2` Selection Split)

| Iteration / Control | Model | Solved (`dev2`) | `p50 (ms)` | `p95 (ms)` | Mean Exp |
|---|---|---:|---:|---:|---:|
| Baseline | `M0_optimized` | 117/120 | 4.423 | 15.6126 | 5.467 |
| Iter 0 (`train_v1`) | `v4_iter0_lin` | 117/120 | 4.8943 | 16.9633 | 4.383 |
| Iter 1 (`+corr_dev`) | `v4_iter1_lin` | 117/120 | 4.9644 | 14.3487 | 4.225 |
| Iter 2 (`+corr_dev2`) | `v4_iter2_lin` | 117/120 | 4.9092 | 12.6637 | 4.108 |
| Stratified Control (Lin) | `v4_ctl_lin` | 117/120 | 4.7772 | 17.651 | 4.292 |
| Stratified Control (MLP16) | `v4_ctl_mlp16` | 117/120 | 5.2812 | 17.6265 | 4.225 |

## 2. Primary Locked Benchmark on Unseen Frozen `test3` (`5` Interleaved Reps)

| Arm | Solved | `L0–L4` | `p50 (ms)` | `p95 (ms)` | `p50 Ratio` | `p95 Ratio` | Cluster 95% CI (`p95 Ratio`) | Lost / Mismatch |
|---|---:|:---:|---:|---:|---:|---:|---|---:|
| `M0_optimized` | 117/120 | True | 5.2364 | 37.499 | 1.0000 | 1.0000 | — | 0 / 0 |
| `V3_unopt` | 118/120 | True | 5.5944 | 19.8101 | 1.0684 | 0.5283 | [0.2602, 0.879] | 0 / 0 |
| `A_V3_opt` | 118/120 | True | 5.5408 | 19.9635 | 1.0581 | 0.5324 | [0.2593, 0.8647] | 0 / 0 |
| `B_mlp16` | 118/120 | True | 5.349 | 26.169 | 1.0215 | 0.6979 | [0.3825, 1.1509] | 0 / 0 |
| `C_policy_value` | 118/120 | True | 5.3708 | 27.3652 | 1.0257 | 0.7298 | [0.3534, 1.1284] | 0 / 0 |
| `G_adaptive_cstar` | 117/120 | True | 5.2403 | 19.1041 | 1.0007 | 0.5095 | [0.2511, 0.8376] | 0 / 0 |

- **Primary & Secondary Gate Verdict on `G_adaptive_cstar` (`v3_s1`, `warmup_k=0`):** `g3_m2_overall_pass = True` (`promotion_recommendation = ADAPTIVE_CSTAR_CANDIDATE_READY`).

## 3. Separate Oracle-Fed Product Set Evaluation (`n = 222`)

| Arm | Solved | `L0–L4` | `p50 (ms)` | `p95 (ms)` | `p50 Ratio` | `p95 Ratio` | Mismatch |
|---|---:|:---:|---:|---:|---:|---:|---:|
| `M0_optimized` | 213/222 | True | 4.1496 | 9.331 | 1.0000 | 1.0000 | 0 |
| `A_V3_opt` | 213/222 | True | 4.0293 | 9.1139 | 0.971 | 0.9767 | 0 |
| `B_mlp16` | 213/222 | True | 4.178 | 8.2565 | 1.0068 | 0.8848 | 0 |
| `C_policy_value` | 213/222 | True | 4.0845 | 8.4171 | 0.9843 | 0.9021 | 0 |
| `G_adaptive_cstar` | 213/222 | True | 4.0049 | 8.9741 | 0.9651 | 0.9618 | 0 |

*(Total script elapsed: `298.3s`)*
