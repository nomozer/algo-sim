# FINAL INTEGRATION HANDOFF — SS2 CINSL -> Integrated Session

Hồ sơ bàn giao 16 hạng mục bắt buộc (§23) từ chiến dịch **Construction Intelligence & Neuro-Symbolic Learning (`construction-intelligence-neuro-symbolic-learning`, `AXO_SS2_CINSL`)** trên nhánh SS2 sang phiên tích hợp cuối (**Final Integration**). Không tự ý merge `main`, không tự ý nâng `CACHE_VERSION = "167"`, không mở protected `H-1`.

---

## 16 Hạng Mục Bàn Giao (§23)

1. **SS2 source commit:**
   - Baseline trước CINSL: `eb3167909800c0487ab01aae735c22b35e22edf6` (`feat/geometry-model2-development` tại `<worktree_ss2>`).
   - Commit kết thúc CINSL: xem giá trị commit mới nhất trên nhánh `feat/geometry-model2-development` (cùng ngày `2026-12-07`, ghi nhận trong `run.json` & kiểm tra bằng `git log -1`).

2. **Những module thay đổi:**
   - **Đồng bộ Gate A từ `<worktree_sfi>@16cc487159e` (42 tệp tracked + 3 tệp mới):** bao gồm `backend/app/ai/{adapter4_route.py,function_route.py,response_projection.py}`, `backend/app/accounts/policy.py`, `backend/app/main.py`, `backend/app/simulation/construction/{answer_equivalence.py,bridge.py,educational_presentation.py,graph.py,integration.py,operators.py,planner.py,presentation_adapter.py,research_contracts_c1_c5.py,state.py,verifier.py,vacl/edit_bridge.py}`, `backend/app/simulation/geometry_functions/{engine.py,planner.py,registry.py,step_editor.py,typed_fact_next.py,typed_fact_next_bridge.py}`, `backend/app/simulation/step_edit_router.py`, `backend/scripts/export_hybrid_product_integration_corpus.py`, `frontend/src/data/sample-loader.ts`, `frontend/src/simulations/domains/geometry/{construction-plan-bundle.ts,hybrid-preview-adapter.ts,scene3d-auxiliary.ts,scene3d-camera.ts,scene3d-model.ts,scene3d-semantic-policy.ts,scene3d-view.tsx}`, và các test đồng bộ tương ứng (`backend/tests/...`, `frontend/src/.../spiq-unified-visibility.test.ts`).
   - **Phát triển & sửa lỗi gốc mới trong CINSL:**
     - `backend/app/simulation/construction/planner.py` (`SearchBudget.enable_direct_witness_stage_b_cut` + kiểm tra trực quan Stage B)
     - `backend/app/simulation/construction/policy.py` (`mlp_forward` skip path, `validate_policy_artifact`, `REL98_NEURAL_CANDIDATE_POLICY_PATH`/`SHA256`, `MODEL2_POLICY_PROFILES["rel98_neural_candidate"]`, `SEARCH_ENGINES["optimized-s2-cinsl-symbolic"]`)
     - `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-rel98-neural-candidate.json` (artifact opt-in `ResMLP16-Rel98` seed `20261201`)
     - `backend/app/simulation/construction/presentation_adapter.py` (tiền lập chỉ mục transitive `created_ids[*].depends`/`readout_ids[*].depends` chống ẩn sớm `mp_target_1` trên `P75_38`/`P75_39`)
     - `backend/app/simulation/construction/educational_presentation.py` (`not o.get("witness_only")` trong `multi_goal_readout_completeness` sửa `P6_AXIAL_1`)
     - `backend/app/ai/response_projection.py` (loại bỏ `certified_values`/`certified_value`/`_MEASURE_VALUE_KEYS` trong `route_d.relation_certificates[*].RESULT_CERTIFICATE` cho học sinh)
     - Cập nhật chỉ dẫn fixture tại `backend/tests/{test_gaclq_dihedral_boundary.py,test_gaclq_generalized_quality_gate.py,test_gaclq_vacl_and_feedback_qualification.py}` và cập nhật tài liệu `docs/{CURRENT_STATE.md,OPEN_ISSUES.md,CODE_INDEX.md,EVIDENCE_INDEX.md}` cùng hồ sơ run CINSL.

3. **Shared Contract dependencies:**
   - Giữ nguyên hợp đồng liên tầng: `typed-fact-next/2`, `semantic-presentation-contract/1`, `student-construction-bundle/1`, `hybrid-route-d-simulation/4`, `construction-policy-features/5`, `StepEditRequest`/`StepEditResponse` (`axo-step-feedback/1`), `vacl/schema` HMAC `TrustedActorContext` và `build_effective_vacl_cache_identity`.

4. **Operator contract changes:**
   - **Không thay đổi (`0` drift):** `operator_contract_hash() == "a6dd514b48a50638"`, `operator_contract_hash_v2() == "be5d09cbf387319c"`, `33` `OPERATOR_SPECS` / `35` `ALL_OPERATOR_SPECS` / `65` `Registry /33` nguyên vẹn.

5. **Feature contract changes:**
   - **Không đổi schema `construction-policy-features/5` (`98D`):** giữ nguyên `100%` ngữ nghĩa và thứ tự feature vector.
   - Mở rộng tương thích ngược trong `policy.py` (`mlp_forward` & `validate_policy_artifact`) để đọc thêm nhánh bỏ qua tuyến tính `architecture.residual = True` + `weights.w_skip` cho cấu hình opt-in `rel98_neural_candidate`, không ảnh hưởng `Rel98` (`hidden=0`) hay `V5` (`hidden=16, tanh`).

6. **Model 2 candidate (Đề xuất cho Final Integration):**
   - **Chọn Option B (`Rel98 retained`):** khuyến nghị chọn **`unified_rel98_consolidated` (`Rel98` tuyến tính `98D`)** kết hợp engine symbolic **`optimized-s2-cinsl-symbolic`** khi chuyển Candidate `167` ở Final Integration.
   - Bảo toàn `ResMLP16-Rel98` (`rel98_neural_candidate`) ở chế độ nghiên cứu opt-in để đối chứng (do kết quả đối chứng `n=342` chứng minh `ResMLP16` chưa vượt `Rel98_Linear` và lớn hơn `5.37×`).
   - Trong lúc chưa tích hợp Candidate `167`, mặc định nguồn giữ nguyên `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"` và `DEFAULT_SEARCH_ENGINE = "optimized"`.

7. **Model artifact hashes (SHA-256):**
   - **Rel98 Shipped/Unified (`axo-construction-policy-unified-rel98-candidate.json`):** file `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`, weights `3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca` (`11.124 B`).
   - **V5 Shipped Default (`axo-construction-policy-v5.json`):** file `bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb`, weights `cbea582ad711c742fc0fa56333d1e406043749f08a1e493ed340885a74a43f04` (`35.804 B`).
   - **ResMLP16-Rel98 Opt-in (`axo-construction-policy-rel98-neural-candidate.json`):** file `a55232171bb815fd254f83283f3a210b55831e842609909cdbb6947e6a89311e`, weights `2606f51ad0a86a9ed3439344aad511c889fdb38daf8976d9c02bf81f6063b146` (`59.736 B`).
   - **Dữ liệu huấn luyện CINSL (`cinsl_rel98_multipos_dataset.json` tại `<storage_root>`):** `8e22dc8c557607bf78a9bc492767859e38f0b2967da412c4d440881722790e09`.
   - **Active Model 1 trong WT-01 (`qwen3-0.6b-axo-v9-q4_k_m`):** `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35` (không đụng chạm Model 1; lưu ý Final Integration đồng bộ P11 từ SS1/SFI).

8. **Runtime configuration:**
   - Mặc định đóng băng hiện tại: `CACHE_VERSION = "166"`, `HYBRID_ROUTE_MODE = "local-only-scoped"`, `ALLOW_LIVE_AI = "0"`, `DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, `AXO_VACL_MODE = "off"`.
   - Cờ opt-in để kiểm thử CINSL trong tích hợp:
     - `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized-s2-cinsl-symbolic`
     - `AXO_MODEL2_POLICY_PROFILE=rel98_neural_candidate` (hoặc `unified_rel98_consolidated` cho đề xuất Option B).

9. **Teacher Step Editor changes:**
   - Đồng bộ toàn bộ luồng SPIQ/GACLQ (`step_editor.py`, `step_edit_router.py`, `construction-step-edits.ts`).
   - Kiểm chứng live E2E trên cổng `3000`/`18825`: Student không có bút chì và bị chặn HTTP `403`; Teacher sửa sai điểm bị chặn HTTP `422` + banner đỏ tiếng Việt; sửa hợp lệ trả HTTP `200 GEOMETRY_VERIFIED` (`PARTIAL_TOPOLOGICAL_REBUILD`) và lưu bền vững qua reload DB; sửa đổi giả thiết (`SM/SC=1/4`) phân lớp `PREMISE_MUTATING_EXPLORATORY` -> lưu DB `INELIGIBLE_PREMISE_MUTATED` mà UI giữ nguyên cảnh chính thức.

10. **VACL changes:**
    - Kế thừa bản sửa `GACLQ-VACL-BUG-01` (hydrate 6 schema đại lượng, lọc `PHRASING_ONLY_EQUIVALENT`).
    - Đã kiểm định `10/10` lớp phản hồi `J1_01..J1_10` và chạy trọn vẹn chu trình 10 bước offline cô lập (`closed_loop/cycle_run_1`): `6` mẫu `98D` thực tế -> huấn luyện `0.1148s` -> bị cổng an toàn từ chối trung thực -> xác minh rollback & zero-forgetting.
    - Trạng thái mặc định giữ `AXO_VACL_MODE = "off"`, chặn auto-promotion, giữ nguyên thông điệp `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`.

11. **Presentation compatibility:**
    - Đã xử lý triệt để bất đồng bộ giữa `presentation_adapter.py` và `construction_continuity.py` cho phụ thuộc bắc cầu của `created_ids`/`readout_ids` (`P75_38`, `P75_39`).
    - Xử lý bất đồng bộ giữa `presentation_adapter.py` và `educational_presentation.py` cho các `quantity` `witness_only=True` khi chạy `compute_scalar_answer=False` (`P6_AXIAL_1`).
    - Vá lọc đáp số `RESULT_CERTIFICATE` trong `response_projection.py` bảo đảm `student-construction-bundle/1` sạch `0` rò rỉ trên cả đường Route D / mặt cầu ngoại tiếp.

12. **Cache fingerprint impact (cho Candidate 167 ở Final Integration):**
    - `CACHE_VERSION = "166"` không thay đổi trong SS2.
    - Khi tích hợp các thay đổi của `response_projection.py`, `presentation_adapter.py`, `educational_presentation.py`, và đặc biệt nếu kích hoạt mặc định `optimized-s2-cinsl-symbolic` + `unified_rel98_consolidated`, `dynamic_cache_policy_suffix()` đã tự tách khóa theo tên engine & `trained_policy_cache_identity()`, tuy nhiên **bắt buộc nâng chính thức lên `CACHE_VERSION = "167"` tại phiên Final Integration** cùng với bản khóa `lock_cache_identity.py` & `freeze_evaluation_candidate.py`.

13. **Database migration impact:**
    - **Không có thay đổi schema / Alembic migration nào mới** (giữ nguyên chuỗi revision `e1b4c9d7a2f8` / 18 bảng SQLite hiện có trong E2E và PG16 hiện hành).

14. **Regression requirements cho Final Integration:**
    - Kết nối & đồng bộ lại SS1 (Model 1 P11), SS2, SPIQ và Product Security (`WT-MAIN`) trên nhánh tích hợp.
    - Giải quyết `CACHE_VERSION = "167"` + khóa lại `EVALUATION_CANDIDATE.json` và `cache_identity.lock.json`.
    - Chạy **Full Backend T3 + PostgreSQL 16 (`@pytest.mark.postgres`)** + kiểm tra lại `test_svaf_reproduce_verify_and_frozen_baseline` (hiện đang pinning `CPSEQ_EVAL_COMMIT` trước GDCFQ/SPIQ).
    - Khắc phục hoặc đối soát `2` lỗi Vitest tiền-CINSL trên `scene3d-view.tsx` (`phase-b-views.test.tsx:2136` & `class-coverage.test.ts:101`).
    - Chạy lại live E2E + Linux container `4c/4G` qualification; chỉ mở `H-1` sau khi có phê duyệt tường minh của Owner.

15. **Remaining limitations (Trung thực & Đầy đủ):**
    - `PG16 Docker` chưa chạy trên máy hiện tại (`2` test deselected).
    - `Linux 4c/4G` benchmark chưa đo lại cho tổ hợp `P11 + CINSL`.
    - `ln_064` vẫn dừng ở `L0_LOCAL_PARSER: SOURCE_OBJECT_MISMATCH` (Model 1 / parser).
    - `SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL` (`dihedral_angle` có hướng `[0°, 180°]` tù) vẫn fail-closed `UNSUPPORTED_OPERATOR`.
    - `evaluator.py` `H6_zero_answer_disclosure = 0.85` trên các ca `AGCI_*` lịch sử (`0.85` trên cả champion & candidate — không phải hồi quy mới do CINSL, nhưng cần lưu ý nếu chạy lại vòng VACL tự động).
    - `ResMLP16-Rel98` không vượt `Rel98_Linear` và `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`.
    - Protected `H-1` chưa mở (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`); `PRODUCTION_DEPLOYMENT_VERIFIED = NO`.

16. **Rollback path:**
    - **Rollback runtime tức thì (không cần deploy lại):** đặt biến môi trường `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized`, `AXO_MODEL2_POLICY_PROFILE=v5_shipped`, `AXO_VACL_MODE=off` (hoặc `AXO_DYNAMIC_CONSTRUCTION_MODE=off` để chỉ phục vụ Verified Hybrid baseline).
    - **Rollback mã nguồn SS2:** quay về baseline `eb3167909800c0487ab01aae735c22b35e22edf6` (hoặc tạo commit `git revert` trên nhánh tích hợp).
