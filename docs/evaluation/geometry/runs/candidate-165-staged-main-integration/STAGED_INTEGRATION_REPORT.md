# Staged Integration Report — Candidate 165 + `main` on WT3

- **Generated (UTC):** `2026-12-01T14:35:37Z`
- **Worktree (WT3):** `<WT3_ROOT>` (isolated from `<MAIN_REPO_ROOT>` `main` @ `d5db916ebe3b5d919afa616beafeafb4c66497d2` and Session 2 worktree `e9edbd96949af6270c0b9c93b3bba7457c2ac1be`)
- **Staged Branch:** `integration/candidate-165-main`
- **Key Commits:**
  - `MERGE_COMMIT`: `02d363bfb4c4eb04cf0f1d730ac143d5350b1f24` (`d5db916ebe3b5d919afa616beafeafb4c66497d2` + `f55520fbdb832bc1c702c7704ae989bb83dc06cc` from base `7a9dc97bce9118127a933b13cddc2d251e9b5dda`)
  - `STAGE3_FIX_COMMIT`: `821536370a6269920b84edc798b6e09369585aca` (Phase F4/C/F3)
  - `PRODUCT_ISOLATION_FIX_COMMIT`: `d5aacc0d12cfc23824071b44a9c9fc65b7f42f85` (Phase F4 worker isolation + SQLite/PG Alembic head test sync)
  - `FINAL_PRE_DOCS_INTEGRATION_COMMIT`: `b1fda9e30b4b722fa80774cf8b4b1922463cdcdb` (`test_postgres_axo_history_migration.py` `AXO_HEAD="e1b4c9d7a2f8"` + `shared_simulations`)

---

## 1. Semantic Merge Reconciliation (`02d363bfb`)

Resolved all `14` conflicted paths without `-X ours` / `-X theirs`, preserving BOTH:
- **Candidate 165:** Gemini runtime removal (`local-only-scoped`), `AxoV9`, Model 2 Adaptive `V5` default + M0 fallback, Typed Facts + Source Gate, Dynamic Construction, Exact Kernel, `CACHE_VERSION = "165"`, `libgomp1` Docker runtime, zero Google Fonts CDN.
- **`main` (`d5db916eb`):** auth/OTP hardening, account management, Step Editor RBAC, `observability/` (`pipeline_profiler.py`, `single_flight.py`), Phase D.2 perf, Alembic migrations `c7e3a1f9d2b4` + `e1b4c9d7a2f8` (`shared_simulations`, `24` tables), Admin Workspace refinements, and frontend simulation sharing / PNG & PDF export (`npm ci --prefer-offline`).

## 2. Targeted Fixes Applied on Integration Branch

1. **Phase F4 (Portable Model Paths + Worker/Package Isolation, `821536370` + `d5aacc0d1`):**
   - Removed host-specific paths in `backend/app/simulation/construction/model2_advisor.py:788-796`, using a pure-stdlib `_default_needle3_cache_dir()` (`LOCAL_SLM_CACHE_DIR` -> `LOCALAPPDATA/axo-slm` -> `~/.cache/axo-slm`) with **zero `app.ai` imports** so `WorkerPool` subprocesses import neither `app` nor `app.ai.local_slm_runtime` (`test_construction_worker_pool` & `test_dynamic_construction_runtime` PASS).
2. **Phase C (`manage_model_artifacts.py`, `821536370`):**
   - Fixed `_resolve_base_hf_local_dir(cache)` to locate `%LOCALAPPDATA%\axo-slm\base_hf\Qwen3-0.6B` (`PRESENT`) while keeping missing `v9_trainer_state.pt` reported honestly as `MISSING`.
3. **Phase F3 (`evaluate_phase_f_model2_adoption.py`, `821536370`):**
   - Fixed `_load_bridged_text_items()` to consume product `normalizer_provenance` / `facts["problem_text"]` + `run_local_slm_extraction(...)` (matching `integration.py`), verified by new regression test `test_phase_f_adoption_harness.py`.
   - Scratch rerun on `Bridged_D144_DC_and_LFA12` (`BRIDGED_D144_DC_AND_LFA12_RERUN.json`): bridged cases increased **`63 -> 88/89`** (only `ln_099` skipped: `BRIDGE_CONDITIONAL_CLAUSE`); integrated `Arm_C_Runtime_Adaptive_V5` solved **`73/88 (0.8295)`**, **`0` wrong served**, **`73/73` exact answer invariance vs M0**, **`25/25` multiplan preserved**, `total_policy_calls=127`, `fallback_count=0`, full-bundle mean **`68.475 ms`** vs M0 `71.745 ms`. Remaining 15 unsolved: `8` `orthogonal_projections` + `7` `natural_gemini_fallback` (note direct adapter probe also flags `ln_064`/`lfa_nf_10` provenance mismatch for Session 2).
4. **Alembic Head Test Alignment (`d5aacc0d1` + `b1fda9e30`):**
   - Updated 5 integrated DB/Postgres test files (`test_database_safety_closure.py`, `test_pre_merge_release_acceptance.py`, `test_pre_merge_risk_closure.py`, `test_owner_scope_resolution.py`, `test_postgres_axo_history_migration.py`) inherited with stale `c7e3a1f9d2b4` / `23`-table expectations to `e1b4c9d7a2f8` / `24` tables (`Check 15b`: **`10/10` Postgres passed**).
