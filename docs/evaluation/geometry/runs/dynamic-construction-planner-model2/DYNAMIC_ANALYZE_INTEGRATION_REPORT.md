# DYNAMIC_ANALYZE_INTEGRATION_REPORT — Session 2 Product Route & Boundary Report

**Gate Status:** `MAIN_ANALYZE_INTEGRATION = BLOCKED_SHARED_CONTRACT_APPROVAL`  
**Additive Endpoint Status:** `POST /api/simulation/construction/analyze-text` -> **OPERATIONAL (Session 2 Owned)**  
**Default Flags Unchanged:** `AXO_DYNAMIC_CONSTRUCTION_MODE = "off"`, `AXO_MODEL2_ADVISOR_MODE = "off"`, `HYBRID_ROUTE_MODE = "live"`

---

## 1. Why `POST /api/analyze` Is Intentionally Left Untouched (`BLOCKED_SHARED_CONTRACT_APPROVAL`)

Session 2 governance forbids modifying locked shared files (`backend/app/ai/adapter4_route.py`, `backend/app/main.py`, `backend/cache_identity.lock.json`, `backend/app/simulation/geometry_functions/{registry,planner,engine}.py`). Injecting `alternative_plans` or dynamic planner dispatch directly into `/api/analyze` requires modifying `adapter4_route.py` and bumping `CACHE_VERSION` (`158`).  
Accordingly, direct `/api/analyze` wiring is held cleanly as `BLOCKED_SHARED_CONTRACT_APPROVAL` with an exact line-accurate unified diff ready in `SHARED_CONTRACT_CHANGE_PROPOSAL.md`.

---

## 2. Live End-to-End Flow Through Additive Endpoint & Frontend Pipeline

To enable complete end-to-end verification from raw Vietnamese geometry text through compiled frontend rendering without mutating `/api/analyze`, Session 2 exposes:

`POST /api/simulation/construction/analyze-text`  
Implemented in `backend/app/simulation/construction/integration.py::analyze_text_with_dynamic_construction` and mounted in `backend/app/simulation/construction/router.py` (`Cache-Control: no-store`).

### End-to-End Request/Response Flow
1. **Input Text** (`problem_text`) -> read-only `app.ai.local_geometry_parser.parse_geometry_problem_locally(problem_text)` -> emits `TypedFactNext /2` payload (or fail-closed `422 REFUSED` at `stage="LOCAL_PARSE"`, e.g. unsupported curved solids).
2. **Source Gate** (`app.simulation.construction.bridge.bridge_verified_facts_to_construction_input`) verifies verbatim problem quotes, propositions, and numeric tokens against source text before planning (fail-closed `422 REFUSED` at `stage="SOURCE_GATE"` on ungrounded input).
3. **Dynamic Construction Planner `/2`** (`DynamicConstructionPlanner(mode="v2")`) searches verified DAG constructions (`L0`–`L4` verified via `verify_full_proof_and_scene(..., strict_node_replay=True)`), returning fail-closed `422 REFUSED` (`MISSING_PRECONDITION`, `CONTRADICTORY_CONSTRAINTS`, `DEGENERATE_CONSTRUCTION`, `UNSUPPORTED_OPERATOR`) when underspecified/invalid.
4. **Multi-Plan Scene3D Compiler** (`compile_multiplan_scene3d_bundle`) emits verified Scene3D frames + cumulative step visibility + `alternative_plans`.
5. **Frontend Transport Compatibility:** When `adapter4_route.run_typed_fact_next_v2_route` + `build_adapter4_response` serve the parsed payload, the returned `envelope` (`simulation_id="generic.semantic_program"`, `Cache-Control: no-store`) attaches `alternative_plans` alongside paired `route_d`. `docPhanHoiHybrid()` in `frontend/src/simulations/domains/geometry/hybrid-preview-adapter.ts` validates and spreads `...envelope`, `store.ts::loadEnvelope` commits it cleanly, and `SimulationWorkspace.tsx` mounts `<ConstructionPlanSwitcher>` when `validPlans.length >= 2`, switching `sceneKhung` via click or `ArrowLeft`/`ArrowRight`/`Home`/`End`.

---

## 3. Rollback & Non-Regression Guarantees

- Default runtime behavior of `POST /api/analyze` is completely unchanged (`ALLOW_LIVE_AI=0` -> HTTP `503 LIVE_AI_DISABLED`, `CACHE_VERSION="158"`).
- Switching `AXO_DYNAMIC_CONSTRUCTION_MODE="off"` or removing `step_edit_router.py`'s inclusion of `construction_router` disables all Session 2 endpoints immediately without database or cache side effects.
