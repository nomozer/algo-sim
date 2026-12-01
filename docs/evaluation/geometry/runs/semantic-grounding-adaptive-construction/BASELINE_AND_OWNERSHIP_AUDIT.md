# Baseline and Ownership Audit (`semantic-grounding-adaptive-construction`)

- **Audit timestamp:** 2026-11-28 (Phase 1)
- **Worktree (WT3):** `D:/Documents/projects/algo-sim/.superpowers/worktrees/simulation-intent-slm-recovery`
- **Branch & HEAD:** `feat/axo-coordinated-hybrid-integration` @ `45d7c674f64bd12aa8c38471c3db52d25f47881e` (working tree clean; no `MERGE_HEAD`, rebase, or cherry-pick state)
- **Merge-base with `main`:** `7a9dc97bce9118127a933b13cddc2d251e9b5dda` (`main` = `origin/main` = `9a729e2c795553905d863462acb827274ffa26fd`, 6 admin/accounts commits ahead in another session; 7 dirty files in main checkout untouched)
- **Other worktrees:** `dynamic-construction-planner-model2` (`00fd025e8`), `model1-text-capability-performance` (`c05c1c886`), `local-first-geometry-understanding` (`38c6efbdb`) — idle and untouched.

## 1. Environment, Artifacts & Integrity Checks

| Check | Result | Observed Value |
|---|---|---|
| `lock_cache_identity.py --verify` | **PASS** | `CACHE_VERSION = 160`, env hash `8cc9e9b206843e0b…` |
| `freeze_evaluation_candidate.py --verify` | **PASS** | `148` files, tree hash `a1c91b584fbedcbf51518a591ed7a0dd4cd778a763c4f73985e0fe662d9e5bf7` |
| `freeze_evaluation_candidate.py --verify-historical --json` | **PASS** | `recorded_commit = 4b8b69b2b0ac81e09d45c35bcbfc99b39414b09d`, `product_commit_sha = 62aaf265dd09c6a7b9deed22f5008f18d1156973`, `148` files |
| `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (size & SHA-256) | **PASS** | `396,704,736` bytes, `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35` |
| `llama.cpp` runtime on disk | **WIN_ONLY** | `%LOCALAPPDATA%/axo-slm/runtime/llama.cpp-b12470-win-cpu-x64` |
| Model 2 Registry (`MODEL2_VERSION_REGISTRY.json`) | **PASS** | `13/13` `file_sha256` exact matches under `%LOCALAPPDATA%/axo-slm/model2-policy/models/` |
| Model 2 Data splits on disk | **PRESENT** | `problems/`: `train, dev, dev2, test, test2, accept3, accept4` (all `EXPOSED`); `datasets/` & `models/` present |
| Host Hardware | **RECORDED** | `Intel(R) Core(TM) i5-11400H @ 2.70GHz`, `16,948,453,376` B (~15.78 GiB) RAM |
| Docker Daemon | **AVAILABLE** | Docker `29.9.2` running (`closure-backend` on `127.0.0.1:8000` & `closure-pg` on `127.0.0.1:47432` from another session — left untouched) |
| External processes left running | **UNTOUCHED** | `vite --port 3000` (`PID 20092`/`19588`), `mcp-remote` (`PID 8500`/`19264`), `closure-*` containers |

## 2. Orphan `llama-server.exe` Cleanup

Nine orphaned `llama-server.exe` processes (`Qwen3-0.6B-AxoV9-Q4_K_M.gguf`, `-c 2048 -t 6 -np 1`) from earlier terminated sessions were verified before termination (`parent_dead` or PID-reused `wsl.exe`) and terminated with `Stop-Process -Force`:

| PID | Port | Working Set (MiB) | Reason Re-Verified Before Kill |
|---:|---:|---:|---|
| `4136` | `61948` | `23.0` | `parent_dead(15940)` |
| `2580` | `56442` | `49.0` | `parent_dead(20156)` |
| `17436` | `59804` | `57.1` | `parent_dead(12280)` |
| `17284` | `58479` | `241.0` | `parent_dead(4764)` |
| `14192` | `62328` | `343.2` | `non_python_parent(10640_wsl.exe)` (orphaned, parent PID reused by Docker/WSL bridge) |
| `16756` | `63671` | `242.7` | `parent_dead(15252)` |
| `5956` | `52838` | `287.5` | `parent_dead(16960)` |
| `7804` | `50653` | `342.9` | `parent_dead(388)` |
| `5812` | `56652` | `337.4` | `parent_dead(21092)` |

- Host free physical RAM recovered from ~`2,045`–`2,205` MiB to **`3,072` MiB**; remaining `llama-server` count = **`0`**.

## 3. Baseline Verification Against Canonical Artifacts

| Claim in Brief (§II–§III) | Status | Verified Source |
|---|---|---|
| WT3 HEAD `45d7c674f`, Full T3 subject `ffb1f9d84`, sync `7a9dc97bc`/`7134b2915`, fixes `7a2aa8411`/`dc7e22b82`/`62aaf265d`/`38cf91953`, `148` files, `CACHE_VERSION 160` | **VERIFIED_FROM_ARTIFACT** (note `main` moved forward independently to `9a729e2c7`) | `git log`, `ACCEPTANCE_SUMMARY.json`, `INTEGRATED_FULL_T3_REPORT.json` |
| Full T3: `15,566 passed, 0 failed` (`8 skipped, 9 deselected, 12 xfailed`), Vitest `196/196` (`2,329/2,329`), Build PASS, Demo `5/5`, Crash surface PASS | **VERIFIED_FROM_ARTIFACT** | `INTEGRATED_FULL_T3_REPORT.json` |
| Model 1: `Qwen3-0.6B-AxoV9-Q4_K_M.gguf`, `396,704,736 B`, SHA-256 `73f1484b…`, `llama.cpp` CPU, 0 retraining | **VERIFIED_FROM_ARTIFACT** | On-disk SHA-256 + `ACCEPTANCE_SUMMARY.json` |
| Text acceptance: first `93/120`, exposed `117/120`, postfix `69/80`, clean `56/65`, student-natural `13/20`, `0` wrong-served, `24/24` neg safe (`40/40` first), `0` external calls; postfix `67/80` parser-served, `8/80` called Model 1 (`2/8` served) | **VERIFIED_FROM_ARTIFACT** | Re-counted from `results/tier_d_http_dyn_off.json`, `postfix_tier_d_http_dyn_off.json`, `exposed_tier_d_http_dyn_off.json`, `LOCAL_MODEL1_IMPROVEMENT_REPORT.md` |
| Latency: parser-only warm p95 `432.1 ms` (postfix), Model 1 warm p95 `16,666.3 ms` (`n=8`), mixed load p95 `26,171.4 ms`, Model 1 `~97%` share, `compact_clause` `1` or `2` (`retry_on_invalid`) calls | **VERIFIED_FROM_ARTIFACT** | `ACCEPTANCE_SUMMARY.json`, `local_slm_extractor.py:4516-4666` |
| Dynamic construction: on/off `160/160`, attached `35/117`, `35/35 EQUIVALENT`, `0 NOT_EQUIVALENT`, `p50=52.8 ms`, `p95=430.1 ms`, browser `8/8`, interaction `8/8` | **VERIFIED_FROM_ARTIFACT** | `ACCEPTANCE_SUMMARY.json`, `results/exposed_tier_d_http_dyn_experimental.json` (note: unattached `125` rows record `dynamic_construction: null`, without skip `reason_code`) |
| Model 2: `axo-construction-policy@v3_s1`, linear ranker (`70` params), `13/13` registry matches, `V3_EXPERIMENTAL_CANDIDATE`, `OPTIMIZED_M0_PREFERRED`, no V4, `MODEL2_NO_INCREMENTAL_PRODUCT_GAIN` | **VERIFIED_FROM_ARTIFACT** | `MODEL2_VERSION_REGISTRY.json`, `MODEL2_FINAL_ADOPTION_DECISION.md`, SHA-256 check |
| Runtime modes: `local-first` calls `route_text_input` (`Parser -> Gemini`, never Model 1); local chain is `local-only-scoped`/`offline-lab`/`local-only-general` (`route_text_input_local_slm`); Dynamic Construction & Model 2 default `off` | **VERIFIED_FROM_ARTIFACT** | `hybrid_offline.py:473-646`, `CURRENT_RUNTIME_ARCHITECTURE_AUDIT.md`, `GEMINI_ROLE_DEPENDENCY_MATRIX.json` |
