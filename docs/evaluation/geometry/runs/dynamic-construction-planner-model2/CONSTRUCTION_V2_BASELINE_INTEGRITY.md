# Construction /2 Baseline Integrity & Handoff Compatibility (`AXO SESSION 2`)

**Date:** 2026-11-22 · **Worktree:** `.superpowers/worktrees/dynamic-construction-planner-model2` · **Branch:** `feat/dynamic-construction-planner-model2`  
**Baseline HEAD:** `08b40cc3cff9c2a66adec60dfa0b5b3808f82a62` · **`main` HEAD:** `08b40cc3cff9c2a66adec60dfa0b5b3808f82a62` (untouched) · **Session 1 HEAD:** `08b40cc3cff9c2a66adec60dfa0b5b3808f82a62` (untouched)

---

## 1. Frozen Construction /2 Prototype Integrity

| Verification Item | Result | Observed Evidence |
|---|---|---|
| Prototype package (`backend/experimental/construction_planner/`) | **INTACT (`14` `.py` files)** | `compute_candidate_freeze_sha256() == 26c9b505fc7796ed9ff6a5c9578701978e92b9c1d6726a8208916a9ea3dca60c` (`MATCH = True`) |
| Historical Construction `/1` & `/2` tests | **PASS (`34/34`)** | `pytest tests/geometry/test_verified_construction_graph_and_planner.py tests/geometry/test_axo_construction_v2_integrity_and_integration.py -q` -> `34 passed in 14.41s` |
| Product evaluation candidate (`EVALUATION_CANDIDATE.json`) | **PASS (baseline before Session 2 code)** | `freeze_evaluation_candidate.py --verify` (`127 files, 7bd85b6e2c8719e4...`); `--verify-historical --json` (`verdict = PASS`, `recorded_commit = 4978ac01f`) |
| Cache identity lock | **PASS** | `lock_cache_identity.py --verify` (`CACHE_VERSION = 158`, `semantic_environment_hash = f9df4bf0c8bd458a...`) |
| Git working tree cleanliness at start | **CLEAN** | `git status --porcelain=v1 -uall` empty |
| Stray Python / llama.cpp processes | **0** | Only VS Code / IDE Node processes running at startup |

---

## 2. Architecture & Docker Packaging Findings

1. **`PASS_ARTIFACT_ONLY` vs Product Runtime:** Frozen `/2` lives entirely under `backend/experimental/construction_planner/` (`BACKEND_INTEGRATION_READY`), NOT in `backend/app/`.
2. **Dockerfile boundary (`backend/Dockerfile`):** Production image copies `app ./app` and `alembic`, and does **not** copy `experimental/`. Therefore, product runtime integration MUST live in a self-contained Session-2 package under `backend/app/simulation/construction/` with zero imports from `experimental.*`, while keeping `backend/experimental/construction_planner/**` 100% unmodified as historical frozen evidence.
3. **Router & API integration boundary:** `backend/app/main.py` is a locked shared surface, whereas `backend/app/simulation/step_edit_router.py` is Session-2-owned and already mounted in `app.main` under `/api/simulation`. Mounting the new `/api/simulation/construction/*` routes via `step_edit_router.py` exposes controlled opt-in endpoints without mutating `backend/app/main.py` or `CACHE_VERSION`.

---

## 3. Handoff Patch Dry-Run Compatibility Audit (`axo-construction-.../handoff/`)

| Frozen Handoff Patch | `git apply --check` at `08b40cc3c` | Findings & Resolution Strategy |
|---|---|---|
| `backend_adapter4_dynamic_construction_flag.patch` | Exit `0` (raw patch applies syntactically) | **Superseded — DO NOT apply directly:** (1) edits locked shared contract `backend/app/ai/adapter4_route.py` (requires owner approval per §VIII.21); (2) imports `experimental.construction_planner.integration_adapter`, which does not exist in the Docker runtime image (`app`-only). Replaced in Session 2 with self-contained `backend/app/simulation/construction/integration.py` + `SHARED_CONTRACT_CHANGE_PROPOSAL.md`. |
| `frontend_scene3d_multiplan_switcher.patch` | **Exit `1` (CONFLICT at `Scene3DExplorer.tsx:187`)** | **Obsolete context & incomplete mount target:** (1) `/13` removed `phien`, `daiLop`, `daiLopTomTat` props from `Scene3DExplorer.tsx`; (2) `App.tsx` renders `SimulationWorkspace.tsx` (`AxoWorkspaceV62`), so patching `Scene3DExplorer.tsx` alone would not surface multi-plan switching in the active workspace; (3) the old patch lacked bundle validation and UI controls. Rebased cleanly via `construction-plan-bundle.ts` + `ConstructionPlanSwitcher.tsx` + additive optional `alternativePlans` on both `Scene3DExplorer.tsx` and `SimulationWorkspace.tsx`. |

---

## 4. Shared Contracts & Session 1 Protection Register

All of the following remain unmodified (`0` bytes changed) throughout Session 2:
- `backend/app/simulation/geometry_functions/{typed_fact_next.py,typed_fact_next_bridge.py,registry.py,planner.py,engine.py,certificates.py}`
- `backend/app/simulation/geometry/**`, `backend/app/simulation/semantic_program/**`
- `backend/app/ai/{adapter4_route.py,local_geometry_parser.py,slm_verified_normalizer.py,local_slm_extractor.py,local_slm_runtime.py,adaptive_input_router.py,compositional_clause_analysis.py,local_failure_diagnostics.py,hybrid_offline.py}`
- `backend/app/main.py`, `backend/cache_identity.lock.json`, `docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json`
- `backend/experimental/construction_planner/**` and `docs/evaluation/geometry/harness/live-acceptance/**`

Required future changes to locked shared contracts (e.g., wiring `AXO_DYNAMIC_CONSTRUCTION_MODE` into `adapter4_route.py` or registering the 7 deductive operators into `Registry /33`) are documented strictly as proposals in `SHARED_CONTRACT_CHANGE_PROPOSAL.md`.

---

## 5. Available Local Small Models & Hardware Baseline (Verified on Disk)

- **CPU Host:** Intel Core i5-11400H (6 cores / 12 logical processors, 2.69 GHz base), **15.78 GiB RAM**, Windows 11.
- **CPU Runtime (`C:/Users/Bunny/AppData/Local/axo-slm/runtime/llama.cpp-b12470-win-cpu-x64`):** `llama-server.exe` verified present (`25.3 MB` runtime package).
- **Local GGUF Models Verified on Disk (`C:/Users/Bunny/AppData/Local/axo-slm/models/`):**
  - `Qwen3-0.6B-Q4_K_M.gguf` (`378.3 MB`, Apache-2.0)
  - `qwen2.5-0.5b-instruct-q4_k_m.gguf` (`468.6 MB`, Apache-2.0)
  - `Qwen3-0.6B-AxoV7-Q4_K_M.gguf` (`378.3 MB`, Model 1 LoRA)
  - `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (`378.3 MB`, Model 1 LoRA)
- **Needle 3:** Zero model binary or checkpoint on disk (`NOT_FOUND` on host; treated only as an external roadmap concept until an actual model exists).
- **Installed Python packages:** `torch`, `transformers`, `onnxruntime`, `sklearn`, `llama_cpp` are **not** installed in `backend/.venv`; loopback HTTP via `llama-server.exe` (`http.client`) and pure-Python deterministic/feature scoring are available natively with zero extra dependencies.
