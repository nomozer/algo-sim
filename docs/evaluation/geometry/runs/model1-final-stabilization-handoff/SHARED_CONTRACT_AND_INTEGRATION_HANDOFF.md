# Shared Contract & Integration Handoff — SS1 Final Stabilization

- **SS1 Development Subject:** `Arm_H_Stabilized_P11Q5_F3_bounded_fallback_r2_v10` (`p11-r2-mixed-q5_k_m`, `bounded_fallback_r2_v10`, `same_model_bounded`, `p4`, `closure_mode="v9"`, `normalizer_version="v4"`)
- **Commit (pre-commit audit snapshot base):** `4b01d10a128e84d4e82a4e14369783c6d48ab443` on `feat/model1-development-optimization`
- **Preserved Comparator:** `Arm_D_Incumbent_AxoV10R_P8S` (`qwen3-0.6b-axo-v10r-q4_k_m`, `compact_tuple_v10`, `41/41` isolated `IP3-41`)
- **Shared Production Pointer:** `C:\tmp\axo-slm\active_model.json` (`qwen3-0.6b-axo-v9-q4_k_m`) — UNTOUCHED
- **SS2 Brother Worktree:** `feat/geometry-model2-development` @ `7ded6e494` (inspected read-only)

## Contract C1–C5 Invariants Verified
1. **C1 (`WireV2` & Duplicate/Quantity Hardening):** `local_clause_refs_wire.py` rejects duplicate `solid_id`/`section_id` (`WireV2Error`), guards `m-area` against polyhedron targets, supports `multi_section` (`<=2` solids / `<=2` sections), and stops dumping hardcoded `"1","2","3","4","30","45","60","90"` on generic `"vuông"/"góc"/"đều"/"lập phương"` text (`IP3-41` raw hallucinations `13 -> 7`, served `28 -> 29`).
2. **C2 (`Normalizer -> Parser -> SLM` Span Safety):** `VN02..VN21` verified across `10/10` target phrasing fixes & `7/7` minimal-pair negative guards (`0 wrong_served` across all suites). Both offline callers and `/api/analyze` (`hybrid_offline.py:492-493`) pass `closure_mode="v9", normalizer_version="v4"`.
3. **C3 (`Source Gate` Completeness):** `C3` probes passed `5/5` (grounded SERVED + ungrounded vertex/value/edge/goal all fail-closed).
4. **C4 (`Bounded Fallback & Missing-Dim No-Retry`):** `adaptive_input_router.py` excludes `MISSING_DIMENSION` from `_BOUNDED_WIRE_FALLBACK_CODES` and emits `slm_inference_calls`, `wire_fallback_attempted`, `wire_fallback_trigger`, `wire_fallback_recovered`, `wire_fallback_ms`.
5. **C5 (`Simulation-First & J4 Parity`):** `J4` `4/13` served with Scene3D frames + view steps verified; `P12L-CON-04` formally adjudicated mathematically impossible (`SD·PQ = 8a^2 != 0`).

## Open Downstream / Integrated Blockers (Not Owned by SS1 Model 1)
- **F6 (`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER`):** OPEN (`13/24` on `Live-24`, `31/54` on `PostPub-54`). Must strip/project student final answers at `main.py` / SS2 presentation boundary.
- **F1 (`BLK-P12-SS2-MIDPOINT-MISSING-GOAL`):** OPEN in SS2 `7ded6e494` (`COORDINATED_INTEGRATION_HANDOFF.md` §20).
- **F2 (`BLK-P13-REGISTRY-OBLIQUE-PRISM-MATCH`):** OPEN in `registry.py` (`P12L-SLM-10` `QUESTION_LOCAL_GIVEN_UNVERIFIED`).
- **F3 (`BLK-P12-ADAPTER4-PRIME-SECTION-LABEL`):** OPEN in `adapter4_route.py` (`P12L-REC-02` `PREVIEW_RESULT_INVALID`).
- **F5 (`CONTRACT_C1_UNNAMED_CURVED_SOLIDS`):** OPEN in `typed_fact_next` / `bridge` (`P12L-SLM-07`, `P13A-CRV-03/04`).
