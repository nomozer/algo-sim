# Student HTTP Output Integration Specification

- **Campaign:** `coordinated-integration-reliability-closure` (CIRC, Session 2)
- **Status / Release Blocker:** `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` remains **OPEN** (`INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED = false`). CIRC closes the standalone SS2 projection helpers and specifies the exact cross-session HTTP/DB/Frontend cutover; no edits to `MAIN`, `backend/app/main.py`, `backend/app/ai/**`, or `frontend/**` are applied inside CIRC.
- **Product Mission Rule (Mandatory):**
  > Axo is a 3D spatial geometry educational simulation supporting observation, exploration, and student reasoning — **never an automatic problem solver**. Exact Kernel and Verifier may compute exact answers internally for verification parity, but **no student-facing HTTP payload, cache entry, history entry, saved library item, shared link, or frontend bundle may contain exact numeric/symbolic target answers or complete solution disclosures**.

---

## 1. End-to-End Audit of Current HTTP & Persistence Answer Leakage (`MAIN` at `9d8dfa04a` + `SS2`)

Audit across `MAIN` (`9d8dfa04ad608b0ad521978d36d22eaeb785be88`) and `SS2` identifies **six** concrete leakage surfaces across backend, persistence, and frontend consumers:

| # | Layer / File | Exact Observed Behavior | Leakage Mechanism |
|---|---|---|---|
| 1 | `backend/app/simulation/construction/integration.py` (`_hook_work`, `verified_construction_for_served_result`) | Returns `"answer"`, `"answers"`, and un-projected `bundle["plans"]` from `compile_multiplan_scene3d_bundle(...)` (whose `plan_payload` includes `"answer"`, `"answers"`, and full `scene3d`) | Internal verification comparator (`answer_equivalence`) returns verified answers directly in hook dictionary |
| 2 | `backend/app/ai/adapter4_route.py` (`build_adapter4_response`, `_phong_bi`) | Populates `route_d.answers`, `route_d.answer_exact`, `route_d.output_policy`, and forwards `envelope.dynamic_construction` + `envelope.alternative_plans` un-stripped into HTTP response | Both `route_d` metadata and `envelope` construction bundles carry raw answer fields over HTTP |
| 3 | `backend/app/main.py` (`_store_route_d`, `/api/analyze`, `SimulationCache`, `LearningHistoryEntry`) | Serializes full `response` into `SimulationCache.envelope_json` (`166:route-d*`) and saves full `envelope` into `LearningHistoryEntry.envelope_json` | Cached `/api/analyze` hits and History reloads re-serve raw answers even after frontend patches |
| 4 | `backend/app/library/service.py` (`open_saved_simulation`, line ~874+) | Loads `hist.envelope_json` directly from `LearningHistoryEntry` when opening a `personal_history` item and returns `"envelope": envelope` | Old or unprojected envelopes leak stored `route_d.answers`, `dynamic_construction.answers`, `alternative_plans[*].answer` |
| 5 | `backend/app/sharing/snapshot.py` (line ~295+) | Selects `scene3d` from `base_env.get("alternative_plans")`, `base_env.get("scene3d")`, or `client_data.get("scene3d")` and serializes share snapshots | Shared public links can carry computed `kq_*` answer overlays or embedded plan answer metadata if not stripped server-side |
| 6 | Frontend consumers:<br>- `frontend/src/simulations/domains/geometry/construction-plan-bundle.ts`<br>- `frontend/src/simulations/domains/geometry/hybrid-preview-adapter.ts` (`dungHybridView`)<br>- `frontend/src/components/SimulationWorkspace.tsx` | `VerifiedAlternativePlan` requires `answer: string`; `extractValidAlternativePlans` & `validatePlanSwitchInvariant` check `prevPlan.answer !== nextPlan.answer`; `dungHybridView` validates `route_d.answers` & `route_d.answer_exact` against `scene.objects["kq_<id>"]`. (`ConstructionPlanSwitcher.tsx` itself only uses `rank`, `label`, `method_label`, `steps`, `auxiliary_count`.) | Blocking answer fields on backend without updating these two client validators causes frontend runtime validation errors (`answer` missing -> plans rejected) |

---

## 2. Authoritative Server-Side Projection Architecture (`student-construction-bundle/1`)

All SS2 construction projection logic already exists and is standalone-verified in `backend/app/simulation/construction/presentation_adapter.py`:
- `_PROHIBITED_STUDENT_ANSWER_KEYS`: `{"answer", "answers", "answer_exact", "unique_answer", "exact_answer", "final_answer", "goal_answers"}`
- `_strip_prohibited_student_fields_recursive(...)`
- `project_student_facing_construction_bundle(...)` -> emits `student_projection_version = "student-construction-bundle/1"`, `audience = "student"`, `multiplan_validation.answer_parity_verified: bool` across multiple plans, stripped `plans[*]`, student-safe `learner_text`, and no target answers.
- `validate_student_facing_no_answer_leakage(...)` & `validate_projected_student_bundle(...)` -> token- and canonical-form-aware leak detector (`fractions`, `terminating decimals`, `radicals`, `π`, `degrees`) excluding benign given dimensions present in `problem_text`.

### 2.1 Mandatory Nested Strip Matrix (Every Student HTTP Endpoint)

Before **any** response leaves `/api/analyze`, `/api/history/*`, `/api/library/*`, or `/api/sharing/*` for a student or unauthenticated viewer:

1. **Construction Bundle (`envelope.dynamic_construction` & `envelope.alternative_plans`):**
   - Replace raw `compile_multiplan_scene3d_bundle` output at `integration.py` / `adapter4_route.py` with `project_student_facing_construction_bundle(bundle, ...)`.
   - Top-level dynamic construction payload MUST expose ONLY: `status`, `student_projection_version="student-construction-bundle/1"`, `audience="student"`, `multiplan_validation` (`answer_parity_verified`), `plan_count`, `plans`, `search_engine`, `model2_policy_profile` (NO `answer`, NO `answers`, NO `final_answer`, NO `goal_answers`).
   - Each item in `alternative_plans[*]` MUST expose ONLY: `rank`, `label`, `method_label`, `alternative_method_classification`, `auxiliary_count`, `step_count`, `proof_graph_id`, `presentation_step_graph`, `scene3d` (student-sanitized).
2. **`route_d` Envelope Section (`adapter4_route.py` -> `_phong_bi`):**
   - Delete / omit `route_d.answers`, `route_d.answer_exact`, `route_d.exact_answer`, `route_d.final_answer`, `route_d.goal_answers` from all student HTTP payloads.
   - Keep `route_d.status`, `route_d.goals_verified_count` (count only, no values), `route_d.output_policy = "student_guided_simulation_no_answer"`.
3. **Scene3D Measurement Objects (`scene3d.objects` / `formation.steps` / `events`):**
   - Any computed goal measurement object (`kq_<id>`, e.g. distance/angle/volume/area result values or text annotations derived from target computation rather than input premises) MUST NOT embed computed numeric/radical/π target values in `label`, `value`, `text`, or `formula` on student responses (`scene3d-student-presentation-policy.ts` + server-side sanitizer in `presentation_adapter.py`). Structural visual highlight primitives (segment/plane/foot/point geometry coordinates needed for rendering the construction) remain preserved.
   - Multi-goal / scalar learner text MUST pass `validate_student_facing_no_answer_leakage(..., target_answers=..., given_texts=[problem_text])`.
4. **Refusal & Clarification Responses:**
   - Error details (`reason`, `diagnostic`) returned on fail-closed refusals MUST NOT leak computed target numerical answers when partial evaluation ran prior to refusal.

---

## 3. Persistence, Cache & Internal Verification Separation

1. **`SimulationCache` (`main.py`):**
   - Execute `CACHE_VERSION = "166" -> "167"` at coordinated integration (`CACHE_IDENTITY_AND_COMPATIBILITY_MIGRATION_PLAN.md`) so zero cached `166` envelopes are served unprojected.
   - Store **student-projected** responses in student cache keys (never storing internal `answers` inside student-readable cache rows).
2. **`LearningHistoryEntry`, `SavedSimulation` (`library/service.py`), `SharedSimulation` (`sharing/snapshot.py`):**
   - Apply idempotent server-side sanitization helper (`sanitize_student_http_response(payload)`) in read paths (`open_saved_simulation`, history detail retrieval, share snapshot read/publish) so legacy `166` DB records are stripped on read even without destructive backfill.
3. **Internal / Evaluation Parity Channel (Authorization-Gated Only):**
   - Automated tests and internal research harnesses import Kernel (`run_typed_fact_next_v2_route`) and `integration.verified_construction_for_served_result` directly in Python (with `ALLOW_LIVE_AI=0`) or inspect internal comparator receipts.
   - Public `/api/analyze` NEVER accepts an unauthenticated `?include_answers=true` query flag or debug header to reveal answers. Any teacher/evaluation diagnostic endpoint, if ever needed later, must be separate, explicitly role-authenticated, default-off, and bypass student cache.

---

## 4. Minimal Required Cross-Session Diff Specification

### 4.1 `MAIN` Backend (`backend/app/ai/adapter4_route.py`, `main.py`, `library/service.py`, `sharing/snapshot.py`)
1. `adapter4_route.py`:
   - Pass `bundle` through `project_student_facing_construction_bundle(...)` before attaching `alternative_plans` / `dynamic_construction`.
   - Remove `answers` / `answer_exact` from student-facing `route_d` HTTP dictionary; expose `answer_parity_verified: bool`.
   - Strip computed target values from any `kq_*` `scene3d` object fields before HTTP return.
2. `main.py`:
   - Bump `CACHE_VERSION = "167"` (coordinated with `CACHE_IDENTITY_AND_COMPATIBILITY_MIGRATION_PLAN.md`).
   - Run student envelope sanitizer on `/api/history` read responses.
3. `library/service.py` & `sharing/snapshot.py`:
   - Sanitize `hist.envelope_json` on read in `open_saved_simulation` and strip prohibited keys / `kq_*` answer overlays in `create_share_snapshot` / snapshot reader.

### 4.2 `SS2` Hook Boundary (`backend/app/simulation/construction/integration.py`)
- Keep internal return (`answer_equivalence`, `answers`) strictly for internal callers (`verify` / offline tests), and provide `student_http_mode=True` (or dedicated `verified_student_construction_for_served_result(...)`) returning the validated `student-construction-bundle/1` dict only, guaranteeing `_strip_prohibited_student_fields_recursive` + `validate_projected_student_bundle` pass before returning (failing safe to `"DEFERRED"` / no plans if validator ever detects a leak, rather than serving a leaked payload!).

### 4.3 `MAIN` Frontend (`frontend/src/simulations/domains/geometry/`)
1. `construction-plan-bundle.ts`:
   - Remove required `answer: string` from `VerifiedAlternativePlan` (`answer?: never` or omitted completely); add `student_projection_version?: "student-construction-bundle/1"` and `multiplan_validation?: { answer_parity_verified?: boolean }`.
   - Update `extractValidAlternativePlans` so plans without `answer` are accepted when `student_projection_version === "student-construction-bundle/1"` and structural fields (`rank`, `steps`/`presentation_step_graph`, `scene3d`) validate.
   - Update `validatePlanSwitchInvariant(bundle)` to check `bundle.multiplan_validation?.answer_parity_verified !== false` instead of comparing `prevPlan.answer !== nextPlan.answer`.
2. `hybrid-preview-adapter.ts` (`dungHybridView`):
   - Validate rendered `scene3d` against structural object presence, `formation.steps`, and `simulation_goals`, removing dependency on `route_d.answers` / `route_d.answer_exact` and `kq_<id>` numeric equality checks.
3. `ConstructionPlanSwitcher.tsx` & `SimulationWorkspace.tsx`:
   - Zero UI changes required inside `ConstructionPlanSwitcher.tsx` (already displays `rank`, `label`, `method_label`, `auxiliary_count`, `steps` without `answer`); ensure `SimulationWorkspace.tsx` reads `answer_parity_verified` / structural steps only.

---

## 5. Acceptance Fixtures & End-to-End Integration Verification

- Companion fixture pack: `cycle5/fixtures/student_http_projection_fixtures.json` (generated deterministically from SS2 `project_student_facing_construction_bundle` + `validate_projected_student_bundle` over representative single-plan, multi-plan, radical/π-answer, and given-digit-collision cases).
- Mandatory integration test gates (`INTEGRATED_QUALIFICATION_PROTOCOL.json`):
  1. `POST /api/analyze` across positive polyhedron, multi-plan (`P75_70`), and curved axial (`P6_AXIAL_1`) fixtures: HTTP JSON serialized text + recursive key walk MUST contain zero prohibited keys (`_PROHIBITED_STUDENT_ANSWER_KEYS`), zero computed target answer tokens (checked via `_expand_equivalent_answer_forms` against internal oracle answers excluding verbatim given tokens), and valid `student-construction-bundle/1` (`student_projection_version`) with `multiplan_validation.answer_parity_verified === true`.
  2. Cache hit replay (2nd `POST /api/analyze`), `SavedSimulation` open (`library/service.py`), History reload, and Shared link snapshot open (`sharing/snapshot.py`): all MUST pass identical recursive leak checks.
  3. Frontend Vitest (`construction-plan-bundle.test.ts` + `ConstructionPlanSwitcher` switch test): switching between Cách 1 / Cách 2 / Cách 3 succeeds cleanly without `answer` fields present on any plan object.
