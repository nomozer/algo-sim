# Prospective acceptance — preregistration (written before the set was generated)

- **Measurement class:** `INTERNAL_PROSPECTIVE`. `EXTERNAL_INDEPENDENCE = NOT_MEASURED`: no teacher, student or third-party
  problems were available. The problems are agent-generated, so they are not external evidence.
- **`HELD_OUT_CLAIM`:** new problem instances (fresh seed `20261128`, split `accept3`) of the 15 structural families the
  generator already knows. These are NOT unseen families: earlier splits used the same family builders.
  The deterministic engine (M0) learns nothing from data, so "prospective" here means only: the candidate code was
  committed before this split existed. Model 2 is off and is not evaluated.
- **`EVALUATOR_INDEPENDENCE`:** partial.
  - Positives are cross-checked against the Hybrid Registry/engine route, a separately implemented solver, on the same
    Vietnamese text via the local parser.
  - Both solvers share the Exact Kernel, so a Kernel bug common to both would not be caught.
  - No hand-written oracle values.
- **Provider calls:** 0. `ALLOW_LIVE_AI=0`.

## Locked before generation

- **Candidate:** the Session 2 commit that contains this file's parent product commit. Engine = product default
  `optimized` (R1 + O2), `SearchBudget` product defaults (max_plans 3, 2000 ms clock).
- **Dataset:** `construction_policy_pipeline.py generate --seed 20261128 --per-family 8 --splits accept3`
  - all 15 families;
  - multi-goal rate 0.25;
  - frozen under `%LOCALAPPDATA%/axo-slm/model2-policy/problems/accept3.json`, sha256 in `MANIFEST.json`.
- **Negatives (derived mechanically from each positive, expected refusal known by construction):**
  - `contradiction`: a second length premise for the first stated segment, with a different value;
  - `missing`: the first length premise removed;
  - `degenerate`: the first length premise set to `0a`.

## Tiers (never pooled)

- **A — verified input:** planner on the generator's structured input, product engine.
- **C-offline — text path:** problem text → local parser → `run_typed_fact_next_v2_route` → dynamic hook in
  `experimental`.
  - This is the integrated `/api/analyze` code path, with the local parser in place of Gemini.
  - A text the parser refuses is a Model 1 / parser outcome, not a planner error. It is reported separately.
- **B — construction endpoint + Scene3D:** the Chromium E2E. It is reported in `E2E_RELIABILITY_AND_FAILURE_ANALYSIS.md`.

## Acceptance criteria (all must hold)

1. `WRONG_SERVED = 0`:
   - A served plan's answer differs from Hybrid when both serve, or
   - anything is served on a negative.
2. Every served plan passes L0–L4 (Tier A and Tier C attachments).
3. R0 vs product engine: identical status, plans and lineage on 100% of Tier A positives (fixed expansion budget).
4. No problem that R0 serves is lost by the product engine (product clock).
5. Tier C: no attachment whose answers differ from the route's `route_d.answers`. This holds by construction; the
   measurement verifies it.

Reported, with no threshold: served rate per family and goal kind, refusal codes, and Tier C parse and attach rates.

If code changes after this set is opened, the set becomes exposed regression and is reported as a deviation.
