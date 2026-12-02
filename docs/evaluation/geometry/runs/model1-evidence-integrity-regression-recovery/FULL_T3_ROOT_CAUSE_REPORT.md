# FULL_T3_ROOT_CAUSE_REPORT — Backend 13 Guard Failures & Frontend 6 Timeout Recovery

**Run ID:** `model1-evidence-integrity-regression-recovery`  
**Worktree:** `D:\Documents\projects\algo-sim\.superpowers\worktrees\model1-text-capability-performance`  
**Branch / HEAD:** `feat/model1-text-capability-performance` @ `a4fd6fb026539c973b150c2b7fb7437593074493` (uncommitted working tree, `measured_system_tree_hash = 378be3b7766eb656f4d9ca64cf17724ded1e71d2799f6b9a0668dc27cbcd604f` across `127` files)  
**Fresh Full T3 Log:** `C:\Users\Bunny\.gemini\antigravity\brain\66179be9-dccc-4012-bfc0-e6da9b37191c\scratch\final_full_t3_revalidation.log` (SHA-256 `7e39455d349d5e894b294a23f5a847e2b7e2e636d76fac951bb7fa00ab4a2836`, `293,241` bytes)  
**Overall Full T3 Verdict:** **`FULL_T3_NOT_PASSED`** (`FULL_PRODUCT_GATE_FAIL` due strictly to `12` `BLOCKED_PENDING_COORDINATED_FREEZE` + `1` `BLOCKED_PENDING_CLEAN_COMMIT` backend guards; **Frontend Vitest, Typecheck/Build, Thesis Demo, Crash Surface = PASS with `0` functional failures**)

---

## 1. Backend Pytest Analysis (`15,237 passed, 13 failed, 8 skipped, 9 deselected, 12 xfailed`)

Zero functional, geometric, Grounding, Source Gate, runtime, API, or safety tests failed (`+1` pass vs prior campaign from new P0 regression test `test_p0_runtime_loaded_model_identity_and_mismatch_fail_closed`). Every single one of the **13** failures falls cleanly into two intentional governance categories:

### Group A — 12 Historical Freeze / Runtime-Identity Guards (`BLOCKED_PENDING_COORDINATED_FREEZE`)
1. `tests/geometry/test_axo_construction_v2_integrity_and_integration.py::test_cat14_freeze_evaluation_candidate_verify` — runs `freeze_evaluation_candidate.py --verify`; fails because `MEASURED_SYSTEM_PATHS` evolved from frozen `/20` commit `4978ac01f` (`7bd85b6e2c8719e4...`) to current Model 1 modules (`378be3b7766eb656f4d9ca64cf17724ded1e71d2799f6b9a0668dc27cbcd604f`), while `--verify-historical` stays **`PASS`**.
2. `tests/geometry/test_hybrid_backend_integration.py::test_version_constants_surface_fingerprints_and_historical_receipt_preservation` — asserts `diff_vs_frozen["core_evaluation_changed"] == []`; flags the expected Model 1 files inside `backend/app/ai/`.
3. `tests/semantic_program/test_evaluation_candidate.py::test_ma_san_pham_khong_troi_khoi_ban_da_dong_bang` — identical core-path drift check against frozen commit `4978ac01f`.
4. `tests/geometry/test_independent_holdout_equivalence.py::test_h1_benchmark_closure_negative_and_historical_contract_guards` — checks live working tree against frozen `EVALUATION_CANDIDATE.json` tree hash while `--verify-historical` passes.
5–6. `tests/geometry/test_live_campaign_c26.py::{test_delegated_terms_bind_the_campaign, test_canary_then_full_suite_reuses_canary_rows_under_one_carried_ledger}` — check `C21` `PENDING` approval templates bound to the `/20` frozen runtime identity rather than an un-frozen uncommitted candidate.
7–12. `tests/geometry/test_s2_student_language_pilot_runner.py::{test_c21_delegated_authorization_accepts_in_scope_pilots_and_refuses_h1_or_forged_terms, test_c21_suite_halts_before_first_request_when_paid_not_verified_and_redacts_aq_key, test_c21_suite_executes_k1_s2_r1_automatically_and_enforces_global_caps_and_model_check, test_c21_review_r1_interrupt_persists_ledger_and_receipt_and_100pct_failure_is_not_verified_live, test_c21_registered_approval_templates_bind_current_runtime_identity_and_stale_runner_is_refused, test_sha256_file_and_approval_terms_are_invariant_under_windows_crlf_checkout}` — enforce binding between `APPROVAL-{K1,S2,H1}.json` (`PENDING`), `refresh_pending_templates.py`, and frozen candidate `EVALUATION_CANDIDATE.json`.

**Unlock Condition:** Coordinated integration + single `--freeze` + `refresh_pending_templates.py` **only after Owner authorizes integration**. Per rules, `EVALUATION_CANDIDATE.json` was NOT mutated.

### Group B — 1 Dirty-Worktree Handoff Guard (`BLOCKED_PENDING_CLEAN_COMMIT`)
13. `tests/geometry/test_axo_construction_v2_integrity_and_integration.py::test_cat16_handoff_patches_apply_cleanly_with_zero_unowned_edits` — passes `git apply --check` on both frozen `/2` handoff patches at `HANDOFF_BASE` (verified), and fails solely on its final assertion `git status --porcelain -- backend/app frontend == ""` because Model 1 uncommitted changes are intentionally preserved (no auto-commit rule).

---

## 2. Frontend Vitest 6-Timeout Investigation & Recovery (`189/189` Files, `2,302/2,302` Tests PASS)

### Root Cause Established
1. **Why 6 tests timed out inside prior Full T3 (`Duration 263.86s`, `import 87.90s`) despite passing `36/36` in `12.64s` alone:**
   - `frontend/vite.config.ts` sets `maxWorkers = Math.min(2, Math.max(1, Math.floor(availableParallelism() / 2))) = 2`.
   - Test #2 of `src/components/axo-runtime-recovery.test.tsx:126` (`20_000 ms` limit) executes a TypeScript AST parse of `SimulationWorkspace.tsx`, bundles React 18 + Three.js + `AxoWorkspaceV62` in memory via `esbuild.build`, AND launches headless Chromium with ANGLE/SwiftShader WebGL rendering. Under dual-worker CPU + module-transform contention (`import 87.90s`), startup/bundling pushed past `20_000 ms`. Inspection of lines 250–355 confirmed `await browser.close()` is properly wrapped in `try ... finally` (no leaked browser processes/open handles).
   - The other **5** timed-out tests inherited Vitest's default **`5,000 ms`** limit despite executing synchronous multi-scene corpus sweeps (`1.2s–3.5s` even completely uncontended, `7.5s–9.3s` file total under dual-worker load):
     - `src/simulations/domains/geometry/axo-continuous-construction-invariants.test.tsx:140` (all 11 catalog scenes `buildPedagogicalConstructionPlan` + `verifyConstructionContinuity`),
     - `src/simulations/domains/geometry/axo-cross-family-scene3d-acceptance.test.tsx:370` (`CUBE_HEX_SCENE` full pipeline + `buildObject3D`), `:383` (17 full scenes cross-family gate), and `:830` (all `offlineCatalog()` samples × all steps `buildObject3D` traversal),
     - `src/simulations/domains/geometry/step-continuity-and-scene-invariants.test.tsx:255` (28-scene inventory × every step forward & backward with `bypassCache: true`).

### Surgical Fix Applied (No Blanket Global `testTimeout`, No Production UI Edits)
- Increased explicit per-test timeouts **only** on those 6 genuinely heavy tests: `45_000 ms` on `axo-runtime-recovery.test.tsx:126` and `20_000 ms` on each of the 5 synchronous multi-scene sweeps above.
- Left Vitest's `5,000 ms` default completely intact for all remaining ~`2,296` frontend tests.
- Left `SimulationWorkspace.tsx` and all production `frontend/src` source files untouched (`0` Session 2 conflicts).

### Reproducible Recovery Verification (3 Independent Runs)
| Run | Scope | Result | Timing |
|---|---|---|---|
| **Run A** (standalone) | 4 affected files (`36` tests) | **`4/4` files, `36/36` tests PASS** | `12.64s` test dur (`15.63s` wall) |
| **Run B** (standalone Full #1) | Entire Vitest suite (`189` files, `2,302` tests) | **`189/189` files, `2,302/2,302` PASS (`0` failed)** | `143.25s` (`import 64.57s`) |
| **Run C** (standalone Full #2) | Entire Vitest suite (`189` files, `2,302` tests) | **`189/189` files, `2,302/2,302` PASS (`0` failed)** | `134.36s` (`import 58.76s`) |
| **Fresh Full T3 (`full-gate.mjs`)** | **Full Vitest immediately after 23m backend pytest** | **`189/189` files, `2,302/2,302` PASS (`0` failed)** | **`110.3s`** |
