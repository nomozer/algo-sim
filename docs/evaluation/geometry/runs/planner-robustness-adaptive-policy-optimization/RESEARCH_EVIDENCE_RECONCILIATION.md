# Research Evidence Integrity Reconciliation (Phase B1–B3)

**Supersedes Ambiguous Phrasings Without Mutating Historical Artifacts**  
**Historical Subject Audited:** `dynamic-construction-planner-model2` (`1daf45bd5273eea8f66cc4a025e41a5b4dfdbc32` / code `b1ccecd70110267b97b54c3dd386a2977572286b`)  
**Previous Archive Recoverability:** `sha256=c98958e16c924caa75b152139e8d22874623b1aa49f7add07b3caed9c6da90b5`, `size=238069 B`, `zip.testzip()=None` (`12` members, recoverable)

---

## B1. Experience Record & `IMPLEMENTATION_ERROR` Reconciliation (`10,383` vs `10,407` and `24` vs `48`)

Recomputed directly from raw `D:\tmp\axo-session2-model2-experience-learning\dataset\experience_records.jsonl` and `D:\tmp\axo-session2-model2-experience-learning\build_experience_dataset.py`:

1. **Actual JSONL Line Count (`experience_records_total`):** **`10383`** rows (`sum(raw_class_counts) == 10383`), mutually exclusive `outcome_class` per `(problem_id, state_sig, action_id)` record (`unique_state_action_keys = 10383`, `unique_full_tuples = 10383`, `duplicate_state_action_keys = 0`). Distinct `(problem_id, state_sig, operator_id)` triples is `7845` (multiple distinct `inputs` / `action_id` instantiations can share an `operator_id` in the same state).
2. **Exact Source of `10407` (`+24` discrepancy) and `"24"` vs `"48"`:**
   - In `build_experience_dataset.py:332-340`, each problem ran **3 rollout arms** (`m0`, `cf_aux`, `cf_rev`).
   - Across the 677 positive problems, **8 `polygon_area` problems** triggered `TypeError: '<=' not supported between instances of 'Radical' and 'int'` at `planner.py:1866` before expanding any state, across all 3 arms => **`8 × 3 = 24` rollout-arm exceptions**.
   - Line 496 incremented `outcome_counts["IMPLEMENTATION_ERROR"] += impl_err` (adding **`24`** to the aggregate taxonomy dict `{'VALID_SUCCESS': 3304, 'VALID_BUT_SUBOPTIMAL': 1323, 'VALID_UNEXPLORED': 2057, 'VERIFIED_DEAD_END': 1136, 'INVALID_PRECONDITION': 435, 'DUPLICATE_STATE': 1837, 'DUPLICATE_GEOMETRIC_OBJECT': 97, 'BUDGET_EXHAUSTED': 145, 'UNSUPPORTED_OPERATOR': 0, 'VERIFICATION_FAILURE': 49, 'IMPLEMENTATION_ERROR': 24}` so its column sum became `10383 + 24 = 10407`), whereas line 339 did **not** emit dummy JSONL rows (`IMPLEMENTATION_ERROR` rows in `experience_records.jsonl` = **`0`**).
   - Meanwhile, the prose string `"48 IMPLEMENTATION_ERROR records"` at `build_experience_dataset.py:854` (copied into `known_planner_implementation_error_note` and `EXPERIENCE_DATASET_MANIFEST.json`) was an un-regenerated draft string written before the builder switched or counted; exact replay of `build_experience_dataset.py` produces **`24`** pre-expansion rollout-arm exceptions across **`8`** structured problems (`24 = 8 problems × 3 rollout arms`).
3. **Raw JSONL Breakdown by Outcome Class (`10383` records):**
   - `BUDGET_EXHAUSTED`: `145`
   - `DUPLICATE_GEOMETRIC_OBJECT`: `97`
   - `DUPLICATE_STATE`: `1837`
   - `IMPLEMENTATION_ERROR`: `0`
   - `INVALID_PRECONDITION`: `435`
   - `UNSUPPORTED_OPERATOR`: `0`
   - `VALID_BUT_SUBOPTIMAL`: `1323`
   - `VALID_SUCCESS`: `3304`
   - `VALID_UNEXPLORED`: `2057`
   - `VERIFICATION_FAILURE`: `49`
   - `VERIFIED_DEAD_END`: `1136`
   - Split distribution in JSONL: `{'final_test_protocol_a': 2647, 'final_test_protocol_b': 576, 'negative_safety_probe': 18, 'train_a': 5929, 'val_a': 1213}` (`sum = 10383`).

---

## B2. Latency Sign Standardization & Ambiguity Correction

Historical benchmark numbers were **NOT** wrong in raw JSON (`MATCHED_PERFORMANCE_ABLATION.json`), but the summary prose in `PROGRESSIVE_EXPERIENCE_LEARNING_REPORT.md:27` used opposite-signed "reduction" percentages (`Held-out latency -3.45%`) alongside raw signed deltas.

**Canonical Formula Adopted Across All New Artifacts:**

```text
latency_delta_pct = (candidate_latency_ms - baseline_latency_ms) / baseline_latency_ms * 100.0
```

- **Negative (`< 0`):** candidate is **faster** (latency decreased).
- **Positive (`> 0`):** candidate is **slower** (latency increased).

| Historical Track / Arm (`MATCHED_PERFORMANCE_ABLATION.json`) | Baseline `M0` Mean | Candidate Mean | Raw `delta_vs_m0_s2_pct` | Old Ambiguous Prose | Standardized Interpretation |
|---|---:|---:|---:|---|---|
| `held_80`: `arm5_s2_linear_r3_L2` | `956.05 ms` | `989.06 ms` | `+3.45%` | `Held-out latency -3.45%` (`reduction = -3.45%`) | **`+3.45%` SLOWER** (`-13.86%` fewer expansions `505 -> 435`) |
| `vi_114`: `arm5_s2_linear_r3_L2` | `2841.87 ms` | `2995.35 ms` | `+5.40%` | `Vietnamese 114-case latency -5.40%` | **`+5.40%` SLOWER** (`+3.73%` more expansions `1500 -> 1556`) |
| `vi_114`: `arm7_s2_linear_r3_L3_warmup` (`warmup=2`) | `2841.87 ms` | `2640.98 ms` | `-7.07%` | `-7.07%` faster | **`-7.07%` FASTER** (`0.0%` expansion change, `270` vs `1167` calls) |

All benchmarks in this campaign separately report: **total corpus ms, mean ms/problem, p50 ms, p95 ms, feature extraction ms, gate ms, policy inference ms, search latency, and verification ms**, plus explicit separation from Product E2E HTTP latency (`NOT_MEASURED_LIVE_HTTP`).

---

## B3. Dataset Split Integrity Reclassification

Recomputed from `D:\tmp\axo-session2-model2-experience-learning\corrections\verified_corrections.jsonl`:
- `verified_corrections.jsonl` contains **`79`** records: **`{'train_a': 52, 'val_a': 27}`** (`52` from `train_a`, `27` from `val_a`).
- Furthermore, historical `val_a` was used for seed selection/hyperparameter choice in Round 1 and Round 3, and historical `final_test_protocol_a` / `final_test_protocol_b` were published in the prior campaign.
- **Mandated Classification for This Campaign:**
  1. Historical `train_a`, `val_a`, `Protocol A`, `Protocol B` => **Historical Regression Benchmarks ONLY** (never claimed as fresh untouched validation/test for newly tuned adaptive gates or newly retrained correction policies).
  2. New Phase K corpus => strictly disjoint by `structural_group` from all 701 historical problems and 138 Vietnamese cases, split once into **`fresh_dev`** (for Phase H/I/J tuning/selection) and frozen **`fresh_final_held_out`** (evaluated only once after freezing candidate policies).
