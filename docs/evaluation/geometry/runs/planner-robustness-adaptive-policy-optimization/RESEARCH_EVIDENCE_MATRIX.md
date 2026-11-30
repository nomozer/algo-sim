# Research Evidence Matrix (8 Scientific Contributions — Phase Q)

- **Generated at:** `2026-11-30T19:35:12.297121+00:00`
- **Research Subject Commit (Optimization Baseline):** `092e05d007d6cf8d7724ec8297524be6956b3fa0` (includes closure Commit 1 `4066441fea770e5cdc5b2b2a7ff2082737f0b83a`)
- **Canonical Latency Formula:** `latency_delta_pct = (candidate_ms - baseline_ms) / baseline_ms * 100.0` (negative = faster, positive = slower).
- **Execution Guards:** `ALLOW_LIVE_AI=0`, `AXO_MODEL2_ADVISOR_MODE=off`, workers=1, zero external LLM calls.
- **External Validation Boundary:** `PRODUCTION_DEPLOYMENT_VERIFIED = NO` · `EXTERNAL_PEDAGOGICAL_VALIDATION = NOT_MEASURED` · `FULL_T3_STATUS = NOT_RUN_PENDING_COORDINATED_INTEGRATION`.

---

## Contribution 1 — Exact Algebraic Robustness & Structured Corpus Closure (Phases C–F)

- **Root Cause Fixed:** `backend/app/simulation/construction/planner.py:1866` (`_goal_invalid_precondition` compared `Radical` area values using `area_val <= 0`), plus asymmetric forward-tuple omission in `operators.py` (`evaluate_goal_if_witnessed` for `angle_lines`).
- **Fix Verified:** Guarded exact number domains via `R.is_exact_number` + `R.sign(area_val) <= 0` and symmetric `parallel_lines` matching (`operators.py:2039-2054`), with `0` `float(...)` coercion.
- **Evidence (`STRUCTURED_FAILURE_CLOSURE.json`, `EXACT_ARITHMETIC_ROBUSTNESS_REPORT.md`):**
  - Historical structured corpus (`701 = 677 + 24`): **`665 / 665` (`100%`)** valid positive problems solved + strict L4 verified (**`11 / 11`** genuine planner failures recovered: `8` Radical `polygon_area` + `3` symmetric `angle_lines`).
  - Remaining **`12 / 12`** historical `EXACT_FAILURE` cases cleanly proven `INVALID_INPUT_GENERATOR` (non-cyclic rhombus / right-trapezoid bases queried for `circumscribed_sphere_radius`) and refused safely with `NO_CIRCUMSCRIBED_SPHERE`.
  - **`24 / 24`** negative safety probes refused (`0` wrong-served, `0` implementation errors), plus **`10 / 10`** Phase E dynamic checks passed (`DYNAMIC_GENERATION_PRESERVATION=PRESERVED`, `STATIC_TEMPLATE_REGRESSION=NONE`).
  - Side effect observed on 138 Vietnamese benchmark: symmetric `angle_lines` fix unlocked **`+2` verified alternative plans** on `DEV-22` and `EV-28` (`182 -> 184` total plans, `184/184` independent Oracle + L4).

---

## Contribution 2 — Evidence Integrity & Statistical Reconciliation (Phase B1–B3)

- **Experience Count (`10,383` vs `10,407`):** Verified straight from raw `experience_records.jsonl`: **`10,383`** JSONL lines (`unique_state_action_keys=10,383`, `0` duplicates, `0` JSONL `IMPLEMENTATION_ERROR` rows). Aggregate class dict summed to `10,407` only because `build_experience_dataset.py:496` added `8 × 3 = 24` pre-expansion `planner.py:1866` exceptions across 3 rollout arms (`m0, cf_aux, cf_rev`) without writing JSONL rows; prose `"48"` at `build_experience_dataset.py:854` was stale un-regenerated text.
- **Sign Standardization:** Fixed opposite-signed prose in `PROGRESSIVE_EXPERIENCE_LEARNING_REPORT.md:27` (`held_80` `+3.45%` slower and `vi_114` `+5.40%` slower cleanly distinguished from `warmup=2` `-7.07%` faster).
- **Split Separation:** Reclassified historical `val_a` (`27` of `79` corrections) and `Protocol A/B` as **Historical Regression Benchmarks ONLY**, creating a strictly disjoint fresh evaluation corpus (Contribution 3).

---

## Contribution 3 — Zero-Leakage Fresh Non-Unit Coordinate & Gram Metric Corpus (Phase K)

- **Why Unit-Cube `PIPE` Frames Collided:** Unit `[0,1]^3` chart coordinates produce identical `canonical_state_signature` even under varying scalar `chart_metric` parameters unless explicit non-unit vertices vary.
- **New Corpus (`FRESH_STRUCTURAL_EVALUATION_MANIFEST.json`):** `144` problems across `11` non-unit / oblique Gram families (`F22..F32`), **`44` distinct structural groups**, split strictly by group into **`fresh_dev`** (`66` problems, `22` groups, `95` rankable states), frozen **`fresh_final_held_out`** (`66` problems, `22` groups, `89` rankable states), and **`fresh_negative_probe`** (`12/12` safely refused).
- **Leakage Audit:** `ZERO_LEAKAGE_VERIFIED` (`shared_problem_ids=0`, `shared_structural_groups=0`, `shared_solid_instances=0`, `shared_state_signatures=0`, `vietnamese_138_text_overlap=0`).

---

## Contribution 4 — Empirical Diagnosis & Controlled Retraining of Corrections (Phase J)

- **Root Causes in `79` Verified Corrections (`CORRECTION_LEARNING_EXPERIMENTS.json`):**
  1. **`13 / 79` (`16.46%`) BIT-IDENTICAL 86-dim feature vectors** between preferred & rejected actions (`same_operator_id_collisions = 25/79`, `31.65%`) due to label/topology invariance on distinct geometric instances.
  2. **`35 / 79` (`44.30%`)** skewed to a single goal family (`distance_skew_lines`).
  3. **`22 / 79` (`27.85%`)** raw ranking `POLICY_INVALID_RANKED_FIRST` already masked during closed-loop execution by symbolic preconditions (`VerificationError`).
- **Controlled Variants (`fresh_dev` selected -> `fresh_final_held_out` once-only):**
  - Historical naive Round 3 (`j0b`): `fresh_dev` `1.0` -> drops `hist_pA` Top-1 `0.8745 -> 0.8403`.
  - Best controlled proximal variant (`j4_corr_pairwise_proximal_from_r1`): improves `fresh_dev` Top-1 `0.9789 -> 0.9895` (`66/66` solved, `345` exp) while preserving `hist_pA` `0.8707`, YET ties untouched **`fresh_final_held_out` at `0.9775` vs R1 `0.9775`** (`66/66` solved, `346` vs `348` exp).
- **Scientific Verdict:** **`CORRECTION_LEARNING_EFFECTIVENESS = CORRECTION_LEARNING_NO_REPRODUCIBLE_GAIN`**.

---

## Contribution 5 — Model 2 Runtime Profiling & Fused Optimization (Phases G–H)

- **Bottleneck Identified (`phase_g_profile.py --phase before`):** Matrix/dot inference was tiny (`policy_score_ms = 11.988 ms` on `vi_114`), whereas repeated `_input_is_goal_operand` recomputations consumed **`110.481 ms`** (`71.1%` of `155.442 ms` feature extraction across `5,845` calls), and `44.3%–47.9%` of policy calls occurred on 1-candidate states.
- **Targeted Optimization (`Commit 2: 092e05d007d6cf8d7724ec8297524be6956b3fa0`):** Per-search `goal_op_cache`, fused single-pass `score_candidates_fast`, and single-candidate skipping (`skip_single_candidate=True`).
- **Measured Effect (`MODEL2_RUNTIME_PROFILING.json`):** Feature+policy ms on `vi_114` dropped `206.046 -> 95.795 ms` (`-53.5%`), on `held_80` `87.135 -> 28.178 ms` (`-67.7%`), and `adaptive_post_filter` cut policy calls `-54.9%` (`1,168 -> 527`) with **100% trajectory parity** (`fast_skip1` == `dense_always_on`).

---

## Contribution 6 — Adaptive Gating Design & Dev Sweep (Phase I)

- Swept `13` gate strategies (`m0_baseline`, `dense_always_on`, `fast_skip1`, Gate A candidate count `min=2/3`, Gate B M0 tie ambiguity `0.25/0.50`, Gate C progression, Gate D M0-warmup `k=1/2`, Gate E `aux_only_gate`, Gate F combined) strictly on `fresh_dev` (`2` interleaved rounds, `ADAPTIVE_POLICY_EXPERIMENTS.json`).
- **Selected Frozen Gates:** Adaptive = `gate_e_aux_only` (`mean=681.54 ms`, `+2.16%`, `344.0` exp `-8.27%`, activation `0.399`), Warmup = `gate_d_warm_1` (`664.71 ms`, `-0.36%`, `375.0` exp).

---

## Contribution 7 — 3-Track Interleaved Matched Ablation & Production Decision (Phase O)

Evaluated `8` arms × `3` interleaved rounds (`[0..7]`, reversed, shuffled) across `fresh_final_held_out` (`66` non-unit cases), `hist_held_valid_regression` (`68` valid historical held-out cases after excluding the 12 invalid generator cases), and `vietnamese_114_regression` (`MATCHED_PERFORMANCE_ABLATION.json`):

| Arm | `fresh_final_held_out` Latency (`delta%` vs M0) | `fresh_final_held_out` Exp (`delta%`) | `fresh_final_held_out` 95% Cluster CI (ms/prob) | `hist_held_valid` Latency (`delta%`) | `hist_held_valid` Exp (`delta%`) | `vi_114` Latency (`delta%`) | `vi_114` Exp (`delta%`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `arm0_s2_m0_baseline` | `619.16 ms` (`0.0%`) | `371.0` (`0.0%`) | `[0.0, 0.0]` | `1570.95 ms` (`0.0%`) | `819.0` (`0.0%`) | `2378.85 ms` (`0.0%`) | `1498.0` (`0.0%`) |
| `arm1_linear_r1_dense_always_on` | `659.93 ms` (`6.58%`) | `348.0` (`-6.2%`) | `[0.2107, 1.0219]` | `1047.91 ms` (`-33.29%`) | `532.0` (`-35.04%`) | `2604.93 ms` (`9.5%`) | `1557.0` (`3.94%`) |
| `arm2_linear_r1_fast_always_on` | `625.74 ms` (`1.06%`) | `348.0` (`-6.2%`) | `[-0.1388, 0.3401]` | `1011.36 ms` (`-35.62%`) | `532.0` (`-35.04%`) | `2445.7 ms` (`2.81%`) | `1557.0` (`3.94%`) |
| `arm3_linear_j_fast_always_on` | `668.36 ms` (`7.95%`) | `346.0` (`-6.74%`) | `[0.1123, 1.5948]` | `1055.78 ms` (`-32.79%`) | `520.0` (`-36.51%`) | `2562.0 ms` (`7.7%`) | `1549.0` (`3.4%`) |
| `arm4_linear_r1_adaptive_frozen` | `648.44 ms` (`4.73%`) | `348.0` (`-6.2%`) | `[0.041, 0.9596]` | `1057.27 ms` (`-32.7%`) | `536.0` (`-34.55%`) | `2499.24 ms` (`5.06%`) | `1603.0` (`7.01%`) |
| `arm5_linear_j_adaptive_frozen` | `713.89 ms` (`15.3%`) | `346.0` (`-6.74%`) | `[1.0313, 1.9004]` | `1070.87 ms` (`-31.83%`) | `525.0` (`-35.9%`) | `2491.07 ms` (`4.72%`) | `1599.0` (`6.74%`) |
| `arm6_linear_r1_warmup_frozen` | `668.66 ms` (`7.99%`) | `371.0` (`0.0%`) | `[0.2154, 1.4464]` | `1551.36 ms` (`-1.25%`) | `819.0` (`0.0%`) | `2455.58 ms` (`3.23%`) | `1498.0` (`0.0%`) |
| `arm7_mlp_r1_reference` | `751.56 ms` (`21.38%`) | `354.0` (`-4.58%`) | `[1.4966, 2.5664]` | `1332.92 ms` (`-15.15%`) | `597.0` (`-27.11%`) | `2828.33 ms` (`18.89%`) | `1578.0` (`5.34%`) |

- **Difficulty Subgroup (`fresh_final_held_out` `arm2` vs `arm0`):** `easy` (`n=16`: `-4.36%` ms, `0.0%` exp), `medium` (`n=22`: `+4.55%` ms, `0.0%` exp), `hard` (`n=28`: **`-0.03%` ms**, **`-9.24%` exp**; `arm3` `-10.04%` exp).
- **Why Mean Wall-Clock Doesn't Drop Across Every Track:** Isolated phase profiling shows `exact_verify_ms` (~`191–198 ms`), `operator_exec_ms` (~`100 ms`), and `candidate_gen_ms` (~`72–76 ms`) dominate `fresh_final_held_out` runtime (~`550 ms` out of `619 ms`), while Linear inference + features add ~`12–14 ms` (`~2%`) and occasionally trigger deeper second-plan exploration on `vi_114` (`+3.94%` exp).
- **Telemetry Accounting Note (Verified):** In `MATCHED_PERFORMANCE_ABLATION.json`, `arm1.policy_ms_total` (`2.668 ms` on `fresh_final_held_out`, `17.277 ms` on `vi_114`) counts only `score_candidates` inside `PolicyGuide`, excluding `candidate_features_batch` invoked directly by `planner.py`, whereas `arm2.policy_ms_total` (`12.55 ms` / `55.259 ms`) captures fused feature+scoring inside `offsets_for_candidates`. End-to-end wall-clock latency confirms `arm2` is **strictly faster** than `arm1` across all 3 tracks (`1.06%` vs `6.58%`, `-35.62%` vs `-33.29%`, `2.81%` vs `9.5%`).
- **Conclusion:** **`ADAPTIVE_POLICY_EFFECTIVENESS = SEARCH_EFFICIENCY_GAIN_ONLY`**, **`MODEL2_PRODUCTION_ADOPTION = M0_REMAINS_PREFERRED`**.

---

## Contribution 8 — Isolated Exact Geometry Prototypes & Pre-Integration Contracts (Phases L–M)

- Verified all **3** prototypes (`29 / 29` isolated cases passing in `prototypes_results.json`) reusing `geometry.curved`, `geometry.kernel`, `geometry.measure`, `geometry.metric`, and `geometry.exact` without touching production schemas/Registry (`ADVANCED_GEOMETRY_PROTOTYPE_REPORT.md`, `PROTOTYPE_INTEGRATION_CONTRACTS.md`):
  - **L1 (`10/10`):** Sphere–plane secant circle, tangency vs `ERR_TIEP_XUC`, existing center/`M` reuse, oblique Gram metric, disjoint/non-positive radius refusal.
  - **L2 (`11/11`):** Finite vs infinite cylinder & cone sections with explicit cap-clipping & open-conic guards (`UNSUPPORTED_CLIPPED_CONIC_SECTION`, `UNSUPPORTED_OPEN_OR_CLIPPED_CONIC`).
  - **L3 (`8/8`):** Polyhedron insphere with strict interior face contact, exact `3V / S_total` cross-check, non-inscribable cuboid `2x4x2` refusal (`NO_INSCRIBED_SPHERE`), and explicit `EXACT_COORDINATE_DOMAIN_LIMITATION` on irrational-incenter `(1,1,1)` tetrahedron.
