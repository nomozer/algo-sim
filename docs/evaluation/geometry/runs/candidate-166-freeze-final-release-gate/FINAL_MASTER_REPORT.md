# Candidate 166 Freeze & Final Release Gate Closure — Final Master Report

- **Generated (UTC):** `2026-12-01T17:08:17Z`
- **Branch / Frozen Commit:** `integration/candidate-165-main` @ `309657d2582f461ac9bc338ef44738702dd2bb8f`
- **Product Commit / Freeze Target:** `b7a7bfc227678b276673d9de746453327bf09967` / `fa4a8f6dc149917108472c3a13026ebc69abe935`
- **External AI Calls / Credentials Leaked:** `0` / `0`
- **`EXTERNAL_INDEPENDENT_VALIDATION`:** **`NOT_MEASURED`**

## 1. Mandatory 16 Release & Governance Status Flags

| Flag | Verdict |
|---|---|
| `CANDIDATE_165_PRESERVED` | **`YES`** |
| `CANDIDATE_166_FROZEN` | **`YES`** |
| `CACHE_IDENTITY_VERIFIED` | **`YES`** |
| `INTEGRATION_FULL_T3_PASS` | **`PASS`** |
| `GEMINI_RUNTIME_REMOVAL_PRESERVED` | **`YES`** |
| `MODEL1_AXOV9_PRESERVED` | **`YES`** |
| `MODEL2_ADAPTIVE_V5_DEFAULT_PRESERVED` | **`YES`** |
| `MINIMAL_MODEL_ARCHIVE_READY` | **`YES`** |
| `EXTERNAL_BACKUP_VERIFIED` | **`NO`** |
| `PUBLICATION_READY` | **`BLOCKED`** |
| `MAIN_INTEGRATION_COMPLETE` | **`NO`** |
| `POST_MERGE_FULL_T3_PASS` | **`NOT_EXECUTED`** |
| `VERCEL_DEPLOYMENT_BOUNDARY_RESOLVED` | **`NO`** |
| `REMOTE_MAIN_PUBLISHED` | **`NO`** |
| `SESSION2_BASELINE_READY` | **`PREPARED_PENDING_MAIN_INTEGRATION`** |
| `PRODUCTION_RELEASE_READY` | **`BLOCKED`** |
| `EXTERNAL_INDEPENDENT_VALIDATION` | **`NOT_MEASURED`** |

## 2. Candidate Identity & Historical Archive

- **Candidate 165 Preserved:** `docs/evaluation/geometry/runs/candidate-166-freeze-final-release-gate/archive/prior-EVALUATION_CANDIDATE-165.json` (`commit = 584548dc0b33cc68f8c6612331741ff6a404d80c`, `153` files `f8423d2a749ff48c…`, `CACHE_VERSION = 165`, `--verify-historical` PASS).
- **Candidate 166 Frozen (`EVALUATION_CANDIDATE.json`):** `CACHE_VERSION = "166"`, `161` files `fa81ee0b86a86211…`, `cache_identity.lock.json` `e47b13a2da5acda4…`, `--verify` & `--verify-historical` PASS (`exit 0`), 15-suite sanity `372 passed`.
- **Models & Runtime Preserved:** Gemini removal intact (`0` SDK), Model 1 `AxoV9-Q4_K_M` (`73f1484b…`, `396,704,736 B`), Model 2 `Arm_C_Runtime_Adaptive_V5` (`bd190eae…`, `35,804 B`, `first_plan_only=1`, `stall_expansions=24`, `share_operator_results=1`) + deterministic M0 fallback.

## 3. Authoritative Integration Full T3 (F1–F6 on Frozen `309657d25`)

- **F1.1 Backend Pytest:** **`15,934 passed`**, `8 skipped`, `11 deselected` (`not postgres and not external_evidence`), `13 xfailed`, **`0 failed`** (`2288.20s`, `exit 0`).
- **F1.2 Postgres Marker Tests (`-m postgres`):** **`10 passed`**, `15,956 deselected`, `0 failed` (`157.94s`, `exit 0`).
- **F1.3 Frontend Vitest:** Initial parallel run hit 1 worker-contention WebGL frame flake in `geometry-toolbar-interactions.test.tsx` (`2,379 passed | 1 failed` in `170.31s`); clean uncontended rerun: **`207/207` files, `2,380/2,380` tests PASSED (`138.26s`, `exit 0`)**.
- **F1.4–F1.6 Build, Demo & Crash Surface:** `tsc -b` (`0`), `vite build` (`10.20s`, `0`), `replay_demo_cases.py` (`5/5 + 1/1`, `0`), `audit_demo_crash_surface.py` (`6/6`, `0` 500s).
- **F2 Playwright Offline E2E:** **`passed = true`** (`0` page/console errors, `0` external CDN/AI, multi-plan `2` plans switched, multi-goal `2a³/3` & `2a√5/5`, PNG `38,666 B` / PDF `49,452 B`, guest share `CHỈ XEM`).
- **F3 Postgres 16 Migrations:** **`passed = true`** (`24` tables at `e1b4c9d7a2f8`, `alembic check` clean, preserved legacy user + cache across upgrade `c7e3a1f9d2b4 -> e1b4c9d7a2f8` and downgrade/re-upgrade).
- **F4 Local-Native Runtime & Fallbacks:** **`passed = true`** (`0` manual env -> `CACHE_VERSION=166`, `AxoV9` `73f1484b…`, `Adaptive V5` `bd190eae…`, `M0` invariance, `P75_47_mg_rtri` 24-expansion `SWITCH_TO_M0_ON_STALL`, `CHECKSUM_MISMATCH` fail-closed).
- **F5 Comparable Runtime (`32/30/16`, Zero Manual Env):** **Profile B 8/8 PASS** — Windows Parser+DC `p95 = 481.78 ms` (`<= 850`), Model 1+DC `p95 = 7518.49 ms` (`<= 10,000`); Linux Docker `axo-backend-c166:model1` `4c/4g --network none` Parser+DC `p95 = 492.84 ms` (`<= 750`), Model 1+DC `p95 = 10055.1 ms` (`<= 11,000`), `cgroup` peak `1356.93 MiB`, `16/16` cache hits both platforms, `0` wrong-served, stretch `<= 5,000 ms` `false` on both platforms.
- **F6 Geometry Regression:** **`passed = true`** (`Prospective-75` `72/75` / `41` multiplan / `0` lost / `1.0` invariance; `S2_48` `34/34 + 14/14`; `Bridged_D144_DC_and_LFA12` `88/89` bridged [`ln_099` skipped], `73` solved, `25` multiplan, `0` wrong; blank-env `MODEL_ARTIFACT_NOT_CONFIGURED` & `CHECKSUM_MISMATCH` drills pass; standalone CLI aborted at line `606` due to pre-C165 unset-env assumption while `--bridged-only` CLI passed `0`).

## 4. Minimal Reproducible Model Archive & Publication Gate

- **Phase E Archive Breakdown (`MODEL_ARCHIVE_SIZE_BREAKDOWN.json`):** Source `%LOCALAPPDATA%\axo-slm` = **`12.718 GiB`** (`13,655,827,822 B`). Unique Minimal Off-Host External Archive = **`5.705 GiB`** (`6,125,747,351 B`, `566` files; `-55.1%` vs full copy). Excluded: `6.904 GiB` regenerable venv/extracted binaries, `107.6 MiB` SHA duplicates (`23` groups), `4.02 MiB` logs/caches. `0` `UNKNOWN_REQUIRES_REVIEW`; `originals_modified = false`; `EXTERNAL_BACKUP_VERIFIED = NO`.
- **Phase D Publication Safety (`FINAL_PUBLICATION_SAFETY_REPORT.json`):** `02d363bfb..HEAD` = **`PASS` (`0` violations)**; `--head` (`240` violations, `BLOCKED`), `d5db916eb..HEAD` (`241`, `BLOCKED`), `eb46ce649..HEAD` (`241`, `BLOCKED`) all map to the **`23` `PENDING_OWNER_DECISION`** entries inside `publication_exceptions.json` (`57` total = `34` `APPROVED_BY_USER` + `23` `PENDING_OWNER_DECISION`).
- **Next Owner Checkpoints:** See [`OWNER_CHECKPOINT_RESOLUTION.md`](OWNER_CHECKPOINT_RESOLUTION.md).
