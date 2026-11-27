# FINAL_MASTER_REPORT — AXO Session 2: final runtime closure, admission control, exact answer agreement

- **Run:** `optimized-engine-final-runtime-closure`.
- **Branch:** `feat/dynamic-construction-planner-model2`.
- **Start:** `fe49da315`, clean. Merge-base with `main` is `08b40cc3c`; `main` was unchanged.
- **Product commits:**
  - `e2852fd04`: admission controller, route gating, exact comparator, transient cache, real-path hook fix.
  - `d6f473e31`: Scene3D line dependencies.
  - `e53cd6ebd`: dynamic cache namespace covers Scene3D; bridge `/2`. **This is the final product state.**
- **Harness-only commits:** `98072b993`, `089553a55`, `0c9cae89e`, `0a734c8e0`, `7f2291fc7`. **T3 subject:** `7f2291fc7`.
- **Policy:**
  - `ALLOW_LIVE_AI=0`, 0 provider calls.
  - Not done: merge, push, PR, re-freeze, `CACHE_VERSION` bump (158), edits to `registry.py`, the lock or `EVALUATION_CANDIDATE.json`.
  - Session 1's worktree was not touched, and the shared venv was not modified.
- **Owner decisions** were taken in this session's dialog and are transcribed in `SHARED_CONTRACT_APPROVAL_RECEIPT.json` (not an `APPROVED_BY_USER` marker):
  1. route flag, off by default;
  2. 503 on the routes / skip in the hook;
  3. two shared-file edits;
  4. isolated test venv after the shared one broke.

## 1. Baseline (`SESSION2_FINAL_RUNTIME_BASELINE`, merged here)

- **Git:** HEAD `fe49da315` clean.
- **Session 1** moved to `c05c1c886` (2026-11-27 10:46). It edits `hybrid_offline.py`, `adaptive_input_router.py`, the local parser/SLM modules and 4 frontend tests, with **0 code overlap** with Session 2.
- **Model 2 artifacts:** 13/13 SHA-256 equal `MODEL2_VERSION_REGISTRY.json`.
- **Splits:** 6/6 + new accept4 verified against `MANIFEST.json`, with an LF-normalised hash.
- **Defaults verified in code:**
  - `AXO_DYNAMIC_CONSTRUCTION_MODE=off`, `AXO_MODEL2_ADVISOR_MODE=off`;
  - product engine `optimized` (R1+O2, `policy.DEFAULT_SEARCH_ENGINE`), while `SearchBudget` library defaults stay R0;
  - `HYBRID_ROUTE_MODE=live`, `CACHE_VERSION=158`;
  - new: `AXO_CONSTRUCTION_ROUTES=off`, `AXO_CONSTRUCTION_MAX_ACTIVE_SEARCHES=2`.
- **Correction to the previous wave** (`optimized-engine-production-hardening`):
  - its `/api/analyze` hook checked `isinstance(raw, dict)`, but the product path passes a validated `TypedFactNextPayloadV2` **model**;
  - so with the flag on, the hook **never ran on the real `/api/analyze` path**, and "INTEGRATED_FLAG_OFF" held only for direct dict calls in tests;
  - fixed in `e2852fd04`: the bridge accepts the model, and a dump of the model is lossy and refused by `bridge_v2`. Proven through the real staging-replay `/api/analyze` in tests and in the browser.

## 2. Route exposure, authentication, gating (`CONSTRUCTION_ROUTE_SECURITY_AUDIT`, merged here)

**Audit findings:**
- The product UI never calls `/api/simulation/construction/*`; only the E2E harness does.
- The routes were public and unauthenticated, ignored the dynamic flag, and read an unbounded `raw_facts_payload`.
- A client could pick `advisor_mode=needle3`, which spawns the Needle 3 worker subprocess, or `local_llm`, which makes the backend call HTTP. This was possible on `/plan`, `/step/select` and the experimental adapter.

**Now:**
- **Gate:** `AXO_CONSTRUCTION_ROUTES` with three values:
  - `off`, the default and also any unknown value: 404 **before the body is read** (garbage JSON still gets 404);
  - `authenticated`: the existing `accounts.router.get_caller`; guests get 401, accounts are served;
  - `open`: tests/E2E only.
- **Input limits, before any work:**
  - body ≤ 64 KiB (413), checked by declared length and while streaming;
  - JSON object of depth ≤ 24 (422);
  - ≤ 64 facts (422);
  - `problem_text` ≤ 4000 characters;
  - `max_plans` keeps its bound, so the client cannot widen the server budget.
- **Advisor:** `model2_advisor.effective_advisor_mode` lets a client lower the advisor (`off`, `feature_ranker`) but never raise it. Model-backed modes run only when they are the server's `AXO_MODEL2_ADVISOR_MODE`.
- **Feature-flag semantics are separated:**

| flag | controls |
|---|---|
| `AXO_DYNAMIC_CONSTRUCTION_MODE` | `/api/analyze` attachment |
| `AXO_CONSTRUCTION_ROUTES` | direct routes |
| `AXO_MODEL2_ADVISOR_MODE` | Model 2 |

- **Tests:** `backend/tests/geometry/test_construction_route_security.py`, 13 tests (incl. guest/account, 413/422 cases, advisor escalation, 503 shape, slot release on exception).
- **Rollback:** `AXO_CONSTRUCTION_ROUTES=open`.

## 3. Admission control (`ADMISSION_CONTROL_IMPLEMENTATION_REPORT` + `ADMISSION_CAPACITY_AND_CONCURRENCY_BENCHMARK`)

**Design:** `construction/admission.py` is the single boundary.
- One per-process `BoundedSemaphore`, with no queue and a non-blocking `try_acquire`.
- Entry points: both search routes, the `/api/analyze` hook and the experimental adapter. The planner itself never takes a slot.
- `in_admitted_search()` stops a nested second search. Example: `analyze-text` borrowing the Adapter /4 envelope would otherwise fire the hook again.
- `/step/select` runs no search; it takes a slot only when the effective advisor is model-backed.
- **Async routes refuse in the event loop before using a threadpool token.**
- The slot is released when the work function returns or raises **in its worker thread**. A cancelled request does not free a slot whose CPU work is still running (anyio does not abandon a started thread).

**Lifecycle tests** (`test_construction_admission.py`, 7; fault-injected: early release and leak both detected):
- never above capacity under 16 threads;
- idempotent release;
- release on success and on every exception;
- refusal without running the work;
- slot held through a client cancel;
- refusal before thread use.

**Overload:**
- Routes: 503 + `Retry-After: 1` + `no-store` + `main._hybrid_infra_error` shape, `reason_code=CONSTRUCTION_CAPACITY_EXHAUSTED`; the planner is not run.
- Hook: skip (transient), and Hybrid is served unchanged.
- No per-user 429 was added (`/api/analyze` already has the usage ledger).

**Capacity benchmark:**
- Setup: real uvicorn per K, N concurrent clients × 8 `/analyze-text` requests on accept3 texts, light routes polled throughout.
- Receipt: `receipts/admission_capacity_benchmark_e2852fd04.json` (Windows, 1 process, shared venv before it broke).

| K | throughput (accepted/s) | accepted p95 at N=8 / N=16 | 503 at N=16 | `/api/health` p95 at N=8 / N=16 (idle p50 ≈ 20–26 ms) | `/api/auth/me` p95 at N=16 (idle p50 ≈ 2–3 ms) |
|---|---|---|---|---|---|
| 1 | 3.9–8.0 | 382 / 1013 ms | 104/128 | 879 / 1525 ms | 617 ms |
| **2** | **4.9–9.2** | **645 / 1578 ms** | 79/128 | **1526 / 2266 ms** | 1317 ms |
| 4 | 5.0–7.8 | 1526 / 2267 ms | 36/128 | 2341 / 3146 ms | 1577 ms |

- Every refusal was a 503 with the right reason code; 0 other error statuses.
- The first request after every burst succeeded (recovery).
- **Choice: K = 2.** It keeps most of the throughput, with less light-route damage than K = 4. The capacity is **per process**: N workers give N × 2.
- **Light routes are degraded, not starved.**
  - Every poll was answered, but `/api/health` p95 rises from ~40 ms to 1.5–2.3 s under construction load.
  - Cause: a GIL convoy (CPU-bound search threads in the API process).
  - Admission bounds the number of searches, not this effect; the fix is worker isolation (`ISSUE-OPS-CONSTRUCTION-GIL-CONVOY-LIGHT-ROUTES`).
  - It cannot be reached with the defaults (routes off, hook off).
- **Measurement defect:** the benchmark's "server peak working set" (4.6 MB) is the venv **launcher** process, not the server, so server memory in this benchmark is `NOT_MEASURED`. Per-search memory from the previous wave stands (max ≈ 7.8 MB Python allocation).

## 4. Structural guard and aggregate resources (`AGGREGATE_RESOURCE_PROTECTION_REPORT`)

- R1 + O2 is preserved, and O1 stays off. R0 identity holds on accept3 and accept4: 120/120 each.
- Bounds now exist on input size (body, depth, facts, text) and on concurrent searches (K per process), on top of R1.
- `AGGREGATE_MEMORY_PROTECTION = PARTIAL`:
  - active searches are bounded (≤ 2 × per-search structural bound);
  - there is no byte limit and no container memory limit (compose sets none);
  - Linux container memory is not measured.
- `REQUEST_DEADLINE_COMPLIANCE = PASS_COOPERATIVE`: unchanged. Admission adds no wait (non-blocking). It is not a hard timeout.

## 5. Exact semantic answer comparator (`EXACT_ANSWER_COMPARATOR_SPEC.md` + `EXACT_ANSWER_EQUIVALENCE_ACCEPTANCE`)

- **What it is:** three states; goal identity, never position; exact values through `geometry.expression`; cos² only on the [0°, 90°] undirected angle domain; point–line distance through Hybrid's own projection foot.
- **Where it is used:** the hook, the `analyze-text` pairing and the experimental adapter. The old text comparison is removed.
- **Fix found on the way:** the experimental adapter served the planner's answer when the comparison was UNKNOWN. Now UNKNOWN counts as "not matching".
- `RankedPlan.answers_exact` gives the exact answer of every goal.
- **Tests:** 46 unit tests, including:
  - cos²60° = cos²120° (domain not registered ⇒ UNKNOWN; out-of-domain value ⇒ UNKNOWN);
  - goals swapped by position ⇒ NOT_EQUIVALENT;
  - code-like and oversized input.
- **Fault injections caught:** domain widening, position matching, malformed treated as equal.

**Acceptance** (`receipts/comparator_acceptance_*.json`; floats are only a cross-check):

| set | pairs | verdicts | contradictions vs numeric cross-check | false-equivalence probes | false equivalences | latency p50 / p95 |
|---|---|---|---|---|---|---|
| **accept4 (prospective, `e2852fd04`)** | 66 | 66 EQUIVALENT | 0 | 116 (×2 value 45, dimension 45, cos² shift 21, supplementary 5) | **0** | 0.19 / 0.52 ms |
| accept4 regression (`d6f473e31`) | 66 | 66 EQUIVALENT | 0 | 116 | 0 | — |
| accept3 (exposed; shaped the point–line rule) | 59 | 59 EQUIVALENT (52 before the rule + 7 UNKNOWN) | 0 | 96 | 0 | 0.18 / 0.50 ms |

- **Attachment recovery:**
  - accept3 Tier C: 37/37 (previous wave: 34/37; the 3 angle cases now attach).
  - The tier-C corpus includes those 3 angle cases: 5/5 attached and EQUIVALENT.
- **Limits:**
  - Only the representations AXO produces are covered (monomial exact values, cos² of 0–90° angles, 0/30/45/60/90° degree texts).
  - Unsupported forms are UNKNOWN and fail closed.
  - Both solvers share the Exact Kernel.

## 6. Cache correctness (`TRANSIENT_CACHE_RECOVERY_REPORT`)

**Transient vs stable:**
- `TRANSIENT_SKIP_CODES` = capacity exhausted, `SEARCH_TIMEOUT`, fault. These make `envelope.dynamic_construction = {"status": "DEFERRED"}`, and `main._dynamic_construction_deferred` stops the Route D cache write.
- Stable skips (Source Gate, proven mismatch, UNKNOWN, no plan within the deterministic budget) are cached as before.
- The Hybrid answer is unchanged in both cases, and the frontend does not read the marker.

**Tested through the real `/api/analyze`** (staging replay, student account): overload gives SERVED with DEFERRED and **0 rows**; recovery gives plans attached and **1 row**; the next request is a **cache hit with plans**.

**Second cache defect, found by the browser:**
- The `:dyn:` suffix did not cover the Scene3D bridge, so rows cached before a Scene3D fix kept serving the broken scene (E2E batch 5).
- The suffix now hashes:
  - adapter, input bridge, planner, engine, operator contract;
  - comparator version;
  - **Scene3D bridge** (bumped to `/2`) and presentation schema.
- The tests prove that an engine, comparator or Scene3D change each give a new namespace.
- Admission capacity is deliberately **not** identity, because transient responses are simply not cached.

**Unchanged:** flag off gives policy `"158:route-d"`, `CACHE_VERSION` 158 and the lock (`test_cache_identity.py` passes). Off-path envelope byte-identical (tested).

## 7. Main `/api/analyze` integration (`MAIN_ANALYZE_INTEGRATION_FINAL_REPORT`)

**Flag off:**
- the hook returns before taking a slot (0 accepted / 0 rejected, tested);
- no planner and no Model 2 load;
- envelope and `route_d` byte-identical; cache policy unchanged.

**Experimental (controlled):** tested at unit level and through the real HTTP route:
- plans attached when EQUIVALENT;
- capacity exhausted gives DEFERRED;
- fault gives transient;
- NOT_EQUIVALENT and UNKNOWN skip as stable;
- nested call skipped;
- cache overload → recovery;
- the browser Tier C (§9).

Hybrid's `route_d` (answers, certificates) is identical with the flag on and off.

**Status:**
- `MAIN_ANALYZE_INTEGRATION = INTEGRATED_FLAG_OFF_VERIFIED_ON_REAL_PATH`.
- Production enablement is a separate decision, blocked by the GIL-convoy issue and by unmeasured Linux limits.

## 8. Model 2 V3 (`MODEL2_V3_PRESERVATION_REPORT`)

- 13/13 artifacts verified.
- V3 (`axo-construction-policy@v3_s1`) loaded on the final candidate in 10/10 Tier B V3 attempts (batches 3, 5, 6) and switched to M0 after the first plan.
- The continual-learning pipeline is untouched.
- No V4, no request-time training, no collection on users.
- A client can no longer switch Model 2 on: the server must enable it.
- `MODEL2_NO_INCREMENTAL_PRODUCT_GAIN`, `V3_EXPERIMENTAL_CANDIDATE`, advisor off.

## 9. Scene3D, E2E, browser time-to-usable (`E2E_RELIABILITY_AND_FAILURE_ANALYSIS.md`, `BROWSER_TIME_TO_USABLE_SCENE3D`)

- **85 attempts in 7 preregistered batches**, all kept.
  - 26 failed on **my harness assumptions** (1-step Next, last-step start, reload restore, 1-plan switcher).
  - 9 failed on **infrastructure** (the shared venv's Pillow destroyed by an external agent).
  - 10 exposed **two real product defects**, now fixed: the dihedral-ray `depends` that made the scene refuse itself, and the cache namespace missing the Scene3D bridge.
- **Final:** Tier B 10/10 (`e53cd6ebd`) and **Tier C-offline 5/5 × 5 cases** (`7f2291fc7`) on the real `/api/analyze`: EQUIVALENT, 0 leaks.
- **Time to usable (Windows, offline, no SLA):**
  - Tier C p50 364 / p95 622 ms. This mixes cache hits and misses, and excludes provider time.
  - Tier B p50 1403 / p95 1735 ms.
- **Tier C-live:** `NOT_MEASURED`.

## 10. Prospective acceptance (`PROSPECTIVE_ACCEPTANCE_PREREGISTRATION.md`)

- **accept4:** seed 20261129, 120 problems over the 15 known families. Generated **after** `e2852fd04`; sha256 `066fcfda…`.
- **Results on `e2852fd04`:**
  - **Tier A:** 118/120 served; L0–L4 on all; R0 identity 120/120; 0 lost.
  - **Negatives:** 360/360 refused (contradiction / missing / zero length).
  - **Tier C-offline:** 38 parsed, 38 served, **38/38 attached EQUIVALENT**, 0 mismatch.
  - **`WRONG_SERVED = 0`**, and comparator false equivalence 0 / 116.
- **All 4 preregistered criteria: PASS.**
- **Deviation:** `d6f473e31` and `e53cd6ebd` changed presentation and cache identity only, after accept4 was opened. accept4 is therefore exposed regression for them; it gave an identical summary on `d6f473e31`.
- `EXTERNAL_INDEPENDENCE = NOT_MEASURED` (agent-generated).

## 11. Linux / Docker

- Docker is installed, but its daemon was not running (`dockerDesktopLinuxEngine` pipe absent).
- Starting Docker Desktop or changing infrastructure was not authorised, so `LINUX_RUNTIME_ACCEPTANCE = NOT_MEASURED`.
- **Reproduction (when the daemon runs):**

```text
docker compose build backend && docker compose run --rm -e AXO_CONSTRUCTION_ROUTES=open -e ALLOW_LIVE_AI=0 \
  --memory 1g --cpus 2 backend python scripts/construction_production_hardening.py admission-bench --write /tmp/linux_admission.json
```

(Peak memory there comes from `/proc/<pid>/status VmHWM`, which the script already reads on Linux.)

## 12. Full T3 and freeze

**Setup:**
- `node scripts/full-gate.mjs` on a clean **detached checkout of `7f2291fc7`** (outside the repo tree, removed afterwards).
- Interpreter: the isolated test venv (owner decision), which is identical to `receipts/test_environment_freeze.txt` and was present for the whole run.
- Log: `receipts/full_t3_7f2291fc7.log` (username redacted).

| gate | result |
|---|---|
| pytest | ✘ **15 378 passed, 12 failed**. The 12 are exactly the freeze/measured-system guards that are red on the base `b20465195` and on the previous wave's T3 subject; 0 new. |
| vitest | ✔ 190 files, 2 306 passed |
| typecheck + build | ✔ |
| thesis demo set | ✔ |
| demo crash surface | ✔ |
| verdict | `FULL_PRODUCT_GATE_FAIL` ⇒ **`FULL_PRODUCT_GATE = BLOCKED_BY_EXPECTED_FREEZE_DRIFT`** |

**Outside T3:**
- `freeze_evaluation_candidate.py --verify-historical`: **PASS**.
- Node harness: 153/156. The one failure is `attachment-resize.node-test.mjs`, which needs a dev server on :3001; it is pre-existing on `main` (ENVIRONMENT).

**An earlier T3 attempt on the same commit is INVALID** (`receipts/full_t3_7f2291fc7_INVALID_isolated_venv_deleted_mid_run.log`, ~70 environment failures). The first isolated venv (`%TEMP%/axo_s2_closure_venv`) was deleted at 14:26:25 while that run was in progress. This session did not delete it (`ISSUE-OPS-SHARED-BACKEND-VENV-DAMAGED`). Every E2E batch and regression run finished before that time.

**No re-freeze:** `EVALUATION_CANDIDATE.json` is unchanged. The integrated freeze belongs after Session 1 and Session 2 share one measured tree (`COORDINATED_INTEGRATION_HANDOFF.md`).

## 13. Decision matrix

```text
SESSION2_BASELINE_INTEGRITY            = PASS (fe49da315 clean; 13/13 artifacts; splits verified; previous-wave hook correction §1)

ADMISSION_CONTROL_IMPLEMENTED          = PASS (construction/admission.py; owner-approved 503/skip policy)
SHARED_ADMISSION_BOUNDARY              = PASS (routes, /api/analyze hook, experimental adapter; nested search refused; planner takes no slot)
ADMISSION_CAPACITY_SELECTED            = K=2 PER PROCESS (benchmark K 1/2/4 × N 1..16; N workers ⇒ N×2)
OVERLOAD_FAIL_FAST                     = PASS (503 + Retry-After, planner not run; 0 non-503 errors; recovery 200 after every burst)
ADMISSION_SLOT_LIFECYCLE               = PASS (success / every exception / client cancel / refusal; leak + early-release injections caught)
THREADPOOL_PROTECTION                  = PASS (refusal in the event loop before a token; ≤ 2 tokens used by construction)
LIGHTWEIGHT_ROUTE_AVAILABILITY         = DEGRADED_UNDER_CONSTRUCTION_LOAD (all served; /api/health p95 1.5–2.3 s at K=2 vs ~40 ms idle — GIL convoy; unreachable with defaults)

ROUTE_AUTHENTICATION                   = PASS (AXO_CONSTRUCTION_ROUTES=authenticated ⇒ existing get_caller; guest 401)
FEATURE_FLAG_GATING                    = PASS (routes 404 by default before reading the body; three separate flags)
REQUEST_INPUT_LIMITS                   = PASS (body 64 KiB, depth 24, 64 facts, text 4000, max_plans bound; no client advisor escalation)

STRUCTURAL_GUARD_SAFETY                = PASS_STRUCTURAL_BOUND (R1+O2 preserved, O1 off; R0 identity accept3/accept4 120/120)
AGGREGATE_MEMORY_PROTECTION            = PARTIAL (searches bounded per process; no byte or container limit; server memory in the benchmark NOT_MEASURED)
CONCURRENT_REQUEST_ACCEPTANCE          = PASS_WINDOWS (capacity never exceeded; overload refused cleanly)
REQUEST_DEADLINE_COMPLIANCE            = PASS_COOPERATIVE (no admission wait; not a hard timeout)

EXACT_ANSWER_COMPARATOR_IMPLEMENTED    = PASS (answer_equivalence.py, exact-answer-equivalence/1)
EXACT_EQUIVALENCE_CORRECTNESS          = PASS_ON_MEASURED_SETS (accept4 66/66, 0 contradictions with the numeric cross-check)
ANGLE_DOMAIN_SAFETY                    = PASS ([0°,90°] families only; cos²60°=cos²120° counterexamples ⇒ UNKNOWN)
MULTIGOAL_ANSWER_MATCHING              = PASS (identity not position; swapped-goal false equivalence test)
FALSE_EQUIVALENCE_GATE                 = PASS (0 / 212 value-changing probes on accept3+accept4)
ATTACHMENT_RECOVERY                    = PASS (accept3 34→37/37; accept4 38/38; browser Tier C 25/25 EQUIVALENT)

TRANSIENT_CACHE_PROTECTION             = PASS (DEFERRED responses not cached; tested through the real /api/analyze)
CACHE_RECOVERY                         = PASS (overload → 0 rows → recovery with plans → 1 row → cache hit with plans)
CACHE_IDENTITY_STATUS                  = PASS_WITH_FIX (dyn suffix now covers comparator + Scene3D bridge /2 + presentation schema; off path "158:route-d"; CACHE_VERSION 158; lock unchanged)

MAIN_ANALYZE_FLAG_OFF_COMPATIBILITY    = PASS (no slot, no planner, no Model 2; envelope byte-identical)
MAIN_ANALYZE_EXPERIMENTAL_ACCEPTANCE   = PASS_OFFLINE (real-path hook fixed; unit + HTTP + browser Tier C)
LIVE_PROVIDER_ACCEPTANCE               = NOT_MEASURED (no provider authorization)

LINUX_RUNTIME_ACCEPTANCE               = NOT_MEASURED (Docker daemon not running; reproduction command §11)
LINUX_RESOURCE_ACCEPTANCE              = NOT_MEASURED
LINUX_LATENCY_ACCEPTANCE               = NOT_MEASURED

SCENE3D_DYNAMIC_STEPS                  = PASS_WITH_FIX (dihedral-ray depends defect found in browser and fixed; leak sweep 0)
BROWSER_TIME_TO_USABLE                 = MEASURED_WINDOWS (Tier C p50 364 / p95 622 ms; Tier B p50 1403 / p95 1735 ms; no SLA)
E2E_RELIABILITY                        = FINAL 15/15 (Tier B 10 + Tier C 5); run total 35/85, every failure classified; old early exits UNDIAGNOSED

MODEL2_V3_ARTIFACT_INTEGRITY           = PASS (13/13)
MODEL2_V3_RUNTIME_COMPATIBILITY        = PASS (V3 loaded in all Tier B V3 attempts on the final product state)
MODEL2_CONTINUAL_LEARNING_PRESERVED    = PASS (pipeline/artifacts untouched; no V4)
MODEL2_ADOPTION_DECISION               = MODEL2_NO_INCREMENTAL_PRODUCT_GAIN; V3_EXPERIMENTAL_CANDIDATE; advisor off

EXTERNAL_INDEPENDENCE                  = NOT_MEASURED
NEW_PROSPECTIVE_ACCEPTANCE             = PASS_INTERNAL_PROSPECTIVE (accept4, 4/4 preregistered criteria)
MATHEMATICAL_CORRECTNESS               = PASS_ON_MEASURED_SETS (shared Exact Kernel limits independence)
WRONG_SERVED_GATE                      = PASS (0 on accept4 and accept3 regression)

SHARED_CONTRACT_APPROVAL_STATUS        = OWNER_DECIDED_IN_SESSION (SHARED_CONTRACT_APPROVAL_RECEIPT.json)
HISTORICAL_FREEZE_INTEGRITY            = PASS
CURRENT_FREEZE_STATUS                  = EXPECTED_PRE_REFREEZE_DRIFT (no re-freeze)
REGRESSION_GATE                        = PASS_NON_FREEZE_SUITES (15 378 pytest; vitest 2 306; build; demo; crash)
FULL_PRODUCT_GATE                      = BLOCKED_BY_EXPECTED_FREEZE_DRIFT (the same 12 guards as the base)

ROLLBACK_VERIFIED                      = PASS (routes / hook / engine / Model 2 switches tested; off path byte-identical)
COORDINATED_INTEGRATION_HANDOFF        = READY (COORDINATED_INTEGRATION_HANDOFF.md; 0 code conflicts, 5 docs conflicts)

SESSION2_DEVELOPMENT_CLOSURE           = COMPLETE_IN_SCOPE_WITH_DECLARED_BLOCKERS (GIL convoy before production enablement; Linux NOT_MEASURED; integrated freeze/T3 pending Session 1)
READY_FOR_COORDINATED_INTEGRATION      = YES
PRODUCTION_ENABLEMENT_STATUS           = NOT_READY (AXO_CONSTRUCTION_ROUTES and AXO_DYNAMIC_CONSTRUCTION_MODE must stay off in production)
```
