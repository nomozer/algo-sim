# Product Mission & Output Policy Reconciliation (Finalized Cycle 4)

**Campaign:** `geometry-capability-expansion-cross-session-verified-learning`  
**Worktree:** `.superpowers/worktrees/geometry-model2-development`  
**Branch:** `feat/geometry-model2-development`  
**Status:** Cycle 4 Complete — Two-Tier Mathematical Correctness & Zero-Leakage Gates Passed  

---

## 1. Work Performed Prior to Mid-Campaign Product Direction Correction

1. Cycle 0 completed without mutating tracked product code: reproduced all 14 standard `pytest.ini` failures (13 excluding `test_cat14_freeze_evaluation_candidate_verify`) + 1 opt-in `external_evidence` failure (`manifests/step0_1_reproduced_failures.json`), verified baseline invariants (`DEFAULT_SEARCH_ENGINE="optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE="v5_shipped"`, `be5d09cbf387319c`, `CACHE_VERSION="166"`), reconciled SGCCI evidence (`SGCCI_EVIDENCE_AND_REGRESSION_RECONCILIATION.json`), and imported 95 read-only SS1 Phase 4 records (`manifests/ss1_verified_payload_manifest.json`).

---

## 2. Preserved Work & Unchanged Scope

All Cycles 0–4 artifacts, exact mathematical kernel verification (`Fraction`, `Radical`, Gram `Metric`, L0–L4 uncached replay), D3 scalar applicability discipline (`aux_count == 0`), M0 + Model 2 neuro-symbolic planning, cross-session SS1 provenance isolation, and historical Candidate 166 freeze checks (`11/11 PASS` at `309657d25`) are preserved intact without rollback or Git reset.

---

## 3. Observed Answer-Leakage Audit, Remediation & Output-Policy Tests

### 3.1 Confirmed Leakage Fixed Inside SS2 Ownership (Cycle 1)
- **Root leak site (`state.py:1187` / `graph.py:1005-1032`):** `_friendly_learner_text()` for `GOAL` nodes previously embedded `{safe_ans}` into student-facing strings reaching `PresentationStep.learner_text`, `scene3d.events[*].learner_text`, and `scene3d.formation.steps[*].learner_text`.
- **Remediation:** Removed final target answer disclosure from `GOAL` learner text while preserving internal exact values inside internal verification contexts (`proof_graph`, `plans_agree_with_authority`, oracle checks); added `validate_student_facing_no_answer_leakage(...)` and opt-in `project_student_facing_construction_bundle(...)` in `presentation_adapter.py`.

### 3.2 Empirical Output-Policy & Tier 2 Verification (Cycles 1–4)
| Evaluation Surface | Sample Size | Uncached L0–L4 Replay | Zero Answer Leakage (`valid=True`) | Stripped Bundle Clean | Scalar D3 Fake Aux Count |
|---|---:|---:|---:|---:|---:|
| Cycle 1: 62-Probe + 27-Compat | 72 served | 72 / 72 | 72 / 72 (100%) | 45 / 45 + 27 / 27 | 0 |
| Cycle 3: Quality Pool (`run_gce_cycle3`) | 147 cases / 251 plans | 251 / 251 (100%) | 251 / 251 (100%) | 147 / 147 | 0 |
| Cycle 4: Single-Shot Blind Eval (`Arm 7`) | 98 pos cases / 159 plans | 159 / 159 (100%) | 159 plans, leak_count=0 | True | 0 |
| Dedicated Output-Policy & Gate Test Suites | `test_gce_output_policy_and_no_answer_leakage.py` + `test_gce_acceptance_gates_negative.py` + `test_docs_information_architecture.py` | — | **PASS** (76 targeted tests, exit_code=0) | Checked in unit suite | Enforced in negative tests |

---

## 4. Shared Contract / Outside-SS2-Ownership Leakage Blockers (Coordination Handoff)

Because SS2 execution boundaries strictly prohibit modifying `backend/app/ai/**`, `backend/app/main.py`, and `frontend/**`:
1. **`POST /api/analyze` Wire Payload (`adapter4_route.py`, `main.py`, `integration.py`):** Student-facing HTTP responses still serialize `route_d.answers`, `route_d.answer_exact`, `dynamic_construction.{answer,answers}`, and `alternative_plans[*].{answer,answers}`, currently masked only on the React UI via `tapKetQuaCuoi` / `dapAnAn` (`SimulationWorkspace.tsx:1460`, `scene3d-annotations.ts:931`) and compared client-side in `construction-plan-bundle.ts:98-99`.
2. **Coordinated Integration Action Required:** Adopt `project_student_facing_construction_bundle(...)` in the shared `/api/analyze` serializer when owner opens the coordinated window, replacing client-side `p.answer !== ans0` with server-certified `multiplan_validation.answer_parity_verified: true`.
