# FINAL_MASTER_REPORT — AXO Session 2: Trainable Model 2 construction policy

- **Run ID:** `trainable-construction-policy`
- **Branch:** `feat/dynamic-construction-planner-model2` (worktree `.superpowers/worktrees/dynamic-construction-planner-model2`)
- **Started from:** `f1ef150bb` (clean tree; merge-base with `main` = `08b40cc3c`)
- **Policy:** `ALLOW_LIVE_AI=0`, 0 external AI calls, 0 Gemini calls. `main`, Session 1, shared contracts,
  `CACHE_VERSION=158`, `EVALUATION_CANDIDATE.json` and `cache_identity.lock.json` were not touched.
- **Defaults unchanged:** `AXO_DYNAMIC_CONSTRUCTION_MODE="off"`, `AXO_MODEL2_ADVISOR_MODE="off"`, `HYBRID_ROUTE_MODE="live"`.
- **Evidence class:** `INTERNAL_PROSPECTIVE`. Agent-built generator, families and labels; there is no
  external or independent evaluation.

## 1. What was built

1. **Search-time Model 2** (`backend/app/simulation/construction/policy.py`):
   - Label-invariant features over the planner's own dynamic candidates (69 features).
   - Validated artifact loader: schema, operator-contract hash, weights SHA-256, finite checks, file-SHA pin.
   - Pure-stdlib inference.
   - `PolicyGuide` adds `beta·Σ−log softmax` to child priorities inside the existing best-first search.
   - `plan_with_policy_fallback` re-runs M0 when guided search exhausts its budget.
   - Bounded `ExperienceLog`.
2. **Planner hook** (`planner.py`): new optional `policy_guide=`, `experience=` arguments. Behaviour is
   identical when they are `None` (all pre-existing suites unchanged).
3. **Product route:** new advisor mode `trained_policy` on the existing `/api/simulation/construction/plan`
   and `/analyze-text` (shared helper `plan_for_advisor_mode`). It needs an explicit artifact path and a
   SHA-256 pin. No new endpoint.
4. **Offline continual-learning loop** (`backend/scripts/construction_policy_pipeline.py`):
   `generate → collect → dataset (verified labels) → train → evaluate → corrections → merge → train`,
   plus `audit`, `isolated`, `adversarial`, `exposed`, `perf` and `report`. Every step is deterministic and
   re-runnable on new failure data.
5. **Tests:** `backend/tests/geometry/test_construction_policy.py`, 19 tests covering features, faults,
   guided-search safety, fallback, experience, dataset poisoning, training determinism and the API mode.

## 2. Data (frozen before training — `PREREGISTRATION.md`)

Problems come from 9 structural solid families. Labels and dimensions are randomised. Splits are by family:

| split | families | problems | fingerprints | rankable states |
|---|---|---:|---:|---:|
| train | cuboid, square prism, square / rect pyramid with ⊥ edge | 160 | 115 | 328 |
| dev | right-triangle pyramid ⊥ edge, regular square pyramid | 80 | 44 | 163 |
| test | regular tri prism, equilateral pyramid ⊥ edge, regular tri pyramid | 120 | 88 | 252 |

- Labels come from verified bounded search: an action is preferred iff it leads to an L0–L4-verified solution.
- Class-D problems (no verified solution; 3 train, 1 dev) are excluded, not counted against the model.
- Leakage: 0 duplicate problems, 0 shared fingerprints, 0 shared families across splits. Identical decision
  contexts across splits: 0.8–3.2%. Details: `DATASET_LEAKAGE_AND_QUALITY_AUDIT.json`.
- The exposed `/1`, `/2` and prospective_s2 suites were used **only** as regression sets.

## 3. Training rounds

| | V1 | V2 (primary) |
|---|---|---|
| data | train (1859 states) | train ∪ 154 verified corrections of V1's dev errors |
| model | linear, 70 params, selected over MLP-16 (1137 params) by dev loss | same hyperparameters, no re-tuning |
| artifact sha256 | `f4885ed2ef1e8857ad26e24c35fb1ba673d6baa2ed762f89a28e8f6e73b27446` | `c1a8c25fe9eab87fb850491716dc5a6a91b2dbc0364cc371dfc230593fef9f85` |
| reproducible | weights bit-identical on retrain | file bit-identical on retrain |

**V1 failure analysis (dev):**
- 28 decisions put an invalid action first (A).
- 35 put a valid-but-unhelpful action first (B).
- 91 took a longer verified continuation (B-detour).
- 0 problems had a failure signal but no verified correction.

The detour cause was confirmed before the fix: 19 of 24 V1 top-1 decisions in the 10 regressed problems.

## 4. Results (frozen test, paired vs M0, beta 0.5)

| arm | first-plan solved | first-plan expansions | W/T/L vs M0 | 95% CI Δ/problem | tight-budget solves at caps 2/3/4/6/8/12 | full budget (with fallback / raw) |
|---|---:|---:|---|---|---|---|
| M0 | 115/120 | 339 | — | — | 65/92/100/109/112/114 | 116 / 116 |
| V1 | 115/120 | 334 | 13/85/17 | [−0.313, 0.200] | 67/86/92/109/114/115 | 116 / 116 |
| **V2** | 115/120 | **298** | **14/101/0** | **[−0.635, −0.148]** | **67/98/104/114/115/115** | 116 / 115 |
| V2-datactl (ablation) | 115/120 | 334 | 13/87/15 | [−0.304, 0.183] | 67/87/92/109/114/115 | 116 / 116 |
| V2-negated (Task E fixture) | 115/120 | 567 | 0/51/63 | [0.833, 2.526] | 37/59/78/101/108/112 | 116 / 115 |

For every arm: answer mismatches vs M0 = 0 and L0–L4 passed on every served plan. Exposed suites are
unchanged for M0 / V1 / V2: 40/40, 37/40, 60/60, 48/48.

Isolated policy accuracy (test, 252 states), compared with the planner's generator order:

| metric | generator order | V2 |
|---|---:|---:|
| top-1 useful | 79.4% | 76.6% |
| top-2 recall | 84.5% | 93.3% |
| invalid ranked first | 0/22 | 0/22 |

For comparison, V1 on dev ranked an invalid action first in 8/11 states.

## 5. Performance, security, Scene3D

- **Performance:**
  - Inference: 0.19–0.35 ms per decision, 70 params, ≈ 6.6 KB, stdlib only.
  - Peak process RSS: 68.5 MB.
  - No end-to-end latency gain: total time is higher because of fallback re-runs.
  - Diagnosed (not changed): the planner's pre-existing `tracemalloc` guard costs ~4–6× of M0 search time.
    Together with the 2000 ms wall clock, it explains the Session 2 p95 swing of ~477 → ~870 ms.
- **Security:**
  - 21 fault/security scenarios (`MODEL2_SECURITY_AND_FALLBACK_REPORT.json`) all fail closed to M0 order or
    to the deterministic planner, and the answers do not change.
  - The policy sees only floats.
  - The existing 21 Needle 3 tests still pass.
- **Scene3D:** live backend plus fresh `dist` in Chromium, 8/8 flows with the advisor off and 8/8 with
  `trained_policy`. In the second run the backend actually loaded V2 with the pinned SHA and the
  telemetry recorded it.

## 6. Decision matrix

```text
SESSION2_BASELINE_INTEGRITY            = PASS
CONSTRUCTION_V2_INTEGRITY              = PASS
NEEDLE3_TRAINING_FEASIBILITY           = UNSUPPORTED_OR_NOT_VERIFIED
MODEL2_TRAINABLE_ARCHITECTURE_SELECTED = PASS (linear candidate ranker, 70 params)
CONSTRUCTION_EXPERIENCE_COLLECTION     = PASS
FAILURE_ATTRIBUTION_VERIFIED           = PASS
CORRECTIVE_EXPERIENCE_GENERATION       = PASS (154 verified corrective states)
TRAINING_DATASET_QUALITY               = PASS_WITH_LIMITS (328 rankable train states; modest)
DATASET_LEAKAGE_CHECK                  = PASS
MODEL2_V1_TRAINING_COMPLETED           = PASS
MODEL2_V1_ARTIFACT_VERIFIED            = PASS
MODEL2_V1_DYNAMIC_PLANNER_INTEGRATED   = PASS
MODEL2_FAILURE_COLLECTION_COMPLETED    = PASS
MODEL2_VERIFIED_CORRECTIONS_GENERATED  = PASS
MODEL2_V2_TRAINING_COMPLETED           = PASS
MODEL2_V2_ARTIFACT_VERIFIED            = PASS
ERROR_DRIVEN_LEARNING_IMPROVEMENT      = PASS_INTERNAL_PROSPECTIVE
UNSEEN_PROBLEM_GENERALIZATION          = PASS_INTERNAL_PROSPECTIVE (search); NOT_ESTABLISHED (isolated top-1)
CATASTROPHIC_FORGETTING_CHECK          = PASS
MULTISTEP_PLANNING_SUCCESS             = PASS (116/116 with fallback; raw policy 115/116)
SEARCH_EFFICIENCY_IMPROVEMENT          = PASS_FIRST_PLAN_AND_TIGHT_BUDGET; FAIL_FULL_MULTIPLAN_BUDGET
MODEL2_ISOLATED_CAPABILITY             = PARTIAL
MODEL2_END_TO_END_CAPABILITY           = PASS
MATHEMATICAL_CORRECTNESS_GATE          = PASS
MODEL2_SECURITY_GATE                   = PASS
DETERMINISTIC_FALLBACK_GATE            = PASS
MODEL2_PERFORMANCE_GATE                = PASS_PER_DECISION__NO_END_TO_END_GAIN
MODEL2_RESOURCE_BUDGET_GATE            = PASS
MODEL2_ADOPTION_DECISION               = KEEP_DETERMINISTIC_DEFAULT__V2_OPT_IN_EXPERIMENTAL
SCENE3D_DYNAMIC_STEPS_GATE             = PASS
CONSTRUCTION_ENDPOINT_E2E              = PASS
MAIN_ANALYZE_INTEGRATION               = BLOCKED_SHARED_CONTRACT_APPROVAL
SHARED_CONTRACT_APPROVAL_STATUS        = PENDING_OWNER_APPROVAL (no shared contract changed)
HISTORICAL_FREEZE_INTEGRITY            = PASS (127 files, 7bd85b6e…)
CURRENT_FREEZE_STATUS                  = EXPECTED_PRE_REFREEZE_DRIFT (142 vs 127)
REGRESSION_GATE                        = PASS_NON_FREEZE_SUITES
FULL_PRODUCT_GATE                      = BLOCKED_BY_EXPECTED_FREEZE_DRIFT
READY_FOR_OWNER_REVIEW                 = YES
```

`REGRESSION_GATE`: `tests/geometry` gave 13 290 passed and 12 failed. Eleven are the known freeze guards,
unchanged from the baseline. The twelfth is `test_cat16…`, which asserts a clean working tree under
`backend/app` and was re-checked after commit (see `run.json`).

## 7. Deviations and limits (honest)

- **Deterministic fallback was added after the first test-split run.** That run exposed 1 multi-goal
  problem lost by the raw policy. Fallback is mandated by the task (§9.6) and does not change the model.
  Raw-policy numbers are reported alongside.
- **Amendment A:** the correction format (detour relabelling) was added after the V1 failure analysis and
  before any V2 training or test run.
- **M5 and Needle 3 were not run inside search.** Their interfaces rank finished plans or presentation
  steps, and Needle 3 costs 311.6 ms per decision. The fine-tuned Needle 3 arm was not run (feasibility).
- **Datasets and models are kept outside git** (`%LOCALAPPDATA%/axo-slm/model2-policy`). They are
  reproducible from the commands in `MODEL2_VERSION_REGISTRY.json`.
- **Exposed-suite latency** in `ERROR_DRIVEN_LEARNING_COMPARISON.json` was measured before the feature memo.
  `MODEL2_PERFORMANCE_AND_RESOURCE_REPORT.json` is authoritative for latency.
