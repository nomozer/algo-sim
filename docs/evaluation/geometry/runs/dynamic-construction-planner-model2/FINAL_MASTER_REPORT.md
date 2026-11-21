# FINAL_MASTER_REPORT — AXO SESSION 2: Dynamic Construction Planner /2 Integration, Verified Construction Graph & Model 2

**Run ID:** `dynamic-construction-planner-model2`  
**Wave ID:** `AXO_SESSION2_DYNAMIC_CONSTRUCTION_PLANNER_MODEL2`  
**Branch:** `feat/dynamic-construction-planner-model2`  
**Base Commit:** `08b40cc3cff9c2a66adec60dfa0b5b3808f82a62`  
**External AI Policy:** `ALLOW_LIVE_AI=0`, `0` live Gemini API calls (`EXTERNAL_INDEPENDENCE = NOT_MEASURED`)  
**Product Flag Defaults:** `AXO_DYNAMIC_CONSTRUCTION_MODE="off"`, `AXO_MODEL2_ADVISOR_MODE="off"`, `HYBRID_ROUTE_MODE="live"` (`CACHE_VERSION = 158`)

---

## 1. Executive Summary

AXO Session 2 integrates the frozen `AXO CONSTRUCTION /2` dynamic planning architecture (`CANDIDATE_V2_FREEZE_SHA256 = 26c9b505fc7796ed9ff6a5c9578701978e92b9c1d6726a8208916a9ea3dca60c`) into a self-contained Docker-safe product package (`backend/app/simulation/construction/`, `13` modules, `0` imports from `backend/experimental/`, `0` `app.ai` imports outside `integration.py`), wires progressive verified multi-plan step presentation into both active frontend entrypoints (`Scene3DExplorer.tsx` and `SimulationWorkspace.tsx` / `AxoWorkspaceV62` via `ConstructionPlanSwitcher.tsx`), resolves all three post-freeze gaps on the `N=60` `/2` holdout (`H17`, `H44`, `HN04`, `HN05`, `HN13`, `HN14`, lifting `53/60 -> 59/60`), clears a cold Class-B prospective benchmark (`48/48`, `34/34` pos + `14/14` neg, `0` overlaps with `/1` & `/2`), and empirically benchmarks five Model 2 advisor candidates (`M0`, `M5`, `M1` `Qwen3-0.6B-Q4_K_M`, `M2` `Qwen2.5-0.5B-Instruct`, `M3` `AxoV9`) on CPU alongside `6/6` fail-closed fault-injection scenarios (`0` altered math answers).

All locked shared contracts (`adapter4_route.py`, `registry.py`, `planner.py`, `engine.py`, `typed_fact_next*.py`, `main.py`, `cache_identity.lock.json`, `EVALUATION_CANDIDATE.json`, `backend/experimental/construction_planner/**`) remain byte-identical (`0` edits), with coordinated future wiring documented in [`SHARED_CONTRACT_CHANGE_PROPOSAL.md`](SHARED_CONTRACT_CHANGE_PROPOSAL.md).

---

## 2. Verification Matrix (Session 2 Gates `G1`–`G15`)

| Gate | Scope | Status | Observed Evidence |
|---|---|---|---|
| `G1` | Baseline `/2` integrity, Docker packaging & patch dry-run audit | **PASS** | [`CONSTRUCTION_V2_BASELINE_INTEGRITY.md`](CONSTRUCTION_V2_BASELINE_INTEGRITY.md): `/2` hash `26c9b505…` exact match; `/1+/2` `34/34` pass at base; Docker image copies `app/`, excludes `experimental/` |
| `G2` | Product package isolation (`backend/app/simulation/construction/`) | **PASS** | [`CONSTRUCTION_V2_INTEGRATION_REPORT.json`](CONSTRUCTION_V2_INTEGRATION_REPORT.json): `13` modules, `0` `experimental` imports, `0` `app.ai` core imports, OpenAPI routes `/api/simulation/construction/plan` & `/step/select` mounted |
| `G3` | Dynamic Construction Graph & `L0`–`L4` + Gram SPD Verifier | **PASS** | [`DYNAMIC_CONSTRUCTION_GRAPH_SPEC.md`](DYNAMIC_CONSTRUCTION_GRAPH_SPEC.md): 2-layer graph (`verified-construction-graph/1`, `presentation-step-graph/1`), `23` operators (`14/23` `/33` mapped), `construction-exact-verifier/2` |
| `G4` | `/2` post-freeze defect closure (`H17`, `H44`, `HN04`, `HN05`, `HN13`, `HN14`) | **PASS (`6/6` fixes; `59/60` on `/2`)** | [`DETERMINISTIC_PLANNER_BASELINE.json`](DETERMINISTIC_PLANNER_BASELINE.json): `exposed_v2 = 59/60` (`44/44` pos, `15/16` neg, `p50=24.84 ms`, `p95=477.168 ms`); single residual `HN11` (`SOURCE_PREMISE_UNREAD`) |
| `G5` | Exposed `/1` parity (`mode="v1"` & strict `mode="v2"`) | **PASS** | [`DETERMINISTIC_PLANNER_BASELINE.json`](DETERMINISTIC_PLANNER_BASELINE.json): `exposed_v1_mode_v1 = 40/40` (`33/33 + 7/7`, `15` multiplan, `p50=20.173 ms`), `exposed_v1_mode_v2 = 37/40` (`D02/D03/D04` `DEGENERATE_CONSTRUCTION`) |
| `G6` | Cold prospective Class-B gate (`N=48`, Model 2 off) | **PASS (`48/48`)** | [`VERIFIED_CONSTRUCTION_STEPS_REPORT.json`](VERIFIED_CONSTRUCTION_STEPS_REPORT.json): `34/34` pos + `14/14` neg, `9` multiplan, `100%` `L0`–`L4`, presentation & answer invariance, `p50=31.521 ms`, `p95=1740.557 ms`, `max=2024.07 ms` |
| `G7` | Scene3D & `SimulationWorkspace` (`AxoWorkspaceV62`) integration | **PASS** | [`SCENE3D_STEP_INTEGRATION_REPORT.md`](SCENE3D_STEP_INTEGRATION_REPORT.md): `190/190` Vitest files (`2,306` tests) + `tsc -b && vite build` (`125` modules in `4.22s`); single `InteractionState`, `0` `selected_id:` leaks |
| `G8` | Real backend-exported multi-plan Scene3D fixtures | **PASS** | `frontend/src/simulations/domains/geometry/__fixtures__/multiplan-scene3d-fixtures.json`: `dist_point_plane` (`2` plans) & `skew_lines` (`3` plans) verified with `hopLeScene3D`, `veKhongGian`, monotonic reveal |
| `G9` | Model 2 Task A (`N=26` states) & Task B (`N=20` multi-plan) benchmark | **PASS** | [`MODEL2_INTEGRATION_REPORT.json`](MODEL2_INTEGRATION_REPORT.json) & [`MODEL2_SELECTION_AND_BENCHMARK.md`](MODEL2_SELECTION_AND_BENCHMARK.md): `M0`, `M5`, `M1`, `M2`, `M3` benchmarked cleanly on i5-11400H CPU |
| `G10` | Model 2 security & fault-injection suite (`6/6` fail-closed) | **PASS (`6/6`)** | All `6` fault scenarios (`MODEL2_TIMEOUT`, `MODEL2_MALFORMED_JSON`, `MODEL2_SECURITY_BOUNDARY_VIOLATION`, `MODEL2_DEPENDENCY_VIOLATION`, `MODEL2_STRATEGY_OUT_OF_SET`, `MODEL2_TRANSPORT_ERROR:ConnectError`) rejected with `0` altered math answers |
| `G11` | `Needle 3` honest status & selection recommendation | **PASS (DISCLOSED)** | `Needle 3 = NOT_FOUND` on disk; `M5_PedagogicalFeatureRanker` (`100%` valid, `100%` rubric, `100%` pref, `<0.02 ms`, `0 MB`) selected for opt-in; SLMs `slm_justifies_default_deployment = false`; default stays `"off"` |
| `G12` | End-to-end API, feature-flag (`off`/`shadow`/`experimental`), & fallback gate | **PASS (`13/13`)** | [`CONSTRUCTION_END_TO_END_ACCEPTANCE.json`](CONSTRUCTION_END_TO_END_ACCEPTANCE.json): `E2E_ACCEPTANCE_PASSED = True`; `off`, `shadow` (`2a√5/5`), `experimental`, failure fallback, API `200`, `5/5` step select, `422` gates |
| `G13` | Locked shared contracts & Session 1 protection | **PASS** | `0` edits to `adapter4_route.py`, `registry.py`, `planner.py`, `engine.py`, `typed_fact_next*.py`, `main.py`, `local_*`, `EVALUATION_CANDIDATE.json`, `cache_identity.lock.json`, `main`, Session 1 worktree |
| `G14` | Cache identity lock & historical candidate freeze integrity | **PASS (WITH DISCLOSED DRIFT)** | `lock_cache_identity.py --verify` PASS (`CACHE_VERSION 158`); `freeze_evaluation_candidate.py --verify-historical --json` PASS (`4978ac01f`, `127` files); `--verify` shows expected `140` vs `127` drift |
| `G15` | Coordinated integration proposals, docs IA, & publication safety | **PASS** | [`SHARED_CONTRACT_CHANGE_PROPOSAL.md`](SHARED_CONTRACT_CHANGE_PROPOSAL.md), updated canonical docs & `CODE_INDEX.md`, verified via `audit_docs_information_architecture.py` & `check_publication_safety.py` |

---

## 3. Deterministic Planner & Verifier Benchmarks (`ALLOW_LIVE_AI=0`)

1. **`exposed_v1_benchmark_mode_v1` (`/1` compatibility mode):** `40 / 40` passed (`33/33` positive, `7/7` negative), `15` multi-plan cases, `all_solved_l0_l4_verified = true`, `all_solved_presentation_valid = true`, `all_multiplan_invariant = true`, `p50 = 20.173 ms`, `p95 = 164.372 ms`, `max = 373.514 ms`.
2. **`exposed_v1_benchmark_mode_v2` (strict segment construction):** `37 / 40` passed (`33/33` positive, `4/7` negative matching `/1` expectation while `D02/D03/D04` classify honestly as `DEGENERATE_CONSTRUCTION`, `p50 = 30.241 ms`, `p95 = 211.952 ms`).
3. **`exposed_v2_holdout` (`/2` `N=60` holdout):** `59 / 60` passed (`44/44` positive, `15/16` negative, `15` multi-plan cases, `p50 = 24.84 ms`, `p95 = 477.168 ms`, `max = 1809.266 ms`). All `6` `/2` post-freeze misses recovered (`H17`, `H44`, `HN04`, `HN05`, `HN13`, `HN14`). Sole residual failure is `HN11_contradictory_conflicting_edge`, which stops in upstream Source Gate (`registry.kiem_nguon`: `SOURCE_PREMISE_UNREAD -> MISSING_PRECONDITION`).
4. **`prospective_s2_benchmark` (cold Class-B `N=48`, SHA-256 `2fae280add5f2191f8e7b7a8c8fe2635e0583c427653710748da0ecfb1a7317d`):** `48 / 48` passed (`34/34` positive, `14/14` negative across `11` categories, `0` overlaps with `/1` & `/2` IDs or texts), `9` multi-plan cases, `100%` `L0`–`L4`, presentation, and answer invariance (`p50 = 31.521 ms`, `p95 = 1740.557 ms`, `max = 2024.07 ms`).

---

## 4. Model 2 CPU Benchmark & Security Gates

Executed offline on Windows 11 (`Intel Core i5-11400H`, `6C/12T`, `15.78 GiB` RAM, `llama.cpp-b12470`, `ALLOW_LIVE_AI=0`) across `Task A = 26` states and `Task B = 20` multi-plan preference instances. Note honestly that during the live `M1`–`M3` run, Session 1's independent `eval_holdout7_4arms.py` also executed `llama-server` on the same host CPU.

| Candidate | Role | Task A Valid / Fallback / Rubric | Task A p50/p95 (ms) | Task B Schema Valid / Pref Align / Inv | Task B p50/p95 (ms) | Peak RSS (MB) |
|---|---|---:|---:|---:|---:|---:|
| `M0_DeterministicBaseline` | deterministic_baseline | `100.0% / 0.0% / 88.5%` | `0.005 / 0.011` | `100.0% / 50.0% / 100.0%` | `0.001 / 0.002` | `0` (in-proc) |
| `M5_PedagogicalFeatureRanker` | feature_ranker_candidate | `100.0% / 0.0% / 100.0%` | `0.004 / 0.008` | `100.0% / 100.0% / 100.0%` | `0.011 / 0.016` | `0` (in-proc) |
| `M1_Qwen3_0.6B_Q4_K_M` | general_compact_slm_candidate | `100.0% / 0.0% / 88.5%` | `2528.08 / 3615.61` | `65.0% / 50.0% / 100.0%` | `2590.80 / 5109.83` | `1388.82` |
| `M2_Qwen2.5_0.5B_Instruct_Q4_K_M` | fast_instruct_slm_candidate | `100.0% / 0.0% / 88.5%` | `1365.64 / 2206.81` | `55.0% / 35.0% / 100.0%` | `3480.47 / 4752.64` | `557.90` |
| `M3_Qwen3_0.6B_AxoV9_Q4_K_M` | negative_control_model1_finetune | `80.8% / 19.2% / 88.5%` | `2263.88 / 2837.16` | `80.0% / 50.0% / 100.0%` | `3625.00 / 4459.24` | `1377.72` |

- **Fault & Security Suite:** `6 / 6` scenarios (`1_timeout_fault`, `2_malformed_json`, `3_forbidden_mutation_override_answer`, `4_skipped_dependency`, `5_out_of_set_strategy_rank`, `6_server_unreachable`) rejected before execution and fell back to `M0` with `0` altered mathematical answers.
- **Selection Verdict:** `AXO_MODEL2_ADVISOR_MODE="off"` remains default; `feature_ranker` (`M5`) is recommended when opt-in advisory assistance is enabled; current sub-1B CPU SLMs do **not** justify default-on deployment (`slm_justifies_default_deployment = false`, `2.2–5.1s` latency + `0.56–1.39 GB` RSS + `20–45%` Task B fallback rate); `Needle 3 = NOT_FOUND`.

---

## 5. Honest Governance & Residual Limitations

1. **Candidate Freeze Status:** `freeze_evaluation_candidate.py --verify-historical --json` passes on `/20` (`4978ac01f`, `127` files, `7bd85b6e2c8719e4…`). Because Session 2 adds `13` product modules under `backend/app/simulation/construction/` (`140` files, tree `7a41aebfc8256ee3…`), `freeze_evaluation_candidate.py --verify` and the historical `/2` `test_cat14_freeze_evaluation_candidate_verify` gate detect expected drift until the post-integration evaluation wave updates `EVALUATION_CANDIDATE.json` per `FREEZE_VERIFICATION_CONTRACT.md`.
2. **Coordinated Integration Deferred:** Wiring `AXO_DYNAMIC_CONSTRUCTION_MODE` & `alternative_plans` into locked `adapter4_route.py` and promoting the remaining `9/23` construction operators into `/33` `registry.py` are deferred cleanly via [`SHARED_CONTRACT_CHANGE_PROPOSAL.md`](SHARED_CONTRACT_CHANGE_PROPOSAL.md).
3. **External Independence:** Cold prospective `N=48` is Class-B synthetic internal (`0` prior text/ID overlaps, `ALLOW_LIVE_AI=0`). Real external textbook/user evaluation and end-to-end live Playwright UI switching across `/api/analyze` (`EXTERNAL_INDEPENDENCE = NOT_MEASURED`) remain deferred until coordinated integration.
