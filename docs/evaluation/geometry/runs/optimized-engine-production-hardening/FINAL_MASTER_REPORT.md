# FINAL_MASTER_REPORT — AXO Session 2: optimized engine adoption, production hardening, dynamic construction integration

- **Run:** `optimized-engine-production-hardening`.
- **Branch:** `feat/dynamic-construction-planner-model2`.
- **Started from:** `b20465195`, clean. Merge-base with `main` is `08b40cc3c`; `main` was unchanged during the run.
- **Commits:**
  - `5b8a43564`: hardening + engine default + `/api/analyze` hook; this is the prospective candidate.
  - `176c70cda`: learner names from geometry + E2E harness; this is the final code candidate and the T3 subject.
  - Evidence/docs commits follow, docs only.
- **Policy:**
  - `ALLOW_LIVE_AI=0`, 0 external AI calls.
  - Not done: merge, push, PR, re-freeze, `CACHE_VERSION` bump, edits to `registry.py`/`EVALUATION_CANDIDATE.json`/`cache_identity.lock.json`, edits to Session 1's worktree.
- **Owner decisions** were taken in this session's question dialog and are transcribed in `SHARED_CONTRACT_APPROVAL_RECEIPT.json`. That file is not an `APPROVED_BY_USER` marker.
- **Evidence class:** `INTERNAL_PROSPECTIVE`; `EXTERNAL_INDEPENDENCE = NOT_MEASURED`.

## 1. Baseline (`SESSION2_PRODUCTION_READINESS_BASELINE`, merged here)

- **Git:** HEAD `b20465195`, clean. `main` = `08b40cc3c`. Session 1 branch `feat/model1-text-capability-performance` was last moved on 2026-11-22; it edits `hybrid_offline.py` but not `adapter4_route.py`/`main.py`.
- **Processes:** none of this session's. A vite on :3000 belongs to the `axo-landing-page-design` worktree and was left alone.
- **Model 2 artifacts:** 13/13 file SHA-256 equal `MODEL2_VERSION_REGISTRY.json` (V1, V2, V3 seeds, controls, G).
- **Problem splits:** 5/5 equal `MANIFEST.json`. The manifest hashes the LF blob, while files on disk are CRLF, so raw hashes differ — **corrected** note.
- **Corrections to the previous report:**
  1. **"628/628 output-identical" covered train+dev+test+exposed (508) + test2 (120). It did NOT include dev2.** dev2 is now measured: 120/120 identical (`receipts/equivalence_dev2_pre_fix.json`).
  2. **"11 freeze guards"** — at the committed base `b20465195` there are **12** (the same 12 freeze/measured-system tests fail on a clean detached checkout of the base).

## 2. Product bug found and fixed: app startup disabled live AI

`construction/bridge.py`, `state.py` and `integration.py` ran `os.environ.setdefault("ALLOW_LIVE_AI","0")` and `setdefault("GEMINI_API_KEY","")` at import time.

- `main.py` mounts the construction router at startup.
- So any deployment that did not set `ALLOW_LIVE_AI` explicitly (unset means live is allowed) turned `/api/analyze` into `503 LIVE_AI_DISABLED`.
- pytest's autouse fixture deletes the variable per test, which hid it.
- **Fixed:** the writes are removed. `test_construction_import_side_effects.py` checks it in a child process: red before, green after.
- This is branch-only; `main` never had the construction package.

## 3. Resource guard

| item | result | evidence |
|---|---|---|
| R0 defect reproduced (process-global `tracemalloc`) | blind memory guard in **1 / 3 / 15** of 120 searches at N=2/4/8. Under load, 3 problems served sequentially time out (N=4, 8). Stops tracing started by others. | `receipts/concurrency_test2.json`, existing test |
| R1 gap fixed | R1 checked only *new child* objects. Client facts build the initial state, and the input lengths live in the **Gram metric**, which was never checked. An oversized `SA = 10^1300 a` ran two operators before the 8636-bit child was caught. R1 now bounds initial objects + metric before the first operator. | `test_structural_guard_checks_the_initial_state_before_any_operator`, `test_structural_guard_refuses_an_oversized_exact_input` |
| what R1 bounds | input objects + numeric bits; per-state objects ≤ 256; new-object bits ≤ 4096; generated states ≤ `max_candidate_operators` 600 (frontier, visited, path costs and the O2 cache are all ≤ one entry per generated state); proof nodes ≤ 96; depth; expansions; wall clock | `planner.py` |
| what R1 does NOT bound | bytes. It is a structural bound, **not a hard byte limit**. Intermediate arithmetic inside one operator is bounded only through its bounded inputs. Serialization and concurrent requests are not bounded (see admission issue). | — |
| derived vs input bits | derived bits exceed input bits in 113/748 problems, but max seen is 16 bits with input max 8 | `receipts/o1_census.json` |
| per-search peak Python allocation (test2, full bundle) | R0 7.88 MB, R1 7.80, R1+O2 7.82, R1+O1+O2 7.73 (max); p95 4.1–4.4 MB. The O2 cache adds nothing measurable (25–29 entries on the worst problem). | `receipts/memory_per_search_test2.json` |
| process peak working set | R0 67–70 MB, R1+O2 80–97 MB in the concurrency cells. The difference is **unattributed** (`ISSUE-EVAL-CONSTRUCTION-R1-RSS-DELTA-UNATTRIBUTED`). | `receipts/concurrency_test2.json` |
| concurrency (R1+O2) | statuses identical to sequential at N=1/2/4/8 (0 lost); throughput flat at about 20 req/s (GIL); p95 355 → 1828 ms | same |
| deadline | **cooperative**: overshoot max 28.6 ms; post-search route work p95 26.9 ms outside the clock; fallback shares the clock (existing test). Not a hard timeout. | `receipts/deadline_test2.json` |
| deployment | single uvicorn process, no `--workers`, no container limits; sync routes use AnyIO's 40-token pool | `backend/Dockerfile`, compose |

**Measurement error found and corrected.** The first concurrency run traced R1 cells globally to measure aggregate memory. That brought back the 4–6× tracing cost: R1 N=1 took 29.6 s against 4.6 s untraced, which polluted latency, timeouts and admission cells. That receipt is kept as `receipts/concurrency_test2_INVALID_r1_cells_traced.json`. The re-run measures latency untraced and memory in separate instrumented cells. The admission-gate cells of the invalid run are not used.

**`RESOURCE_GUARD_ADOPTION = ADOPTED_BY_OWNER_DECISION` within the Session 2 construction runtime.**
- Semantic change: the 128 MiB allocation peak is replaced by structural bounds; telemetry `peak_memory_kib` becomes `null` and `structural_counters` are added.
- `AGGREGATE_MEMORY_PROTECTION = NOT_ESTABLISHED`: no admission control, no container limit. See `ISSUE-OPS-CONSTRUCTION-ROUTES-NO-ADMISSION-CONTROL`.

## 4. Optimized M0 correctness

**O2 operator reuse:**
- Key = operator id + exact inputs + params. One dict per search; the metric is fixed per search.
- New tests:
  - cached results are never mutated during a search, and stay equal to a fresh execution, for all 4 goal kinds;
  - no float in any key (`Fraction(1,2) == 0.5` hashes equal);
  - 4 frames with different Gram metrics searched concurrently ×3 each equal their legacy answers.
- Fault injection: a cross-search shared cache and a mutated hit both turn the tests red.
- Final L0–L4 never uses the cache. **`OPERATOR_REUSE_CORRECTNESS = PASS`.**

**O1 duplicate-plan replay skip** (`receipts/o1_census.json`, 748 problems, legacy trajectory):
- 4082 goal-state replays in full search; 779 of them fail (664 `DUPLICATE_GEOMETRIC_CONSTRUCTION`). So the footprint does **not** determine the replay outcome.
- 2377 duplicates passed replay: legacy discards them, and so does O1.
- **4 duplicates failed replay**, all in `dev2_F12_cube_026`: legacy expands those states; O1 drops them. **This is a natural divergence point.**
- Outputs were still identical (dev2 120/120).
- Fault-injected counterexample: `test_duplicate_plan_skip_diverges_from_legacy_when_a_duplicate_replay_fails`.
- **`DUPLICATE_PLAN_VERIFICATION_SAFETY = NOT_EQUIVALENT_BY_CONSTRUCTION`.** O1 never serves an unverified plan, but it can drop alternatives that legacy would find. O1 stays opt-in (`optimized-o1`).

**Ablation** (`receipts/ablation_test2.json`; test2, 5 interleaved reps, warm-up excluded; all arms output-identical to R0 120/120):

| arm | fixed full total | product full total (p95) | product first total | full vs R0 |
|---|---:|---:|---:|---:|
| R0 | 49.8 s | 40.4 s (2012 ms) | 12.3 s | 1.00 |
| R1 | 10.0 s | 9.0 s (565 ms) | 2.9 s | 0.22 |
| R1+O2 (**adopted**) | 6.6 s | 6.7 s (382 ms) | 2.0 s | **0.165** |
| R1+O1 | 8.7 s | 8.5 s (515 ms) | 2.8 s | 0.21 |
| R1+O1+O2 | 5.3 s | 4.6 s (256 ms) | 2.0 s | 0.113 |

- The registered gate (full-bundle total ≤ 0.70 × legacy) passes at **0.165**.
- Most of the gain is R1 alone, i.e. not tracing.
- O1 adds about 30% on full bundles only.

## 5. Adoption (owner decision 1) and rollback

`policy.DEFAULT_SEARCH_ENGINE = "optimized"` = R1 + O2. It is applied to every construction route through `plan_for_advisor_mode`. The `SearchBudget` library defaults are unchanged.

| `AXO_CONSTRUCTION_SEARCH_ENGINE` | engine | use |
|---|---|---|
| unset / `optimized` / unknown value | R1+O2 | product default |
| `optimized-o1` | R1+O1+O2 | opt-in, not trajectory-equivalent |
| `legacy-r1` | R1 only | concurrency-safe rollback |
| `legacy` | R0 | single-request debugging only (blind under concurrency) |

- Engine flags are reset before they are applied, so no flag leaks from a caller's budget.
- Each engine is tested for output equality (`test_product_env_engine_and_controller`).
- Disabling dynamic construction entirely: `AXO_DYNAMIC_CONSTRUCTION_MODE=off`, the default.
- **`ROLLBACK_VERIFIED = PASS`** for the engine switches (tested). A deployment rollback was not exercised; there is no deployment.

## 6. Model 2 V3 preservation (`MODEL2_V3_PRESERVATION_REPORT`, merged here)

- Artifacts: 13/13 hashes verified, none overwritten. V3 = `axo-construction-policy@v3_s1`, file `e3a7f42a…`.
- Runtime on the new default engine: 5/5 E2E attempts loaded V3, guided to the first plan, then `SWITCH_TO_M0_AFTER_FIRST_PLAN`.
- The pipeline (`construction_policy_pipeline.py`: collect → corrections → dataset → train → evaluate → report) is untouched.
- `accept3` is not a Model 2 split: never used for training or selection.
- No V4, no training in a request, no collection on user data.
- **`MODEL2_ADOPTION_DECISION = MODEL2_NO_INCREMENTAL_PRODUCT_GAIN`** (unchanged, no new registered measurement); `V3_EXPERIMENTAL_CANDIDATE`; `AXO_MODEL2_ADVISOR_MODE=off`.

## 7. Registry deferred operators (owner decision 3)

| operator | implementation | decision |
|---|---|---|
| `op.line_parallel_through_point` | `K.line_through_point_parallel_to` + parallel predicate | verified Kernel wrapper |
| `op.plane_through_point_parallel_plane` | `K.plane_through_point_parallel_to` + `parallel_planes` | verified Kernel wrapper |
| `op.plane_through_line_parallel_line` | composes `E.Plane3` from exact primitives + predicate post-check | verified composition |
| `op.plane_through_point_perp_line` | `K.plane_through_point_perpendicular_to` (same primitive `step_editor.py` and the engine's IR use) | verified Kernel wrapper |
| `op.common_perpendicular_skew_lines` | `K.common_perpendicular_feet` (Registry has `ask_distance_lines`, which measures but does not construct) | verified Kernel wrapper |

- Registry /33 (64 functions) has no constructive equivalent for any of the five.
- There is one mathematical authority: the Exact Kernel.
- **`REGISTRY_DEFERRED_OPERATOR_STATUS = RESOLVED_AS_VERIFIED_KERNEL_WRAPPERS`.** `registry.py` is untouched. A Registry /34 addition stays optional after integration.

## 8. `/api/analyze` integration (owner decision 2) and cache identity

The superseded Proposal A re-ran the whole legacy pipeline inside `build_adapter4_response`. The applied patch (`ANALYZE_INTEGRATION_SHARED_PATCH.diff`) works as follows:

- **`adapter4_route.run_typed_fact_next_v2_route`:** when the result is SERVED, it calls `integration.verified_construction_for_served_result`.
  - Runs only if `AXO_DYNAMIC_CONSTRUCTION_MODE=experimental`; the default `off` makes it a no-op.
  - Plans on the **same verified TypedFactNext payload**; no second extraction, no provider call.
  - Attaches `envelope.alternative_plans` + `envelope.dynamic_construction` only if:
    - the search is `GOAL_VERIFIED`;
    - every plan's answers equal Hybrid's (`answers_agree`);
    - final L0–L4 with Scene3D passes;
    - the multi-plan bundle is valid.
  - Any fault means SKIPPED, and Hybrid is served unchanged.
- **Hybrid stays the only answer authority.** `route_d` is byte-identical with the flag on (tested).
- The same agreement rule is now enforced in the experimental adapter and in the `analyze-text` pairing. Both previously mixed answers without checking.
- **`main.ROUTE_D_CACHE_POLICY`** gains `integration.dynamic_cache_policy_suffix()`:
  - `""` when off, so the policy stays `"158:route-d"`;
  - `":dyn:<hash(adapter, planner, engine, operator contract)>"` when experimental.
  - Rows with and without plans never answer each other (tested).
- **`CACHE_VERSION` stays 158.** `cache_identity.lock.json` is unchanged: the fingerprint holds version strings, and the off path is byte-identical. `test_cache_identity.py` passes.
- The frontend already renders `envelope.alternative_plans` from any envelope (`SimulationWorkspace.tsx:3944`); no frontend change.

Status:
- **`MAIN_ANALYZE_INTEGRATION = INTEGRATED_FLAG_OFF`.**
- Turning the flag on for production is a separate, open decision, blocked by `ISSUE-OPS-CONSTRUCTION-ROUTES-NO-ADMISSION-CONTROL`.
- **`CACHE_IDENTITY_STATUS = ISOLATED_BY_POLICY_SUFFIX_NO_BUMP`.**

## 9. Learner-visible machine ids (product defect found by the E2E screenshot)

- **Symptom:** step titles showed `dt_target_2`, `P2_perp`, `mat_SBC`, `H_A`, `Kết quả distance_point_plane`.
- **Cause:** `graph._friendly_obj_name` named objects from id prefixes, and Scene3D copied ids into labels.
- **Fix (`176c70cda`):** `graph.learner_display_names` is the single authority. It names from exact incidence on the graph's own points (`BD`, `(SBC)`, `H`, fallbacks `d`, `(P)`). Presentation text and Scene3D display fields use it; machine ids stay in `id`/`reference`/edges.
- **Tests:**
  - `test_scene3d_learner_labels.py`: red before, covering 4 goal kinds × all plans × Scene3D + presentation graph, unique names, bundle valid;
  - an E2E leak assertion over every plan and step.

## 10. E2E reliability (`E2E_RELIABILITY_AND_FAILURE_ANALYSIS.md`)

- **19/20 preregistered attempts passed.**
  - Batch 1 (`5b8a43564`): 9/10. The V3 attempt 4 failure was a harness read-before-render; the screenshot shows the reset done.
  - Batch 2 (`176c70cda`): **10/10**, with the leak assertion.
- Each attempt has receipts; boot time was 2.4–2.7 s in all of them.
- The previous run's two early exits remain **UNDIAGNOSED**. Three harness defects that could cause them were fixed.

## 11. Prospective acceptance (`INDEPENDENT_GEOMETRY_ACCEPTANCE.json`, preregistered before generation)

- **Set:** `accept3`, seed 20261128, 120 problems over the 15 known families (multi-goal 0.25), generated after commit `5b8a43564`. It is agent-built, so `EXTERNAL_INDEPENDENCE = NOT_MEASURED`.
- **Tier A** (verified input):
  - 114 served, 1 resource limit, 5 no plan;
  - all served plans pass L0–L4;
  - R0 identity 120/120; 0 R0-served lost.
- **Negatives** (mechanical): contradiction 120/120 `CONTRADICTORY_CONSTRAINTS`, missing length 120/120 `MISSING_PRECONDITION`, zero length 120/120 `CONTRADICTORY_CONSTRAINTS`. **0 served.**
- **Tier C-offline** (text → local parser → Adapter /4 + hook):
  - 41 eligible, 37 parsed (4 unsupported parser cases, which are not planner errors);
  - 37 served by Hybrid, 34 attached, 0 attachment mismatches.
  - 3 text disagreements, all value-equal (`90°` ≡ `cos²=0`, `45°` ≡ `cos²=1/2`, checked by hand) and correctly not attached.
  - **The receipt's `WRONG_SERVED = 3` is corrected to 0** in the correction layer.
- **Deviations:**
  1. The script's `WRONG_SERVED` definition was fixed after opening (measurement code only).
  2. Product code changed after opening (`176c70cda`, display names only). accept3 is therefore **exposed regression** for `176c70cda`, where it gave identical Tier A (120/120) and the same summary (`receipts/prospective_accept3_regression_176c70cda.json`).
- `MATHEMATICAL_CORRECTNESS` is reported only on these finite sets. Correctness on all problems is not claimed.

## 12. Performance by scope (Windows laptop, offline; no SLA is defined in the repository)

| scope | measured | gate |
|---|---|---|
| A. planner first plan (test2, product clock) | R0 12.3 s → R1+O2 2.0 s total; p95 343 → 37 ms | — |
| B. planner full bundle | R0 40.4 s → 6.7 s total (0.165×); p95 2012 → 382 ms | ≤ 0.70×: **PASS** |
| C. `POST /api/simulation/construction/analyze-text` (in-process ASGI, 37 accept3 texts × 5) | p50 86, p95 262, max 429 ms; 185/185 HTTP 200 | none defined |
| D. `/api/analyze` adapter path, provider excluded | off p50 23 / p95 29 ms; experimental p50 75 / p95 235 ms (hook +51 ms p50) | none defined |
| E. browser time-to-usable Scene3D | **NOT_MEASURED** | — |

The ~6× gain is a planner measurement. It is not a claim that AXO as a whole is faster, and Windows numbers are not a Linux SLA.

## 13. Full T3 and freeze

**Setup:** `node scripts/full-gate.mjs` in a clean **detached checkout of `176c70cda`** (outside the repo tree, removed afterwards; `node_modules` junction). The log is `receipts/full_t3_176c70cda.log`, with the local username redacted.

| gate | result |
|---|---|
| pytest (full backend) | ✘ **15 305 passed, 12 failed**, 8 skipped, 12 xfailed. The 12 are exactly the 12 freeze/measured-system guards that fail on a clean checkout of the base `b20465195` (§1); 0 new. `cat16` passes on the committed tree. |
| vitest (full frontend) | ✔ 190 files, 2 306 passed |
| typecheck + production build | ✔ |
| thesis demo set | ✔ |
| demo crash surface | ✔ |
| verdict | `FULL_PRODUCT_GATE_FAIL` ⇒ **`FULL_PRODUCT_GATE = BLOCKED_BY_EXPECTED_FREEZE_DRIFT`** |

Outside T3:
- `freeze_evaluation_candidate.py --verify-historical` **PASS**.
- `node --test "scripts/*.node-test.mjs"`: 153/156 pass, 1 fail, 2 not run.
  - The failure is `attachment-resize.node-test.mjs`: `ERR_CONNECTION_REFUSED localhost:3001/app`.
  - It needs a live dev server (`AXO_TEST_URL`). It is pre-existing on `main` (`9220fc635`) and not in the Session 2 delta, so it is an ENVIRONMENT failure.

No re-freeze (owner decision 4): `EVALUATION_CANDIDATE.json` is unchanged. The integrated freeze belongs to the post-integration wave, after Session 1 and Session 2 land in the same measured tree. Docs commits after `176c70cda` touch no measured path.

## 14. Decision matrix

```text
SESSION2_BASELINE_INTEGRITY          = PASS (b20465195 clean; 13/13 model, 5/5 split hashes; 2 corrections to the previous report, §1)
HISTORICAL_CONSTRUCTION_INTEGRITY    = PASS (exposed suites/splits unchanged; R0 identity 120/120 test2, 120/120 dev2, 120/120 accept3)

LEGACY_RESOURCE_GUARD_DEFECT_VERIFIED = PASS (blind 1/3/15 searches at N=2/4/8; 3 lost under load)
STRUCTURAL_GUARD_SAFETY              = PASS_STRUCTURAL_BOUND (initial state + Gram metric now bounded; NOT a hard byte limit)
STRUCTURAL_GUARD_CONCURRENCY         = PASS (statuses identical to sequential at N=1..8; no global state)
AGGREGATE_MEMORY_PROTECTION          = NOT_ESTABLISHED (no admission control, no container limit; ISSUE-OPS-CONSTRUCTION-ROUTES-NO-ADMISSION-CONTROL)
REQUEST_DEADLINE_COMPLIANCE          = PASS_COOPERATIVE (overshoot max 28.6 ms; shared, never reset; not a hard timeout)
RESOURCE_GUARD_ADOPTION              = ADOPTED_BY_OWNER_DECISION (Session 2 construction runtime only)

OPERATOR_REUSE_CORRECTNESS           = PASS (mutation / float-key / metric-isolation tests + fault injection)
DUPLICATE_PLAN_VERIFICATION_SAFETY   = NOT_EQUIVALENT_BY_CONSTRUCTION (natural divergence point dev2_F12_cube_026; O1 kept opt-in)
OPTIMIZED_ENGINE_EQUIVALENCE         = PASS for R1+O2 (identical to R0: ablation 120/120, dev2 120/120, accept3 120/120)
OPTIMIZED_ENGINE_PERFORMANCE         = PASS (full-bundle total 0.165× legacy ≤ 0.70)
OPTIMIZED_ENGINE_DEFAULT_STATUS      = DEFAULT_IN_SESSION2_CONSTRUCTION_RUNTIME (R1+O2; owner decision)

MODEL2_V3_ARTIFACT_INTEGRITY         = PASS (13/13 SHA-256)
MODEL2_V3_RUNTIME_COMPATIBILITY      = PASS (5/5 E2E attempts loaded V3 on the new engine)
MODEL2_CONTINUAL_LEARNING_PRESERVED  = PASS (pipeline + artifacts untouched; no V4; no request-time training)
MODEL2_ADOPTION_DECISION             = MODEL2_NO_INCREMENTAL_PRODUCT_GAIN; V3_EXPERIMENTAL_CANDIDATE; advisor off

REGISTRY_DEFERRED_OPERATOR_STATUS    = RESOLVED_AS_VERIFIED_KERNEL_WRAPPERS (owner decision; registry.py untouched)
SHARED_CONTRACT_APPROVAL_STATUS      = OWNER_DECIDED_IN_SESSION (SHARED_CONTRACT_APPROVAL_RECEIPT.json; scopes listed there)
MAIN_ANALYZE_INTEGRATION             = INTEGRATED_FLAG_OFF (enabling in production: separate decision, blocked by admission issue)

DYNAMIC_CONSTRUCTION_CORRECTNESS     = PASS_ON_MEASURED_SETS (all served plans L0–L4; 360/360 negatives refused)
SCENE3D_DYNAMIC_STEPS                = PASS (machine-id leak found and fixed; unit + E2E guards)
MULTIPLAN_INTERACTION                = PASS (plan switching, keyboard, step reset in 10/10 batch-2 attempts)
REAL_USER_FLOW_ACCEPTANCE            = PASS_TIER_B (opt-in construction routes + real backend + Chromium); Tier C live NOT_MEASURED
E2E_RELIABILITY                      = 19/20 (1 harness race, fixed; previous early exits UNDIAGNOSED)

EXTERNAL_INDEPENDENCE                = NOT_MEASURED
NEW_PROSPECTIVE_ACCEPTANCE           = PASS_INTERNAL_PROSPECTIVE (accept3 on 5b8a43564; exposed regression for 176c70cda)
MATHEMATICAL_CORRECTNESS             = PASS_ON_MEASURED_SETS (cross-solver: 0 value disagreements; shared Kernel limits independence)
WRONG_SERVED_GATE                    = PASS (0; receipt field corrected from 3 text disagreements that were never served)

PLANNER_LATENCY_GATE                 = PASS (0.165×)
API_LATENCY_GATE                     = MEASURED_NO_SLA_DEFINED (C p95 262 ms; D experimental p95 235 ms, provider excluded)
BROWSER_END_TO_END_LATENCY_GATE      = NOT_MEASURED

CACHE_IDENTITY_STATUS                = ISOLATED_BY_POLICY_SUFFIX_NO_BUMP (CACHE_VERSION 158; lock unchanged; tested)
HISTORICAL_FREEZE_INTEGRITY          = PASS (--verify-historical)
CURRENT_FREEZE_STATUS                = EXPECTED_PRE_REFREEZE_DRIFT (no re-freeze: owner decision)
REGRESSION_GATE                      = PASS_NON_FREEZE_SUITES (15 305 pytest; vitest 2 306; build; demo; crash)
FULL_PRODUCT_GATE                    = BLOCKED_BY_EXPECTED_FREEZE_DRIFT (12 freeze guards, identical to the base)

ROLLBACK_VERIFIED                    = PASS (engine switches tested; dynamic flag default off)
READY_FOR_OWNER_REVIEW               = YES
READY_FOR_COORDINATED_INTEGRATION    = YES_WITH_BLOCKERS (admission control before enabling routes/flag in production; integrated re-freeze after Session 1)
```

**Rollback and deployment readiness** (`ROLLBACK_AND_DEPLOYMENT_READINESS`, merged here):
- **Engine rollback:** `AXO_CONSTRUCTION_SEARCH_ENGINE=legacy-r1`. Concurrency-safe and output-identical.
- **Dynamic construction off:** `AXO_DYNAMIC_CONSTRUCTION_MODE=off`, the default.
  - Cache rows written by an experimental process carry their own policy suffix, so turning it off needs no cache purge.
- **Code rollback:** `git revert` of `176c70cda` / `5b8a43564`. Never a history rewrite.
- **Before production:**
  1. Admission control and auth/flag gating for `/api/simulation/construction/*`.
  2. Measure on the Linux image.
  3. Provision Model 2 artifacts only if V3 is ever enabled. It is not needed while the advisor is off.

## 15. What was not done, and why

- **Live provider acceptance (Tier C with Gemini):** no budget/authorization; `ALLOW_LIVE_AI=0` throughout.
- **External/teacher problems:** none available; nothing invented.
- **Admission control:** proposed, not built. Capacity semantics (503 vs queue) is an owner decision.
- **Value-level answer agreement:** proposed (3/37 attachments lost to representation).
- **Browser time-to-usable:** not measured.
- **Linux timing:** not measured.
