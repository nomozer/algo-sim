# Model 2 controller — confirmatory preregistration (run `production-runtime-default-cutover`)

Written and committed **before** the fresh holdout `test4` exists. Nothing below is changed after any `test4` result is
seen; deviations, if any, are recorded as such in the evaluation report, never by editing this file.

## Why a new study
- Candidate 161 controller `G_adaptive_cstar` (v3_s1, `warmup_k=0`, first-plan-only, stall 24, full M0 restart) is
  **exploratory**: the Phase 6 preregistration allowed `k ∈ {2,4,8}` only and the `k=0` choice was committed after test3
  was exposed (`semantic-grounding-adaptive-construction/results/model2_controller_diagnostics.json`,
  `K0_IS_ALWAYS_GUIDED_NO_M0_WARMUP`). test3 is never used again as a holdout.
- On the real `/api/analyze` hook shape (`SearchBudget(max_plans=3)`) C161 was slower than M0 on the oracle-fed product set
  (p50 ×1.354, p95 ×1.102, same plans, 0 mismatch) and on test3 multi-plan (median rep p95 292 → 439 ms). Mechanism: policy
  feature/scoring on easy searches (k=0 scores expansion 1) and on budget-bound guided phases, plus 3 full M0 re-runs.

## Locked candidate set (weights fixed: owner-selected v3_s1; no new training, no V5)
All Model 2 arms: `AXO_MODEL2_ADVISOR_MODE=trained_policy`, artifact
`app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json`, SHA-256
`e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa`, `BETA=0.5`, `FIRST_PLAN_ONLY=1`,
`STALL_EXPANSIONS=24`, `RESTART=1`.

| arm | `WARMUP_EXPANSIONS` | `SHARE_OPERATOR_RESULTS` | meaning |
|---|---|---|---|
| `M0` | — (advisor `off`) | — | optimized deterministic planner (control, fallback) |
| `C161` | 0 | 0 | Candidate 161 controller (baseline to beat) |
| `V2_k2` | 2 | 1 | genuine M0 fast path for the first 2 expansions, memo-shared bounded restart |
| `V2_k4` | 4 | 1 | same, 4 |
| `V2_k8` | 8 | 1 | same, 8 |

The M0 re-run after an exhausted guided search is kept (bounded: the same per-phase budget, no unbounded budget); the
shared operator memo only removes recomputation (equivalence test `test_m0_rerun_with_shared_operator_memo_is_the_same_search_only_cheaper`).
Shared-search continuation without re-run is NOT a candidate: the guided frontier differs from M0's, so dropping the
re-run could lose M0-reachable plans.

## Budgets (identical for every arm)
Product request shape = the hook: `SearchBudget(max_plans=3)` defaults (depth 8, 250 expansions, 96 graph nodes, 600
candidate operators, 2000 ms wall clock per phase), `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized`. First-plan endpoint: the
same budget with `max_plans=1`. Entry point for every arm = `policy.plan_for_advisor_mode` (the product path) with the
arm's environment.

## Data
| set | use | status |
|---|---|---|
| D1 `dev2` (120 problems, F11/F12/F15) | selection | exposed (Phase 9 selection) |
| D2 oracle-fed product set (Phase 8 eligible served cases, `phase9_model2_research._load_product_set_frames`) | selection + product endpoint | exposed |
| **`test4`** (new) | confirmatory holdout | generated after this commit |
| IP-3 over real HTTP | product endpoint P2 | exposed text corpus, measured as a product workload, not as a holdout |

`test4` = families **F19** rhombus pyramid, apex over the second base vertex; **F20** right-trapezoid pyramid, apex over the
second base vertex (not a right-angle vertex); **F21** square pyramid, apex over the second base vertex — none of them in
train/dev/dev2/test/test2/test3/accept3/accept4. Generator `construction_policy_pipeline.py generate --splits test4
--seed 20261129 --per-family 40`, multi-goal rate 0.25, ≤ 2 variants per structural fingerprint. Pre-freeze feasibility
uses a different seed only (valid frames + M0 solvable), never the frozen instances. The `test4.json` SHA-256 is committed
before the first evaluation run. Agent-authored ⇒ `EXTERNAL_INDEPENDENCE=NOT_MEASURED`.

## Selection rule (on D1 + D2 only, before `test4` is opened)
An arm is eligible iff on D1 and on D2: 0 answer mismatches vs M0, 0 problems solved by M0 and lost, all plans L0–L4,
total verified plans ≥ M0's, and on D2 full-bundle p50 ratio ≤ 1.05 and p95 ratio ≤ 1.05 (per-problem median over reps).
Among eligible `V2_*` arms choose the lowest D1 full-bundle p95 ratio; within 0.02 prefer the larger k. The choice and its
numbers are committed (`MODEL2_CONTROLLER_BENCHMARK.json`) before `test4` is evaluated. No eligible arm ⇒ Model 2 default
is BLOCKED; `test4` is still run once for all five arms as research.

## Measurement procedure
In-process, one Python process, quiet machine (no other benchmark running); one discarded warm-up pass; 5 repetitions with
arm order and problem order shuffled per repetition (`random.Random(20261130 + rep)`); per-problem latency = median over
the 5 reps; quantiles = linear interpolation; 10 000-resample cluster bootstrap by structural fingerprint (seed 20261128)
for ratio CIs. Reported per arm: solved, verified plans, L0–L4, answers vs M0, p50/p95/max, expansions, policy calls,
policy ms, M0 re-runs, operator-memo hits, RSS.

## Endpoints
- **P1 (primary, product, non-inferiority):** D2 full-bundle p50 and p95 ratio selected/M0 ≤ 1.05.
- **R1 (primary, research):** `test4` full-bundle p95 ratio selected/M0; superiority iff ratio ≤ 0.90 and bootstrap CI upper
  < 1.0. Non-inferiority (also required for adoption): p50 ratio ≤ 1.05.
- **Secondary:** `test4` first-plan p95 ratio (historical target ≤ 0.85, not a sole criterion), C161 vs selected on every
  set, expansions, policy overhead, restart counts.
- **P2 (product HTTP):** IP-3 through real `/api/analyze` (candidate config, Windows) advisor `off` vs selected: every attached
  plan EQUIVALENT, policy calls executed > 0 on cache misses, server-reported `dynamic_construction.elapsed_ms` p50/p95 ratio
  ≤ 1.05.
- **L (Linux):** the selected configuration in the Linux container: artifact loaded on every attached plan, policy calls
  > 0, 0 answer mismatches vs the Windows run.

## Safety gates (any failure ⇒ stop, BLOCKED)
0 wrong-served, 0 answer mismatch vs M0, 0 invalid attached plans (L0–L4), 0 false equivalence (comparator), 0 lost
M0-solved problems, resource bounds respected (no budget overrun beyond the per-phase limits).

## Promotion rule (Decision C)
`AXO_MODEL2_ADVISOR_MODE=trained_policy` with the selected controller may be proposed as the WT3 source default only if all
safety gates, P1, P2, L and R1 (superiority + non-inferiority) pass; the owner checkpoint applies it. Otherwise M0 stays the
default and the report names the binding bottleneck. A first-plan win alone is never reported as a product win.
