# GCRPQ — Coordinated Integration Handoff (`MAIN + SS1 + SS2`)

**Run ID:** `generalized-construction-reliability-pedagogical-qualification`  
**SS2 Branch / Commit Base:** `feat/geometry-model2-development` (base `96f940810841467df06950a2bed25a6c2897d6b6`)  
**Frozen Research Invariants Preserved:**
- `Rel98` artifact `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580` (weights `3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca`)
- `CACHE_VERSION = "166"`, `DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`
- `AXO_VACL_MODE = "off"`, `AUTHORIZED_TRAINING_ROLES = {"admin", "teacher"}`, `STUDENT_TRAINING_ALLOWED = False`

---

## 1. SS2 Deliverables & New Findings Ready for Coordinated Integration

1. **Completed SS2 Improvements (Verified on `33/33` Regression + `69/69` Chromium + `101/101` Geometry Vitest):**
   - Regex word-boundary unit inference (`_infer_source_length_unit`, `resolve_effective_display_length_unit`).
   - Exact computation-orphan pruning (`classify_point_necessity`), cone circumsphere bisector witness, interior-foot vs corner dihedral ray witness.
   - Exact rational `coincides_with_solid_face`, `visual_role`, `visibility_lifecycle`, and multi-goal `retired_ids` replacing float plane heuristics in `scene3d-auxiliary.ts`.
   - Runtime 11-check student-presentation validator (`validate_student_presentation_output`, `0.911 ms` median overhead, `14/14` synthetic mutations caught).
   - 5-way Teacher semantic edit classification (`feedback_dataset.py`, `step_edit_router.py`, `vacl/edit_bridge.py`) blocking premise-mutated edits from training (`INELIGIBLE_PREMISE_MUTATED`, full `pending_premise_map` verification).
2. **Newly Identified SS2 Blocker (Disclosed Honestly Without Post-Blind Tuning):**
   - **`REDUNDANT_TRAILING_MEASURE_STEP` on Multi-Goal Cases (`3/14` positive blind cases):** On `GCRPQ_BLIND_04_RTRI_MG_ANGLE_SPHERE`, `GCRPQ_BLIND_08_CUBOID_MG_VOL_DIAG`, and `GCRPQ_BLIND_09_CYL_NUM_NO_ORPHAN`, `kq_goal_1` folds onto `steps[-2]` while `kq_goal_2` stays an unfolded `OBSERVATION` step (`steps[-1]`). Before integrating as PASS, generalize trailing `MEASURE_GOAL` folding across all multiple measurement targets and qualify on a brand-new unseen blind set.
3. **Observed Cross-Layer Frontend Step-Editor Behavior (`construction-step-edits.ts:110`):**
   - `isVerifiedStepEditCommitResponse` strictly requires `d.feedback_status === "GEOMETRY_VERIFIED"`. Consequently, when the Teacher submits a premise-mutating edit (`SM/SA = 1/4`), the backend persists `EXPLORATORY_PREMISE_MUTATED` / `INELIGIBLE_PREMISE_MUTATED` to SQLite (`200 committed`), while the frontend rejects committing the exploratory scene visually and keeps the premise-faithful UI intact. Coordinated integration must explicitly decide whether Teacher UI should allow a visibly labeled "Exploratory (Not Saved for Training)" toggle or keep this strict UI block.

---

## 2. §20 Open Integration & Release Boundaries (Preserved Open)

The following items remain explicitly **OPEN** and are NOT closed by standalone SS2 presentation/qualification checks:

1. **Shared C3/C5 contracts** across SS1, SS2, and `MAIN`.
2. **Construction-only `GoalSpec`** (beyond computational scalar targets).
3. **`highlight_geometry` / `MISSING_GOAL`** pure-construction end-to-end support.
4. **Integrated `/api/analyze`** wiring across full `MAIN + SS1 + SS2`.
5. **Student-safe HTTP output** (`project_student_facing_construction_bundle` at `MAIN` `/api/analyze` boundary; `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` remains open on `MAIN`).
6. **Dynamic construction frontend consumer** alignment across shared `MAIN` workspace flows.
7. **Effective planner/model policy identity** propagation end-to-end.
8. **Dynamic cache identity** (`build_effective_vacl_cache_identity` wired into live router/worker pool).
9. **Production scheduler** under uncontended real production load.
10. **Production Model 2 registry** lifecycle deployment.
11. **PostgreSQL concurrency** (`@pytest.mark.postgres` remains opt-in / excluded by default `pytest.ini`).
12. **Windows/Linux runtime qualification** under constrained CPU/RAM Docker profiles.
13. **Independent `H-1` validation** (`INDEPENDENT_H1_VALIDATED = NOT_MEASURED`).
14. **Actual continual learning effectiveness** (`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`).
15. **Production autonomous learning qualification**.
16. **Integrated live acceptance** (`MAIN + SS1 + SS2` post-merge).
17. **Final product UI refinement** (`UI_REDESIGN_DEFERRED_TO_INTEGRATION`).

**Do NOT treat GCRPQ completion as Axo v1.0 release readiness.** Await Owner visual review and coordinated integration authorization.
