# Verified Cross-Session Feedback & Coordination Handoff to SS1 / Owner

**Source Campaign (SS2):** `geometry-capability-expansion-cross-session-verified-learning`  
**SS1 Pinned Reference (Read-Only):** `e3ff15d1a3e0a75e9a428b9e689d45eabcda70ee`  
**Target State:** `COORDINATED_INTEGRATION_DEFERRED_BY_OWNER` — ready for coordinated window when scheduled by Owner.

---

## 1. SS1 Payload Verification & Re-Evaluation Findings

1. **Zero Leakage / 100% Exact Parity:** Imported 95 SS1 Phase 4 records (`69` diagnostic-only, `14` evaluation-protected, `12` training-eligible; `0/9` overlap against all historical SS2 splits). All `45/45` SS2 kernel-served probes and `27/27` cross-compat cases attach Dynamic Construction plans cleanly (`0` remaining `dc_absent_ids`) with `100%` uncached L0–L4 replay.
2. **SS1-Only Source Gate C5 Delta Reproduced:** `CONT_SA_DAY_PARENS_SOURCE_GATE` remains `46/50` in SS1 vs `45/50` in baseline SS2 because `"vuông góc với đáy (ABC)"` parens handling lives in shared `registry.py`, outside SS2 write boundaries.
3. **Training-Eligibility Bottleneck Observed Empirically:** Auditing the `12` `training-eligible` SS1 records showed only `3` polyhedral multi-action groups and `0` curved multi-action groups (the remaining synthetic curved probes are single-action or scalar formula tasks). Generating multi-goal / prerequisite-rich curved problems will materially improve future joint Model 2 policy training once C1–C4 contracts open.

---

## 2. Shared Contract C1–C5 Readiness Summary (`SHARED_CONTRACT_C1_C5_READINESS_MATRIX.json`)

| Contract ID | Internal SS2 Readiness | Public `/api/analyze` Status | Blocking Shared Schema / Coordination Action |
|---|---|---|---|
| `CONTRACT_C1_UNNAMED_CURVED_SOLIDS` | `INTERNAL_RESEARCH_CAPABILITY_READY` | `WAITING_SHARED_CONTRACT` (`2/2` fail-closed on Cohort E) | Joint approval of anonymous curved pose in shared `registry.kiem_nguon` & `typed_fact_next.py` |
| `CONTRACT_C2_STANDALONE_FRUSTUMS` | `SUPPORTED_UNDER_EXISTING_CONTRACT` (derived) / `INTERNAL_RESEARCH_CAPABILITY_READY` (standalone) | `WAITING_SHARED_CONTRACT` (`2/2` fail-closed on Cohort E) | Optional `cone_frustum` / `pyramid_frustum` entity schema in shared `typed_fact_next.py` & `registry.py` |
| `CONTRACT_C3_CURVED_QUANTITIES` | `SUPPORTED_UNDER_EXISTING_CONTRACT` (segments) / `INTERNAL_RESEARCH_CAPABILITY_READY` (special angles) | `WAITING_SHARED_CONTRACT` (`2/2` fail-closed on Cohort E) | Shared `apex_angle` / `generator_angle` predicates in `registry.py` (exact 30°/45°/60° half-angles only) |
| `CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS` | `SUPPORTED_UNDER_EXISTING_CONTRACT` (multi-solid/cone sphere) / `INTERNAL_RESEARCH_CAPABILITY_READY` (sphere tangency) | `WAITING_SHARED_CONTRACT` (`1/1` fail-closed on Cohort E) | Shared composite/tangency predicate contract across `registry.py` & `engine.py` |
| `CONTRACT_C5_SOURCE_GATE_PHRASINGS` | `WAITING_SHARED_CONTRACT` (read-only Source Gate preserved) | `WAITING_SHARED_CONTRACT` (`2/2` `CONDITIONAL_CLAUSE` refused) | Coordinated Source Gate sync for `CONT_SA_DAY_PARENS_SOURCE_GATE`; zero relaxation of `CONDITIONAL_CLAUSE` |

---

## 3. Product-Mission Wire Answer Stripping Coordination Item

- SS2 fixed `state.py` / `graph.py` student-facing step leakage (`0` leaks across Cycle 1–4 audits) and exposed `project_student_facing_construction_bundle(...)` in `presentation_adapter.py`.
- During the coordinated SS1+SS2 integration window, wire `POST /api/analyze` (`adapter4_route.py` / `main.py`) to apply student projection (stripping `answer`, `answers`, `unique_answer`, derived target `value`/`exact`) and update `frontend/src/simulations/domains/geometry/construction-plan-bundle.ts` to rely on `multiplan_validation.answer_parity_verified` instead of `p.answer !== ans0`.
