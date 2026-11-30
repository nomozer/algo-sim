# Model 2 Architecture Experiments & Closed-Loop Analysis (`dynamic-construction-quality-closure`)

**Run ID:** `dynamic-construction-quality-closure`  
**Offline Lab Script (out-of-repo):** `D:\tmp\axo-session2-model2-research\run_model2_research.py` (`sha256: f69c06cdf72392eebb1dfa4fa98f98f70a5f3090c0262700550b9d7e3506ee6a`)  
**Production Flag:** `AXO_MODEL2_ADVISOR_MODE = off` · **Repo Weights Modified:** `False` (`policy_artifacts/axo-construction-policy-v3_s1.json` remains stale 69-feature `dd2bb4efebf760a4` and rejected cleanly)

---

## 1. Stale Policy Artifact & Feature Schema Audit

1. **Legacy `v3_s1` incompatibility (`MODEL2_DATASET_AND_FEATURE_AUDIT.json`):**
   - `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json` (`sha256: e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa`) targets `operator_contract = dd2bb4efebf760a4`, `feature_dim = 69`, `parameter_count = 70`.
   - Current Session 2 schema uses `operator_contract_hash = a6dd514b48a50638` and **`FEATURE_DIM = 86`**. Padding/truncation is forbidden; `PolicyGuide` fails closed safely and deterministically falls back when incompatible.
2. **`86`-Dimensional Feature Groups (Zero Post-Solution Leakage):**
   - `0–28` (`29`): Operator one-hot identity (`op=...`)
   - `29–35` (`7`): Operator category (`cat=...`)
   - `36–55` (`20`): Active goal identity (`goal=...`)
   - `56–64` (`9`): Candidate structural inputs & provenance (`origin_aux`, `is_pending`, `n_inputs`, `inputs_goal_operand`, `inputs_goal_operand_frac`, `inputs_from_aux`, `inputs_from_derived`, `inputs_from_last_step`, `op_uses_in_lineage`)
   - `65–71` (`7`): Pre-expansion search state progress & label-invariant heuristic (`depth`, `aux_count`, `pending_count`, `unmet_goals`, `goal_count`, `state_heuristic`, `log_siblings`)
   - `72–85` (`14`): Certified witness relation flags (`rel=...`)
3. **Vertex-Renaming Invariance Proof:**
   - Across 5 distinct structural probes under `{S->X, A->P, B->Q, C->R, D->T}`, root candidate `86`-dim feature multisets and planner expansion counts matched **`5 / 5`** (`max_abs_diff = 0.0`).

---

## 2. Dataset Reality & Independent Splits

- **Prior baseline trace file:** `1,451` state-action rows (`403` unique states, `239` actions, `214` terminal verified) — representing expansions across ~96 searches, **not** `1,451` independent theorems.
- **Post-fix trajectory dataset (`D:\tmp\axo-session2-model2-research\post_fix_trajectories_138.jsonl`, `sha256: f6e63e41158c7e055bb3ba0f482a9627bd04d2a50a177d4436871519b2b979c7`):**
  - `3,304` total state-action rows (`2,321` CHILD, `750` DUPLICATE, `225` INVALID, `8` NOT_EVALUATED), spanning `997` unique states, `414` unique actions, `356` terminal-verified hits, covering `24` operators across `114` solvable cases.
- **Truly Independent Structural Grouping:**
  - Grouped by `(solid_shape_template, ortho_metric_class, goal_kind)` -> **`18` independent structural groups**.
  - Contrastive multi-candidate decision states: **`150` states** split strictly by group into **`107` train (`10` groups) / `26` val (`3` groups) / `17` held-out test (`5` groups)**.

---

## 3. Pure-Python Stdlib Model Training & Offline Ranking Results

All models trained strictly on train-split Z-score statistics with listwise softmax cross-entropy, L2 regularization, seeded Adam optimizer, stored strictly in `D:\tmp\axo-session2-model2-research\checkpoints\`:

| Model | Params | Train+Val Top-1 (`n=133`) | Held-Out Top-1 (`n=17`) | Held-Out MRR | 5-Fold Grouped CV Top-1 | Mean Policy Inf (`µs`/call) | Checkpoint SHA-256 |
|---|---:|---:|---:|---:|---:|---:|---|
| Heuristic Baseline (`M0`) | 0 | `0.7218` | `0.8235` | `0.9118` | `—` | `2.26` | `—` |
| **Linear (`86 -> 1`)** | 87 | `0.8947` | **`1.0000`** | `1.0000` | `0.9269` | `28.59` | `d209b7dad176db79666ba7c4013438801c03f248da6e1d670199da06a4fffbba` |
| Tiny MLP (`86 -> 32 -> 1`) | 2,817 | `0.8647` | **`1.0000`** | `1.0000` | **`0.9353`** | `532.81` | `85a113eb8b96a2826fcf98d9a96c7ede9e50e86f2285b367a9f0ab0b2ffb3bd8` |
| Tiny MLP (`86 -> 64 -> 32 -> 1`) | 7,681 | `0.8797` | **`1.0000`** | `1.0000` | `—` | `1445.92` | `2b1b6404009b511d1ae7010b7951ee02a44092f50eb990e088b841936f3989e2` |

### Plan Ranking LtR (`SYNTHETIC_PREFERENCE_LABEL`, NOT Teacher Ground Truth)

- Across `44` multi-plan cases (`39` train / `5` held-out test), an 8-dim linear listwise ranker trained on synthetic auxiliary/reuse preference scores improved train Top-1 match from `0.7692` (`default rank1`) to `1.0000`, with `1.0000` (`5/5`) on held-out cases for both default and learned rankers. Because target preferences are synthetic (`reflects_real_teacher_ground_truth: false`), this validates mechanics only, not real teacher pedagogical preference.

---

## 4. Closed-Loop Search Evaluation (`optimized-s2`, Same Budget, All `114` Solvable Cases)

| Arm | Engine | Solved (`114`) | All Mean `ms` | All Expanded | Policy `ms`/case | Held-Out `6` Mean `ms` | Held-Out Expanded | Aux Count |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `M0_deterministic` | `legacy` | `114` | `252.025` | `1,827` (`16.03`) | `0.000` | `267.778` | `16.667` | `203` |
| `optimized_s2_no_advisor` | `optimized-s2` | `114` | `35.626` | `1,684` (`14.77`) | `0.000` | `40.307` | `16.667` | `203` |
| `M5_minimal_aux` | `optimized-s2` | `114` | `36.159` | `1,684` (`14.77`) | `0.000` | `33.596` | `16.667` | `203` |
| `M5_synthetic_ped_ctrl` | `optimized-s2` | `114` | `35.888` | `1,684` (`14.77`) | `0.000` | `36.629` | `16.667` | `203` |
| **`Model2_Linear_86_1`** | `optimized-s2` | `114` | **`26.537`** | `1,727` (`15.15`) | **`0.443`** | **`21.719`** | `11.667` | `203` |
| `Model2_TinyMLP_86_32_1` | `optimized-s2` | `114` | `35.394` | **`1,641` (`14.40`)** | `5.240` | `26.745` | **`10.667`** | `203` |
| `Model2_TinyMLP_86_64_32_1` | `optimized-s2` | `114` | `57.279` | `1,701` (`14.92`) | `17.201` | `41.638` | `10.667` | `203` |

### Critical Scientific Findings

1. **Deterministic `optimized-s2` dominates speedup (`7.07x`):** Switching from `legacy` (`252.025 ms`) to `optimized-s2` (`35.626 ms`) provides the primary speed gain without any neural policy. We **strictly do NOT attribute `optimized-s2` gains to Model 2**.
2. **Capacity vs. Pure-Python Inference Latency Trade-off:**
   - Larger `MLP 86->64->32->1` reduces held-out node expansions (`16.667 -> 10.667`), **yet degrades overall runtime** (`57.279 ms` all / `41.638 ms` held-out vs `35.626 / 40.307 ms` baseline) because pure-Python forward-pass cost (`17.201 ms/case`) exceeds exact-kernel search savings.
   - `TinyMLP 86->32->1` reduces total expansions across 114 cases (`1,684 -> 1,641`) and held-out latency (`40.307 -> 26.745 ms`), nearly breaking even overall (`35.394 ms` vs `35.626 ms`).
   - Ultra-compact **`Linear 86->1` (`87` params)** incurs only `0.443 ms/case` policy cost, cutting held-out expansions (`16.667 -> 11.667`) and improving mean latency across all 114 cases (`35.626 -> 26.537 ms`) and held-out cases (`40.307 -> 21.719 ms`), though total expansions across 114 cases rose slightly (`1,684 -> 1,727`) and auxiliary object count stayed identical (`203`) across every arm.
3. **Adoption Decision (`MODEL2_PRODUCTION_ADOPTION = OFF`):** Because dataset independence is only `18` structural groups (`6` held-out cases) and plan quality / auxiliary count (`203`) is unchanged vs deterministic `optimized-s2`, Model 2 research shows real technical feasibility for tiny linear/MLP guidance *without* justifying production activation today. Model 2 merits post-integration follow-up research only after coordinated integration expands the independent theorem corpus.
