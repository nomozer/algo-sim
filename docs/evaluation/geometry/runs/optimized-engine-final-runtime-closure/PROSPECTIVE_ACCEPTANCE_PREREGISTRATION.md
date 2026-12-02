# Prospective acceptance — preregistration (written before `accept4` was generated)

- **Measurement class:** `INTERNAL_PROSPECTIVE`.
- **`EXTERNAL_INDEPENDENCE`:** `NOT_MEASURED`. There are no teacher, student or third-party problems. accept4 is
  agent-generated, so it is not external evidence.
- **Why a new set:** accept3 shaped this run's answer comparator. Its 7 `UNKNOWN` point–line goals led to the
  projection-foot identity rule, so accept3 is exposed regression for this candidate.
- **`HELD_OUT_CLAIM`:** fresh instances (seed `20261129`, split `accept4`) of the same 15 structural families. They are
  NOT unseen families, and renamed points do not count as new structure.
- **`EVALUATOR_INDEPENDENCE`:** partial.
  - Hybrid (Registry/engine) and the dynamic planner are separate implementations sharing the Exact Kernel.
  - The comparator's verdicts are cross-checked numerically (floats only as a cross-check, never as the proof).
- **Provider calls:** 0.

## Locked before generation

- **Candidate:** the commit that adds this file. It contains the admission controller, route gating, the exact
  comparator, transient-cache handling and the model-payload hook fix.
- **Engine:** product default `optimized` (R1 + O2).
- **Dataset:** `construction_policy_pipeline.py generate --seed 20261129 --per-family 8 --splits accept4`
  - 15 families, multi-goal 0.25;
  - frozen under `%LOCALAPPDATA%/axo-slm/model2-policy/problems/accept4.json`, sha256 in `MANIFEST.json`.
- **Scripts:** unchanged after the commit.
  - `construction_production_hardening.py prospective --split accept4` (Tier A, mechanical negatives, Tier C-offline
    text path through Adapter /4 + hook);
  - `comparator-acceptance --split accept4`.

## Acceptance criteria (all must hold)

1. `WRONG_SERVED = 0`: nothing served on a negative, and no attachment whose answers are not EQUIVALENT to Hybrid's.
2. `FALSE_EQUIVALENCE = 0`, on both:
   - the verdict vs numeric cross-check: no `EQUIVALENT` pair with numerically different values;
   - every value-changing probe (×2, dimension, cos² shift, supplementary angle).
3. Every served plan passes L0–L4. R0 identity holds on 100% of Tier A (fixed expansion budget), and no R0-served
   problem is lost.
4. Every Tier C attachment has `answer_agreement = EQUIVALENT`.

Reported, with no threshold:
- Tier C attachment rate and `UNKNOWN` reasons;
- comparator latency;
- Tier A served rate per family.

If code changes after accept4 is opened, accept4 becomes exposed regression and the change is a recorded deviation.
