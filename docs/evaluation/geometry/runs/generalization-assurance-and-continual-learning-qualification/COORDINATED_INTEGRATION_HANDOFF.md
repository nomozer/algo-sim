# COORDINATED_INTEGRATION_HANDOFF.md — Bàn giao SS2 (`GACLQ`) -> SS1 + MAIN

- **Worktree & Branch:** `<WT-01>` (`feat/geometry-model2-development`)
- **Campaign:** `generalization-assurance-and-continual-learning-qualification` (`AXO_SS2_GACLQ`, `2026-12-07`)
- **Baseline Commit:** `09720a2307698be5920e7f4e20ec5306bee3693e` (SPCSC baseline)
- **Stage-B Locked Product Diff (`git_diff_app_src_sha256`):** `62afd73a284bf0a38bf7018164065f349848299924454d7d8d7578bde465b365`
- **Qualification Verdict:** **`INTERNAL_QUALIFICATION_PASSED`** (`15/15` positive + `2/2` fail-closed negative + `1/1` unsupported boundary across `18` unseen `family_cluster_id`s)
- **SS2 Overall Status:** **`READY_FOR_OWNER_REVIEW_WITH_DOCUMENTED_LIMITS`**
- **Stop State:** **`SESSION2_GENERALIZATION_ASSURANCE_AND_CONTINUAL_LEARNING_REVIEW`**
- **Cross-Worktree Isolation:** `0` touches on `<MAIN>` or `<SS1>`; `0` commits/merges/pushes performed.

---

## 1. Bất biến nghiên cứu & cấu hình runtime được bảo toàn nguyên vẹn

1. **Cache & Runtime Identity (`CACHE_VERSION = "166"`):**
   - `backend/scripts/lock_cache_identity.py --verify` đạt `PASS` (`exit 0`, `e47b13a2da5acda4…`).
   - Không sửa bất kỳ file nào trong danh sách khóa cache của Candidate `166` (`main.py`, `adapter4_route.py`, `local_geometry_parser.py`, `geometry_functions/registry.py`, `geometry_functions/planner.py`, `geometry_functions/engine.py`, `construction/planner.py`, `construction/operators.py`, `construction/verifier.py`, `construction/policy.py`).
2. **Model 2 & Search Engine đóng băng:**
   - `Rel98` (`backend/app/simulation/construction/policy_artifacts/axo-construction-policy-unified-rel98-candidate.json`): SHA-256 `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`, `weights_sha256 = 3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca`.
   - `operator_contract_hash_v2 = be5d09cbf387319c`.
   - `DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`.
3. **Cờ VACL & Phân quyền RBAC mặc định:**
   - `AXO_VACL_MODE = "off"` (`DEFAULT_VACL_MODE = "off"`).
   - `STUDENT_TRAINING_ALLOWED = False`, `AUTHORIZED_TRAINING_ROLES = {"admin", "teacher"}`.
   - Không tạo `CANDIDATE_167` và không kích hoạt tự huấn luyện tự động ở runtime (`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`, `INSUFFICIENT_ELIGIBLE_FEEDBACK`).

---

## 2. Tổng hợp hợp đồng mã sản phẩm SS2 tích lũy + bản sửa GACLQ

### 2.1 Sáu tệp backend được nâng cấp trong GACLQ (đã khóa trước Stage C)

| Tệp (`<WT-01>`) | SHA-256 | Thay đổi tổng quát (`0` hardcode) |
|---|---|---|
| `backend/app/simulation/construction/bridge.py` | `e56b37932f965fad3486d70d7501dd66441cd36723e6c324156dd43b96edc139` | Bổ sung định thức Gram hữu tỷ chính xác `N_AB = <e,e>_G <u_A,u_B>_G - <u_A,e>_G <u_B,e>_G` trong `_fact_to_goal`: câu hỏi góc nhị diện nửa mặt phẳng `[pa, XY, pb]` mặc định hạ về `GoalSpec("dihedral_angle", ...)` (`-> UNSUPPORTED_OPERATOR`) và **chỉ** hạ sang `angle_plane_plane` khi chứng minh được `gee > 0, D_A > 0, D_B > 0, N_AB >= 0` (`[0°, 90°]`), chặn tuyệt đối việc âm thầm biến góc nhị diện tù `120° -> 60°` mà vẫn bảo toàn toàn bộ ca nhọn/vuông `[S, BC, A]`. |
| `backend/app/simulation/construction/presentation_adapter.py` | `ca0aa820b3c761944565a2713f87de127e145d002edfaf254658ddc8e1065fdc` | **FIX-01:** Giữ nguyên các bước suy luận/dựng phân biệt trước đó khi gộp `angle_plane_plane` không qua `op.construct_dihedral_linear_angle`, phát bước `GEOMETRY_CONSTRUCTION` 2 tia độc lập kèm `angle_witness_meta`/`perpendicular_witness`, thu hồi `plane3`/`line3` `construction_helper` đã tiêu thụ (`retired_after_helper_consumed`), và kiểm tra tính phân biệt thực sự giữa các phương án trong `validate_multiplan_switching` (`DISGUISED_DUPLICATE_PLAN`, `MAJOR`, `28/28` ca đa phương án phân biệt `100%`). **FIX-03:** Mở rộng `_build_answer_leak_scanner` & `validate_projected_student_bundle` phủ toàn bộ `pedagogical_subtitle`, `justification_text`, `overlays`/`annotations`/`badges`, `semantic_presentation_contract` và các dạng đại số giao hoán/nhóm căn thức/pi (`√3a/2`, `(a√3)/2`, `(4/3)πa³`). |
| `backend/app/simulation/construction/graph.py` | `bebf716a4adc95a6980c6bd97fd6ad4d9567108b1d9499b18608409d3fd920f4` | **FIX-02:** Chuẩn hóa câu văn mặt phẳng trung trực `op.plane_through_point_perp_line` và `_normalize_vi_math_prose`, loại bỏ hoàn toàn cụm lặp danh từ `"của đoạn đường thẳng XY"` -> `"của đoạn thẳng XY"`. |
| `backend/app/simulation/construction/educational_presentation.py` | `9ba7d295055ca8c0d379b0f8350134c8630c952e3dc1032e0ddb06df7fd89f91` | Bổ sung phân tầng mức độ nghiêm trọng tương thích ngược `CRITICAL` / `MAJOR` / `MINOR` (`blocking_valid`, `severity_counts`, `max_severity`, `minor_advisories` gồm `MINOR` `COLOCATED_POINT_LABELS` cho đỉnh trùng tọa độ 3D hợp lệ như `U ≡ B`, `D ≡ Điểm A`), giữ nguyên `valid`, `check_count == 19`, `semantic_check_count == 7`. |
| `backend/app/simulation/geometry_functions/step_editor.py` | `13428c71641b370dc95adc584a269b121be47dafc2eb3f15c386d0ffa57de52a` | **`GACLQ-VACL-BUG-01` (Phần 1):** Hydrate đầy đủ cả `6` schema đại lượng chính xác của `Scene3D` (`coef`, `cos_sq`, `line_key`, `area`, `xyz`, symbolic fallback) và tính lại + đồng bộ xuôi dòng cho mục tiêu `angle_*`, `construct_intersection_line`, `construct_section` (`0/424` đại lượng bị rơi `None`). |
| `backend/app/simulation/construction/vacl/edit_bridge.py` | `563ff28e9c6d1f7e6fe5274a3c6e3e184c175181cf4eb69c5a7db5353cf22b2c` | **`GACLQ-VACL-BUG-01` (Phần 2):** Bổ sung `_is_phrasing_only_edit` và kiểm tra cấu trúc `diff_changed`: mọi chỉnh sửa chỉ đổi diễn đạt ngôn từ (`0` thay đổi hình học/phụ thuộc) được phân loại `VERIFIED_EQUIVALENT_ALTERNATIVE` (`failure_attribution = "PRESENTATION"`, `diagnostic_code = "PHRASING_ONLY_EQUIVALENT"`, `eligible = False`, `preference_training_eligible = False`, `0/119` rò rỉ sang cặp ưu tiên `98D`). |

### 2.2 Hợp đồng trình bày & UI tích lũy từ các đợt SS2 trước (giữ nguyên 100% trong GACLQ)

- **Backend (`educational_presentation.py`, `graph.py`, `presentation_adapter.py`, `construction_continuity.py`):** phân rã khởi tạo khối tuần tự theo `chart_metric` (`CONSTRUCT_BASE` -> `CONSTRUCT_HEIGHT` -> `CONSTRUCT_LATERAL_BOUNDARY` / `CONSTRUCT_TRANSLATED_FACE` -> `CLOSE_SOLID`), `semantic-presentation-contract/1`, ngôn ngữ 3 cấp không lặp, tách vai trò tâm vs điểm trên đường tròn (`classify_circle_section_points`), nhân chứng kề bù góc tù hai mặt phẳng (`180° − obtuse`), gộp DAG đa mục tiêu bảo toàn `OBSERVATION` thực sự, `point_provenance`, và `student-construction-bundle/1`.
- **Frontend (`frontend/src/simulations/domains/geometry/{scene3d-model.ts,scene3d-auxiliary.ts,scene3d-semantic-policy.ts,scene3d-view.tsx,scene3d-camera.ts,Scene3DExplorer.tsx}`, `frontend/src/components/{ConstructionPlanSwitcher.tsx,SimulationWorkspace.tsx}`, `frontend/src/state/construction-step-edits.ts`, `frontend/src/styles/global.css`):** hoạt ảnh mặt cầu 4 nhịp thực (`Workstream G2`), ẩn/hiện nguyên tử quad mặt phẳng + nhãn `.geo3d-nhan-mp` theo `stepVisualRoles`, khôi phục bit-chính xác khi tua lùi & đổi `‹ Cách 1/N ›`, loại `solid_main` khỏi Beat 3 & highlight cục bộ, và hiển thị cảnh báo cô lập tiếng Việt cho `PREMISE_MUTATING_EXPLORATORY`.

---

## 3. Hướng dẫn căn chỉnh liên phiên khi tích hợp `SS2 + SS1 + MAIN` (Candidate `167`)

### 3.1 Căn chỉnh ranh giới góc nhị diện có hướng `[pa, XY, pb]` trên các tệp khóa cache `SS1` / `MAIN`
Trong `<WT-01>`, `construction/bridge.py` đã chặn triệt để việc ép góc nhị diện tù `[E, PU, V] = 120°` về `60°` ở tầng Dynamic Construction. Tuy nhiên, do luật đóng băng `CACHE_VERSION = "166"` (`lock_cache_identity.py`), các tệp thuộc đường trích xuất/kernel Route D chưa bị chạm tới trong SS2 và **phải được đồng bộ cùng đợt nâng `CACHE_VERSION = "167"`**:
1. `backend/app/ai/local_geometry_parser.py` (quanh dòng `4631–4654`): hiện hạ cụm văn bản `góc nhị diện [pa, XY, pb]` sang `ComputeGoalSpec(goal="angle", target=[plane_A, plane_B])` (tức góc giữa hai mặt phẳng `[0°, 90°]`) thay vì giữ nửa mặt phẳng có hướng.
2. `backend/app/simulation/geometry_functions/registry.py` (quanh dòng `6005–6009`, `dihedral_angle`) & `backend/app/simulation/geometry_functions/output_policy.py` (dòng `224`): hiện lưu `cos²(θ)` không dấu và format góc nhọn `[0°, 90°]`.
3. `backend/app/ai/adapter4_route.py`: đảm bảo khi Dynamic Construction trả `UNSUPPORTED_OPERATOR` cho `dihedral_angle` tù `[0°, 180°]`, tầng HTTP Route D hoặc:
   - **(Phương án A — Giữ phạm vi `[0°, 90°]` fail-closed trung thực):** Từ chối rõ ràng câu hỏi góc nhị diện nửa mặt phẳng tù vượt ngoài miền `[0°, 90°]` (`CAPABILITY` / `UNSUPPORTED_CAPABILITY`), tuyệt đối không trả `60°` cho đề có góc nhị diện thật `120°`; hoặc
   - **(Phương án B — Mở rộng đầy đủ `[0°, 180°]` trong chiến dịch riêng):** Lưu `cos` có dấu (`sign` + `cos_sq`) xuyên suốt `registry.py` -> `output_policy.py` -> `answer_equivalence.py` -> `operators.py` (`dihedral_angle` v4) dưới `CACHE_VERSION` mới.

### 3.2 Đóng `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` trên `/api/analyze` (`<MAIN>`)
- Khi ghép nhánh SS2 vào `backend/app/main.py` / `backend/app/ai/adapter4_route.py` trên `<MAIN>`, bắt buộc gọi `project_student_facing_construction_bundle(...)` kèm `validate_projected_student_bundle(...)` trên payload trả về cho học sinh/khách (chỉ giữ đáp số đầy đủ ở kênh nội bộ đã xác thực quyền nếu được thiết kế riêng), để đảm bảo `student-construction-bundle/1` được áp dụng trực tiếp trên wire HTTP `/api/analyze`.

### 3.3 Nối xác thực phiên thật cho Step Editor & VACL (`<MAIN>`)
1. Nối session cookie RBAC (`admin` / `teacher` active) của `<MAIN>` vào `TrustedActorContext` ký HMAC khi gọi `step_edit_router.py` và `vacl/edit_bridge.py` (giữ chặt HTTP `401` cho khách chưa đăng nhập và HTTP `403` + `STUDENT_TRAINING_DISABLED` cho học sinh / tài khoản treo / chờ duyệt).
2. Nối `build_effective_vacl_cache_identity()` (`backend/app/simulation/construction/integration.py`) vào hậu tố khóa cache của `main.py` khi nâng `CACHE_VERSION = "167"`.
3. Giữ nguyên mặc định nguồn `AXO_VACL_MODE = "off"` trên production cho tới khi thu thập đủ dữ liệu phản hồi thật của Giáo viên/Admin đạt đủ 6 điều kiện tiền đăng ký (`>= 25` nhóm bài thực tế, `>= 4` họ hình học, không bão hòa dưới `Rel98`, vượt cổng champion–challenger độc lập).

### 3.4 Kiểm định hậu hợp nhất bắt buộc trước khi phát hành
1. Giải quyết sạch trạng thái working tree hiện có trên `<MAIN>` theo quyết định của Owner, hợp nhất `<SS1>` + `<SS2>` trên nhánh tích hợp mới rẽ từ `main` sạch, nâng `CACHE_VERSION = "167"`, cập nhật `cache_identity.lock.json` và `EVALUATION_CANDIDATE.json`.
2. Chạy trọn bộ Post-Merge Full T3: toàn bộ `pytest` (bao gồm `@pytest.mark.postgres` trên PostgreSQL 16 thật), toàn bộ `Vitest`, `npm run build`, Playwright E2E + zero-port Chromium visual suite, kiểm tra container Linux `4c/4g --network none`, và `check_publication_safety.py --head`.
