# Adaptive Continuation Search Report — SBRC (Session 2)

Run: `stage-b-search-budget-runtime-closure` · Branch `feat/geometry-model2-development` · ALLOW_LIVE_AI=0 (0 LLM calls)

## 1. Problem

The CICESQ release candidate (engine `optimized-s2-deep-prereq-certified` + profile `unified_rel98_consolidated`) found its first verified
plan quickly (Stage A). After that, the search could keep going until the global budget ran out (250 expansions / 600 operators / 2500 ms),
including on cases where nothing new could be found. On the dev-185 workload (Windows, single pass, mp3), Stage B took about 80 % of planner
search time ([STAGE_B_ROOT_CAUSE_DIAGNOSIS.json](STAGE_B_ROOT_CAUSE_DIAGNOSIS.json)). Thirteen dev cases (the *hard continuation cohort*)
stopped only at a global cap after Plan 1. Most of them found no further plan.

## 2. Controller (implemented, opt-in)

`SearchBudget` gains two optional fields (default `None`, which leaves legacy behaviour byte-identical):

| field | semantics |
|---|---|
| `stage_b_max_expansions` | hard cap on expansions after verified Plan 1 (`CONTINUATION_BUDGET_EXHAUSTED`) |
| `stage_b_progress_window` | stop when `W` expansions pass without a **new verified plan**; the window restarts at every plan milestone (`CONTINUATION_PROGRESS_LIMIT`) |

Properties (enforced by `backend/tests/geometry/test_sbrc_stage_b_controller.py`, 13 tests):
- The check runs only once a verified plan exists, so Stage A is untouched.
- It runs inside the global budget. It never grants extra budget and never changes frontier order or admissibility.
- Plans already verified are always kept (`BEST_FOUND_UNDER_DEFINED_BUDGET`). A continuation stop never counts as a refusal or as evidence
  that no other construction exists.
- `max_plans` is unchanged.
- Telemetry exposes `stop_reason` and a `stage_b` block (expansions, operators, goal states reached, duplicate footprints, frontier, phase ms).

Selected candidate: registered engine `optimized-s2-deep-prereq-certified-stage-b-progress`. It is the frozen RC flags plus `stage_b_progress_window = 128`,
with the Rel98 profile unchanged. The window of 128 is the largest verified inter-plan gap on dev (110: P75_70 / S2_25 / ENT_TETRAHEDRON) plus a 16 % margin.

## 3. Ablation (deterministic work units; dev-185 + Holdout-150 + Fresh-64)

Source: [MODEL2_STAGE_B_COORDINATION_ABLATION.json](MODEL2_STAGE_B_COORDINATION_ABLATION.json), raw `raw/cycle12_controller_ablation_*`.

| variant | plan/method losses vs RC (3 pools) | hard-cohort Stage-B expansions (RC 2842) | note |
|---|---|---|---|
| B fixed 128 | 0 | 1657 | P75_70 plan 3 found at B-exp 127 (margin 1). Reclassified as a control before lock (Amendment 1) |
| **C progress W=128** | **0** | **1763** | Stage A identical; dev Stage-B 4345 → 3266; selected |
| C W=96 | 4 | — | loses long-gap plans (P75_70, S2_25, ENT_TETRAHEDRON, SYNC_H01) |
| C W=160 | 1 | — | SYNC_H01 loss caused by POLICY_TIMEOUT nondeterminism |
| D +method novelty | 9 | — | rejected |
| E Rel98 Stage A only | 3 | Holdout Stage-B 805 → 1136 | learned Stage-B guidance is useful, so it is kept |
| F bounded 16 Stage-B calls | 1 | — | rejected |
| G matched M0 + W128 | 5 | — | fewer method signatures; shows the learned contribution |

## 4. Fresh, locked, single-shot qualification

Source: [FRESH_CONTINUATION_QUALIFICATION.json](FRESH_CONTINUATION_QUALIFICATION.json). The corpus had 38 cases (10 families) and was generated after the candidate lock, with zero
overlap with any earlier corpus. One mis-specified item (SB_F6_SKEW_2, parallel operands) was excluded by Amendment 2 before any arm completed.

Candidate results:
- 31/31 positives solved and 6/6 negatives refused.
- 55/55 plans replayed uncached through L0–L4.
- 0 wrong-served answers and 0 student-facing leaks.
- Stage A (first-plan expansions and proof) identical to the RC on every case.
- 0 plan or method losses.
- Post-Plan-1 expansions: 3022 → 1933.

The matched M0 + W128 arm produced the same plans but used more Stage-A expansions.

## 5. Runtime effect

See [MATCHED_WINDOWS_LINUX_RUNTIME_QUALIFICATION.json](MATCHED_WINDOWS_LINUX_RUNTIME_QUALIFICATION.json) and FINAL_MASTER_REPORT §Runtime for the matched 5-round
Windows and Linux 4c/4g measurements, confidence intervals and the remaining per-case regressions.

## 6. Limits

- The controller does not reduce per-expansion cost. REL_ORTHOCENTER_DESC uses the same Stage-B expansions in every arm (operator budget) and is unchanged.
- P75_47's remaining excess comes from 128 fruitless guided expansions before the window closes, because the window must exceed the longest real
  inter-plan gap so that P75_70-type plans are kept.
- `PolicyGuide.max_call_ms = 50 ms` makes guidance fall back to M0 after one slow call (POLICY_TIMEOUT). This is safe, but it makes trajectories
  depend on wall-clock time. This report documents it and does not change it.
