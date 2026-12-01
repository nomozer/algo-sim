# Gemini Runtime Removal Report (Phases B & C)

- **Campaign:** `local-native-finalization-learned-policy-adoption`
- **Repository:** `.` (WT3 on branch `feat/axo-coordinated-hybrid-integration`, baseline commit `6da4aeb102e5df69a2df8800e71670e9afd71032`, tag `rollback-pre-165-6da4aeb10`)
- **Status Summary:**
  - `ACTIVE_GEMINI_RUNTIME_DEPENDENCIES = 0`
  - `GEMINI_RUNTIME_ROUTES = 0`
  - `GEMINI_API_CALLS = 0`
  - `CLOUD_VISION_RUNTIME_EGRESS = 0`

## 1. Decommissioned Runtime Modules, Transports & Configuration

1. **Deleted Cloud Module:** `backend/app/ai/gemini.py` has been physically deleted. Provider-independent offline helpers were cleanly extracted:
   - `backend/app/ai/skill_loader.py` (`SKILLS_DIR`, `load_skill`, `_skill_cache`)
   - `backend/app/ai/api_budget.py` (`ApiBudget`, `BudgetExceeded`, `BUDGET`, `set_budget`, `MAX_ATTEMPTS`)
2. **Removed Cloud Transports (`backend/app/ai/function_calling.py` & `backend/app/ai/hybrid_offline.py`):**
   - Removed `live_transport` and `ProviderHTTPError` from `backend/app/ai/function_calling.py`; calling `run_ai_function_route(..., transport=None)` raises `LiveAIDisabled` deterministically.
   - Removed `resolve_hybrid_gemini_model`, `_live_provider_transport`, `LiveHybridRun`, `prepare_live_hybrid`, `LocalFirstHybridRun`, `prepare_local_first_hybrid`, `LocalShadowHybridRun`, and `prepare_local_shadow_hybrid` from `backend/app/ai/hybrid_offline.py`.
   - Preserved offline `StagingReplay` (`load_replay_corpus`, `prepare_staging_replay`) strictly marked `extraction_mode = "REPLAY_STAGING_SIMULATED"` and `LocalSlmV9HybridRun` (`prepare_local_slm_v9_hybrid`) with fail-closed `_local_slm_infra_failure` mapping `LocalSlmRuntimeError` to structured HTTP `503`/`504` receipts.
3. **Fail-Closed Route Policy (`backend/app/main.py` & `backend/app/ai/adaptive_input_router.py`):**
   - `HYBRID_ROUTE_MODES` now contains only `("staging-replay", "local-slm", "offline-lab", "local-only-scoped", "local-only-general")`.
   - Default route mode is `local-only-scoped` (`0` cloud calls, `0` cloud keys required).
   - Explicitly configuring `HYBRID_ROUTE_MODE` to `live`, `local-first`, `local-shadow`, or `off` returns HTTP `503` (`Cache-Control: no-store`, `reason_code = "INVALID_HYBRID_ROUTE_MODE"`, `failure_kind = "INFRASTRUCTURE_FAILURE"`).
   - Cloud image ingestion paths (`POST /api/image/extract`, `POST /api/input/prepare` on images without local boundary, `ingest_to_text("image", ...)`) fail closed offline with HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED` or `IngestError`.
   - Fixed pre-existing `AccountRole("admin")` `ValueError` in `main._cong_luot_thu` so admin uploads also fail closed cleanly without HTTP 500.
4. **Health, Diagnostics & Admin Workspace Cleanup (`backend/app/main.py`, `backend/app/accounts/router.py`, `frontend/src/components/AdminWorkspaceView.tsx`, `docker-compose.yml`, `backend/.env.example`):**
   - `/api/health` returns `hasKey = False`, `routeMode = "local-only-scoped"`, `localOnlyMode = True`, and `localSlmModel` without any Gemini key checks.
   - `/api/admin/overview` reports `stats.configuredModelId` from `accounts_router._configured_local_model_id()` (`estimatedCostVnd = None`).
   - `AdminWorkspaceView.tsx`, `docker-compose.yml`, and `backend/.env.example` no longer configure or display Gemini keys or Gemini models in active product UI/config.

## 2. Migrated Offline Evaluation Scripts & Test Suites

All evaluation scripts (`run_paired_route_evaluation.py`, `run_s2_student_language_pilot.py`, `run_hybrid_ab_pilot.py`, `run_nlu_extraction_evaluation.py`, `run_geometry_dev_evaluation.py`, `run_holdout_pilot.py`, `runtime_doctor.py`, `measurement_policy.py`, `provider_health_gate.py`, `wave_counters.py`, `register_nonconvex_polyhedron.py`, `evaluate_unified_input_corpus.py`) and affected backend tests were migrated to use `app.ai.skill_loader`, `app.ai.api_budget`, `staging-replay`, `LocalSlmV9HybridRun`, and `LocalImageOcrBoundary` (`0` production cloud dependencies).

## 3. Automated Verification Results (WT3)

| Check | Command Scope | Outcome |
|---|---|---|
| Full pytest collection | `pytest tests --collect-only -q` | `15828/15837` collected (`9` deselected), **`0` errors** |
| Decommissioning + Batch B geometry | `tests/geometry/{test_gemini_runtime_decommissioning,test_local_first_cutover_completion,test_hybrid_cutover_verification,test_local_first_full_chain_routing,test_paired_live_safe_budget}.py` | **`75 passed, 0 failed`** |
| Batch A runtime & ingestion integration | `test_grounded_vietnamese_understanding`, `test_student_ready_geometry`, `test_ingest`, `test_hybrid_product_integration` + `test_unified_input_20_cases` | **`85 passed`** across 4 suites + **`6 passed`** (`20/20` unified input cases) |
| Offline vision, budget & security suite | `test_gemini`, `test_offline_guard`, `test_api_budget`/`telemetry`, `test_vision_*`, `test_image_extract*`, `test_v28_admin_account`, `test_ai_function_route`, `test_domain_string` | **All migrated suites passed** |
| Frontend Admin & Workspace tests | `npx vitest run src/components/workspace-layout-and-controls.test.tsx` | **`8/8 passed`** |
| AST & static app scan | `test_backend_app_ast_and_source_has_zero_gemini_runtime_imports_or_urls` | **`0` forbidden imports, `0` Google API URLs, `0` key reads** |
