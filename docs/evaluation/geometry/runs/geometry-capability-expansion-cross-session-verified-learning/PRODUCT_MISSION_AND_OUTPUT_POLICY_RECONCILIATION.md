# Product Mission & Output Policy Reconciliation

**Campaign:** `geometry-capability-expansion-cross-session-verified-learning`  
**Worktree:** `.superpowers/worktrees/geometry-model2-development`  
**Branch:** `feat/geometry-model2-development`  
**Baseline Commit:** `8a31f8b37de1233fee235f04e5524ac64139b9d0`  
**Status Timestamp:** Cycle 0 Intake Complete -> Entering Cycle 1 (Reconciled Prior to Cycle 1 Code Edits)

---

## 1. Work Performed Prior to Mid-Campaign Product Direction Correction

1. **Completed without mutating tracked source code:**
   - Reproduced and classified all 14 standard `pytest.ini` failures (13 excluding `test_cat14_freeze_evaluation_candidate_verify`) plus 1 opt-in `@pytest.mark.external_evidence` failure across all 393 files in `backend/tests/geometry/` into [`manifests/step0_1_reproduced_failures.json`](manifests/step0_1_reproduced_failures.json).
   - Verified baseline git ancestry, product invariants (`DEFAULT_SEARCH_ENGINE="optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE="v5_shipped"`, `operator_contract_hash_v2() == "be5d09cbf387319c"`, `CACHE_VERSION == "166"`, `33` operators / `30` goal enum entries / `29` implemented goal kinds / Shared Registry `geometry-functions/33`), all 23 historical/DCP/AMOCL/SGCCI checkpoints, and self-contained SGCCI archive recovery (`BASELINE_AND_OWNERSHIP_RECEIPT.json`).
   - Audited SGCCI Evidence (`A4–A8` & `H6`: `AMOCL_POST_HOC_SELECTION_IDENTIFIED`, `CONFIDENCE_AWARE_GUIDANCE_NO_REPRODUCIBLE_GAIN`, A7 V2 method-signature conflation, H6 `PROVEN_DEAD_END` bounded-resumption caveat) and imported Session 1 Phase 4 (`e3ff15d1a3e0a75e9a428b9e689d45eabcda70ee`) read-only verified payloads (`manifests/ss1_verified_payload_manifest.json`, `CROSS_SESSION_VERIFIED_KNOWLEDGE_TRANSFER.json`, `GEOMETRY_CAPABILITY_GAP_AND_CLOSURE_MATRIX.json`).
   - Authored [`backend/scripts/run_gce_cycle0_intake_and_audit.py`](../../../../../backend/scripts/run_gce_cycle0_intake_and_audit.py) and [`backend/scripts/run_historical_freeze_verification.py`](../../../../../backend/scripts/run_historical_freeze_verification.py).

---

## 2. Preserved Work & Unchanged Scope

All Cycle 0 artifacts, scripts, exact mathematical verification infrastructure, cross-session read-only knowledge transfer, M0 + Model 2 neuro-symbolic construction planning objectives, D3 construction applicability distinctions, and historical freeze isolation are **preserved in full**. No Git reset, rollback, or campaign restart is required because no tracked product files had been edited yet when the correction arrived.

---

## 3. Source-Verified Output Policy Audit & Answer Leakage Findings

Audited across [`backend/app/simulation/geometry_functions/output_policy.py`](../../../../../backend/app/simulation/geometry_functions/output_policy.py), [`backend/app/ai/adapter4_route.py`](../../../../../backend/app/ai/adapter4_route.py), [`backend/app/simulation/construction/graph.py`](../../../../../backend/app/simulation/construction/graph.py), [`backend/app/simulation/construction/presentation_adapter.py`](../../../../../backend/app/simulation/construction/presentation_adapter.py), [`backend/app/simulation/construction/integration.py`](../../../../../backend/app/simulation/construction/integration.py), [`frontend/src/components/SimulationWorkspace.tsx`](../../../../../frontend/src/components/SimulationWorkspace.tsx), and [`frontend/src/simulations/domains/geometry/scene3d-annotations.ts`](../../../../../frontend/src/simulations/domains/geometry/scene3d-annotations.ts).

### 3.1 How Existing Output Policy Actually Works in Source
- **`output-policy/1`** (`output_policy.py`): enforces exact rational/radical preservation, Niven-theorem degree conversion, and certified integer `ROUND_HALF_UP` rounding for internal verification (`answer_exact[*].output_policy`), without hiding final answers at the wire layer.
- **`FINAL_RESULT` & `dapAnAn`** (`scene3d.py`, `presentation_adapter.py:545`, `SimulationWorkspace.tsx:1460`, `scene3d-annotations.ts:931`):
  - Backend marks target goal readout events with `semantic_kind="FINAL_RESULT"`.
  - Frontend `SimulationWorkspace.tsx:1460` computes `const dapAnAn = useMemo(() => tapKetQuaCuoi(day, hybrid), [day, hybrid])` and passes `hiddenIds` / `hiddenAnswerIds` to `Scene3DExplorer`, filtering `FINAL_RESULT` target quantities out of canvas labels, tooltips, and student entity panels (`hybrid-preview-contract.test.tsx:688-718` confirms no "Xem đáp án" / `data-hybrid-answer` / `data-ann-id` for target answers in rendered HTML).

### 3.2 Confirmed Answer Leakage Inside SS2 Ownership (Fixed in Cycle 1)
- **Leakage Site 1 (`backend/app/simulation/construction/graph.py:1005-1032`, `_friendly_learner_text` for `node.node_type == "GOAL"`):**
  - Previously embedded `safe_ans` directly into student-facing step narration strings such as `"Xác định giá trị đại lượng mục tiêu: {safe_ans}"` and `"Tính góc nhị diện cần tìm và kết luận giá trị: {safe_ans}"`.
  - That string flows directly into `PresentationStep.learner_text`, `scene3d.events[*].learner_text`, `scene3d.events[*].explanation`, and `scene3d.formation.steps[*].learner_text`, leaking final answers inside student-facing construction step explanations!
- **Required Fix (Cycle 1 Step 1.2):**
  1. Remove `safe_ans` / target numerical value disclosure from `_friendly_learner_text()` for `GOAL` nodes in `graph.py`, returning pure geometric observation/verification step narration while keeping internal exact values strictly inside internal verification contexts (`proof_graph`, `plans_agree_with_authority`, `verification_report`).
  2. Add `validate_student_facing_no_answer_leakage(...)` in `presentation_adapter.py` auditing `PresentationStep.learner_text`, `scene3d.events`, `scene3d.formation.steps`, object `label`/`display_label`/`role`, tooltips, and `method_label`.
  3. Add opt-in `project_student_facing_construction_bundle(bundle)` in `presentation_adapter.py` that strips `answer`, `answers`, `unique_answer`, and derived target `FINAL_RESULT` readout numerical `value`/`exact` fields for student-facing API projection without breaking the current compatibility contract relied upon by `integration.py`, `construction-plan-bundle.ts`, and `test_dynamic_analyze_hook.py`.

### 3.3 Shared Contract / Outside-SS2-Ownership Leakage Surfaces (Coordination Handoff Blockers)
Because SS2 execution boundaries prohibit editing `backend/app/ai/**`, `backend/app/main.py`, and `frontend/**`:
- **Finding:** `POST /api/analyze` (`adapter4_route.py`, `main.py`, `integration.py:195-200`) still serializes `route_d.answers`, `route_d.answer_exact`, `scene3d.objects["kq_*"].value`, `envelope.dynamic_construction.{answer,answers}`, and `envelope.alternative_plans[*].{answer,answers}` over the HTTP wire, relying on frontend `dapAnAn` (`SimulationWorkspace.tsx:1460`) to suppress display (`construction-plan-bundle.ts:98-99` also compares `p.answer !== ans0` client-side).
- **Coordination Action:** Documented in Cycle 1 & `SS1_VERIFIED_FEEDBACK_HANDOFF.md` for coordinated shared-contract migration: (a) enforce server-side answer-field stripping on student `/api/analyze` responses (replacing `construction-plan-bundle.ts` client-side `p.answer !== ans0` check with server-certified `multiplan_validation.answer_parity_verified: true`), and (b) separate internal verification endpoints/traces from student-facing response schemas.

---

## 4. Planned Cycle 1–4 Adjustments Under Owner Correction

1. **Cycle 1 (Output-Policy + Capability Expansion):**
   - Close `graph.py:1005-1032` answer leakage, enforce `validate_student_facing_no_answer_leakage`, preserve `FINAL_RESULT`/`dapAnAn` backward compatibility via opt-in `project_student_facing_construction_bundle`, and ensure curved/derived/hosted additions render construction geometry steps (solid + axis -> axial point M -> parallel section plane -> circle section -> radius/axis guides) without revealing derived target answers.
   - Add dedicated regression test suite `backend/tests/geometry/test_gce_output_policy_and_no_answer_leakage.py`.
2. **Cycle 2–3 (Model 2 & Method-Aware Search):**
   - Ensure Model 2 features, policy guidance, and method labels evaluate construction-strategy quality, auxiliary synthesis, prerequisite chains, and search efficiency — never generating direct numerical answers or step-by-step calculation solutions as student text.
3. **Cycle 4 (Two-Tier Acceptance Gates):**
   - Separate **Tier 1 (Mathematical Correctness Gates)** from **Tier 2 (Simulation & Learning-Support Gates)** — explicitly gating zero final-answer/full-solution disclosure, construction applicability, meaningful step ordering, continuity, and existing output-policy regression PASS before committing & running single-shot fresh evaluation.

*(Sections covering observed output-policy test runs, simulation-specific acceptance metrics, and final coordination blockers will be finalized in Cycle 4 upon completion of the empirical evaluation.)*
