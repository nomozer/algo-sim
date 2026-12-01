# FINAL_MASTER_REPORT — AXO Session 2: search-engine optimization, resource guard, Model 2 V3

- **Run ID:** `search-engine-optimization-model2-v3`
- **Branch:** `feat/dynamic-construction-planner-model2`
- **Started from:** `570992990` (clean; product commit `db2ee9a69`; merge-base with `main` = `08b40cc3c`)
- **Policy:** `ALLOW_LIVE_AI=0`, 0 external AI calls. `main`, Session 1, shared contracts, `CACHE_VERSION=158`,
  `EVALUATION_CANDIDATE.json` and `cache_identity.lock.json` were not touched. No re-freeze, merge, push or PR.
- **Defaults unchanged:** `AXO_DYNAMIC_CONSTRUCTION_MODE="off"`, `AXO_MODEL2_ADVISOR_MODE="off"`,
  `HYBRID_ROUTE_MODE="live"`; the search engine stays `legacy` unless `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized`.
- **Evidence class:** `INTERNAL_PROSPECTIVE`.

## 1. Baseline (this merges `SESSION2_SEARCH_OPTIMIZATION_BASELINE.md`)

- Artifacts verified:
  - V1 file `f4885ed2ef1e8857ad26e24c35fb1ba673d6baa2ed762f89a28e8f6e73b27446`.
  - V2 file `c1a8c25fe9eab87fb850491716dc5a6a91b2dbc0364cc371dfc230593fef9f85`,
    weights `368a8f5b83c1f8d30cf4bd38fd5748f2cc435ec1bb428fc56337def3134ab996`, schema `/1`, contract `dd2bb4efebf760a4`.
- On the current code, the legacy M0 and V2 rows of the old 120-problem test reproduce exactly (120/120 each,
  timing fields excluded).
- That 120-problem set is now **exposed regression only**.

## 2. Root cause (`PLANNER_PERFORMANCE_ROOT_CAUSE_REPORT.json`, `RESOURCE_GUARD_AND_SEARCH_STATE_AUDIT.md`)

1. **`tracemalloc` guard (R0)** costs 4–6× of search time. The 128 MiB limit never binds (max peak is 4.9 MiB
   over 508 problems). It is **unsafe under concurrency**: tracing is process-global, so one search's
   `stop()` blinds another (5/5 two-thread trials; 7/12 searches in the 4-thread stress). It also stops
   tracing that someone else started.
2. **Wasted L0–L4 replays:** 634 replays for 164 served plans. The rest were duplicate-footprint goal states
   that were discarded after replay.
3. **Repeated exact operator execution:** the same operator on the same exact inputs ran across sibling
   states; 89.5% of executions were repeats.
4. **V2 fallback waste and multi-plan cost:** the full M0 restart doubles cost on unsolvable problems, and
   policy ordering of the alternative-plan search raised full expansions by 16%.

## 3. What was built (all opt-in, defaults = legacy behaviour)

- **`SearchBudget(resource_guard="structural")` (R1):**
  - per-search bounds: frontier ≤ 600, objects per state ≤ 256, exact coordinate ≤ 4096 bits;
  - no global state; fails closed exactly like R0.
- **`reuse_operator_results`:** per-search memo of `execute_operator` (full pure-function key, kernel errors
  replayed).
- **`skip_duplicate_plan_verification`:** no replay of goal states that duplicate a verified, collected plan.
- **`plan(deadline=)`** and **`plan_with_policy_fallback(share_deadline=True)`:** one request clock, never
  reset by fallback.
- **Controller C\*** (`PolicyGuide.first_plan_only`, `stall_expansions`): policy guidance until the first
  verified plan; on stall the *same* search continues in M0 order (frontier re-keyed); no restart.
- **Product wiring through env only:** `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized`, `AXO_MODEL2_POLICY_*`.
- **Equivalence:** the optimized engine is **output-identical to legacy on 628/628 problems**: same status,
  plans, lineages, score tuples and expansions, for first-plan and full search.

## 4. Results

**Engine (median of 5 interleaved, order-randomised repetitions, product 2000 ms clock, test2):**

| | first-plan p50 / p95 / total | full bundle p50 / p95 / total |
|---|---|---|
| M0 legacy | 36.6 / 228.5 ms / 11.6 s | 52.5 / **2009.5** ms / 37.3 s |
| **M0 optimized** | **6.6 / 47.8 ms / 1.8 s** | **8.7 / 270.1 ms / 5.0 s** |

The re-run gave the same picture (28.3 → 5.1 ms first-plan p50; 31.9 → 3.9 s full total).

Exposed-suite p95 (oracle-scored, pass counts unchanged):
- `/2`: 843.6 → 102.4 ms
- prospective_s2: 2023.6 → 272.6 ms

Peak RSS is 67.6 MB (legacy) vs 70.9 MB (optimized).

**Search counts (deterministic; test2; vs optimized M0):**

| arm | first-plan expansions | W/T/L | cluster-bootstrap CI | tight caps 2/3/4/6/8/12 | full expansions | plans |
|---|---:|---|---|---|---:|---:|
| M0 | 850 | — | — | 40/72/82/93/98/105 | 2702 | 147 |
| G hand-written ranker | 828 | 13/105/2 | [−0.32, −0.07] | 40/73/87/95/100/107 | 2703 | 147 |
| V2 + C\* | 750 | 19/98/3 | [−1.53, −0.32] | 40/77/90/99/105/109 | 2707 | 147 |
| control (seeds 1/2/3) + C\* | 737 / 742 / 740 | 22/96/2 | [−1.59, −0.42] | 40/77/90/103/108/109 | 2703 | 147 |
| **V3 (seeds 1/2/3) + C\*** | **668 / 671 / 670** | **23/94/3** | **[−2.88, −0.57]** | **40/77/90/105/109/109** | 2708 | 147 |

Every arm had 0 answer mismatches, all plans passed L0–L4, 0 problems were lost, and plans were equal to M0.
Isolated top-1 on test2: V3 80.5%, control 76.0%, V2 75.8%, generator order 69.1%.

**Model 2 wall time on test2 vs optimized M0:**

| | first-plan p50 | first-plan p95 | first-plan total | full-bundle total |
|---|---:|---:|---:|---:|
| V3 + C\*, prereg run | 1.30× | 0.71× | 0.99× | 1.27× |
| V3 + C\*, after-fix re-run | 1.27× | 0.89× | 0.92× | 1.05× |

## 5. Decision matrix

```text
SESSION2_BASELINE_INTEGRITY            = PASS (570992990, clean, V1/V2 artifacts verified)
MODEL2_V2_ARTIFACT_INTEGRITY           = PASS
PERFORMANCE_BASELINE_REPRODUCED        = PASS (legacy M0/V2 rows 120/120 identical)
PERFORMANCE_ROOT_CAUSE_VERIFIED        = PASS (PLANNER_PERFORMANCE_ROOT_CAUSE_REPORT.json)
RESOURCE_GUARD_CANDIDATE_MEASURED      = PASS (R1 structural)
RESOURCE_GUARD_SAFETY                  = PASS (bounds fail closed + recover; concurrency 0 mismatch) — structural bound, not a hard byte limit
RESOURCE_GUARD_SEMANTIC_COMPATIBILITY  = OUTPUT_IDENTICAL_628_OF_628; SEMANTICS_CHANGED (allocation peak → structural)
RESOURCE_GUARD_ADOPTION                = PENDING_OWNER_APPROVAL
SEARCH_STATE_IDENTITY_CORRECTNESS      = PASS (signature used per search only; no cross-metric reuse)
SEARCH_ENGINE_OPTIMIZATION             = PASS (≈8× full-bundle wall time, identical outputs)
VERIFIED_COMPUTATION_REUSE             = PASS (89.5% operator hits; replays 634 → 303; final L0–L4 untouched)
FALLBACK_COMPLETION_SAFETY             = PASS_MEASURED (C* no restart: 0 lost on dev2/test2/old test) — not a proof
FALLBACK_BUDGET_EFFICIENCY             = PASS (0 restarts; full expansions ≈ M0)
REQUEST_DEADLINE_COMPLIANCE            = PASS (expired deadline ⇒ SEARCH_TIMEOUT; shared, never reset) — experimental
FIRST_PLAN_SEARCH_EFFICIENCY           = PASS (V3: 850 → 668, CI < 0)
FULL_MULTIPLAN_SEARCH_EFFICIENCY       = PARITY (2708 vs 2702; was +16% with V2 F0)
ALTERNATIVE_PLAN_QUALITY               = UNCHANGED (147 plans; distinct operator multisets equal to M0; pedagogy not measured)
MODEL2_V3_TRAINING_SIGNAL              = PASS (117 verified corrective dev2 states)
MODEL2_V3_DATASET_QUALITY              = PASS_WITH_LIMITS (3 dev2 families; 41/117 control overlap)
MODEL2_V3_TRAINING_COMPLETED           = PASS (3 seeds, stable)
MODEL2_V3_ARTIFACT_VERIFIED            = PASS (e3a7f42a…, weights 345b3894…, loaded by the live backend)
ERROR_DRIVEN_LEARNING_IMPROVEMENT      = PASS_INTERNAL_PROSPECTIVE (V3 668 < control ≈740 < V2 750) — gap concentrated in F14
UNSEEN_FAMILY_GENERALIZATION           = PASS_INTERNAL_PROSPECTIVE (3 families only)
CATASTROPHIC_FORGETTING_CHECK          = PASS (exposed suites unchanged; old test 421 vs M0 476, 116/116)
OPTIMIZED_M0_BASELINE                  = PASS (OPTIMIZED_M0_PREFERRED)
MODEL2_INCREMENTAL_VALUE               = SEARCH_COUNTS_ONLY
END_TO_END_LATENCY_GATE                = FAIL (V3 first-plan p50 1.27–1.30×; full total 1.05–1.27×)
RESOURCE_BUDGET_GATE                   = PASS (peak RSS +3.3 MB vs legacy; 200 repeated requests +3.6 MB)
CONCURRENT_REQUEST_GATE                = PASS for structural; FAIL for legacy R0 (blind guard) — default still R0
MATHEMATICAL_CORRECTNESS_GATE          = PASS
MODEL2_SECURITY_GATE                   = PASS (19 + 26 tests; Needle 3 21/21)
DETERMINISTIC_FALLBACK_GATE            = PASS
SCENE3D_DYNAMIC_STEPS_GATE             = PASS (8/8 both modes, 2 captured runs each; 1 undiagnosed early exit per mode)
CONSTRUCTION_ENDPOINT_E2E              = PASS
MODEL2_ADOPTION_DECISION               = MODEL2_NO_INCREMENTAL_PRODUCT_GAIN; V3_EXPERIMENTAL_CANDIDATE
MAIN_ANALYZE_INTEGRATION               = BLOCKED_SHARED_CONTRACT_APPROVAL
SHARED_CONTRACT_APPROVAL_STATUS        = PENDING_OWNER_APPROVAL (SHARED_CONTRACT_CHANGE_PROPOSAL.md addendum)
HISTORICAL_FREEZE_INTEGRITY            = PASS (127 files, 7bd85b6e…)
CURRENT_FREEZE_STATUS                  = EXPECTED_PRE_REFREEZE_DRIFT
REGRESSION_GATE                        = PASS_NON_FREEZE_SUITES (13 316 passed; 11 freeze guards + cat16 pre-commit; Vitest 2306/2306; build PASS)
FULL_PRODUCT_GATE                      = BLOCKED_BY_EXPECTED_FREEZE_DRIFT
READY_FOR_OWNER_REVIEW                 = YES
```

## 6. Deviations

1. **Post-switch feature computation fix after opening test2.** Search counts are unchanged; timing was
   re-measured and both runs are reported. test2 is now exposed for latency.
2. **E2E flake.** The first attempt of each E2E mode exited before writing a report, with uncaptured output.
   It was not diagnosed.
3. **Not run:**
   - pairwise-loss training (listwise kept);
   - a feature-schema change (no evidence of missing information);
   - Needle 3 and M5 (no search-time interface; no new hypothesis);
   - cooperative cancellation (sync route; only deadlines).
4. **Data outside git.** Datasets and models live in `%LOCALAPPDATA%/axo-slm/model2-policy`; reproduction
   commands are in `MODEL2_VERSION_REGISTRY.json`.
