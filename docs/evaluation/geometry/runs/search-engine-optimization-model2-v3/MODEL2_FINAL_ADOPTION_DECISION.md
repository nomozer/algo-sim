# MODEL2_FINAL_ADOPTION_DECISION — search engine + Model 2 V3

**Decision:**
- **`OPTIMIZED_M0_PREFERRED`** for the search engine.
- **`MODEL2_NO_INCREMENTAL_PRODUCT_GAIN`** for Model 2; V3 (`axo-construction-policy@v3_s1`) is kept as
  **`V3_EXPERIMENTAL_CANDIDATE`**.
- Product defaults are unchanged: `AXO_MODEL2_ADVISOR_MODE=off`, `AXO_CONSTRUCTION_SEARCH_ENGINE` unset
  (legacy), `SearchBudget(resource_guard="tracemalloc")`.
- Making the optimized engine and the structural guard the default needs owner approval
  (`RESOURCE_GUARD_ADOPTION = PENDING_OWNER_APPROVAL`).

## Locked thresholds (`MODEL2_V3_PREREGISTRATION.md`) vs measurement on test2 (120 new problems, 3 unseen families)

| Gate | Threshold | Measured | Result |
|---|---|---|---|
| Safety: answer mismatches / L0–L4 / lost first / lost full / plans | 0 / all / 0 / 0 / ≥ M0 | 0 / all / 0 / 0 / 147 = 147 (every arm) | ✔ |
| Exposed `/1` 40/40, `/1`-v2 37/40, `/2` 60/60, s2 48/48 | unchanged | unchanged for legacy M0, optimized M0, V2 + C\*, V3 + C\* | ✔ |
| Optimized M0: full-bundle total time ≤ 0.70 × legacy M0, identical outputs | ≤ 0.70 | **0.133** (prereg run) / **0.121** (re-run); 628/628 output-identical | ✔ `OPTIMIZED_M0_PREFERRED` |
| V3 < V2 first-plan expansions | V3 < 750 | 668 (seeds 2/3: 671 / 670) | ✔ |
| V3 < data-matched control | V3 < control | 668 vs 737 / 742 / 740 | ✔ (see the caveat below) |
| First-plan delta vs optimized M0, cluster-bootstrap CI upper < 0 | < 0 | [−2.879, −0.573] | ✔ |
| Time-to-first-plan p50 ≤ 0.90 × optimized M0 | ≤ 0.90 | 1.295 (prereg run) / 1.271 (re-run) | ✘ |
| Full-bundle total time ≤ 1.05 × optimized M0 | ≤ 1.05 | 1.273 (prereg run) / 1.054 (re-run) | ✘ |

## Why Model 2 brings no product gain after optimization

- The optimized engine cut the per-expansion cost about 6×: operator reuse hits 89.5%, and replays drop from
  634 to 303.
- The policy's fixed per-expansion feature cost (exact goal-operand tests, pure Python) is therefore now
  relatively large.
- Saving 21% of first-plan expansions (850 → 668) shortens the slow tail: first-plan p95 is 0.89–0.71×. But it
  makes the typical problem (≈ 2–3 expansions) slower: p50 is 1.27×.
- **The deterministic engine change is worth ~8× wall time; the learned policy is worth ±10% around it.**

## What did improve, and is real

1. The controller C\* (guidance until the first plan, M0 continuation on stall, no restart) removed the V2
   fallback waste.
   - Full multi-plan expansions are now 2236 vs 2235 on dev2, 2166 = 2166 on the old test, and 2708 vs 2702
     on test2. With V2 F0 they were 2592 / 2511.
   - It stayed complete with no restart on dev2, test2 and the old test. This includes the multi-goal F3
     problem that the raw V2 lost in the previous run.
2. Error-driven V3 gained over V2 (668 vs 750) and over a family-matched control (≈ 740), stably across
   3 seeds. Isolated top-1 on test2: V3 80.5% vs generator order 69.1% (V2 75.8%, control 76.0%).
3. A hand-written deterministic ranker (G) also helps (828), but much less than V3. Learning adds value over
   simple rules in search counts.

## Caveats

- **V3 vs control:** most of the gap comes from one family (F14 hex prism: −102 vs −33). On F10 the control
  is ahead (−17 vs −13). Only 3 test families, all agent-built (`INTERNAL_PROSPECTIVE`). 41 of the control's
  117 states also appear in the corrections. Corrections relabel longer continuations; control states keep
  their original labels.
- **Timing deviation:** the latency gate was first measured with a wasteful bug — features were computed
  after guidance had switched off. It was fixed and re-measured after test2 had been opened, so test2 is now
  an exposed set for latency. Both runs are reported, and both fail the first-plan p50 gate.
- **V3-ctg** reached 616 and solved 1 more problem (113 vs 112). It was preregistered as secondary, so it is
  not adopted; that result is exploratory.
