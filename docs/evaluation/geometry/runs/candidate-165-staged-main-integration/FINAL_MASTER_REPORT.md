# Candidate 165 Staged Main Integration — Final Master Report

- **Generated (UTC):** `2026-12-01T14:35:37Z`
- **Integration Branch / Commit:** `integration/candidate-165-main` @ `b1fda9e30b4b722fa80774cf8b4b1922463cdcdb` (`product = d5aacc0d12cfc23824071b44a9c9fc65b7f42f85`)
- **External AI Calls / Live Credentials Emitted:** `0` / `0`

---

## 1. Mandatory 11 Honest Release & Integration Flags

| Flag | Status |
|---|---|
| `CANDIDATE_165_PRESERVED` | **`YES`** |
| `PUBLICATION_READY` | **`BLOCKED`** |
| `EXTERNAL_BACKUP_VERIFIED` | **`NO (EXTERNAL_BACKUP_NOT_CONFIGURED)`** |
| `INTEGRATION_BRANCH_READY` | **`BLOCKED (PENDING_OWNER_CANDIDATE_166_FREEZE_AND_SECURITY)`** |
| `INTEGRATION_FULL_T3_PASS` | **`NO (FUNCTIONAL_PASS_PRE_FREEZE_LOCK_DRIFT_EXPECTED)`** |
| `MAIN_INTEGRATION_COMPLETE` | **`NO (NOT_AUTHORIZED)`** |
| `POST_MERGE_FULL_T3_PASS` | **`NOT_EXECUTED`** |
| `VERCEL_DEPLOYMENT_BOUNDARY_RESOLVED` | **`NO`** |
| `REMOTE_MAIN_PUBLISHED` | **`NO (NOT_AUTHORIZED)`** |
| `SESSION2_BASELINE_READY` | **`PREPARED_PENDING_MAIN_INTEGRATION`** |
| `PRODUCTION_RELEASE_READY` | **`BLOCKED`** |

---

## 2. Executive Summary

- **Candidate 165 Preserved & Integrated Semantically with `main` (`02d363bfb`):** All Candidate 165 capabilities (`local-only-scoped`, Gemini runtime removal, `AxoV9`, `Model 2 Adaptive V5` + M0 fallback, Typed Facts, Source Gate, Dynamic Construction, Exact Kernel, `libgomp1`) and `main` (`d5db916eb`) improvements (auth/OTP, sharing, PNG/PDF export, Admin UI, observability, Alembic `e1b4c9d7a2f8` 24 tables) coexist on `integration/candidate-165-main` without touching `<MAIN_REPO_ROOT>` (`59` dirty entries untouched) or `.superpowers/worktrees/dynamic-construction-planner-model2` (`e9edbd96949af6270c0b9c93b3bba7457c2ac1be`).
- **Resolved During Integration & Verification:**
  - Removed host-specific paths & `app.ai` import leak in `model2_advisor.py` (`test_construction_worker_pool` & `test_dynamic_construction_runtime` PASS).
  - Fixed `manage_model_artifacts.py` `base_hf/Qwen3-0.6B` detection (`PRESENT`; `v9_trainer_state.pt` `MISSING`).
  - Fixed `evaluate_phase_f_model2_adoption.py` harness shim (`BRIDGED_D144_DC_AND_LFA12_RERUN.json`: `63 -> 88/89` bridged, **`73/88` solved, `0` wrong, `73/73` invariance**).
  - Updated 5 stale `c7e3a1f9d2b4`/`23`-table DB test assertions inherited from `main` -> **Check 14 `235/235 PASS`**, **Check 15b `10/10` live Postgres 16 PASS**.
  - Verified Check 9 Windows (`Parser+DC p95=390.71 ms <= 850 ms`, uncached `Model 1+DC=7,564.49 ms <= 10,000 ms`, `policy_calls=[2,11,5]`, `SWITCH_TO_M0_ON_STALL`, `CHECKSUM_MISMATCH` fail-closed) and Check 10 Linux Docker `4 vCPU / 4 GiB --network none` (`Parser+DC all p95=373.64 ms <= 750 ms`, warm SERVED `Model 1+DC=6,482.01 ms <= 11,000 ms`, cold boot `14,126.93 ms`, `cgroup=1293.71 MiB`).
- **Remaining Owner Gates Before Merge / Push:** See [`OWNER_CHECKPOINT_RESOLUTION.md`](OWNER_CHECKPOINT_RESOLUTION.md) for the 5 explicit Owner Checkpoints (Publication Security `57` records, Candidate 166 Freeze/`CACHE_VERSION`, External `8.036 GiB`/`12.718 GiB` Backup, `<MAIN_REPO_ROOT>` `59`-item ownership cleanup + Phase H merge, Phase I Vercel `hoclieu.tech` boundary).

## 3. Deliverable Index

- [`OWNER_CHECKPOINT_RESOLUTION.md`](OWNER_CHECKPOINT_RESOLUTION.md) · [`EXACT_PUBLICATION_DISPOSITION_LEDGER.json`](EXACT_PUBLICATION_DISPOSITION_LEDGER.json) · [`FINAL_PUBLICATION_SAFETY_REPORT.json`](FINAL_PUBLICATION_SAFETY_REPORT.json) · [`MODEL_EXTERNAL_BACKUP_REPORT.json`](MODEL_EXTERNAL_BACKUP_REPORT.json) · [`STAGED_INTEGRATION_REPORT.md`](STAGED_INTEGRATION_REPORT.md) · [`INTEGRATED_IDENTITY_REPORT.json`](INTEGRATED_IDENTITY_REPORT.json) · [`INTEGRATION_FULL_T3_REPORT.json`](INTEGRATION_FULL_T3_REPORT.json) · [`POST_MERGE_FULL_T3_REPORT.json`](POST_MERGE_FULL_T3_REPORT.json) · [`REMOTE_PUSH_RECEIPT.json`](REMOTE_PUSH_RECEIPT.json) · [`SESSION2_BASELINE_HANDOFF.md`](SESSION2_BASELINE_HANDOFF.md) · [`AGENT_HANDOFF_STATE.md`](AGENT_HANDOFF_STATE.md) · [`run.json`](run.json)
