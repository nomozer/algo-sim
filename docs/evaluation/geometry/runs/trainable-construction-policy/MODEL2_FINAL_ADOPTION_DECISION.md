# MODEL2_FINAL_ADOPTION_DECISION

**Decision: keep the deterministic planner (M0) as the product default.** Model 2 V2
(`axo-construction-policy@v2`, linear, 70 parameters) becomes the **opt-in experimental search policy**
(`AXO_MODEL2_ADVISOR_MODE=trained_policy` + `AXO_MODEL2_POLICY_PATH` + `AXO_MODEL2_POLICY_SHA256`). No default
flag changes. V1 is superseded and kept for rollback.

## Preregistered criteria (PREREGISTRATION.md) vs measurement on the frozen test split (120 problems, 3 unseen triangle-based families)

| Criterion | Result | Met |
|---|---|---|
| Answer mismatch vs M0 = 0 | 0 (V1, V2, all ablations, adversarial) | ✔ |
| L0–L4 on every served plan | all | ✔ |
| Baseline-solved-but-arm-failed = 0 | first-plan 0; full budget with fallback 0 (raw policy without fallback: 1, a multi-goal F3 problem) | ✔ (with fallback) |
| Exposed `/1` 40/40, `/1`-v2 37/40, `/2` 60/60, prospective_s2 48/48 unchanged | unchanged for M0, V1, V2 | ✔ |
| Mean first-plan expansion delta < 0 with bootstrap 95% CI upper < 0 | V2: −0.357, CI [−0.635, −0.148]; 14 wins / 101 ties / **0 losses** | ✔ |
| or more tight-budget solves at ≥ 3 of 6 caps, none worse | V2 better at all 6 caps (2: 67 vs 65, 3: 98 vs 92, 4: 104 vs 100, 6: 114 vs 109, 8: 115 vs 112, 12: 115 vs 114) | ✔ |
| V2 not worse than V1 on the primary metric | V2 298 vs V1 334 first-plan expansions (V1 ≈ M0: 13/85/17, CI [−0.313, 0.200]) | ✔ |

## Why it is not the default

1. **End-to-end latency did not improve.** Per-decision inference is 0.19–0.35 ms, but p50/p95 differences
   are within run-to-run variance, and total time is higher (fallback re-runs M0 on 5 budget-exhausted
   problems; 4 of them are also unsolved by M0). See `MODEL2_PERFORMANCE_AND_RESOURCE_REPORT.json`.
2. **The full multi-plan search is not cheaper.** Total expansions at the product budget are 2511 vs 2166.
   The policy reorders alternative-plan search and does not prune.
3. **The isolated top-1 next action is not better than the hand-written generator order** (test 76.6% vs
   79.4%). V2's gain comes from top-2 recall (93.3% vs 84.5%) and from interaction with cost + heuristic
   inside search.
4. **Evidence class is `INTERNAL_PROSPECTIVE`.** The agent built the generator, the families and the labels.
   There is no external or student data. Effect size is modest: ~12% fewer first-plan expansions on a
   baseline that already needs ~2.9 per problem.

## What the error-driven loop showed

- V1 (trained only on the four quadrilateral-base training families) did not generalize: ≈ M0 on test.
- Failure attribution on dev found the dominant cause (19 of 24 V1 decisions in regressed problems took a
  longer verified continuation). The cause was not invalid actions.
- V2 = training data ∪ 154 verified corrections of V1's own dev errors. On unseen test families it beat V1
  and M0 with 0 losses.
- Data-quantity control (`V2-datactl`: same training data + all dev states, no error selection) ≈ V1.
  The improvement is attributable to selecting verified corrections, not to adding dev data.
- The cost-to-go-weighted ablation (`V2-ctg`) was marginally better (293 vs 298). It was preregistered as
  an ablation, so it is not adopted.

## Upgrade path (not done here)

- Replace the planner's `tracemalloc` guard with a cheaper size bound (diagnosed as ~4–6× of M0 search
  time). This is a planner semantics change and needs its own review.
- Split the budget between guided and fallback search, instead of re-running M0 from scratch.
- Add search-time pruning based on a verified dead-end predictor, to make multi-plan search cheaper.
- Get independent (non-agent) problem sets before claiming external generalization.
