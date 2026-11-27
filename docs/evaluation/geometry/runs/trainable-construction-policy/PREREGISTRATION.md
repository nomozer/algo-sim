# PREREGISTRATION — Trainable Construction Policy (Model 2 V1/V2)

Written 2026-11-26 **after** the problem splits were frozen and **before** any model was trained
or any policy-guided search was run on `dev` or `test`.

## Frozen data

| split | families | problems | structural fingerprints | sha256 (`problems/<split>.json`) |
|---|---|---:|---:|---|
| train | F1 cuboid, F2 square prism, F4 square pyramid ⊥edge, F5 rect pyramid ⊥edge | 160 | 115 | `ad72b049b950bc65342c10c0c91a71aa63031a2b06bd343f7f872afc2d27d0a6` |
| dev | F6 right-triangle pyramid ⊥edge, F8 regular square pyramid | 80 | 44 | `abea3e4b0edb2acfd2c92b3c59d425b12b4a968707894dfebae55239bf29cbe9` |
| test (frozen prospective) | F3 regular tri prism, F7 equilateral pyramid ⊥edge, F9 regular tri pyramid | 120 | 88 | `8ebfd428c1ea2e2a32d4a876c1ace6600e747bd9ec8bd6f76191f371a3f85253` |

Generator: `construction_policy_pipeline.py generate --seed 20261126 --per-family 40`. Split is by
structural family; ≤2 label/dimension variants per structural fingerprint. `test` is never used for
training, model selection, beta selection or corrections. Class: `INTERNAL_PROSPECTIVE` (agent-built).

## Model

- Ranker over the planner's own candidate actions; features `construction-policy-features/1`
  (69 label-invariant features; no names, coordinates, answers, case ids; operator contract `dd2bb4efebf760a4`).
- Architectures compared: linear (hidden=0, 70 params) and 1-hidden-layer tanh MLP (hidden=16, 1137 params).
- Loss: listwise softmax cross-entropy, target uniform over `PREFERRED_VERIFIED` siblings.
- Optimizer Adam(0.9, 0.999, 1e-8), lr ∈ {0.01, 0.003}, L2 1e-4, 30 epochs, seed 1, pure-Python stdlib.
- Selection: minimum dev listwise loss (V1). V2 reuses V1's selected hyperparameters; no re-tuning.
- Labels: verified bounded search (`max_expanded_states=120`, `max_plans=6`, no wall clock); a child is
  `PREFERRED_VERIFIED` iff it is an ancestor of a kernel-verified (L0–L4) solution state. Bounded, not optimal.

## Search integration

`prio(child) = cost + h(child) + beta * Σ −log softmax(policy scores)` along the path. beta ∈ {0.5, 1, 2},
chosen on `dev` by total first-plan expansions (ties → smaller beta). Planner, operators, verifier unchanged.

## Primary metrics (test, paired per problem vs M0)

1. First-plan expansions (`max_plans=1`, 120-expansion cap) — wins / ties / losses, mean delta, bootstrap 95% CI over problems.
2. Tight-budget goal completion at expansion caps {2, 3, 4, 6, 8, 12}.
3. Full default-budget completion, plan count, latency.
4. Safety: answer mismatch vs M0 = 0, L0–L4 on every served plan, baseline-solved-but-arm-failed = 0.

## Promotion criteria (both required for `ADOPT_AS_OPT_IN`)

- Safety items in (4) all hold on test **and** exposed `/1` 40/40, `/2` 60/60, prospective_s2 48/48 unchanged.
- Strict improvement over M0 on test: mean first-plan expansion delta < 0 with bootstrap 95% CI upper bound < 0,
  **or** strictly more tight-budget solves at ≥ 3 of the 6 caps with no cap worse.

## Amendment A (written after V1 dev failure analysis, before any V2 training or any test-split run)

- V1 selected: linear, lr 0.003; beta = 0.5 (dev first-plan expansions 196 vs 0.5→196, 1.0→204, 2.0→204).
- Verified cause of V1 dev regressions: in the 10 dev problems where V1 needed more expansions than M0,
  19 of 24 V1 top-1 decisions were labelled `PREFERRED_VERIFIED` but had a longer bounded-search
  cost-to-go than the best sibling (label granularity, not an invalid action).
- Correction dataset `corrections_v1`: V1 top-1 is invalid, unhelpful, or a longer verified continuation;
  longer continuations are relabelled `VALID_LOWER_VALUE` (`LONGER_VERIFIED_CONTINUATION`), the shortest
  verified continuation stays preferred. Labels from the union of M0 + V1 search trees on dev.
- **Primary V2** = `train_v1 ∪ corrections_v1`, V1 hyperparameters and V1 objective unchanged, beta 0.5.
- Ablations (reported, not adoption candidates): `V2-ctg` (same data, target ∝ exp(−1·Δcost_to_go));
  `V2-datactl` (`train_v1 ∪ dev_v1`, all dev states, no error selection) to separate error-driven
  selection from simply adding dev data.
- Dev is in-sample for every V2 variant; test remains untouched until all V2 artifacts are frozen.

V2 is preferred over V1 only if it meets the criteria and is not worse than V1 on test primary metric (1).
Otherwise the deterministic planner (M0) stays the default. Default product flags are not changed by this run.
