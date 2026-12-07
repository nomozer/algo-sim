# CPPFV — Coordinated Integration Handoff (`MAIN + SS1 + SS2`)

**Run ID:** `construction-presentation-policy-final-validation`  
**SS2 Branch / Base Commit:** `feat/geometry-model2-development` (from GCRPQ baseline `7ded6e49400a110c969a763781a678a557bc57a5`)  
**Frozen Research Invariants Preserved:**
- `Rel98`: `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580` (weights `3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca`)
- `operator_contract_hash_v2`: `be5d09cbf387319c`
- `CACHE_VERSION = "166"`, `DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`
- `AXO_VACL_MODE = "off"`, `AUTHORIZED_TRAINING_ROLES = {"admin", "teacher"}`, `STUDENT_TRAINING_ALLOWED = False`

---

## 1. Modified SS2 Candidate Files (`WT-01` Locked Candidate)

- **Backend:**
  - `backend/app/simulation/construction/educational_presentation.py` (`are_texts_paraphrase_or_duplicate`, `normalize_three_tier_step_copy`, sample-grade init titles, separated Cấp 3 witness proofs, `detect_perp_face_altitude_witness` & `detect_dihedral_linear_angle_witness` fixes, 19-check `validate_student_presentation_output` & `validate_official_sample_scene_presentation`)
  - `backend/app/simulation/construction/graph.py` (concise sample-aligned Cấp 1 step wording)
  - `backend/app/simulation/construction/presentation_adapter.py` (DAG multi-goal `MEASURE_GOAL` readout folding without dropping standalone `OBSERVATION` steps, `superseded_math_helper`, `cutting_plane`, `solid_face_plane`, circumsphere helper `hide_after_step`, `reappear_steps`, `active_goal_groups`, cross-goal retirement, grounded dihedral `perpendicular_witness`, uniform 3-tier normalization)
- **Frontend:**
  - `frontend/src/simulations/domains/geometry/scene3d-model.ts` (`reappear_steps`, `lifecycle_reason`, `active_goal_groups`)
  - `frontend/src/simulations/domains/geometry/scene3d-auxiliary.ts` (`auxiliaryHiddenAt` enforcing `superseded_math_helper`, `reappear_steps`, cross-goal retirement with `"given"`/`"free"` guards)
  - `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts` (`COMPLETED_AUXILIARY` early hide, `superseded_math_helper` target filtering, `isParaphraseOrFillerRationale`, `isSubstantiveJustification`, section-trace preservation)
- **Automated Regression Tests:**
  - `backend/tests/test_cppfv_presentation_policy.py`
  - `backend/tests/test_crpf_point_provenance_and_pedagogy.py`
  - `backend/tests/test_gcrpq_generalized_reliability.py`
  - `frontend/src/simulations/domains/geometry/cppfv-lifecycle-and-language.test.ts`

---

## 2. Newly Identified Pre-Integration Defects & Visual Polish Notes (Unpatched Post-Holdout Per §9.3)

1. **`CPPFV_IH_09_SKEW_MULTIPLAN` Step 0 Scanner False Positive (`validate_projected_student_bundle` / `validate_student_facing_no_answer_leakage`):**
   - `presentation_adapter.py:3578-3606` & `3786-3787`: When a target answer matches a given dimension (`q1 = '4a'` and `MQ = 4a`), `ctx_only` regex still matches Step 0 (`action="INIT"`, `pedagogical_category="given"`, `"Dựng hình chữ nhật MNPQ với MN = 3a, MQ = 4a."`), yielding `INTERNAL_HOLDOUT_NOT_PASSED` (`16/17`) despite zero non-given leakage and `prohibited_keys_found = []`. Exclude verbatim given steps / `INIT` premises from `ctx_only` flagging during coordinated integration, add unit test coverage, and re-qualify cleanly.
2. **Minor Frontend/Visual Polish Items (Observed in Step 7 PNG Inspection):**
   - Suppress or refine generic UI fallback subtitles in `scene3d-semantic-policy.ts` (`"Dựng đối tượng từ các điểm và cạnh đã xác định ở các bước trước."` / `"Tiếp tục dựng từ hình đã có ở bước trước."`) when `pedagogical_subtitle` is `None`.
   - Hide the corner badge `(P)` cleanly when its cutting-plane quad is retired on `IH_17` step 6/6.
   - Prefer canonical base-plane label `(ABCD)` over equivalent `(BAC)` in `IH_16` obtuse dihedral step 5/5 subtitle.

---

## 3. Preserved Cross-Session §20 Integration Boundaries

The following boundaries remain explicitly **OPEN** until Owner approval and coordinated `MAIN + SS1 + SS2` integration:
- `OWNER_VISUAL_REVIEW_PENDING`
- `OWNER_INTEGRATION_APPROVAL_PENDING`
- `UI_REDESIGN_DEFERRED_TO_INTEGRATION`
- `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`
- `CANDIDATE_167_CREATED = NO`
- `PRODUCTION_DEPLOYMENT_VERIFIED = NO`
- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`
- Shared C3/C5 contracts (`MAIN + SS1 + SS2`), `MAIN` `/api/analyze` student projection (`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER`), `highlight_geometry` / `MISSING_GOAL` pure-construction support, `TrustedActorContext` + `build_effective_vacl_cache_identity` session wiring, Step Editor exploratory UI policy (`construction-step-edits.ts:110`), `@pytest.mark.postgres` & constrained Linux runtime qualification.
