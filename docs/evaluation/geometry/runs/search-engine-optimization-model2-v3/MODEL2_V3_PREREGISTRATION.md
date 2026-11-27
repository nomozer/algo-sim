# MODEL2_V3_PREREGISTRATION — search-engine candidates, V3 training, new prospective test

Written 2026-11-26. At the time of writing:
- `test2` had been generated and frozen, but no planner, policy or timing run had touched it.
- V3 and its control had not been trained.

## 1. Frozen data

| split | role | families | problems | fingerprints | sha256 (`problems/<split>.json`) |
|---|---|---|---:|---:|---|
| train | training (V1/V2 data) | F1, F2, F4, F5 | 160 | 115 | `ad72b049…27d0a6` |
| dev | V1 corrections (V2 data) | F6, F8 | 80 | 44 | `abea3e4b…cbe9` |
| test | **exposed regression only** (was the V1/V2 test; fallback fixed after opening it) | F3, F7, F9 | 120 | 88 | `8ebfd428…5253` |
| dev2 | controller selection, V2 failure attribution, V3 corrections, control sample | F11 right-tri prism, F12 cube, F15 rect pyramid ⊥ 2nd vertex | 120 | 101 | `70343aac71313ab9e26b6f0dcfc827b61d2ebe122b23acd59a335c05c67dd7e6` |
| **test2** | **new frozen prospective test** | F10 rhombus pyramid ⊥ edge, F13 regular hex pyramid, F14 regular hex prism | 120 | 97 | `c3e9a9a92c558960948510b9bbe0635f039247db78762cf407e8a865b8f5e85a` |

Generator: `construction_policy_pipeline.py generate --seed 20261127 --per-family 40 --splits dev2 test2`.
Multi-goal rate is 25%. `test2` families do not appear in any other split, and hexagonal bases appear
nowhere else. Class: `INTERNAL_PROSPECTIVE`. `test2` is not used for training, features, beta, stall,
fallback, guard, or candidate selection.

## 2. Search-engine candidates (fixed before test2)

- **Optimized M0** = legacy planner plus three opt-in changes:
  - `resource_guard="structural"` with frontier ≤ 600, objects per state ≤ 256, exact coordinate ≤ 4096 bits;
  - `reuse_operator_results=True`;
  - `skip_duplicate_plan_verification=True`.

  On 508 problems (train, dev, test, exposed) it was output-identical to legacy: same status, plans,
  lineages, score tuples and expansions (`v3_equivalence.json`).
- **Controller C\*** (chosen on dev2 from stall ∈ {10, 20, 40}: fewest first-plan expansions, no completeness loss):
  - policy guidance only until the first verified plan;
  - if no plan by 20 expansions, the same search continues in M0 order (frontier re-keyed);
  - no restart; beta 0.5.

## 3. V3 training (fixed)

- Primary V3 = `train_v2 ∪ corrections_v2`. `corrections_v2` holds 117 verified corrective dev2 states where
  V2's top-1 was invalid (4), valid-unhelpful (96) or a longer verified continuation (17); these were
  relabelled as in V2.
- Settings: linear (70 params), lr 0.003, 30 epochs, L2 1e-4, uniform target over `PREFERRED_VERIFIED`,
  feature schema `/1` unchanged. Seeds 1, 2, 3; seed 1 is the candidate, seeds 2 and 3 only check stability.
- **Data-matched control** = `train_v2 ∪ control_v3`. `control_v3` is 117 rankable dev2 states sampled
  uniformly (seed 20261127), stratified to the same per-family counts as `corrections_v2` (48/25/44), and
  not selected by V2's errors. Same seeds and hyperparameters.
- Secondary (reported, not a candidate): V3-ctg, same data with target ∝ exp(−Δcost_to_go).
- Uncontrolled difference: corrections relabel longer verified continuations as lower value, while control
  states keep their original labels.

## 4. Arms evaluated on test2

M0-legacy, M0-optimized, V2+C\*, V3+C\*, control+C\*, G+C\* (hand-written ranker). Every search runs on the
optimized engine except M0-legacy. Counts are deterministic (no wall clock). Latency uses 5 interleaved
repetitions in randomised order, warm-up excluded.

## 5. Decision thresholds (locked)

Safety gates, required for any adoption statement, measured on test2 against optimized M0:
- answer mismatches = 0;
- L0–L4 on every plan;
- 0 problems lost at first plan and at full budget;
- total plans ≥ M0.

Exposed suites `/1` 40/40, `/1`-v2 37/40, `/2` 60/60, s2 48/48 must be unchanged.

Decisions:
- `OPTIMIZED_M0_PREFERRED` (search engine): median full-bundle total wall time ≤ 0.70 × legacy M0 with
  identical outputs. Guard adoption itself stays `PENDING_OWNER_APPROVAL`.
- `V3` is preferred over V2 only if it has fewer total first-plan expansions on test2 than V2 and passes
  every safety gate. "Error-driven" is credited only if V3 also has fewer than the control.
- `MODEL2_READY_FOR_PROMOTION_REVIEW` requires all of:
  - first-plan expansion delta vs optimized M0 with fingerprint-cluster bootstrap 95% CI upper bound < 0;
  - median time-to-first-plan p50 ≤ 0.90 × optimized M0;
  - median full-bundle total time ≤ 1.05 × optimized M0.
- Expansions improve but the latency gates fail ⇒ `MODEL2_NO_INCREMENTAL_PRODUCT_GAIN` (an experimental
  candidate may still be named).
