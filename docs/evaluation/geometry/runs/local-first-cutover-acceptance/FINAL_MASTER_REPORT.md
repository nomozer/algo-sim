# Local-first cutover, Gemini role replacement & dynamic construction acceptance — final report

Run `local-first-cutover-acceptance`, 2026-11-28, WT3 `feat/axo-coordinated-hybrid-integration`
(`.superpowers/worktrees/simulation-intent-slm-recovery`). Not merged into `main`, not pushed, not deployed;
production configuration untouched. External AI calls in this run: **0**.

## 1. Verdict in one paragraph

AXO can already run its supported text problems with **zero Gemini calls**: `HYBRID_ROUTE_MODE=local-only-scoped`
(parser → verified normalizer → parser → local AxoV9) served a fresh, preregistered post-fix set at **86 %
(69/80, clean 56/65)** with **0 wrong answers**, **24/24 negatives refused** and **0 provider calls**, measured over
the real `/api/analyze`, the real model and the real browser. That is below the preregistered **95 %** gate, and
Model-1 problems take **7–17 s** on CPU, so — by the owner's decision — the candidate default **stays `live`**.
Dynamic construction is ready but stays **off** by the owner's decision until it is also measured behind the live
route. Model 2 brings no product gain over the optimized engine. Image/scan transcription still needs Gemini, so
full Gemini replacement is **not** established.

## 2. What the audit found (see `CURRENT_RUNTIME_ARCHITECTURE_AUDIT.md`, `GEMINI_ROLE_DEPENDENCY_MATRIX.json`)

- Only two code paths reach a provider: TypedFactNext text extraction (`live`, and the fallback of `local-first`) and
  image / scan vision. Step editing, explanations, construction, scope gating and clarification are deterministic.
- `HYBRID_ROUTE_MODE=local-first` **never calls Model 1** — it is parser → Gemini. The full local text chain exists
  only in the local-only modes (`local-only-scoped`, `offline-lab`, `local-only-general`).
- Dynamic construction is attached in `adapter4_route.route_v4` after the Source Gate, on the same verified payload,
  for every mode; it never re-extracts and never changes the Hybrid answer.

## 3. Model 1 — what limits it (see `LOCAL_MODEL1_IMPROVEMENT_REPORT.md`, `LOCAL_MODEL1_FAILURE_ATTRIBUTION.json`)

- First preregistered set (160, `55045940f`): 93/120, 0 wrong, 40/40 negatives; two attempts, identical.
- Of 27 failures, Model 1 produced a **correct, grounded payload in 21**; the **Source Gate refused** them because
  their wording is outside the role grammar it verifies against (R0). **0 Model 1 capability gaps; no retraining.**
- Fix `7a2aa8411` (normalizer v3 short forms, request leads, goal lists, spacing; scope gate whitespace + bare cube;
  a rule-order bug) with tests red on the old code (18/23).
- Fresh post-fix set (written after the fix, before its run, `4a4263d96`): **69/80**, Wilson 95 % [0.770, 0.921];
  student-natural phrasing 13/20 is the open gap.
- Latency: parser-only p95 0.29–0.43 s; Model-1 warm p95 10.6–16.7 s (≈ 97 % is inference); first Model-1 request
  after boot 7.9–15.3 s; cached p95 < 0.2 s. Under 4 concurrent clients Model-1 p95 26 s (inference serialized).

## 4. Dynamic construction (see `results/exposed_tier_d_http_dyn_*.json`, `e2e/`)

- On vs off over 160 problems: **answers identical 160/160**; 35/117 served problems get plans, **all EXACT
  EQUIVALENT**, 0 mismatch; construction 53 ms p50 / 430 ms p95; parser-served p50 177 → 213 ms; peak memory
  1.05 → 1.19 GiB.
- Browser (real UI, real `/api/analyze`, local-only, real AxoV9, construction on): **8/8**, 0 page/console errors.
  Attempts 1–2 failed on a real bug: the step text showed the machine id `ln_A_A'`. Root cause: the learner-name
  substitution used `\b…\b`, which cannot close after a prime — fixed in `dc7e22b82` (`construction-scene3d-bridge/3`).
- Interaction flows (step next/prev, play/pause, plan switching by click and keyboard): 8/8.

## 5. Model 2

13/13 artifacts match the registry byte-for-byte. The decisive V3 result (time-to-first-plan p50 1.27× the
optimized engine) does not depend on anything changed since, so the comparison was not re-run:
`OPTIMIZED_M0_PREFERRED`, `MODEL2_V3_EXPERIMENTAL`, advisor off.

## 6. Owner decisions taken in this run (2026-11-28)

1. `CACHE_VERSION` 159 → **160** (lock regenerated, identity table, invalidation test red before the bump) — `62aaf265d`.
2. Candidate route default **stays `live`** (G3 and the Model-1 latency gate fail).
3. Dynamic construction **stays off**, recorded `DYNAMIC_CONSTRUCTION_DEFAULT_CANDIDATE_READY`.
4. `main` 7a9dc97bc **merged into WT3** (`7134b2915`), candidate re-frozen (`38cf91953`, 148 files), lineage guard
   re-anchored to the exact five owner-approved core files.

## 7. Decision matrix

| gate | value | evidence |
|---|---|---|
| REPOSITORY_BASELINE_INTEGRITY | PASS | WT3 `55045940f` as reported; main = origin/main `7a9dc97bc` |
| WT3_OWNERSHIP_VERIFIED | PASS | no other session (ListAgents), main idle 7 h |
| MAIN_SYNCHRONIZATION_STATUS | SYNCED (main → WT3 `7134b2915`); WT3 not merged into main | git |
| CURRENT_ARCHITECTURE_VERIFIED | PASS | runtime audit + booted `/api/health` |
| GEMINI_ROLE_INVENTORY | COMPLETE | role matrix |
| GEMINI_REMAINING_DEPENDENCIES | text extraction under default `live`; image / scan vision | role matrix |
| GEMINI_TEXT_ROLE_REPLACEMENT | GEMINI_PARTIAL_ROLE_REPLACEMENT (scoped text, opt-in, 86 % < 95 %) | §3 |
| GEMINI_FULL_IN_SCOPE_ROLE_REPLACEMENT | NOT_VERIFIED | vision |
| LOCAL_PARSER_COVERAGE | served correctly without the model: 87/120 (first set, baseline), 67/80 (post-fix set) | results |
| MODEL1_ARTIFACT_INTEGRITY | PASS (SHA-256 `73f1484b…` from disk) | prereg §1 |
| MODEL1_EXTRACTION_ACCURACY | 21/25 grounded & lowered on failures; not separately scored | attribution |
| MODEL1_GOAL_ACCURACY | NOT_MEASURED separately (scored end-to-end) | — |
| MODEL1_CORRECT_SERVED_RATE | 69/80 (86 %), clean 56/65 | postfix results |
| MODEL1_WRONG_SERVED | 0 (all runs) | results |
| MODEL1_FALSE_REFUSAL | 11/80 | postfix results |
| MODEL1_NEGATIVE_SAFETY | 24/24 + 40/40 | results |
| MODEL1_IMPROVEMENT_STATUS | IMPROVED (deterministic layer), RETAIN_AXOV9 | §3 |
| LOCAL_FIRST_ROUTING | `local-only-scoped` is the local-first chain; `local-first` mode mis-wired (parser → Gemini) | audit |
| DETERMINISTIC_BYPASS | PASS (parser-served problems never invoke the model) | results |
| LOCAL_MODEL_INVOCATION_RATE | 8/80 positives post-fix; 31/120 first set | results |
| LOCAL_ONLY_ZERO_PROVIDER_CALLS | PASS (0, with positive control) | summary |
| LOCAL_ONLY_CACHE_MISS_ACCEPTANCE | PASS (pass 1 all misses, pass 2 all hits) | results |
| LOCAL_FIRST_DEFAULT_STATUS | NOT_DEFAULT (owner: keep `live`) | §6 |
| GEMINI_ROLLBACK_STATUS | PASS (`HYBRID_ROUTE_MODE=live` restores live backend, no code change) | positive control |
| SOURCE_GATE_INTEGRITY | PASS (untouched; every served result through it) | code + oracle |
| HYBRID_ANSWER_AUTHORITY | PASS (answers identical with construction on/off) | §4 |
| REGISTRY_INTEGRITY / EXACT_KERNEL_INTEGRITY | PASS (unchanged) | diff |
| DYNAMIC_PLANNER_CORRECTNESS | PASS (35/35 EQUIVALENT, 0 NOT_EQUIVALENT) | §4 |
| DYNAMIC_STEPS_GENERATION | PASS (1–3 plans, steps derived per problem) | browser |
| OPTIMIZED_M0_PRESERVED | PASS (`optimized` default, O1 off) | policy.py |
| EXACT_ANSWER_AGREEMENT | PASS | §4 |
| DYNAMIC_CONSTRUCTION_LOCAL_E2E | DYNAMIC_CONSTRUCTION_LOCAL_E2E_PASS | §4 |
| DYNAMIC_CONSTRUCTION_DEFAULT_STATUS | DYNAMIC_CONSTRUCTION_DEFAULT_CANDIDATE_READY (flag off) | §6 |
| MODEL2_V3_INTEGRITY | PASS 13/13 | §5 |
| MODEL2_INCREMENTAL_PRODUCT_GAIN | NONE (MODEL2_NO_INCREMENTAL_PRODUCT_GAIN) | §5 |
| MODEL2_CONTINUAL_LEARNING | PRESERVED (artifacts, datasets, pipeline untouched; no V4) | §5 |
| MODEL2_ADOPTION_DECISION | OPTIMIZED_M0_PREFERRED · MODEL2_V3_EXPERIMENTAL | §5 |
| MODEL1_LATENCY_GATE | FAIL (warm p95 16.7 s > 10 s) | §3 |
| FULL_SYSTEM_LATENCY_GATE | parser path PASS; Model-1 path FAIL | §3 |
| CPU_RESOURCE_GATE | host PASS; 2/4-CPU limits NOT_MEASURED (no Docker) | summary |
| AGGREGATE_MEMORY_GATE | PASS (peak 1.19 GiB ≤ 2 GiB) | §4 |
| MIXED_CONCURRENCY_GATE | PASS for light routes (health p95 74 ms); Model-1 tail 26 s | mixed load |
| WORKER_ISOLATION | PASS (workers spawned, answers identical; worker tests 16/16) | tests |
| LIGHT_ROUTE_LATENCY_GATE | PASS | mixed load |
| CACHE_IDENTITY | PASS at 160 (lock verifies) | §6 |
| TRANSIENT_CACHE_RECOVERY | PASS (refusals and deferred never cached; pass-2 hits only for served) | results |
| LINUX_RUNTIME_ACCEPTANCE | NOT_MEASURED (Docker daemon off) | — |
| TIER_A_UNDERSTANDING | measured inside Tier D (attribution per case) | §3 |
| TIER_B_MATHEMATICAL_SOLVING | PASS (0 wrong; oracle-checked) | results |
| TIER_C_CONSTRUCTION | PASS | §4 |
| TIER_D_LOCAL_HTTP | PASS for safety, 86 % coverage | §3 |
| TIER_E_BROWSER | PASS 8/8 (after fix) | §4 |
| TIER_F_EXTERNAL_INDEPENDENCE | NOT_MEASURED | — |
| TIER_G_GEMINI_COMPARISON | NOT_MEASURED (no authorization) | — |
| WRONG_SERVED_GATE | PASS (0) | results |
| FALSE_EQUIVALENCE_GATE | PASS (0 NOT_EQUIVALENT attached) | §4 |
| MATHEMATICAL_CORRECTNESS | PASS | oracle |
| PUBLICATION_SAFETY | BLOCKED (historical 12 entries still PENDING owner approval; this run's files traceback-free) | release handoff |
| HISTORICAL_FREEZE_INTEGRITY | PASS (`--verify-historical`) | freeze |
| INTEGRATED_FREEZE | PASS (148 files, `a1c91b58…`) | `38cf91953` |
| FULL_PRODUCT_GATE | FULL_PRODUCT_GATE_PASS on ffb1f9d84 (pytest 15,566 passed / 0 failed, vitest 2,329/2,329, build, demo 5/5, crash surface; 1,582 s) | `INTEGRATED_FULL_T3_REPORT.json` |
| LOCAL_FIRST_CANDIDATE_ACCEPTANCE | LOCAL_MODEL1_NOT_READY (for default); safety PASS | §3 |
| OWNER_DEFAULT_CUTOVER_AUTHORIZATION | NOT_GRANTED (owner chose to keep `live`) | §6 |
| LOCAL_FIRST_CUTOVER | NOT_PERFORMED | §6 |
| DYNAMIC_CONSTRUCTION_CUTOVER | NOT_PERFORMED (ready) | §6 |
| FULL_GEMINI_ROLE_REPLACEMENT_VERIFIED | false | §2 |
| MAIN_MERGE_READINESS | NOT_READY: publication BLOCKED; merge into main needs owner | — |
| PRODUCTION_DEPLOYMENT_STATUS | NOT_DEPLOYED | — |
| PRODUCTION_ENABLEMENT_STATUS | NOT_ENABLED | — |

## 8. What to do next (one line each)

1. The coverage gap is colloquial student wording: grow the verified normalizer from a **teacher- or student-written**
   corpus (that would also be the first external-independence measurement).
2. Model-1 latency: profile calls-per-problem of the `compact_clause` strategy before any model change.
3. Measure dynamic construction behind the live route (needs an authorized live run) before turning it on.
4. Fix or retire `HYBRID_ROUTE_MODE=local-first` (it promises a local model it never calls).
5. Linux / CPU-limited measurement once Docker is available.
