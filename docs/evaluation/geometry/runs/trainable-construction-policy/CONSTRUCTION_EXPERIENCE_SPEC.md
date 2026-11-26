# Construction experience, labelling and correction spec

Code: `backend/app/simulation/construction/policy.py` (`ExperienceLog`, `candidate_features`) and
`backend/scripts/construction_policy_pipeline.py` (`label_problem`, `taxonomy_for`, `cmd_corrections`, `validate_groups`).

## 1. Collection (`construction-policy-experience/1`)

`DynamicConstructionPlanner.plan(..., experience=ExperienceLog())` records one entry per expanded state:

```json
{"state_sig": "<canonical_state_signature>", "depth": 2,
 "candidates": [{"action_id": "act_<sha12>", "operator_id": "op.project_point_to_plane", "goal_kind": "distance_point_plane",
                 "features": [69 floats], "outcome": "CHILD|DUPLICATE|INVALID|NOT_EVALUATED",
                 "child_sig": "<sig>", "code": "<VerificationError code when INVALID>"}]}
```

It also records every goal-complete state as a solution receipt:
`{state_sig, kernel_verified, failure_code, graph_sha256, answers, depth, aux_count}`.
Collection is bounded (`max_expansions`, default 2000 per search; 400 in the pipeline) and is set to
`truncated` when the limit is hit. It is attached only by the offline pipeline on synthetic or benchmark
problems. No product route passes an `ExperienceLog`, so user text is never collected. Records hold no raw
problem text or credentials.

## 2. Labels (verified bounded search)

For one problem, take the union of the search trees of all collected arms. A state is *useful* iff it is an
ancestor (via first-seen parent pointers) of a solution state with `kernel_verified = true` (full L0–L4
replay). For each candidate in an expanded state:

| label | meaning |
|---|---|
| `PREFERRED_VERIFIED` | the child is useful; `cost_to_go` = steps to the verified solution along the tree |
| `VALID_LOWER_VALUE` | kernel accepted the step, but no verified solution was reached from it within the bound (or, in corrections, a longer verified continuation than the best sibling) |
| `REJECTED_INVALID` | `execute_operator` raised (`DEGENERATE_*`, `UNVERIFIED_CONSTRUCTION`, `IMPOSSIBLE_PERPENDICULARITY`) |

Label search budget: `max_expanded_states=120`, `max_plans=6`, no wall clock (deterministic). `cost_to_go`
is a bounded-search distance, **not** a proven optimum. A state can have several preferred actions.

## 3. Taxonomy

- **A — invalid action**: `REJECTED_INVALID` ranked first by the policy.
- **B — valid but unhelpful**: `VALID_LOWER_VALUE` ranked first; **B-detour**: a preferred action with a
  longer `cost_to_go` than the best sibling ranked first.
- **C — successful**: the top-ranked action is the shortest verified continuation.
- **D — unattributable** (problem-level, excluded from training and from the model's error count):
  `D_MISSING_INPUT`, `D_SOURCE_OR_CONTRADICTION`, `D_REGISTRY_OR_KERNEL_UNSUPPORTED`, `D_DEGENERATE_INPUT`,
  `D_RUNTIME_TIMEOUT`, `D_BUDGET_EXHAUSTED_UNPROVEN` (no verified solution exists in the bounded tree, so
  nothing proves that any action was wrong).

## 4. Corrections (`provenance = verified_correction`)

`corrections --split dev --model v1`: for every dev state with ≥ 2 candidates and ≥ 1 verified continuation
where V1's top action is class A, B or B-detour, emit the state with the shortest verified continuations kept
as `PREFERRED_VERIFIED`. Longer verified continuations are relabelled `VALID_LOWER_VALUE`
(`relabel_reason = LONGER_VERIFIED_CONTINUATION`). The record carries `rejected_policy_action`,
`verified_alternatives` and a verifier receipt. If a problem shows a failure signal but has no verified
alternative, it is counted as `NO_VERIFIED_CORRECTION`. No other model is asked for labels, and the frozen
test split is never used.

## 5. Poisoning guard

`validate_groups` runs before every training run and drops groups whose provenance is not
`deterministic_verified_search` or `verified_correction`, whose labels are unknown, or whose features are
non-finite or have the wrong dimension (`test_dataset_poisoning_guard`). Artifacts and datasets also carry the
feature-schema and operator-contract hashes. The loader refuses mismatches.
