# SS2 Coordinated Integration Handoff Specification

**Campaign Run ID:** `construction-intelligence-consolidation-educational-simulation-qualification`  
**SS2 Branch / Verified HEAD:** `feat/geometry-model2-development` (`eff8ca2ce9251b12ac9c89b5a2ab8612f6f873e3`)  
**Handoff Scope:** Coordinated Owner + SS1 + Core API/Frontend integration window (strictly post-SS2; ZERO uncoordinated edits to `backend/app/ai/**`, `backend/app/main.py`, `registry.py`, `typed_fact_next.py`, or `frontend/**`).

---

## 1. Selected Research Baseline vs Unchanged Product Defaults

| Component | Product Default (Unchanged in SS2) | SS2 Selected Research Candidate (Manifested) |
|---|---|---|
| Search Engine | `optimized` | `optimized-s2-deep-prereq-certified` (`por_enabled=False`, `reuse_verified_proof_fragments=False`) |
| Model 2 Policy Profile | `v5_shipped` (`bd190eae346bbe7b...`) | `unified_rel98_consolidated` (`efc30dde0009fd61...`, 98D linear, `35` ops / `40` goals) |
| Cache Version | `CACHE_VERSION="166"` (`be5d09cbf387319c`) | Unchanged (`CACHE_VERSION="166"`, `lock_cache_identity.py --verify` PASS) |
| Is Candidate 167? | — | `false` (Candidate 167 deferred until integration + blockers resolved) |

---

## 2. Release Blocker #1: HTTP Student-Facing Answer-Disclosure Remediation (`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER`)

**Status:** **OPEN (outside SS2 write boundary)**. `INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED = false`.  
**Verified SS2 Contract Already Implemented:** [`project_student_facing_construction_bundle`](backend/app/simulation/construction/presentation_adapter.py) and [`validate_projected_student_bundle`](backend/app/simulation/construction/presentation_adapter.py) (`student-construction-bundle/1`).

Required coordinated changes outside SS2 during integration:
1. **`backend/app/ai/adapter4_route.py` (`run_typed_fact_next_v2_route`)**:
   - Keep `KetQuaTuyen.answers` / `answers_exact` / `ProofGraph` intact internally for L0–L4 mathematical oracle checks, logs, and offline verification.
   - Before serializing public `construction_bundle` / `scene3d` student payloads, run `project_student_facing_construction_bundle(bundle)` so every returned plan strips `answer`, `answers`, `answer_exact`, `answers_exact`, `unique_answer`, `step_summary.result` target disclosures, and non-given `quantity` `value`/`exact`/`display_value` fields while preserving server-verified `multiplan_validation.answer_parity_verified`.
2. **`backend/app/main.py` (`POST /api/analyze`)**:
   - Ensure the student-facing JSON response serializer never echoes solved target scalar values (`answers`, `answer_exact`, `ket_qua`) on student endpoints unless an explicit internal verification flag/endpoint is requested for grading/admin harnesses.
3. **`frontend/src/simulations/domains/geometry/construction-plan-bundle.ts`**:
   - Migrate UI multi-plan agreement checks from reading `plan.answer !== ans0` (which will be `undefined` post-stripping) to reading server-verified `bundle.multiplan_validation.answer_parity_verified`.
4. **Coordinated Verification Fixtures:** Use [`fixtures/http_student_projection_fixtures.json`](docs/evaluation/geometry/runs/construction-intelligence-consolidation-educational-simulation-qualification/fixtures/http_student_projection_fixtures.json) in integrated API + frontend tests to assert zero answer leaks end-to-end.

---

## 3. Runtime Blocker #2: Post-Plan-1 `max_plans=3` Latency Regression & Idle Win32 Qualification (`RUNTIME_NON_INFERIORITY_NOT_QUALIFIED`)

**Measured Evidence (Cycle 3):**
- **Docker Linux 4c/4g (`185` unique clusters x `5` rounds, `vm_hwm_mib=81.453 MiB`, `cgroup_memory_peak_mib=108.992 MiB`):**
  - `max_plans=1`: `p95_ratio=0.8609` (`CI95 [0.7305, 1.1365]`), `mean_ratio=1.0055` (`CI95 [0.9059, 1.0996]`), candidate mean `7.391 ms` vs `v5_shipped` `7.351 ms`.
  - `max_plans=3` (all `185` clusters): `p95_ratio=1.1075` (`CI95 [0.8257, 1.7879]`), `mean_ratio=1.2486` (`CI95 [1.0336, 1.5407]`), `+159` more plan slots (`1544` vs `1385`).
  - `max_plans=3` **plan-matched** (`161` clusters): `p95_ratio=0.9915` (`CI95 [0.8404, 1.7498]`), `mean_ratio=1.2482` (`CI95 [1.045, 1.5717]`), driven almost entirely by post-Plan-1 deep-prereq expansion exhaustion (`250` states) on single-plan multi-goal cases: `P75_47_mg_rtri` (`+1329.756 ms`, `1544.501 ms` vs `214.745 ms`) and `P75_46_mg_cuboid` (`+646.990 ms`, `1238.476 ms` vs `591.485 ms`).
- **Win32 M4 Host:** `mean_background_cpu_pct = 16.04%` (`> 15.0%` protocol threshold), `M4_mp1` `p95_ratio=0.7464` (`CI95 [0.6331, 0.9103]`), `M4_mp3` `p95_ratio=0.6618` (`CI95 [0.4457, 1.4072]`) -> `RUNTIME_NON_INFERIORITY_INCONCLUSIVE`.

**Required Pre-Promotion Engineering Action:**
1. Add a bounded Stage-B / post-Plan-1 deep-prerequisite budget cap (or early cutoff when Plan 1 is single-method multi-goal and remaining alternative queue yields zero new theorem families) and re-run Docker Linux 4c/4g (`<= 1.05` `mp=3` CI upper) + idle-host Win32 M4 (`bg_cpu <= 15%`) BEFORE promoting `unified_rel98_consolidated` + `optimized-s2-deep-prereq-certified` to product defaults or Candidate 167.

---

## 4. Shared Contracts `C1–C5` Coordination Matrix (`SHARED_CONTRACT_C1_C5_COORDINATION_REQUIRED`)

Reference fixtures delivered in [`fixtures/shared_contract_c1_c5_fixtures.json`](docs/evaluation/geometry/runs/construction-intelligence-consolidation-educational-simulation-qualification/fixtures/shared_contract_c1_c5_fixtures.json) (`research_contracts_c1_c5.py` remains strictly internal/fail-closed on public Route D until synced):

| Contract | Current SS2 Internal Status | Current Public Bridge Status | Required Coordinated Action (Owner + SS1 + Shared Registry/TypedFactNext) |
|---|---|---|---|
| `C1` Unnamed Curved Solids | Internal witness & measure verified | Fail-closed (`refused` on public bridge & Route D) | Coordinate anonymous curved pose schema in shared `typed_fact_next.py` & `registry.kiem_nguon`. |
| `C2` Standalone Cone / Pyramid Frustums | Derived subsolid supported (`CQ_42..44`); standalone frustum internal helper ready | Fail-closed (`refused`) | Add opt-in `cone_frustum` / `pyramid_frustum` entities to `typed_fact_next.py`, `registry.py`, and similarity checks. |
| `C3` Curved Special Angles & Quantities | Segment/radius/area/volume supported; 30°/45°/60° half-angle helper internal | Fail-closed (`refused` on generic apex angle) | Coordinate `apex_angle` / `generator_angle` schema & exact angle predicates in `registry.py`. |
| `C4` Sphere Pair Tangency & Composite Extensions | Sphere-cone & multi-solid polyhedra supported; pairwise sphere tangency internal | Fail-closed (`refused`) | Add shared pairwise sphere-tangency relation in `registry.py` + `engine.py`. |
| `C5` Source Gate Paren & Conditional Wording | Read-only preserved (`CONT_SA_DAY_PARENS` 46/50 in SS1 vs 45/50 baseline; `CONDITIONAL_CLAUSE` refused) | Fail-closed (`refused`) | Coordinated Source Gate sync in `registry.py`; preserve strict fail-closed refusal on conditional hypotheses. |

---

## 5. Cross-Session SS1 Phase 6 Status

- Verified all **62 / 62** SS1 Phase 6 served payloads (`fixtures/ss1_phase6_62_served_payloads.json`, SS1 read-only live HEAD `cfd1b19bd41dce3f21cef7b534b0f5889118a2c4`) attach cleanly with SS2 Dynamic Construction (`62/62` uncached L0–L4 replay PASS, closure of 5 prior gaps: `dev-ratio-midpoint-area`, `P6_DESC_1`, `P6_DESC_2`, `P6_AXIAL_1`, `P6_AXIAL_2`).
- Synchronize `C1–C5` and HTTP student projection together before any future `CACHE_VERSION` bump (Candidate 167) and full integrated `H-1` / `T3` validation.
