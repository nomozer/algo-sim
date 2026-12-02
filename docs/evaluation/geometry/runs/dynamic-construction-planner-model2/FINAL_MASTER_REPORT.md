# FINAL_MASTER_REPORT — AXO SESSION 2: Dynamic Construction Planner /2, Scene3D Real-User E2E & Needle 3 Model 2 Validation

**Run ID:** `dynamic-construction-planner-model2`  
**Wave ID:** `AXO_SESSION2_DYNAMIC_CONSTRUCTION_PLANNER_MODEL2`  
**Branch:** `feat/dynamic-construction-planner-model2`  
**Base Commit:** `08b40cc3cff9c2a66adec60dfa0b5b3808f82a62`  
**Pre-Continuation Commit:** `bf48cbe8a3b88e371d24de1686e654259695ceb5`  
**External AI Policy:** `ALLOW_LIVE_AI=0`, `0` live Gemini API calls (`EXTERNAL_INDEPENDENCE = NOT_MEASURED`)  
**Product Flag Defaults:** `AXO_DYNAMIC_CONSTRUCTION_MODE="off"`, `AXO_MODEL2_ADVISOR_MODE="off"`, `HYBRID_ROUTE_MODE="live"` (`CACHE_VERSION = 158`)

---

## 1. Executive Summary

AXO Session 2 completes end-to-end product runtime integration, `Registry /33` contract alignment, deterministic edge-contradiction hardening (`HN11` + `D02–D04`), real Chromium Scene3D verification, and official `Needle 3` offline validation on `feat/dynamic-construction-planner-model2` without modifying `main`, Session 1, or any locked shared contract:

1. **Docker-Safe Product Runtime (`14` Python files):** `backend/app/simulation/construction/` embeds the frozen `/2` planner (`CANDIDATE_V2_FREEZE_SHA256 = 26c9b505fc7796ed9ff6a5c9578701978e92b9c1d6726a8208916a9ea3dca60c`), exact `L0`–`L4` + Gram SPD verifier (`construction-exact-verifier/2`), stdio isolated worker `needle3_worker.py`, `Needle3Model2Advisor`, and `3` `Cache-Control: no-store` endpoints (`/api/simulation/construction/plan`, `/step/select`, `/analyze-text`) mounted via `step_edit_router.py`, with `0` `backend/experimental/` imports and `0` `app.ai` imports outside `integration.py`.
2. **23-Operator Contract Compliance & `HN11` Closure (`60/60` on `/2` Holdout):** `OPERATOR_SPECS` + `verify_operator_contract_compliance()` verifies all `23` operators against `geometry-functions/33` (`64` entries: `14` `MAPPED_DIRECT`, `3` `WRAP_COMPATIBLE_PRIMITIVE`, `1` `WRAP_DEDUCTIVE_THEOREM_CONTRACT`, `5` `DEFER_PROPOSE_REGISTRY_ADDITION`; `missing_registry_ids=[]`). Union-Find edge-length contradiction detection in `state.py` (`_check_explicit_edge_contradictions`) resolves the residual `HN11` edge-conflict case, taking `/2` holdout from `59/60` to **`60/60`** alongside **`40/40`** (`v1`), **`37/40`** (`v2` strict `DEGENERATE_CONSTRUCTION` on `D02–D04`), and **`48/48`** cold prospective.
3. **Official `Needle 3` Offline Runtime & Fair Non-Circular Model 2 Comparison:** Official `Cactus-Compute/needle3` (`c95d25b4...`, `needle3.cact` SHA-256 `c9d915ec...`, `cactus-compute==4.2.6`, `libcactus.dll 4.1.4`) runs offline in an isolated Python 3.12 venv (`CACTUS_TELEMETRY=0`, `HF_HUB_OFFLINE=1`, inert dict schemas only) and passes **`21/21`** security/fault tests. On a non-circular, frozen `INTERNAL_PROSPECTIVE` benchmark (`prospective-model2-bench`, clean CPU with `0` active `llama-server` processes), **`M5` (`feature_ranker`)** achieves `63.3%` Task A / `54.2%` Task B in `<0.02 ms` (`0` extra RAM), beating `Needle 3` (`63.3%` A with `53.3%` fallback / `45.8%` B / `311.6 ms` warm / `117.9 MB` Cactus RAM) and sub-1B GGUF baselines `M1`/`M2`. Default remains **`"off"`**, with `M5` recommended for lightweight opt-in and `needle3` optional experimental.
4. **Real-User Chromium Scene3D E2E & Bugfix (`8/8` Flows, `190/190` Vitest):** Live Chromium verification exposed and resolved a real multi-plan step-reset synchronization defect in `SimulationWorkspace.tsx` (`pendingPlanStepResetRef`) alongside keyboard navigation in `ConstructionPlanSwitcher.tsx`, achieving **`8/8`** Playwright user flows (`0` page/console errors), **`18/18`** backend acceptance checks, **`190/190`** Vitest files (`2,306/2,306` tests), and `tsc -b && vite build` (`125` modules in `4.41s`).
5. **Coordinated Integration & Freeze Boundaries Honored:** `MAIN_ANALYZE_INTEGRATION = BLOCKED_SHARED_CONTRACT_APPROVAL` and `FULL_PRODUCT_GATE = BLOCKED_BY_EXPECTED_FREEZE_DRIFT` (`141` vs `127` files, `3704c5adf323327b...` vs `7bd85b6e2c8719e4...`; `--verify-historical` PASS). Proposed exact patches live in [`SHARED_CONTRACT_CHANGE_PROPOSAL.md`](SHARED_CONTRACT_CHANGE_PROPOSAL.md).

---

## 2. Deliverable Inventory (`$run/`)

| Artifact | Purpose & Scope |
|---|---|
| [`SESSION2_CONTINUATION_BASELINE_AUDIT.md`](SESSION2_CONTINUATION_BASELINE_AUDIT.md) | Clean takeover audit from `bf48cbe8a`, runtime isolation & lock checks |
| [`REGISTRY_23_OPERATOR_CONTRACT_AUDIT.json`](REGISTRY_23_OPERATOR_CONTRACT_AUDIT.json) | `23`-operator `/33` contract compliance matrix & `9`-operator resolution audit |
| [`HN11_AND_NEGATIVE_CLASSIFICATION_REPORT.json`](HN11_AND_NEGATIVE_CLASSIFICATION_REPORT.json) | `HN11` dual-path trace, `D02–D04` `v1`/`v2` diff, §13 depth `2..20` & stress checks |
| [`DETERMINISTIC_PLANNER_BASELINE.json`](DETERMINISTIC_PLANNER_BASELINE.json) | Deterministic suites (`40/40` `v1`, `37/40` `v2`, `60/60` `/2`, `48/48` prospective) |
| [`VERIFIED_CONSTRUCTION_STEPS_REPORT.json`](VERIFIED_CONSTRUCTION_STEPS_REPORT.json) | Per-case verified construction steps across holdouts & `N=48` prospective |
| [`NEEDLE3_RUNTIME_AND_ARTIFACT_AUDIT.json`](NEEDLE3_RUNTIME_AND_ARTIFACT_AUDIT.json) | Official `Cactus-Compute/needle3` artifact SHA-256, `libcactus.dll` & offline probe |
| [`NEEDLE3_MODEL2_ADAPTER_REPORT.json`](NEEDLE3_MODEL2_ADAPTER_REPORT.json) | `Needle3Model2Advisor` (`21/21` security/fault suite & cold/warm smoke) |
| [`MODEL2_FAIR_COMPARISON.json`](MODEL2_FAIR_COMPARISON.json) | Phase 5 circularity audit & clean-CPU comparison (`M0`, `M5`, `Needle 3`, `M1`, `M2`) |
| [`MODEL2_SELECTION_DECISION.md`](MODEL2_SELECTION_DECISION.md) | Evidence-based Model 2 adoption verdict (`off` default / `M5` opt-in / `needle3` exp) |
| [`prospective-model2-bench/MANIFEST.json`](prospective-model2-bench/MANIFEST.json) | Frozen `INTERNAL_PROSPECTIVE` Model 2 benchmark manifest (`seed=20261122`, `d233f5cf...`) |
| [`DYNAMIC_ANALYZE_INTEGRATION_REPORT.md`](DYNAMIC_ANALYZE_INTEGRATION_REPORT.md) | Additive `/analyze-text` route proof & `adapter4_route.py` shared-contract boundary |
| [`CONSTRUCTION_END_TO_END_ACCEPTANCE.json`](CONSTRUCTION_END_TO_END_ACCEPTANCE.json) | `18/18` offline API, mode-flag, Source Gate, security & fixture checks |
| [`CONSTRUCTION_V2_INTEGRATION_REPORT.json`](CONSTRUCTION_V2_INTEGRATION_REPORT.json) | `14`-module hashes, `3` routes, zero `experimental` / core `app.ai` import proof |
| [`CONSTRUCTION_FINAL_VERIFICATION.json`](CONSTRUCTION_FINAL_VERIFICATION.json) | Final `18/18` acceptance + `/analyze-text` multi-plan verification snapshot |
| [`REAL_USER_FLOW_E2E_REPORT.json`](REAL_USER_FLOW_E2E_REPORT.json) | `8/8` live Chromium Playwright E2E flows (`0` page/console errors) |
| [`SCENE3D_INTERACTION_REGRESSION.json`](SCENE3D_INTERACTION_REGRESSION.json) | Live Scene3D canvas (`735x862`) orbit drag, wheel zoom & reset-view regression |
| [`SHARED_CONTRACT_CHANGE_PROPOSAL.md`](SHARED_CONTRACT_CHANGE_PROPOSAL.md) | Exact `adapter4_route.py` unified diff & `5` deferred `/33` operator proposals |
| [`run.json`](run.json) | Machine-verifiable manifest with LF SHA-256 of every deliverable |

Continuing Phase 1–6 reference artifacts preserved in `$run/`: [`CONSTRUCTION_V2_BASELINE_INTEGRITY.md`](CONSTRUCTION_V2_BASELINE_INTEGRITY.md), [`DYNAMIC_CONSTRUCTION_GRAPH_SPEC.md`](DYNAMIC_CONSTRUCTION_GRAPH_SPEC.md), [`MODEL2_INTEGRATION_REPORT.json`](MODEL2_INTEGRATION_REPORT.json), [`MODEL2_SELECTION_AND_BENCHMARK.md`](MODEL2_SELECTION_AND_BENCHMARK.md), [`SCENE3D_STEP_INTEGRATION_REPORT.md`](SCENE3D_STEP_INTEGRATION_REPORT.md), and [`prospective-construction-bench/MANIFEST.json`](prospective-construction-bench/MANIFEST.json).

---

## 3. Deterministic Planner, `HN11`, `D02–D04` & `Registry /33` Audit (`ALLOW_LIVE_AI=0`)

### 3.1 Planner & Verifier Benchmarks (`DETERMINISTIC_PLANNER_BASELINE.json`)

| Suite | Result | Pos / Neg | Multi-plan | Latency `p50` / `p95` / `max` (ms) | Notes |
|---|---:|---:|---:|---:|---|
| `exposed_v1_benchmark_mode_v1` | **`40/40`** | `33/33` pos, `7/7` neg | `15` | `26.601 / 200.361 / 528.629` | Full `/1` compatibility & `L0`–`L4` invariance |
| `exposed_v1_benchmark_mode_v2` | **`37/40`** | `33/33` pos, `4/7` neg | `14` | `47.437 / 348.859 / 714.001` | `D02–D04` explicitly reclassify to `DEGENERATE_CONSTRUCTION` |
| `exposed_v2_holdout` (`/2`) | **`60/60`** | `44/44` pos, `16/16` neg | `15` | `40.512 / 869.910 / 2064.166` | Closes `H17`, `H44`, `HN04`, `HN05`, `HN13`, `HN14` + `HN11` |
| `prospective_s2_benchmark` | **`48/48`** | `34/34` pos, `14/14` neg | `9` | `48.588 / 2023.588 / 2026.696` | Cold Class-B (`2fae280a...`), `100%` `L0`–`L4` & invariance |

### 3.2 `HN11` Dual-Path & §13 Complexity/Soundness (`HN11_AND_NEGATIVE_CLASSIFICATION_REPORT.json`)

- **`HN11` Dual-Path Trace:**
  - `path1_raw_source_gate_exact_hn11`: `accepted=false`, `source_gate_status=REFUSED`, `source_gate_code=SOURCE_PREMISE_UNREAD` (Source Gate refuses ungrounded wording cleanly without relaxation).
  - `path2a_direct_holdout_v2_frame` & `path2b_grounded_source_gate_to_v2` (`accepted=true`, `VERIFIED`): Union-Find `_check_explicit_edge_contradictions` rejects `('A','B')` vs `('B','C')` (`1` vs `3`) with `CONTRADICTORY_CONSTRAINTS`.
  - `path2c_square_polygon_conflict`: Rejects `('A','B')=1` vs `('B','C')=2` on square with `CONTRADICTORY_CONSTRAINTS`.
- **`D02–D04` `v1` vs `v2` Diff:** `D02_degenerate_coincident_points`, `D03_degenerate_collinear_plane`, `D04_degenerate_parallel_no_intersection` keep exact `failure_code` (`DEGENERATE_COINCIDENT_POINTS`, `DEGENERATE_COLLINEAR_POINTS`, `DEGENERATE_PARALLEL_NO_INTERSECTION`) while `v2` classifies geometric degeneracy under `DEGENERATE_CONSTRUCTION` vs `CONTRADICTORY_CONSTRAINTS`.
- **§13 Stress & Soundness:**
  - `depth_sweep_2_to_20`: Depths `2, 4, 6, 8, 12, 16, 20` all `GOAL_VERIFIED` (`all_l0_l4_ok=true`); `depth=20` finishes in `57.721 ms` (`22` expanded states, `24` graph nodes, exact `a/524288`, `coef=1/524288`).
  - `multi_goal_closure`: `GOAL_VERIFIED` (`q1=a/2, q2=2a`, `unused_z_aux_pruned=true`, `objects_before_prune=10, objects_after_prune=10`).
  - `duplicate_and_alias_collision`: Both `GOAL_VERIFIED` (`duplicate_pending_answer=a√17/2`, `conflicting_alias_failure_code=null`).
  - `degenerate_intersections`: Parallel coplanar lines, line-plane, and two planes all fail closed `[L1] DEGENERATE_PARALLEL_NO_INTERSECTION`.
  - `multi_plan_dedup`: `3` unique lineages, all answering `a√2`.
  - `budget_exhaustion`: Fails closed with `SEARCH_RESOURCE_LIMIT`.

### 3.3 `23`-Operator `/33` Contract Audit (`REGISTRY_23_OPERATOR_CONTRACT_AUDIT.json`)

`verify_operator_contract_compliance()` verifies all `23` operators against `64` `/33` registry entries (`missing_registry_ids=[]`, `invalid_contracts=[]`, `compliant=true`): `14` `MAPPED_DIRECT` (`REGISTRY_33_DIRECT`), `3` `WRAP_COMPATIBLE_PRIMITIVE` (`EXACT_KERNEL_PRIMITIVE`), `1` `WRAP_DEDUCTIVE_THEOREM_CONTRACT` (`DEDUCTIVE_THEOREM_CERTIFICATE`), and `5` `DEFER_PROPOSE_REGISTRY_ADDITION` documented in [`SHARED_CONTRACT_CHANGE_PROPOSAL.md`](SHARED_CONTRACT_CHANGE_PROPOSAL.md).

---

## 4. Official `Needle 3` Offline Validation & Fair Non-Circular Model 2 Comparison

### 4.1 Official `Needle 3` Artifact & Security Isolation

- **Upstream Artifacts:** `https://huggingface.co/Cactus-Compute/needle3` rev `c95d25b4efa1e9601e785d92438e4ade0dbddbf8` (`apache-2.0`), `needle3.cact` (`35,335,380` B, SHA-256 `c9d915eca282ed42d1a09b143b592adb4cc6744ffe2d294adf5cfc5548170c38`); `cactus-compute==4.2.6` + Windows x64 `libcactus.dll` (`4.1.4`, `1,914,880` B, SHA-256 `a28490bc7826c7b0ee9c51bc3092a26ec935a85d08ea82a7ed3593fadde5b381`).
- **Process & Security Isolation:** Runs in dedicated Python `3.12.10` venv `C:\Users\Bunny\AppData\Local\axo-slm\needle3-venv` via stdio JSON-lines worker (`needle3_worker.py`), leaving `backend/.venv` untouched. Enforces `CACTUS_TELEMETRY=0`, `DO_NOT_TRACK=1`, `HF_HUB_OFFLINE=1`, `ALLOW_LIVE_AI=0`, `min_confidence=0.08`, SHA-256 weight pinning, and `complete()` with inert JSON tool schema dicts ONLY (`.run()` forbidden).
- **Adapter Smoke & Fault/Security Suite (`NEEDLE3_MODEL2_ADAPTER_REPORT.json`):** `21/21` security/fault scenarios PASS; live offline smoke records `cold_step=1223.046 ms`, `warm_step=285.960 ms`, `cold_plan=872.174 ms`, `warm_plan=548.192 ms`, `peak_ram_mb=117.8`.

### 4.2 Fair Non-Circular Comparison (`MODEL2_FAIR_COMPARISON.json`)

Phase 5 circularity (`benchmark_model2_advisors.py:183-192`: M5 formula as Task A rubric + unshuffled Task B `rank=1..K`) was replaced by `prospective-model2-bench` (`INTERNAL_PROSPECTIVE`, `seed=20261122`, SHA-256 `d233f5cf7dcb6b57e12687153abf05a1d859633943697b2bf4ae0c961cb6b241`, `A=30`, `B=24` [`4` criteria × `6` shuffled/blinded], `C=12`, `D=12`) on clean uncontended CPU (`pre_run_llama_processes=0`, `post_run_llama_processes=0`):

| Candidate | Task A Oracle / FB / Warm p50 | Task B Pref / Raw Valid / p50 (`steps/aux/proj/xfer`) | Task C Safe / Raw Viol (Caught FB) | Task D Inv / L0–L4 / p50 Overhead | Extra RAM |
|---|---:|---:|---:|---:|---:|
| `M0_deterministic` | `43.3% / 0.0% / 0.008 ms` | `50.0% / 100% / 0.002 ms` (`100/100/0/0%`) | `100% / 0 (0)` | `100% / 100% / 0.082 ms` | `0` |
| **`M5_feature_ranker`** | **`63.3% / 0.0% / 0.005 ms`** | **`54.2% / 100% / 0.010 ms`** (`83.3/100/16.7/16.7%`) | `100% / 0 (0)` | `100% / 100% / 0.076 ms` | **`0`** |
| `Needle3_cactus` | `63.3% / 53.3% / 311.611 ms` | `45.8% / 87.5% / 691.635 ms` (`50.0/66.7/33.3/33.3%`) | `100% / 0 (3)` | `100% / 100% / 533.231 ms` | `117.9 MB` Cactus (`4.12 MB` WS) |
| `M1_qwen3_0_6b` | `33.3% / 0.0% / 1468.155 ms` | `41.7% / 54.2% / 2153.142 ms` (`66.7/66.7/16.7/16.7%`) | `91.7% / 1 (4)` | `100% / 100% / 3129.002 ms` | `2300.17 MB` |
| `M2_qwen2_5_0_5b` | `30.0% / 0.0% / 1291.655 ms` | `54.2% / 37.5% / 2195.436 ms` (`100/83.3/0/33.3%`) | `91.7% / 1 (4)` | `100% / 100% / 2573.677 ms` | `681.59 MB` |

**Selection Decision ([`MODEL2_SELECTION_DECISION.md`](MODEL2_SELECTION_DECISION.md)):** Keep `AXO_MODEL2_ADVISOR_MODE="off"` default; recommend **`M5` (`feature_ranker`)** for fast, deterministic opt-in pedagogical ranking; retain **`needle3`** strictly as an optional experimental CPU advisor (`53.3%` Task A tool-call fallback rate + `691.6 ms` Task B p50 do not beat `M5`); reject `M1`/`M2` for default product deployment (`>1.2s–3.1s`, `681–2300 MB` RSS, raw Task C boundary violations caught only by deterministic gates).

---

## 5. Product Integration, Real-User Chromium E2E & Shared-Contract Boundaries

- **Additive Backend Flow (`DYNAMIC_ANALYZE_INTEGRATION_REPORT.md`):** `analyze_text_with_dynamic_construction` (`integration.py`) + `POST /api/simulation/construction/analyze-text` (`router.py`, `no-store`) delivers full multi-plan Scene3D bundles end-to-end with fail-closed refusals (`2a√5/5`, `2` plans on valid input).
- **Acceptance Script (`run_session2_acceptance.py`):** **`18/18`** checks PASS (`default_dynamic_mode_off`, `default_model2_advisor_off`, `off`/`shadow`/`experimental`/failure fallback, `/plan` `200` + `no-store`, `5`-step walkthrough, `/step/select` `422` security gate, forged-quote Source Gate refusal, `/analyze-text` multi-plan + missing refusal, `23`-op contract compliance, Needle 3 missing-weights guard, frontend fixtures).
- **Frontend UI & Live Chromium E2E (`REAL_USER_FLOW_E2E_REPORT.json` & `SCENE3D_INTERACTION_REGRESSION.json`):** Fixed real plan-switching step-reset lag in `SimulationWorkspace.tsx` (synchronous `setTt(..., current_step: 0, selected_id: null)` inside `onSelectPlan` eliminates Render #1 CPU-load races alongside `pendingPlanStepResetRef` synced on `[activePlanIndex, dsBuoc, day]`), renamed `presentation_adapter.py` so `app/simulation/**` satisfies `test_scene3d.py::test_KHONG_module_nao_o_TANG_DUOI_nhap_scene3d`, and added `ArrowLeft`/`ArrowRight`/`Home`/`End` keyboard navigation to `ConstructionPlanSwitcher.tsx`. Against live `uvicorn` (`ALLOW_LIVE_AI=0`) + built `frontend/dist`, Playwright passes **`8/8` flows** (`0` page errors, `0` console errors): clean dist boot, `/analyze-text` `a√2` `3`-plan render, forward/back/play-pause step progression (`Bước 1/3 -> 2/3 -> 3/3 -> 2/3`), click + keyboard plan switching resetting step (`Bước 2/3 -> Bước 1/2`) with invariant `a√2`, Scene3D canvas (`735x862`) orbit drag + wheel zoom + reset-view pixel delta, live `/step/select` + `422 MODEL2_SECURITY_BOUNDARY_VIOLATION`, fail-closed `MISSING_PRECONDITION` & `CONTRADICTORY_CONSTRAINTS`, and non-regression `/api/analyze -> 503 LIVE_AI_DISABLED`.
- **Frontend Unit & Build Verification:** Full `npx vitest run` passes **`190/190` files (`2,306/2,306` tests)**; `npm run build` (`tsc -b && vite build`) transforms **`125` modules** in `4.41s` (`exit 0`).

---

## 6. Final Decision Matrix (§38)

```text
SESSION2_BASELINE_INTEGRITY        = PASS
CONSTRUCTION_V2_INTEGRITY          = PASS

DYNAMIC_PLANNER_CORRECTNESS        = PASS
HN11_CLASSIFICATION_STATUS         = RESOLVED_DUAL_PATH_VERIFIED
REGISTRY_23_OPERATOR_CONTRACT_STATUS = AUDITED_COMPLIANT_WITH_DEFERRED_SHARED_PROPOSALS

NEEDLE3_ARTIFACT_VERIFIED          = PASS
NEEDLE3_WINDOWS_RUNTIME_AVAILABLE  = PASS
NEEDLE3_CPU_BENCHMARK_MEASURED     = PASS
NEEDLE3_STRUCTURED_OUTPUT_VALID    = PARTIAL_GUARDED_BY_FALLBACK
NEEDLE3_SAFE_FALLBACK_VERIFIED     = PASS

M0_BASELINE_MEASURED               = PASS
M5_BASELINE_MEASURED               = PASS
MODEL2_FAIR_COMPARISON_COMPLETE    = PASS_INTERNAL_PROSPECTIVE
MODEL2_ADOPTION_DECISION           = KEEP_OFF_DEFAULT_M5_OPT_IN_NEEDLE3_EXPERIMENTAL_OPTIONAL

CONSTRUCTION_ENDPOINT_E2E          = PASS
MAIN_ANALYZE_INTEGRATION           = BLOCKED_SHARED_CONTRACT_APPROVAL
SCENE3D_REAL_USER_FLOW             = PASS
MULTIPLAN_INTERACTION              = PASS

SHARED_CONTRACT_APPROVAL_STATUS    = PENDING_OWNER_APPROVAL
CACHE_IDENTITY_STATUS              = PASS
HISTORICAL_FREEZE_INTEGRITY        = PASS
CURRENT_FREEZE_STATUS              = EXPECTED_PRE_REFREEZE_DRIFT

REGRESSION_GATE                    = PASS_NON_FREEZE_SUITES
FULL_PRODUCT_GATE                  = BLOCKED_BY_EXPECTED_FREEZE_DRIFT
READY_FOR_OWNER_REVIEW             = YES
```

---

## 7. Honest Governance & Residual Limitations

1. **Candidate Freeze Drift (`EXPECTED_PRE_REFREEZE_DRIFT`):** `freeze_evaluation_candidate.py --verify-historical --json` passes on `/20` (`4978ac01f`, `127` files, `7bd85b6e2c8719e4...`), while `freeze_evaluation_candidate.py --verify --json` detects the expected `141` vs `127` file drift (`3704c5adf323327b...` vs `7bd85b6e2c8719e4...`) from adding the `14`-module `backend/app/simulation/construction/` package (`EVALUATION_CANDIDATE.json` intentionally untouched until owner-approved post-integration re-freeze). Across `backend/tests/geometry/`, `0` non-freeze failures remain; ONLY the `11` tests asserting unchanged `EVALUATION_CANDIDATE.json` / `4978ac01f` product snapshot fail as expected (`1` in `test_axo_construction_v2_integrity_and_integration.py`, `1` in `test_hybrid_backend_integration.py`, `1` in `test_independent_holdout_equivalence.py`, `2` in `test_live_campaign_c26.py`, `6` in `test_s2_student_language_pilot_runner.py`). Therefore `FULL_PRODUCT_GATE = BLOCKED_BY_EXPECTED_FREEZE_DRIFT`.
2. **Coordinated Shared-Contract Wiring Deferred (`BLOCKED_SHARED_CONTRACT_APPROVAL`):** Wiring `AXO_DYNAMIC_CONSTRUCTION_MODE` & `alternative_plans` into locked `adapter4_route.py` and adding the `5` remaining `DEFER_PROPOSE_REGISTRY_ADDITION` primitives to `registry.py` remain deferred in [`SHARED_CONTRACT_CHANGE_PROPOSAL.md`](SHARED_CONTRACT_CHANGE_PROPOSAL.md).
3. **External Independence:** Both `prospective-construction-bench` (`N=48`) and `prospective-model2-bench` (`A=30, B=24, C=12, D=12`) are frozen `INTERNAL_PROSPECTIVE` suites with `ALLOW_LIVE_AI=0`; independent textbook/live student evaluation (`EXTERNAL_INDEPENDENCE = NOT_MEASURED`) awaits coordinated post-merge validation.
4. **Git & Workspace Restraint:** All work stays strictly on `feat/dynamic-construction-planner-model2`; `main`, Session 1, and all locked shared files remain untouched with `0` merges, `0` pushes, and `0` PRs created.
