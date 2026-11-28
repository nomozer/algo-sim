# AGENT_HANDOFF_STATE — `production-runtime-default-cutover` (owner decision checkpoint)

Updated: 2026-11-28 21:16 (+07). Read with `AGENT_HANDOFF_RECOVERY.md`. No secrets here.

- **Worktree (WT3):** `D:\Documents\projects\algo-sim\.superpowers\worktrees\simulation-intent-slm-recovery`, branch `feat/axo-coordinated-hybrid-integration`, HEAD after `30a8a7eb2` (plus final decision matrix commit).
- **Python:** `D:\Documents\projects\algo-sim\backend\.venv\Scripts\python.exe`; all runs executed with `ALLOW_LIVE_AI=0`, `GEMINI_API_KEY=""`.
- **Source defaults untouched:** `HYBRID_ROUTE_MODE="live"`, `AXO_DYNAMIC_CONSTRUCTION_MODE="off"`, `AXO_MODEL2_ADVISOR_MODE="off"`, `AXO_CONSTRUCTION_ROUTES="off"`, `CACHE_VERSION="161"`.
- **Active processes / containers:** `0` running Python benchmarks, `0` `llama-server.exe` processes, `0` `wt3-*` Docker containers.

## Completed Offline Phases
- **Phase A & B (`cf0bee6a3`):** `LINUX_MODEL1_RUNTIME_ACCEPTANCE.json` — `p4-t4` (4 vCPU, 4 threads) PASS across 3×188 reps (warm M1 p95 `7518.2 ms`, cold `<=14.81 s`, concurrency `0` 5xx, SIGKILL recovered, mem `1238.8 MiB`, netguard `0`); `p2-t2` (2 vCPU) FAIL (`10566.8 ms > 10 s`, `4/20` 503); `p4-no-model1`, `p4-corrupt-model2`, and `netguard_positive_control` PASS.
- **Phase C (`ad5bb5eff`, `bb771a98e`):** `SEMANTIC_GROUNDING_CLOSURE_REPORT.md` — `70 passed, 1 strict xfailed`; 41-case complete attribution (`0` UNKNOWN facts, pure AxoV9 entity P/R `1.0/1.0`, Rel P/R `0.9929/0.9456`, payload exact `32/41`, full pipeline `41/41` SERVED post-fix).
- **Phase D (`0b8005371`):** `DETERMINACY_INVARIANCE_CERTIFICATE_REPORT.md` — `height-invariance-certificate/2` verified for `IP3NM11`.
- **Phase E (`fc747b246`, `7f610bc34`):** `HTTP_PERFORMANCE_OPTIMIZATION.json` — fixed `re._MAXCACHE=512` thrashing via `_cached_regex.py`; parser HTTP warm miss p95 dropped to `154.61 ms` (Windows) and `144.96 ms` (Linux P4 `DC=off`); Linux P4 M1 warm p95 `4791.06 ms`; `0/188` parity diffs; targeted pytest `122 passed, 1 xfailed`.
- **Phase H–J (`cf220cd82`, `ed06d5110`):** Selection committed BEFORE opening `test4`; one-shot `test4` confirm + Product `P2` + Linux `L` (`62` real `V2_k8` calls on each OS, `0` mismatches); `MODEL2_CONFIRMATORY_EVALUATION.json` -> **Decision C = `BLOCKED`** (keep `AXO_MODEL2_ADVISOR_MODE=off`).
- **Phase G (`30a8a7eb2`):** `DYNAMIC_CONSTRUCTION_DEFAULT_ACCEPTANCE.json` — `133/133` eligible IP-3 attached `EQUIVALENT` across 3 Linux P4 reps (`7` ratio-goal cases skipped per rule), parser/Model 1/`staging-replay` route-independent, Admission/timeout/worker-kill recovery + closed routes (`404`) verified, `+378 ms` Linux / `+463 ms` Windows p95 latency trade-off disclosed -> **Decision B = `READY_WITH_LATENCY_TRADEOFF`**.
- **Phase N (`30a8a7eb2`):** `INTEGRATED_WINDOWS_LINUX_ACCEPTANCE.json` + `results/browser_e2e.json` — all 5 Windows configs, Windows 4-thread mixed workload, Linux `--cpus=4 --network none` real Model 1 + real `V2_k8` Model 2 + `CHECKSUM_MISMATCH` fallback, and `16/16` Playwright Chromium E2E (`0` page errors) PASS (`0` cross-platform mismatches).
- **Phase L & M:** `test_image_extract_role_gate.py` `3 passed, 1 xfailed`; `run_linux_arm.sh` password literal remediated at HEAD; `results/publication_safety_precheck.json` (`4154fbff1..HEAD` `0` violations PASS; `HEAD` `0` unexcepted violations; `336` historical `PENDING_OWNER_DECISION` + 1 pre-takeover blob `32ee88c2` in `05afc3d5d..HEAD`); `DEFAULT_ADOPTION_DECISION_MATRIX.json` written with all 66 §LII status fields.

## Consolidated Owner Decisions Requested
1. Which WT3 source default(s) to activate (`HYBRID_ROUTE_MODE`, `AXO_DYNAMIC_CONSTRUCTION_MODE`, keeping `AXO_MODEL2_ADVISOR_MODE=off` and `AXO_CONSTRUCTION_ROUTES=off`).
2. Authorization to bump `CACHE_VERSION` `161 -> 162`, update `cache_identity.lock.json`, freeze Candidate 162 in a clean detached worktree, run Final Full T3, and write final deliverables (`RESEARCH_REPRODUCIBILITY_REPORT.md`, `FULL_T3_REPORT.json`, `FINAL_MASTER_REPORT.md`, `run.json`, docs/index updates).
3. Authorization (or `NOT_GRANTED`) for the single bounded live Gemini fallback check (`<= 1,000` calls / `<= US$25` per `LOCAL_FIRST_FALLBACK_PREREGISTRATION.md`).
