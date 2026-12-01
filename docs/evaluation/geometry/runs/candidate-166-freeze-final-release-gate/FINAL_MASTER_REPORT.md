# Candidate 166 Freeze & Controlled Main Release Gate — Final Master Report

- **Generated (UTC):** `2026-12-01T17:50:22Z`
- **Frozen Candidate 166 Commit:** `integration/candidate-165-main` @ `309657d2582f461ac9bc338ef44738702dd2bb8f` (`CACHE_VERSION = 166`)
- **Product Commit / Freeze Target:** `b7a7bfc227678b276673d9de746453327bf09967` / `fa4a8f6dc149917108472c3a13026ebc69abe935`
- **External AI Calls / Credentials Leaked:** `0` / `0`
- **`EXTERNAL_INDEPENDENT_VALIDATION`:** **`NOT_MEASURED`**

## 1. Release & Governance Status Flags

| Flag | Verdict |
|---|---|
| `CANDIDATE_165_PRESERVED` | **`YES`** |
| `CANDIDATE_166_PRESERVED` | **`YES`** |
| `CANDIDATE_166_FROZEN` | **`YES`** |
| `CACHE_IDENTITY_VERIFIED` | **`YES`** |
| `INTEGRATION_FULL_T3_PASS` | **`PASS`** |
| `GEMINI_RUNTIME_REMOVAL_PRESERVED` | **`YES`** |
| `MODEL1_AXOV9_PRESERVED` | **`YES`** |
| `MODEL2_ADAPTIVE_V5_DEFAULT_PRESERVED` | **`YES`** |
| `MINIMAL_MODEL_ARCHIVE_READY` | **`YES`** |
| `PUBLICATION_READY` | **`BLOCKED`** |
| `EXTERNAL_BACKUP_VERIFIED` | **`NO`** |
| `BACKUP_POLICY_RESOLVED` | **`NO`** |
| `MAIN_INTEGRATION_COMPLETE` | **`NO`** |
| `POST_MERGE_FULL_T3_PASS` | **`NOT_EXECUTED`** |
| `VERCEL_DEPLOYMENT_BOUNDARY_RESOLVED` | **`NO`** |
| `REMOTE_MAIN_PUBLISHED` | **`NO`** |
| `SESSION2_BASELINE_READY` | **`PREPARED_PENDING_MAIN_INTEGRATION`** |
| `PRODUCTION_RELEASE_READY` | **`BLOCKED`** |
| `EXTERNAL_INDEPENDENT_VALIDATION` | **`NOT_MEASURED`** |

## 2. Candidate Identity, Hash Reconciliation & Inventory

- **Candidate 165 Preserved:** `archive/prior-EVALUATION_CANDIDATE-165.json` (`commit = 584548dc0b33cc68f8c6612331741ff6a404d80c`, `153` files `f8423d2a749ff48c…`, `CACHE_VERSION = 165`, `--verify-historical` PASS). Git LF (`2635 B`) = `7f6dc8e8df5e4e48be7f3c2e4758b9d0d083d2498cb0e323839c7578c07ba576`; Windows CRLF (`2708 B`) = `10b01657d2d850a00bc132b273976d1d805673accded57afaf1cbb5ce0e0175f`.
- **Candidate 166 Frozen (`EVALUATION_CANDIDATE.json`):** `CACHE_VERSION = "166"`, `161` files `fa81ee0b86a86211…`, `cache_identity.lock.json` `e47b13a2da5acda4…`. **Hash reconciliation (no identity drift):** Git `HEAD` LF (`2635 B`) = `de84f4f9df7bbe12765b9708bda52a402da0745c8bc114049a40f49e17d522d6` vs Windows disk CRLF (`2708 B`, `+73` `\r` bytes via `core.autocrlf`) = `4d488698eab54092713098cc29ddb466df5d963472c46bc361c0a5027b0eb6e3`.
- **Runtime Geometry & Models Preserved:** `29` operators, `20` goal kinds, `14` witness relations, `86` features; Gemini removed (`0` SDK); Model 1 `AxoV9-Q4_K_M` (`73f1484b…`, `396,704,736 B`); Model 2 `Arm_C_Runtime_Adaptive_V5` (`bd190eae…`, `35,804 B`, `first_plan_only=1`, `stall_expansions=24`, `share_operator_results=1`) + `M0` fallback.

## 3. Authoritative Integration Full T3 (F1–F6 on Frozen `309657d25`)

- **F1.1 Backend Pytest:** **`15,934 passed`**, `8 skipped`, `11 deselected`, `13 xfailed`, `0 failed` (`2288.20s`, `exit 0`).
- **F1.2 Postgres Marker (`-m postgres`):** **`10 passed`**, `15,956 deselected`, `0 failed` (`157.94s`, `exit 0`).
- **F1.3 Frontend Vitest:** Initial parallel run `2,379 passed | 1 failed` (`geometry-toolbar-interactions.test.tsx`); clean uncontended rerun **`207/207` files, `2,380/2,380` tests PASSED (`138.26s`, `exit 0`)**.
- **F1.4–F1.6 Build, Demo & Crash Surface:** `tsc -b` (`0`), `vite build` (`10.20s`, `0`), `replay_demo_cases.py` (`5/5 + 1/1`, `0`), `audit_demo_crash_surface.py` (`6/6`, `0`).
- **F2 Playwright Offline E2E:** **`passed = true`** (`0` console/CDN/AI errors, PNG `38,666 B`, PDF `49,452 B`).
- **F3 Postgres 16 Migrations:** **`passed = true`** (`24` tables `e1b4c9d7a2f8`, preserved rows across `c7e3a1f9d2b4 <-> e1b4c9d7a2f8`).
- **F4 Local-Native Runtime & Fallbacks:** **`passed = true`** (zero manual env -> `CACHE_VERSION=166`, `AxoV9`, `Adaptive V5`, `24`-expansion stall fallback, `CHECKSUM_MISMATCH` fail-closed).
- **F5 Comparable Runtime (`32/30/16`):** **Profile B 8/8 PASS** — Windows `p95 = 481.78 / 7518.49 ms`; Linux `axo-backend-c166:model1` `4c/4g --network none` `p95 = 492.84 / 10055.1 ms`, `cgroup` `1356.93 MiB`, `16/16` cache hits.
- **F6 Geometry Regression:** **`passed = true`** (`Prospective-75` `72/75` / `41` multiplan; `S2_48` `34/34+14/14`; `Bridged` `88/89` [`ln_099` skipped], `73/88` solved, `25` multiplan).

## 4. Phase L Publication, Backup, `main` & Vercel Blocker Summary

- **Publication Safety (`FINAL_PUBLICATION_SAFETY_REPORT.json`):** `02d363bfb..HEAD` = **`PASS` (`0` violations)**; `--head` = **`240`** / `d5db916eb..HEAD` = **`241`** / `eb46ce649..HEAD` = **`241`** (`BLOCKED`, `0` unregistered findings). Metadata repaired (`#02` `CANON-PUB-002` `UNKNOWN_REQUIRES_OWNER` / `HISTORY_ONLY`, `#03..#10` `HISTORY_ONLY`); `0` auto-approvals. Split into `22` benign items (`Checkpoint 1A`) + `CANON-PUB-002` (`Checkpoint 1B`) in [`OWNER_RELEASE_DECISION_LEDGER.json`](OWNER_RELEASE_DECISION_LEDGER.json).
- **Minimal Model Archive (`MINIMAL_MODEL_ARCHIVE_MANIFEST.json`):** Source `12.718 GiB` -> unique off-host archive **`5.705 GiB`** (`6,125,747,351 B`), `0` unknown; virtualenv locks complete via `importlib.metadata` (`training/.venv` **`49`** dists `c6dc809e…`, `needle3-venv` **`19`** dists `b48c57d7…`). **`BACKUP_POLICY_RESOLVED = NO`**, **`EXTERNAL_BACKUP_VERIFIED = NO`** (`C3` decoupling proposed).
- **`main` & Vercel (`MAIN_INTEGRATION_REPORT.md`):** Local `main` (`d5db916ebe3b5d919afa616beafeafb4c66497d2`, `0` commits ahead of WT3) holds **`64` dirty items** (`23` modified + `41` untracked); `VERCEL_DEPLOYMENT_RECEIPT.json` confirms `origin/main` auto-deploys frontend `https://hoclieu.tech` while backend VPS is deferred. Next actions await Owner sign-off in [`OWNER_CHECKPOINT_RESOLUTION.md`](OWNER_CHECKPOINT_RESOLUTION.md).
