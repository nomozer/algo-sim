# OPEN_ISSUES.md — Danh mục các vấn đề kỹ thuật đang mở

**LOCAL 2026-12-08 · Final Integration (`FINAL_INTEGRATION_RELEASE_QUALIFICATION_OWNER_REVIEW`).** Product Security còn chờ commit bàn giao từ worktree riêng. Bản vá review `d9dd37900` đã được đồng bộ byte-exact vào working tree `WT-SFI` (chưa commit/merge), đóng lỗi CRLF `CPSEQ` (`5/5`) và đạt PG16 `21/21` + Linux `960,66 MiB` + Chromium `16/16` + Editor `4/4` + `7/7` ca tương đương. Full T3 trên `a4051043f` dừng ở `FULL_PRODUCT_GATE_FAIL` chưa cấp `FULL_PRODUCT_GATE_PASS` do: (a) 24 guard `C166`/lịch sử `fa4a8f6dc` đúng dự kiến trước formal freeze `C167`; (b) 19 test projection/contract cũ chưa đồng bộ (`12` test `/api/analyze` & `/api/history` khách kỳ vọng chưa chiếu ẩn đáp số, `D2` cache-hit SQL `13 -> 11` trên `d9dd37900` vs `<= 10`, `1` DCP `MISSING_TARGET_ANGLE_WITNESS`, `5` contract/counterfactual/portability) và `1` `EPERM` tạm thời tại `frontend/dist/assets` trong lượt `full-gate.mjs` (đã xác nhận `tsc -b && vite build` `0/0` ngoài kho `5,32s`). Nhóm câu dương cần P11 vẫn có tỷ lệ thấp trên PostPub-54 và Prospective-75_text. Góc nhị diện có hướng tù còn ở biên `UNSUPPORTED_OPERATOR`. Theo dõi các cổng trong [hồ sơ kiểm chuẩn](evaluation/geometry/runs/final-integration-release-qualification/REPORT.md).

**LOCAL 2026-12-07 — Construction Intelligence & Neuro-Symbolic Learning (`construction-intelligence-neuro-symbolic-learning`, `AXO_SS2_CINSL`, SS2 WT-01):** **Đã đóng hoặc phân giới trung thực trong phạm vi SS2 (Option B + Exit A/D, giữ nguyên `CACHE_VERSION = "166"`, `DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, `AXO_VACL_MODE = "off"`, `Rel98`/`V5`/`operator_contract_hash`):** (a) **Đồng bộ Gate A GDCFQ/SPIQ (`42` tracked + `3` mới):** nối `response_projection.py` (`91/91` Gate A); (b) **Khử mở rộng Stage-B thừa (`planner.py`, `policy.py` opt-in `optimized-s2-cinsl-symbolic`):** cắt direct-witness khi `aux=0` & không còn `pending`, giảm `development_185` `p95` `215 -> 130` (`mean_tot_exp` `27.865 -> 21.719`) giữ nguyên `171/171` & `80/80` đa phương án; (c) **Đóng 3 lỗi gốc Presentation & Student Zero-Leak phát hiện qua kiểm thử:** tiền lập chỉ mục `created_ids[*].depends`/`readout_ids[*].depends` tại `presentation_adapter.py:3135-3150` (đóng `P75_38`/`P75_39` `MAJOR=2->0`), lọc `not o.get("witness_only")` tại `educational_presentation.py:4128-4132` (đóng `P6_AXIAL_1`), và xóa `RESULT_CERTIFICATE.certified_values` tại `response_projection.py:40-41,494-498` (đóng rò rỉ HTTP `SPH1` `13/2` trên cổng `3000`); (d) **Đóng kiểm toán Model 2 & Offline VACL:** chứng minh triệt tiêu tuyến tính trên `18` `rel_predicate_state:*`, bổ sung `ResMLP16-Rel98` (`w_skip` stdlib, max diff `2.22e-14`), xác minh `6` nhánh × `7` cohort (`342/342` bất biến), `A1–A8`, `10/10` lớp J1, chu trình `cycle_run_1` + live E2E `4/4` Student & Teacher Step Editor. **Còn mở / Chuyển Final Integration (`SS2_CONSTRUCTION_INTELLIGENCE_AND_LEARNING_OWNER_REVIEW`):** (1) **Thúc đẩy Candidate 167 & mặc định Option B (`Rel98` + `optimized-s2-cinsl-symbolic`) ở Final Integration:** hiện giữ đóng băng `v5_shipped`/`optimized`/`CACHE_VERSION 166`; cần tích hợp SS1 P11 + SS2 + Product Security rồi chốt Candidate `167`; (2) **Kết quả nghiên cứu âm được giữ trung thực (`Exit D`):** `ResMLP16-Rel98` không vượt `Rel98_Linear` (`+0.3041` tot_exp, `p=0.000581`, `59.7 KB` vs `11.1 KB`) và batch `6` mẫu VACL `cycle_run_1` bị cổng tự động từ chối (`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`, cộng `H6_zero_answer_disclosure=0.85` ở `evaluator.py` trên các ca `AGCI_*` lịch sử); (3) **Môi trường & Test tiền-CINSL chờ Final Integration:** `PG16` Docker offline (`2` test deselected), `Linux 4c/4G`, `test_svaf_reproduce_verify_and_frozen_baseline` (pin `CPSEQ_EVAL_COMMIT` tiền-GDCFQ), `2` test Vitest tiền-CINSL trên `scene3d-view.tsx` (`phase-b-views.test.tsx:2136`, `class-coverage.test.ts:101`), `ln_064` (`L0 SOURCE_OBJECT_MISMATCH`), biên `dihedral_angle` `[0°, 180°]` (`SPCSC_IQ_05`), và protected `H-1` chưa mở (`INDEPENDENT_H1_VALIDATION=NOT_MEASURED`). Xem [`FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/construction-intelligence-neuro-symbolic-learning/FINAL_MASTER_REPORT.md) · [`FINAL_INTEGRATION_HANDOFF.md`](evaluation/geometry/runs/construction-intelligence-neuro-symbolic-learning/FINAL_INTEGRATION_HANDOFF.md) · [`run.json`](evaluation/geometry/runs/construction-intelligence-neuro-symbolic-learning/run.json).

**LOCAL 2026-12-07 — Generalization Assurance & Continual Learning Qualification (`generalization-assurance-and-continual-learning-qualification`, `AXO_SS2_GACLQ`, SS2 WT-01):** **Đã đóng hoặc phân giới trung thực trong phạm vi SS2 (`62afd73a28...`, giữ nguyên M0/Model 2/`Rel98`/`operator_contract_hash_v2`/`planner.py`/`frontend/src/**`/SPCSC `31/31`):** (a) **Đóng nguy cơ ép sai góc nhị diện tù & phân giới `SPCSC_IQ_05` (`bridge.py`):** chứng minh `dihedral_angle` có hướng `[0°, 180°]` nằm ngoài `ALL_GOAL_KINDS` (`40` mục tiêu) đóng băng và thêm định thức Gram hữu tỷ `N_AB >= 0` trong `_fact_to_goal` để chỉ hạ `[pa, XY, pb]` sang `angle_plane_plane` khi chứng nhận thuộc `[0°, 90°]` (`SPCSC_IQ_05` & `GACLQ_LE_18` từ chối tất định `UNSUPPORTED_OPERATOR`, không bao giờ ép `120° -> 60°`); (b) **Đóng lỗi khóa fixture nón SPCSC:** bổ sung `tools/gaclq_spec_validator.py` kiểm định tiền khóa không chạy planner + chạy lại biến thể nón (`2/2`, `16πa² -> 64πcm²`); (c) **Đóng gốc trình bày, vòng đời & bảo vệ đáp số (`FIX-01..FIX-03` + phân tầng `CRITICAL`/`MAJOR`/`MINOR`):** khử phương án trùng lặp ngụy trang khi gộp `angle_plane_plane` (`28/28` ca đa phương án phân biệt `100%`), thu hồi `plane3`/`line3` `construction_helper` đã tiêu thụ, sửa `"của đoạn đường thẳng XY"` -> `"của đoạn thẳng XY"`, quét xuất xứ đáp số trên mọi bề mặt & dạng giao hoán, phân loại đỉnh trùng tọa độ hợp lệ (`U ≡ B`, `D ≡ Điểm A`) thành `MINOR` `COLOCATED_POINT_LABELS` (`12/12` đột biến, `FP=0`, trung vị `1.417 ms`); (d) **Đóng `GACLQ-VACL-BUG-01` (`step_editor.py` + `vacl/edit_bridge.py`):** hydrate đủ `6` schema đại lượng `Scene3D` (`0/424` rơi `None`) + tính lại xuôi dòng `angle_*`/`construct_intersection_line`/`construct_section` + chặn chỉnh sửa thuần ngôn từ lọt vào cặp ưu tiên Model 2 (`0/119` rò rỉ trên `development_185`, `77/77` `PHRASING_ONLY_EQUIVALENT`); (e) **Đạt kiểm định 1-shot Stage C (`INTERNAL_QUALIFICATION_PASSED`):** `15/15` dương + `2/2` âm fail-closed + `1/1` biên ngoài phạm vi trên `18` `family_cluster_id` mới (`0` chỉnh mã sau khóa), `100/100` Chromium zero-port WebGL (`5/5` hành vi, `11` PNG `3.966 MiB`). **Còn mở / Chờ Owner review & tích hợp liên phiên `MAIN + SS1 + SS2` (`READY_FOR_OWNER_REVIEW_WITH_DOCUMENTED_LIMITS`):** (1) **Biên `dihedral_angle` `[0°, 180°]` & căn chỉnh parser/registry khóa cache ở Candidate `167`:** trên Dynamic Construction đã từ chối an toàn `UNSUPPORTED_OPERATOR`, còn các tệp khóa cache `166` trên đường Route D (`local_geometry_parser.py:4631-4654`, `geometry_functions/registry.py:6005-6009`, `output_policy.py:224`, `adapter4_route.py`) cần được đồng bộ khi nâng `CACHE_VERSION = "167"` (hoặc giữ từ chối rõ ràng cho nhị diện tù, hoặc mở rộng toán tử `dihedral_angle` có dấu `cos` trong chiến dịch riêng); (2) **`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`INSUFFICIENT_ELIGIBLE_FEEDBACK`):** hiện có `0` bản ghi phản hồi Giáo viên/Admin người thật (`algosim.db` `0/0`) và `4` challenger lịch sử đạt `0/248` first-plan wins so với `CPSEQ + Rel98` -> giữ nguyên `Rel98` & `AXO_VACL_MODE = "off"` cho tới khi có dữ liệu lớp học thực tế trên miền chưa bão hòa; (3) **Hạng mục tích hợp liên tầng trên `MAIN`:** nối `project_student_facing_construction_bundle` trên `/api/analyze` (`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER`), nối session cookie thật vào `TrustedActorContext` + `build_effective_vacl_cache_identity`, chốt `UI_REDESIGN_DEFERRED_TO_INTEGRATION`, chạy PostgreSQL 16 + Linux Docker + Full T3 hậu hợp nhất (`OWNER_VISUAL_REVIEW_PENDING`, `OWNER_INTEGRATION_APPROVAL_PENDING`, `CANDIDATE_167_CREATED=NO`, `PRODUCTION_DEPLOYMENT_VERIFIED=NO`, `INDEPENDENT_H1_VALIDATION=NOT_MEASURED`). Xem [`FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/generalization-assurance-and-continual-learning-qualification/FINAL_MASTER_REPORT.md) · [`COORDINATED_INTEGRATION_HANDOFF.md`](evaluation/geometry/runs/generalization-assurance-and-continual-learning-qualification/COORDINATED_INTEGRATION_HANDOFF.md) · [`run.json`](evaluation/geometry/runs/generalization-assurance-and-continual-learning-qualification/run.json).

**LOCAL 2026-12-07 — Semantic Presentation Contract & SS2 Closure (`semantic-presentation-contract-and-ss2-closure`, SS2 WT-01):** **Đã đóng trong phạm vi tầng trình bày SS2 (`8efa69d30f...`, giữ nguyên M0/Model 2/`Rel98`/`operator_contract_hash_v2`/`planner.py`):** (a) Giữ đúng ký hiệu mặt phẳng/góc nguồn (`(β)`, `(γ)`, `(ABCD)` thay `(BAC)`), tách vai trò tâm vs biên đường tròn (`"tâm H"` thay `"qua H"`), bổ sung lập luận kề bù `180° − obtuse` & chứng cứ 2 tia; (b) Đồng bộ 3 cấp không lặp/filler fallback, bỏ over-highlight `solid_main` ở Beat 3 & bước cục bộ, ẩn/hiện nguyên tử `.geo3d-nhan-mp` theo `stepVisualRoles`; (c) Thay bộ quét đáp số `ctx_only` bằng đối soát xuất xứ mệnh đề (`CPPFV_IH_09` & `SPCSC_IQ_07` đạt `student_zero_leak=True`), mở rộng validator lên `19+7` (`12/12` đột biến, `FP=0`), vá dấu chấm `cs_rect` tại `graph.py::_finalize_step_sentence`, và hiển thị thông báo cô lập tiếng Việt `PREMISE_MUTATING_EXPLORATORY`; (d) Đạt `22/22` mẫu, `33/33` hồi quy, `14+2/16` GCRPQ diag, `17+3/20` CPPFV diag (`IH_08/09/10/16/17` xanh sạch), `85/85` Chromium WebGL (`5/5` hành vi, `16` PNG `4.781 MiB`), `111/111` Vitest (`1480/1480`), `139 passed` backend pytest. **Blocker giữ verdict `SS2_PRESENTATION_CLOSURE_BLOCKED` & Còn mở chờ Owner / tích hợp liên phiên `MAIN + SS1 + SS2`:** (1) **Ranh giới `GoalSpec` góc nhị diện có hướng trong planner đóng băng (`Gate L = FAIL`, `INTERNAL_QUALIFICATION_NOT_PASSED`):** `SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL` dùng `goal_kind="dihedral_angle"` (góc nhị diện có hướng `[E, PU, V] = 120°`), trong khi `operators.py::ALL_GOAL_KINDS` & `bridge.py:1222` mới hỗ trợ `angle_plane_plane` (`[0°, 90°]`) ⇒ planner trả `UNSUPPORTED_OPERATOR` trước tầng trình bày (`13/13` ca khả dựng còn lại + `2/2` âm fail-closed pass `100%`). Cần Owner quyết định giữ phạm vi `angle_plane_plane` `[0°, 90°]` hay mở chiến dịch mở rộng operator `dihedral_angle`; (2) **Lỗi harness nhỏ trong `run_spcsc_eval.py` (`3/5` metamorphic):** `2` biến thể nón inline trong `_run_metamorphic_suite` sai khóa dict (`'points'` `KeyError`); giữ nguyên tệp khóa sau chạy 1-shot; (3) Ghi nhận trực quan nhỏ trên `SPCSC_IQ_10` (điểm nguồn `U` trùng tọa độ đầu mút đường kính thiết diện trục nên hiện nhãn ghép `U ≡ B`, không phải lỗi rò rỉ) và giữ nguyên các cổng tích hợp (`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` ở `/api/analyze` `MAIN`, nối `TrustedActorContext` + `build_effective_vacl_cache_identity`, UX mở rộng Step Editor & `UI_REDESIGN_DEFERRED_TO_INTEGRATION`, PostgreSQL + Linux, `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`, `CANDIDATE_167_CREATED=NO`, `PRODUCTION_DEPLOYMENT_VERIFIED=NO`, `INDEPENDENT_H1_VALIDATION=NOT_MEASURED`). Xem [`FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/semantic-presentation-contract-and-ss2-closure/FINAL_MASTER_REPORT.md) · [`OWNER_VISUAL_REVIEW_GUIDE.md`](evaluation/geometry/runs/semantic-presentation-contract-and-ss2-closure/OWNER_VISUAL_REVIEW_GUIDE.md) · [`COORDINATED_INTEGRATION_HANDOFF.md`](evaluation/geometry/runs/semantic-presentation-contract-and-ss2-closure/COORDINATED_INTEGRATION_HANDOFF.md).
**LOCAL 2026-12-07 — Semantic Presentation Integration & Qualification (`semantic-presentation-integration-and-qualification`, `<worktree_sfi>` `feat/simulation-first-integration`):** **Đã đóng trong phạm vi `SPIQ` (`operators.py`/`planner.py`/`policy.py`/`Rel98`/`CACHE_VERSION=166` giữ nguyên):** (a) Sửa dứt điểm lỗi gốc trình bày: góc all-given `tgt_st is None and ang_wit is not None` (`P75_35`), thu hồi phụ trợ `carrier_retire_at_step` & cô lập chéo mục tiêu (`P75_48`), `_first_step_of = min(vlc_fs, step_fs)` + `L1_plane_section_binding_sound` (`educational_presentation.py`, `presentation_adapter.py`); (b) Mở rộng `_reevaluate_object` trong `step_editor.py` cho 7 bộ sinh đoạn nhân chứng (`P75_60_deep_centroid_ang`), xác thực RBAC Học sinh `403` và Giáo viên `promote_to_training` `403`; (c) Hoàn tất chuẩn hóa `11/11` trạng thái Chromium thật `CR-07` (`11` PNG `2.39 MiB`, `diff=0.0`), `24/24` bộ khóa 1-shot (+ phụ lục TS interface-only `scene3d-model.ts`), và `176/176` chẩn đoán lịch sử. **Còn mở / Chờ quyết định Owner & tích hợp:** (1) `test_cache_identity.py` hiện đỏ `3/15` trên máy cục bộ do `<local_slm_cache>/active_model.json` tồn tại sẵn ngoài repo lệch với khóa `CACHE_VERSION="166"` (`model1_semantic_fingerprint` & `hybrid_route_surface`; toàn bộ `7` hash tĩnh trong repo khớp `backend/cache_identity.lock.json`, giữ nguyên chờ Candidate `167`); (2) Chính sách UX khi Giáo viên thử sửa bước mang tính khám phá (`PREMISE_MUTATING_EXPLORATORY`: backend trả `HTTP 200` `status="committed"`, `feedback_status="EXPLORATORY_PREMISE_MUTATED"`, tăng revision trên SQLite khiến edit kế tiếp dùng phiên cũ trên frontend có thể gặp `409 STALE_REVISION_CONFLICT` nếu không tải lại); (3) Các cổng bắt buộc giữ nguyên: `OWNER_VISUAL_REVIEW_PENDING`, `OWNER_INTEGRATION_APPROVAL_PENDING`, `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`0` nhóm sản xuất), `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `PRODUCTION_DEPLOYMENT_VERIFIED = NO`. Xem [`FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/semantic-presentation-integration-and-qualification/FINAL_MASTER_REPORT.md).

**LOCAL 2026-12-07 — Construction Presentation Policy & Final Validation (`construction-presentation-policy-final-validation`, SS2 WT-01):** **Đã đóng trong phạm vi SS2 (`724a86b4e0...`, giữ nguyên M0/Model 2/`Rel98`/`operator_contract_hash_v2`):** (a) Đóng lỗi `REDUNDANT_TRAILING_MEASURE_STEP` đa mục tiêu của GCRPQ (`BLIND_04`, `08`, `09`) bằng gộp `MEASURE_GOAL` theo đồ thị phụ thuộc DAG mà vẫn bảo toàn bước `OBSERVATION` thực sự (`BLIND_10`, `CPSEQ_CURVED_CYL_1`, `IH_11`); (b) Tổng quát hóa câu văn 3 cấp không lặp/paraphrase (`are_texts_paraphrase_or_duplicate`, `normalize_three_tier_step_copy`, Cấp 1 ngắn chuẩn bài mẫu, `isParaphraseOrFillerRationale`/`isSubstantiveJustification`), vòng đời hình phụ toàn hệ thống (`superseded_math_helper`, `cutting_plane`, `solid_face_plane`, circumsphere helpers, `hide_after_step`, `reappear_steps`, `active_goal_groups`, thu hồi chéo mục tiêu) & nhân chứng nhị diện `M` không chồng `(α)/d/d'`; (c) Nâng cấp validator lên `19` bất biến (`validate_student_presentation_output`, trung vị `1.066 ms`) + `validate_official_sample_scene_presentation`; (d) Đạt `33/33` regression, `14/14` diagnostic + `2/2` neg, `22/22` sample validator, `86/86` Chromium zero-port WebGL (`10/10` bài kiểm hành vi, `19` PNG `6.308 MiB`), **`102/102` Vitest geometry (`1432/1432`), `106 passed, 2 deselected` trên `14` pytest suite (ghi nhận riêng `test_session2_learnable_policy_and_closure.py:250` lỗi dấu chấm cuối câu PSG thô đã có từ gốc GCRPQ `7ded6e4940` ở `planner.py:615`). **Mới phát hiện & Còn mở / Chờ Owner & tích hợp liên phiên `MAIN + SS1 + SS2`:** (1) **Dương tính giả bộ quét đáp số ở Bước 0 `INIT`/`given` khi cạnh đề bài trùng đáp số (`CPPFV_IH_09_SKEW_MULTIPLAN`, `INTERNAL_HOLDOUT_NOT_PASSED`, `16/17` strict / `17/17` L4+validator-19):** Regex `ctx_only` có sẵn ở `presentation_adapter.py:3578-3606` & `3786-3787` đánh dấu Bước 0 `"MQ = 4a"` khớp `q1="4a"` dù `prohibited_keys_found=[]`, các bước `1..4` sạch và UI Chromium sạch; giữ đóng băng mã sản phẩm sau holdout theo §9.3 và sửa + kiểm định lại khi tích hợp; (2) **Ghi nhận tinh chỉnh giao diện nhỏ từ kiểm ảnh Chromium (`OWNER_VISUAL_REVIEW_PENDING`):** (2a) `scene3d-semantic-policy.ts` phát chuỗi badge mặc định (`"Dựng đối tượng từ các điểm và cạnh đã xác định ở các bước trước."`) khi backend để `pedagogical_subtitle=None` (`IH_04` b6, `IH_13` b11, `IH_14` b4/b7); (2b) Nhãn chữ góc `(P)` trên `IH_17` Bước 6/6 còn hiển thị nhẹ gần thiết diện dù quad `(P)` đã ẩn; (2c) `IH_16` Bước 5/5 ghi `SA ⊥ (BAC)` thay vì `(ABCD)`; (2d) `test_session2_learnable_policy_and_closure.py:250` (`cs_rect`) trượt assertion dấu chấm cuối trên câu PSG thô `planner.py:615` do GCRPQ `7ded6e4940` tắt `_downstream_purpose_clause` / `_attach_purpose_clause` (bản `Scene3D` đã chuẩn hóa dấu chấm bình thường); (3) Các cổng §15/§20 giữ nguyên (`OWNER_VISUAL_REVIEW_PENDING`, `OWNER_INTEGRATION_APPROVAL_PENDING`, `UI_REDESIGN_DEFERRED_TO_INTEGRATION`, `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`, `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` trên `MAIN`, nối `TrustedActorContext` + `build_effective_vacl_cache_identity`, `highlight_geometry`/`MISSING_GOAL`, `@pytest.mark.postgres` + Linux, `CANDIDATE_167_CREATED=NO`, `PRODUCTION_DEPLOYMENT_VERIFIED=NO`, `INDEPENDENT_H1_VALIDATION=NOT_MEASURED`). Xem [`FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/construction-presentation-policy-final-validation/FINAL_MASTER_REPORT.md) · [`OWNER_VISUAL_REVIEW_GUIDE.md`](evaluation/geometry/runs/construction-presentation-policy-final-validation/OWNER_VISUAL_REVIEW_GUIDE.md) · [`COORDINATED_INTEGRATION_HANDOFF.md`](evaluation/geometry/runs/construction-presentation-policy-final-validation/COORDINATED_INTEGRATION_HANDOFF.md).

**LOCAL 2026-12-07 — Generalized Construction Reliability & Pedagogical Qualification (`generalized-construction-reliability-pedagogical-qualification`, SS2 WT-01):** **Đã đóng trong phạm vi SS2 (`4dfbc6fc...`, giữ nguyên M0/Model 2/`Rel98`):** (a) Nhóm sửa lỗi dùng chung `RC-01..RC-07`: word-boundary unit inference (`_infer_source_length_unit`, loại `'a'` ma trên `CPSEQ_CURVED_CYL_1` & `CPSEQ_CURVED_CONE_1`), tỉa điểm tính toán dư (`D`/`Z` via `classify_point_necessity`), nhân chứng trung trực ngoại tiếp nón & tia góc nhị diện đỉnh/nội điểm, bỏ filler & trùng lặp 3 cấp, xóa sạch `"Kết luận mục tiêu"` (`0/69` DOM Chromium), thay heuristic float `facePlanes`/`isSolidFacePlane` bằng `coincides_with_solid_face`/`visibility_lifecycle`/`retired_ids`; (b) Validator biên dịch `validate_student_presentation_output` (`11` bất biến, `14/14` đột biến nhân tạo, trung vị `0.911 ms`); (c) Cô lập sửa bước giáo viên `PREMISE_MUTATING_EXPLORATORY` -> `INELIGIBLE_PREMISE_MUTATED` + kiểm tra đủ `pending_premise_map`; (d) `33/33` ca hồi quy `20/20`, `22/22` bài mẫu sạch `'Kết luận mục tiêu'`, `69/69` Chromium WebGL, `101/101` Vitest geometry (`1430/1430`) + build, `83 passed, 2 deselected` backend pytest. **Mới phát hiện & Còn mở / Chờ Owner & tích hợp liên phiên `MAIN + SS1 + SS2`:** (1) **`REDUNDANT_TRAILING_MEASURE_STEP` đa mục tiêu (`INDEPENDENT_QUALIFICATION_NOT_PASSED`, `13/16` blind validator strict / `16/16` math & safety):** `3/14` ca blind đa mục tiêu (`GCRPQ_BLIND_04`, `08`, `09`) vẫn còn `kq_goal_2` dạng bước `OBSERVATION` cuối sau khi `kq_goal_1` đã gộp; cần mở rộng vòng gộp đa mục tiêu và nghiệm thu lại trên tập blind mới; (2) **Thiết kế UI sửa bước mang tính khám phá (`construction-step-edits.ts:110`):** Backend lưu `EXPLORATORY_PREMISE_MUTATED` / `INELIGIBLE_PREMISE_MUTATED`, trong khi frontend hiện chặn cập nhật UI nếu `feedback_status != "GEOMETRY_VERIFIED"` — cần chốt chính sách UX lúc tích hợp (`MAIN + SS2`); (3) Các cổng §20 giữ nguyên: `OWNER_VISUAL_REVIEW_PENDING`, `OWNER_INTEGRATION_APPROVAL_PENDING`, `UI_REDESIGN_DEFERRED_TO_INTEGRATION`, `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`, `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` trên `MAIN`, `highlight_geometry`/`MISSING_GOAL`, nối session thật + PostgreSQL + Linux, `CANDIDATE_167_CREATED=false`, `PRODUCTION_DEPLOYMENT_VERIFIED=false`, `INDEPENDENT_H1_VALIDATED=false`. Xem [`FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/generalized-construction-reliability-pedagogical-qualification/FINAL_MASTER_REPORT.md) · [`OWNER_VISUAL_REVIEW_GUIDE.md`](evaluation/geometry/runs/generalized-construction-reliability-pedagogical-qualification/OWNER_VISUAL_REVIEW_GUIDE.md) · [`COORDINATED_INTEGRATION_HANDOFF.md`](evaluation/geometry/runs/generalized-construction-reliability-pedagogical-qualification/COORDINATED_INTEGRATION_HANDOFF.md).

**LOCAL 2026-12-07 — Construction Reasoning & Pedagogical Fidelity (`construction-reasoning-pedagogical-fidelity`, SS2 WT-01):** **Đã đóng trong phạm vi SS2 (đợi Owner kiểm ảnh & tích hợp):** (a) Xuất xứ điểm & thứ tự xuất hiện trung thực (`classify_and_attach_point_provenance`, hoãn `M, N, K` nón & `A, B, C` trụ tới bước mặt cắt, phân rã vết song song `S2_19` `MH/HK/KI`, khử rò rỉ `'3a'` ở mặt cắt song song trục, tra tọa độ hợp nhất `proof_graph` + `frame.points` cho tâm đổi tên `tâm P`/`tâm I`); (b) Lý luận 3 đường vuông góc Case A+B (gồm nội điểm cạnh đáy `CRPF_GEN_09`), định hướng tia góc nhị diện theo gốc giao tuyến, chứng minh dây cung `OH ⊥ (ABC)`, chọn cạnh/tỷ lệ nguyên văn `D4`, xóa sạch cụm máy `'Chứng nhận điểm'` / `'đại lượng mục tiêu'` / `'điều kiện trực giao'`; (c) `Workstream G2` 4-beat mặt cầu đơn bước (`prevPresentIds`, Step-0 trigger, transient `sphere_radius_guide`, Pixel diff `0` khi ẩn/hiện phụ trợ); (d) Đạt `33/33` `20/20` rubric, `22/22` bài mẫu sạch, `110/110` backend pytest, `77/77` targeted frontend Vitest, `55/55` Chromium WebGL healthy (`46` ảnh chứng minh + `6` contact sheet), Student Step Editor HTTP `403` & Teacher live edit verified. **Còn mở / Chờ Owner & tích hợp liên phiên `MAIN + SS1 + SS2`:** (1) `OWNER_VISUAL_REVIEW_PENDING`, `OWNER_INTEGRATION_APPROVAL_PENDING`, `UI_REDESIGN_DEFERRED_TO_INTEGRATION`; (2) `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`Rel98` và `AXO_VACL_MODE="off"` giữ nguyên); (3) `3` bài test frontend có sẵn từ `HEAD` trước CRPF ngoài phạm vi trên nhánh (`axo-pedagogical-presentation-policy.test.tsx`, `scene3d.test.tsx:220`, `semantic-dumb-frontend.test.ts:108`); (4) `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` trên `/api/analyze` (`MAIN`), nối session Teacher/Admin thật với `TrustedActorContext` & `build_effective_vacl_cache_identity`, đồng bộ frontend/UI vào `MAIN`; (5) `CANDIDATE_167_CREATED=false`, `PRODUCTION_DEPLOYMENT_VERIFIED=false` & `INDEPENDENT_H1_VALIDATED=false`. Chi tiết: [`FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/construction-reasoning-pedagogical-fidelity/FINAL_MASTER_REPORT.md) · [`OWNER_VISUAL_REVIEW_GUIDE.md`](evaluation/geometry/runs/construction-reasoning-pedagogical-fidelity/OWNER_VISUAL_REVIEW_GUIDE.md) · [`COORDINATED_INTEGRATION_HANDOFF.md`](evaluation/geometry/runs/construction-reasoning-pedagogical-fidelity/COORDINATED_INTEGRATION_HANDOFF.md).

**LOCAL 2026-12-06 — Unified Construction Presentation & Final SS2 Qualification (`unified-construction-presentation-final-ss2-qualification`, SS2 WT-01):** **Đã đóng trong phạm vi SS2 (đợi Owner kiểm ảnh & tích hợp):** (a) Trình bày thống nhất & trực quan trên bản build tươi `WT-01/frontend/dist`: chóp đứng thẳng & nhãn đúng `K.EFGH`, bước đơn mặt cầu kèm `sph_main__radius` & hoạt ảnh mọi `ball`, ẩn/khôi phục phụ trợ thuận nghịch bằng `toVec3` (`restored_exact_hash=true`), nón `(Q)` + `SAB`, `OHM` mặt cầu, giao tuyến song song `MH`, xóa `#dock-goal-summary`, bộ chuyển cách inline `‹ Cách 1/N ›` (`0px` dịch chuyển desktop hover, `24×24px` mobile), `Xem giải thích` chọn lọc sạch boilerplate (`21/21` `20.00/20` rubric, `22/22` bài mẫu sạch, `43/43` Chromium WebGL healthy, luồng Teacher Step Editor thật thông qua worker zero-port); (b) Tách tường minh `diagnostic_storage_eligible` / `negative_validation_eligible` / `preference_training_eligible`, chặn sửa bước `CLOSE_SECTION` có `readout_ids`, chẩn đoán gốc sụp giảm Adam `(mw,vw)=(0,0)` và đối chứng `proximal_anchored` (`0` hồi quy giải / `0` lệch đáp số trên `208` ca), đối soát 2 test CPSEQ lịch sử không skip test và không sửa `SVAF/`. **Còn mở / Chờ Owner & tích hợp liên phiên `MAIN + SS1 + SS2`:** (1) `OWNER_VISUAL_REVIEW_PENDING` & `OWNER_INTEGRATION_APPROVAL_PENDING`; (2) `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`development_185` đã bão hòa `50/54` dưới `Rel98`, giữ nguyên `Rel98` & `AXO_VACL_MODE="off"`, cần phản hồi giáo viên thực tế tại lớp học trên phân bố ca ngoài vùng bão hòa); (3) `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` trên `/api/analyze` (`MAIN`), nối session Teacher/Admin thật với `TrustedActorContext` & `build_effective_vacl_cache_identity`, đồng bộ thay đổi frontend/shared UI với `MAIN`; (4) `PRODUCTION_DEPLOYMENT_VERIFIED=false` & `INDEPENDENT_H1_VALIDATED=false`. Chi tiết: [`FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/unified-construction-presentation-final-ss2-qualification/FINAL_MASTER_REPORT.md) · [`OWNER_VISUAL_REVIEW_GUIDE.md`](evaluation/geometry/runs/unified-construction-presentation-final-ss2-qualification/OWNER_VISUAL_REVIEW_GUIDE.md) · [`COORDINATED_INTEGRATION_HANDOFF.md`](evaluation/geometry/runs/unified-construction-presentation-final-ss2-qualification/COORDINATED_INTEGRATION_HANDOFF.md).

**LOCAL 2026-12-06 — Educational Construction Quality & Continual Learning Qualification (`educational-construction-quality-continual-learning-qualification`, SS2 WT-01):** **Đã đóng trong phạm vi SS2 cô lập:** (a) Phân rã khởi tạo tuần tự theo `chart_metric` + mặt phẳng nguồn `(Q)` + `geometry_progress` thiết diện + khử lộ ID máy (`21/21` đạt `20.00/20` rubric, `27/27` Chromium WebGL `242` ảnh + `6` contact sheet `0` lỗi DOM/console); (b) Step Editor tương thích bước phân rã & RBAC cứng Teacher/Admin-only (`15/15` kịch bản tấn công bị chặn, `0` dòng học sinh/giả danh lọt DB); (c) Khắc phục va chạm `state_sig` (`goal_aware_state_signature`) và khôi phục cân bằng replay `Rel98` (`306` nhóm / `788` cặp, `0.0` weight diff), loại bỏ hoàn toàn hồi quy `-0.1334` trên AMOCL dev (`0.8667 -> 0.8667` ở `cfg1_fb_only_no_replay` và `172/208` ca `0` hồi quy trên toàn bộ `7` cấu hình). **Còn mở / Chờ tích hợp `MAIN + SS1 + SS2`:** (1) `REGRESSION_ELIMINATED_PROMOTION_GATE_NOT_MET_REL98_RETAINED`: tập 32 ca độc lập mới đã bão hòa `28/28` + `4/4` ở `Rel98`, cần dữ liệu phản hồi giáo viên thực tế tại lớp học trên phân bố lỗi mà `Rel98` chưa giải được trước khi thúc đẩy tự động; (2) `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` trên `/api/analyze` (`MAIN`); (3) Nối `TrustedActorContext` vào session Teacher/Admin thật & `build_effective_vacl_cache_identity` và ranh giới `highlight_geometry`/`MISSING_GOAL` khi tích hợp `MAIN+SS1+SS2`; (4) `PRODUCTION_DEPLOYMENT_VERIFIED=false` & `INDEPENDENT_H1_VALIDATED=false`. Chi tiết: [`FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/educational-construction-quality-continual-learning-qualification/FINAL_MASTER_REPORT.md).

**LOCAL 2026-12-06 — Verified Autonomous Continual Learning Implementation (`verified-autonomous-continual-learning-implementation`, SS2 WT-01):** **Đã đóng trong phạm vi SS2 cô lập:** (a) Sửa dứt điểm liên thông Step Editor B7b (`INITIAL_STEP_NOT_EDITABLE` cho `step_0`, phân giải nhãn hiển thị hai chiều, tính lại `op.*` và `goal.*` xuôi dòng không lộ đáp số, tách `GEOMETRY_MUTATED` khỏi `VERIFIED_CORRECTION`); (b) Khắc phục `4` lỗi nhãn SVAF trên `Scene3D` và Headless Chromium (`S_ax -> S`, `Op -> O'`, `csec_1 -> Thiết diện`, `pl_P -> (P)`); (c) Khép vòng tự học Model 2 `Rel98` (`98D` `construction-policy-features/5`, đối soát `0.0` weight diff, curator SQLite đối kháng `17/17`, scheduler bền `3/3` crash recovery, `9/9` rollback trigger, `6/6` pytest = `41/41` test). **Còn mở / Chặn kích hoạt production trước tích hợp Axo v1.0:** (1) `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`: ứng viên L2 từ batch nhỏ 6 bài phản hồi chưa vượt ngưỡng cải thiện `L1` trên `Fresh56` + `35` AMOCL dev tách rời nên đã bị từ chối tự động; (2) `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER`: chưa nối `project_student_facing_construction_bundle` trên HTTP `/api/analyze` (`MAIN`); (3) Chưa tích hợp `MAIN + SS1 + SS2` (đợi SS1 Phase 11, nối entitlement giáo viên + `build_effective_vacl_cache_identity`, định tuyến lỗi `MODEL1` sang SS1); (4) `PRODUCTION_AUTONOMOUS_LEARNING_QUALIFIED=false` (cần đo SLA trên host không tranh chấp CPU) & `INDEPENDENT_H1_VALIDATED=false`. Báo cáo: [`FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/verified-autonomous-continual-learning-implementation/FINAL_MASTER_REPORT.md).

**LOCAL 2026-12-02 — Candidate 166 Final Merge, Publication & Worktree Transition (`candidate-166-freeze-final-release-gate`, WT3 `integration/candidate-165-main` @ `309657d25`, product `b7a7bfc22`):** **Đã đóng thêm trong phiên:** **Phase A Bảo mật Xuất bản (`PUBLICATION_READY = PASS`):** xử lý xong `CANON-PUB-001` (`HISTORY_ONLY`, có trên `origin/main`, chỉ chứa tên user Owner, `0` credential, vắng trên `HEAD`) và `CANON-PUB-002` (`HISTORY_ONLY` / `SYNTHETIC_TEST_VECTOR_OR_PLACEHOLDER`, xác minh từ nội dung & lịch sử `Initial commit` `062191008` đây là chuỗi placeholder hướng dẫn tiếng Việt 6 từ 3 ký tự, đã sạch trên `HEAD`), đạt **`57/57 APPROVED_BY_USER` (`0 PENDING_OWNER_DECISION`)**; cả 4 lượt quét `check_publication_safety.py` (`02d363bfb..HEAD`, `--head` `35,945` files, `d5db916eb..HEAD`, `eb46ce649..HEAD`) đạt **`PASS (0 violations)`** và `test_publication_safety_gate.py` `13 passed`. Giữ nguyên Phase C (`BACKUP_POLICY_RESOLVED = YES`, `EXTERNAL_BACKUP_VERIFIED = NO`), Phase E (`CLEANUP_COMPLETE = YES`, `CLEANUP_RECEIPT.json`), kiểm tra trước Phase F/G (`S2_IS_ANCESTOR_OF_WT3=True`, `C165_IS_ANCESTOR_OF_WT3=True`, [`WORKTREE_TRANSITION_RECEIPT.json`](evaluation/geometry/runs/candidate-166-freeze-final-release-gate/WORKTREE_TRANSITION_RECEIPT.json)) và cập nhật phân công SS1 (`Model 1 Development & Optimization`, `AxoV9`) / SS2 (`Geometry & Model 2 Development`, `Adaptive V5`). **Blocker xuất bản từ xa (`hoclieu.tech`):** `VERCEL_DEPLOYMENT_BOUNDARY_RESOLVED = NO` (`vercel` CLI không cài, `gh` chưa đăng nhập) trong khi `main` sẵn sàng merge & kiểm chứng local Post-Merge Full T3 ([`OWNER_CHECKPOINT_RESOLUTION.md`](evaluation/geometry/runs/candidate-166-freeze-final-release-gate/OWNER_CHECKPOINT_RESOLUTION.md)). Vẫn giữ `EXTERNAL_INDEPENDENT_VALIDATION = NOT_MEASURED`, `evaluate_phase_f_model2_adoption.py:606` & backlog Model 1 / Geometry + Model 2.

**LOCAL 2026-12-01 — Staged Candidate 165 Main Integration (`candidate-165-staged-main-integration`, WT3 `integration/candidate-165-main` @ `b1fda9e30`, `product = d5aacc0d1`):** **Đã đóng trên nhánh tích hợp:** (a) Hợp nhất sạch `main` (`d5db916eb`) + Candidate `165` (`f55520fbd`) thành `02d363bfb` (`14` conflict semantic); (b) Phase F4: loại bỏ host path & tách sạch import `app.ai` khỏi `backend/app/simulation/construction/model2_advisor.py:788-796` (`test_construction_worker_pool` & `test_dynamic_construction_runtime` PASS); (c) Phase C: sửa `manage_model_artifacts.py` phát hiện đúng `base_hf/Qwen3-0.6B` (`PRESENT`) trong khi giữ `v9_trainer_state.pt` = `MISSING`; (d) Phase F3: sửa shim `evaluate_phase_f_model2_adoption.py` (`test_phase_f_adoption_harness.py`), rerun `Bridged_D144_DC_and_LFA12` đạt `88/89` bridged / `73/88` solved / `0` wrong; (e) Đồng bộ `5` test Alembic `c7e3a1f9d2b4 -> e1b4c9d7a2f8` (`24` bảng) đạt Check 15b **`10/10` PG16 PASS**. **Còn mở / Blocker giữ cổng trước merge & push ([`OWNER_CHECKPOINT_RESOLUTION.md`](evaluation/geometry/runs/candidate-165-staged-main-integration/OWNER_CHECKPOINT_RESOLUTION.md)):** (1) `PUBLICATION_READY = BLOCKED`: đối soát `57` bản ghi canon ([`EXACT_PUBLICATION_DISPOSITION_LEDGER.json`](evaluation/geometry/runs/candidate-165-staged-main-integration/EXACT_PUBLICATION_DISPOSITION_LEDGER.json)), hợp nhất `CANON-PUB-002` (`PUB-002`/`PUB-016` `backend/.env.example::fa87951a8d` `UNKNOWN_REQUIRES_OWNER` + rotate nếu từng live), `22` pending + `32ee88c2`; (2) `INTEGRATION_BRANCH_READY = BLOCKED` & `INTEGRATION_FULL_T3_PASS = NO`: `21` guard freeze/lock C165 lệch có dự kiến (`153 -> 161` files `b78e32a5b94dcca7…`, `e47b13a2da5acda4…`) chờ Owner phê duyệt freeze Candidate 166; (3) Windows CRLF: `auth-account-recovery.test.tsx:234` fail khi `core.autocrlf=true` checkout `AccountSettingsModal.tsx` CRLF (`8/8` pass dưới LF); (4) `EXTERNAL_BACKUP_NOT_CONFIGURED` (`12.718 GiB` tổng cache / `8.036 GiB` gói backup); (5) `MAIN_WORKTREE_DIRTY_OWNERSHIP_CONFLICT` (`<MAIN_REPO_ROOT>` `59` mục dirty untouched) & `VERCEL_DEPLOYMENT_BOUNDARY_RESOLVED = NO` (`hoclieu.tech`); (6) Backlog Session 2 (`ln_064`/`lfa_nf_10` provenance mismatch + `ln_099` conditional clause, `ln_057..063`, `lfa_nf_04..09`, `P75_23/34/47`).

**LOCAL 2026-12-01 — Candidate 165 Release Security Closure & Pre-Merge Gate (`candidate-165-release-security-main-integration`, WT3 `feat/axo-coordinated-hybrid-integration`):** **Đã đóng / Xác nhận mới:** (a) Bảo toàn toàn vẹn Candidate 165 (`lock_cache_identity`, `freeze --verify`, `--verify-historical` PASS, `28/28` SHA-256); (b) Đồng bộ đúng phạm vi `17` approval từ `origin/main` `07c7a705c` vào `publication_exceptions.json` (`31` approved / `22` remaining pending; `13/13` pytest pass), hạ `--head` từ `336 -> 240` dòng; (c) Phân loại đầy đủ `1,972` file / `1,716` blobs (`110.93 MiB`, max `1.24 MiB`, `0` GGUF/ZIP/DB/ignored/PII); (d) Chứng minh `base_hf/Qwen3-0.6B` **có trên đĩa** (`1,448.83 MiB`), `manage_model_artifacts.py:138` chỉ trỏ nhầm đường dẫn kiểm, còn `v9_trainer_state.pt` thiếu thật; (e) Thực thi thật chứng minh **`24/26` ca `bridged_text_skipped_before_planner` thực chất đã `SERVED` và gắn `dynamic_construction` trên sản phẩm** (`evaluate_phase_f_model2_adoption.py` bị lỗi shim), thu hẹp backlog cầu nối xuống chỉ còn `2` ca (`ln_064`, `lfa_nf_10` — `QUOTE_NOT_IN_SOURCE`). **Còn mở / Blocker giữ `PUBLICATION_READY = BLOCKED` & `MAIN_INTEGRATION_COMPLETE = NO`:** (1) `PUBLICATION_READY = BLOCKED` (`--head 240`, `main..HEAD 241`, `origin/main..HEAD 241`: `backend/.env.example` `fa87951a8d` giữ `UNKNOWN_REQUIRES_OWNER`, `8` synthetic test fixtures đã sạch trên `HEAD`, `13` log `PY_TRACEBACK` incl. `12` log trên nhánh WT3, blob `32ee88c2` đề xuất `HISTORY_ONLY`); (2) `MAIN_WORKTREE_DIRTY_OWNERSHIP_CONFLICT` (`main` `eb46ce649` dirty `61` mục `simulation-sharing-export` & `admin-ui-polish` — **untouched**) + `13` xung đột merge trên `69`/`179` commit + cần hậu kiểm Mục XXIII/XXIV sau merge; (3) `EXTERNAL_BACKUP_NOT_CONFIGURED` (`8.036 GiB` model/dataset package); (4) Cảnh báo Vercel auto-deploy `hoclieu.tech` khi `push origin main` (`VERCEL_FRONTEND_DEPLOYMENT_RUNBOOK.md`); (5) Đường dẫn máy phát triển trong `backend/app/simulation/construction/model2_advisor.py:789-790` (`REQUIRES_OWNER_DECISION` hậu merge để giữ freeze C165); (6) Backlog Session 2 hình học: `ln_064`/`lfa_nf_10`, `ln_057..063`, `lfa_nf_04..09`, `P75_23/34/47` ([`SESSION2_BASELINE_HANDOFF.md`](evaluation/geometry/runs/candidate-165-release-security-main-integration/SESSION2_BASELINE_HANDOFF.md)).

**LOCAL 2026-12-01 — Candidate 165 (`local-native-finalization-learned-policy-adoption`, WT3 `feat/axo-coordinated-hybrid-integration`, `CACHE_VERSION 165`, freeze `584548dc0` / `5f6ffdfa7`, test fix `982a5601e`):** **Đã đóng:** (a) Gỡ sạch Gemini runtime khỏi active product & requirements (`0` SDK/API URL/`call_gemini`, legacy route modes fail-closed `503 INVALID_HYBRID_ROUTE_MODE`, ảnh không OCR `503 LOCAL_ONLY_CLOUD_VISION_DISABLED`, sửa `AccountRole("admin")` 500 trên `/api/image/extract`); (b) Đóng toàn bộ `D-144` (`100/100` pos + `44/44` neg), `lfa_nf_12` (`12/12`), `SLM_V9_UNSEEN_40_STRATIFIED` (`30/30` + `10/10`), `Prospective-28` (`20/20` + `8/8`) với `0` wrong-served (không cần Model 1 V10); (c) Sau Quyết định Bước 21 (Phương án 1), thúc đẩy `Arm_C_Runtime_Adaptive_V5` (`trained_policy`, `bd190eae…`, `first_plan_only=1`, `stall_expansions=24`, `share_operator_results=1` + M0 fallback) thành mặc định nguồn trên `CACHE_VERSION 165` (`Prospective-75` `72/75`, `14` wins/`58` ties/`0` losses `sign_p=0.000122`, `fp_exp_mean -32.7%`, `full_p95 +4.0%`, `41/41` multiplan); (d) Profile B mặc định không ghi đè PASS cả Windows (`Parser+DC p95=586.44 ms`, `SLM+DC p95=5646.93 ms` [ghi nhận thẳng Phase I `8594.23 ms`]) lẫn Linux Docker `axo-backend-c165:model1` `4c/4g --network none` có `libgomp1` (`Parser+DC p95=589.72 ms`, `SLM+DC p95=6872.83 ms`, `cgroup=1323.8 MiB`), `ext_cdn=0` (`19/19` E2E), `5/5+1/1` demo, `manage_model_artifacts --verify-backup-restore PASS`; (e) Căn chỉnh 4 file test cũ trước `f00231a4a` (`982a5601e`). **Còn mở / Chuyển giao Session 2 & Chặn phát hành:** (1) `PUBLICATION_READY = BLOCKED`: `--range 6da4aeb10..HEAD = 0` vi phạm (`PASS`), nhưng `--head`, `main..HEAD` và `origin/main..HEAD` bị chặn bởi `39` mục `PENDING_OWNER_DECISION` trong `publication_exceptions.json` (`17` đã duyệt trên `origin/main` `07c7a705c`, `10` pending trên `origin/main` gồm `backend/.env.example`, `12` branch-only logs) + blob lịch sử `32ee88c2` (`PUBLICATION_OWNER_DECISION_PACKAGE.md`); (2) **Session 2 Geometry Handoff (ngoài scope đổi trọng số/planner trong Candidate 165):** trên `Bridged_D144_DC_and_LFA12` còn `26` ca skip ở pre-planner bridge (`20` `D144_DC` + `6` `LFA12`: `BRIDGE_QUOTE_NOT_IN_SOURCE` ×18, `BRIDGE_UNGROUNDED_VALUE` ×4, `BRIDGE_SOURCE_PREMISE_UNREAD` ×2, `NO_LOCAL_PAYLOAD` ×1, `BRIDGE_CONDITIONAL_CLAUSE` ×1) và `13/63` ca unsolved trong `DynamicConstructionPlanner` (`ln_057..ln_063` `orthogonal_projections` `MISSING_PRECONDITION` + `lfa_nf_04..09` hình nón/trụ/mặt cầu ngoài miền đa diện — đã phục vụ đúng trên Route D), còn trên `Prospective-75` (`72/75` `Arm C`) còn `3` ca unsolved: `P75_23_int_mid_sq` (`NO_PLAN_FOUND_WITHIN_BUDGET`/`UNVERIFIED_CONSTRUCTION`), `P75_34_proj_cuboid_foot` (`NO_PLAN_FOUND_WITHIN_BUDGET`), `P75_47_mg_rtri` (`SEARCH_RESOURCE_LIMIT` khi stall ở `24` expansions -> `SWITCH_TO_M0_ON_STALL`); (3) **Di sản & Vận hành:** `EXTERNAL_INDEPENDENT_VALIDATION = NOT_MEASURED` (H-1), `EXTERNAL_BACKUP_NOT_CONFIGURED`, thiếu `base_hf_local_dir` & `v9_trainer_state` trên đĩa cho LoRA resume (inference GGUF không ảnh hưởng), chưa có `LocalImageOcrBoundary` cho ảnh scan (`503` an toàn).

**LOCAL 2026-11-30 — Stage 2 Candidate 162 (`production-runtime-default-cutover`, WT3, `CACHE_VERSION 162`, `1a3acf821`):** **Đã đóng:** (a) Bật mặc định nguồn `AXO_DYNAMIC_CONSTRUCTION_MODE="experimental"` (Optimized M0, `process` worker, routes `off`, `133/133` Linux P4 `EQUIVALENT`, `16/16` E2E, rollback `off` kiểm chứng); (b) Linux P4 Model 1 `llama.cpp b12470` + `AxoV9` (`140/140`, M1+DC `p95 = 4.164,2 ms`, `1.222,5 MiB`, SIGKILL recovery); (c) `IP3NM11` `height-invariance-certificate/2`; (d) `_cached_regex` parser HTTP DC=off `144,96 ms` Linux / `154,61 ms` Windows; (e) `cache_clear.py --de` khớp cả hàng `:route-d:dyn:*`; (f) blob lịch sử `32ee88c2` phân loại `SYNTHETIC_TEST_CREDENTIAL` và đã sửa ở `HEAD` (`30a8a7eb2`). **Còn mở / Chặn phát hành:** (1) **Mới phát hiện qua Targeted Live (`0/20` natural fallback):** `GOAL_TARGET_ALTERNATIVES` (`typed_fact_next.py`) thiếu `['solid_id']` cho `radius`/`lateral_area`/`area` trong khi prompt Gemini (`typed_fact_next_extraction.py`) chỉ mẫu `target=['solid_id=s1']` cho thể tích ⇒ `INVALID_MATH_GOAL` (×15), `BRIDGE_UNSUPPORTED_CURVED` (×4), `UNGROUNDED_VALUE` (×1) và từ chối `tg_lp_ip3l04` trên `live` ⇒ `HYBRID_ROUTE_MODE` giữ mặc định `"live"`; (2) G3 `local-only` 0,757 < 0,95 & `EXTERNAL_INDEPENDENCE = NOT_MEASURED`; (3) Model 2 `MODEL2_DEFAULT_BLOCKED` (`v3_s1` chậm hơn M0 trên `D2`/`test4`, giữ opt-in); (4) `POST /api/image/extract` admin 500 pre-existing (`ADMIN_IMAGE_EXTRACTION_PROPOSAL.md`); (5) Linux `2 vCPU` không đạt (`p2-t2`), `4 vCPU` concurrency `4×5` 2 ca SLM âm >30s trả `503 LIVE_AI_DISABLED` khi `ALLOW_LIVE_AI=0`; (6) Publication `BLOCKED` (39 ngoại lệ lịch sử + blob lịch sử `32ee88c2` chờ Owner). Chi tiết: [`evaluation/geometry/runs/production-runtime-default-cutover/FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/production-runtime-default-cutover/FINAL_MASTER_REPORT.md).

**LOCAL 2026-11-28 — Phase 12 (`semantic-grounding-adaptive-construction`, WT3, `CACHE_VERSION 161`):** Mở: (1) G3 cục bộ 0,757 < 0,95 — Source Gate / câu chữ học sinh (20/40); (2) fallback Gemini của `local-first` chưa nghiệm thu với nhà cung cấp thật; (3) Model 1 trên Linux llama.cpp NOT_MEASURED; (4) parser HTTP p95 692 ms > 500 ms, Model 1 HTTP p95 dao động 5,8–11,2 s; (5) Model 2 `trained_policy` chậm hơn M0 trên đường móc thật (p50 ×1,35, p95 ×1,10) và bộ điều khiển k=0 lệch tiền đăng ký; (6) IP3NM11: phục vụ đáp số bất biến theo chiều cao mà không gắn chứng chỉ bất biến; (7) **có sẵn từ trước, cả trên `main`:** `POST /api/image/extract` với tài khoản admin trả 500 (`main.py::_cong_luot_thu` gọi `Role(user.role)`, `Role` không có `admin`); (8) dựng hình động chưa đo sau tuyến `live` thật. Chi tiết: `evaluation/geometry/runs/semantic-grounding-adaptive-construction/FINAL_MASTER_REPORT.md` §9.

**LOCAL 2026-11-28 — Local-first cutover acceptance (WT3, `CACHE_VERSION 160`):** Mở: (1) câu chữ học sinh (student-natural 13/20 trên tập mới) — Source Gate không đọc được ⇒ Model 1 không phục vụ được dù hạ đúng; cần tập do người ngoài viết để mở rộng normalizer có kiểm chứng; (2) Model 1 p95 10,6–16,7 s, một khe suy luận ⇒ p95 26 s dưới 4 client; (3) `HYBRID_ROUTE_MODE=local-first` hứa Model 1 nhưng chỉ chạy parser → Gemini; (4) dựng hình động chưa đo sau tuyến `live`; (5) Linux / CPU giới hạn NOT_MEASURED; (6) đọc ảnh/scan vẫn cần Gemini; (7) `test_p1_minimal_counterfactual_pairs_all_dimensions` gọi AxoV9 thật với hạn 10 s — đỏ khi tải nặng trong bộ test dài, xanh khi chạy riêng. Đã đóng: lộ mã máy `ln_A_A'` ở bước dựng (`dc7e22b82`). [Báo cáo](evaluation/geometry/runs/local-first-cutover-acceptance/FINAL_MASTER_REPORT.md).

**LOCAL 2026-11-27 — Final main synchronization & release candidate (WT3 `feat/axo-coordinated-hybrid-integration`, merge main `9809ece5c` = `4aad4bd84`, freeze `b0bb8e8fa` (145 file, tree `39950c4f6a357ced…`, `CACHE_VERSION 159`), Full T3 PASS trên `eb9e7254e`):** Owner chốt: merge main vào WT3 và giữ main đứng yên; ghi ngoại lệ xuất bản ở trạng thái PENDING + lệnh cho owner; giữ 159 + re-freeze; bật Docker. Main mang landing/Vercel, bảo mật auth/CORS/CSRF, deps (Pillow 13), đóng gói VPS và một freeze governance riêng CACHE 158 (lưu ở `archive/`); guard governance của main được neo lại vào dòng tích hợp (159, lõi không đổi so với freeze trước merge). Guard CSRF của main lộ lỗi HARNESS: gateway E2E viết lại `Host` ⇒ mọi POST 403 (đã sửa harness Session 2; `verify-hybrid-product-e2e.mjs` còn lỗi). Worker G1–G9 đạt lại (health p95 N=16 1 940 → 56 ms), Linux 2CPU/1 worker và 4CPU/2 worker đạt, trình duyệt 6/6 + landing/auth/admin đạt, node harness 154/156 0 lỗi. Publication vẫn BLOCKED: 12 log lịch sử Session 2 (240 traceback, đã kiểm toán: không bí mật/PII) chờ owner duyệt 12 entry. Báo cáo: [`evaluation/geometry/runs/final-main-sync-release-candidate/FINAL_RELEASE_CANDIDATE_REPORT.md`](evaluation/geometry/runs/final-main-sync-release-candidate/FINAL_RELEASE_CANDIDATE_REPORT.md).

**LOCAL 2026-11-27 — Construction worker isolation & integrated candidate (nhánh `feat/axo-coordinated-hybrid-integration` = WT3, merge Session 2 `1a7d0d408`, sản phẩm cuối `e7fe3f0e1`, freeze `6cf9a0802` (145 file, tree `c7adfc72903136c3…`), `CACHE_VERSION 159` giữ nguyên, Full T3 PASS trên `531a6cf60`):** Owner chốt trong phiên: tiếp quản WT3, giữ 159 + re-freeze, worker pool là chế độ mặc định nếu qua cổng, bật Docker để đo Linux. Đã nhập phần Session 2 còn thiếu (`e2852fd04`/`d6f473e31`/`e53cd6ebd` + harness) bằng một merge — 3 xung đột code thật với P4 của WT3 (đánh giá "0 xung đột" trước đó chỉ đúng với Session 1); hoà giải ngữ nghĩa: comparator `/2` coi đơn vị `"1"` ≡ `None` (bài số thuần trước đó không bao giờ gắn plan), `analyze_text` ghép Adapter /4 với đúng payload planner dùng. Tìm kiếm dựng hình chạy trong pool tiến trình spawn bền (`construction/worker_pool.py`, cỡ = sức chứa admission, `AXO_CONSTRUCTION_EXECUTION=inline` là rollback): Windows N=16 `/api/health` p95 2 292 → 31 ms (−98,7 %), Linux container 4 CPU/4 GiB 932 → 17 ms; đáp số/plan giống hệt inline (IPC 37/37); worker không mồ côi khi API chết cứng (đã sửa), tắt êm 0 tiến trình sót. accept4 Tier C 38/38, accept3 37/37, 0/212 tương đương sai; 8 phản ví dụ "missing" của lập phương mỗi split nay được phục vụ ĐÚNG (cạnh còn lại vẫn xác định khối — nhãn sai của bộ sinh, không phải phục vụ sai). E2E 10/10. Còn chặn: push cần owner miễn trừ 220 dòng traceback trong log lịch sử Session 2; `main` đã tiến 5 commit chưa nhập; bật production cần review riêng. Báo cáo: [`evaluation/geometry/runs/construction-worker-isolation/FINAL_INTEGRATION_REPORT.md`](evaluation/geometry/runs/construction-worker-isolation/FINAL_INTEGRATION_REPORT.md).

**LOCAL 2026-11-27 — Session 2 final runtime closure: admission control, route gating, exact answer agreement (AXO SESSION 2, branch `feat/dynamic-construction-planner-model2`, product `e53cd6ebd`, T3 subject `7f2291fc7`):** Owner chốt trong phiên: route `/api/simulation/construction/*` sau cờ `AXO_CONSTRUCTION_ROUTES` (mặc định `off` ⇒ 404 trước khi đọc body; `authenticated` dùng `get_caller`; `open` cho test), giới hạn body/độ sâu/số fact, client không nâng được advisor Model 2 (trước đây gọi được Needle 3/local LLM trên route công khai); admission dùng chung theo tiến trình (`construction/admission.py`, K=2, không hàng đợi; route 503 `CONSTRUCTION_CAPACITY_EXHAUSTED`, hook `/api/analyze` bỏ qua và vẫn phục vụ Hybrid). So khớp đáp số CHÍNH XÁC ba trạng thái (`construction/answer_equivalence.py`: định danh mục tiêu, giá trị chính xác, cos² chỉ trên [0°,90°]) thay so chuỗi: accept3 gắn plan 34→37/37, accept4 mới (đăng ký trước) 38/38, 0/212 tương đương sai. Sửa: hook trước đây KHÔNG chạy trên `/api/analyze` thật (payload là model, không phải dict); không cache phản hồi bỏ plan vì lý do tạm thời; tia góc nhị diện làm Scene3D tự từ chối; hậu tố cache `:dyn:` phủ cả Scene3D bridge `/2`. E2E cuối 15/15 (Tier C-offline thật qua `/api/analyze`: usable p50 364 ms). Full T3: chỉ 12 guard đóng băng ⇒ `BLOCKED_BY_EXPECTED_FREEZE_DRIFT`. Còn mở: GIL convoy làm chậm route nhẹ khi có tải dựng hình (chặn bật production), Linux `NOT_MEASURED`. venv dùng chung bị tiến trình ngoài làm hỏng — đo bằng venv riêng. Báo cáo: [`docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/optimized-engine-final-runtime-closure/FINAL_MASTER_REPORT.md).

**LOCAL 2026-11-27 — Coordinated integration, shared contract closure & Candidate 159 (`feat/axo-coordinated-hybrid-integration`, `product = eef3e4cba`, `freeze = 52c4497d9`, `142` files, `CACHE_VERSION = 159`, `live` default & `AXO_DYNAMIC_CONSTRUCTION_MODE = off` / `AXO_MODEL2_ADVISOR_MODE = off` preserved):** **Đã khép ở cấp tích hợp mã nguồn:** (1) Hợp nhất Session 1 (`c05c1c886`) + Session 2 (`fe49da315`) & khép 4 thay đổi hợp đồng dùng chung `P1` (`af9ab7be4`), `P2` (`c03c0086d`), `P3` (`cbb6c6840` + `eef3e4cba`, tổng quát hóa lập phương từ đường chéo `C10`), `P4` (`83249b9d4` + `fbe46ecad`, móc `/api/analyze` cho `TypedFactNextPayloadV2` & đồng nhất đơn vị `'1'`); (2) Đối soát `56/58` vs `57/58` Holdout-7 và đóng `POST_SHUTDOWN_METADATA_SERIALIZATION_BUG` (`5d72eb968`); (3) Khóa `CACHE_VERSION = 159` (`5de9df79…`), freeze `EVALUATION_CANDIDATE.json` sạch (`--verify` & `--verify-historical` PASS, `0` sửa file niêm phong), cập nhật 3 template C21 (`PENDING_OWNER_DECISION`), và **đạt `FULL_PRODUCT_GATE_PASS`** trên cây sạch (`acfac1b1f`, `1674.7s`: `15,381` backend passed / `0` failed, `190/190` / `2,306/2,306` Vitest, build/demo/crash `PASS`). **Còn mở / Chặn quyết định production (`NO-GO`):** (1) `INDEPENDENT_PROSPECTIVE_BLIND = BLOCKED_MISSING_INDEPENDENT_DATASET` (`N=120–160` + `PENDING_THRESHOLD_APPROVAL`); (2) `GEMINI_PAIRED_COMPARISON = BLOCKED_LIVE_COMPARISON_APPROVAL` & `GEMINI_L4_L5_LIVE_CAPTURE = BLOCKED_LIVE_CAPTURE_APPROVAL`; (3) `PHYSICAL_LOW_END_4_8_GIB = NOT_MEASURED` & `PHYSICAL_LINUX_CONTAINER = NOT_MEASURED`; (4) `MODEL2_MARGINAL_GAIN_VERIFIED = FAIL` (`Needle 3` `870.17 ms` / `Policy V3` `p95 994.779 ms` không vượt `M0`/`M5`, giữ `EXPERIMENTAL`); (5) `check_publication_safety --range 08b40cc3c..HEAD` ghi nhận `20` dòng `PY_TRACEBACK` trong log lịch sử Session 2 `optimized-engine-production-hardening/receipts/full_t3_176c70cda.log` (chờ Owner miễn trừ hoặc dọn log lịch sử trước khi push); (6) `MAIN_MERGE_READINESS = BLOCKED` chờ Owner duyệt. Báo cáo: [`FINAL_INTEGRATION_REPORT.md`](evaluation/geometry/runs/axo-coordinated-integration-candidate159/FINAL_INTEGRATION_REPORT.md).

**LOCAL 2026-11-27 — Optimized engine adoption, production hardening & `/api/analyze` dynamic construction (AXO SESSION 2, branch `feat/dynamic-construction-planner-model2`, `5b8a43564` + `176c70cda`):** Owner chốt trong phiên: engine mặc định của tuyến dựng hình = R1 (guard cấu trúc) + O2 (tái dùng kết quả toán tử) — y hệt R0 120/120 trên test2/dev2/accept3, full-bundle 0.165× legacy; O1 chỉ opt-in (không tương đương quỹ đạo: điểm phân kỳ tự nhiên ở `dev2_F12_cube_026`); rollback `legacy-r1`. Sửa lỗi sản phẩm: import gói construction từng `setdefault ALLOW_LIVE_AI=0` lúc khởi động app ⇒ `/api/analyze` live thành 503. R1 nay chặn cả trạng thái đầu + metric Gram (đầu vào client); R0 mù 1/3/15 lượt ở N=2/4/8. Móc `/api/analyze` (`adapter4_route.py` + hậu tố cache `main.py`) đã áp, cờ `AXO_DYNAMIC_CONSTRUCTION_MODE` vẫn `off` ⇒ envelope y hệt, `CACHE_VERSION` 158 không đổi; khi bật chỉ gắn plan có đáp số trùng Hybrid. Tên đối tượng cho học sinh từ hình học (`graph.learner_display_names`) — hết lộ `dt_target_2`. 5 toán tử Registry hoãn = wrapper Kernel đã kiểm. accept3 (120 bài mới, đăng ký trước): 0 phục vụ sai, 360/360 phản ví dụ bị từ chối; E2E 10/10 trên `176c70cda`. Full T3: chỉ 12 guard đóng băng đỏ (y hệt base) ⇒ `BLOCKED_BY_EXPECTED_FREEZE_DRIFT`. Chưa có admission control cho route dựng hình. Báo cáo: [`docs/evaluation/geometry/runs/optimized-engine-production-hardening/FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/optimized-engine-production-hardening/FINAL_MASTER_REPORT.md).

**LOCAL 2026-11-27 — Search-engine optimization, structural resource guard & Model 2 V3 (AXO SESSION 2, branch `feat/dynamic-construction-planner-model2`):** engine tối ưu opt-in (`SearchBudget(resource_guard="structural", reuse_operator_results, skip_duplicate_plan_verification)`, env `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized`) cho output y hệt legacy trên 628/628 bài và nhanh ~8× trọn gói (test2 full total 37.3→5.0 s; p95 /2 844→102 ms); guard `tracemalloc` cũ tốn 4–6× và MÙ khi chạy đồng thời (7/12) — vẫn là mặc định, thay thế `PENDING_OWNER_APPROVAL`. Bộ điều khiển C* (guidance tới plan đầu, chuyển M0 khi chững 20, không restart) xoá lãng phí fallback (đa plan ≈ M0). V3 (train_v2 ∪ 117 correction dev2) trên test2 mới 120 bài/3 họ chưa thấy: plan đầu 668 vs M0 850, V2 750, đối chứng ≈740; 0 lệch đáp án; nhưng latency p50 1.27× ⇒ `MODEL2_NO_INCREMENTAL_PRODUCT_GAIN`, V3 thử nghiệm. Mặc định không đổi. Báo cáo: [`docs/evaluation/geometry/runs/search-engine-optimization-model2-v3/FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/search-engine-optimization-model2-v3/FINAL_MASTER_REPORT.md).

**LOCAL 2026-11-26 — Trainable Model 2 construction policy (AXO SESSION 2, branch `feat/dynamic-construction-planner-model2`):** Model 2 là chính sách xếp hạng ứng viên trong tìm kiếm best-first (`backend/app/simulation/construction/policy.py`, linear 70 tham số, suy luận stdlib, artifact ghim SHA-256) — chỉ đổi ưu tiên, không thêm/bớt trạng thái; mọi bước vẫn qua kernel chính xác + L0–L4; cạn ngân sách ⇒ chạy lại M0. V1 (4 họ đáy tứ giác) ≈ M0 trên test; V2 = train ∪ 154 correction đã kiểm chứng từ lỗi V1 trên dev: test 120 bài (3 họ tam giác chưa thấy) số mở rộng tới plan đầu 298 vs M0 339 (14/101/0, CI95 [−0.635, −0.148]), ngân sách chặt tốt hơn ở 6/6 mức, 0 lệch đáp án, bộ lộ /1 40/40 · 37/40 · /2 60/60 · S2 48/48 không đổi; đối chứng dữ liệu ≈ V1. Không có lợi ích độ trễ end-to-end; `tracemalloc` của planner chiếm ~4–6× thời gian M0 (chẩn đoán, chưa sửa). Needle 3 fine-tune `UNSUPPORTED_OR_NOT_VERIFIED`. Mặc định giữ `AXO_MODEL2_ADVISOR_MODE="off"`; V2 là opt-in `trained_policy`. `INTERNAL_PROSPECTIVE`; `FULL_PRODUCT_GATE = BLOCKED_BY_EXPECTED_FREEZE_DRIFT` (142 vs 127). Báo cáo: [`docs/evaluation/geometry/runs/trainable-construction-policy/FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/trainable-construction-policy/FINAL_MASTER_REPORT.md).

**LOCAL 2026-11-22 — Dynamic Construction Planner /2 product integration, Scene3D E2E & Needle 3 validation (AXO SESSION 2, `feat/dynamic-construction-planner-model2`):** **Closed in Session 2:** Docker-safe product package `backend/app/simulation/construction/` (`14` Python files incl. `needle3_worker.py`, `0` `experimental` imports, `/api/simulation/construction/{plan,step/select,analyze-text}` mounted via `step_edit_router.py`); `/2` holdout raised to **`60/60`** (closing `HN11` dual-path via Union-Find `_check_explicit_edge_contradictions` alongside `H17`, `H44`, `HN04`, `HN05`, `HN13`, `HN14`), `40/40` (`v1`), `37/40` (`v2` separating `D02–D04` `DEGENERATE_CONSTRUCTION`), `48/48` cold prospective, and `OPERATOR_SPECS` contract audit for all `23` operators (`14` direct `/33`, `4` wrapped, `5` deferred); official **`Needle 3`** verified offline on Windows CPU (`cactus-compute==4.2.6`, `libcactus.dll 4.1.4`, `CACTUS_TELEMETRY=0`, `HF_HUB_OFFLINE=1`, inert dict tools, `21/21` security/fault suite, non-circular fair comparison against `M0`/`M5`/`M1`/`M2` on uncontended CPU); live Chromium Playwright Scene3D E2E (`8/8` flows) + `ConstructionPlanSwitcher.tsx` keyboard navigation + `SimulationWorkspace.tsx` plan-switch step-reset fix + `18/18` E2E acceptance. **Open / Deferred after Session 2:** (1) `MAIN_ANALYZE_INTEGRATION = BLOCKED_SHARED_CONTRACT_APPROVAL` — coordinated wiring into locked `adapter4_route.py` and promotion of `5` deferred `/33` operators documented in [`SHARED_CONTRACT_CHANGE_PROPOSAL.md`](evaluation/geometry/runs/dynamic-construction-planner-model2/SHARED_CONTRACT_CHANGE_PROPOSAL.md); (2) `FULL_PRODUCT_GATE = BLOCKED_BY_EXPECTED_FREEZE_DRIFT` (`141` vs `127` pre-refreeze drift `3704c5adf323327b…` vs `7bd85b6e2c8719e4…`; `--verify-historical` PASS); (3) `Needle 3` exhibits `53.3%` Task A tool-call fallback rate (`45.8%` Task B preference) so default stays `"off"` (`M5` recommended opt-in, `needle3` optional experimental); (4) `EXTERNAL_INDEPENDENCE = NOT_MEASURED` & full `/api/analyze` soak remain for coordinated post-merge validation. Evidence: [`FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/dynamic-construction-planner-model2/FINAL_MASTER_REPORT.md).

**LOCAL 2026-11-27 — Model 1 Evidence Integrity & Full Regression Recovery (`tree = 378be3b7…`, Session 2 `f1ef150bb` `0` overlap):** Đã đóng dứt điểm 2 sự cố mở từ đợt trước: (A) chênh lệch SHA-256 trong `PERFORMANCE_AND_LOW_END_REPORT.json` (`AxoV9` chạy thật, lỗi metadata `model_key=None` sau `shutdown()` đã sửa qua `loaded_model_identity()` + `verify_runtime_model_identity()`, `BENCHMARK_REVALIDATION.json` mới xác minh SHA-256 + log `llama-server`); (B) 6 timeout Frontend Vitest đã phục hồi `189/189` (`2,302/2,302`) trong 2 lượt đứng riêng và trong Fresh Full T3 (`110.3s`). **Blocker giữ `FULL_T3_NOT_PASSED` & `PRODUCTION_REPLACEMENT_READINESS = NO-GO`:** (1) `BLOCKED_PENDING_COORDINATED_FREEZE` (`12` guard đóng băng) + `test_cat16` (`working_tree_clean = false`); (2) `BLOCKED_MISSING_INDEPENDENT_DATASET` (`N=120–160`) & `PENDING_THRESHOLD_APPROVAL` + chưa có paired Gemini-vs-AxoV9 eval; (3) `PHYSICAL_LOW_END_NOT_MEASURED` & `PHYSICAL_LINUX_NOT_MEASURED` (Docker daemon tắt); (4) `BLOCKED_LIVE_CAPTURE_APPROVAL` (Gemini `L4`/`L5` P2) + P1/P3 shared-contract integration. Chi tiết: [`FINAL_TECHNICAL_REPORT.md`](evaluation/geometry/runs/model1-evidence-integrity-regression-recovery/FINAL_TECHNICAL_REPORT.md).

**LOCAL 2026-11-22 — Model 1 independent acceptance & integration readiness (uncommitted working tree on `a4fd6fb02`, `tree = e20beb16…`, `0` shared-contract diffs):** Đã sửa & kiểm chứng `BUG-A1` (`char_orig_map` span backtracking `6/6`), `BUG-A2` (tetrahedron/cube non-edge metric non-fabrication `3/3`), P1 `10/10` counterfactuals, `4/4` adversarial SLM JSON rejections, và `12/12` runtime reliability (gồm live server crash kill+restart & `504` hung-socket timeout) + WSL2 Debian POSIX helpers. **Blocker giữ `NO-GO` chuyển mặc định:** (1) `INDEPENDENT_PROSPECTIVE_BLIND = BLOCKED_MISSING_INDEPENDENT_DATASET` (`PROSPECTIVE_ACCEPTANCE = NOT_MEASURED`, `EXTERNAL_INDEPENDENCE = NOT_MEASURED`, `PENDING_THRESHOLD_APPROVAL`); (2) `PHYSICAL_LOW_END_4_8_GIB = PHYSICAL_LOW_END_NOT_MEASURED`; (3) `PHYSICAL_LINUX_CONTAINER = PHYSICAL_LINUX_NOT_MEASURED`; (4) Proposals `P1` (`model1_semantic_fingerprint` trong `runtime_identity.py`), `P2` (Gemini `L4`/`L5`), `P3` (`C10` cube-from-diagonal Kernel) sẵn sàng cho đợt tích hợp chung với Session 2 (`bf48cbe8a`). Chi tiết: [`FINAL_ACCEPTANCE_REPORT.md`](evaluation/geometry/runs/model1-independent-acceptance/FINAL_ACCEPTANCE_REPORT.md).

**LOCAL 2026-11-22 — Session 1 Model 1 text capability, semantic grounding & performance (`feat/model1-text-capability-performance` from `08b40cc3c`, unmerged/unpushed):** Resolved 32/33 Holdout-7 baseline NLU/clause-split/GBNF/span-alignment/lowering failures within Session 1 ownership (`46/58 -> 57/58` E2E, `25/58 -> 56/58` isolated `AxoV9`, `0` wrong-served, `22/22` neg safe; fresh 30-case internal generalization `20/20` E2E / `17/20` isolated SLM / `10/10` neg safe), pinned Linux Ubuntu x64 `llama.cpp b12470` (`84a3de67…`), added checksum-verified GGUF backup/mirror provisioning, end-to-end deadline (`LOCAL_ROUTE_DEADLINE_S` + `504 LOCAL_SLM_TIMEOUT` queue wait), and `compute_model1_semantic_fingerprint()` on all Model 1 local caches. **Still open / Deferred to Shared Contract & Owner:** (1) `PROSPECTIVE_ACCEPTANCE = NOT_MEASURED` & `EXTERNAL_INDEPENDENCE = NOT_MEASURED` (needs independent teacher/student blind dataset); (2) `SHARED_CONTRACT_CHANGE_PROPOSAL.md` P1 (wire `compute_model1_semantic_fingerprint()` into `runtime_identity.py` + coordinated `CACHE_VERSION` bump & `EVALUATION_CANDIDATE.json` re-freeze with Session 2), P2 (live Gemini `L4`/`L5` pre-normalize hook + 2-call capture/fix in `typed_fact_next_extraction.py`), P3 (`C10` cube-from-space-diagonal Exact Kernel/Planner derivation); (3) Physical Linux container execution & hosted GGUF mirror (`PHYSICAL_LINUX_EXECUTION = NOT_MEASURED`, `PRODUCTION_DEPLOYMENT_VERIFIED = NO`). Report: [`FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/model1-text-capability-performance/FINAL_MASTER_REPORT.md).


**LOCAL 2026-11-22 — Final direct merge & two-session bootstrap (AXO HYBRID /20, latest):** `feat/model1-final-text-acceptance` merged into `main` with one `--no-ff` merge `3104635db` (first parent `dde2dcfd9` = `main` already containing `feat/axo-hero-enter-portals`; second parent `46f87eaec`; local rollback tag `pre-model1-merge` → `dde2dcfd9`, not pushed), then `a66ec7936` (docs test pins candidate file count), `4978ac01f` (auth CLI test reads UTF-8 on Windows), `f2cc62b1e` (**evaluation candidate re-frozen** at the merge: CACHE 158, 127 files, tree `7bd85b6e…`; Candidate 158 results stay attributed to `2bb0211a1`/`bdb737bb…`) and `e6ba1fea1` (3 PENDING C21 templates re-bound, still PENDING). Authoritative detached **Full T3 PASS on `e6ba1fea1`** (15,200 pytest, 189 files/2,302 vitest, build, demo 5/5+1/1, crash 6/6). Publication range gate PASS after the Owner approved the 11 exact /18 synthetic-password exceptions. Live Gemini smoke (5 calls) INCONCLUSIVE 3/5; paired diagnosis (4 calls) shows `main` refuses L4/L5 identically (shared transport-normalization limit, not a regression); Owner merged on that evidence. **Model 1 text acceptance stays FAIL** (Holdout-7), `HYBRID_ROUTE_MODE=live` default, `LOCAL_TEXT_MODEL1_VERIFIED=false`. Evidence: [`docs/evaluation/geometry/runs/final-direct-merge-two-session-bootstrap/FINAL_MASTER_REPORT.md`](evaluation/geometry/runs/final-direct-merge-two-session-bootstrap/FINAL_MASTER_REPORT.md). **Open after /20:** (1) live route refuses L4/L5 (`INVALID_TYPED_FACT_NEXT` in transport normalization) on `main` and branch alike → Session 1; (2) Holdout-7 FAIL groups (colloquial 1/10, quote grounding) → Session 1; (3) hero-portals publication hit `frontend/scripts/accept-landing-cutover-and-admin.mjs:402` (already on `origin/main`, owner of that work to classify); (4) the hero-portals freeze contract vs CLAUDE.md §4.5 re-freeze rule needs one owner wording.

**LOCAL 2026-11-21 — Authoritative measurement, Holdout-7 prospective acceptance & pre-merge closure (AXO HYBRID /19):** branch `feat/model1-final-text-acceptance` from `/18` `cf0b646f5` (Candidate 158 `2bb0211a1` / freeze `b92b68a94` unchanged; root `.gitattributes` `b10c0a1e4` fixes Windows CRLF checkout of `V12_ACCEPTANCE_MANIFEST.json`). **Closed:** authoritative detached `Full T3` on `measure-model1-c158` (`FULL_PRODUCT_GATE_PASS`, `AUTHORITATIVE_DETACHED_COMPLIANCE = VERIFIED`, `15,178` pytest / `203/2,345` Vitest), offline Gemini downstream replay parity (`82/82` identical across 5 corpora), and `0` new publication-safety hits (`cf0b646f5..HEAD = PASS`). **Open / Failed / Blocked:** Candidate 158 **FAILED** prospective Class-B **`Holdout-7` (`58+22`)** (`END_TO_END_SYSTEM_SCORE = 46/58 = 0.7931 < 0.85`, `CANDIDATE_FALLBACK_SCORE = 3/15 = 0.2000 < 0.50`, isolated `INDEPENDENT_SLM_SCORE = 25/58 = 0.4310 < 0.60`, `learner_colloquial 1/10`, `teacher_wording 12/15`; `22/22` neg safe, `46/46` valid, `10/10` UI, `0` external calls), leaving `LOCAL_TEXT_MODEL1_VERIFIED = FALSE (158)` and blocking acceptance (`H7-Fail`). Also still open: `D4` `ISSUE-EVAL-PUBLICATION-SAFETY-SYNTHETIC-TEST-PASSWORDS` (`12` frozen `/10–/12` hits / `11` pairs + `96` main pending -> `BLOCKED_OWNER_DECISION`), `EXTERNAL_INDEPENDENCE = NOT_MEASURED` (`D5`), `LIVE_GEMINI_API_SMOKE = NOT_MEASURED` (`D7`), Linux/GGUF/low-end hardware readiness (`D6`), and `MAIN_MERGE_READY = FALSE` (`D1–D7`). [Report](evaluation/geometry/runs/model1-final-text-acceptance/FINAL_MASTER_REPORT.md) · [`PROSPECTIVE_TEXT_ACCEPTANCE.json`](evaluation/geometry/runs/model1-final-text-acceptance/PROSPECTIVE_TEXT_ACCEPTANCE.json)

**LOCAL 2026-11-21 — Model 1 final acceptance & pre-merge closure (AXO HYBRID /18):** branch `feat/model1-final-acceptance-premerge` from `/17` `6789da55a` (shared worktree; `main` = `origin/main` `bc6ff5e33` untouched; no merge/push/tag; no product change, no Full T3 re-run). Candidate 158 identity VERIFIED (freeze `bdb737bb…`, CACHE 158, GGUF `73f1484b…`, 579 regression tests). Prospective and external acceptance `NOT_MEASURED` (no unexposed data; no dataset invented; `/16` thresholds pre-registered, evaluator template ready) ⇒ `LOCAL_TEXT_MODEL1_VERIFIED` stays TRUE (157) / NOT_VERIFIED (158). Publication: 0 true secrets; 12 branch-added synthetic test-password hits (11 path/blob pairs) proposed as exact PENDING exceptions; main's 96 still pending ⇒ gate `BLOCKED_OWNER_DECISION`. Authoritative detached measurement `NOT_VERIFIED` (D3). Merge audit: 401 commits, FF-able, no migration; the shared Source Gate/Planner/Kernel also change the `live` route, not run live on 158 (D7). Rollback corrected (`--no-ff` + `revert -m 1`, or tree-restore commit). Verdict `BLOCKED_BY_INDEPENDENT_EVIDENCE`; owner decisions D1–D7. [Report](evaluation/geometry/runs/model1-final-acceptance-premerge/FINAL_MASTER_REPORT.md). `ISSUE-EVAL-PUBLICATION-SAFETY-SYNTHETIC-TEST-PASSWORDS` now has an exact proposal (evaluation/geometry/runs/model1-final-acceptance-premerge/PUBLICATION_EXCEPTION_PROPOSAL.json, still PENDING).

**LOCAL 2026-11-21 — Local Model 1 integration readiness & routing integrity (AXO HYBRID /17):** branch `feat/model1-integration-readiness` from `/16` `3a39a1ea4` (shared worktree; `main` `bc6ff5e33` untouched, not merged/pushed; text only, OCR/Vision postponed). Candidate 157 integrity VERIFIED and reproduced (Holdout-6 64/72). Routing audit: `/16` kept the pairwise-perpendicular synonym out of the parser to preserve the SLM stratum, and the parser read "Độ dài XY = v" as a goal; both fixed in `2bb0211a1` → candidate **158** (`CACHE_VERSION 158`, freeze `b92b68a94`, tree `bdb737bb…`), Full T3 PASS (15,178 / 2,345), exposed-set regression 0 changes in served negatives, 12 fewer SLM calls on Holdout-6 + SLM-Ind-3; SLM-first loses 16 cases. Dev-host capacity: ≈ 10–13 deterministic req/s, ≈ 0.24 SLM req/s, queue 4 then 503 `LOCAL_SLM_BUSY`; runtime Windows-only and GGUF unhosted (VPS blockers). `LOCAL_TEXT_MODEL1_VERIFIED` = TRUE (157) / NOT_VERIFIED (158) · `EXTERNAL_INDEPENDENCE = NOT_MEASURED` · `MAIN_MERGE_READY = FALSE` (owner decisions D1–D6) · verdict `READINESS_WITH_EXPLICIT_BLOCKERS`. [Report](evaluation/geometry/runs/model1-integration-readiness/FINAL_MASTER_REPORT.md). New open items: `ISSUE-OPS-LOCAL-SLM-LINUX-RUNTIME-AND-GGUF-PROVISIONING`, `ISSUE-OPS-LOCAL-ROUTE-CAPACITY-AND-DEADLINE`, `ISSUE-EVAL-PUBLICATION-SAFETY-SYNTHETIC-TEST-PASSWORDS`, `ISSUE-ARCH-PARSER-NOT-IN-SEMANTIC-FINGERPRINT`, `ISSUE-ARCH-CAPABILITY-GAP-WORDED-AS-CLARIFICATION` (below).

**LOCAL 2026-11-21 — Semantic grounding integrity, SLM capability recovery & final text-scope validation (AXO HYBRID /16):** Candidate 157 (`4c1b94b61`, tree `3152f382...`, `CACHE_VERSION 157`, `Full T3` `FULL_PRODUCT_GATE_PASS` `15,162` pytest / `2,345` Vitest `0` failed) on unexposed `Holdout-6` + `SLM-Independent-3` (`b28783e31`, `ALLOW_LIVE_AI=0`): [Report](evaluation/geometry/runs/semantic-grounding-slm-recovery/FINAL_MASTER_REPORT.md) · [`run.json`](evaluation/geometry/runs/semantic-grounding-slm-recovery/run.json).
- **Resolved in /16:** Layer 2 `Source Gate` hardening in `backend/app/simulation/geometry_functions/registry.py` (`_KHONG_KHANG_DINH` imperative negations, `_HOI_QUAN_HE` `?`-scoped `liệu`, `ambiguous_base` -> `AMBIGUOUS_REFERENCE` before `SOURCE_OBJECT_MISMATCH`, `"trong không gian,"` lead strip moved to `_kiem_vung_tien_de`; `SEMANTIC_REWRITE_SAFETY_VERIFIED = true`, `94` rules); multi-clause splitting + `LANGUAGE_GAP_RECOVERY.json` recovering `AxoV9` (`7/9` lowered, `RETAIN_AXOV9_NO_FINETUNE_NEEDED`); Candidate 156 `Full T3` 4 regressions & `I05` (`NEG01`) UI fail resolved; `COMPOSITE_LIVE_TEXT_ACCEPTED = true` (`64/72`, `23/31` SLM fallback, `21/30` `SLM-Independent-3`, `26/26` neg safe, `10/10` UI scenarios).
- **Still open / Fail-closed boundaries:**
  - `Holdout-6` 8 unserved positive residuals (fail-closed, `0` wrong served): `C05` (`UNGROUNDED_VALUE`), `C07` (`SOURCE_OBJECT_MISMATCH`), `C10` (`AMBIGUOUS_FACT`), `R06` (`SOURCE_OBJECT_MISMATCH`), `P08` (`QUESTION_CONTEXT_UNSUPPORTED`), `S02` (`AMBIGUOUS_FACT`), `Q01b` (`OUT_OF_SCOPE`), `L06` (`AMBIGUOUS_FACT`); `SLM-Independent-3` 9 fails (`I01, I02, I06, I07, I10, I12, I13, I14, I27`).
  - `LOCAL_VISION_REPLACEMENT_VERIFIED = false` & `FULL_GEMINI_ROLE_REPLACEMENT_VERIFIED = false` (OCR/Vision postponed by owner; text-only validation, default `HYBRID_ROUTE_MODE = "live"` kept).
  - Governance & external independence gaps: `AUTHORITATIVE_DETACHED_COMPLIANCE = NOT_VERIFIED` (evaluations run in reused shared worktree switched to detached HEADs `d27b78de5` and `b28783e31`), `EXTERNAL_INDEPENDENCE = NOT_MEASURED` (synthetic prose, `0` collisions across `29,423` prior strings; physical low-end device & physical internet disconnect not measured), `/15` baseline preserved untouched (`REGISTERED_SLM_SCORE_V15 = 5/38`, `SLM_GATE_V15 = FAIL`, reconciled in `VERDICT_RECONCILIATION_V15.json`).
  - `MAIN_MERGE_READY = false`, `MAIN_MERGE_COMPLETED = false`, `REMOTE_PUSH_COMPLETED = false`.

**LOCAL 2026-11-21 — Grounded geometry language recovery (AXO HYBRID /15):** candidate 155 (`cd2a21abc`) Full T3 PASS; Holdout-3 text `58/66 = 0.879`, SLM gate `5/38` FAIL; open items updated in `ISSUE-RESEARCH-LOCAL-MODEL1-READING-AND-OCR-GAPS`. [Report](evaluation/geometry/runs/grounded-geometry-language-recovery/report.md).

**LOCAL 2026-11-21 — Local Model 1 recovery takeover (AXO HYBRID /14):** candidate 154 (`5c65f795e`) Full T3 PASS; live Holdout-2 `29/38 = 0.763 < 0.85`, SLM `2/10`; open items in `ISSUE-RESEARCH-LOCAL-MODEL1-READING-AND-OCR-GAPS` below. [Report](evaluation/geometry/runs/local-model1-recovery-offline-vision/report.md).

**LOCAL 2026-11-21 — Local Model 1 finalization, unit similarity, point O provenance, test consolidation & Holdout /13 live acceptance (AXO HYBRID /13):** branch `feat/local-model1-finalization-test-consolidation` from `55c2eaaea` (merged `main` `ba8db5612`); Holdout `/13` Pass 2 (`candidate` `932376b6a`/`f58a9f1f8`, `CACHE_VERSION 151`, `POST_EXPOSURE_AFTER_FRONTEND_IDEMPOTENCY_409_FIX`, `ALLOW_LIVE_AI=0`) + Full T3 (`candidate_refreeze_t3` `3c717eb9f`/`82b3e8cc3`, `CACHE_VERSION 152`, `15,049` pytest + `203/2,345` vitest PASS). **Resolved:** test infrastructure consolidation (`-313` informatics tests, `0` geometry loss, shared `axo-live-acceptance-harness/1`, `cache_policy.py` replacing 27 inline `CACHE_VERSION` pins, `refresh_pending_templates.py` replacing 24 copies); `15/17` `/12` Model 1 residuals `SERVED` (`7f196eed3`); `§17` `UNIT_SIMILARITY_REPRESENTATIVE` (`6/6` `HS01..HS06`, `0` numeric answers, `HN13..HN15` refused); `§19` explicit base-centre `O` provenance (`0` `LAYOUT_DERIVED`, `fixtures-hybrid-preview-v152`); `§6.G` `route-d-clarification/1` (`I05` UI scenario `PASS` on `HD05`, `10/10` UI); `ProblemInput.tsx` `HTTP 409 IDEMPOTENCY_KEY_REUSED` bug after committed `200` mathematical refusals (from `main` `998b0dd88`, fixed in `932376b6a`, Pass 1 `79/140` archived in `pass1_http409_idempotency_bug/`). **Still open:** (1) Holdout `/13` completion **`79/100 (0.7900)` raw / `81/100 (0.8100)` audited** (`< 0.85`, `LIVE_SIMULATION_ACCEPTED = FALSE`), **`SLM_VERIFIED_SCENE_RATE = 7/25 = 0.2800`** (`< 0.30`, `LOCAL_MODEL1_REPLACEMENT_VERIFIED = FALSE`); (2) `19` truly non-served in-scope cases (`11` `LOCAL_SLM_GROUNDED` Source-Gate verification gaps: `6 UNGROUNDED_VALUE`, `2 SOURCE_PREMISE_UNREAD`, `1 AMBIGUOUS_VALUE_QUOTE`, `1 PREDICATE_NOT_IN_QUOTE`, `1 NOT_ASKED_IN_SOURCE`; `5` `LOCAL_SLM_GROUNDING_REJECTED`; `2 gate_out_of_scope` `H003` symbolic `3a` & `H040`; `1 UNSUPPORTED_BASE_SHAPE` `H045` `R.ABCD` rectangle base); (3) `H057`/`H069` raw oracle mismatch (proven `/12`-derived `_m_area_tri` helper missing `sqrt(det G)` = `32`/`24`; `0` true Route D errors); (4) `HD02`/`HD03` missing-height refusal `MISSING_DIMENSION` without surfacing `clarification` text; (5) raster image / scanned PDF OCR remains `503 LOCAL_ONLY_CLOUD_VISION_DISABLED` in `local-only-scoped` (`MODEL1_REPLACEMENT_AUDIT.md`); (6) `EXTERNAL_INDEPENDENCE / H-1 / PHYSICAL_TARGET_HARDWARE_4_8_GIB / GEMINI_PARITY / REAL_STUDENT_USABILITY = NOT_MEASURED`. [Final report](evaluation/geometry/runs/axo-hybrid-local-model1-finalization-test-consolidation/AXO_HYBRID_V13_FINAL_REPORT.md) · [Replacement audit](evaluation/geometry/runs/axo-hybrid-local-model1-finalization-test-consolidation/MODEL1_REPLACEMENT_AUDIT.md).

**LOCAL 2026-11-20 — Compositional geometry language understanding, grounded Source Gate & live simulation acceptance (AXO HYBRID /12):** branch `feat/compositional-geometry-grounding` from `c44204786`; product commits `fb13d453a` (`compositional-clause-analyzer/1`, diacritic-free `domain_profile.py` `8/8 TP + 0/12 FP`, compositional Source Gate `geometry-functions/33` with `0` `app.ai` imports), `f65659e63` (`local-geometry-parser/3`, `local-slm-extractor/6`, `slm-grounding-validator/6`), `83c427a97` (`V11-VIS-1` `tinhVungAnToanKhungNhin` & `tinhViTriNhanDiem` in `scene3d-view.tsx`, `146/2077` vitest), `4f4162d87` (`CACHE_VERSION` 146 → 147); frozen candidate `22af36638` (`f3c185a08bf0f227…`, 124 files, `A4` `0` diff, default `HYBRID_ROUTE_MODE=live` unchanged). **Resolved:** nested/embedded simulation requests (`29/29` `/11` non-D dev failures: `28 DETERMINISTIC_ONLY + 1 S17 SLM_CONTRIBUTED`); diacritic-free domain gating (`test_s1_diacritic_free_offline` preserved); `S15` glued unit (`3cm`); `V11-VIS-1` initial framing before orbit/reset (`88/88 = 1.0`, `min_ink = 0.80349`, `0` clipped labels/NDC). Single-shot blind live acceptance (`105+6+28` via Chromium + `vite preview` + `uvicorn` + `AxoV9`, `ALLOW_LIVE_AI=0`): `88/105 = 0.8381`, **`SLM_VERIFIED_SCENE_RATE = 17/32 = 0.5312`** (`+ 39` deterministic rescues vs P2 `34 -> 73`), `88/88 MATHEMATICALLY_VALID`, `0` wrong/grounding/relation/numeric/fabricated errors, `28/28` neg refused, `9/10` UI scenarios, `0` external calls. Verdict: `GROUNDED_SLM_RECOVERY_VERIFIED = TRUE`, `VISUAL_INITIAL_FRAMING_VERIFIED = TRUE`, `LIVE_SIMULATION_ACCEPTED = FALSE` (`0.8381 < 0.85`), `SCOPED_CUTOVER_COMPLETED = FALSE`. **Still open:** `17` residual in-scope cases (`4` trirectangular tetrahedron `đôi một vuông góc` `AMBIGUOUS_FACT` `V027/V047/V098/V104`; `4` `UNGROUNDED_VALUE` `V006/V030/V070/V088`; `4` `SOURCE_PREMISE_UNREAD` `V031/V032/V033/V067`; `2` `PARSER_COMPLETE` `V008 CONDITIONAL_CLAUSE` & `V072 BRIDGE_UNSUPPORTED_MEASUREMENT`; `3` `V029/V040/V062`); `VD01..VD06` `§17` similarity policy (`SIMULATION_GOAL_SEMANTICS_REPORT.md`) & `I05` scenario picking `VD01`; `§19` derived `O` provenance handoff (`handoff/derived_point_o_provenance.patch`); live SLM `p95 = 6,703.0 ms > 5,000 ms` on dev CPU; `EXTERNAL_INDEPENDENCE / H-1 / PHYSICAL_TARGET_HARDWARE / GEMINI_PARITY / REAL_STUDENT_USABILITY = NOT_MEASURED`. [Final report](evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/AXO_HYBRID_V12_FINAL_REPORT.md) · [Residual gaps](evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/RESIDUAL_GAPS_AND_HANDOFF_ROADMAP.md).

**LOCAL 2026-11-20 — Simulation intent generalization, grounded SLM recovery & live acceptance revalidation (AXO HYBRID /11):** branch `feat/simulation-intent-slm-recovery` from `2f12b96b0` (/10 head; not merged/pushed; `main` unchanged); product commits `806a7d338` (Source Gate `_VAT_MO_PHONG` reads simulation requests naming a verified solid — owner-approved narrow change), `0557dcaf6` (local parser: one simulate-request grammar, target by label/kind), `3e5eb8809` (frontend: verified clarification question shown; classified local-runtime 502/504 not retried), `fcf68e91b` (`local-slm-extractor/5`: simulation-only GBNF, request-quoted `construct_object`), `b15fd9e92` (V17: drag from a measurement chip orbits), `31e6b47c9` (U08: render loop awake while a label glides); `CACHE_VERSION` 145 → 146 (`5c25c7ea9`); candidate refrozen `18aadea7b` (`13a32060…`, 123 files); default `HYBRID_ROUTE_MODE=live` unchanged. SLM20 audit: 17/20 /10 model outputs semantically correct; failures were contract/Source Gate, 0/20 beyond downstream capability. Blind live run (frozen `fec016682`, real browser + backend + AxoV9 GGUF, 85+5+24 author-constructed cases): completion 56/85 = 0.659 < 0.85, SLM_REQUIRED 4/30 = 0.133 < 0.30 (/10: 0/20), 58/58 served scenes mathematically valid (333 relations), 35/35 answers, 24/24 negatives refused, 232/232 interaction ops, 0 external calls. Verdict `FULL_STACK_LOCAL_ONLY_VERIFIED`, `LIVE_SIMULATION_ACCEPTED = FALSE`, `GROUNDED_SLM_RECOVERY_VERIFIED = FALSE`, `SCOPED_CUTOVER_COMPLETED = FALSE`. Main blocker: a simulation request with an embedded declaration ("Vẽ hình chóp … có … và tính …") is read by none of parser, SLM simulation-only branch, Source Gate. [Final report](evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/FINAL_MASTER_REPORT.md) · [Owner handoff](evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/OWNER_HANDOFF.md). **New open (this run):** embedded-declaration simulation requests (13/26 SLM failures at the Source Gate; a mechanical split served 11 post hoc); D02/D03 (shape determined up to similarity, no size) shown as "chưa hỗ trợ" (planner/engine); derived base centre `O` emitted `origin: free` / `LAYOUT_DERIVED` in 7 scenes (adapter); diacritic-free text gated (patch handed off, not applied); "3cm" glued unit asks for numbers already given (S15); V11-VIS-1 vertex clipped at canvas edge (S07, Q01). Not measured: 4–8 GiB hardware, external independence, learners.

**LOCAL 2026-11-19 — Local-only 3D simulation live acceptance & controlled cutover (AXO HYBRID /10):** branch `integration/local-only-3d-live-acceptance` from `38c6efbdb` (not merged/pushed; `main` unchanged); product commits `e10697092` (frontend keyless local-only UX) + `7554e2b72` (fix: stale llama-server keep-alive socket was reported as `LOCAL_SLM_PROCESS_CRASHED`, every other SLM request after > 5 s idle failed); candidate refrozen `a0f979392` (`ce3e3c4b…`, 123 files); `CACHE_VERSION` 145 unchanged; default `HYBRID_ROUTE_MODE=live` unchanged (owner). Real browser + real backend + real AxoV9 GGUF, frozen 64+18 author-constructed cases (`451a59040`): pass 2 served 40/40 mathematically valid + visually correct scenes (252 relations, 0 violated; 26/26 answers), 18/18 negatives refused, 0 external/Gemini calls (4-layer runtime network evidence), but completion 0.625 < pre-registered 0.85 and interaction 159/160; all 40 served scenes came from the deterministic parser, SLM route served 0/20. Verdict `FULL_STACK_LOCAL_ONLY_VERIFIED`, `LIVE_SIMULATION_ACCEPTED = FALSE`, `SCOPED_CUTOVER_COMPLETED = FALSE`. [Final report](evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/FINAL_MASTER_REPORT.md) · [Owner handoff](evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/OWNER_HANDOFF.md). **New open (this run):** simulate-command coverage of the deterministic parser (11/28 simulate-only refused, `local_geometry_parser.py` rule 7b); missing-dimension refusals shown as "chưa hỗ trợ" (clarification not surfaced); diacritic-less geometry gated as another subject; client retries 504 `LOCAL_SLM_TIMEOUT` (~135 s loading); base-centre `O` labelled `given`; V17 orbit-from-centre unexplained. Not measured: 4–8 GiB hardware, Internet-off run, Gemini parity.

**Local AI replacement, Vietnamese NLU generalization & offline production cutover (AXO HYBRID /9) update 2026-11-19:** [Final Master Report](evaluation/geometry/runs/axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover/FINAL_MASTER_REPORT.md) (`feat/local-first-geometry-understanding`, product `f285fcec1`, `measured_system = a7a6bc4157d02018d5a67e5ee408469f22795385f920444eafc39d4772fa8330`, `CACHE_VERSION = 145`, `ALLOW_LIVE_AI = 0`, `external_ai_calls = 0`, Goal A backend opt-in **`LOCAL_ONLY_SCOPED_RELEASE_READY`** / Goal B **`NOT_EQUIVALENT_FULL_REPLACEMENT`**).
- **Resolved:** Đóng nút thắt NLU tiếng Việt trên `C60_BLIND_NLU` (`13/42 = 30.95% -> 32/42 = 76.19%`, đạt `32/33 = 96.97%` trần `Arm B Gold Canon`, `0` wrong-served) qua `slm-verified-normalizer/3` (`VN06`–`VN11`), `local-slm-extractor/4` (`closure_mode="v9"`, sửa lỗi tách nhãn tứ diện `OABC -> O.ABC`, mở GBNF 4 mục tiêu, `cent`, cạnh lập phương, `REQUEST_NOT_ANSWERED`), và LoRA tách rời `Qwen3-0.6B-AxoV9-Q4_K_M` (`73f1484b…`, `val_v9 = 94/94 + 32/32`); sửa lỗi `use_cache=True` bị bỏ qua khi truyền tường minh `runtime` trong `/8` (`29.24 ms` hit), thêm single-flight coalescing + `-b 512 -ub 512` + `max_tokens=256` đưa mixed warm uncached `p95` xuống **`4,109.98 ms <= 5,000 ms`** (`p50 = 1,270.35 ms`, peak WS `973.28 MiB`); single-shot `SLM_V9_UNSEEN_150` đạt **`94/105` (`89.52%`) + `45/45` (`100%`), `0` wrong-served**; triển khai tuyến local-only không key hoàn chỉnh (`offline-lab`, `local-only-scoped`, gated `local-only-general`, `local-shadow`, `/api/health` readiness, `503 LOCAL_ONLY_CLOUD_VISION_DISABLED`, 10 UX states, `--rollback v7`), `0` egress ngoài (`16/16` security, `0` regressions qua `11` bộ nền, `Construction /2` `26c9b505…` nguyên vẹn, clean freeze `107fd290d`: `280/280` pytest chuyên biệt & full backend **`15,099 passed, 0 failed` in `931.68s`**).
- **Still open (`ISSUE-RESEARCH-LOCAL-SLM-SUB1B-CAPACITY` & Owner Handoff):**
  1. **`BLOCKED_OWNERSHIP` để bật mặc định sản phẩm:** `handoff/default_cutover_local_only_scoped.patch` (chuyển fallback mặc định từ `"live"` -> `"local-only-scoped"`), `handoff/frontend_local_ai_status_and_keyless_ux.patch` (`frontend/**` ở `axo-geometry-library`), và `handoff/source_gate_optional_grammar.patch` (`registry.py::atomic_forms` cho `6` ca tồn đọng `/7` `SOURCE_PREMISE_UNREAD`) đều đạt `git apply --check` PASS, chờ chủ sở hữu phê duyệt.
  2. **Ranh giới năng lực đa phương thức & thượng tầng:** Chế độ ngoại tuyến không chạy cloud VLM OCR trên ảnh chụp scan (`503 LOCAL_ONLY_CLOUD_VISION_DISABLED`); `9/42` ca `C60` (`đoạn thẳng` hữu hạn, `SC²`, `area`, điều kiện `Nếu`, hội thoại trước đó) vượt ngoài `TypedFactNext /2` / `Bridge` / `Registry`; trên `SLM_V9_UNSEEN_150` còn `11` ca từ chối fail-closed (`4` `G02` `SOURCE_PREMISE_UNREAD`/`SOURCE_OBJECT_MISMATCH`, `5` `G03` `UNGROUNDED_VALUE`, `1` `G04`, `1` `G06` `REQUEST_NOT_ANSWERED`).
  3. **Hiệu năng 100% SLM uncached & phần cứng mục tiêu:** Pure SLM uncached `p95 = 5,411.75 ms` (`2`-thread simulated `10,196.66 ms`), và tổng hợp 5 bộ SLM lịch sử tuy tăng ròng `+14` ca (`164 -> 178 / 224`) nhưng xê dịch bảo thủ `-1`/`-4` ca ở `DEV16`/`NH48`/`V7H_112` (`0` wrong-served).
- **Unmeasured / Blocked Release Gates:** `EXTERNAL_INDEPENDENCE = NOT_MEASURED` (`sealed_H1` và `locked_W2_W3` đóng), `PHYSICAL_TARGET_HARDWARE = NOT_MEASURED`, `GEMINI_PARITY = NOT_MEASURED`, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `REAL_STUDENT_USABILITY = NOT_MEASURED`, `AXO CONSTRUCTION /2` sẵn sàng tích hợp ở wave kế tiếp.

**Proof integrity, independent evaluation & controlled integration (AXO CONSTRUCTION /2) update 2026-11-19:** [Final Master Report](evaluation/geometry/runs/axo-construction-proof-integrity-independent-evaluation-controlled-integration/FINAL_MASTER_REPORT.md) (`feat/local-first-geometry-understanding`, `/2` commit `03200886a`, frozen package `26c9b505fc7796ed9ff6a5c9578701978e92b9c1d6726a8208916a9ea3dca60c` trên sản phẩm nguyên vẹn `6310113f2` / `9a9352d58`, `CACHE_VERSION = 145`, `ALLOW_LIVE_AI = 0`, `external_ai_calls = 0`, verdict **`Level 2 — BACKEND_INTEGRATION_READY`**).
- **Resolved (Hardened Prototype `/2`):** Sửa `construction-exact-verifier/2` tái thực thi đại số `L2`, tái đánh giá bao đóng `GOAL` `L3` (bảo toàn `seg_C_A` trên `A07`), và gọi đúng `certificates.verify_perpendicular_witness` ở `L4` -> chặn **`12/12`** đột biến (`11/12` đã lọt `/1`); bảo toàn toàn bộ đỉnh + `solid_main` khi cắt gọn `Scene3D` (đưa `Group E` đa phương án đạt **`5/5`**); kiểm chứng Oracle Isolation (`AST = 0` hits, SHA-256 bất biến), **`9/9`** bất biến hình học gồm hiệp biến `GL(3, Q)` ($G' = A^{-T} G A^{-1}$), đối soát `/1` `D02` 3 chiều + 4 nhánh công bằng (`40/40 P_strict` vs `Arm A2 32/33`), phân loại `N0`–`N5`, cầu nối `VerifiedInputBridge` (`0` bypass `Source Gate`), bộ điều phối `integration_adapter.py` (`off`/`shadow`/`experimental` + fallback), trình kiểm định 6 bất biến `presentation_validator.py`, bộ chọn `DeterministicModel2BaselineSelector`, và **`15,070 passed, 0 failed`** (`770.27s`).
- **Still open (`ISSUE-ARCH-CONSTRUCTION-INTEGRATION-HANDOFF` & Holdout Post-Freeze Findings):**
  1. **`BLOCKED_OWNERSHIP` tích hợp sản phẩm:** `backend/app/ai/adapter4_route.py` (`Gate F7 = BLOCKED_OWNERSHIP`) và `frontend/src/simulations/domains/geometry/Scene3DExplorer.tsx` (`Gate F8 = PASS_ARTIFACT_ONLY`) đang khóa quyền; đã bàn giao `2` patch `git apply --check` PASS tại `handoff/`.
  2. **3 phát hiện trên Holdout `N=60` sau đóng băng (`53/60` = `42/44` pos + `11/16` exact neg label):** (a) trùng tọa độ điểm phụ với điểm sẵn có (`H17` `O_ac==O`, `H44`/`HN05` `O2==O1`) bị loại do khóa `canonical_point_key` trước khi hỗ trợ bí danh (*alias*); (b) thiếu tiền kiểm định nhãn mục tiêu trước BFS (`HN04` đỉnh `Z_MISSING`, `HN13`/`HN14` mặt cầu trả `NO_PLAN_FOUND_WITHIN_BUDGET` thay vì `MISSING_PRECONDITION`/`UNSUPPORTED_OPERATOR`); (c) `HN11` quote mâu thuẫn dừng ở Source Gate `SOURCE_PREMISE_UNREAD`.
  3. **`Registry /33` & `Planner /26` legacy:** `7/23` toán tử chưa có hợp đồng trong `Registry /33` và trần `MAX_MEMORY_DECLARATIONS = 32` (`B09`).
- **Unmeasured / Blocked Release Gates:** `EXTERNAL_INDEPENDENCE = NOT_MEASURED` (`INTERNAL_POST_FREEZE_INDEPENDENT_SYNTHESIS`); `PHYSICAL_LOW_END`, `GEMINI_PARITY`, `INDEPENDENT_H1_VALIDATION`, `REAL_STUDENT_USABILITY` giữ nguyên `NOT_MEASURED`.

**Verified construction graph & dynamic planner feasibility (AXO CONSTRUCTION /1) update 2026-11-19:** [Final Master Report](evaluation/geometry/runs/axo-construction-verified-graph-dynamic-planner-feasibility/FINAL_MASTER_REPORT.md) (`feat/local-first-geometry-understanding`, prototype commit `418dd89f8`, unmodified product `6310113f2` / `9a9352d58`, `CACHE_VERSION = 145`, `ALLOW_LIVE_AI = 0`, `external_ai_calls = 0`, verdict **`FEASIBLE_IN_ISOLATED_PROTOTYPE_NEEDS_INTEGRATION_WAVE`**).
- **Resolved (Isolated Prototype Only):** Đã chứng minh nguyên mẫu tách biệt tại `backend/experimental/construction_planner/` giải quyết thành công trên `40` ca Gold (`40/40`, `28` `CASE_B_DYNAMIC_COMPOSITION`, `5/5` đa phương án `>= 2`, `7/7` từ chối an toàn, `0` lỗi continuity `L4`, `16/16` §19 pytests, `15,046` backend pytest `0` failed): tách đồ thị 2 tầng (`verified-construction-graph/1` + `presentation-step-graph/1`), thư viện `23` toán tử kèm chứng nhân bắt buộc trước khi tính metric (`evaluate_goal_if_witnessed`), tìm kiếm best-first giới hạn ngân sách trên trạng thái chuẩn hóa, kiểm chứng `L0`–`L4` bằng Gram SPD Sylvester, và giao diện chỉ đọc `model2-action-interface/1` (`0` Needle 3 runtime).
- **Still open (`ISSUE-ARCH-CONSTRUCTION-INTEGRATION-HANDOFF`):** Vì chiến dịch `/1` giữ nguyên trạng `backend/app/**` và `frontend/`, kiến trúc production vẫn còn các hạn chế đã chuyển giao tại [CONSTRUCTION_OWNER_HANDOFF.md](evaluation/geometry/runs/axo-construction-verified-graph-dynamic-planner-feasibility/CONSTRUCTION_OWNER_HANDOFF.md): (1) `Baseline A` (`Registry /33`, `Planner /26`) trả đáp số `ask_distance_point_plane` mà không dựng witness vào `Scene3D` (`0/33`), `49/64` hàm thiếu `PlanningContract`, `B01`/`B06` (`segment_ratio`) gặp `UNDERDETERMINED_POINT`, `B09` (19 bước) vướng `MAX_MEMORY_DECLARATIONS = 32`, và `D02` (đoạn trùng điểm `AA`) trả nhầm `0a`; (2) `Case C` khối tròn xoay/tiếp xúc đa thức bậc cao (`D06`) vượt miền hữu tỉ $\mathbb{Q}^3$ + căn bậc hai đơn nên dừng fail-closed `UNSUPPORTED_OPERATOR`.
- **Unmeasured / Blocked Release Gates:** `Gate E6 (Frontend UI multi-plan)` = `PASS_ARTIFACT_ONLY` (`FRONTEND_INTEGRATION = BLOCKED_OWNERSHIP` dưới worktree `axo-geometry-library`); tích hợp vào `backend/app/simulation/**` chờ owner wave; `PHYSICAL_LOW_END`, `GEMINI_PARITY`, `INDEPENDENT_H1_VALIDATION`, `REAL_STUDENT_USABILITY` giữ `NOT_MEASURED`.

**Independent validation & local AI production readiness (AXO HYBRID /8) update 2026-11-19:** [Final Master Report](evaluation/geometry/runs/independent-validation-local-ai-production-readiness/FINAL_MASTER_REPORT.md) (`feat/local-first-geometry-understanding`, audited unmodified product `6310113f2` / `9a9352d58`, `/8` commit `6ca84e536`, `CACHE_VERSION = 145`, `ALLOW_LIVE_AI = 0`, `external_ai_calls = 0`, calibrated verdict **`EXPERIMENTAL_LOCAL`** / Level 1).
- **Resolved:** Triển khai `axo-math-evaluator/2` (`slm_math_evaluator_v2.py`, `56/56`) sửa triệt để lỗi `cos²=` & kiểm chứng lại `/7` `SLM_V7_HOLDOUT_112` (`74/80 = 92.50%`, `0` wrong-served, `0` sai lệch ẩn trên `/5–/6` và `SLM_V7_ABLATION`); kiểm toán toàn bộ `6` ca dương còn trượt của `/7` chứng minh **`v7h_p8_01..05`** là `MODEL_SEMANTIC_ERROR` (thiếu `rect(<base>)` khi câu đảo thiếu `"đáy"`, KHÔNG phải lỗi tiền tố hội thoại ở `Source Gate`, `Gold SERVED 5/5`) và **`v7h_p5_09`** là lỗi tráo đối số chiếu `proj`; cô lập hồi quy bảo thủ checkpoint `AxoV7` trên `slm_h23` (`HOLDOUT_40`, `0` wrong-served); xây ma trận năng lực `26` hạng mục; vượt qua `0` hồi quy nền, `16/16` security/fault checks, `91/91` SLM+`/8` pytests và `15,026` backend pytest (`0` failed); mô phỏng định tuyến có phạm vi `scoped-local-routing-sim/1` (`0` wrong-served, không fallback cloud thầm lặng).
- **Still open (`ISSUE-RESEARCH-LOCAL-SLM-SUB1B-CAPACITY`):** Hiệu chỉnh từ `READY_AS_LOCAL_PRIMARY_WITH_CONSTRAINTS` về **`EXPERIMENTAL_LOCAL`** cho văn phong tự do: trên tập unseen zero-leakage `C60_BLIND_NLU` chỉ đạt **`13/42 (30.95%)`** (`External17 = 12/12 = 100%`, tổng `25/54 = 46.30%`, `C -> D: +0 / -0`, Source Gate chặn tăng `6 -> 12` do overfitting khuôn mẫu `/7`, kích thước không đơn vị `"cạnh 2"` & hỏi tự nhiên `"bằng mấy?"`); benchmark `n=100` mixed warm uncached `6T` có peak WS rất tốt (`973.29 MiB <= 2,048 MiB`, `0` leak) nhưng **`e2e p95 = 6,898.88 ms > 5,000 ms`** (`c=2 p95 = 9,721.52 ms`, `c=4 p95 = 18,580.68 ms`); ghi chú hardening phi chặn: `validate_and_lower_compact_clause` chưa kiểm `isinstance(..., dict)` (đã được `local_slm_runtime.py:1057` đảm bảo trước đó).
- **Unmeasured / Blocked Release Gates:** `INDEPENDENT_EXTERNAL_CORPUS = BLOCKED_DATA_ACCESS`, `PHYSICAL_LOW_END = NOT_MEASURED` (`15.78 GiB` host; `4 GiB` không an toàn theo phân tích đồng cư trú Windows 11 + Chromium + SLM), `GEMINI_PARITY = NOT_MEASURED`, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `REAL_STUDENT_USABILITY = NOT_MEASURED`, `FRONTEND_INTEGRATION = BLOCKED_OWNERSHIP`, `SOURCE_GATE_OWNER_HANDOFF = BLOCKED_OWNERSHIP`.

**Deterministic geometry language closure & targeted SLM fine-tuning (AXO HYBRID /7) update 2026-11-18:** [Final Master Report](evaluation/geometry/runs/deterministic-geometry-language-closure-slm-finetuning/FINAL_MASTER_REPORT.md) (`feat/local-first-geometry-understanding`, product `6310113f2`, `measured_system = 113a6a7cf6bbc15a…`, `123` files, `CACHE_VERSION = 145`, namespace `HYBRID_V7_LOCAL_SLM`, `ALLOW_LIVE_AI = 0`, `external_ai_calls = 0`, verdict `/7` `READY_AS_LOCAL_PRIMARY_WITH_CONSTRAINTS` *(recalibrated to `EXPERIMENTAL_LOCAL` by `/8`)*).
- **Resolved:** Đóng gói hai nâng cấp tách biệt `H1` (`slm-verified-normalizer/2` `VN01`–`VN06` 10-field provenance + `local-slm-extractor/3` / `local-slm-runtime/3`) và `H2` (LoRA SFT trên `GTX 1650` chỉ dùng `train.jsonl=342` / `val.jsonl=92` -> `Qwen3-0.6B-AxoV7-Q4_K_M.gguf` `36e784d1…`). Đạt `32/32 (100%)` trên `SLM_NEW_HOLDOUT_48`, và trên blind single-shot `SLM_V7_HOLDOUT_112` (`80+/32-`, `max_4gram=0.3396`) đạt `Config D = 69/80 (86.25%)` thô / `74/80 (92.50%)` sau kiểm toán chuỗi `cos²=`, `32/32` neg, `0` true wrong-served leaks, `H1 p=0.000977` (`+11`), `H2 p=0.000031` (`+16`), `6T` warm `p50/p95 = 3438.61/4870.26 ms` (`8T 3329.70/4519.61 ms`, RSS `<= 1044.43 MiB`), `0` hồi quy qua `11` bộ baseline, `23/23` SLM pytests + `14/14` fault/adversarial checks PASS trên cả hai GGUF.
- **Still open (`ISSUE-RESEARCH-LOCAL-SLM-SUB1B-CAPACITY`):** Đã vượt ngưỡng Mức 2 (`READY_AS_LOCAL_PRIMARY_WITH_CONSTRAINTS`) và các chỉ tiêu accuracy/CPU host, nhưng chưa thể thay Gemini mặc định vì `GEMINI_PARITY = NOT_MEASURED`, chưa đo thiết diện suy diễn / đa khối tương xứng Gemini, `v7h_p8_01..05` tiền tố hội thoại vướng `SOURCE_PREMISE_UNREAD` trong `registry.py` (`SOURCE_GATE_OWNER_HANDOFF = BLOCKED_OWNERSHIP`), và `1` ca `v7h_p5_09` `SOURCE_OBJECT_MISMATCH`.
- **Unmeasured / Blocked Release Gates:** `GEMINI_PARITY = NOT_MEASURED`, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `frozen_unseen_vmmu20` (`19` mục, `0` served unverified) ở trạng thái `GROUND_TRUTH_UNVERIFIED`, `PHYSICAL_LOW_END = NOT_MEASURED` (`15.78 GiB` host), `REAL_STUDENT_USABILITY = NOT_MEASURED`, `FRONTEND_INTEGRATION = BLOCKED_OWNERSHIP`, `SOURCE_GATE_OWNER_HANDOFF = BLOCKED_OWNERSHIP`.

**Specialized geometry extraction & SLM bottleneck optimization (AXO HYBRID /6) update 2026-11-18:** [Final Master Report](evaluation/geometry/runs/specialized-geometry-extraction-slm-optimization/FINAL_MASTER_REPORT.md) (`feat/local-first-geometry-understanding`, product `0acc07ae2`, `measured_system = 32a3014c99174dbf…`, `123` files, `CACHE_VERSION = 145`, namespace `HYBRID_V6_LOCAL_SLM`, `ALLOW_LIVE_AI = 0`, `external_ai_calls = 0`).
- **Resolved:** Cô lập bằng can thiệp Gold (`SLM_GOLD_INTERVENTION_RESULTS.json`: `Test C_canon = 35/35` non-typo vs `Test C_raw = 19/39`) cho thấy `Planner /26` và `Exact Kernel /24` đạt 100% phi-typo khi bề mặt câu khớp `Source Gate`; triển khai `slm-verified-normalizer/1` (bảo vệ lỗi chính tả `TYPO_REQUIRES_CONFIRMATION`, điều kiện, phủ định), `slm-compact-clause/1` + per-problem GBNF (`local-slm-extractor/2`), và `local-slm-runtime/2` (static prefix KV cache, persistent HTTP keep-alive + `WinError 10013` retry, 9-field `LocalSlmExtractionCache`). Nâng `DEV_CALIBRATION_16` **`2/10 -> 8/10`** (`p=0.03125`), `HOLDOUT_40` (`HISTORICAL_DIAGNOSTIC`) **`10/28 -> 18/28`** (`p=0.007812`), và tập độc lập mới single-shot **`SLM_NEW_HOLDOUT_48`** **`13/32 -> 19/32` (`59.38%`, SLM cứu `6/19` vs `0/19`, `p=0.03125`, `16/16` neg, `0` validator rejections, `0` leaks, `0` continuity errors)**; rút CPU warm `p50` từ `6683.53 -> 3204.27 ms` (`-52.1%`, `8T 2993.00 / 4452.59 ms`, holdout `3837.81 / 5116.95 ms`, cache hit `39.64 ms`), `14/14` fault checks + `24/24` grounding probes PASS, `0` hồi quy qua `11` bộ baseline.
- **Still open:** Tiếp tục theo dõi tại `ISSUE-RESEARCH-LOCAL-SLM-SUB1B-CAPACITY`: `19/32 (59.38%)` holdout mới và `6T` `p95 = 5392.59 / 5116.95 ms` vẫn dưới ngưỡng thay thế Gemini (`>= 85%`, `<= 5000 ms`) do kết hợp Case B (`Qwen3-0.6B` zero-shot rớt/nhầm quan hệ ở câu đa ràng buộc) và Case C (cụm từ mới ngoài `Source Gate` `_lien_ket_cau`: `"mọi cạnh bên dài"`, `"tất cả các cạnh bằng"`, `"nằm vuông góc"`, `", còn DD' thì có độ dài"` + hỗ trợ hình chữ nhật nhị diện).
- **Unmeasured / Blocked Release Gates:** `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `frozen_unseen_vmmu20` (`19` mục, `0` served unverified) ở trạng thái `GROUND_TRUTH_UNVERIFIED` / `NOT_MEASURED`, `PHYSICAL_LOW_END = NOT_MEASURED` (`1049–1171 MiB` đo trên host `15.78 GiB`), `REAL_STUDENT_USABILITY = NOT_MEASURED`, `FRONTEND_INTEGRATION = BLOCKED_OWNERSHIP`.

**Specialized sub-1B local SLM for Vietnamese geometry understanding (AXO HYBRID /5) update 2026-11-17:** [Final Master Report](evaluation/geometry/runs/slm-local-geometry-understanding/FINAL_MASTER_REPORT.md) (`feat/local-first-geometry-understanding`, product `a182b5460`, clean candidate `96791162f` [`771fe868279c814f…`, `122` files, `CACHE_VERSION = 145`], `ALLOW_LIVE_AI = 0`, `external_ai_calls = 0`).
- **Resolved:** Triển khai runtime CPU nội bộ `local-slm-runtime/1` (`llama.cpp b12470`, `Qwen3-0.6B-Q4_K_M` primary + `Qwen2.5-0.5B-Instruct-Q4_K_M` comparator ngoài cây Git, `--reasoning off`, `http.client` loopback, fallback cổng `WinError 10013`), extractor `local-slm-extractor/1` theo hướng B thắng hiệu chuẩn (`minimal_ops`: `2/10` pos / `6/6` neg trên `DEV_CALIBRATION_16` vs `direct_wire` `0/10`), cổng chống bịa `slm-grounding-validator/1`, và tuyến opt-in `HYBRID_ROUTE_MODE=local-slm` giữ nguyên mặc định `"live"` + `4` bề mặt Gemini đã khóa. Đạt **`0` false Mode A leaks** (`0/6` cal, `0/18` S2 neg, `0/12` holdout neg), **`0` lỗi liên tục Scene3D**, **`0` hồi quy** trên mọi bộ nền `v145`, **`5/5` fault recovery** PASS, RSS kết hợp tối đa **`1040.57 MiB`** (`< 2048 MiB`), và **`+1` ca Holdout-40** (`10/28 = 35.71%` so với `9/28` deterministic `v145`, `0` overlap trên 9 kho ngữ liệu). Quyết định thực nghiệm đăng ký trước: **`PARTIAL_GAIN_KEEP_HYBRID_EXPERIMENTAL`** (chưa thay Gemini 2.5 Flash mặc định).
- **Still open:** Theo dõi chi tiết ở `ISSUE-RESEARCH-LOCAL-SLM-SUB1B-CAPACITY` (trích xuất zero-shot dưới 1B mới đạt `35.71%` Holdout-40, p95 CPU `8.03–11.69 s`, chưa bao phủ thiết diện/quan hệ suy diễn, `Qwen2.5-0.5B` cắt JSON khi lặp khóa, và độ nghiêm cú pháp Source Gate với lỗi dấu nhẹ).
- **Unmeasured / Blocked Release Gates:** `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `frozen_unseen_vmmu20` (`19` mục, `0` served unverified) ở trạng thái `GROUND_TRUTH_UNVERIFIED` / `NOT_MEASURED`, `PHYSICAL_LOW_END = NOT_MEASURED` (host `15.78 GiB` RAM), `REAL_STUDENT_USABILITY = NOT_MEASURED`, `FRONTEND_INTEGRATION = BLOCKED_OWNERSHIP`.

**Student-ready geometry simulation & input reliability update 2026-11-17:** [Final Master Report](evaluation/geometry/runs/student-ready-geometry-simulation-input-reliability/FINAL_MASTER_REPORT.md)
- **Resolved (`CACHE_VERSION = 145`, product `ac0ea63dd`, freeze `4c463d154`):** Nâng `REAL27_TEXT` từ `18/27 -> 21/27` (`0` wrong served: thêm `vmmu_r254`, `vmmu_r277`, `vmmu_r488`); hỗ trợ `point_reflection` & tham chiếu tiền đề `@id` không làm đổi bề mặt Gemini đã khóa (`33197a45…`); nâng `SPAN_ONLY_SCENE3D_SUCCESS_RATE` trên `real27_images` từ `13/27 -> 18/27` (`0` wrong, `+3` `whole_draft_fallback_served` tách riêng; `187/188` critical facts = `0.9947`); sửa ghép phân số xếp chồng cạnh vùng đáp án (`vmmu_r538 -> cos²=3/4`) và marker tiểu mục đầu dòng (`ext_prt_01 -> LOCAL_OCR_ACCEPT`); tách LRU cache `local-ocr-worker/5` (`32`/`512`); `NC NL 21/21` + `Gold 21/21` + `11/11` neg; `historical-regression-delta` `gold-flat-LOCKED` `7 -> 8` (`h15`).
- **Still open:** `FRONTEND_INTEGRATION = BLOCKED_OWNERSHIP` / `Gate C = BLOCKED_OWNERSHIP` (`4` patch bàn giao hợp lệ trong `handoff/` chờ owner frontend áp dụng); `real27` còn `6` ca từ chối đúng ranh giới (`vmmu_r256` lỗi `'đên'` ở nguồn, `vmmu_r266` `EXACT_DOMAIN_EXCEEDED`, `vmmu_r461`/`vmmu_r475` ngoài miền, `vmmu_r491` điểm chiếu trượt/thiếu chiều cao, `vmmu_r513` `MISSING_DIMENSION`); `vmmu_r254` thiếu 1 critical fact `AA'=2√13a` khi đi span-only; `MG9` vẫn dừng fail-closed tại `IR_MEMORY_BUDGET_EXCEEDED` (`33` candidates / `21` pruned, `max_memory_declarations = 32`); `COMP112` `68/112` gồm `dp_reflection` & `dp_projection_unnamed_image` vốn gắn nhãn `REFUSE` lịch sử v139/v140.
- **Unmeasured / Blocked Release Gates:** `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `INDEPENDENT_GENERALIZATION = NOT_MEASURED`, `REAL_STUDENT_USABILITY = NOT_MEASURED`, `PHYSICAL_LOW_END = NOT_MEASURED`, `frozen_unseen_vmmu20` (`19` ảnh) ở trạng thái `GROUND_TRUTH_UNVERIFIED` / `NOT_MEASURED`, `K-1/S-2/R-1 = PENDING_OWNER_DECISION` (`paid_project_confirmed: false`), `PUBLICATION_HEAD = BLOCKED_PENDING_OWNER_REVIEW`.

**Real-world geometry input & verified simulation update 2026-11-17:** [Final Master Report](evaluation/geometry/runs/real-world-geometry-input-verified-simulation/FINAL_MASTER_REPORT.md) (candidate frozen clean `003104fd5`, `product_commit = b806e359f`, `measured_system = e1c6428ed558a722...`, `CACHE_VERSION = 144`, `0` lượt gọi AI live).
- **Resolved:** Giảm median CER trên `real27` từ `0.0944 -> 0.0533` (`-43.5%`, `mean = 0.0624`) và blocking spans `81 -> 44` (`-45.7%`, `local-ocr-worker/4` + `layout-aware-ocr-reconcile/3` + `local-ocr-route/2` + `primary_agrees` chặn reread crop overvote & bỏ bypass non-ASCII trong `_restore_prose`); khôi phục `critical_facts` lên `182/188` (`96.81%`) và phục vụ sau xác nhận span tối thiểu lên **`13/27`** trên `real27` (`vmmu_r247`, `r270` mới giải cứu; `0` false auto-accepts, `0` wrong-served, median `2` thao tác, `48/6098` ký tự = tiết kiệm `99.21%`) và **`9/15`** ảnh đơn (`1` auto `ext_prt_01` + `8/12` confirmed gồm `ext_prt_05/06/07/09`) + **`2/6`** dải `needs_selection` (`ext_prt_03 #1/#2`) trên `External15`; bổ sung `§4.1` chẩn đoán 27/27 + 15/15, `§6.2` cô lập Gold `TypedFactNext /2` 9 ca từ chối, `§6.3` 3 ca adjudication Mode A (`r258/r498/r559`), `§9.3`, `§10`, `_CAU_NGAT` (`.Tính`), `_MO_DAU_MUC_DE` (`43. Cho...`), và `_cac_moc_cau` (`vmmu_r513 -> REFUSED MISSING_DIMENSION UNPROVED_DUE_TO_CAPABILITY_GAP`).
- **Still open:** `5` ảnh `real27` (`r258` rớt `A.`, `r284` watermark, `r375` chữ `s`, `r460` clip `bằng->bán`, `r463` mất `°`) và `ext_prt_08` (`0/4` dải) có lỗi ngoài uncertain span nên xác nhận chỉ-theo-span dừng `REFUSED` và chỉ phục vụ qua chỉnh toàn văn bản (`whole_draft_fallback_served = 5` trên `real27`, `0` wrong-served); trong `REAL27_TEXT` (`18/27 SERVED`, `9/27 REFUSED`, `PLANNER_GAP = 0`, `SCENE3D_GAP = 0`), `3` ca thuộc `TYPED_FACT_GAP` (`r254`, `r277`, `r491`), `1` `SOURCE_GROUNDING_GAP` (`r256` lỗi đề `"đên"`), `1` `REGISTRY_GAP` (`r488` chóp con lăng trụ), `1` `KERNEL_EXACT_DOMAIN_GAP` (`r266`), `1` `INSUFFICIENT_SPECIFICATION` (`r513`), `2` `INTENTIONALLY_UNSUPPORTED` (`r461`, `r475`); nút thắt cold OCR `rapidocr p50 = 1932.29 ms` trên CPU; `MG9` giữ fail-closed `IR_MEMORY_BUDGET_EXCEEDED` ở `MAX_MEMORY_DECLARATIONS = 32`.
- **Unmeasured / Blocked Release Gates:** `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`0` hàng H-1 mở), `INDEPENDENT_GENERALIZATION = NOT_MEASURED`, `REAL_STUDENT_USABILITY = NOT_MEASURED`, `PHYSICAL_LOW_END = NOT_MEASURED`, `K-1 / S-2 / R-1 = PENDING_OWNER_DECISION` (`paid_project_confirmed: false`), `FE-2 / FE-3 / FE-4 / FE-6 = BLOCKED_OWNERSHIP` (worktree riêng `axo-geometry-library`), `PUBLICATION_HEAD = BLOCKED_PENDING_OWNER_REVIEW`.

**Unified geometry understanding, OCR & autonomous planning update 2026-11-16:** [Final Master Report](evaluation/geometry/runs/unified-geometry-understanding-ocr-autonomous-planning/FINAL_MASTER_REPORT.md) (candidate frozen `dbf610303`, `CACHE_VERSION = 143`, `0` lượt gọi AI live).
- **Resolved:** Độ phủ NL cục bộ trên `NC-*` tăng `4 / 21 -> 21 / 21` (`0` false served trên `11 / 11` ca phủ định), hỗ trợ `PlaneConstraintSpec(contains_points)` chứa `@id` (`6 / 6` ca `A4` + depth `<= 2`), bổ sung nguồn ngữ pháp `DEV37:diagram_benign` / `DEV37:sec_do_P_cat` / `COMP112:dp_unnamed_through_point`, nâng cấp OCR đối chiếu `layout-aware-ocr-reconcile/2` (`glyph_topology` `10 / 10`, `4 / 4` rendered positives, `0` false auto-accepts trên `3 / 3` adversarial negatives & `27` ảnh `real27` & `15` ảnh in ngoài), tách cache `_RAW_OCR_CACHE`/`_REREAD_CACHE`, và nâng `CACHE_VERSION = "143"` (`142:route-d -> 143:route-d`).
- **Still open:** `MG9` vẫn dừng fail-closed tại cổng ngân sách IR (`IR_MEMORY_BUDGET_EXCEEDED`, `34` decl sau chia sẻ đoạn với tối thiểu `33 > MAX_MEMORY_DECLARATIONS = 32` dù planner tìm thấy trong `33 <= 48` candidates); `9 / 27` ca `real27_text` từ chối sạch (`REFUSED`, `0` wrong served); toàn bộ `27 / 27` ảnh chụp thực tế `real27` đi qua `LOCAL_OCR_REVIEW_REQUIRED` (`median_cer = 0.0944`) thay vì tự động bỏ qua xác nhận người dùng.
- **Unmeasured / Blocked Release Gates:** `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`0` hàng H-1 mở), `REAL_STUDENT_USABILITY = NOT_MEASURED`, `PHYSICAL_LOW_END = NOT_MEASURED`, `K-1 / S-2 / R-1 = PENDING_OWNER_DECISION` (`paid_project_confirmed: false`), `FE-2 / FE-3 / FE-4 / FE-6 = BLOCKED_OWNERSHIP` (worktree riêng `axo-geometry-library`), `PUBLICATION_HEAD = BLOCKED_PENDING_OWNER_REVIEW`.

**Autonomous composition & planner search efficiency update 2026-11-16:** [Report](evaluation/geometry/runs/planner-autonomous-composition-and-search-efficiency/FINAL_PLANNER_SEARCH_REPORT.md).
- **Resolved:** Generalized autonomous planning & exact evaluation for `ask_distance_lines` (`Registry /33`, `Bridge /2`, `Planner /26`, `Exact Kernel /24` over derived/described lines across pyramid, prism, cube, tetrahedron); flexible `intersect_line_line` phrasing without mandatory `"hai"`; within-goal sibling state tracking `_pending` & `_emit` coalescing (`T1`/`E1` `10 -> 8` aux calls, `reused_intermediates = 2`, eliminating duplicate `H4` in `Scene3D`) with `"desc"`-isolated memo keying (`search_depth = 3` preserved on `test_family_a2`/`c2`/`section_vii`); cross-rule validated quote sharing (`MAT_VUONG_DUONG`, `MAT_RANG_BUOC`, `DINH_CAT_CANH`) and `built_so_far` / `reuse_through_point` (`orthogonal_projection_line`, `intersect_*`) grounding (`T3`, `T4`, `T5`, `DCC`); precondition-first pruning in `_EffectResolver._resolve` (`MG9` planner `54 -> 33 <= 48`, `pruned_nodes = 21`); `CACHE_VERSION` bumped `141 -> 142` (`test_stale_141_route_d_cache_row_is_invalidated_and_recomputed_under_142`).
- **Still open (contract & scope boundaries):** `MG9` now passes planner (`33 <= 48`) and fails closed at the IR memory ceiling (`IR_MEMORY_BUDGET_EXCEEDED`, `34 > MAX_MEMORY_DECLARATIONS = 32`, minimum `33 > 32`); `Local Geometry Parser /2` `m_ang` rule expects single-label `la` before `"với <desc>"` (`E1` dual-`@id` angle clause requires Gold `TypedFactNext /2` or AI extraction); `@id` inside `PlaneConstraintSpec` stays `INVALID_QUALIFIED_REF`; `FE-2/3/4/6` stay `BLOCKED_OWNERSHIP` in `axo-geometry-library`.
- **Unmeasured / Blocked Release Gates:** `H-1` sealed evaluation (`NOT_MEASURED`), `W2`/`W3` holdouts untouched, real student study (`NOT_MEASURED`), physical low-end device timing (`NOT_MEASURED`), live Gemini pilot `K-1/S-2/R-1` (`PENDING_OWNER_DECISION`), publication `HEAD` (`BLOCKED_PENDING_OWNER_REVIEW`).

**Compositional geometry planner capability expansion update 2026-11-16:** [Report](evaluation/geometry/runs/compositional-planner-capability-expansion/FINAL_PLANNER_REPORT.md).
- **Resolved:** Bridge DAG topological flattening (`goal_trees` `SkipJsonSchema` + `INTERNAL_FACT_FIELDS`), recursive Source Gate / Exact Kernel / Planner discovery across nested depth-2 `@id` chains, `derived_line` endpoints (`PA3`, `C3-dist`), multi-`@id` single goals (`MG5`, `D2`/`R1-F02`), 3-point sections (`SE3`), `RE10` multi-step composition (`DISCOVERED_FUNCTION_COMPOSITION`), `test_family_d2` (`SERVED`), `C6a @orthocenter(SBD)` sections (`26√3/27`), `DINH_CAT_CANH` existing cut-point reuse, Mode A `output-policy/1` on composite `effect-chain` goals, guarded cold-start regex parse (`< 500 ms`), and `ask_section_area` non-empty solid lookahead (`cr.cube_section_plus_inscribed_sphere`).
- **Still open (contract boundaries & cross-worktree):** `MG9` stays `PLAN_TOO_LARGE` under locked `MAX_MEMORY_DECLARATIONS = 32`; `@id` inside `PlaneConstraintSpec` stays `INVALID_QUALIFIED_REF` in `typed_fact_next.py`; `FE-2/3/4/6` remain `BLOCKED_OWNERSHIP` in separate `axo-geometry-library` worktree; non-algebraic trigonometric angles (`70°`/`50°` → `EXACT_DOMAIN_EXCEEDED`); unsupported oblique-triangle / diagonal-plane sections; right-angle marker hidden when asked (`output-policy/1`).
- **Unmeasured / Blocked Release Gates:** `H-1` sealed evaluation (`NOT_MEASURED`), `W2`/`W3` holdouts untouched, real student human study (`NOT_MEASURED`), physical low-end device timing (`NOT_MEASURED`), live Gemini pilot `K-1/S-2/R-1` (`PENDING_OWNER_DECISION`), publication `HEAD` (`BLOCKED_PENDING_OWNER_REVIEW`, 97 historical pending items, `0` new violations).

**Simulation-first MVP stabilization update 2026-11-16:** [Report](evaluation/geometry/runs/simulation-first-mvp-stabilization/FINAL_STABILIZATION_REPORT.md).
- **Resolved:** Undotted primed prism `Scene3D` topology/witness degradation (`ABCDA'B'C'D'` in `vmmu_r463` restored from 10 → 16 objects and 0 → 4 `ENGINE_VERIFIED` `perpendicular_witness`es in `engine.py::hop_dong_to_po_da_khai`, `CACHE_VERSION = 141`); A2 prose-summary transcription discrepancies on `AXO_DIMENSION_AWARE_VERIFIED_CONSTRUCTION_REPORT.md` lines 34, 205, 214, 215 resolved via `AGENTS.md §4` Correction Layer (`0` Kernel/Parser math errors across `r537`/`r460`/`r463`); end-to-end simulation-first Chromium journey `D1–D5` verified across all 4 viewports (`0` live VLM calls, `0` answer leaks).
- **Still open:** `FE-2/3/4/6` (`BLOCKED_OWNERSHIP` in separate `axo-geometry-library` worktree; `FE-2` dry-apply clean, `FE-4` trace auxiliary 3D dots await Frontend merge); `SimulationWorkspace.tsx` keeps `gridShown={false}` fixed on `Scene3DWorkspace` while `#chk-grid` toggles local checkbox state; non-algebraic angles (`70°`/`50°` → `EXACT_DOMAIN_EXCEEDED`); unsupported oblique-triangle / diagonal-plane sections; right-angle marker hidden when asked (`output-policy/1`).
- **Unmeasured / Blocked Release Gates:** `H-1` sealed evaluation (`NOT_MEASURED`), real student human study (`NOT_MEASURED`), physical low-end device timing (`PHYSICAL_LOW_END_NOT_MEASURED`), live Gemini pilot (`PENDING_OWNER_DECISION`), publication `HEAD` (`BLOCKED_PENDING_OWNER_REVIEW`, 97 historical pending items, `0` new violations).

**Dimension-aware mathematical facts & verified geometry construction update 2026-11-16:** [Report](evaluation/geometry/runs/dimension-aware-verified-construction/AXO_DIMENSION_AWARE_VERIFIED_CONSTRUCTION_REPORT.md).
- **Resolved:** `a^2` / `a^3` / metric-unit dimensional quantities (`expression.py`, `vmmu_r537` → `'a√6/3'`); verified height-from-angle, right-triangle Pythagorean, and `60°`/`120°` rhombus diagonal constructions (`trig_construction_certificates.py`, `vmmu_r460` → `'a³√2/3'`, `vmmu_r463` → `'4a³√3'`); `INSUFFICIENT_CONSTRAINTS` conflating capability gaps with underdetermined data (`determinacy_audit.py` + §4.4 soundness guard); `503` masking `MISSING_API_KEY` as `LIVE_AI_DISABLED`; generic contradiction/source-verification refusal titles in `SimulationWorkspace.tsx`.
- **Still open:** non-algebraic trigonometric angles (`70°`, `50°` in `vmmu_r266` → `EXACT_DOMAIN_EXCEEDED`); `10/27` REAL27 images needing OCR/region span confirmation (`vmmu_r537`, `vmmu_r463` on raw unedited OCR); typo tolerance (Owner S-1); unparenthesised plane after a missing period; sections needing a diagonal auxiliary plane (`dp_unnamed_through_point`); FE-2/3/4/6 (`BLOCKED_OWNERSHIP` in `axo-geometry-library`); right-angle marker hidden when it is the answer — pedagogical policy preserved.
- **Unmeasured:** independent unseen data, H-1, students.

**Grounded Vietnamese geometry understanding update 2026-11-15:** [Report](evaluation/geometry/runs/grounded-vietnamese-geometry-understanding/AXO_GROUNDED_VIETNAMESE_GEOMETRY_UNDERSTANDING_REPORT.md).
- **Resolved:** unnamed base / lateral edge / undotted prism / apex-less isosceles / unnamed base area not read; a premise value no quote reads silently dropped; a local partial parse reported only as "AI disabled".
- **Still open:** values in a² (doc_so lengths only); height from a given angle and legs from the hypotenuse (capability); typo tolerance (Owner S-1); unparenthesised plane after a missing period; diagnostics label INSUFFICIENT_CONSTRAINTS covers understood-but-unsupported; contradiction refusal title generic in the UI; FE-2/3/4/6 (ownership); right-angle marker hidden when it is the answer — pedagogical decision pending.
- **Unmeasured:** independent unseen data, H-1, students.

**Scene3D causal / pedagogical integrity update 2026-11-14:** [Report](evaluation/geometry/runs/scene3d-causal-pedagogical-integrity/AXO_SCENE3D_CAUSAL_PEDAGOGICAL_INTEGRITY_REPORT.md).
- **Resolved:** GEO-BE-V9415-001 on Route D (trace method); Route D unused-auxiliary misflags (asked line, source-stated point); given radius as a visual prerequisite; 90° plane–plane / skew angles not drawn; right-angle kind not bound to the proof.
- **Still open:** sections needing a diagonal auxiliary plane (e.g. "chứa BD và song song với SC"); trace-method auxiliary points not rendered (FE-4); library archetype multi_layer_aux_pyramid without readout_ids (FE-2); advanced catalog regeneration after merge (FE-3); right-angle marker hidden when it is the answer — pedagogical decision pending.
- **Unmeasured:** independent unseen data, H-1, students.

**Proof soundness / generalized angle update 2026-11-14:** [Report](evaluation/geometry/runs/proof-soundness-generalized-angle-invariance/AXO_PROOF_SOUNDNESS_GENERALIZED_ANGLE_REPORT.md).
- **Resolved:** /1 plane-angle witness defect (vertex-first triple; goal, vertex, value and scene unbound); perpendicular-planes rule; line–plane and line–line angles (meeting, and skew when proven ⊥) under shape freedom; leg ratios beyond equal legs; hybrid-preview fixture bundle stale after 9d5e9b408.
- **Still open:** skew lines not proven ⊥ (no parallel transport); derived points (midpoints, feet) outside the proof domain; prisms / several solids; ratios not stated (Pythagoras, similarity); isosceles / equilateral triangles without `regular_polygon`; oriented / dihedral angles; base convexity assumed, not checked; `_Domain` / `_ratio_sq` shared by search and verifier.
- **Unmeasured:** independent unseen data, H-1, students, the phrase "góc nhị diện".

**Target invariance / regular tetrahedron update 2026-11-14:** [Report](evaluation/geometry/runs/target-invariant-regular-solid-semantics/AXO_TARGET_INVARIANT_REGULAR_SOLID_REPORT.md).
- **Resolved:** GEO-BE-001 latent in this worktree; normalisation certifying an unexplored sign branch (≥ 2 anchors); r520 (shape freedom, plane angle proven); "tứ diện đều" without side (r559).
- **Still open:** proof rules only for plane angles (no line–plane / line–line / ratio under shape freedom, no perpendicular-planes rule); triangle shape fixed only by right angle + equal legs or regularity; similarity normalisation is ENGINE_DOMAIN only; oriented (signed dihedral) goals under shape freedom; other phrasings of "tứ diện đều".
- **Unmeasured:** independent unseen data, H-1, students.

**Cache safety / similarity scale update 2026-11-14:** [Report](evaluation/geometry/runs/certified-scale-cache-safety/AXO_CERTIFIED_SCALE_CACHE_SAFETY_REPORT.md).
- **Resolved:** stale SERVED rows replayed past tightened guards (cache 135); decimal comma values; the E2E distance oracle; figures fixed up to similarity with angle/ratio goals (certified); GEO-BE-001 in the axo-geometry-library worktree.
- **Still open:** cache has no revalidation on read — every future guard tightening needs a policy bump; shape-invariance proofs (r520); "tứ diện đều" without side carries no every-edge-equal fact (r559); base shape stated last refused by the gate (strict xfail); GEO-BE-001 not ported to this worktree's identical `display_names.py`; axo-geometry-library candidate freeze blocked by another session's dirty tree.
- **Unmeasured:** independent unseen data, H-1, real students, camera photos.

**Compositional clauses / simulation goals update 2026-11-14:** [Report](evaluation/geometry/runs/compositional-semantics-simulation-goals/AXO_COMPOSITIONAL_SEMANTICS_SIMULATION_GOALS_REPORT.md).
- **Resolved:** silent loss of comma- or "và"-joined sub-clauses at the parser; a named-plane definition inside a comma-joined premise sentence (gate UNGROUNDED_VALUE); goal before definition ("…bởi (P), biết (P) …"); cos/sin/tan of an angle (served as the angle, number NOT answered); an unbound angle-construction annotation (moved projection foot served); "thiếu dữ kiện" mislabel for scale-only determined angles.
- **Still open:** scale normalisation of similarity-invariant goals (r258, r520, r559); unnamed described point as a premise operand (R-1 contract); sub-solid volumes; reflections; an unnamed plane inside the question; decimal comma values ("3,5"); unnamed "cạnh bên"; anaphora "đó/này"; the independent scene checker does not check `perpendicular.foot`; the browser E2E has no construction-timing criterion for distance goals.
- **Unmeasured:** independent unseen data (BLOCKED_DATA), H-1, real students, camera photos, low-end hardware.

**Local diagnostics / image segmentation update 2026-11-14:** [Report](evaluation/geometry/runs/semantic-failure-safe-image-segmentation/AXO_SEMANTIC_FAILURE_SAFE_IMAGE_SEGMENTATION_REPORT.md).
- **Resolved:** every local refusal ended as LIVE_AI_DISABLED with no root cause; silent merge of multi-problem pages when the detector kept one region or ≤ 1 "Câu N" header was read; detector blocks offered as choices that parted a problem from its figure; a figure box spilling over a band cut was given to two problems; "mặt phẳng đáy" in angle questions, "qua trung điểm M của SA", "… là hình gì?", "Diện tích thiết diện … bằng".
- **Still open:** cos/tan of an angle (needs an output-policy version); described points inside premises (R-1 contract); sub-solid volumes; reflections; comma-joined long sentences (gate UNGROUNDED_VALUE); "(tham khảo hình vẽ)" inside a question; "thiết diện do (P) cắt"; goal before definition; underdetermined planes reported as not understood; multi-problem pages without options and without readable headers; columns with no clean cut; camera photos and handwriting.
- **Unmeasured:** independent unseen data (BLOCKED_DATA), H-1, real students, low-end hardware, frontend memory (unchanged frontend).

**Constraint-defined planes update 2026-11-13:** [Report](evaluation/geometry/runs/independent-geometry-plane-constraints/AXO_INDEPENDENT_GEOMETRY_PLANE_CONSTRAINTS_REPORT.md).
- **Resolved:** section questions on a plane defined by ∥ plane / ⊥ line / ∥ base / line + point / two intersecting lines were unread locally; coincident planes were refused as PARALLEL_PLANES.
- **Still open:** the local grammar does not generalize to independently written problems (2/120 on the locked holdouts; 114 not read); intersection lines with a constraint-defined plane; "mặt phẳng trung trực"; two parallel lines (no typed line ∥ line premise); underdetermined definitions refuse as LIVE_AI_DISABLED instead of PLANE_NOT_UNIQUE; multi-problem pages without readable "Câu N" headers are merged into one region without a prompt (5/20 synthetic composites); the registered locked-evaluation rule did not separate payload-origin negatives.
- **Unmeasured:** new external rights-cleared data (BLOCKED_DATA), independent H-1, human-verified regions, camera photos and handwriting, real students, physical low-end hardware; heap +3.2 MB over 12 analyses (INCONCLUSIVE).

**Verified section / intersection update 2026-11-13:** [Report](evaluation/geometry/runs/verified-section-intersection-dihedral-local/AXO_VERIFIED_SECTION_INTERSECTION_DIHEDRAL_LOCAL_REPORT.md).
- **Resolved:** angle constructions could draw the obtuse supplement (60° shown as 120°); sections by a three-point plane and plane–plane intersection lines were unreachable locally; the altitude of a lateral face ⟂ base was not drawn.
- **Still open:** a section plane stated inside a question sentence is refused by the Source Gate (by design); section planes defined by parallelism/perpendicularity ("qua M và song song với …") are not read by the new rule; coincident planes are refused with the imprecise code `PARALLEL_PLANES`; a plane touching the solid only in a point or an edge is not reachable locally (NOT_MEASURED); the real-problem corpus has no section/intersection items.
- **Unmeasured:** unseen-data evaluation, independent H-1, real students, physical low-end hardware; heap +2.78 MB over 12 signed-in analyses — no leak proven or excluded.

**Semantic-to-Scene3D update 2026-11-13:** [Report](evaluation/geometry/runs/semantic-to-scene3d-verified-simulation/AXO_SEMANTIC_TO_SCENE3D_VERIFIED_SIMULATION_REPORT.md).
- **Resolved:** angles ≠ 90° had no goal construction in the scene; right-angle witnesses were relabelled as segment lengths; step buttons were 26 px on phones; centroid-foot / face ⟂ base / late square side were unreadable locally.
- **Still open:** the altitude of a face ⟂ base is not drawn (volume correct); sections and plane–plane intersection lines are not reached by the local parser; sub-solid volumes; unnamed descriptor points ("trọng tâm của tam giác ABC"); a role-slot value in a sentence that also carries a projection descriptor is refused by the Source Gate's closed grammar (separate sentences work); scale-free figures (MISSING_DIMENSION); free points; no parameter interaction (camera only, by design); the conclusion step's learner text still reads "cos² … = value" in the backend event (not shown in the workspace).
- **Publication:** one new finding in history — a synthetic test password in `browser_simulation_e2e.mjs` (blob `2bfce9c8…`, commit `fe835d424`, removed at `8da3ea754`); needs an Owner decision, no history rewrite.
- **Unmeasured:** unseen-data evaluation, independent H-1, real students, physical low-end hardware; heap grew 2.5 MB over 12 analyses in one signed-in page (history keeps each envelope) — no leak proven or excluded.

**Local semantic update 2026-11-13:** [Report](evaluation/geometry/runs/local-semantic-source-gate-reliability/AXO_LOCAL_SEMANTIC_SOURCE_GATE_RELIABILITY_REPORT.md). Changes to the controlled-vision list below:
- **Resolved:** SQLITE_BUSY / 401 cascade under concurrent uploads (OCR off the event loop); the split-span confirmation problem (`4BCD-` `A'B'C'D'`) has extend/restore; `… theo a bằng` and value-at-`biết` Source Gate gaps.
- **Still open (capability, `semantic17_case_diagnostics.json`):** cos/tan output functions (need an output-policy version, not a gate change); sub-solid volume goals; centroid-foot oblique prisms; lateral face ⟂ base; point reflections; dot-less prism notation (must ask, not guess); planes without parentheses; area premise values; role-named angle operands; scale-free answers; free-parameter invariance; isosceles-vertex and hypotenuse-leg facts; a square whose side is given by a later `AB = …` (asks for confirmation today).
- **Angle in degrees:** the frontend degree label is correct but invisible in the shipped workspace, which hides the final answer; decide where a learner should see a served angle.
- **Throughput:** 8 simultaneous uploads now succeed but queue (~13 s p50); OCR is CPU-bound.
- **Gate burden:** 13 of 16 all-facts images held only for false-alarm span flags (3 without a diagram hold); no change without human-verified references.

**Controlled-vision update 2026-11-13:** [Report](evaluation/geometry/runs/controlled-vision-real-image-validation/AXO_CONTROLLED_VISION_REAL_IMAGE_VALIDATION_REPORT.md). Open issues:
- **Parser / Source Gate coverage (highest value).** On verified text, 12 polyhedron statements stop at the local parser (unparsed goal/fact clauses, `EMPTY_SOLIDS` for `ABCDA'B'C'D'`) and 5 at the Source Gate (`NOT_ASKED_IN_SOURCE` on "… theo a bằng" / "Tính cosin …", `UNGROUNDED_VALUE`, `SOURCE_PREMISE_UNREAD`). Case specifications: `geometry_capability_gap_backlog.json`.
- **Kernel gaps.** `EXACT_DOMAIN_EXCEEDED` on a pyramid volume with a 30° included angle; right-isosceles legs from the hypotenuse (carried over).
- **Confirmation flow.** A span edit cannot remove whitespace between two OCR tokens of one solid name (`4BCD-` `A'B'C'D'`). Such images need a free edit, which counts against the student.
- **Gate burden.** 12/19 evaluation images had every critical fact right but were held, mostly for `DIAGRAM_FACTS_UNVERIFIED`. Do not relax this without a measured false-acceptance bound.
- **Still unmeasured / blocked:** live Vision (owner approval), real students, independent H-1, physical low-end hardware, PostgreSQL concurrency. Publication HEAD awaits the Owner's decision on 18 exact blobs.

**Comparative image-input update 2026-11-11:** [Report](evaluation/geometry/runs/real-image-ocr-vision-comparative-acceptance/AXO_REAL_IMAGE_OCR_VISION_COMPARATIVE_ACCEPTANCE_REPORT.md) corrects older OCR summaries below: median CER five-polyhedral0.1135; historical12 images developer-exposed, not independent H1. Fixed worker EOF/protocol/cleanup, Unicode span offsets, stale confirmation, worded dimension comparison and prepare-session event-loop blocking. Still open: small corpus8/0 new served (existing hypotenuse deduction gap on r446 remains `GEOMETRY_CAPABILITY_GAP`, no kernel expansion); handwriting/new multi-problem coverage absent; no real students, live Vision, H1 or physical low-end study. Precursor concurrent5/20 HTTP500 remains observed; controlled SQLite mechanism fixed, fresh follow-up10/10 and the sealed candidate `70b22cc71` benchmark20/20 with0 captured server exceptions (`ocr_worker_resource_profile_final.json`), but exact original cause, sustained or wider concurrent load and PostgreSQL remain unestablished. Final regression: product tests pass (backend14259 passed, frontend2018 passed); whole-HEAD publication stays blocked by97 pending entries unchanged from baseline. Live execution/cost accounting awaits explicit owner authorization; provisional architecture remains `DECISION_PENDING_LIVE_EVIDENCE`.

**Image-first OCR & verified image-to-3D update 2026-11-10 (`evaluation/geometry/runs/image-first-ocr-verified-geometry/ALGOSIM_IMAGE_FIRST_OCR_VERIFIED_GEOMETRY_REPORT.md`, branch `feat/local-first-geometry-understanding`, product `bdc07a855`):** Replaces document-level binary OCR rejection (`LOCAL_OCR_DIAGNOSTIC_ONLY`, `0/16` on `External16`) with `LOCAL_OCR_SPAN_VERIFIED_WITH_STUDENT_CONFIRMATION`: on-demand sidecar OCR worker (`local_ocr_worker.py` + `local_ocr.py`, `+0.0 MB` idle RSS delta when unused), layout-aware dual-OCR reconciler (`ocr_reconcile.py` + `ocr_lexicon.py` + `local_ocr_route.py`, `min_agreeing_families = 2`, `prime_drop_conflict`, `prime_probe_slots`, `figure_bboxes` separation, and 6-state diagram dependency classification), cutting printed `External16` median CER from `0.1208` / `0.1381` to `0.0333` (`0.0%` silent math-span corruption across `ext_prt_01..14`), plus span-level student confirmation UI (`#photo-span-review` in `PhotoProblemPanel.tsx` and `photo-problem-flow.ts` with Base64 JPEG crop previews, 1-click alternative chips, and offset-spliced inline edits saving median `98.9%` keystrokes). Across `External16` (`11` in-scope printed polyhedral problem instances), strictly separated outcomes achieve **`1/11` Outcome A (`LOCAL_AUTO`, `0` AI calls, `0` edits: `ext_prt_01` -> `{'q1': 'a³√3/3', 'q2': 'a√21/21'}`)** and **`10/10` Outcome C (`USER_CORRECTED_SIMULATED`, `0` AI calls)** = **`11/11 (100.0%)` across A + C** (`0` wrong-served, `0` `Scene3D` continuity violations; `6/6` out-of-scope/diagram-only/handwritten refused). Evaluation on `12` unseen MIT `anvo25/vmmu` images (`new_ext_01..12`) solves `new_ext_01` (`'2a√57/19'`) and surfaces 3 new `GEOMETRY_CAPABILITY_GAP` items (`new_ext_02` scale-invariant cube angle without side length, `new_ext_03/04` `"có tất cả các cạnh (đều) bằng a"` on right prism / regular quad pyramid in `registry.py`, and `new_ext_05` isosceles right triangle leg deduction from hypotenuse `AC = 2a` in `engine.py`). Remaining open items: `HANDWRITING_REQUIRES_VISION_OR_CONFIRMATION` (`ext_hw_b1_01`), `LIVE_VISION_EVALUATION = NOT_MEASURED` (`vision_live_readiness.json`), `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`SEALED_CORPUS = MISSING`), `PHYSICAL_LOW_END_NOT_MEASURED`, `new_ext_02..05` `GEOMETRY_CAPABILITY_GAP`s, `DEV72-G2/G3/G4/G6/G7` strict XFAILs, `ISSUE-ARCH-PARTIAL-STATED-CUT-NAMING`, `ISSUE-ARCH-HISTORY-REOPEN-DROPS-SCENE3D`, and `ISSUE-ARCH-ROUTE-D-DIACRITIC-FREE-INPUT`.

**Formal correctness hardening, Hybrid gap closure & real-world acceptance update 2026-11-10 (`evaluation/geometry/runs/formal-correctness-real-world-acceptance/ALGOSIM_FORMAL_CORRECTNESS_REAL_WORLD_ACCEPTANCE_REPORT.md`, branch `feat/local-first-geometry-understanding`, product `d20d7fdcd`):** Replaces 5-sample height-invariance probing with formal rational polynomial algebra over $\mathbb{Q}[t]$ ($t = h^2 > 0$) and standalone `verify_height_invariance_certificate` (`height-invariance-certificate/2`, `PO-1`..`PO-8`, `31/31` tests PASS), closes `EXT-GAP-OUTPUT-POLICY` (`output-policy/1`: exact `Fraction`/`Radical` preserved in `answer_exact[k].coef` alongside rounded decimal `"4,7"` for `ext07` and degree `"30°"` for `ext11`, plus frontend `exact_symbolic` display in `Scene3DExplorer`), `EXT-GAP-REGULAR-PRISM-HEIGHT-PHRASE` (`"chiều cao bằng a"` on `khối lăng trụ tam giác đều`; `ext11`), `EXT-GAP-AREA-PREMISE` (`face_area` / `polygon_area` on square/rectangular faces; `ext12`), single-letter circumflex angle `Â = 60°` and noun-phrase / `"… bằng"` goals (`ext07`, `ext12`; `27/27` tests PASS), `EXT-GAP-RATIO-GOALS` (`trapezoid_base_ratio`, `plane_parallel_two_lines`, `ask_length_ratio` for `ext04` `KC/KB = 1/2`, and 3D polygon Gram `ask_area_ratio` for `ext05` `S1/S2 = 6/5`), and `EXT-GAP-INVERSE-LATERAL-ANGLE` (isosceles-base prism altitude deduced from lateral diagonal angle with vertical lateral face + compound volume & skew-distance goals for `ext06` `a³√15/4` and `a√15/5`; `18/18` tests PASS, `0` per-problem handlers). Promotes External17 diagnostic replay from **`6/17` to `12/17`** (**`12/12 = 100.0%`** in-scope polyhedral problems solved with `0` AI calls, `5/5` out-of-scope/diagram-only refused, `0` wrong-served) and reconciles prior performance report vs JSON numbers (`performance_reconciliation.json`; `14,229` backend pytest passed, `0` failed, `15` strict XFAILs; `2,011/2,011` Vitest passed; `22/22 + image` Chrome E2E at `100%` & `110%` zoom). Remaining open items: out-of-scope vector/curved/diagram-only items (`ext08, 10, 13, 14, 15`), `LIVE_VISION_EVALUATION = NOT_MEASURED` (`vision_live_readiness.json`), `LOCAL_OCR_PRODUCTION_STATUS = LOCAL_OCR_DIAGNOSTIC_ONLY` (`0/16` real complete-problem images pass local OCR fidelity gate), `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`SEALED_CORPUS = MISSING`), `PHYSICAL_LOW_END_NOT_MEASURED`, `DEV72-G2/G3/G4/G6/G7` strict XFAILs, `ISSUE-ARCH-PARTIAL-STATED-CUT-NAMING`, `ISSUE-ARCH-HISTORY-REOPEN-DROPS-SCENE3D`, and `ISSUE-ARCH-ROUTE-D-DIACRITIC-FREE-INPUT`.

**Real-world end-to-end reliability update 2026-11-10 (`evaluation/geometry/runs/real-world-end-to-end-reliability/ALGOSIM_REAL_WORLD_END_TO_END_RELIABILITY_REPORT.md`, branch `feat/local-first-geometry-understanding`, product `7994da7a6`):** Closed the false `MISSING_DIMENSION` refusals on height-invariant goals (Exact Kernel invariance certification, labelled illustrative scene) and part-to-part ratio points; External17 diagnostic replay `4/17 → 6/17`, `0` wrong-served (`14,153` backend pytest passed, `0` failed, `15` strict XFAILs; `2,010` Vitest passed; `12/12 + image` Chrome E2E). Still open, with Replay 1/2/3 root-cause evidence in `live_ai_disabled_root_cause_analysis.json`: `EXT-GAP-RATIO-GOALS` (length ratio KC/KB and area ratio S1/S2 on metric-free bases — ext04, ext05), `EXT-GAP-INVERSE-LATERAL-ANGLE` (base height from angle with a lateral plane — ext06), `EXT-GAP-OUTPUT-POLICY` (rounding "làm tròn đến hàng phần mười" and degree answers "số đo góc" — ext07, ext11), `EXT-GAP-AREA-PREMISE` (face-area premise — ext12), `EXT-GAP-REGULAR-PRISM-HEIGHT-PHRASE` ("chiều cao bằng a" on khối lăng trụ tam giác đều — ext11), parser/Source Gate wording gaps (`Â = 60°` Unicode circumflex, noun-phrase / `… bằng` MC goals without "Tính", compound heterogeneous goals, "Mặt phẳng (P) và đường thẳng d cắt nhau tại I", "đáy là hình vuông cạnh 2 tâm O" → `UNGROUNDED_VALUE`), out-of-scope vector/curved/diagram-only items (ext08, 10, 13, 14, 15), `LIVE_VISION_EVALUATION = NOT_MEASURED` (protocol in `vision_live_readiness.json`, owner approval pending), local OCR `0/16` on real complete-problem images, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `PHYSICAL_LOW_END_NOT_MEASURED`.

**Unified geometry capability expansion & verified image-to-3D update 2026-11-10 (`evaluation/geometry/runs/unified-angle-geometry-verified-image-to-3d/ALGOSIM_UNIFIED_GEOMETRY_IMAGE_TO_3D_REPORT.md`, branch `feat/local-first-geometry-understanding`, product `c61a35897`):** Implements composable `EXT-GAP-ANGLE-PREMISE` (`line_plane_angle`, unoriented `plane_plane_angle`, oriented half-plane `dihedral_angle` `[P, edge, Q]` separating acute `60°` vs supplementary obtuse `120°`, `line_line_angle`, `vertex_angle`; fail-closed `UNDERDETERMINED_POINT` with `0` arbitrary `Scene3D` on circle-locus feet and `AMBIGUOUS_FACT` on bare dihedral edges), `CURRICULUM-FAMILY-1` (`right_trapezoid`, `isosceles_trapezoid`, `isosceles_triangle`, `triangle_altitude`), and `CURRICULUM-FAMILY-2` (`rhombus` with named `60°/120°` angle or diagonals — never assuming `60°` on bare `hình thoi` — plus `parallelogram` and `triangle_sas` in rational Gram `ℚ`), strictly distinct from `DEV72-G2/G3`. Hardens `verify_ocr_input_fidelity`, `reconcile_dual_ocr_texts`, and `route_image_or_prepare_outcome` against `has_diagram`/`is_handwritten` bypasses and shared dual-OCR corruptions (`600°`, `S,ABCD`, `ABC-ABC`, `S.A8CD`, `aV7`, stacked fraction bars), promoting `ORACLE_TEXT_DOWNSTREAM_REPLAY` on the 17 external exam statements from `2/17` to `4/17` solved (`+2/17` `MISSING_DIMENSION`, `0` wrong-served) and promoting `2` formerly-unsupported base cases in `test_correctness_ocr_performance.py::test_05a` (`14,138` backend pytest passed, `0` failed, `15` strict XFAILs preserved; `2,000` Vitest passed). Remaining open items (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED` with `EXTERNAL_SOURCE_AVAILABLE` / `INDEPENDENT_GROUND_TRUTH_PENDING`, `LIVE_VISION_EVALUATION = NOT_MEASURED`, `LOCAL_OCR_PRODUCTION_STATUS = LOCAL_OCR_DIAGNOSTIC_ONLY`, `DEV72-G2/G3/G4/G6/G7`, general non-midpoint lateral edge ratios & lateral-face area premises, `ISSUE-ARCH-PARTIAL-STATED-CUT-NAMING`, `ISSUE-ARCH-HISTORY-REOPEN-DROPS-SCENE3D`, and `ISSUE-ARCH-ROUTE-D-DIACRITIC-FREE-INPUT`) remain tracked below.

**Real-world geometry data acquisition, handwritten OCR & evidence reconciliation update 2026-11-10 (`evaluation/geometry/runs/real-world-printed-handwriting-acquisition/ALGOSIM_REAL_WORLD_PRINTED_HANDWRITING_REPORT.md`, branch `feat/local-first-geometry-understanding`, product `094193d2d`):** Acquires `38` real external printed, handwritten, and diagram-only geometry images from `5` audited Internet/academic sources (`14` `MIT` `anvo25/vmmu`, `6` `UIT-HWDB-line`, `18` `LICENSE_UNVERIFIED` `hoidap247.com` kept in gitignored `.superpowers/external_image_cache/`, `0` image binaries committed), fixes `Bug R1` (`_page_trim_cuts_dark_ink` + `_sandwich_prose_merge`, `1/38 -> 0/38` premise truncations) and `Bug R2` (`_filter_multi_problem_candidates`, `5/15 -> 0/15` false multi-problem splits) in `region_detector.py`, extends external exam grammar in `local_geometry_parser.py`, `registry.py` (`Cho`-root `chóp đều`/`lăng trụ đều` base regularity), and `adaptive_input_router.py` (newline MC option stripping), benchmarks isolated `VietOCR-HW ONNX` (`B3` prose `mean CER = 0.0560`, kept unloaded for `+0.0 MB` text-route RSS delta), reconciles `Dev72` (`56 + 10 = 66/72` aligned, `DEV72-G2..G7` vs `CURRICULUM-FAMILY-1..5`, `7` decorator sites = `15` runtime strict XFAILs) and C26's `7` `construct_plane_section` cases (`0` `Scene3D` errors; `SOURCE_OBJECT_MISMATCH` if omitted), and re-prioritizes `EXT-GAP-ANGLE-PREMISE`, `CURRICULUM-FAMILY-1`, and `CURRICULUM-FAMILY-2` ahead of `DEV72-G2/G3`. Remaining open items (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED` with `EXTERNAL_SOURCE_AVAILABLE` / `INDEPENDENT_GROUND_TRUTH_PENDING`, `LIVE_VISION_EVALUATION = NOT_MEASURED`, `LOCAL_OCR_PRODUCTION_STATUS = LOCAL_OCR_DIAGNOSTIC_ONLY`, `EXT-GAP-ANGLE-PREMISE`, `CURRICULUM-FAMILY-1/2`, `DEV72-G2/G3/G4/G6/G7`, `ISSUE-ARCH-PARTIAL-STATED-CUT-NAMING`, and `ISSUE-ARCH-ROUTE-D-DIACRITIC-FREE-INPUT`) remain tracked below.

**Independent H-1, real-world vision & low-end acceptance update 2026-11-09 (`evaluation/geometry/runs/independent-h1-real-world-acceptance/ALGOSIM_INDEPENDENT_ACCEPTANCE_REPORT.md`, branch `feat/local-first-geometry-understanding`, product `87497d79a`):** Extends `score_independent_holdout_equivalence.py` to 8 anti-contamination layers (`scan_eight_layer_contamination` + `validate_h1_case_13_fields`), extends `local_geometry_parser.py` across 4 Vietnamese curriculum phrasings (`1e` optional `có` in cube edge, `3a` optional `với nhau` in pairwise perpendicular, `5g`/`5h` named `intersect_line_plane`/`intersect_line_line` premises closing `s05_dau_tieng_viet` `{"q1": "5√2/3"}`, and `7f`/`7h` compound diagonal + volume goals; `18/18` positive SERVE + `7/7` negative REFUSE on the 25-case diagnostic stress suite with `0` AI calls and `0` `WRONG_SERVED`), fixes `route_text_input` (`Case D` missing-data refusal -> `LOCAL_AMBIGUOUS_CLARIFICATION`), replaces ground-truth-dependent `Case A` reconciliation with `reconcile_dual_ocr_texts` (`used_ground_truth = False`, serving `s05_dau_tieng_viet` clean with `0` AI calls while refusing `s05_dau_tieng_viet_degraded`), hardens all 13 math symbol error classes in `verify_ocr_input_fidelity` and `compare_ocr_and_vision_facts`, and ranks `DEV72-G2` + `DEV72-G3` as the top 2 capability gaps for the next wave. Remaining open items (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED` / `Gate A = PENDING_EXTERNAL_CORPUS`, `REAL_WORLD_CORPUS_NOT_AVAILABLE` / `Gate B = REAL_WORLD_IMAGE_NOT_MEASURED`, `LIVE_VISION_EVALUATION = NOT_MEASURED`, `LOCAL_OCR_PRODUCTION_STATUS = LOCAL_OCR_DIAGNOSTIC_ONLY`, `Gate D = RESOURCE_CONSTRAINED_SIMULATION_ONLY`, `DEV72-G2/G3/G4/G6/G7`, `ISSUE-ARCH-PARTIAL-STATED-CUT-NAMING`, and `ISSUE-ARCH-ROUTE-D-DIACRITIC-FREE-INPUT`) remain tracked below.

**Correctness hardening, local OCR & low-end performance optimization update 2026-11-09 (`evaluation/geometry/runs/correctness-ocr-performance-optimization/ALGOSIM_CORRECTNESS_OCR_PERFORMANCE_REPORT.md`, branch `feat/local-first-geometry-understanding`, product `f96db02eb`):** Reconciles all `66/90` `answers != expected_answers` diffs in `local_parser_benchmark_receipt.json` as `geometry_oracle.py` squared-rational ($x^2 \in \mathbb{Q}$) vs canonical radical string formatting (`147/147` 1-to-1 goal-bound exact match, `0` mismatches), verifies both directions on `N3` and `HB43` (`QUOTE_NOT_IN_SOURCE` on tampered quotes; solved on clean text) and resolves `S2-E-E01_oxyz` from `s2-student-language-pilot-corpus.json` (`REFUSED: OUT_OF_SCOPE`), hardens `local_geometry_parser.py` (`_VAL` boundary, `7f` solid-notation check closing `s02_phay_can_phan_so`, Stage `7k` sub-clause guard, `12/12` mutation probes `P01`–`P12` fail-closed, plus `_PARSER_CACHE` `353.3x` speedup `13.286 -> 0.038 ms`), adds `extract_structured_math_tokens`, 6-criteria `verify_ocr_input_fidelity`, and `compare_ocr_and_vision_facts` (`Cases A–D` + conflict confirmation) in `adaptive_input_router.py`, and establishes `NO_RUST_NEEDED` (`rust_feasibility_receipt.json`). Remaining open items (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `REAL_WORLD_CORPUS_NOT_AVAILABLE`, `LIVE_VISION_EVALUATION = NOT_MEASURED`, `LOCAL_OCR_PRODUCTION_STATUS = LOCAL_OCR_DIAGNOSTIC_ONLY`, `DEV72-G2/G3/G4/G6/G7`, `ISSUE-ARCH-PARTIAL-STATED-CUT-NAMING`, and `ISSUE-ARCH-ROUTE-D-DIACRITIC-FREE-INPUT`) remain tracked below.

**Local-first geometry understanding & verified AI fallback update 2026-11-09 (`evaluation/geometry/runs/local-first-geometry-understanding/ALGOSIM_LOCAL_FIRST_GEOMETRY_UNDERSTANDING_REPORT.md`, branch `feat/local-first-geometry-understanding`, product `63539c2f0`):** Closes all 5 Phase 0 pre-flight blockers (`phase0_reconciliation_verification_receipt.json`: `Dev72` `56/56 = 100.0%` supported vs `56/62 = 90.32%` all-in-scope reconciliation, `DEV72-G2..G7` vs `W11-G2..G7` namespace registry, `12/12` `benchmark_12_fixtures_reverification`, `engine.py` `EXHAUSTIVE_HALF_SPACE_SIGN_ENUMERATION` across $2^{m-1}$ independent off-base apices including trilateration apices, and CRLF-normalized `EVALUATION_CANDIDATE.json` `0493da33470c43ec…` across `108` measured files), adds `local-geometry-parser/1` (`backend/app/ai/local_geometry_parser.py`, `139/139 = 100.0%` supported positives solved locally with `0` AI calls across `196` cases, `0` `WRONG_SERVED`, `0` `FALSE_REFUSAL`) and `adaptive-input-router/1` (`backend/app/ai/adaptive_input_router.py`, `T1` `0` AI calls on supported text; `I1` `2.0 -> 1.0` AI call per math image, `-50.0%` total AI calls and `100%` elimination of the 2nd `TypedFactNext` call; `I2` `LOCAL_OCR_DIAGNOSTIC_ONLY`), and establishes `HYBRID_CAPABILITY_NEXT_PHASE_PLAN = READY` for `DEV72-G2, G3, G4, G6, G7` while preserving all 15 strict XFAILs. Remaining open items (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `REAL_WORLD_CORPUS_NOT_AVAILABLE`, `LIVE_VISION_EVALUATION = NOT_MEASURED`, `DEV72-G2/G3/G4/G6/G7`, `ISSUE-ARCH-PARTIAL-STATED-CUT-NAMING`, and `ISSUE-ARCH-ROUTE-D-DIACRITIC-FREE-INPUT`) remain tracked below.

**Release stabilization, evidence integrity & independent validation readiness update 2026-11-09 (`evaluation/geometry/runs/release-stabilization-validation-readiness/ALGOSIM_RELEASE_STABILIZATION_REPORT.md`, branch `feat/release-stabilization-validation-readiness`, product `b8a9e57b4`):** Reconciles all 7 cross-artifact discrepancies from `independent-geometry-and-vision-evaluation` (`evidence_reconciliation_receipt.json`, keeping frozen historical raw receipts byte-untouched), generalizes `engine.py` (`off_base_anchors`, `MAX_SECONDARY_HEIGHT_ANCHORS = 4`, `_non_empty_anchor_flips`) to enumerate all $2^{m-1}-1$ relative half-space sign combinations across multiple independent off-base height anchors (`AMBIGUOUS_FACT` fail-closed when mirror-sensitive goals diverge), hardens `region_detector.py::crop_holds_all_content` with `_has_faint_ink_outside_bbox` (detecting faint secondary lines outside large crops `area_ratio >= 0.35`) and `unified_input.py` with `fallback_disagreement` preservation/confirmation guards, extends `score_independent_holdout_equivalence.py` with 6-layer H-1 anti-contamination checking (`H1_INFRASTRUCTURE_READY`, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`), and documents the 10-question architecture gap audit for `G2 (PL5, PA3, HB35)`, `G3 (MG5)`, `G4 (SE3, HB36)`, `G6 (MG9, HB37)`, and `G7 (RE10, HB38)` (`DESIGN_ONLY_DEFERRED`, preserving all 15 strict XFAILs). Remaining open items (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `REAL_WORLD_CORPUS_NOT_AVAILABLE`, `LIVE_VISION_EVALUATION = NOT_MEASURED`, `G2/G3/G4/G6/G7`, `ISSUE-ARCH-PARTIAL-STATED-CUT-NAMING`, and `ISSUE-ARCH-ROUTE-D-DIACRITIC-FREE-INPUT`) remain tracked below.

**Independent geometry & real-world vision evaluation update 2026-11-09 (`evaluation/geometry/runs/independent-geometry-and-vision-evaluation/INDEPENDENT_GEOMETRY_AND_VISION_EVALUATION_REPORT.md`, branch `integration/parallel-ingestion-reasoning`, product `e6a0bb863` / freeze `5f2de7ee1f87100aea080b553de7c3c0eaa7a72c`, reconciled by `release-stabilization-validation-readiness`):** Workstream A (`eval/real-world-vision`, `e872d025e`) confirms `REAL_CAPTURED_IMAGE = 0` and `SCANNED_DOCUMENT = 0` (`REAL_WORLD_CORPUS_NOT_AVAILABLE`), keeps `LIVE_VISION_EVALUATION = NOT_MEASURED` under `ALLOW_LIVE_AI=0`, establishes `LOCAL_OCR_DIAGNOSTIC_ONLY` (`CURRENT_GEMINI_VISION_PREFERRED` for product path after measuring 5 local OCR setups where `tesseract 5.5.3` has `0.00%` strict math-symbol recall and `Candidate A2` requires `755 MB` RAM + `1,269.6 ms` CPU for `13.6%–22.7%` pass rate), and tightens `region_detector.py::crop_holds_all_content` (`area_ratio >= 0.25`) + `unified_input.py` (`missing_regions` when `crop_area_ratio < 0.35`), reducing Section VIII aggressive-crop missed blocks from `4/9 (44.44%)` to `0/9 (0.00%)`. Workstream B (`eval/independent-geometry`, `04ec8e418`) evaluates a 46-case non-independent held-out benchmark (`HB01`–`HB46`, `0` overlap with 72-case dev matrix, 18/18 groups: `34/34 = 100.0%` supported in-scope served, `34/38 = 89.47%` all in-scope positive incl. `HB35`–`HB38` probes for `G2/G4/G6/G7`, `8/8 = 100.0%` negative refused/clarified, `0` `WRONG_SERVED`; `GEOMETRY_HELDOUT_EVALUATED_NONINDEPENDENT`), hardens `engine.py` (`_dinh_tu_ba_canh_ben`, `_flip_apices`) to enforce mirror-solution equivalence (`+z` vs `-z`) across multi-apex heights (`AMBIGUOUS_FACT` fail-closed when mirror-sensitive goals diverge), and proves via `OCR_C1`–`OCR_C5` that re-extracting `TypedFactNext` from OCR-corrupted text (Path 2b) produces silent wrong answers on prime loss `(A'BC)->(ABC)` and digit misreads (`SA=3->8`). Remaining open items (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `REAL_WORLD_CORPUS_NOT_AVAILABLE`, `G2/G3/G4/G6/G7` capability boundaries, `ISSUE-ARCH-PARTIAL-STATED-CUT-NAMING`, and `ISSUE-ARCH-ROUTE-D-DIACRITIC-FREE-INPUT`) remain tracked below.

**Hybrid stabilization & local-first intelligent image ingestion update 2026-11-09 (`evaluation/geometry/runs/algosim-local-first-image-ingestion/LOCAL_FIRST_IMAGE_INGESTION_REPORT.md`, branch `feat/algosim-local-first-image-ingestion`, product `c7b15b23a`):** Stabilizes the `feat/hybrid-goal-driven-planner` candidate (zero-length guard removed from `engine.py::_Dung._kc2_do_dai` — distance semantics, corrected in `evaluation/geometry/runs/parallel-ingestion-reasoning/receipt-correction.md` — + `E9`/`Test5` metamorphic alignment, `115/115` passed), adds local HSV shadow detection + C-level illumination normalization and shadowed paper boundary preservation in `region_detector.py` (`class_05_shadowed` recall `0.4233 -> 1.0000`, `11/11` image classes PASS), eliminates duplicate Base64/image normalization and redundant layout segmentation (`median_preprocess_ms` `-38.4%`, `median_e2e_ms` `-34.6%`), and preserves user edits on extracted problem text in `document_reader.py::merge_supplemental_text` and `ProblemInput.tsx` with `0` redundant VLM calls (`8/8` provider scenarios PASS, Journeys A–E PASS). Remaining open items (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `ISSUE-ARCH-PARTIAL-STATED-CUT-NAMING`, and `ISSUE-ARCH-ROUTE-D-DIACRITIC-FREE-INPUT`) remain tracked below.

**Goal-driven planner & generalization verification update 2026-11-08 (`evaluation/geometry/runs/hybrid-goal-driven-planner/GOAL_DRIVEN_COMPOSITION_REPORT.md`, branch `feat/hybrid-goal-driven-planner`, product `6c961c884`):** Resolves the false refusal (`FACT_INCOMPLETE`) on valid orthogonal projections of points already lying on the target plane ($P \in Q \implies \operatorname{proj}_Q(P) = P$) in `registry.py::parse_descriptor_inputs`, attaches `free=("Z",)` and `requires=(("off_plane", "Z", "Q"),)` to the `Normal(Q)` witness contract (`orthogonal_projection.planning_extra[0]`), unifies structural coplanarity closure (`_diem_tren_mat`) across `_EffectResolver._tren_mat` and `_phap_tuyen`, enables cost-`0` `premise` normal selection on structurally equivalent planes and cost-`0` reuse of existing `projection` premises (`reused_projection=True`) across `planner.py`, `registry.py`, and `engine.py`, enforces fail-closed `DEGENERATE_POINTS` refusal on 0-length measured segments in `engine.py::_Dung._kc2_do_dai`, and exposes `candidate_count`, `pruned_nodes`, `rejection_reasons`, `selected_plan`, and `plan_cost` in `search_telemetry` (`18/18` in `test_goal_driven_planner_generalization.py`). Forward-referenced non-topological descriptor chains (`D1`, `R1-F01`), general depth `>= 3` trees, dual-described segments (`D2`), `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `ISSUE-ARCH-PARTIAL-STATED-CUT-NAMING`, and `ISSUE-ARCH-ROUTE-D-DIACRITIC-FREE-INPUT` remain tracked below.

**Production dynamic function composition update 2026-11-08 (`evaluation/geometry/runs/hybrid-production-composition/PRODUCTION_DYNAMIC_COMPOSITION_REPORT.md`, branch `feat/hybrid-production-composition`, product `93b0dfcef`):** Enables bounded depth-2 dynamic function composition (`search_generated_steps != []`, `DISCOVERED_FUNCTION_COMPOSITION`) on the production `Hybrid /4` route for topologically declared projection-over-descriptor `DescribedPointSpec` chains (`orthogonal_projection` / `orthogonal_projection_line` over `midpoint`, `centroid`, `intersect_line_line`, `intersect_line_plane`, `orthogonal_projection`, `orthogonal_projection_line`) with recursive `effect-chain` Source Gate and Exact Kernel verification and multi-goal intermediate reuse (`11/11` in `test_production_dynamic_composition.py`). Forward-referenced non-topological chains (`D1`, `R1-F01`), general depth `>= 3` trees, non-projection outer descriptors, dual-described segments (`D2`), and property-defined inner points (`orthocenter`, `circumcenter`) remain fail-closed (`BRIDGE_UNSUPPORTED_DESCRIBED_POINT`); `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `ISSUE-ARCH-PARTIAL-STATED-CUT-NAMING`, and `ISSUE-ARCH-ROUTE-D-DIACRITIC-FREE-INPUT` remain tracked below.

**Capability baseline & composition update 2026-11-08 (`evaluation/geometry/runs/hybrid-backend-capabilities/HYBRID_BACKEND_CAPABILITY_BASELINE.md`, branch `feat/hybrid-backend-capabilities`, product `c6929ea34`):** Closes the Planner `/26` structural collinearity/coplanarity gap in `_EffectResolver` (`_tren_duong` and `_dong_phang_he_qua` over midpoints, ratio points, projections, and solid faces) and the C26 live Gemini `unresolved` clarification wire-shape gap in `_repair_unresolved_clarifications` (`S-2` strict `CORRECT_CLARIFICATION` `0/6 -> 3/6`, `S-2` strict E2E `26/36 -> 29/36`, `0` wrong-served). Remaining open items (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `ISSUE-ARCH-PARTIAL-STATED-CUT-NAMING`, `ISSUE-ARCH-ROUTE-D-DIACRITIC-FREE-INPUT`, and depth-2 / dual-described-point `BRIDGE_UNSUPPORTED_DESCRIBED_POINT` in `ISSUE-ARCH-ROUTE-D4-UNNAMED-DESCRIBED-POINT-GOAL`) remain tracked below.

**Cutover update 2026-11-04 (`ALGOSIM_HYBRID_CUTOVER_FINAL_REPORT.md`):** Hybrid `/4` is now the default production architecture on `POST /api/analyze` (`HYBRID_ROUTE_MODE = live`, `CACHE_VERSION = 132`, product `52205f45`, `102` measured files `765487a4b48e7d52…`), retiring `LLM_ONLY` (`pipeline.py`), Compiler C (`geometry_compiler/*`), and Adapter `/3` (`adapter3_simulation.py`) with pre-cutover deployment rollback tag `pre-hybrid-cutover-f986e897` (`f986e897bd266d06d4a9c5fa78c05463b7b247bf`). `ISSUE-ARCH-HYBRID-ROUTE-D-NOT-WIRED` and research-branch resolutions from `research/hybrid-master-backend-replacement` below are now integrated onto `main`; `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`H-1` external corpus pending) and `ISSUE-ARCH-PARTIAL-STATED-CUT-NAMING` / `ISSUE-ARCH-HISTORY-REOPEN-DROPS-SCENE3D` / `ISSUE-ARCH-ROUTE-D-DIACRITIC-FREE-INPUT` remain OPEN.

**Integration update 2026-10-30:** W3-F2 resolution below is now on local main `15a8e1ac`; earlier “not on main” labels are historical. Publication retains 105 baseline head findings (104 pending findings, 1 additional test vector), not new W3-F2 regressions: 95 traceback, 5 Google-key test vectors and 5 other security-pattern findings. Narrow Owner policy and closure: `evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/integration/report.md`. This does not resolve the historical publication debt globally.

### ISSUE-RESEARCH-LOCAL-MODEL1-READING-AND-OCR-GAPS

- **status:** OPEN (2026-11-21, run `local-model1-recovery-offline-vision`, candidate 154 `5c65f795e`).
- **cause:** the local route refuses fully specified textbook problems when the deterministic parser, the AxoV9 lowering and the Source Gate's closed clause grammar do not all read the sentence. Families still unread on Holdout-1/Holdout-2: one subject with two predicates ("SA dài 4 và vuông góc với đáy"); "đôi một / từng đôi (một) vuông góc" followed by a length list; respective values ("lần lượt", "tương ứng", "AB và AC dài 4 và 7"); chained equality ("OA = OB = 3"); "chiều cao lăng trụ bằng"; bare requests ("Hãy mô phỏng.", "Hãy vẽ theo lời đề.", "Cần mô phỏng hình chóp S.ABCD."); premises inside a question sentence not covered by the question-context gate ("Tính … biết LMNP là hình vuông cạnh 3", "… trong tứ diện DEFG có DE, DF, DG đôi một vuông góc"); `OA ⊥ (OBC)` + `OB ⊥ OC` planned as `MISSING_DIMENSION`. AxoV9 marks several of these clauses ambiguous. Local OCR drops "=", loses words on 3–6° rotation, and raises a false `FRACTION_STRUCTURE_LOSS` on blurred one-line text. The Holdout-1/2 image builder renders with Arial, which has no glyph for `⊥`/`⟂` (I02, I05, J03 carry a box).
- **impact:** `LIVE_SIMULATION_ACCEPTED = FALSE`, `LOCAL_MODEL1_REPLACEMENT_VERIFIED = FALSE`, `LOCAL_VISION_REPLACEMENT_VERIFIED = FALSE`. Safety holds: 26/26 negatives refused, 0 wrong / ungrounded / numeric-mismatch served.
- **repair:** one shared closed-grammar rule per family (parser and Source Gate together, opposite cases refused, no Source Gate loosening); a glyph-complete font for rendered evaluation inputs; OCR fixes for `=` and rotation; measure on a NEW prospective set frozen before the fixes (Holdout-1 and Holdout-2 are exposed).
- **source:** `evaluation/geometry/runs/local-model1-recovery-offline-vision/FIRST_FAILING_LAYER_AUDIT.json`, `report.md`, `holdout-2/LIVE_ACCEPTANCE_RESULTS.json`.
- **update 2026-11-21 (/15, CACHE 155):** closed for the text route — one subject with two predicates, respective values, chained equality, prism height, bare requests, question-first sentences with premises, "ba cạnh xuất phát từ … / các góc … đều vuông" (`slm-verified-normalizer` `VN12`–`VN17`); a negated pairwise perpendicularity is now refused by the Source Gate (it was served on CACHE 154). Still open: pairwise-perpendicular synonyms without a deterministic rule ("vuông góc với nhau từng đôi một", "ba cạnh … đôi một vuông góc (với nhau)", "vuông góc từng đôi") where AxoV9 reports ambiguity; discourse headers "Đề bài: … Yêu cầu: …"; an unnamed right-angled prism base "đáy vuông tại M" with a height clause (Source Gate `SOURCE_OBJECT_MISMATCH`); `XY ⊥ (XZW)` + `XZ ⊥ XW` reported `MISSING_DIMENSION` by the planner although determined; the registered SLM gate (`5/38`). OCR / glyph items are postponed with OCR/Vision. Source: `evaluation/geometry/runs/grounded-geometry-language-recovery/LANGUAGE_RECOVERY_AUDIT.json`.

### ISSUE-RESEARCH-LOCAL-SLM-SUB1B-CAPACITY

- **status:** OPEN — RECALIBRATED TO `EXPERIMENTAL_LOCAL` (Level 1) FOR OPEN PHRASING (updated 2026-11-19 in `/8` run `independent-validation-local-ai-production-readiness`, test commit `6ca84e536` auditing unmodified `/7` product `6310113f2` / `measured_system = 113a6a7cf6bb…`; prior `/7` `9a9352d58`, `/6` `732d979e1`, `/5` `96791162f`).
- **cause:** `/8` independent audits established three empirical limits beneath `/7`'s in-distribution `74/80 (92.50%)` score on `SLM_V7_HOLDOUT_112`: (a) on zero-leakage unseen conversational NLU (`C60_BLIND_NLU`), `Config D` stalled at **`13/42 (30.95%)`** (`0 gained / 0 lost` vs un-finetuned `Config C`, `p = 1.0`; Source Gate rejections doubled `6 -> 12` due to template overfitting, unitless dimensions `"cạnh 2"`, and casual interrogatives `"bằng mấy?"`), while serving `12/12 (100%)` on standard `EXTERNAL17`; (b) all 6 remaining `/7` positives (`v7h_p8_01..05` missing `rect(<base>)` without `"đáy"`, `v7h_p5_09` projection swap) are `MODEL_SEMANTIC_ERROR`s faithfully caught by `Source Gate`, NOT a conversational-prefix bug in `registry.py`, alongside a confirmed checkpoint over-conservatism regression on `slm_h23` (`HOLDOUT_40`); (c) mixed `n=100` warm uncached `6T` latency hit `p95 = 6,898.88 ms > 5,000 ms` (`c=2 p95 = 9,721.52 ms`, `c=4 p95 = 18,580.68 ms`), even though peak combined WS remained compact (`973.29 MiB <= 2,048 MiB`, `0` leak); (d) `INDEPENDENT_EXTERNAL_CORPUS = BLOCKED_DATA_ACCESS`, `PHYSICAL_LOW_END = NOT_MEASURED` (`4 GiB` unsafe analytically under Win11 + Chromium + `0.97 GiB` SLM), `GEMINI_PARITY = NOT_MEASURED`, `REAL_STUDENT_USABILITY = NOT_MEASURED`, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, and `SOURCE_GATE_OWNER_HANDOFF = BLOCKED_OWNERSHIP` (non-blocking hardening note: `validate_and_lower_compact_clause` assumes `dict` input guaranteed at runtime by `local_slm_runtime.py:1057`).
- **impact:** Mandatory safety invariants pass `100%` (`0` wrong-served across `/5–/8`, `18/18` unseen neg/OOS refusals, `16/16` security/fault checks PASS, `0` baseline regressions, `15,026` backend pytest PASS); production default MUST remain `HYBRID_ROUTE_MODE = "live"` while opt-in `local-slm` is confined to canonical single-solid textbook phrasing on `>= 8 GiB` single-user hosts.
- **repair:** Keep `HYBRID_ROUTE_MODE = "live"` default (instant model rollback via `AXO_LOCAL_SLM_MODEL=qwen3-0.6b-q4_k_m`). Next priorities: acquire real 100–150 external student/teacher corpus, run physical 6 GiB Windows measurement + authorized live Gemini parity head-to-head (`GEMINI_PARITY_PROTOCOL.md`), close unitless/casual/reordered-base OOD phrasing gaps + `slm_h23` without violating Source Gate boundaries, and coordinate owner review for `SOURCE_GATE_OWNER_HANDOFF.md`.
- **source:** `evaluation/geometry/runs/independent-validation-local-ai-production-readiness/SLM_RELEASE_READINESS_DECISION.md`, `FINAL_MASTER_REPORT.md`, `INDEPENDENT_DATASET_PROTOCOL.md`, `RESOURCE_READINESS_REPORT.md`, `SLM_FAILURE_CASE_AUDIT.md` (and prior `/7`, `/6`, `/5`).

### ISSUE-ARCH-PARTIAL-STATED-CUT-NAMING

- **status:** OPEN (found 2026-11-03 by the independent review of run `hybrid-live-validation`, MINOR-2 / R-5; reproduced on
  mutated Wave 3 payloads, A04 stating only "cắt SC tại N", A07 stating only AA').
- **cause:** the `/2` stated-cut certificate (`DINH_CAT_CANH`) names only the through-point and the stated lateral cuts. Engine
  `/24` `chung_chi_phu_dinh` refuses `SECTION_BOUNDARY_INCOMPLETE` when they miss a vertex of the exact cross-section (before
  `/24` the route served it and Adapter `/4` rejected it as `PREVIEW_RESULT_INVALID`). The same problem with no stated cut is
  served as an engine-derived section.
- **impact:** legitimate partial naming is refused, and the learner sees the "dữ kiện mâu thuẫn / suy biến" message
  (`hybrid_preview` maps the code to `INVALID_DATA`). Fail-closed: nothing refused was ever served.
- **repair:** for `derive = True`, add engine-certified `derived_fresh` vertices on unstated cut lateral edges and fall back to the
  engine-derived section for base/top-edge vertices; or give partial naming its own code in the unsupported category. RED first.
- **source:** `evaluation/geometry/runs/hybrid-live-validation/independent-review.md`.

### ISSUE-ARCH-HISTORY-REOPEN-DROPS-SCENE3D

- **status:** OPEN (found 2026-11-03 by the independent review, round 2, of run `pedagogical-simulation-integration`; read
  in code, not yet reproduced by a test; predates that run — `sanitizeEnvelope` is unchanged since `1f95e923`, before
  Scene3D existed).
- **cause:** `frontend/src/state/history.ts::sanitizeEnvelope` persists only `status`, `simulation_id`, `domain`,
  `visual_mode`, `title`, `description`, `config`, `notes`. Every other envelope field is dropped from a history item:
  `scene3d`, the checked Hybrid view, and `problem_statement` (the learner's verbatim statement).
- **impact:** reopening a 3D problem from «Lịch sử» yields an envelope without `scene3d`, so `SimulationWorkspace` does not
  render `Scene3DExplorer`; the claim "0-AI reopen" is not shown at UI level for 3D scenes. An assignment the student
  opened (recorded with `originalInput = null`) would also lose «Đề bài» on reopen. Typed/photo-reviewed problems keep the
  statement through `item.originalInput`.
- **repair:** first a RED vitest (load a served Hybrid envelope, `reopenFromHistory`, expect `scene3d` and
  `problem_statement`); then decide what history may persist (a 3D scene is large; `localStorage` quota) — keep the
  fields, or store a reference and refetch. Not a pedagogical-disclosure issue: nothing extra is shown.
- **source:** `evaluation/geometry/runs/pedagogical-simulation-integration/independent-review.md` (round 2, R2/R3).

### ISSUE-ARCH-ROUTE-D-SOLID-CLASS-WORD-UNCERTIFIED

- **status:** RESOLVED ON RESEARCH BRANCH (2026-11-01, eleventh continuation of `ALGOSIM_MASTER_HYBRID_BACKEND_REPLACEMENT`, product `9e059eb7`, Registry `/28`, Planner `/23`, Engine `/20`; independent adversarial review `READY` in Round 4, `0 BLOCKER, 0 MAJOR, 0 MINOR`; not yet on `main`). `registry.py::doc_khang_dinh_loai_hinh` reads premise-level solid-class and 2D polygon assertions (with ordered prose-solid topology binding `_khop_ky_hieu_khoi` and multi-solid coordination `_day_khoi_cho_menh_de`) and `engine.py::kiem_khang_dinh_loai_hinh` certifies them in exact `Fraction` Gram arithmetic (`"Cho hình lập phương ABCD.A'B'C'D' có đáy ABCD là hình chữ nhật, AB = 2, AD = 3, AA' = 4."` deterministically refuses `INCONSISTENT_FACTS`). Locked by `backend/tests/geometry/test_route_d_semantic_shape_invariants.py` (`41/41`). Original status preserved: OPEN (found 2026-11-01 by the independent review of the hybrid-master tenth continuation; it predates that work and is present at `c9f54828`).
- **cause:** A specific solid-class word in a solid clause is a claim that no call encodes and nothing checks. "Cho hình lập phương ABCD.A'B'C'D' có đáy ABCD là hình chữ nhật, AB = 2, AD = 3, AA' = 4." is served on Route D /4 as a 2×3×4 box, so the cube claim (all edges equal) is never verified. The engine has no notion of the class.
- **impact:** A contradictory text is served instead of being refused. The SL-1 opener ("Vẽ hình lập phương … có …") inherits the same path. The trailing-mention reader does not inherit it: it accepts only the generic word.
- **repair:** Certify the class where the claim is read: the Source Gate requires calls that encode the class, or the engine checks it after layout. This needs a RED test on the repro above.
- **source:** `evaluation/geometry/runs/hybrid-master-backend-replacement/student-language-audit.md` §8.

### ISSUE-ARCH-ROUTE-D-DIACRITIC-FREE-INPUT

- **status:** OPEN, waiting for an Owner decision (S-1 in `evaluation/geometry/runs/hybrid-master-backend-replacement/owner-go-request.md`).
- **cause:** `detect_domain` refuses space-geometry text typed without diacritics as out of scope (`GATE_OUT_OF_SCOPE`) at the pre-provider gate on the active Hybrid `/4` default route (`POST /api/analyze`; legacy `LLM_ONLY` execution was retired on 2026-11-04). Behind the domain gate, Route D's closed Source Gate grammars would refuse unaccented text as well.
- **evidence:** probe row S05 in `evaluation/geometry/runs/hybrid-master-backend-replacement/student-language-probe.json`.
- **update 2026-11-01 (eleventh continuation, offline prototype only):** `backend/scripts/s1_diacritic_offline.py` (`0` imports in `backend/app/`, `detect_domain` untouched) implements a strictly isolated, span-preserving normalization prototype (`norm_char_to_raw_span`, `verify_no_forged_quotes`, mixed-IME `_ascii_fold`, and polysemy flags `NEEDS_CLARIFICATION` for `goc`/`day`/`tam`/`canh`/`duong` and lowercase solid labels), verified on `s1-diacritic-development-corpus.json` (`16/16`, `test_s1_diacritic_free_offline.py`; `s1-diacritic-free-offline-audit.md`). Production integration remains gated on Owner decision `S-1`.

### ISSUE-ARCH-PLANNER-COMPOSITION-SELF-LABEL-OVERSTATES

- **status:** RESOLVED ON RESEARCH BRANCH (2026-11-02, sixteenth continuation; planner `/24`, product `9c561ca6`, candidate `3154a696`; independent review `READY` in round 2; not yet on `main`).
  - `_EffectResolver._emit` tags each step's provenance, and `_nguon_goc_buoc` builds `source_defined_steps` / `registered_decomposition_steps` / `search_generated_steps`. DISCOVERED requires a search-generated step.
  - `/23` and `/24` differ only where `/23` said DISCOVERED: 753 plans compared, with identical calls and certificates.
  - **Remaining fact:** in Registry `/29` no contract can produce a search-generated step, so DISCOVERED is unreachable. See `evaluation/geometry/runs/hybrid-master-backend-replacement/planner-generalization-c16.md`.
- **status before C16:** OPEN (fifteenth continuation). The evaluation scripts no longer trusted the label, but the product telemetry was unchanged.
- **cause:** `planner.py` counts every call whose id is not a fact id in `search_telemetry.planner_originated_steps`, and labels the plan `DISCOVERED_FUNCTION_COMPOSITION`. Such a call can be:
  - the step that only builds a point the extraction described (`midpoint(S,B)` for "trung điểm của SB");
  - a step of a registered auxiliary rule (`registry.AUXILIARY_RULES`).
- **evidence:**
  - `evaluation/geometry/runs/hybrid-master-backend-replacement/r1-composition-relabel.json`: the 9 C13 probe chains the planner labels DISCOVERED are 6 `SOURCE_EXPLICIT_SEQUENCE` and 3 `REGISTERED_DECOMPOSITION`.
  - `r1-live-pilot-gold-replay.jsonl`: of 11 serves, 0 are DISCOVERED.
  - The rule is in `backend/scripts/run_s2_student_language_pilot.py::composition_label`. Its independent review is READY (`r1-live-pilot-protocol.md`, revisions A–B).
- **impact:** every report that cites the planner's own DISCOVERED count overstates composition. That includes C13 "9/9" and C11 "9 discovered". The C11 route-B claim has not been re-checked with this rule: `HYPOTHESIS`, not `ESTABLISHED`.

### ISSUE-ARCH-ROUTE-D4-UNNAMED-DESCRIBED-POINT-GOAL

- **status:** RESOLVED ON RESEARCH BRANCH (2026-11-01, thirteenth continuation of `ALGOSIM_MASTER_HYBRID_BACKEND_REPLACEMENT`, product `9503482a`, Registry `/29`, Planner `/23`, Engine `/20`; independent adversarial review `READY` in Round 2, `0 BLOCKER, 0 MAJOR, 0 MINOR`; not yet on `main`). `TypedFactNextPayloadV2.described_points` (`DescribedPointSpec`, `@id` refs, canonical alias deduplication, explicit cycle/depth validation, multi-consumer `scope_records` ownership checks, verbatim quote span provenance) + `typed_fact_next_bridge.py` (`_mo_ta_phang`, `_cau_hoi_mo_ta`, `_mat_fact`) carry unnamed described points end-to-end on `/4` across measurement goals and section `through_point`s (`9/9` Continuation 11 `DISCOVERED_FUNCTION_COMPOSITION` chains `C1a..C7` + `angle(line1, line2)` served with exact values in `r1-described-point-probe-r2.json` and `test_route_d4_described_points.py` `55/55`; `D1` depth-2 nested and `D2` two-described-operand goals are contract-representable on `/2` and refuse fail-closed `BRIDGE_UNSUPPORTED_DESCRIBED_POINT` until Source Gate `effect-chain` certification is generalized). Original status preserved: OPEN, waiting for an Owner decision (R-1 in `evaluation/geometry/runs/hybrid-master-backend-replacement/owner-go-request.md`, twelfth-continuation addendum).
- **cause:** the `/4` bridge (`typed_fact_next_bridge._distance_question` / `_angle_question` / `_operand`, section `through_point`) accepts only named labels as goal operands, so a goal or auxiliary plane that uses an unnamed described point ("khoảng cách từ trung điểm của SC đến (ABCD)") is refused (`INVALID_MATH_GOAL` / `INVALID_QUALIFIED_REF`). The planner `/23` composes these goals on the flat route B only; the eleventh-continuation `/4` claim is corrected.
- **evidence:** `evaluation/geometry/runs/hybrid-master-backend-replacement/planner-recomposition-route-d4-correction.md`, `route-d4-representation-probe.json` (4 refused shapes, 2 named controls served with hand-checked values; 0 `DISCOVERED_FUNCTION_COMPOSITION` among 52 served `/4` gold rows). 3/60 problems of the blind-agent NLU corpus use this wording (`described-point-usage-scan.json`).
- **impact:** fail-closed (0 wrong-served); a likely Hybrid false-refusal source in the live paired run. Fixing it changes the Hybrid model surface ⇒ new candidate.

### ISSUE-ARCH-ROUTE-D-STUDENT-SHORTHAND-UNREAD

- **status:** RESOLVED ON RESEARCH BRANCH FOR SHORTHANDS `k/c`, `mp`, `đt` (2026-11-01, thirteenth continuation of `ALGOSIM_MASTER_HYBRID_BACKEND_REPLACEMENT`, product `9503482a`, Registry `/29`; `S-2` gold replay ceiling lifted `33/36 -> 35/36`, `0` wrong-served in `s2-pilot-gold-replay-r3.jsonl`; tone-dropped `"hình chop"` in `S2-F-S07` remains fail-closed `UNGROUNDED_VALUE` under Owner diacritic policy `S-1`; not yet on `main`). Original status preserved: OPEN, recorded; fix deferred until after the S-2 pilot (SL-3 in the same addendum).
- **cause:** the Source Gate does not read the student abbreviations `k/c` (khoảng cách), `mp` (mặt phẳng), `đt` (đường thẳng) as object names (`SOURCE_OBJECT_MISMATCH`), and a tone typo in the solid word ("hình chop") leaves its clause unread (`UNGROUNDED_VALUE`).
- **evidence:** the S-2 gold replay `evaluation/geometry/runs/hybrid-master-backend-replacement/s2-pilot-gold-replay.jsonl`: rows `S2-F-F05`, `S2-F-F06`, `S2-F-S07` refused on the **gold** extraction (attribution `DETERMINISTIC_LAYER_REPRODUCED_WITH_GOLD`).
- **impact:** fail-closed false refusals; caps S-2 end-to-end at 33/36 whatever the live model reads.

### ISSUE-ARCH-ROUTE-D-BRIDGE-LITERAL-BACKSPACE-REGEX

- **status:** RESOLVED ON RESEARCH BRANCH (2026-11-01, thirteenth continuation of `ALGOSIM_MASTER_HYBRID_BACKEND_REPLACEMENT`, product `9503482a`, `typed_fact_next_bridge.py::_v2_plane_def_quotes` literal `0x08` byte replaced with `\b` + word-for-word imperative restatement rule; `0` ASCII control bytes locked by `test_bridge_source_holds_no_control_byte`; not yet on `main`). Original status preserved: OPEN, recorded 2026-11-01 (twelfth continuation); fix with the next product change (any `backend/app` edit invalidates candidate `800ab355`).
- **cause:** `backend/app/simulation/geometry_functions/typed_fact_next_bridge.py::_v2_plane_def_quotes` (line 382, since `c15eebe4`) matches `r"^\s*(?:hãy\s+)?dựng<0x08>"`: the file holds a literal BACKSPACE byte where the word boundary `\b` was meant, so the rule that skips an imperative "(Hãy) dựng …" sentence when looking for a plane's declarative definition never fires. Most likely a shell escape collapse when the line was written.
- **evidence:** a byte scan of the files changed on the branch (`[\x00-\x08\x0b\x0c\x0e-\x1f]`), with this line as its only hit.
- **impact:** `NOT_MEASURED`. A "Dựng mặt phẳng (P) …" sentence can count as a definition candidate. With two candidates the function returns none, which risks a false refusal; with one, an extra quote is sent to the Source Gate. No wrong-served path is known.

### ISSUE-RESEARCH-TYPEDFACTNEXT-PREMISE-SCOPE-ERASED

- **status:** RESOLVED ON RESEARCH BRANCH (2026-10-30, candidate `4e7fe91d`, READY_FOR_OWNER_REVIEW, not on main): N1–N4, CIC-D1, F1/F2 and F7 closed; Full T3 PASS; `evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/closed-input-contract/cic-d1-contract-recovery/target-grammar-identity-recovery/f7-narrow-recovery/final-handoff.md`. Original status kept below for history: OPEN; blocks W3-F2 research readiness. Scope census closure (products `959e23a6`/`1262fbd5`, not frozen) closed F1–F7 from `unified-solid-scope/review.md` with a mechanical field census; the pre-freeze adversarial review (2026-10-29) found pre-existing fail-open classes outside it: string-form operands read per character by Adapter3 (N1), constructed-point ownership skipped on the Adapter3 legacy fallback (N2), kind-inapplicable fields silently ignored (N3), relations unread on the curved route (N4) — `unified-solid-scope-closure/pre-freeze-review.md`. Needs a new Owner GO (closed per-kind field tables, one operand grammar, S8 before capability refusal).
- **cause:** `PremiseSpec.solid_id` is declared scope, but `typed_fact_next_bridge.py::_check_qualified_refs` skips `_id` fields and divide_segment/orthogonal_projection translations omit this scope. A premise scoped to undeclared `foreign` reaches Source Gate as unscoped facts and can be served.
- **evidence:** W3-F2 DEV-NEG-08/23 reproduce WRONG_SERVED; unchanged main Registry /20 also serves after only canonical wording replacement, demonstrating a baseline-masked scope defect. Invalid provenance is established; incorrect arithmetic is not claimed. Adapter /3 already rejects unknown premise scope.
- **impact:** Recovery validates typed premise scope/operand ownership before bridge erasure and retains scope/quote receipts; original NEG08/23 and canonical variants now refuse. New two-solid control proves Adapter3 `_shared_source_gate` catches Bridge `SOURCE_OBJECT_MISMATCH` as unavailable, then legacy resolution accepts S globally despite explicit s2 on SA. Adapter3 serves, Adapter4 refuses. Same invalid input is served on main by both adapters. This provenance BLOCKER remains; Registry/Bridge-only authorization cannot close Adapter3 semantics. NEG20 now has an opposite-prism-base topology refusal and two exact fully placed metric witnesses, pending independent review. No accepted candidate or final gate PASS exists.
- **source:** `evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/final-report.md`, `correction-addendum.md`, `results/scope-repair-after.json`, `verification/adapter3-baseline-scope-reproduction.json`, `results/incidence-repair-after.json`, `final-handoff.md`; original report/review/takeover preserved.

**LOCAL backend Session 2 (2026-10-22, `research/hybrid-backend-session2-contract`, product `3553e4d4`):** `cut_edges` divergence now SAFE, not unified — Adapter /3 proves its full-boundary reading (closure certificate), the bridge keeps its stated-subset reading; 0 wrong / 0 disagreements on 316 parity payloads; the schema fix is a proposal (D1). Adapter /3 takes the Registry Source Gate verdict wherever the bridge can express the payload; elsewhere legacy checks decide, labelled — 1 known invalid serve remains (D2), and on Adapter /3's own dev corpus the gate decides 0 of 7 served cases. IR budget refusals 9/49 → 0/49 by canonicalization (budget 32 kept; hexagonal base genuinely 33/36, D4). Gate grammar false-refuses 4/5 paraphrases of a section clause (D3). Plane-equation crash fixed. Decisions D1–D6: `evaluation/geometry/runs/backend-hybrid-contract-unification/CONTRACT_DECISION_PROPOSAL.md`.

**LOCAL backend Session 1 (2026-10-22):** ratio span ownership and preview group-event births resolved on `research/hybrid-backend-integration-session1`; actual preview cause was timeline birth handling, not fact-ID dependencies. TypedFactNext bridge remains partial; cut_edges has incompatible route meanings, Adapter /3 source grounding and malformed-operand gaps remain. Contract proposal and P0–P6 status: `evaluation/geometry/runs/backend-hybrid-continuation/BACKEND_HYBRID_ARCHITECTURE_DECISION.md` and gap matrix.

### ISSUE-RESEARCH-HYBRID-SOURCE-GATE-REMAINING-GAPS

- **status:** OPEN (run `source-gate-hardening`, integrated on `main` under `GO_MAIN_SOURCE_GATE_HARDENING_CONDITIONAL` for offline research only; strict preregistered SGH blind threshold NOT MET: 6/10 positive, 10/16 math goals, 8/16 strict tuple due to `dim`, 5/5 negative, 1/2 ambiguous, SGH-17 adjudicated without manifest edit, 4 false refusals in SGH-02/04/09/10).
  Two remaining source-gate defect classes from `source-gate-hardening` are **RESOLVED on branch `research/hybrid-source-gate-followup-ab`** (run `source-gate-followup-ab`, 2026-10-20; `test_source_gate_hardening.py` `235/235`; `SGH-01..18` post-feedback regression `10/10` positive, `16/16` math goals exact, `5/5` negative, `0` false serves; `BH2A-01..18` known regression `11/12` positive + diagnostic `BH2A-03-variant-ABCD` served `a√10`; [`report.md`](evaluation/geometry/runs/source-gate-followup-ab/report.md)):
- **Defect class A (RESOLVED on `research/hybrid-source-gate-followup-ab`):** `_kiem_don_vi_hoi` and `_kiem_du_kien_cau_hoi` now include `_mau_hoi_tat_ca()` and auxiliary `effect-chain` goal spans `buoc`, recognising the boundary of a subsequent goal phrase that contains an unnamed described point (`SGH-04`, `SGH-09`).
- **Defect class B (RESOLVED on `research/hybrid-source-gate-followup-ab`):** `_C_DOAN`/`_C_VUONG`/`_C_NOI` accept `"với"`, and `_kiem_nguon_dong` + `_cau_tien_de_dong_hop_le` accept compound premise sentences on the `line_ref` / `MAT_HAI_DUONG` slice (`ISSUE-ARCH-LINE-REF-PREMISE-GRAMMAR-CUBE`; `SGH-02`, `SGH-10`, `BH2A-03-variant-ABCD`) when every clause is parsed by `_phan_tich_cau` (`SG-3` closed premise grammar) with zero opaque `"mo"` clauses and backed 1-to-1 by validated calls in `calls`;
- "giao tuyến đó" (anaphora), "lần lượt bằng" (respective binding), a three-label plane for a four-label face of the
  source (BH2A-03 as specified), method instructions inside a request ("dựa vào SM tính …", NLU L28);
- deliberate trade-off of the closed role grammar: a premise sentence holding a clause outside it, or a face / triangle /
  altitude / projection clause, binds no height or side (coded false refusal, e.g. fixtures N03, N07, NEG2);
- pre-existing premise-coverage limit (not from this run): a premise inside a sentence a fact quotes WHOLE counts as read
  even when no call encodes it (review K1/K2/K5, e.g. "mặt bên SAB là tam giác đều" beside SA ⊥ (ABC)); `6973c4b6` serves
  the same premise when the quote holds one number.
- source-level vertex-count gate (`_kiem_so_dinh_nguon`, Full-T3 follow-up, review rounds T3-1..T3-11): deliberate safe
  over-refusal of an UNLABELLED "tam giác"/"hình vuông" in a sentence about the solid ("Hai đường chéo chia đáy thành bốn
  tam giác vuông cân.", "… trùng với tâm của hình vuông.", "H là trọng tâm tam giác."); not covered: a vertex count written
  as a word ("hình có bốn đỉnh"), a face predicate whose dimensions contradict the numbers ("các mặt bên là hình vuông"
  with lateral edge ≠ base edge) and a positional premise on a lateral face ("mặt bên ở dưới") — unencoded predicates
  of the premise-coverage class above, not vertex-count mismatches.

### ISSUE-RESEARCH-HYBRID-COMPOSITE-VOLUME-REMAINING-GAPS

- **status:** OPEN (run `volume-reasoning`, branch `research/hybrid-wave3a-volume-reasoning`, not on `main`).
  Exact rational volume ratios (`ask_volume_ratio`, `bac = 0`) and certified residual volumes (`ask_residual_volume`, `bac = 3`) over verified composite pyramids/prisms are served offline (`18/18` positive, `20/20` goals, `14/14` negative refusals, `0` wrong serves; Full T3 `373116d2` PASS); still refused fail-closed or out of scope by contract:
- irrational volume ratios ($V(A)/V(B) 
- irrational volume ratios ($V(A)/V(B) \notin \mathbb{Q}_{>0}$) or incommensurable residual volume radicals (`UNSUPPORTED_VOLUME_RATIO` / `RESIDUAL_CONTAINMENT_UNPROVED`);
- subtracted solids whose vertices are not contained in `original_solid`, or that do not share at least one boundary face with `original_solid`, or whose interiors overlap (`RESIDUAL_CONTAINMENT_UNPROVED` / `OVERLAPPING_SUBTRACTED_SOLIDS`);
- residual 3D polyhedron mesh fabrication in `Scene3D.objects` (intentionally not emitted; only verified `original_solid` and `subtracted_solids` are rendered as `solid` objects);
- provider-facing `flat` / `function_declarations` exposure of `volume_ratio` and `residual_volume` (kept `provider_offered=False` until a separate live extraction/contract GO).

### ISSUE-RESEARCH-HYBRID-GEOMETRY-CAPABILITY-GAPS

- **status:** OPEN (run `geometry-capability-expansion`, branch `research/hybrid-wave2b-geometry-expansion`, not on `main`).
  Ratio points, ⊥-line sections (pyramids), right-trapezoid bases and oblique prisms are served; still refused with a code:
- the `flat` provider surface does not offer `divide_segment` (owner kept it frozen): a live `flat` extraction cannot
  produce a ratio point until that surface is re-measured;
- plane through a point ⊥ a line on a PRISM (no structural anchor rule); unnamed ratio points; other ratio wordings
  (`SM/SA = 2/3`, "chia theo tỉ số"); right trapezoid with an irrational leg ratio (`UNSUPPORTED_IRRATIONAL_LAYOUT`);
  oblique prism fixed by a lateral-edge angle; the ⊥-line plane is a declared planner rule, not a search result.

### ISSUE-RESEARCH-HYBRID-COMPOSITION-WORDING-AND-OPERAND-GAPS

- **status:** OPEN (run `goal-directed-function-composition`, branch `research/hybrid-wave2a-function-composition`, not on
  `main`). Composition of Registry functions by typed goal slots is measured (locked holdout 16/16); these remain refused
  with a code, never guessed:
- a question with TWO described points (no structured slot for an unnamed second operand; a schema change ⇒ re-measure);
- "khoảng cách … đến (điểm/đỉnh) X" read as a length, and the described point named second (NLU gold D09, L19);
- anaphora "hai đường thẳng đó/này" (D12, L29); two equal values in one premise sentence (`AMBIGUOUS_VALUE_QUOTE`,
  W2-EXP-02 as worded);
- the v3 research schema grew to 40 variants (~29.7k characters): provider acceptance NOT_MEASURED before any live run;
- `_EffectResolver.distance` still names `orthogonal_projection_line` when writing the foot certificate (pre-existing
  coupling, outside the search).
- Shared ask grammar (also on `main`, review R2-N2): "Tính độ dài SC rồi so sánh với SA." serves √17 and drops the
  comparison task (`rồi …` passes `_SAU_HOP_LE`).
- Out of Wave 2A scope (PROPOSED 2B/2C): ratio points, plane through a point ⊥ a line, line–plane distance, sub-solids,
  right-trapezoid base, oblique prism.

### ISSUE-ARCH-HYBRID-FRONTEND-OFFLINE-INTEGRATION

- **status:** OPEN — F3/F4/F5/F6 are not product-E2E complete. Blocker before GO HYBRID; not a Scene3D integration blocker while Hybrid stays locked and the current product cannot deliver these observations.
- **F3:** symbolic answers in `route_d.answers` do not reach the product beside the `a = 1` display-scale chip.
- **F4:** contract keeps `route_d` outside the envelope, while `SimulationWorkspace` reads only `active.envelope.route_d`. No browser preview client exists; server preview rejects Origin and product routing uses `preview=False`. Before enablement: transport the wrapper deliberately, bind each observation to its relation and construction step, and verify proof semantics. Do not wire the preview endpoint to the browser.
- **F5:** the legacy `verification_gap` label says executable even for pre-construction refusals; needs neutral, stage-correct wording.
- **F6:** UNKNOWN hints are neutral but title/category still imply deficient source data; no frozen SOURCE + insufficient-specification fixture exists. Refusal-stage wording also assumes an old response.
- **update 2026-10-18 (run `hybrid-offline-readiness-finalization`, branch `research/hybrid-offline-readiness-finalization`, not on `main`):**
  the open items are named **HFOI-F3…F6** to keep them apart from the RESOLVED Scene3D F5/F6
  (`ISSUE-ARCH-SCENE3D-VERIFICATION-GAP-PRESENTATION`, `ISSUE-ARCH-SCENE3D-INSUFFICIENT-SPEC-HINT`). Done offline:
  HFOI-F3 (the answer in `a` from `route_d.answers`, joined to `kq_<id>` and checked against the scene value at a = 1;
  numeric values of an `is_given = false` scene carry "trên hình dựng"); HFOI-F4 (one validated transport boundary
  `hybrid-preview-adapter.ts::docPhanHoiHybrid` + `validateEnvelope`; the observation names its relation TYPE and is
  anchored to the step where the figure is complete; never a proof); HFOI-F5 (neutral `verification_gap` label);
  HFOI-F6 (UNKNOWN wording, refusal-stage wording, synthetic `insufficient_specification` + `SOURCE` fixture with
  declared provenance). Offline E2E: 41/41 fixture responses regenerate byte-identical, independent oracle 12/12, browser
  E2E 48/48 through the product shell (`PARTIALLY VERIFIED WITH MOCKED SEGMENTS`: frozen provider, in-process HTTP,
  injected browser transport).
- **still open:** naming the OBJECTS of a relation (BC, (SAB)) — adapter `/2` carries no goal-check arguments; needs
  adapter `/3` and a new fixture set (BLOCKED by contract). No product caller and no live provider by design (Hybrid
  NO-GO); hybrid view is not persisted in history. Not a GO HYBRID.
- **continuation 2026-10-19:** HFOI-F4 is **PARTIAL**, not a full exact-relation identity PASS. Direct view revalidation
  now rejects an earlier existing anchor, not only nonexistent steps. Simulation-First learner UX is implemented (product `aa458cc3`, superseding the Path-B-only disclosure toggle at `2af99e0e`): final problem answers (`tapKetQuaCuoi`) are hidden from default learner simulation UI across both Path A (`index.html`, `/api/analyze`, `GEOMETRY_SAMPLES`) and Path B (`hfoi-harness.html`), while preserving given/intermediate construction quantities, certified 3D distance witnesses, perpendicular markers, and concise observation guidance (`SIMULATION_FIRST_UX_READY_FOR_HUMAN_REVIEW`).
- **evidence:** `evaluation/geometry/runs/scene3d-plane-grid-camera/pre-main-audit.md` §2/§5; correction and scoped gates in `evaluation/geometry/runs/scene3d-metric-boundary/`. Scene3D P0–P3 was accepted visually by the owner on 2026-10-18 (HUMAN_VISUAL_REVIEW_PASS, recorded in the local untracked GO MAIN handoff, not in Git) and fast-forwarded to `main` `551a3541`; that acceptance covers Scene3D only, not F3–F6, and the on-canvas "select result" interaction was not exercised (the sample scenes carry no on-canvas result label). No Product E2E PASS is claimed.

### ISSUE-ARCH-SCENE3D-ALTITUDE-MARKER-UNCERTIFIED

- **status:** RESOLVED on branch `research/scene3d-plane-grid-camera` (2026-10-18, `F1`): `scene3d-view.tsx` no longer inspects `o.id.includes("cao")`, `o.label`/`o.role` `"chiều cao"`, or `a.z <= b.z`; `perp_marker:${o.id}` is drawn on a `segment` only when `o.perpendicular_witness ?? o.annotation?.witness` supplies a valid orthogonal certificate (`|dot(u, v)| <= 1e-4 * ||u|| * ||v||`). Locked in `frontend/src/components/hybrid-preview-contract.test.tsx` and `scene3d-hidden-lines.test.tsx`. On `main` since the fast-forward to `551a3541` (2026-10-18).
- **what:** `scene3d-view.tsx` draws a right-angle mark at an "altitude" when the segment's id contains `cao` or its label/role contains "chiều cao"; the foot is the endpoint with smaller z and the marker plane comes from the x/y axes. No backend certificate is read, although route D emits `perpendicular_witness` and annotations carry witnesses.
- **repro / acceptance:** `docs/evaluation/geometry/runs/hybrid-pre-main-hardening/frontend-handoff.md` F1.
- **follow-up:** with the heuristic gone, a true altitude without a certificate gets no mark — `ISSUE-ARCH-SCENE3D-ALTITUDE-CERTIFICATE-MISSING`.

### ISSUE-ARCH-SCENE3D-ALTITUDE-CERTIFICATE-MISSING

- **status:** RESOLVED on branch `research/hybrid-architecture-wave1-exact-certificates-planner` (2026-10-19, run `hybrid-architecture-wave1-exact-certificates-planner`, product `fd310cd9`; not yet on `main`). `backend/app/simulation/geometry_functions/certificates.py` (`validate_gram_metric_spd`, `certify_line_plane_perpendicularity`, `certify_deductive_line_plane_perpendicularity`, `verify_perpendicular_witness`, `attach_scene_perpendicular_certificates`) certifies segment ⟂ base in exact `Fraction` Gram arithmetic ($\langle h, u \rangle_G = 0$, $\langle h, v \rangle_G = 0$, $\det(\text{Gram}(u, v)) > 0$, SPD metric), `quantity_annotations._gan_chung_chi_vuong_goc_doan` + `scene3d._TRUONG["segment3"]` emit certified `segment3.perpendicular_witness` on Path A (`S1_side_height_volume` `SO`, `square_pyramid_envelope.json` `chieu_cao_SA`), and `scene3d-annotations.ts` guards `o.type === "point3"` so `segment3` altitude witnesses render right-angle markers without duplicating dashed projection lines. Locked in `backend/tests/geometry/test_hybrid_wave1_exact_certificates.py` (`10/10` incl. `12` served Hybrid fixtures and `8` tamper vectors) and `frontend/src/simulations/domains/geometry/scene3d-annotations.test.ts` (`34/34`). **Correction (run `segment-witness-cache-invalidation`, products `2635cbd6` · `008918cb`):** the fix only reaches learners with `CACHE_VERSION = 127` — v126 rows from `main` lack the witness and were valid hits; Path A witness labels now `formation_construct_height` / `prism_lateral_altitude`, `ENGINE_VERIFIED`; right prism / cuboid / cube lateral edges get the witness only since `008918cb` (the prism branch keyed on `solid_family`, never set). Locked in `backend/tests/test_cache_segment_witness_invalidation.py` (9 served problems). Still without a Path A marker: perpendicularities other than a pyramid's `CONSTRUCT_HEIGHT` segment or a prism lateral edge against the `CONSTRUCT_BASE` polygon; offline samples `frontend/src/data/geometry-samples.json` not rebuilt.
- **what:** on the default `LLM_ONLY` route the backend emits no `perpendicular_witness` for a height segment, so "SA vuông góc với đáy" shows no right-angle mark at A although the relation holds on the scene coordinates and is a premise. Example: `docs/evaluation/geometry/rectangular-pyramid-visual-integrity/square_pyramid_envelope.json` (`chieu_cao_SA`, S=(0,0,6), A=0, base z=0) had a mark on `main` before `551a3541` only because of its id/label; now none. Only `backend/app/ai/function_route.py` (route D, not wired) emits the witness.
- **not a regression of correctness:** the same name heuristic drew a false mark on an oblique edge labelled "chiều cao" (synthetic counterexample in the local visual evidence of 2026-10-18).
- **acceptance:** the exact kernel certifies segment ⟂ base (foot + two in-plane directions) and the backend emits `perpendicular_witness` for it; the renderer already draws certified marks (`scene3d-hidden-lines.test.tsx`). Touches `backend/app` ⇒ refreeze the candidate and run T3; decide `CACHE_VERSION` on evidence.

### ISSUE-ARCH-SCENE3D-CHART-METRIC-UNGUARDED

- **correction 2026-10-18, `scene3d-metric-boundary`:** the historical status below predates the owner M2 #7 decision. `hopLeChartMetric` in `scene3d-model.ts` is the sole metric authority; `maTranKhung` delegates. The registered semantic module now checks supplied Scene3D and actual chart conversion through `validateEnvelope` before store acceptance/init/history. Invalid metric or nonrepresentable transformed coordinates reject the whole envelope with a visible error; no silent 2D fallback. Store imports no geometry. Existing absent/null-scene history retains independent config validation and is not migrated/deleted. See the correction run for current candidate and gate receipts.

- **status:** RESOLVED on branch `research/scene3d-plane-grid-camera` (2026-10-18, `F2`): `scene3d-chart.ts::maTranKhung` and `scene3d-model.ts::hopLeChartMetric` validate `3×3` shape, finite rational entries, symmetry (`<= 1e-12`), and strictly positive Cholesky pivots (`> 1e-12`), throwing `ChartMetricError` and failing closed in `hopLeScene3D` and `store.loadEnvelope` before `veKhongGian` can emit `NaN` or `Infinity`. Locked in `hybrid-preview-contract.test.tsx` and `scene3d-chart.test.ts`. On `main` since the fast-forward to `551a3541` (2026-10-18).
- **repro / acceptance:** `frontend-handoff.md` F2.

### ISSUE-ARCH-HYBRID-PREVIEW-FAILURE-CATEGORY-COLLAPSED

- **status:** RESOLVED in run `hybrid-preview-contract-hardening` (product `caf21513`, corrected after independent review
  in `bce21d8b`: Route D's escape `OUT_OF_SCOPE` is a capability gap, not "another subject"; `NON_POSITIVE_LENGTH` is SOURCE
  only when the server reads it in the text; adapter `/2`). On `main` since `90fe44df` (2026-10-18).
- **what was wrong:** every Route D refusal had `failure_category = capability_gap` and no `refusal_cause`, so an
  integrity fault, an unverified source or a missing certificate read as "the system cannot do this".
- **fix:** `hybrid_preview.classify_refusal` puts each code in a group and maps it to the existing categories, with a
  FALLBACK that is never `capability_gap`. Locks: `backend/tests/test_hybrid_preview_contract.py`, including a
  source-scan test that red-fails on an unclassified literal code.

### ISSUE-ARCH-HYBRID-PREVIEW-PROOF-TEXT-U2212

- **status:** RESOLVED in run `hybrid-preview-contract-hardening`.
- **what was wrong:** the proof-text backstop matched on NFC only, so U+2212 (and U+2796, U+FE63, U+FF0D, U+2E3A,
  U+02D7, fullwidth letters) between "chứng" and "minh" passed.
- **fix:** detection runs on an NFKC copy with format characters dropped and every dash or minus folded; the served text
  is byte-identical. The structural invariant (`proof_status`, `can_present_as_proven`) stays the primary guard.
- **residual (by design):** spellings without diacritics and cross-script homoglyphs are not matched. Matching them would
  also catch "chúng mình" (false refusals). The structural invariant covers them.

### ISSUE-ARCH-SCENE3D-VERIFICATION-GAP-PRESENTATION

- **status:** RESOLVED on branch `research/scene3d-plane-grid-camera` (2026-10-18, `F5`): `SimulationWorkspace.tsx::UnsupportedNotice` now gives `failure_category === "verification_gap"` its own eyebrow (`"CHƯA ĐỦ BẰNG CHỨNG KIỂM CHỨNG"`) and neutral hint (`"Hệ chỉ hiển thị mô phỏng khi đối chiếu và kiểm chứng được đầy đủ từ dữ kiện đến kết quả."`), never falling back to `"NGOÀI DANH MỤC MÔ PHỎNG"`, never promising `"dạng bài này hệ có mô phỏng"`, and never blaming the problem. Locked against all 9 `verification_gap` fixtures in `hybrid-preview-contract.test.tsx`. On `main` since the fast-forward to `551a3541` (2026-10-18).
- **what:** `SimulationWorkspace` labels `verification_gap` through `NHAN_LOAI_VAN_DE`, but its title/hint chain has no
  branch for it, so a refusal of that category gets the default "NGOÀI DANH MỤC MÔ PHỎNG" and the capability hint. The
  preview now emits `verification_gap` (LLM_ONLY wraps geometry refusals as `geometry_generation_failed`, so this was
  not reachable before).
- **acceptance:** contract §9 F5; fixtures `refusal-source-*`, `refusal-result-*`, `refusal-inconclusive-*`.

### ISSUE-ARCH-SOURCE-LENGTH-READER-VECTOR-ZERO

- **status:** RESOLVED on branch `research/hybrid-offline-readiness-finalization` (run
  `hybrid-offline-readiness-finalization`, 2026-10-18; product `c55374cc` + review fixes `9d17557e`; not on `main`). One
  predicate `scale_normalization.loai_nhan_doan` labels each `XY = v` as a stand-alone length, an expression (vector, sum,
  product, dot product, `⋅`, `\cdot`, `x`, `:`) or a conditional ("khi"/"nếu"); every reader routes through it.
  Expressions give no length (the grounding gate sees a labelled expression, never a bare number); conditional values
  stay in comparisons but are not premises for `SOURCE`. Locked by `backend/tests/geometry/test_source_length_vector_context.py`
  (hand expectations, fault injection). Reader parity over 1896 corpus texts: 22 intended changes, 0 regressions.
  `CACHE_VERSION` 125 → 126 (served → refused for GIVEN lengths whose only evidence was inside an expression;
  `runs/hybrid-offline-readiness-finalization/cache/decision.json`).
- **original report:** found by the round-2 independent review of `hybrid-preview-contract-hardening`. The defect is in a
  shared product reader, so the fix needs its own wave (the default route uses the same reader).
- **what:** `semantic_program/segment_relation.do_dai_trong_de` (through `refusal_cause.do_dai_de_ghi_khong_duong`)
  reads `XY = 0` in vector or dot-product notation as a premise length of 0. Examples: "GA + GB + GC = 0",
  "MA + MB = 0 (vectơ)", "SA.BC = 0", "MA = 0 khi M trùng A". The written-out form "vectơ … = vectơ 0" is read
  correctly.
- **consequence:** a mis-extracted zero length on such a valid problem is refused as `NON_POSITIVE_LENGTH` with
  `refusal_cause = SOURCE`, so the learner is told to check the problem. Reproduction is in the round-2 review notes of
  the run: corpus positive 0 plus "AB + CD = 0 (tổng hai vectơ)" and an extracted `CD = 0`.
- **acceptance:** the reader ignores `=` inside sums, products and vector contexts; or SOURCE also requires the reader's
  `reason_subjects` to match the segment of the refused call; with a RED test of the examples above.

### ISSUE-ARCH-SCENE3D-INSUFFICIENT-SPEC-HINT

- **status:** RESOLVED on branch `research/scene3d-plane-grid-camera` (2026-10-18, `F6`): `SimulationWorkspace.tsx::UnsupportedNotice` now checks `unsupported.refusal_cause === "SOURCE"` on `insufficient_specification`, showing `"Bổ sung dữ liệu còn thiếu vào đề rồi gửi lại — dạng bài này hệ có mô phỏng."` only when `refusal_cause === "SOURCE"`, and a conditional neutral hint (`"Nếu đề thuộc dạng hệ dựng được và đã có đủ giả thiết, em có thể gửi lại để hệ phân tích lại."`) when `refusal_cause` is `"UNKNOWN"` or omitted. Locked against all 3 `refusal-missing-*` fixtures in `hybrid-preview-contract.test.tsx` and `learner-error.test.tsx`. On `main` since the fast-forward to `551a3541` (2026-10-18).
- **what:** for `failure_category = insufficient_specification`, `SimulationWorkspace` always shows "Bổ sung dữ liệu còn
  thiếu vào đề rồi gửi lại — dạng bài này hệ có mô phỏng", whatever `refusal_cause` is. The preview sends that category
  with `UNKNOWN` (for example `AMBIGUOUS_FACT` when the model flagged ambiguity). The hint then blames the problem and
  promises support.
- **acceptance:** contract §9 F6; fixtures `refusal-missing-*`.

### ISSUE-OPS-CACHE-HISTORICAL-MODE-UNKNOWN

- **status:** OPEN (interpretation only) — recorded in the untracked GO MAIN handoff `hybrid-go-main` (2026-10-18).
- **what:** cache rows written before the route-aware cache policy did not record the routing mode. Compiler-mode rows,
  if any, may share the former default identity: **UNKNOWN**. No bump, purge or migration has been done.
- **acceptance:** an offline audit of the cache rows, or an owner decision to bump `CACHE_VERSION` with a written reason.
- **update 2026-10-18 (run `hybrid-offline-readiness-finalization`, not on `main`):** the bump 125 → 126 for
  `ISSUE-ARCH-SOURCE-LENGTH-READER-VECTOR-ZERO` makes every pre-126 row a miss for the default identity, whichever mode
  wrote it — mitigated once that branch is integrated. The bump's reason is the reader fix, not this issue; closing it
  formally stays an owner decision.

### ISSUE-ARCH-HYBRID-ROUTE-D-NOT-WIRED

- **status:** OPEN — route D runs offline only (`run_fact_route`, `run_ai_fact_route` with a test transport); `/api/analyze` never reaches it (guarded by `test_structured_geometry_relations.py::test_Y_*`). Missing for product: a `KetQuaTuyen` → `ValidatedSimulationEnvelope` adapter carrying goal checks (`proof_status`, `can_present_as_proven`) and `length_unit`; a route-D mode in `RoutePolicy` with registry/planner/engine versions and the extraction surface in its fingerprint; refusal-code → learner-message mapping; runtime identity fields.
- **checklist:** `docs/MIGRATION_CHECKLIST.md` §2 (D-02, D-07…D-12); presentation findings in `frontend-handoff.md` F3, F4.
- **update 2026-10-18 (run `hybrid-route-d-preview-wiring`):** an operator-only OFFLINE preview now exists: `POST /api/preview/hybrid` (env flag + server token + loopback peer; OFF 404; fixture data only, no provider transport; no product cache) with the versioned adapter `hybrid-route-d-preview/1` carrying goal checks, `length_unit`, IR, answers and provenance, a Route D preview identity in `RoutePolicy`, and runtime identity fields.
- **update 2026-10-18 (branch `research/scene3d-plane-grid-camera`, `F3`/`F4`):** frontend `Scene3DExplorer` and `SimulationWorkspace` now consume `scene3d.length_unit.display_scale` (`F3`) and `route_d` configuration goal/negated checks (`F4`: `nhanQuanSatCauHinh` / `trichQuanSatRouteD`, strictly distinguishing configuration observation from proof when `can_present_as_proven !== true || proof_status !== "PROVEN"`), locked against all 41 fixtures in `fixtures-adapter-2`. Still open: Route D in `/api/analyze`, a live provider path, and a Route D product cache.
- **correction 2026-10-18 (`scene3d-plane-grid-camera/pre-main-audit.md` §2, §5):** `F4` is ready at component level only. `SimulationWorkspace` passes `active.envelope.route_d`, but the contract keeps `route_d` outside the envelope, so no contract-conformant response shows the observation in the product (DOM receipt: 0 observations for `served-H07…`). Before any Hybrid GO: wire `route_d` from the response wrapper; anchor the observation to its relation and step; show the answer in `a` from `route_d.answers` (`F3` shows `√3/3` beside "a = 1"); stop labelling pre-construction `verification_gap` refusals "chạy được".

### ISSUE-ARCH-HYBRID-LIVE-EXTRACTION-BASELINE

- **status:** OPEN — measured baseline, run `independent-nlu-extraction-evaluation` (2026-10-17, gemini-2.5-flash, locked 44 items, owner GO).
- **extraction (LLM):** goal+entity on expressible requests 24/45 frozen, 27/45 corrected (preregistered threshold 0.85 → P2 NO); 30/44 rows stop at planner input — request operands omitted, measures without their solid, out-of-schema requests approximated instead of `unsupported`, invented point names. 6 of 8 gold-servable cases lost.
- **grounding (product):** correct extractions refused for "dài bao nhiêu", "… thì … bằng mấy", "tính cos²", "Tính BD'", L23 ordering; the unlabelled base "đáy là hình vuông" refuses even gold facts. Prompt rule 7 conflicts with the gate on four-label planes.
- **scorer:** served values are judged through fact pairing (L01 artifact); the next protocol must compare served values with the oracle independently.
- **next:** a separately approved Semantic Extraction wave (prompt/schema surface ⇒ cache decision) measured on NEW items; then grounding wording coverage. Hybrid product NO-GO.
- **update 2026-10-17 (run `hybrid-semantic-extraction-v2`; selective integration `extraction-v2-safety`):** scorer artifact fixed by scorer /2 (L01 recorded receipt now `CORRECT_COMPLETE`); `dài bao nhiêu`, `hộp chữ nhật` and a sentence-initial article grounded; bare `hình hộp` no longer certifies a right prism (a wrong-serve path on main, now closed). Prompt v2 was measured on a 24-request paired dev pilot and NOT integrated: operands 2/8, solid 3/6, expressible goals 5/11 unchanged vs baseline, both arms served 0/12 (`disposition.md`). Still open: question operands land in `value` or are omitted under the flat optional response schema (Schema-Contract v3, offline); `… thì … bằng mấy`, `Tính cos²`, repeated `tính`, `rồi suy ra`, projection naming, `ba kích thước`; GOLD ceiling 4/36 on the new corpus is dominated by capability/grounding gaps.

### ISSUE-ARCH-GENERALIZED-GOAL-ENTRY-COVERAGE

- **status:** PARTIALLY_IMPLEMENTED — run `generalized-goal-entry`, length goal through Registry metadata; described midpoint → named point, experimental centroid producer.
- **limits:** flat point operands, supported descriptor predicates and length-specific source/exact verifier. Area/volume/angle entry and arbitrary contracts are not implied. Provider extraction of these field combinations remains NOT_MEASURED; prompt and schema unchanged.
- **conservative false refusals (handoff probes):** the described-length "… bằng bao nhiêu?" and reversed "đoạn nối A với trung điểm của SC" forms are fixed on research product `94b3437b` (run `hybrid-semantic-grounding-reliability`); `chính giữa`, `bao xa` and construction wording remain limited. Inherited presentation: the asked segment is not drawn by default and the narration says "khoảng cách" for a length, as on the named route-D length.
- **certificate blocker fixed:** forged effect-chain `labels` could mislabel original vertices as auxiliary; the source gate now compares labels with actual fresh outputs.
- **Scene3D review:** W1–W3 independently reviewed PASS_WITH_FINDINGS. Inherited hidden-source perpendicular witness fixed by this run; historical evidence interpretation corrected append-only in `scene-corrections.md`. Human visual acceptance remains NOT_APPROVED.
- **enablement:** existing named-distance source grammar residuals and cube line-ref grammar remain OPEN. Hybrid product NO-GO.

### ISSUE-ARCH-LINE-REF-PREMISE-GRAMMAR-CUBE

- **status:** RESOLVED — product `94b3437b`, run `hybrid-semantic-grounding-reliability` (on `main` `bd20ac46`, 2026-10-17). Cube result-line positive serves and parallel-plane negative reaches its registered refusal. Numeric/symbolic `2a` controls verified; `2a√2` remains a reused-reader limitation. Historical description below records the original failure.
- **description:** Every route-B problem that uses a source result line (`line_ref`) must pass the closed premise grammar
  `registry._kiem_nguon_dong`. Its solid forms read "hình chóp", "lăng trụ đứng", "hình hộp chữ nhật" — not "hình lập phương".
  A cube problem with "Tìm giao tuyến …" is therefore refused `SOURCE_PREMISE_UNREAD` before any geometry is built.
- **evidence:** corpus row `parallel-result-line` (`runs/goal-directed-function-discovery/corpus.json`), strict xfail in
  `backend/tests/geometry/test_function_discovery_planning.py`; the same goal on a cuboid reaches `PARALLEL_NO_INTERSECTION`.
- **impact:** False refusal (fail-closed) of cube + intersection-line distances; no wrong answer.
- **scope:** one more closed solid form in `_kiem_nguon_dong` plus negatives; pre-existing since `source-bound-result-planning`.
- **owner_class:** ARCHITECTURE
- **default_switch_blocker:** NO

### ISSUE-ARCH-PLANNER-RESULT-BINDING-AND-EFFECT-DISCOVERY

- **status:** OPEN — next slice designed/preregistered, product not implemented.
  **Update 2026-10-16:** the bounded slice is implemented on the research branch: `efb756aa` (run
  `source-bound-result-planning`), hardened up to product `55c657b8`, T3 PASS at `7f355a81`. It is resolved in code but
  not integrated (`main` `2a3c0787`). General effect discovery (a new Registry function found automatically) stays OPEN.
  **Update 2026-10-16 (run `goal-directed-function-discovery`, research branch, not integrated):** PARTLY RESOLVED for
  distance goals. Contracts now carry their call template, so `_EffectResolver` writes calls without a per-function branch;
  a contract added as data to an experimental catalog (`centroid`) was used for three new goal forms with no planner, gate
  or engine change. Still OPEN: only `distance` questions enter the resolver (volume/area/angle/length keep fixed dispatch);
  descriptions are those the TypedFact `point_kind` literal can carry (midpoint, centroid); a description with two operand
  groups (intersection point of two lines) has no transport; the foot on a plane is a scene witness, not a construction step.
  **Update 2026-11-02 (seventeenth continuation, research branch `research/hybrid-master-backend-replacement`,
  candidate `2fc15108`, not integrated):** planes defined by stated constraints are served on `/4`. The planner obtains a
  `Normal(Q)` from the `Normal` effect of `orthogonal_projection`'s contract (registry `/30`, rule `MAT_RANG_BUOC`).
  Generated cases: 407/407 served exact, 0 wrong-served. **Effect discovery is still OPEN:**
  - the witnesses come from a declared rule;
  - an ablation shows the candidate choice does not change the answer;
  - there is no verify-and-backtrack loop.

  See `evaluation/geometry/runs/hybrid-master-backend-replacement/constraint-to-witness-c17.md` §5.
  **Update 2026-11-02 (eighteenth continuation, candidate `15d236eb`, not integrated):** points named by a property
  (orthocenter, circumcenter) are served on `/4` by regressing a declared definition into locus needs whose producers
  come from function contracts (`PerpLine`, `PerpDir`); 202 goals that need composition, 0 wrong-served. **Effect
  discovery is still OPEN:** the definition declares the loci (rule `DINH_NGHIA_DIEM`), valid alternatives are equivalent,
  and nothing retries on a verification failure. See `composition-c18.md` §§5, 10.
- **description:** Current TypedFact/functions encode lines as point pairs; an intersection_line output line3 cannot
  become a projection/distance operand. FunctionSpec has no planning effects; Planner maps kinds/goals with fixed expansions,
  so a new Registry function is not automatically discovered. Valid supplied dependencies are scheduled by Engine.
- **evidence:** `docs/evaluation/geometry/runs/goal-directed-planner-generalization-audit/report.md`; proposed-reference
  probes fail schema, while3 existing IR chains PASS. Those schema probes alone are not Planner-level search measurements.
- **impact:** Mathematical function composition available below the Planner cannot serve these source-defined derived-line
  distance requests. Separate grounding wording false refusal remains in this audit; no claim of universal goal support.
- **scope:** One proposed bounded result-reference/effect-driven point–line distance slice in existing Planner/Registry/Engine;
  source certificates/transport must remain fail-closed. No new Planner/FactGraph/DSL/Geometry Function or frontend rebuild.
- **owner_class:** ARCHITECTURE
- **default_switch_blocker:** YES — no Hybrid product enablement or live extraction acceptance implied by the design.

### ISSUE-ARCH-SCENE3D-CONSTRUCTION-READABILITY

- **status:** RESOLVED (`HUMAN_VISUAL_REVIEW_PASS` confirmed by user in session, 2026-10-17, run `scene3d-educational-finalization`, product `22df95d6`, integrated on `main`). Earlier milestones: W1–W3 on `main` (2026-10-16); Gemini follow-up + CONTRACT-BE-1 on `main` (`ee9689e6`, 2026-10-17).
- **description:** Prefer an oblique view from above while preserving free orbit/reset; choose defaults by verified scene
  families rather than one fixed angle. Optional reference background: sparse, very faint diagonal lines, not a dense
  square grid or a mathematical entity. The reference image is not in this review's evidence package, so its exact visual
  specification remains to be confirmed when that work is authorized. Show auxiliary construction vectors/current step
  clearly; reduce selection dimming; balance auxiliary plane, section edges and hidden lines; make `(P)` readable.
- **2026-10-15 addendum (user review of result-binding screenshots: pyramid, cuboid, prism):** hidden/visible strokes
  not verified per camera angle; auxiliary lines, intersection lines and solid edges overlap; large planes cover the
  solid; the role of the perpendicular segment and foot H is unclear; default view, point labels and visual hierarchy
  below teaching expectations. Not evidence of a Kernel error; `PASS_CORE_CAUSAL_RENDERING` (run
  `source-bound-result-planning`) checks causal order/selection/pixels only, not visual quality.
- **2026-10-16 update (W0 audit `scene3d-visual-parity-audit` + W1–W3 implementation `scene3d-architecture-visual-reliability`):**
  W0 proved 11/11 locked fixtures are mathematically exact in Gram metric $G$ (`all_cases_math_pass = true`) and isolated 2 CRITICAL + 5 IMPORTANT frontend/parity root causes (`FINDING-B1`, `FINDING-B2`, `FINDING-D1..D4`, `FINDING-C2`, `FINDING-E1`). W1–W3 resolved all 9 findings in frontend/harness (`scene3d-chart.ts`, `scene3d-auxiliary.ts`, `scene3d-presentation.ts`, `scene3d-model.ts`, `scene3d-view.tsx`, `hybrid-section-visual.tsx`, `result-binding-visual-check.mjs`): `veKhongGian` now transforms `o.perpendicular_witness` idempotently (`0.0` world-space displacement); target carrier lines (`gt_g`, `derived_H_line`) stay visible at the final step under default `aux=0` while disposable planes (`mp1_gt_g`, `mp2_gt_g`) and off-solid translated points (`H`, `H1`) hide; unselected `face` sub-entities act as transparent hit proxies; section sub-entities respect progressive `geometry_progress`; coincident points render `"B ≡ H"`; passive `surface` planes bound to defining points at `0.10` opacity; and Product vs. Harness achieve 100% rendered object + sub-entity parity (`after_same_all_rendered_objects: true`).
- **2026-10-17 update (`scene3d-visual-correctness`, branch `integration/scene3d-visual-correctness`):** W1–W3 are on
  `main` since the 2026-10-16 stacked integration. A later Gemini commit (`0ef0a20a`: plane hull, unified occlusion of
  non-canonical segments, line extent, highlight, right-angle marker) was reviewed independently and merged on the
  integration branch with one fix (FE-4, `08021881`). CONTRACT-BE-1 (route D scenes had no `targets`, so the asked
  distance was `intermediate` and the target plane hid at `aux=0`) is RESOLVED by `f07ea069`. BE-2 (canonical-edge
  association), BE-3 (marker direction) and BE-4 (plane display region): no contract change, because the frontend owns
  that display geometry and backend metadata would duplicate it. Technical rendering: harness D3D11 + SwiftShader
  `PASS_CORE_CAUSAL_RENDERING`, 11 scenes; `HUMAN_VISUAL_REVIEW_PENDING`.
- **2026-10-17 finalization (`scene3d-educational-finalization`, product `22df95d6`):** Resolved EDU-1..8 across shared
  frontend Scene3D modules (`scene3d-annotations.ts`, `scene3d-camera.ts`, `scene3d-edge-visibility.ts`,
  `scene3d-model.ts`, `scene3d-presentation.ts`, `scene3d-roles.ts`, `scene3d-view.tsx`, `global.css`): restored
  distance-to-line measurement pills when witness lives on `point3.perpendicular_witness`; included witness feet in
  camera framing with stronger textbook pose affinity; yielded auxiliary plane borders to colinear section/segment
  borders (`aux=1`); scaled closed 4-sided right-angle square and foot marker dot at `w.foot` with collision-free
  vertex/annotation placement; updated background/face palette to textbook style; showed `FINAL_RESULT` plane witness
  in normal state; and highlighted newly reached section intersection vertices (`td::vertex:i`) during open `EXTEND`
  steps. Verified across 49 full-size (`1280×900`) browser states and confirmed **`HUMAN_VISUAL_REVIEW_PASS`** by user.
- **evidence:** `docs/evaluation/geometry/runs/scene3d-visual-parity-audit/report.md`;
  `docs/evaluation/geometry/runs/scene3d-architecture-visual-reliability/report.md`;
  `docs/evaluation/geometry/runs/scene3d-visual-correctness/report.md`;
  `docs/evaluation/geometry/runs/scene3d-educational-finalization/report.md`.
- **impact:** Closed on `main` with `HUMAN_VISUAL_REVIEW_PASS`.
- **scope:** Bounded frontend Scene3D mapping/presentation/harness slice; 0 backend/Kernel/coordinate changes.
- **owner_class:** UX
- **default_switch_blocker:** NO — not an authorization to enable Hybrid; its independent production blockers remain.

### ISSUE-RESEARCH-HYBRID-AUXILIARY-BEFORE-SOLID

- **status:** RESOLVED on `main` after Group A integration (run `group-a-main-integration`, product `a5a0797c`), and hardened at the Planner call-graph level on `research/hybrid-architecture-wave1-exact-certificates-planner` (2026-10-19, Wave 1B, product `fd310cd9`): `planner.py::_sap_xep_phu_thuoc_loi_goi` now enforces an explicit directed dependency graph and tiered topological call order (`Tier 0` root solid $\to$ `Tier 1` base $\to$ `Tier 2` apex-foot $\to$ `Tier 3` apex/solid premises $\to$ `Tier 4` post-solid auxiliaries & composite sub-solids $\to$ `Tier 5` asks) with fail-closed dangling/cycle rejection (`DANGLING_DEPENDENCY`, `UNKNOWN_DERIVED_REFERENCE`, `UNKNOWN_SOLID`, `DEPENDENCY_CYCLE`, `UNDERDETERMINED_POINT`), locked in `backend/tests/geometry/test_hybrid_wave1_dependency_planner.py` (`10/10`).
  Solid-first learner order + prism/regular-pyramid formation steps + grounded narration; math unchanged. Remaining:
  solids without source-declared topology still form in one step; prism keeps base → top face → lateral (shared contract).
- **description:** In all three served two-line scenes the Hybrid Planner emits M, the two direction vectors and H, H1
  before the base/edges/solid: the learner step "Dựng M" (midpoint of AB) shows M with no segment AB drawn, and H/H1
  appear before the solid they relate to. Every step is mathematically correct and appears after its dependencies.
- **impact:** Learner comprehension of the first steps; no wrong value or position.
- **scope:** statement order of `geometry_functions/engine.py::bien_dich` (originally attributed to `planner.py::_mat_qua_diem`). Changing it changes
  measured paths ⇒ development 45 / heldout 32 rerun, candidate re-freeze. User decision 2026-10-14: record, do not fix here.
- **owner_class:** UX
- **default_switch_blocker:** NO

### ISSUE-OPS-ORBIT-GATE-UNSETTLED-LOCAL

- **status:** RESOLVED (2026-10-17, run `scene3d-educational-finalization`, product `22df95d6`). Root causes were (a) per-frame WebGL `BufferGeometry` allocations during orbit (`45,868` buffers) and (b) sub-`_EPS` quaternion/spherical round-trip drift in `OrbitControls.update()` when `cam.up = (0, 0, 1)` even after `dieuKhien.update()` returned `false`. Fixed via pre-allocated `BufferGeometry` span pools (`capPhat = 0`) and restoring `cam.position`/`cam.quaternion` when `dieuKhien.update()` returns `false`; `scene3d-orbit-gate.mjs` now passes `DAT` on `p1`, `p6`, `p7` (`yen = 0.0°`, `docs/evaluation/geometry/runs/scene3d-educational-finalization/visual/receipts/orbit-gate.json`).
- **description:** `frontend/scripts/scene3d-orbit-gate.mjs` reports `KHONG_ON_DINH` (camera not settled within 20 s)
  for p1/p6/p7 on this machine, identically on the pre-fix build (`632d7e15`) and the fixed build (`eea6f3df`).
- **impact:** Resolved; orbit gate v3 passes `DAT` on `p1`, `p6`, `p7`.
- **owner_class:** TOOLING
- **default_switch_blocker:** NO

### ISSUE-ARCH-TWO-LINE-SOURCE-SUBSET

- **status:** OPEN bounded research limitation, run `two-line-plane-section`.
- **description:** New Group A accepts separate atomic source definitions/requests and a closed premise subset;
  compound/unknown quotes, proof/inference and intersection-defined anchors refuse conservatively. No general Vietnamese claim.
- **impact:** Legitimate wordings outside this subset may be false refusals. Three historical Grounding residuals remain OPEN
  on older routes; new-rule controls refuse them. B contains-line semantics not extracted or served by this slice.
- **owner_class:** ARCHITECTURE
- **default_switch_blocker:** YES — no live Gemini/new-fact extraction or API Hybrid end-to-end acceptance.

### ISSUE-ARCH-GATE-CLAUSE-ROLE-INSIDE-QUOTE

- **description:** **CRITICAL.** The shared source gate (`registry.kiem_nguon`) reads the clause role only before the quote of a premise call. Fact functions such as `perpendicular_line_plane` lack the special case that constructions have, so a premise quote that carries its own "Nếu … thì" or "Chứng minh" is accepted as a given.
  - Probe, with no ⊥ given: the control is `UNDERDETERMINED_POINT`.
  - "Nếu SA vuông góc với (ABCD) thì SC = 5." typed as a premise → SC = √17 **served**, built from the condition.
  - The same result for "Chứng minh rằng SA vuông góc với (ABCD)." and in route A.
  - A quote that starts after "Nếu" is refused correctly.
- **evidence:** `backend/tests/geometry/test_hybrid_simulation_capability_probes.py` (3 strict xfail); `docs/evaluation/geometry/runs/hybrid-simulation-capability-audit/report.md` §4.
- **impact:** Wrong served answers are possible on the Hybrid routes (A and B) when the AI mis-types the clause role and quotes the whole sentence. The default `LLM_ONLY` route does not use this gate, so no user is affected today.
- **scope:** `backend/app/simulation/geometry_functions/registry.py::kiem_nguon` (shared by A and B).
- **status:** RESOLVED on the research branch `research/hybrid-simulation-capability-audit` (S0, run `hybrid-gate-clause-role-fix`, `8129f4ed`; T3 PASS at `9a390c71`).
  - The role is now read at every anchor inside the quote, and any earlier "nếu" in the sentence counts as conditional.
  - Not yet on `main`.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** S0, before any new Hybrid slice.
- **default_switch_blocker:** YES

### ISSUE-ARCH-CONSTRUCTION-WORDING-BREADTH

- **description:** The source grammar for constructions admits few wordings. For projections, "Gọi H là hình chiếu … lên …" and "Hình chiếu … trên … là H" are served, but these are refused:
  - "Kẻ AH vuông góc với SB tại H" (`PREDICATE_NOT_IN_QUOTE`);
  - "Gọi H là chân đường vuông góc hạ từ A xuống SB" (`PREDICATE_NOT_IN_QUOTE`);
  - "Dựng hình chiếu H của A lên SB" (`SOURCE_OBJECT_MISMATCH`);
  - subscript labels such as M₁ (`UNKNOWN_LABEL`).
- **evidence:** probes E02, E03, E05, E10 in `test_hybrid_simulation_capability_probes.py`.
- **impact:** Fail-closed false refusals on common textbook wordings. Their frequency in real problems is not measured.
- **scope:** Source grammar and label scanner only; no geometry change.
- **status:** OPEN — slice 3 candidate in the audit report.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** after S0; needs a wording corpus or real-model measurement to prioritise.
- **default_switch_blocker:** NO

### ISSUE-ARCH-LINE-SEGMENT-SEMANTIC-DISTINCTION

- **description:** Distance from a point to "XY" is computed to the LINE XY.
  - **Wordings and what happens:**
    - bare "từ S đến BD" and "đường thẳng BD" are read as the line (the textbook convention);
    - "đoạn thẳng BD" is refused (`SOURCE_OBJECT_MISMATCH`, probe 2026-10-11).
  - **No segment semantics.** The Registry has no segment-distance function: when the foot falls outside the segment, the distance to the segment differs from the distance to the line. The library's intersections are also of lines ("không phải đoạn hữu hạn").
  - **Unresolved convention.** Whether a bare "XY" in a given problem means the line or the segment is not decided by the source gate.
- **evidence:** `backend/app/simulation/geometry_functions/registry.py` (`_KHOANG_CACH_DIEM_DUONG`, intersection descriptions); `docs/evaluation/geometry/runs/hybrid-slice1-main-integration/report.md` §4.
- **impact:** Correct under the textbook convention for distances. A problem that really means a segment (foot outside it) would be answered with the line distance. No such benchmark case exists, so this is not measured.
- **scope:** Source grammar + Registry (a segment semantics would be a new capability, not part of slice 1).
- **status:** OPEN.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** With the next composition slice; needs a decision on the convention and a held-out case.
- **default_switch_blocker:** NO

### ISSUE-ARCH-ASK-GATE-NO-QUESTION-CHECK

- **description:** The source gate skips clause-role checks for every `ask_*` call. A clause the AI mis-types as a question is therefore answered, e.g. "Hãy chỉ ra rằng khoảng cách từ S đến (ABCD) bằng 3" or "Giả sử … bằng 4" through `ask_distance_point_plane`. The new point–line path got an allow-list (`NOT_ASKED_IN_SOURCE`); the other `ask_*` paths did not.
- **evidence:** `docs/evaluation/geometry/runs/hybrid-slice1-review/report.md` §2 (Important 1, reproduced by the independent reviewer).
- **impact:** Possible answer to a question the text did not ask, or a hidden contradiction with a stated value, in routes A and B. Pre-existing; not caused by slice 1.
- **scope:** `registry.kiem_nguon` (shared by A and B).
- **status:** MOSTLY RESOLVED on the research branch (S0, run `hybrid-gate-clause-role-fix`, `8129f4ed`).
  - Every `ask_*` now needs a sentence that asks (tính / tìm / xác định / hỏi / bao nhiêu / ?), otherwise `NOT_ASKED_IN_SOURCE`.
  - **Residual:** a sentence that asks something else while asserting a value of the asked quantity ("Khi khoảng cách … bằng 4 thì SC bằng bao nhiêu?" typed as `ask_distance`) is still answered by the generic `ask_*` path. Only the point–line path has the phrase-bound asserted-value check.
  - **Update 2026-10-12 (run `hybrid-slice-review`, `5136127a`–`b3e946e9`):** that residual is closed. One clause analyser reads every ask at its object anchors: asked by a question verb with no object-blocker or by "bao nhiêu / mấy / ?", no value assigned, not a yes/no relation, not in a proof or conditional clause. What remains is in `ISSUE-ARCH-HYBRID-GATE-RESIDUAL-FALSE-SERVES`.
  - Not yet on `main`.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** Its own wave. It changes refusals in both routes, so A/B evidence must be re-read.
- **default_switch_blocker:** NO

### ISSUE-ARCH-HYBRID-GATE-RESIDUAL-FALSE-SERVES

- **2026-10-17 update (research product `94b3437b`, integration pending):** the registered four-label plane, omitted
  target/second request/follow-up false serves are closed; independent review also closed shared-collinear-label and
  extra-call-label plane mismatches and source-spelling bypasses. Offline99:13→0 wrong serves,21→16 false refusals;
  this is bounded authored-fact evidence, not a complete-language guarantee. Separate-author40 sentences/41 mappings
  are not human held-out. See run `hybrid-semantic-grounding-reliability/report.md`; remaining wording/unsupported
  quantities and the existing residual policies keep Hybrid product enablement NO-GO.

- **2026-10-16 update (independent review of `goal-directed-function-discovery`, IMP-3):** distance asks, named point and
  described point alike, still serve when the target group shares three labels with a different set ("đến (SABC)" for
  (SAB)), when a trailing ", AC" or "và AC" is unread, and when a follow-up request ("…, sau đó tính thể tích …", "… rồi suy ra
  …") is answered by one value only. All reproduce at `8c24cb52` on the named-point path; the descriptor path inherits them. A
  second descriptor ask inside one certified quote is now refused (IMP-2, `cfa27baa`); the named-point path keeps that gap.
  Narration says "đoạn CS" for "SC" (scene `depends` order, pre-existing for every route-D midpoint).
- **description:** After the review fixes, the independent reviewer's final pass still found inputs where the source gate serves an answer the source does not license (about 80 probes, `!!` = served):
  - **A** — non-premise clauses typed as premises: goal verbs other than "chứng minh" ("Hãy chỉ ra rằng …", "Giải thích vì sao …", "Tìm điều kiện để …"), questions without "không" ("Tại sao …?"), reported claims, and negation, modality or disjunction outside the `PHU_DINH` list ("không hề", "chẳng", "có thể", "… hoặc …").
  - **B** — a length value taken from a non-equality ("SA ≠ 4", "SA ≥ 3", "SA xấp xỉ 3", "SA bằng 3 lần AB", "SA = 3 hoặc SA = 4").
  - **C** — ask operands not bound to the quote: "Tính khoảng cách từ A đến (SBC)" typed as S → (ABCD) is served. Quantity modifiers are ignored: "bình phương", "nửa", "hình chiếu của SC", "khi M thay đổi".
  - **D** (new surface of the section slice) — one quote naming two sections binds the wrong one, so a given area can be served as the answer. Also: "diện tích hình chiếu của thiết diện" falls back to `ask_area` of a triangle; optimisation or change wordings are served; the solid word is not checked when the problem has one solid.
  - **M4** — a plane equal to a face or the base is served as a section.
- **evidence:** `docs/evaluation/geometry/runs/hybrid-slice-review/report.md` §5; probes and output at `b3e946e9` in `docs/evaluation/geometry/runs/hybrid-slice-review/residual/`.
- **impact:** A confident wrong answer is possible on the Hybrid routes (A and B) when the AI mis-types a fact, with C and D the most likely. A–C exist on `main` already. The default `LLM_ONLY` route does not use this gate.
- **scope:** `backend/app/simulation/geometry_functions/registry.py` (`kiem_nguon`, `_kiem_cau_hoi`, `_duoc_hoi`, value grounding, `mat_cat_dung_nguon`).
- **status:** MOSTLY RESOLVED on branch `research/hybrid-semantic-hardening` (S1, run `hybrid-semantic-hardening`, `23481bda` + review fixes `fda835c3`; both reachable from `main` as of `551a3541`).
  - Asks are bound to a closed per-function phrase grammar.
  - Values must be stated as equalities.
  - The clause-role lexicon is extended.
  - 78 of the 79 residual probes are now refused; the one served is the correct reading.
  - M4 is unchanged by decision.
  - **Residual:** question-local givens that change the figure → `ISSUE-ARCH-HYBRID-QUESTION-LOCAL-GIVENS`. The lexicon is closed but not complete for adversarial wording.
  - **Residual (2026-10-15, open on `main` and on `research/source-bound-result-planning`):** the planner's auxiliary
    distance(point, line) ask (`registry.py::_kiem_phu`) is not on the closed grammar. It is SERVED `√11` for
    "Tính hai lần / căn bậc hai của / lập phương / nghịch đảo / một phần ba / 1/2 khoảng cách từ S đến BD." and for
    "… BD bình phương.". On top of that, its `bình phương|nửa` guard reads the source with the AI quote spliced in, so a
    space-squeezed quote ("bìnhphương") bypasses it. Evidence: `docs/evaluation/geometry/runs/source-bound-result-planning-main-integration/review-efb756aa-delta.md`
    (IMPORTANT-1/2). This blocks the result-binding main integration until the user decides.
    **Update (run `source-bound-result-planning-false-serve-fix`, product `8da9ae31`):** IMPORTANT-1/2 closed. The
    auxiliary ask is now read on the source under `_hoi_dung_cum`. Its independent review found the remaining gaps in
    the **shared** ask grammar, which also hit ordinary asks and Route A: (CRITICAL-1) `_hoi_dung_cum` reads only from the
    last question verb ("Nhân đôi kết quả, tính …", "Hai lần của đại lượng sau bằng bao nhiêu: …" are served);
    (CRITICAL-2) `_SAU_HOP_LE` admits any text in a "(kết quả …)/(đơn vị …)" note; (IMPORTANT) the reused-foot branch of
    `_kiem_result_binding` still reads quote-spliced text. 8 false serves remain on the auxiliary path
    (`docs/evaluation/geometry/runs/source-bound-result-planning-false-serve-fix/report.md` §6). Closing them needs a
    separately approved shared-grammar wave.
    **Update (run `shared-ask-grammar-safety`, product `5f1b576c`):** asking sentences are now read whole, and bracketed,
    rounding and unit notes are closed grammars. The reused foot reads the source. The 79 preregistered false serves are
    closed on Routes A/B. The independent review is BLOCK on: (C1) a goal clause swallowing a modifier
    ("Chứng minh BD ⊥ SC, nhân đôi kết quả và tính …"), a regression for two aux-line cases; (C2) a later sentence
    changing the quantity ("Tính SC. Hãy tính kết quả dưới dạng bình phương."); (C3) derived-plane `ask_section_area`
    outside the closed grammar; (C4) an asked unit that differs from the givens. There are also new false refusals (I2/I3).
    C2/C3 need a new scope decision (`docs/evaluation/geometry/runs/shared-ask-grammar-safety/report.md` §5).
    **Update (product `55c657b8`, 2026-10-16), classified:**
    - **Closed (code), on the research branch only:**
      - C1–C4 and I2/I3, closed at `4acfc731` (C2/C3 under the user-approved Option (b)).
      - The review findings on `4acfc731` (CR-1, CR-2, IM-1, IM-2), closed at `34a04eaf`.
      - Those on `34a04eaf` (CR-A, CR-B, IM-A), closed at `55c657b8` (`shared-ask-grammar-safety/report.md` §5, §8, §9).
      - The preregistered probe gives 0 WRONG_SERVED on both routes. The re-run at candidate `30808cb0…` is byte-identical
        (`docs/evaluation/geometry/runs/result-binding-final-acceptance/report.md` §5).
      - Integration on `main` is pending the user's decision.
    - **Known limitations, not blocking current acceptance:**
      - Rounding requests and angle-measure asks ("số đo góc", degrees/radians) are refused fail-closed by policy; these
        are the 10 FALSE_REFUSAL against the historical probe oracle.
      - Source mutations M5/M6 survive, and multi-question problems are answered only in part. Both are reported by the
        independent code review of `55c657b8`, a conversation report with no repository artifact; they are listed in
        `.../evidence-reconciliation-55c657b8/correction-addendum-3.md` §9.
    - **Still open:** adversarial wording beyond the closed grammars. `default_switch_blocker` stays YES.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** Next Hybrid gate wave, before any product enablement or live pilot of Hybrid.
- **default_switch_blocker:** YES

### ISSUE-ARCH-SCENE3D-INTERSECTION-LINE-INVISIBLE

- **description:** In the Scene3D harness, the Hybrid intersection line of (SAB) and (SCD) (`gt_f5`, a line through S parallel to AB) is listed in `__geo3d_rendered_object_ids` but contributes 0 pixels. The result is the same with the planes hidden and the auxiliary layer shown.
  - Lines at S with direction (−1,1,0) or (0,1,0) render.
  - Directions (1,0,0), (1,1,0) and (1,0,1) do not render, and neither does a line at the interior point (½,½,½).
  - An auxiliary line renders (1 754 pixels).
  - The scene data is correct; the independent oracle gives direction (−24,0,0).
- **evidence:** `docs/evaluation/geometry/runs/hybrid-slice-review/report.md` §4; `visual/browser-check/browser-check.json` (`own_pixel_contribution` 0).
- **impact:** The construction step of an intersection line shows nothing. If the shared renderer path is the cause, LLM_ONLY scenes with such lines may be affected (not checked).
- **scope:** `frontend/src/simulations/domains/geometry/` line rendering (root cause UNKNOWN).
- **status:** RESOLVED on branch `research/hybrid-semantic-hardening` (S2, run `hybrid-semantic-hardening`, `33e711f9` + review fix `2db6d64b`; both reachable from `main` as of `551a3541`).
  - **Root cause:** the drawn part of an infinite line was a fixed ±6. In a unit-size scene it passed behind the camera: SwiftShader dropped it (0 px even with the depth test off), and a hardware GPU drew a streak.
  - **Fix:** `doanDuongThang` sizes it by the scene.
  - **Correction of the earlier evidence:** the `hybrid-slice-review` harness skipped the product frame step `veKhongGian`; in product coordinates that scene's line was visible.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** Next renderer slice, together with `ISSUE-ARCH-ORBIT-P1-SECTION-SCENE-DOES-NOT-SETTLE`; reproduce with `frontend/scripts/hybrid-section-visual.html?i=4&hide=gt_f5`.
- **default_switch_blocker:** NO

### ISSUE-ARCH-HYBRID-QUESTION-LOCAL-GIVENS

- **description:** A given written inside the question sentence and not typed as a fact is ignored, so the answer comes from the original figure. Each of these is served:
  - "Với SA = 5, tính SC." → √17
  - "Tính SC với SA = 5." → √17
  - "Cho SA = 5, tính khoảng cách từ S đến (ABCD)." → 3
  - "Tính thể tích khối chóp S.ABCD với SA = 6." → 4
  - "Tính SC biết SC = 5." → √17

  The ask grammar accepts "với / cho / biết …" after or before the asked phrase as a given marker. Nothing checks that what follows is a typed fact consistent with the figure.
- **evidence:** independent review of S1, `docs/evaluation/geometry/runs/hybrid-semantic-hardening/report.md` §5.
- **impact:** A confident answer for a figure other than the one asked about, on the Hybrid routes. Pre-existing (also at `9cfd0fca`).
- **scope:** a new check in `registry.kiem_nguon`: every value or relation inside the asked sentence must be covered by a typed fact, or the ask is refused. This is a new authority, not more phrase grammar.
- **status:** BOUNDED SAFETY REPAIR, product `f56d8cb7`, on `main` and `origin/main` since `ebe4e463` (run `question-local-givens-main-integration`). Hybrid still not wired into `/api/analyze`.
  - Cổng chung A/B đối chiếu dữ kiện trong/sau câu hỏi và yêu cầu chỉ dựng hình với cùng lời gọi đã xác minh; quote ngắn và điểm phụ không bypass.
  - Mâu thuẫn, cấu hình giả định mới hoặc ngữ cảnh chưa phủ đều từ chối có reason code. Không ghi đè dữ kiện gốc; dữ kiện gốc bị model bỏ sót cũng được đối chiếu.
  - Positive controls giữ phục vụ dữ kiện cùng câu đã khớp, gồm cạnh của đáy đều. Review độc lập: 3 Critical + 1 Important đã sửa RED→GREEN.
  - Evidence/giới hạn: [`question-local-givens`](evaluation/geometry/runs/question-local-givens/report.md), test_question_local_givens.py và test_question_context_review.py.
  - **Remaining:** full scoped assumptions, arbitrary wording/unit conversion và các vị từ ngoài vocabulary đóng chưa hỗ trợ. Bản sửa bảo đảm fail-closed trong phạm vi đo; không khẳng định hiểu mọi câu tiếng Việt.
  - **Final review 2026-10-12** (run [`question-local-givens-final-review`](evaluation/geometry/runs/question-local-givens-final-review/report.md)): false refusal mới "biết rằng" đã sửa ở `f56d8cb7`. **Lỗ hở còn mở (có từ `232c1225`, không phải regression):** đổi giả thiết **cùng câu** sau "sau đó"/"rồi" không có từ nối dữ kiện vẫn được phục vụ bằng hình cũ ở cả A/B, ví dụ "Tính SC, sau đó thay SA bằng 5 và tính lại SC.", "Tính SC rồi đổi SA thành 5 …", "Tính SC, rồi SA = 5.", "Vẽ thiết diện … cắt bởi (MAB), sau đó SA = 5.". Hướng sửa: kiểm phần dư từ cuối cụm hỏi/đối tượng tới dấu ngắt kế tiếp. Từ chối thận trọng mới (an toàn): "biết ABCD là hình vuông" không có cạnh, "SA = 3 cm" với đề không đơn vị; `_nguon_do_dai_cuc_bo` chưa đọc lớp `equal_length`.
  - **Update 2026-10-13** (run [`goal-directed-section-planning`](evaluation/geometry/runs/goal-directed-section-planning/report.md); on `main`/`origin/main` since `b653d381`): the same-sentence follow-up hole is CLOSED by a bounded closed rule — a follow-up span is read with a closed vocabulary, a length after the first request must match, a modified re-request ("tính lại SC") is refused (route A/B, ask and construction). Still open: a change after "," / "và" inside a goal clause (pre-existing); a premise sentence outside every quote ("Đổi đáy thành hình vuông cạnh 4. Tính SC.", pre-existing coverage gap). Conservative refusals by design: open follow-up wording ("sau đó gọi M là trung điểm SC", "so sánh SC với 4", "kết luận …"), "Tính SC. Tính lại SC.".
  - **Update 2026-10-13** (run [`source-grounding-completeness`](evaluation/geometry/runs/source-grounding-completeness/report.md), research branch, not merged): the premise sentence outside every quote is CLOSED by a bounded obligation in the same authority — every premise sentence before the first request must be read by a validated call (`SOURCE_PREMISE_UNREAD`), route A/B, asks / construction / auxiliary / derived-plane. A change after "," or a causal/contrast marker inside a goal clause is now read too. Still open (declared): a hypothesis joined to a goal by bare "và" or "song"; a shape/scale claim with no number hidden inside a long quote of another call; a goal asserting a length of an object with no validated value. Conservative refusals are listed in the run report §5. Measured on a closed grammar only; no claim of full Vietnamese coverage.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** Next Hybrid gate slice, before product enablement or a live pilot.
- **default_switch_blocker:** YES

  Integration correction 2026-10-13 ([`source-grounding-integration`](evaluation/geometry/runs/source-grounding-integration/report.md)):
  Source grounding is on local main (`27b81c51`). Independent final review found a preexisting, previously undeclared
  numeric bypass with overlapping quotes; fixed `c30049fd`, one budget per call field (RED 4 fail → GREEN 227 pass/1 xfail,
  independent follow-up NON-BLOCKING). Prior numeric completeness wording is corrected by this new layer. The three
  declared residual groups remain OPEN, and this issue remains a Hybrid product enablement blocker.

### ISSUE-ARCH-HYBRID-DERIVED-PLANE-LIMITS

- **description:** Goal-directed decomposition `MAT_SONG_SONG` (run `goal-directed-section-planning`) builds the section with the plane through a verified point parallel to a named plane, route B only. Limits: Q whose first three labels are collinear is refused (`COLLINEAR_POINTS`) although another triple would work; "(P) … song song với (Q) tại M" and any continuation of the definition sentence are refused; a conflicting second definition of (P) in another grammar ("(P) là mặt phẳng (SBD)") is not detected; the section caption names the plane by its construction points ("cắt bởi (MHH1)") because the shared display layer prefers the point symbol — the plane object itself is labelled "(P)"/"(α)"; route A (provider-chosen functions) cannot express it (`AUXILIARY_ONLY_FUNCTION`) by design; perpendicular or other relational planes are not supported (perpendicular to a plane ⇒ `PLANE_NOT_UNIQUE`).
- **evidence:** `backend/tests/geometry/test_goal_directed_section_planning.py`; run `review.md`.
- **impact:** Fail-closed refusals; one detection gap (second definition in another grammar) can serve the quoted definition.
- **scope:** `registry.mat_song_song_dung_nguon`, `planner._mat_qua_diem`; display caption in `semantic_program/display_names.py` (shared with `LLM_ONLY`, not changed).
- **status:** OPEN — on `main`/`origin/main` since `b653d381` (Hybrid still not wired into `/api/analyze`); real-provider extraction of `plane_relation` unmeasured (0 live calls). Final re-review fixed anaphor/definition binding from the source (`39896b6e`, `4a4f065b`).
- **owner_class:** ARCHITECTURE
- **suggested_wave:** Next Hybrid planning slice.
- **default_switch_blocker:** NO

### ISSUE-ARCH-ENGINE-CENTRE-LABEL-EXHAUSTION

- **description:** `engine._mot_buoc` names the centre of a regular base with the first of O, I, O1, O2 that is absent from the text. When the text uses all four, `next()` raises `StopIteration` instead of a coded refusal.
- **evidence:** independent reviewer probe, `docs/evaluation/geometry/runs/hybrid-slice1-review/report.md` §2.
- **impact:** Crash instead of `REFUSED` on a rare text. Pre-existing; unrelated to the auxiliary labels (H-series).
- **scope:** `backend/app/simulation/geometry_functions/engine.py`.
- **status:** OPEN.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** Next engine slice.
- **default_switch_blocker:** NO

### ISSUE-ARCH-HYBRID-AUXILIARY-POINT-LIMITS

- **description:** Known limits of goal decomposition slice 1, after its independent review:
  - **The label is not reserved by syntax.** The auxiliary foot uses the first free label of H, H1, …, which the learner sees. The Registry `Label` pattern is shared with A's provider surface. Since the review, a name counts as taken when it occurs in the text in any form the conservative scanner `nhan_phu_da_dung` recognises (H₁, H_1, letters glued as in ΔSHD); this is checked by the planner and again at the gate.
  - **Only one wording is accepted:** "khoảng cách từ P đến (đường thẳng) XY", in a sentence that asks it. Other wordings are refused.
  - **A point on the line, or a redundant question, gives a coinciding foot.** This covers a point on the line (distance 0), two questions on the same point and line, and a stated projection together with the question. The foot is drawn on an existing point under a second label.
  - **The auxiliary name can appear** in refusal details (`details.points`).
  - **`lap_ke_hoach` defaults `problem_text` to ""**, so a caller without the text chooses labels blind. The gate still fails closed.
- **evidence:** `docs/evaluation/geometry/runs/hybrid-goal-decomposition/report.md` §5; `docs/evaluation/geometry/runs/hybrid-slice1-review/report.md` §2, §6.
- **impact:** Fail-closed false refusals on other wordings; a possibly confusing scene for the zero case. No wrong answers in the tests.
- **scope:** `geometry_functions/planner.py::_phan_ra`, `registry.py::_kiem_phu`.
- **status:** OPEN — recorded, not fixed; human visual review not performed.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** after review of slice 1.
- **default_switch_blocker:** NO

### ISSUE-ARCH-HYBRID-COMPILER-NO-GOAL-COMPOSITION

- **description:** The Hybrid B planner maps one fact to one call and cannot introduce an auxiliary object to reach a goal. Benchmark B26 (distance from a point to a line = projection foot + length) is refused `UNSUPPORTED_CAPABILITY`, and B27 (distance from an unnamed midpoint, "trung điểm của SC", to a plane) is refused `OUT_OF_SCOPE`, although the Registry has every part needed.
- **evidence:** `docs/evaluation/geometry/runs/hybrid-compiler-capability-audit/report.md` §5; strict xfail in `backend/tests/geometry/test_hybrid_compiler_benchmark.py`.
- **impact:** Correct refusals (fail-closed, 0 wrong served), but common Grade 11–12 questions are not served.
- **scope:** `geometry_functions/planner.py` and the source gate (B26); Typed Facts schema (B27).
- **status:** PARTLY RESOLVED.
  - B26 is closed by goal decomposition slice 1 (run `hybrid-goal-decomposition`, 2026-10-11, research branch, awaiting review).
  - B27 (unnamed derived operand) stays OPEN. It needs slice 2, a Typed Facts schema change, which is not approved.
  - **Update 2026-10-16:** the capability behind B27 is implemented on `research/goal-directed-function-discovery` WITHOUT a
    schema change: a question fact with `point_kind` + `points` (fields that already exist) names the unnamed operand; the
    provider prompt is unchanged, so live extraction of that form is NOT_MEASURED. The frozen benchmark row B27 still
    encodes the request as `unsupported` and stays a false refusal under its frozen facts (labels not edited).
- **owner_class:** ARCHITECTURE
- **suggested_wave:** slice 2 only after a separate approval.
- **default_switch_blocker:** NO

### ISSUE-ARCH-HYBRID-SOURCE-CUE-CENTRE-OF-SQUARE

- **description:** "Gọi O là tâm của hình vuông ABCD" is refused `PREDICATE_NOT_IN_QUOTE`: the centroid cue is only "trọng tâm". A bare "tâm" cue would be unsafe ("tâm đường tròn ngoại tiếp" of a triangle is not its centroid).
- **evidence:** benchmark case B28, `hybrid-compiler-capability-audit/report.md` §5.
- **impact:** One false refusal on a frequent wording.
- **scope:** Source grounding (`registry.kiem_nguon` cues). It needs a context-restricted cue and negatives.
- **status:** OPEN — not in the current design; separate grounding decision.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** —
- **default_switch_blocker:** NO

### ISSUE-EVAL-ORBIT-GATE-CANVAS-HEIGHT-AND-DAMPING-READ

- **description:** v1 of `frontend/scripts/scene3d-orbit-gate.mjs` read `KHONG_DU_VONG` on `main`: a fixed 700 px drag on a canvas that grew 545→683 px, read at 250 ms under damping.
- **evidence:** `docs/evaluation/geometry/runs/final-integration-gates/report.md` §1; `docs/evaluation/geometry/runs/orbit-gate-v2/` (protocols, results).
- **impact:** None left for the instrument — v3 (drag ∝ canvas height, angle-weighted axis, 0.01°/frame settle, thresholds unchanged) passed its pre-registered validation; v2 failed it and is kept on record.
- **scope:** Gate calibration only.
- **status:** RESOLVED (2026-10-11, v3 `scene3d-orbit-gate/3`). The red that v3 now shows on `main` is a product defect: `ISSUE-ARCH-ORBIT-P1-SECTION-SCENE-DOES-NOT-SETTLE`.
- **owner_class:** TEST
- **suggested_wave:** —
- **default_switch_blocker:** NO

### ISSUE-ARCH-ORBIT-P1-SECTION-SCENE-DOES-NOT-SETTLE

- **description:** With the validated orbit gate v3, the p1 fixture (pyramid with cross-section and a distance) allocates GPU resources during orbit (111 buffers/programs/canvases; historical build: 0), its camera does not settle within 20 s, and scenes loaded after it in the same session (p6, p7) do not settle either; p6/p7 alone are DAT. Present on `main` 28ac1d61 and identical on the integration branch.
- **evidence:** `docs/evaluation/geometry/runs/orbit-gate-v2/results-v3/` and `results-v3-isolation/`; `docs/evaluation/geometry/runs/main-integration-readiness/report.md` §1; fix receipt `docs/evaluation/geometry/runs/scene3d-educational-finalization/visual/receipts/orbit-gate.json`.
- **impact:** Resolved; `scene3d-orbit-gate.mjs` v3 passes `DAT` on `p1`, `p6`, `p7` (`capPhat = 0`, `yen = 0.0°`).
- **scope:** Product renderer (`frontend/src/simulations/domains/geometry/scene3d-view.tsx`).
- **status:** RESOLVED (2026-10-17, run `scene3d-educational-finalization`, product `22df95d6`). Pre-allocated `BufferGeometry` span pools (`createSpanPoolGeometry`, `preallocateSpanGeoPool`, `acquireSpanGeometry`, `warmSpanPools`) eliminated per-frame WebGL buffer/shader allocations during orbit (`45,868 -> 0`), and restoring `cam.position`/`cam.quaternion` when `dieuKhien.update()` returns `false` eliminated Z-up quaternion/spherical float drift near the poles.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** —
- **default_switch_blocker:** NO

### ISSUE-OPS-MAIN-CHECKOUT-FILES-OWNED-BY-ANOTHER-ACCOUNT

- **description:** In the main checkout, `docs/evaluation/geometry/runs/` and the 31 untracked files under `hybrid-ab-pilot-readiness/` are owned by `CodexSandboxOffline`; the working account has Write but not Delete there. The 31 files are byte-identical to tracked branch files and block a fast-forward of `main`.
- **evidence:** `docs/evaluation/geometry/runs/main-integration-readiness/report.md` §2; backup manifest `diagnostics/untracked-backup-MANIFEST.json`.
- **impact:** The merge needs an account with Delete rights for one command; new files can still be created under `runs/`.
- **scope:** Local file ownership, not repository content. ACLs were not changed.
- **status:** OPEN — the merge procedure in `main-integration-readiness/handoff.md` includes the administrator step.
- **owner_class:** OPS
- **suggested_wave:** Before the fast-forward of `main`.
- **default_switch_blocker:** NO

### ISSUE-EVAL-GENERIC-TIER-A-GENERATOR-INTERMITTENT

- **description:** `backend/tests/geometry/test_generic_tier_a_fixture_generator.py::test_cross_section_fixture_preserves_verifiable_measurement_provenance` failed in 1 of 3 full backend runs (generator subprocess exit ≠ 0, stderr discarded by the test); passes in isolation and 6/6 direct generator runs.
- **evidence:** `docs/evaluation/geometry/runs/geometry-library-important-fixes/diagnostics/full-backend-gate.summary.txt`.
- **impact:** A full-suite red can appear without a product change; cause UNKNOWN (1 of 9 full runs; 3 instrumented repetitions, isolated and 6 direct runs all green; no timeout or env leak found).
- **scope:** Test harness. Since `d5f6784c` a failure reports the child's exit code, stdout and stderr (UTF-8) — no retry.
- **status:** OPEN — read the next failure's own report.
- **owner_class:** TEST
- **suggested_wave:** Next test-hardening slice.
- **default_switch_blocker:** NO

### ISSUE-OPS-WINDOWS-LONGPATHS-GATE-PREREQUISITE

- **description:** Worktrees under `.superpowers/worktrees/<name>/` hold 153 paths over 260 characters (`docs/evaluation/geometry/worktree-recovery/…`); the main checkout holds none. Without `core.longpaths=true`, git in such a worktree lists phantom changes and `test_holdout_readiness` sees a dirty tree.
- **evidence:** `docs/evaluation/geometry/runs/final-integration-gates/report.md` §3.
- **impact:** Clean-worktree measurement (the repository's own protocol) was red for an environment reason.
- **scope:** Repository configuration. Set locally on 2026-10-11 (`.git/config` `core.longpaths=true`; global/system untouched).
- **status:** RESOLVED for this clone — a fresh clone needs the same local setting before worktree measurement.
- **owner_class:** ENVIRONMENT
- **suggested_wave:** Decide repository config or document as T3 prerequisite.
- **default_switch_blocker:** NO

### ISSUE-ARCH-GEOMETRY-LIBRARY-CONSTRUCTION-BOUNDARIES

- **description:** Expanded shared library constructs unique intersections and orthogonal feet, but source grammar is bounded; plane operands require first3 noncollinear labels; same-name plane projection remains a legacy precondition refusal. General sections/line-object composition and new base charts were not added.
- **evidence:** `docs/evaluation/geometry/runs/geometry-library-expansion/report.md`; `backend/tests/geometry/test_geometry_library_expansion.py`.
- **impact:** Correctly determined mathematics may still be refused outside the registered representation/wording; no general geometry/model-quality claim.
- **scope:** Existing Registry/Engine/Planner, not a request to build another authority.
- **status:** OPEN — bounded limits, not a regression of the approved four operations with separate output labels.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** After human review, audit reusable line-object/section composition or base determinacy separately.
- **default_switch_blocker:** YES — neither this offline slice nor frozen A/B readiness authorizes switching default.

> **Tài liệu Canonical cho việc theo dõi các vấn đề và giới hạn kỹ thuật của hệ thống.**
> Mọi issue đều có Stable ID theo tiền tố chuẩn: `ISSUE-ARCH-*`, `ISSUE-EVAL-*`, `ISSUE-DOCS-*`, `ISSUE-OPS-*`, `ISSUE-RESEARCH-*`.
> Chỉ ghi nhận các vấn đề được xác nhận bởi bằng chứng thực tế từ repository.

---

### ISSUE-ARCH-FORMATION-PER-FAMILY-SEQUENCE
- **description:** The compiler writes one hand-made statement sequence per family. The triangular pyramid (`bien_dich`) and triangular prism (`_bien_dich_prism`) emit no height segment, no lateral-edge group and (prism) no top face, so their timeline is only givens/points → base → whole solid; the rectangular pyramid and box paths have those steps. Root cause of the w12 human findings W12-H1/H2.
- **evidence:** `backend/app/simulation/geometry_compiler/compiler.py` (`bien_dich` ~917, `_bien_dich_prism` ~1046, `_bien_dich_rectangular_pyramid` ~1153, `_bien_dich_cuboid` ~1315); `docs/evaluation/geometry/runs/w13-geometry-preregistration/inputs/W12_HUMAN_VISUAL_REVIEW.json`; inventory item NA-18.
- **impact:** Formation quality depends on which family a problem lands in; patching the two families alone would repeat the defect for every new shape.
- **scope:** `backend/app/simulation/geometry_compiler/`, trace events / `scene3d` formation.
- **status:** RESOLVED (w15, decision W15-D1 of the brief) — a program the product refuses and for which no learner scene exists is not required to show a complete formation. The gold negative `n2_khoi_ghep_bu_can_boolean` keeps its job of being refused correctly: at `structural_coverage` with `REQUESTED_OPERATION_UNCOVERED`, structured fields filled, and no answer or scene (`tests/geometry/test_product_response_contract.py::test_n2_bon_truong_cau_truc_NHAT_QUAN`, green in T3 at `c57ebd1b`). Its untyped box is not guessed into `COMPLETED`, and no composite geometry was built for it. The w14 formation pass is kept unchanged: six families × desktop/mobile role coverage 12/12 and playback 12/12 × 19 at `c57ebd1b` (`docs/evaluation/geometry/runs/w15-assumption-closure/`). The four scenes it changed still need a person (`ISSUE-EVAL-HUMAN-VISIBILITY-REGISTRY-PREDATES-S4`).
- **w14:** PARTIAL (w14, `44f2dd32`) — one shape-class completion pass (`semantic_program/formation.py::hoan_thien_dung_hinh`, face-table leaf `solid_faces.py`) runs in `route.verify_and_compile` and `pipeline._dung_scene3d` for compiler **and** LLM programs; the compiler no longer hand-writes height, lateral or top statements; roles are produced in `simulation_state` and only carried by `scene3d`; an AST guard forbids family branches. Measured at `380db58c`: role coverage 12/12 (six families × desktop/mobile) against an independent expectation, playback 12/12 × 19, filmstrips in `docs/evaluation/geometry/runs/w14-generic-formation-assumption/images/<family>/FILMSTRIP.png`; served gold p1, p2 `COMPLETED`, answers unchanged. **Not closed:** the refused thesis-gold negative `n2_khoi_ghep_bu_can_boolean` (an untyped box) stays `AMBIGUOUS_TOPOLOGY` — the enforced set as written includes it (user decision W14-D1 in the run's `HANDOFF.md`); the frozen hidden-line expectations no longer transfer to the four scenes S4 changed (`ISSUE-EVAL-HUMAN-VISIBILITY-REGISTRY-PREDATES-S4`). No human has reviewed the new formation.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** — (resolved; human re-review of the changed scenes is tracked in `ISSUE-EVAL-HUMAN-VISIBILITY-REGISTRY-PREDATES-S4`)
- **default_switch_blocker:** NO
- **acceptance:** S1–S3 of the preregistration: every pyramid/prism family shows the required semantic roles as separate observable steps from one code path, with no branch on a family ID.
- **verify:** the semantic-coverage tests and AST guard named in the preregistration.

### ISSUE-ARCH-G05-REMAINING-BASES
- **description:** G05 now serves convex bases fixed by a chain of k − 2 consecutive right angles (both routes). Still refused or not compiled: (1) regular polygons other than the square (`lục giác đều`, `ngũ giác đều`) — not read by `shape_constraint` and irrational in an axis frame; (2) parallelogram/rhombus bases given by an angle in degrees; (3) concave bases (kernel volume is exact, no reader/template); (4) polygons given by COORDINATES on the compiler route — the adapter reads only `segment_length`, so the compiler falls back to the LLM, which serves them through C0 (probe: S.ABCDE with coordinates, V = 8, LLM_ONLY served); (5) right trapezoid phrased `hình thang ABCD vuông tại A và B` or `góc A = góc B = 90°` with a non-adjacent wording.
- **evidence:** `docs/evaluation/geometry/runs/general-polygon-base/labels.json` rows N04, N05, N06; `plan.md` §1.
- **impact:** Correct refusals; coverage of common textbook bases (regular hexagon, rhombus by angle) remains missing.
- **scope:** `shape_constraint.py`, `assumption_gate.py`, `geometry_compiler/` (a coordinate fact kind in `fact_graph.py` for item 4).
- **status:** OPEN — narrowed (regular-hexagonal-pyramid, 2026-10-09, branch `feat/g05-geometry-capability-expansion`, `6c79243`; LOCAL verified: 8 positive rows + N4 re-derived with an independent Gram-metric computation; Scene3D + frontend chart transform + browser screenshots correct; candidate `cf47dd61…` frozen at `0fe806ff`, T3 PASS; on `main` since `55f51395`, 2026-10-10, `runs/regular-hexagonal-pyramid/APPROVAL.md`): item (1) is now served for the **regular hexagonal PYRAMID** (`chóp lục giác đều X.Y`, `chóp đều X.Y` with a 6-vertex base, `… có đỉnh X và đáy Y`; side + height or lateral edge, rational or radical) through template T11 on an affine chart with a text-derived metric (amendment §26; 17 preregistered rows, `runs/regular-hexagonal-pyramid/`), LLM_ONLY route on model-style programs, `foundation_only` (model not measured; no compiler family). **Narrowed again (regular-prisms, 2026-10-09, branch `feat/g05-regular-prisms`, product `00770c3` + `d8b9da7`; LOCAL verified: 13 positive rows re-derived with a metric built independently from the true Euclidean prism (equal to the scene's `chart_metric`), Scene3D + frontend chart transform + browser screenshots correct; candidate `93077b51…` frozen at `eaeedb38`, T3 PASS; on `main` since `9b783cb4`, 2026-10-10, `runs/regular-prisms/APPROVAL.md`):** the **regular triangular and regular hexagonal PRISM** (`lăng trụ tam giác/lục giác đều X.Y`, `lăng trụ đứng X.Y có đáy … là tam giác/lục giác đều`; side + height or lateral edge, integer/fraction/radical) are served through template T12 on the same affine chart + text-derived metric (amendment §27; 25 preregistered rows, `runs/regular-prisms/`), LLM_ONLY route on model-style programs, `foundation_only`; C0 checks the regular-prism claim (incl. its lateral edge) on given coordinates. Still open in (1): unnamed `chóp lục giác đều` / unnamed regular prism, oblique prism with a regular base, `lăng trụ (đứng) tứ giác đều X.Y` read as a regular prism, `lăng trụ tam giác đều X.Y` without a leading `hình`/`khối` (noun not read ⇒ refused), regular pentagon (no rational affine chart). Items (2)–(5) unchanged.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** user decision (item 4 is the cheapest: no model-surface change)
- **default_switch_blocker:** NO

### ISSUE-ARCH-COMPILER-UNTAGGED-RECTANGLE-ASSUMPTION
- **description:** The rectangular-pyramid and cuboid compiler families accept a quadrilateral base with NO `base_shape` and a single stated right angle as a rectangle. general-polygon-base removed the case of exactly two adjacent right angles (now the G05 family) but kept the single-right-angle case unchanged to avoid moving served compiler rows.
- **evidence:** `geometry_compiler/compiler.py` (`_danh_gia_eligibility_rectangular_pyramid`, `_danh_gia_eligibility_cuboid_prism`, `_uu_tien_day_chuoi`). LOCAL (2026-10-09): `tests/geometry/test_general_polygon_base.py::test_mot_goc_vuong_khong_phuc_vu_hinh_chu_nhat_tu_gia_dinh` (pyramid + prism through `run_pipeline`, `DETERMINISTIC_FIRST`) — compiler picks the rectangle family, route refuses `ASSUMPTION_INVARIANCE_UNPROVEN`, no Scene3D; fault injection (polyhedral gate switched off) turns both red with `status: ok`, so the shared assumption gate is the only barrier.
- **impact:** Compiler-only (opt-in): the program models an unproven rectangle; the assumption gate still refuses it on the route unless the TEXT states a rectangle/square, so no wrong value is served.
- **scope:** `geometry_compiler/compiler.py`.
- **status:** RESOLVED (geometry-grounding-safety, 2026-10-09, `fbade46`) — `compiler._da_chung_minh_chu_nhat`: an untagged quadrilateral is a rectangle only with right angles (between adjacent edges) at ≥ 3 vertices; one right angle ⇒ `UNSUPPORTED_STRUCTURED_RELATION_MISSING` / `BASE_RECTANGLE_NOT_PROVEN` (fallback to LLM) in both the rectangular-pyramid and cuboid families. Eligibility no longer relies on the assumption gate. Declared rectangles/squares/boxes and the G05 chain unchanged (`tests/geometry/test_geometry_grounding_safety.py` R01–R07, `test_general_polygon_base.py::test_mot_goc_vuong_…`).
- **owner_class:** ARCHITECTURE
- **suggested_wave:** before compiler-first routing
- **default_switch_blocker:** YES

### ISSUE-ARCH-C0-SHAPE-TEXT-NOT-CHECKED-AGAINST-COORDINATES
- **description:** When the text pins every vertex by coordinates, certificate C0 makes the coordinates the authority: shape constraints the server reads from the same text (for example the right-trapezoid phrase added by general-polygon-base) are not checked against those coordinates. A text whose shape phrase contradicts its own coordinates (`hình thang vuông tại C và D` while the coordinates put the right angles at A and B) is served from the coordinates instead of being refused as contradictory.
- **evidence:** `docs/evaluation/geometry/runs/general-polygon-base/diagnostics/probe_c0_shape_text_vs_coordinates.py` + `.log` (offline, 0 model calls): both the consistent and the contradictory text are `PROVEN_SAFE` C0, served `V = 6`, with a byte-identical route outcome at `d5287ff7` (before G05) and at `9666b861` — the behaviour predates G05 and G05 does not change it.
- **impact:** The served value follows the stated coordinates, so it is the volume of the solid the coordinates define; the learner is not told that the text's shape description disagrees with them. No served value changed; the gap is a missing contradiction refusal (repository rule: contradictions fail closed).
- **scope:** `backend/app/simulation/semantic_program/assumption_gate.py` (C0 branch: check read `shape_constraint` relations on the pinned coordinates), `shape_constraint.py`.
- **status:** RESOLVED (geometry-grounding-safety, 2026-10-09, `fbade46`) — amendment §21: before C0 is certified, every read `line_perp_line`, `line_perp_plane`, `right_triangle`, `base_rectangle`, `base_square` (+ side), `base_parallelogram`, `base_rhombus`, `base_equilateral` (+ side) whose points exist in the program is checked exactly on the given coordinates; a broken one ⇒ refused `SOURCE_SHAPE_CONTRADICTS_COORDINATES` (cause `SOURCE`, not sent for repair, no Scene3D). `CACHE_VERSION` 118 → 119 (served → refused, `runs/geometry-grounding-safety/cache/decision.json`). Not checked (no reader/predicate): whole-solid kinds (`right_prism`, `cuboid`, `cube`, regular pyramids, `height`) and relations whose points are absent from the program. **LOCAL (`765291ab`):** a point the program does not declare now takes the coordinate the TEXT gives (`point_coordinate` invariant), so `E(5;5;0) … AE vuông góc với AB` is refused even when the program omits E (before: served); a point with no coordinate anywhere is still skipped (missing ≠ contradiction) — `tests/geometry/test_geometry_grounding_safety.py::test_c0_diem_vang_trong_chuong_trinh_kiem_bang_toa_do_de` (fault-injected). Whole-solid kinds stay open: `ISSUE-ARCH-C0-WHOLE-SOLID-RELATIONS-NOT-CHECKED`.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** user decision (a refusal turns served C0 rows into refusals ⇒ `CACHE_VERSION` bump by evidence)
- **default_switch_blocker:** NO

### ISSUE-ARCH-C0-WHOLE-SOLID-RELATIONS-NOT-CHECKED
- **description:** The §21 C0 shape check covers eight relation kinds (perpendicular line–line, line–plane, right triangle, rectangle, square + side, parallelogram, rhombus, equilateral triangle + side). Whole-solid constraints the reader also emits — `right_prism`, `cuboid`, `cube`, regular pyramids, `height` — have no exact predicate in `_KIEM_C0`, so a coordinate text that contradicts one of them (e.g. "lăng trụ đứng" whose given lateral edges are not perpendicular to the base) is still certified C0 and served from the coordinates.
- **evidence:** `backend/app/simulation/semantic_program/assumption_gate.py` (`_KIEM_C0`, `_mau_thuan_c0`); `docs/evaluation/geometry/runs/geometry-grounding-safety/report.md` §5.
- **impact:** Same class as the resolved C0 issue, narrower: the served value follows the stated coordinates; the contradiction is not refused.
- **scope:** `assumption_gate.py` (one exact predicate per whole-solid kind, reusing the template definitions), `shape_constraint.py`.
- **status:** RESOLVED on branch `fix/c0-whole-solid-grounding` (c0-whole-solid-grounding, 2026-10-09, `c11e8c9`; LOCAL verified: candidate `8c4c0128…` frozen at `d838cc5b`, T3 PASS; on `main` since `11be6092`; 15 labelled rows served → refused — LOCAL correction of the 16 in the run report) — amendment §22: before C0 is certified, the whole-solid claims read on a NAMED solid are checked exactly on the coordinates (program, else the text's own `point_coordinate`): `right_prism`, `oblique_prism`, `cuboid`, `cube`, `cube_edge`, `regular_square_pyramid`, `regular_triangular_pyramid`, `regular_tetrahedron`, `edge_all`, `lateral_edge`, `apothem`, `base_centre`, `height` (distance to the base plane, not the lateral edge); broken ⇒ `SOURCE_SHAPE_CONTRADICTS_COORDINATES` (§21 path, no Scene3D, not sent for repair). Baseline `9762f441`: 16 contradictory texts served; now 29/29 labelled rows match (`runs/c0-whole-solid-grounding/diagnostics/probe_9762f441.log` vs `probe_c11e8c9.log`). `CACHE_VERSION` 119 → 120 (`cache/decision.json`). Not checked by design (missing ≠ contradiction): unnamed solids (`entities = ()`), points with no coordinate anywhere, plain `prism` (a non-translated top is already refused at execution). Claims the reader never emits: `ISSUE-ARCH-C0-WHOLE-SOLID-CLAIMS-NOT-READ`.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** user decision (served C0 rows may turn into refusals ⇒ `CACHE_VERSION` decided by evidence)
- **default_switch_blocker:** NO

### ISSUE-ARCH-C0-WHOLE-SOLID-CLAIMS-NOT-READ
- **description:** §22 checks only claims the server reader (`shape_constraint.doc_rang_buoc`) emits. A regular pyramid stated without the `S.ABCD` notation ("hình chóp tứ giác đều có đỉnh S và đáy ABCD", "hình chóp tứ giác đều" with no name) or as "hình chóp đều S.ABCD" (no base-shape word) emits no regularity claim, so contradictory coordinates (apex over a vertex) are still certified C0 and served.
- **evidence:** `docs/evaluation/geometry/runs/c0-whole-solid-grounding/diagnostics/probe_reader_gap.py` → `probe_reader_gap_c11e8c9.log` (3/3 served at `c11e8c9`). LOCAL (2026-10-09): re-run on the branch and on `main` `9762f441` — identical (3/3 served on both, so not a regression of §22); all three are READER gaps, not checker errors: the reader emits no regularity claim (`read: []` for the two phrasings without `S.ABCD`, only `pyramid` for "hình chóp đều S.ABCD"), so `regular_square_pyramid` is never called; when the claim IS read ("hình chóp tứ giác đều S.ABCD", row `RSP_C_apex_over_vertex`) the checker refuses the same coordinates. C0 whole-solid safety is therefore incomplete for these phrasings.
- **impact:** Same class as the resolved C0 issues: the served value follows the stated coordinates; the contradiction is not refused.
- **scope:** `shape_constraint.py` reader phrasings (also feeds the C1 templates — changing it moves C1 rows, so it needs its own labels and a cache decision).
- **status:** OPEN — narrowed (c0-whole-solid-reader, 2026-10-09, branch `fix/c0-whole-solid-reader`, `7d55153`; LOCAL verified: C0 + C1 probes re-run on `a1350da3` and the branch reproduce Cloud's logs byte for byte; candidate `c3f83399…` frozen at `1396878e`, T3 PASS; on `main` since `81ff8899`). **Fixed:** "hình chóp tứ/tam giác đều có đỉnh S và đáy ABCD" (also `đỉnh là S, đáy là ABCD`) and "hình chóp đều S.ABCD/S.ABC" — the reader emits exactly what the canonical notation emits, so §22 refuses contradictory coordinates (10 labelled C0 rows served → refused) and C1 treats them like the canonical notation (equivalence over both regular-pyramid corpora, 94/94); a negated claim ("không phải (là) hình chóp … đều …", canonical notation included) is no longer a premise. Evidence: `runs/c0-whole-solid-reader/` (`labels.json`, `oracle.py`, `diagnostics/probe_*`). **Still open:** the unnamed "hình chóp tứ giác đều" (no apex/base named in the givens): no claim is emitted (no unique binding from the text) and the text is outside the route's polyhedron refusal zone (`neu_khoi_da_dien`), so contradictory coordinates stay served (`P2_*` rows). Fixing it means widening the zone or binding unnamed pyramids in C1 — see `ISSUE-ARCH-UNNAMED-REGULAR-PYRAMID-OUTSIDE-REFUSAL-ZONE`. **Further narrowed (unnamed-regular-pyramid-grounding, 2026-10-09, branch `fix/unnamed-regular-pyramid-grounding`, `12edf57`; LOCAL verification + candidate freeze pending):** the unnamed "hình chóp tứ/tam giác đều" is now read (`regular_*_pyramid ()`, names never guessed) and, when every point the text names has coordinates, bound to the program's single solid and checked on each face-table reading (amendment §24): 3 labelled unnamed C0 contradictions refused, 6 consistent/negated/goal rows served (`runs/unnamed-regular-pyramid-grounding/labels.json` `c0_rows`). **Still open:** an unnamed regular pyramid whose text ALSO names a point without coordinates (`U_X_extra_point_without_coordinates`: "Gọi M là trung điểm của SA") or mentions two solids (`U_X_two_solids`) is not bound, so contradictory coordinates stay served — same root as `ISSUE-ARCH-UNNAMED-REGULAR-PYRAMID-OUTSIDE-REFUSAL-ZONE`.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** user decision
- **default_switch_blocker:** NO

### ISSUE-ARCH-UNNAMED-REGULAR-PYRAMID-OUTSIDE-REFUSAL-ZONE
- **description:** A regular pyramid stated with no solid notation anywhere ("Cho hình chóp tứ giác đều có cạnh đáy bằng 4, chiều cao bằng 3. Tính thể tích khối chóp.") is outside the route's polyhedron refusal zone (U3: `neu_khoi_da_dien` = named pyramid/prism or unnamed right prism). The assumption gate runs but is not enforced, so whatever the program computes is served — including answers the same text with `S.ABCD` refuses.
- **evidence:** `docs/evaluation/geometry/runs/c0-whole-solid-reader/diagnostics/unnamed_gap_a1350da3.json` (from `probe_c1_equivalence_a1350da3.log`, variant `unnamed_everywhere`, both regular-pyramid corpora, corpus programs): 37 served — 22 equal the label, 4 serve another value (e.g. `U3_regular_triangular` 5 vs 3√3), 11 serve where the label refuses (e.g. missing height ⇒ 16, irrational height ⇒ 4/3). Unchanged by c0-whole-solid-reader (`probe_c1_equivalence_candidate.log`).
- **impact:** Wrong or assumption-dependent values served on the default `LLM_ONLY` route for unnamed regular pyramids. Widening the zone alone would refuse all 37, the 22 correct ones included, because C1 has no binding for an unnamed pyramid (only an unnamed right prism + square base is bound by its face table).
- **scope:** `shape_constraint.neu_khoi_da_dien` (zone) together with an unnamed-pyramid binding in `assumption_gate._nhan_khuon` (face table, like the unnamed right prism) — a C1 expansion with its own labels and cache decision.
- **LOCAL (2026-10-09):** recomputed from LOCAL re-runs of `probe_c1_equivalence.py` against the corpus labels: 47 rows, 37 served — 22 equal to the label, 4 with a different value, 11 where the label requires a refusal — IDENTICAL on `main` `a1350da3` and on `fix/c0-whole-solid-reader` (pre-existing; the reader fix does not touch it). Not fixed: widening the zone alone would also refuse the 22 correct rows, and no apex/base binding is invented for an unnamed pyramid.
- **status:** OPEN — narrowed (unnamed-regular-pyramid-grounding, 2026-10-09, branch `fix/unnamed-regular-pyramid-grounding`, `12edf57`; LOCAL verified: C1 + C0 probes re-run on `ede8d329` and the branch reproduce Cloud's logs byte for byte; all 47 rows checked by group against the labels; candidate `d07a92de…` frozen at `97db084f`, T3 PASS; on `main` since `2d3c510c`). **Fixed for texts that name no point without coordinates** (26 of the 47 corpus rows, amendment §24): the unnamed claim is bound to the program's single solid and verified like `S.ABCD` (T7/T8 templates, T8 metric, missing-dimension branch); the zone includes these texts. Result vs `ede8d329`: 13 correct kept, the 4 wrong values now served correctly (5 → 3√3, 3/2 → 9/2, 5/2 → 3√3/2, 9/2 → 3√3), 8 label-refused rows refused with the canonical reasons, 1 refused kept — every row equals its corpus label (`runs/unnamed-regular-pyramid-grounding/results/transitions.json`). **Still open (21 rows, unchanged):** texts that name points without coordinates and no solid notation ("có AB = 4, SA = 3", "cạnh bên SA", "SA = SB = SC = SD"): the text does not say which point is the apex — `AB = 4, SA = 3` fits apex S (V = 16/3) and apex B (another volume), checked in `oracle.py` `ambiguity_witness` — so binding them would let the program's labelling decide. 9 are served correctly, 3 are served although their label refuses (`square/N5_apex_over_vertex` 3, `square/R2_N9_contradiction_program_fits_lengths` 16, `square/W5_C_chain_without_value` 16/3), 9 refused. Options (architecture decision): (a) extend the zone to them and refuse as `labelling not fixed by the text` — 9 correct-by-convention answers become refusals; (b) a labelling check in the gate: every injective map of the named points onto the bound solid that satisfies the text must give the same answer — serve only then; (c) keep.
- **LOCAL (2026-10-09, after the §24 fix):** the 21 rows that name points without coordinates are identical on `main` and on the branch; the three served against their label are reproduced and wrong on the text's own data — `square/N5_apex_over_vertex` (a = 4, h = 3 ⇒ SA = √17; served 3), `square/R2_N9_contradiction_program_fits_lengths` (regular ⇒ SA = SB, text says SA = 3, SB = 5; served 16), `square/W5_C_chain_without_value` (SA = SB = SC = SD with no value ⇒ height undetermined; served 16/3).
 **Option (b) studied (unnamed-pyramid-vertex-binding, 2026-10-09, branch `fix/unnamed-pyramid-vertex-binding`, no product change ⇒ `ARCHITECTURE_DECISION_REQUIRED`):** independent labels + oracle for the 21 rows (`runs/unnamed-pyramid-vertex-binding/labels.json`, `oracle.py`: every injective labelling, linear in b², h²): 8 determined by the text (S5 √17, S7 16, R2_S9 16/3, P9 9/2, P11 3 servable; N4, N5, N6 program defects), 8 truly ambiguous (e.g. R2_L1: AB side or diagonal), 4 source contradictions (incl. R2_N9), 1 missing (W5_C). A checker built only from the product reader + T7/T8 per labelling matches the oracle on 3/21 and refuses all 5 determined rows (`diagnostics/template_per_labelling_a7c56942.log`): reaching the oracle needs a parametric regular-pyramid model in the gate (second geometry model) — decision between (A) refuse all 21 (~5 lines; 5 determined rows refused), (B) port the oracle's model (~150–200 lines; serves the 5), (C) keep (3 wrong answers stay): `runs/unnamed-pyramid-vertex-binding/report.md` §3.
 **Safety mitigation done — policy A (user decision, final; unnamed-pyramid-vertex-binding, branch `fix/unnamed-pyramid-vertex-binding`, `5669292`; LOCAL verified: C1 probe re-run on `a7c56942` and the branch reproduces Cloud's logs byte for byte; 21/21 refused, 12 served → refused, 9 refused → refused with unchanged stage/reason; the 5 text-determined answers (S5 √17, S7 16, R2_S9 16/3, P9 9/2, P11 3) re-derived by hand — refused as a capability limit; candidate `b13a3ef1…` frozen at `39b0fb4a`, T3 PASS; on `main` since `32705882`):** every unnamed regular pyramid that §24 cannot bind is now inside the refusal zone and refused by the gate (amendment §25, `ASSUMPTION_INVARIANCE_UNPROVEN`): the 21 rows give 12 served → refused (incl. the 3 served against their label: N5, R2_N9, W5_C) and 9 kept refused; no wrong answer is served for these texts any more. **Not supported (capability limit, not a mathematical verdict):** 5 of the 21 are determined by the text (S5 √17, S7 16, R2_S9 16/3, P9 9/2, P11 3 — `labels.json`) and are refused under policy A. **Deferred:** option B (parametric regular-pyramid model in the gate, acceptance = this run's `labels.json` + `oracle.py`) — an optional capability enhancement. Status stays OPEN only for that capability; the safety hole is closed.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** user decision recorded 2026-10-09: option (b) — in a SEPARATE Cloud run after the §24 fix is integrated: check every finite, justified assignment of the text's named points to positions of the bound solid; serve only if every valid assignment satisfies the text and gives the same answer; the program's naming is never source data; equal answers alone are not proof of correct geometry; no general constraint solver without new approval
- **default_switch_blocker:** NO

### ISSUE-ARCH-OBLIQUE-PRISM-FOOT-VOCABULARY
- **description:** G04 is served only when the problem states `T F ⊥ (base)` with F a NAMED base vertex (`A'B vuông góc với (ABC)`). The common textbook forms are refused: the foot of the lateral height is a midpoint/centroid/centre (`hình chiếu vuông góc của A' lên (ABC) là trung điểm H của BC`), the projection is phrased `hình chiếu … là (điểm) B`, or the obliquity is an angle (`cạnh bên tạo với đáy góc 60°`).
- **evidence:** `docs/evaluation/geometry/runs/oblique-prism/labels.json` rows ON03, ON08 (refused on both routes); `tests/geometry/test_oblique_prism.py`.
- **impact:** Correct refusals, but the served G04 domain is narrow. Missing links, by layer: (1) `RequestContract`/`RELATION_KINDS` has no structured `midpoint`/`centroid` relation for the foot (model-surface change ⇒ schema export, prompt line, live measurement, cache decision); (2) `shape_constraint` does not read the `hình chiếu … là F` phrase as `line_perp_plane`; (3) angle-defined heights are usually irrational (ℚ³ layout) — needs the affine chart of exact-dimensions or stays out of scope.
- **scope:** `semantic_program/structured_relations.py`, `analyze_contract.py`, `shape_constraint.py`, `assumption_gate.py` (T9), `geometry_compiler/compiler.py`.
- **status:** OPEN
- **owner_class:** ARCHITECTURE
- **suggested_wave:** next G04 slice (user decision: contract extension needs a live budget)
- **default_switch_blocker:** NO

### ISSUE-ARCH-LLM-VECTOR-ASSIGN-NARRATION
- **description:** On the LLM route an `assign v = vector_from_points(P, Q)` is narrated by the shared interpreter fallback as `"Ghi nhận giá trị vừa tính được: Vec3(x=Fraction(…), …)."` — a Python repr in a learner-facing step text. The oblique-prism run fixed it for compiler programs only (`interpreter.py`, `_compiler_geometry`), so that LLM_ONLY envelopes stay byte-identical without a cache bump.
- **evidence:** `backend/app/simulation/semantic_program/interpreter.py` (fallback narration of `AssignStmt`); `tests/geometry/test_oblique_prism.py::test_buoc_dung_ke_bang_ky_hieu_khong_in_repr` (compiler side).
- **impact:** A served LLM program that builds a vector shows the repr in «Các bước dựng».
- **scope:** `semantic_program/interpreter.py`; `CACHE_VERSION` (served envelope content changes ⇒ bump, precedent 103/112).
- **status:** RESOLVED (2026-11-07, run `hybrid-backend-reliability`). After the cutover the same fallback reached Hybrid `/4`
  (no compiler program exists, so the `_compiler_geometry` gate never applied): the HTTP replay of every stored `/2` payload
  found 24 `config.frames`/`view_steps` narrations printing `Circle3(…)`, `Plane3(…)`, `Line3(…)` across 15 served problems.
  The generic `assign` narration now names any value whose DECLARED type is geometric (`MO_TA_KIEU`) and keeps scalar
  values (`9/2`, `4π`, `2π√3`); locked by `backend/tests/geometry/test_step_narration_no_kernel_repr.py`. No
  `CACHE_VERSION` bump: the field is not rendered by the current workspace (`AxoWorkspaceV62` receives `scene3d` only) and
  scene, answers and certificates are byte-identical — reasons in the run report. Original status: OPEN.

### ISSUE-ARCH-CONFIG-NARRATION-CHART-COORDINATES
- **description:** The `config.frames`/`view_steps` narration of a served `/4` envelope still prints canonical-chart
  coordinates for point constructions (`"Dựng điểm = (1, 0, 0)."`, circumscribed-sphere programs) — the layout chart, not
  learner geometry, and no point name.
- **evidence:** run `hybrid-backend-reliability` (HTTP replay); `semantic_program/interpreter.py` construct-point narration.
- **impact:** none in the current UI: a valid `scene3d` renders through `AxoWorkspaceV62`, which does not read `config`
  (step text comes from `scene3d.formation`). Visible only to a consumer of the raw `config`.
- **scope:** interpreter narration of `construct_point`; same fallback family as `ISSUE-ARCH-LLM-VECTOR-ASSIGN-NARRATION`.
- **status:** OPEN (P3)
- **owner_class:** ARCHITECTURE
- **default_switch_blocker:** NO

### ISSUE-OPS-VISION-TRANSPORT-KEY-IN-URL
- **description:** `app/ai/gemini.py::call_gemini` (only caller: `/api/image/extract`) sends the API key as the `?key=` query
  parameter; the Hybrid transport sends it in the `x-goog-api-key` header. A URL is what httpx's INFO request log line and
  any logged request URL carry.
- **evidence:** `gemini.py` `url = …:generateContent?key={api_key}`; `app` configures no logging, so the httpx INFO line
  reaches no handler by default and the raised `RuntimeError` texts carry status/body, not the URL (latent, not observed).
- **impact:** key exposure only if a deployment enables INFO logging for `httpx` or logs request URLs.
- **scope:** move the key to the header in `call_gemini`; check `test_image_extract_api.py` / gemini transport tests.
- **status:** RESOLVED (2026-11-07, run `gemini-credential-transport`): the key travels only as `x-goog-api-key`; the
  httpx INFO line was shown to carry it before the fix (fake key); locked by `tests/test_gemini.py` (real
  `httpx.AsyncClient` over `MockTransport`: header, clean URL/body/log, retries, 400/401/403/429/500, sanitized network
  error) and `test_image_extract_api.py::test_doc_anh_qua_transport_that_khoa_chi_trong_header`. Original status: OPEN (P3).
- **owner_class:** OPS
- **default_switch_blocker:** NO
- **owner_class:** ARCHITECTURE
- **suggested_wave:** next change that already bumps `CACHE_VERSION`
- **default_switch_blocker:** NO

### ISSUE-ARCH-SOURCE-LENGTH-UNLABELLED-PHRASE
- **description:** A labelled length the source reader does not recognise (*"AB dài 5 cm"*) binds no segment, so the number falls under the standalone-value rule and a program may declare a different segment (`AC = 5`) as GIVEN without any gate objecting.
- **evidence:** `docs/evaluation/geometry/runs/w13-geometry-preregistration/diagnostics/SOURCE_GROUNDING_PHRASING_PROBE.json` row `standalone_wrong_segment` (offline, 0 model calls); inventory item NA-57.
- **impact:** A GIVEN value can be attached to the wrong segment; the figure and the answer can be wrong while every gate is green.
- **scope:** `backend/app/simulation/semantic_program/segment_relation.py`, `grounding_gate.py` (one length reader).
- **status:** RESOLVED (w14, `2f2c97b2`; `CACHE_VERSION` 105 → 106 in `733435ac`, served → rejected) — one closed connector vocabulary `segment_relation._NOI_DO_DAI` (`=`, `bằng`, `dài`, `có độ dài`) for the length reader and the GIVEN-evidence labeler (`nhan_doan_truoc`; `_NHAN_TRUOC` and `_DO_DAI_CO` deleted). The w13 probe rerun differs in exactly the two registered rows (`docs/evaluation/geometry/runs/w14-generic-formation-assumption/diagnostics/SOURCE_GROUNDING_PHRASING_PROBE_W14.json`); `"cạnh AB có độ dài 5"` with `AC = 5` is refused (`tests/geometry/test_source_length_reader.py`). No fuzzy matching: `"AB dài hơn 5"` stays unread.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** `W14_GENERIC_FORMATION_AND_ASSUMPTION_FOUNDATION` (Track C)
- **default_switch_blocker:** NO
- **acceptance:** `XY dài v [unit]` is read as a labelled length; the probe row is refused and every other probe row keeps its result.
- **verify:** `cd backend && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe ../docs/evaluation/geometry/runs/w13-geometry-preregistration/diagnostics/source_grounding_probe.py <new-output.json>` and compare its rows with the w13 file (the probe refuses to overwrite an existing result).

### ISSUE-OPS-TEST-EXTERNAL-EVIDENCE-PATH
- **description:** `test_raw_response_identity_reproduced` asserts that `D:/tmp/live_retry_evidence/PRISM_SCHEMA_LIVE_P01_raw_response.json` exists. The file lives outside git and the test has no marker or skip, so it runs in the default pytest and in T3.
- **evidence:** `backend/tests/geometry/test_evidence_identity_reconciliation.py:97-107`; inventory item NA-05.
- **impact:** T3 passes only on the machine that holds that directory; a clean checkout fails for a reason unrelated to the product. The raw model output cannot be committed (AGENTS.md §4).
- **scope:** Backend test environment only.
- **status:** RESOLVED (w14, `0daa6354`) — the test carries the opt-in marker `external_evidence` (deselected by default in `backend/pytest.ini`) and reads `ALGOSIM_LIVE_RETRY_EVIDENCE_DIR`, failing with `NOT_PORTABLE_EXTERNAL_EVIDENCE` when it is unset; `tests/test_test_portability.py` (AST) forbids absolute paths outside opt-in tests.
- **owner_class:** TEST HARNESS
- **suggested_wave:** backlog item 1 of the W13 preregistration
- **default_switch_blocker:** NO
- **acceptance:** the check sits behind an opt-in marker and reports `NOT_PORTABLE_EXTERNAL_EVIDENCE` when the file is absent; the default suite never reads a path outside the repository.
- **verify:** `cd backend && .venv/Scripts/python.exe -m pytest tests/geometry/test_evidence_identity_reconciliation.py -q` on a checkout without `D:/tmp/live_retry_evidence`.

### ISSUE-ARCH-PROMPT-OBLIQUE-SECTION-STALE
- **description:** The production geometry synthesis prompt (`program_skill_for` → `geometry_program_generator.md`) still tells the model that an oblique plane through a cylinder or cone "cannot be expressed", while the IR has `intersect_plane_curved_ellipse` (cylinder 2026-09-07, cone 2026-09-08) and the grammar card sent with the prompt lists it.
- **evidence:** `backend/app/ai/skills/geometry_program_generator.md:85-86`; `backend/app/simulation/semantic_program/ir_static_check.py` (`_CHU_KY`); inventory item NA-52.
- **impact:** Contradictory model-facing guidance. The final acceptance still served both ellipse cases, so the card wins today; the contradiction can cost repairs on other problems.
- **scope:** Model-facing surface (prompt hash ⇒ `CACHE_VERSION` decision and re-measurement).
- **status:** OPEN
- **owner_class:** ARCHITECTURE
- **suggested_wave:** a wave allowed to change the model surface (backlog item 2)
- **default_switch_blocker:** NO
- **acceptance:** the prompt states the oblique-section capability and its closure (ellipse only; parabola/hyperbola refused) consistently with the card; the surface change is measured.
- **verify:** `grep -n "xiên" backend/app/ai/skills/geometry_program_generator.md` and the prompt fingerprint in `runtime_doctor.py`.

### ISSUE-ARCH-EXACT-PLACEMENT-FEASIBILITY
- **description:** Points live in Q³ only. A figure without a rational placement (an equilateral triangle in a coordinate plane needs √3; a regular pyramid given by base and lateral edge usually needs an irrational height) cannot be built exactly, and there is no stable refusal code for it. `geometry/exact.py::hf` turns a JSON float into `Fraction(x).limit_denominator(10**9)` while its docstring says floats keep their exact binary value, so approximate decimal coordinates enter the exact kernel looking exact.
- **evidence:** `backend/app/simulation/geometry/exact.py:71-93`; inventory items NA-42, NA-54; matrix v2 groups G01–G04.
- **impact:** Regular solids and angle-defined oblique solids are not exactly constructible; whether approximate coordinates are ever served is NOT_MEASURED.
- **scope:** `backend/app/simulation/geometry/` (kernel boundary), grounding of coordinates.
- **status:** OPEN
- **owner_class:** ARCHITECTURE
- **suggested_wave:** backlog item 3 (measure first with a 0-call probe)
- **default_switch_blocker:** NO
- **acceptance:** a deterministic placement-feasibility check with a stable refusal code; the float policy is either a refusal or a stated contract; the docstring matches the code.
- **verify:** the probe named in the W13 preregistration §7.

### ISSUE-DOCS-STALE-CAPABILITY-CLAIMS
- **description:** Living docs still state retired capability absolutes: "8 expressions · 6 statements · 5 measures" and `CURVED_GEOMETRY_SUPPORT = NONE` (CURRENT_STATE §3), curved and non-convex solids as deliberate gaps (CURRENT_STATE §4), "convex polyhedra only, no curved surfaces" (README §9–10), non-convex out of scope (THESIS_ARCHITECTURE §A/§J).
- **evidence:** inventory item NA-53; sync-locked identity row of CURRENT_STATE (11 · 9 · 7); `backend/app/simulation/product_capability.py`.
- **impact:** A reader of the "current" sections learns the opposite of the code.
- **scope:** `docs/CURRENT_STATE.md`, `README.md`, `docs/research/thesis/THESIS_ARCHITECTURE.md`.
- **status:** PARTIAL — W13 added correction banners to CURRENT_STATE §3/§4; README and THESIS_ARCHITECTURE are not edited yet.
- **owner_class:** DOCS
- **suggested_wave:** documentation wave (backlog item 8)
- **default_switch_blocker:** NO
- **acceptance:** no living doc states a capability list that differs from `runtime_identity()` / `product_capability.py`; lists link to the authority instead of copying it.
- **verify:** `grep -n "CURVED_GEOMETRY_SUPPORT\|LỒI" README.md docs/CURRENT_STATE.md docs/research/thesis/THESIS_ARCHITECTURE.md`

### ISSUE-OPS-FRONTEND-TESTS-SPACE-PATH
- **description:** 11 frontend test files build repository paths from `new URL(..., import.meta.url).pathname`, which keeps `%20`; from a worktree path containing a space they fail with ENOENT (and `spawnSync git` with a bad cwd).
- **evidence:** `docs/evaluation/geometry/runs/w09-verify-cleanup/diagnostics/logs/T3_FULL_GATE_SPACED_PATH_fe3eccee.log` (vitest 23 failed / 860).
- **impact:** Authoritative runs must use a path without spaces; `full-gate.mjs` itself is space-safe (`repoRootOf`).
- **scope:** Frontend test path resolution only.
- **status:** RESOLVED (w10, `1eca93d7` + `c7fee8f8`) — 12 test files and the two scripts they import (`evidence.mjs`, `certify-sweep-w12.mjs`) use `fileURLToPath`/`URL`; a guard in `src/test-tiers.test.ts` follows test imports transitively and forbids the old pattern (red on 12 files, then on the 2 scripts, before the fixes). T3 from `D:/tmp/w10 space/algo-sim` at `40ce889f`: `FULL_PRODUCT_GATE_PASS`. Evidence: `docs/evaluation/geometry/runs/w10-pedagogical-playback/diagnostics/logs/T3_FULL_GATE_SPACED_40ce889f.log`. Residual (hand-run browser scripts): `ISSUE-OPS-BROWSER-SCRIPTS-SPACE-PATH`
- **owner_class:** TEST HARNESS
- **suggested_wave:** after human visual review
- **default_switch_blocker:** NO
- **acceptance:** every test resolves paths with `fileURLToPath`; `npm run test:full` passes from a detached worktree whose path contains a space.
- **verify:** `git worktree add --detach "<tmp with space>" HEAD` then `cd "<tmp with space>/frontend" && npm ci --offline && npm run test:full`

### ISSUE-OPS-BROWSER-SCRIPTS-SPACE-PATH
- **description:** Hand-run browser scripts in `frontend/scripts/` still build paths from `new URL(...).pathname`, which keeps `%20`. After `repo-cleanup` (Informatics scripts removed) the remaining ones are geometry tools: `accept-live-classroom`, `accept-product-scope`, `certify-product-ui-rendering`, `certify-scene3d-hidden-lines`, `certify-scene3d-visual-fidelity`, `replay-cuboid-cube-browser`, `replay-rectangular-pyramid-browser`, five `spot-check-*`.
- **evidence:** `grep -n "\.pathname" frontend/scripts/*.mjs` (w10); the test graph itself is clean (`src/test-tiers.test.ts` guard).
- **impact:** Those scripts fail when run by hand from a checkout whose path contains a space; no gate or test depends on them.
- **scope:** Hand-run browser tooling only.
- **status:** OPEN
- **owner_class:** TEST HARNESS
- **suggested_wave:** after human visual review
- **default_switch_blocker:** NO
- **acceptance:** every script under `frontend/scripts/` resolves paths with `fileURLToPath`; the guard is extended from the test import graph to the whole directory.
- **verify:** `grep -c "\.pathname\.replace" frontend/scripts/*.mjs` = 0

### ISSUE-EVAL-ORBIT-EVIDENCE-INTERMITTENT
- **description:** The browser orbit evidence can abort with `ORBIT_EVIDENCE_TIMEOUT` when point labels are still at their unprojected positions; the immediate rerun at the same commit passes.
- **evidence:** `docs/evaluation/geometry/runs/w09-verify-cleanup/diagnostics/logs/BROWSER_ATTEMPT1_ORBIT_TIMEOUT_defb77ed.log`, `diagnostics/MEASUREMENT_ATTEMPTS.json`.
- **impact:** An authoritative run may need a second attempt; every attempt is recorded, none is hidden.
- **scope:** Browser evidence harness (label readiness before orbit).
- **status:** RESOLVED (w10) — root causes named: fixed pixel drags could end at a view that changes no hidden edge (the gate then waited for something that never came), and clicks/drags acted blind (a click under the sticky navigation bar opened the sign-in overlay). Now the orbit is PLANNED from the product's own view metrics (`planOrbit`: keeps depth AND changes the predicted hidden set), readiness is condition-based (camera settle within tolerance → gesture → hidden set changed) with transitions and timeout reasons recorded, and `trustedClick`/`trustedOrbit` verify the target is uncovered (`5e6e1583`, `40ce889f`). Authoritative run `40ce889f`: suite orbit 12/12 with the planned gesture passing first time 12/12; learner runner 60/60 orbit laps (5 per family × viewport). Evidence: `docs/evaluation/geometry/runs/w10-pedagogical-playback/`
- **owner_class:** EVALUATION
- **suggested_wave:** after human visual review
- **default_switch_blocker:** NO
- **acceptance:** root cause named; 5 consecutive authoritative runs without an orbit abort.
- **verify:** `node frontend/scripts/compiler-scene-replay.mjs --suite frontend/scripts/generic-tier-a-scenarios.json --fixture-root <inputs> --ra <out>` (x5)

### ISSUE-EVAL-CDP-SEND-NO-TIMEOUT
- **description:** `BrowserSession._send` (`frontend/scripts/browser-runner.mjs`) returns a promise with no deadline, and pending requests are never rejected when the DevTools socket closes or errors. One DevTools request whose response never arrives stalls a browser run forever instead of failing it with a reason.
- **evidence:** w12 attempt PLAYBACK-2a (`docs/evaluation/geometry/runs/w12-pedagogical-grounding-closure/diagnostics/logs/PLAYBACK_attempt1_HANG_7b039621.log`, `diagnostics/MEASUREMENT_ATTEMPTS.json`): the learner runner wrote all nine captures of cuboid/desktop, then printed nothing for about 20 minutes in an orbit lap; a separate DevTools probe of the same page answered at once (render loop running, "Bước 5/5", nothing selected). The rerun at the same commit passed 12/12 under a `timeout` watchdog.
- **impact:** A stalled run produces no verdict and has to be found and killed by hand; until then authoritative browser runs need an external watchdog.
- **scope:** Browser evidence harness (`browser-runner.mjs`, used by the suite and the playback runner).
- **status:** OPEN — found in w12; the harness was not changed in that wave (a deadline turns a hang into a failure, not into a pass).
- **owner_class:** TEST HARNESS
- **suggested_wave:** after human visual review
- **default_switch_blocker:** NO
- **acceptance:** every `_send` has a deadline and pending requests are rejected on socket close/error; a run fails with a named reason instead of hanging.
- **verify:** a node test that drops one DevTools response and expects a rejection within the deadline.

### ISSUE-EVAL-OCCLUSION-TERMINAL-CAMERA-IDENTITY
- **description:** Fixed-camera evidence đang băm snapshot trước khi OrbitControls damping đạt terminal state; 2 cases (`triangular_prism`, `cube`) lệch frozen identity.
- **evidence:** `docs/evaluation/geometry/runs/20260928-cross-family-hidden-line-occlusion-oracle-and-formation-repair/results/VERIFICATION_SUMMARY.json` (`FROZEN_CAMERA_IDENTITY_MISMATCH`).
- **impact:** Frozen human expected sets không thể được dùng làm authority cho hai case cho tới khi terminal camera được canonicalize và đăng ký bằng commit test-only riêng.
- **scope:** Browser evidence harness / camera snapshot registration.
- **status:** RESOLVED (w09, 7b8528a9 + fe3eccee) — verified preimages of the registered hashes + projection equivalence ≤ 0.5 px; 3 EXACT, 3 CANONICAL_EQUIVALENT; registry byte-identical. Evidence: `docs/evaluation/geometry/runs/w09-verify-cleanup/`
- **owner_class:** EVALUATION / VISUALIZATION
- **suggested_wave:** `VERIFICATION_CLEANUP_AFTER_OCCLUSION_REPAIR`
- **default_switch_blocker:** NO
- **acceptance:** Camera hash lấy sau khi damping dừng (float canonicalized); 0 `FROZEN_CAMERA_IDENTITY_MISMATCH` trên sáu family trong một run mới, registry đóng băng không bị sửa bởi product/oracle.
- **verify:** `cd frontend && node scripts/compiler-scene-suite.mjs` rồi `backend/.venv/Scripts/python.exe backend/scripts/measure_scene3d_occlusion.py` (run mới theo `docs/evaluation/RUN_NAMING.md`)

### ISSUE-EVAL-OCCLUSION-IMMUTABLE-AFTER-SETTLE
- **description:** Mobile immutable-frame gate bắt đầu trước khi camera thực sự settled, nên 5 families ghi nhận recomputation trong 120 frame được coi là immutable.
- **evidence:** Cùng `VERIFICATION_SUMMARY.json`, mobile `immutable_120_frames` failures.
- **impact:** Performance evidence chưa sạch dù product classifier correctness đã khớp oracle.
- **scope:** Browser/performance gate scheduling.
- **status:** RESOLVED (w09, 7b8528a9 + 91d3e9c3) — root cause was also in the product: the classifier keyed on raw floats while idle damping rewrote the pose every mobile frame; canonical camera key, settle gate, and zeroed window counters. 12/12 windows, 0 recomputes. Evidence: `docs/evaluation/geometry/runs/w09-verify-cleanup/`
- **owner_class:** EVALUATION / PERFORMANCE
- **suggested_wave:** `VERIFICATION_CLEANUP_AFTER_OCCLUSION_REPAIR`
- **default_switch_blocker:** NO
- **acceptance:** Cửa sổ 120 frame chỉ bắt đầu sau khi camera settled; mobile `immutable_120_frames` PASS 6/6 family, fault gate vẫn đỏ khi tiêm recomputation.
- **verify:** `cd frontend && npx vitest run src/simulations/domains/geometry/scene3d-occlusion-gates.test.ts && node scripts/compiler-scene-suite.mjs`

### ISSUE-EVAL-FRONTEND-BOUNDARY-GUARD-FALSE-POSITIVE
- **description:** Legacy frontend whole-source regex cấm chuỗi `boundary` quá rộng và bắt nhầm field hợp lệ `boundary_edge_ids`.
- **evidence:** Frontend full result 904 pass, 1 fail trong correction report 2026-09-28.
- **impact:** Full frontend gate đỏ dù failure hiện được chẩn đoán là guard defect; phải thay bằng assertion đúng ranh giới trước khi gọi sạch.
- **scope:** Frontend architecture/source guard test only.
- **status:** RESOLVED (w09, 1f151f8d) — assertion on declared field names; frontend full 906/0. Evidence: `docs/evaluation/geometry/runs/w09-verify-cleanup/`
- **owner_class:** TEST HARNESS
- **suggested_wave:** `VERIFICATION_CLEANUP_AFTER_OCCLUSION_REPAIR`
- **default_switch_blocker:** NO
- **acceptance:** Regex `/boundary|corners|extent/` tại `frontend/src/simulations/domains/geometry/scene3d.test.tsx` thay bằng assertion cấm đúng field cũ nhưng cho `boundary_edge_ids`; guard vẫn đỏ khi tiêm field bị cấm; frontend full 0 fail.
- **verify:** `cd frontend && npx vitest run src/simulations/domains/geometry/scene3d.test.tsx && npm test`

### ISSUE-EVAL-BACKEND-35-FAILURES-UNCLASSIFIED
- **description:** 35 backend full-suite failures chưa được phân loại riêng thành intended golden update, stale candidate/report guard, harness/environment defect hoặc real product regression.
- **evidence:** Backend full result 6268 pass, 35 fail, 1 skip, 1 deselect trong correction report 2026-09-28.
- **impact:** Không được suy tất cả là stale test hoặc tất cả là product regression; verification vẫn đỏ cho tới khi từng failure có classification và rerun evidence.
- **scope:** Backend full regression triage.
- **status:** RESOLVED (w09) — fresh reproduction 31 (main) + 3 (detached-only) = 34, each reconciled; 28 were a REAL_PRODUCT_REGRESSION (raw kernel objects in scene3d.events, HTTP 500 at the cache write), fixed in f337323f. The 35th of the prior count was never itemized: NOT_RECOVERABLE. Evidence: `docs/evaluation/geometry/runs/w09-verify-cleanup/`results/BACKEND_FAILURE_RECONCILIATION.json
- **owner_class:** EVALUATION / TEST HARNESS / PRODUCT
- **suggested_wave:** `VERIFICATION_CLEANUP_AFTER_OCCLUSION_REPAIR`
- **default_switch_blocker:** NO
- **acceptance:** Mỗi failure có một nhãn (golden update có chủ đích · stale guard · harness/env · product regression) kèm rerun; không đổi golden/hash khi chưa có classification.
- **verify:** `cd backend && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -m pytest -q -rf`

### ISSUE-OPS-FULL-GATE-PYTHON-ENV-RESOLUTION
- **description:** Full-gate runner chưa resolve Python interpreter/environment một cách độc lập khi chạy trong detached worktree.
- **evidence:** Handoff và verification summary của run occlusion 2026-09-28.
- **impact:** Authoritative clean-worktree verification có thể thất bại do environment path thay vì product state.
- **scope:** Full-gate runner / detached-worktree environment discovery.
- **status:** RESOLVED (w09, 1d1397fa + defb77ed) — resolvePython with structured failure; detached T3 FULL_PRODUCT_GATE_PASS with main_worktree_venv. Evidence: `docs/evaluation/geometry/runs/w09-verify-cleanup/`
- **owner_class:** OPERATIONS / TEST HARNESS
- **suggested_wave:** `VERIFICATION_CLEANUP_AFTER_OCCLUSION_REPAIR`
- **default_switch_blocker:** NO
- **acceptance:** `full-gate.mjs` chạy trong detached worktree sạch mà tìm được interpreter backend có khai báo (không ngầm dựa vào `.venv` của cây chính), ghi đường dẫn interpreter vào artifact.
- **verify:** `git worktree add --detach <tmp> HEAD` rồi `cd <tmp>/frontend && npm run test:full`

### ISSUE-ARCH-COMPILER-COVERAGE-NARROW
- **description:** Primitive compiler hiện tại chỉ hỗ trợ một họ bài toán đơn lẻ là tính thể tích khối chóp có đáy tam giác vuông (`right_triangle_base_pyramid_volume`).
- **evidence:** `backend/app/simulation/compiler/primitive_compiler.py`, báo cáo `docs/evaluation/reports/GEOMETRY_FACT_GRAPH_AND_PRIMITIVE_COMPILER_VERTICAL_SLICE.md`.
- **impact:** Hệ thống chưa thể biên dịch tất định các họ hình học không gian phổ biến khác trong chương trình THPT.
- **scope:** `backend/app/simulation/compiler/` (HISTORICAL_REMOVED)
- **status:** SUPERSEDED_BY_HYBRID_CUTOVER (2026-11-04; original status `OPEN` preserved for history)
- **cutover_audit (2026-11-04):** Compiler C (`app/simulation/geometry_compiler/*`) and `LLM_ONLY` (`app/ai/pipeline.py`) were retired in `FINAL_HYBRID_ARCHITECTURE_CUTOVER` (`docs/evaluation/geometry/runs/hybrid-master-backend-replacement/ALGOSIM_HYBRID_CUTOVER_FINAL_REPORT.md`); `POST /api/analyze` now runs Hybrid `/4` (`TypedFactNext /2` → `Source Gate` → `Planner /26` → `Registry /33` → `Exact Kernel /24` → `Adapter /4`). Remaining Hybrid capability/validation boundaries (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`) are tracked separately.
- **w13_audit:** the description and paths are stale at `bf5a7907` — the package is `backend/app/simulation/geometry_compiler/` and `compiler.py:41-53` supports six families (right-triangle pyramid and prism, rectangular pyramid, cuboid, cube, right square prism). What remains narrow is listed by layer in `docs/architecture/geometry_capability_matrix_v2.json` (`L08 compiler_rule`) and in `ISSUE-ARCH-FORMATION-PER-FAMILY-SEQUENCE`.
- **oblique-prism (2026-10-09):** seventh family `oblique_prism_volume` (G04: right-triangle/rectangle/square base, foot of a lateral height at a named base vertex, rational height) — `docs/evaluation/geometry/runs/oblique-prism/`. Still narrow: foot at a midpoint/centroid and angle-defined obliquity are refused (`ISSUE-ARCH-OBLIQUE-PRISM-FOOT-VOCABULARY`).
- **general-polygon-base (2026-10-09):** families `polygon_base_pyramid_volume` / `polygon_base_right_prism_volume` (G05: convex base fixed by k − 2 consecutive right angles — right trapezoid, right triangle with the apex edge at any vertex, n-gons). Still narrow: `ISSUE-ARCH-G05-REMAINING-BASES`.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** P1 (Primitive Compiler Expansion — historical)
- **default_switch_blocker:** NO (retired in Hybrid `/4` cutover)

### ISSUE-ARCH-NO-COMPILER-FIRST-ROUTING
- **description:** Cổng định tuyến compiler-first trong pipeline chính chưa được xây dựng; hệ thống hiện tại vẫn đi qua LLM synthesis mặc định.
- **evidence:** `backend/app/ai/pipeline.py`, cờ `DEFAULT_MODE = LLM_ONLY`.
- **impact:** Người dùng chưa được hưởng lợi từ tốc độ và tính tất định của compiler trong luồng chạy thực tế.
- **scope:** `backend/app/ai/pipeline.py` (HISTORICAL_REMOVED)
- **status:** SUPERSEDED_BY_HYBRID_CUTOVER (2026-11-04; original status `OPEN` preserved for history)
- **cutover_audit (2026-11-04):** `POST /api/analyze` routes exclusively through Hybrid `/4` (`HYBRID_ROUTE_MODE = live` default, `staging-replay` for dev/test); `pipeline.py`, `DEFAULT_MODE = LLM_ONLY`, and `GEOMETRY_COMPILER_MODE` have been deleted.
- **cfr_audit:** (2026-10-05, `cuboid-final-review`) the description is stale: the routing gate exists and is wired opt-in — `backend/app/simulation/geometry_compiler/routing.py::quyet_dinh_dinh_tuyen`, called from `backend/app/ai/pipeline.py` after analyze; the compiler runs only with `GEOMETRY_COMPILER_MODE=DETERMINISTIC_FIRST`, the default `LLM_ONLY` returns `DISABLED`. What stays open is the default switch itself (`MIGRATION_CHECKLIST.md` GATE-11 audit line); the status is left to the migration wave.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** P5 (Migration — historical)
- **default_switch_blocker:** NO (retired in Hybrid `/4` cutover)

### ISSUE-ARCH-NO-FALLBACK-MECHANISM
- **description:** Chưa có cơ chế chuyển giao tự động và an toàn từ compiler sang LLM synthesis khi bài toán nằm ngoài tập primitive được hỗ trợ.
- **evidence:** `backend/app/simulation/compiler/` chưa có module router/fallback adapter.
- **impact:** Nếu bật compiler-first mà gặp bài toán không thuộc diện hỗ trợ thì hệ thống sẽ dừng thay vì fallback.
- **scope:** `backend/app/ai/pipeline.py` (HISTORICAL_REMOVED)
- **status:** SUPERSEDED_BY_HYBRID_CUTOVER (2026-11-04; original status `OPEN` preserved for history)
- **cutover_audit (2026-11-04):** By architectural rule, Hybrid `/4` enforces strict fail-closed refusal (`capability_gap` / `insufficient_specification` / `geometry_generation_failed` / `route-d-clarification/1` / HTTP `502`/`503`/`504` `INFRASTRUCTURE_FAILURE`) with **zero fallback** to per-problem LLM synthesis (`LLM_ONLY` execution removed).
- **cfr_audit:** (2026-10-05, `cuboid-final-review`) the evidence path is stale (the package is `backend/app/simulation/geometry_compiler/`) and so is the description: `routing.py` returns `FALLBACK_TO_LLM` for `UNSUPPORTED` (unit test `backend/tests/geometry/test_geometry_primitive_compiler.py::test_AD_unsupported_tra_fallback_cho_caller_chu_khong_tu_gui`) and `pipeline.py` sends every decision other than `USE_COMPILER`/`REFUSE` on to `stage_semantic_program`. No test drives that fallback branch through `run_pipeline` yet (`MIGRATION_CHECKLIST.md` GATE-12 audit line); the status is left to the migration wave.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** P5 (Migration — historical)
- **default_switch_blocker:** NO (retired in Hybrid `/4` cutover)

### ISSUE-ARCH-NO-CANARY-OR-ROLLBACK
- **description:** Chưa có cơ chế phân luồng canary để thử nghiệm tỉ lệ nhỏ trên production và chưa có kịch bản rollback tức thì khi gặp lỗi biên dịch.
- **evidence:** Chưa có middleware/routing layer hỗ trợ canary splitting trong `backend/app/main.py`.
- **impact:** Rủi ro gián đoạn dịch vụ khi kích hoạt tính năng mới trên toàn hệ thống.
- **scope:** `backend/app/`
- **status:** OPEN (canary traffic splitting / automated circuit breaker not implemented; architectural rollback defined via Git/deployment tag)
- **cutover_audit (2026-11-04):** `LLM_ONLY` execution was removed in `FINAL_HYBRID_ARCHITECTURE_CUTOVER`, so `HYBRID_ROUTE_MODE=off` returns HTTP `503 INVALID_HYBRID_ROUTE_MODE` (not an in-process legacy rollback); `ALLOW_LIVE_AI=0` provides an emergency live-provider stop (`503 LIVE_AI_DISABLED`), and full architectural rollback is Git/deployment version rollback to tag `pre-hybrid-cutover-f986e897` (`PRODUCTION_DEPLOYMENT_VERIFIED = NO`).
- **owner_class:** OPERATIONS / ARCHITECTURE
- **suggested_wave:** P5 (Migration)
- **default_switch_blocker:** NO (default cutover executed by Owner directive on 2026-11-04)

### ISSUE-ARCH-NO-SPATIAL-LAYOUT-SOLVER
- **description:** Chưa có bộ giải bố cục không gian 3D tự động; tọa độ các điểm hiện do các bước dựng hình cơ sở xác định cục bộ, có thể gây mất cân đối thị giác ở các góc phức tạp.
- **evidence:** `backend/app/simulation/` thiếu solver tối ưu hóa ràng buộc tọa độ toàn cục.
- **impact:** Một số hình vẽ phức tạp có thể bị dồn góc hoặc khó nhìn trong không gian 3D.
- **scope:** `backend/app/simulation/` & `frontend/src/`
- **status:** OPEN
- **owner_class:** VISUALIZATION
- **suggested_wave:** P3 (Visualization)
- **default_switch_blocker:** NO

### ISSUE-ARCH-NO-HIDDEN-LINES
- **description:** Product repair đã triển khai dynamic hidden-line spans và oracle độc lập, nhưng verification browser/camera/performance tổng vẫn chưa sạch.
- **evidence:** `docs/evaluation/geometry/runs/20260928-cross-family-hidden-line-occlusion-oracle-and-formation-repair/REPORT.md`; architecture amendment `docs/architecture/OCCLUSION_AND_SCENE_IDENTITY_AMENDMENT.md`.
- **impact:** Không còn là missing implementation; vẫn chưa được nâng thành human-accepted hoặc merge-ready cho tới khi năm issue verification ở đầu file được khép bằng evidence mới.
- **scope:** `frontend/src/simulations/domains/geometry/`
- **status:** REPAIR_VERIFIED_PENDING_HUMAN_VISUAL_REVIEW (w09: all automated gates PASS)
- **owner_class:** VISUALIZATION
- **suggested_wave:** `VERIFICATION_CLEANUP_AFTER_OCCLUSION_REPAIR`
- **default_switch_blocker:** NO

### ISSUE-ARCH-NO-OCR-IMAGE-PIPELINE
- **description:** Chưa triển khai đường ống bóc tách vùng đề bài và OCR nhận diện văn bản toán học từ ảnh chụp camera điện thoại.
- **evidence:** `backend/app/ingestion/input.py` chỉ tiếp nhận text đầu vào.
- **impact:** Người dùng phải gõ lại đề bài bằng văn bản thay vì chụp ảnh trực tiếp từ sách giáo khoa.
- **scope:** `backend/app/ingestion/`
- **status:** OPEN
- **w13_audit:** the evidence line is stale — a photo route exists (`POST /api/image/extract`, `backend/app/ingestion/image_extraction.py`: multimodal transcription, deterministic assessment, learner review before analyze). A dedicated OCR pipeline is still absent; whether this issue is still wanted is a scope decision.
- **owner_class:** INGESTION
- **suggested_wave:** P4 (Image Acquisition)
- **default_switch_blocker:** NO

### ISSUE-EVAL-TOKEN-OPTIMIZATION-NOT-ESTABLISHED
- **description:** Việc giảm token tiêu thụ của compiler so với LLM synthesis mới chỉ là quan sát thực nghiệm trên một lát cắt nhỏ, chưa được xác lập như một đặc tính đo lường tin cậy ở quy mô production.
- **evidence:** `docs/evaluation/geometry/photo-problem-to-scene/model-variance-evidence-review/report.md`, `FINAL_DECISION.json`.
- **impact:** Không được tuyên bố trong luận văn rằng compiler đã tối ưu hóa token ở mức độ hệ thống hoàn chỉnh.
- **scope:** `docs/evaluation/`
- **status:** OPEN
- **owner_class:** EVALUATION
- **suggested_wave:** P6 (Thesis Evaluation)
- **default_switch_blocker:** NO

### ISSUE-EVAL-STATISTICAL-SIGNIFICANCE-UNESTABLISHED
- **description:** Số lượng mẫu kiểm thử (n-count) của các phép đo live hiện tại còn nhỏ, chưa đủ để đưa ra các kết luận có ý nghĩa thống kê.
- **evidence:** `docs/legacy/research/THESIS_READINESS.md §7`, `docs/EVIDENCE_INDEX.md`.
- **impact:** Các công bố định lượng cần được giới hạn trong phạm vi thực nghiệm định tính hoặc nghiên cứu tình huống (case study).
- **scope:** `docs/evaluation/`
- **status:** OPEN
- **owner_class:** EVALUATION
- **suggested_wave:** P6 (Thesis Evaluation)
- **default_switch_blocker:** NO

### ISSUE-EVAL-P03-P05-HISTORICAL-CAUSE-NOT-ESTABLISHED
- **description:** Nguyên nhân gốc rễ của cụm lỗi lịch sử Analyze P03/P05 (`MODEL_MALFORMED_RELATION`) chưa được xác lập chắc chắn vì hai ca live retry đều trả về kết quả hợp lệ mà không tái hiện lỗi.
- **evidence:** `docs/evaluation/geometry/photo-problem-to-scene/model-variance-evidence-review/report.md`, `FINAL_DECISION.json` (`HISTORICAL_ROOT_CAUSE = NOT_ESTABLISHED`).
- **impact:** Cần duy trì giả thuyết về tính biến thiên tự nhiên của mô hình (model variance) và tiếp tục theo dõi qua các lần đo sau.
- **scope:** `docs/evaluation/`
- **status:** OPEN
- **owner_class:** EVALUATION
- **suggested_wave:** P1 (Primitive Compiler Expansion)
- **default_switch_blocker:** NO

### ISSUE-EVAL-P03-P05-TOKEN-UNKNOWN
- **description:** Lượng token sử dụng của hai request P03 và P05 trong đợt live retry trước đây được ghi nhận là 0 do giới hạn của client HTTP, sau đó được đính chính thành UNKNOWN.
- **evidence:** `MACHINE_RAW_OUTPUT.json` of `docs/evaluation/geometry/photo-problem-to-scene/fresh-preregistered-failure-reproduction-retry/` — the file was never committed (raw model output stays out of git), so the pointer is `NOT_RECOVERABLE` in the repository; the committed run keeps only `*_REDACTED.json` files (W19 link check).
- **impact:** Số liệu token của wave đó không được đưa vào bảng phân tích so sánh định lượng của luận văn.
- **scope:** `docs/evaluation/`
- **status:** OPEN
- **owner_class:** EVALUATION
- **suggested_wave:** P1 (Primitive Compiler Expansion)
- **default_switch_blocker:** NO

### ISSUE-DOCS-CRLF-GITATTRIBUTES-RISK
- **description:** Rủi ro chuyển đổi ký tự kết thúc dòng (CRLF / LF) giữa môi trường phát triển Windows và máy chủ Linux có thể ảnh hưởng đến hash SHA-256 của các artifact văn bản.
- **evidence:** `.gitattributes` hiện quản lý chuẩn hóa LF cho các file text và JSON.
- **impact:** Cần đảm bảo mọi công cụ đo lường và kiểm chứng đều áp dụng chuẩn hóa LF trước khi băm nội dung.
- **scope:** Repository configuration
- **status:** OPEN
- **owner_class:** DOCUMENTATION / OPS
- **suggested_wave:** P0 (Documentation Hardening)
- **default_switch_blocker:** NO

### ISSUE-OPS-ORPHANED-TEMP-DIRECTORIES
- **description:** Các thư mục tạm được tạo trong quá trình chạy test worktree (ví dụ `D:/tmp/mvep-*`, `D:/tmp/algo-sim-*`) có thể tồn đọng nếu quy trình dọn dẹp gặp sự cố ngoài ý muốn.
- **evidence:** Thư mục `D:/tmp/` chứa các artifacts bằng chứng máy từ các wave trước. w10 để lại, NGOÀI git: `D:/tmp/w10-out` và `D:/tmp/w10-build.log` (bản dựng/thử nghiệm dev), `D:/tmp/w10-freeze4` (worktree đóng băng đã gỡ khỏi git; xoá thư mục bị từ chối vì một tiến trình đang giữ — chỉ còn bản sao file đã commit), `D:/Documents/projects/tmp-dist-exp` (bản dựng thử nghiệm depth test). Không chứa gì cần giữ; mọi bằng chứng đã nằm trong run w10. w11 để lại: hai worktree detached CÒN ĐĂNG KÝ — `D:/tmp/w11-d1` (đo) và `D:/tmp/w11 space/algo-sim` (T3) — gỡ bằng `git worktree remove <path>`; `D:/tmp/w11-before` (đã gỡ đăng ký, xoá bị từ chối quyền); `D:/tmp/w11-gen`, `D:/tmp/w11-attempt1`, `D:/tmp/w11-*.log`, `D:/tmp/w11-schema-*.txt`. Mọi thứ cần giữ đã nằm trong run w11. **w12 (2026-10-01) dọn:** cả tám worktree tạm đã đăng ký (hai của w11, sáu của w12) đã gỡ bằng `git worktree remove <đường dẫn>`, không ép, sau khi so từng file chưa commit với blob đã commit (0 artifact duy nhất có rủi ro) — chi tiết `docs/evaluation/geometry/runs/w12-pedagogical-grounding-closure/diagnostics/WORKTREE_CLEANUP.json`. Còn lại, KHÔNG đăng ký, đánh dấu `SAFE_TO_DELETE` (không tự xoá): thư mục rỗng `D:/tmp/w11-d1`, `D:/tmp/w11 space`, `D:/tmp/w12 space`; `D:/tmp/w11-before` (383 MB), `D:/tmp/w10-freeze4` (324 MB), `D:/tmp/w11-attempt1`, `D:/tmp/w11-gen`, `D:/tmp/w10-out` và các log `D:/tmp/w10-*.log`, `D:/tmp/w11-*`, `D:/tmp/w12-backend-*.log`.
- **impact:** Chiếm dụng dung lượng đĩa và có nguy cơ gây nhầm lẫn nếu không được quản lý vòng đời rõ ràng.
- **scope:** Scripts & Test harnesses
- **status:** OPEN
- **owner_class:** OPERATIONS
- **suggested_wave:** P0 (Documentation Hardening)
- **default_switch_blocker:** NO

### ISSUE-ARCH-PRISM-COMPILER-GAP
- **description:** Primitive compiler thiếu primitive construct_prism(name, base_cycle, top_cycle, correspondence), FactGraph thiếu loại nút prism, và 10 tầng phối hợp khác (RequestContract, relations, adapter, eligibility, IR, gates, topology, measurement, routing, frontend renderer) chưa hỗ trợ họ lăng trụ đứng đáy tam giác vuông đã tiền đăng ký (right_triangle_base_right_prism_volume).
- **evidence:** `docs/evaluation/geometry/photo-problem-to-scene/second-family-preregistration-evidence-repair/report.md`, `docs/evaluation/geometry/photo-problem-to-scene/second-family-preregistration-evidence-repair/VERTICAL_SLICE_SCOPE_MAP.json`.
- **impact:** Họ bài `right_triangle_base_right_prism_volume` chưa thể biên dịch tất định cho đến khi hoàn thành vertical slice qua đủ 12 tầng kỹ thuật.
- **scope:** `backend/app/simulation/geometry_compiler/`
- **status:** RESOLVED — verified by the W13 audit at `bf5a7907`: `geometry_compiler/primitives.py` has `construct_prism`, `fact_graph.py::LOAI_NUT` has `prism`, `compiler.py` supports `right_triangle_base_right_prism_volume` (vertical slice `5a5534fe`, 2026-09-22, `docs/EVIDENCE_INDEX.md`).
- **owner_class:** ARCHITECTURE
- **suggested_wave:** P1 (Primitive Compiler Expansion)
- **default_switch_blocker:** YES

### ISSUE-ARCH-REQUEST-CONTRACT-PRISM-GAP
- **description:** `RequestContract` tại baseline thiếu trường chở `prism identity`, `base_cycle`, `top_cycle`, hay `correspondence` (`REQUEST_CONTRACT = CHANGE_REQUIRED`). Bế tắc kiến trúc giữa Direction A và Direction B đã được giải quyết về mặt thiết kế tại `docs/evaluation/geometry/photo-problem-to-scene/generic-solid-topology-contract-design/report.md` thông qua kiến trúc 2 lớp (Internal Discriminated Union vs Model Transport Flattened Schema). Vấn đề hiện tại là triển khai mã nguồn sản phẩm trong vertical slice.
- **evidence:** `docs/evaluation/geometry/photo-problem-to-scene/second-family-source-scope-reconciliation/report.md`, `docs/evaluation/geometry/photo-problem-to-scene/generic-solid-topology-contract-design/report.md`.
- **impact:** Cần áp dụng hợp đồng đã thiết kế vào `request_contract.py` và `contract_adapter.py` trong vertical slice tiếp theo.
- **scope:** `backend/app/simulation/semantic_program/request_contract.py`, `backend/app/simulation/geometry_compiler/contract_adapter.py`
- **status:** RESOLVED — verified by the W13 audit at `bf5a7907`: `request_contract.py` carries `solid_topology: PrismTopologySpec | PyramidTopologySpec | None` (base cycle, top cycle, correspondence). The remaining contract gaps (one solid only, no regularity, no curved topology) are tracked by layer in `docs/architecture/geometry_capability_matrix_v2.json`.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** P1 (Primitive Compiler Expansion)
- **default_switch_blocker:** YES

### ISSUE-ARCH-LLM-ROUTE-LENGTH-NOT-TEXT-GROUNDED
- **description:** On the default `LLM_ONLY` route a length that exists only in an analyze-authored `input_fact` — not in the problem text, so absent from the server-extracted length invariants — can ground a GIVEN quantity: the grounding gate checks program ↔ contract, not contract ↔ text. A volume problem whose height is not stated can then be served with an invented height.
- **evidence:** `docs/evaluation/geometry/runs/w11-pedagogical-polish/diagnostics/logs/INVENTED_HEIGHT_PROBE_48c676d5.log` (offline, 0 model calls): prism contract with the `AD` invariant removed and `AD = 5` removed from the text — compiler route `FALLBACK_TO_LLM` (`REQUIRED_LENGTH_MISSING AD`), the program is served `ok` because the analyze fact still carries `5`; the pyramid analogue is refused (`input_not_grounded`) because its SA fact carries no value. The fact-value channel dates from `2bdd2f73` (before w11); the w11 channel `_do_dai_bat_bien` requires a server-extracted invariant and does not widen this.
- **impact:** A hallucinated length in the analyze output is not caught deterministically on the LLM route; the opt-in compiler route fails closed.
- **scope:** `backend/app/simulation/semantic_program/grounding_gate.py` (fact-value channel) and analyze-contract provenance.
- **status:** RESOLVED (w12, `79eb1e59` + `8aaeae80`; `CACHE_VERSION` 104 → 105 in `d17550c3`, served → rejected) — a GIVEN length (integer, decimal with `.` or `,`, fraction, radical) and every P1-only atom must be backed by the problem text itself (`gia_tri_khong_chung_minh_duoc`, recomputed from the text, shared by the frozen boundary, the gate and the invariant builders); a point pinned to a coordinate claim whose digits the text does not state is refused. Stable codes `GIVEN_VALUE_NOT_IN_SOURCE` / `SOURCE_SPAN_MISMATCH` / `SOURCE_EVIDENCE_CONFLICT`, never sent to repair; the envelope carries `reason_code` + `reason_subjects` and a point- or segment-aware Vietnamese message. The probe's prism case now returns `unsupported` (`input_not_grounded`, `GIVEN_VALUE_NOT_IN_SOURCE`, subject `AD`). Evidence: `backend/tests/geometry/test_source_grounding_closure.py`; red logs and the browser negatives (one ungrounded fixture per family, refused with no canvas and no answer) in `docs/evaluation/geometry/runs/w12-pedagogical-grounding-closure/`. Residual: `ISSUE-ARCH-ASSUMPTION-CHANNEL-UNSTATED-DIMENSION`.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** after human visual review
- **default_switch_blocker:** NO (an argument for compiler-first)
- **acceptance:** a GIVEN `XY_length` whose literal has no server-extracted length invariant is refused or labelled; the probe returns `unsupported` for the prism case.
- **verify:** `cd backend && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -m pytest tests/geometry/test_source_grounding_closure.py -q`

### ISSUE-ARCH-ASSUMPTION-CHANNEL-UNSTATED-DIMENSION
- **description:** After w12 a length the problem does not state can no longer reach the answer as a GIVEN, but it can still fix a dimension through coordinates: a program that places a vertex with `LAYOUT_DERIVED` provenance or a `model_assumption` (the LLM's documented channel for free choices of axes) can encode an unstated height, and the volume follows from those coordinates. Neither channel claims GIVEN, so the grounding gate has nothing to check.
- **evidence:** `docs/evaluation/geometry/runs/w12-pedagogical-grounding-closure/diagnostics/logs/ASSUMPTION_CHANNEL_PROBE_79eb1e59.log` (offline, 0 model calls): prism text without "AD = 5" — the program with the `AD_length` GIVEN is refused (`GIVEN_VALUE_NOT_IN_SOURCE`); the same placement through `LAYOUT_DERIVED` vertices or through `model_assumption` is served with `V = 30`.
- **impact:** A hallucinated dimension can still surface as a coordinate choice on the LLM route. It is never labelled as given by the problem, and the compiler route does not use this channel.
- **scope:** `backend/app/simulation/semantic_program/` (which free coordinate choices may carry a metric the text does not state).
- **status:** PARTIAL (w15) — CLOSED inside the polyhedral scope, RECORDED but not refused outside it. A server-owned constraint reader (`semantic_program/shape_constraint.py`, closed vocabulary) and the assumption certificate (`semantic_program/assumption_gate.py`: C0 · C1 templates T1–T6 · counterexample from a fully read text) are wired into the route as stage `assumption`. In scope (U3: the text names a polyhedral solid in the vocabulary), only `PROVEN_SAFE` is served. `DEPENDENT` is refused `ASSUMPTION_DETERMINES_ANSWER` and names the missing quantity; `UNDETERMINED` is refused `ASSUMPTION_INVARIANCE_UNPROVEN`. Neither is sent to repair. Multiple reaching definitions are refused in every scope (U5). Remainder: on texts outside that scope (segments, planar figures, curved solids without the vocabulary) the gate records `assumption_enforced = false` and the pre-W15 behaviour stays (user decision U3, `docs/evaluation/geometry/runs/w15-assumption-closure/inputs/W15_SCOPE_DECISIONS.json`; enforcing there today refuses about 170 served, text-determined cases outside C0/C1).
- **w15:** measured at `41a26f11`/`c57ebd1b`: AC2 **18/18** `PROVEN_SAFE` (8 C0, 10 C1) and served; the probe's `LAYOUT_DERIVED` and `model_assumption` variants refused at `assumption` (`ASSUMPTION_DETERMINES_ANSWER`, AD); AC1 3/3 and adversarial 7/7 refused; W14's 11 false counterexamples → 0; census round 3 SHIP (`diagnostics/ASSUMPTION_MECHANISM_DECISION_W15_R3.json`); `CACHE_VERSION` 106 → 107 (`0579d559`, real rows). Corpus result inside the registered scope (`docs/architecture/ASSUMPTION_CERTIFICATE_AMENDMENT.md`), not a general proof — the final self-review still found one hole (fixed in `41a26f11`).
- **w13:** policy and acceptance criteria preregistered (`docs/architecture/GENERIC_GEOMETRY_FOUNDATION_PREREGISTRATION.md` §3: GIVEN_VALUE / DERIVED_VALUE / MODEL_ASSUMPTION / VISUAL_DEFAULT, rules P1–P6, AC1–AC7); w12 human review lists this issue as W12-H4.
- **w14:** STILL OPEN — Track B stopped (`ASSUMPTION_POLICY_INCOMPLETE`). A three-valued gate (certificates C0/C1 ⇒ `PROVEN_SAFE`, validated counterexample ⇒ `UNSAFE`, else `UNDETERMINED`, both refused) was measured on a corpus hand-labelled before any mechanism ran: 0 `PROVEN_SAFE` on DEPENDS rows and every AC1/adversarial row refused, but **0/18** contract-bearing gold rows certified (C1 blocked: the compiler families' relations cite facts not confirmed as InputFacts; LLM gold/demo programs are not compiler-recognized), and the counterexample search raised 11 false counterexamples on invariant rows. No gate shipped; the probe's two variants are still served; 16 gate tests are strict xfail. Corpus result inside the certificate scope only, not a soundness proof. Evidence: `docs/evaluation/geometry/runs/w14-generic-formation-assumption/diagnostics/ASSUMPTION_CENSUS.json`, `ASSUMPTION_MECHANISM_DECISION.json`, `ASSUMPTION_COUNTEREXAMPLES.md`. Next: user decision W14-D2 (certificate scope).
- **owner_class:** ARCHITECTURE
- **suggested_wave:** after human review of w15 — user decision W15-H2 (enforcement outside the polyhedral vocabulary needs more certificate coverage first, `ISSUE-ARCH-SHAPE-CONSTRAINT-VOCABULARY-COVERAGE`)
- **default_switch_blocker:** NO (an argument for compiler-first)
- **acceptance:** a dimension that the answer depends on is either stated in the text, derived from stated facts, or shown to the learner as an assumption; the probe's layout and assumption variants are refused or labelled.
- **verify:** rerun the script embedded in the probe log; `cd backend && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -m pytest tests/geometry/test_assumption_gate.py tests/geometry/test_assumption_certificate.py tests/geometry/test_shape_constraint.py -q`; census: `backend/.venv/Scripts/python.exe docs/evaluation/geometry/runs/w15-assumption-closure/diagnostics/assumption_census_w15_r2.py <next round>`.

### ISSUE-OPS-OFFLINE-SAMPLES-STALE
- **description:** `frontend/src/data/geometry-samples.json` (offline demo problems) is no longer what `backend/scripts/build_geometry_samples.py` produces from the current product, and the drift test its header names (`frontend/src/data/geometry-samples.test.ts`) does not exist.
- **evidence:** measured in the w11 worktree at `ac19e03d` (restored afterwards): regenerating changes the file by +4343/−274 lines; the committed samples date from `47c255d9` (2026-09-03), 66 `backend/app` commits ago, and lack `dependency_edges`, `edge_ownership`, `surfaces`, `occludes_edges`, `display_label` — so offline scenes have no typed provenance (causal tiers) and no canonical edge ownership.
- **impact:** Opening the app without an API key shows scenes built by an older engine; no gate reads these samples.
- **scope:** Offline demo data (`frontend/src/data/`).
- **status:** OPEN — not regenerated in w11 (a product-file change outside the reviewed families).
- **owner_class:** OPERATIONS
- **suggested_wave:** after human visual review
- **default_switch_blocker:** NO
- **acceptance:** samples regenerated in a product commit; a test fails when the committed JSON differs from the generator's output.
- **verify:** `cd backend && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe scripts/build_geometry_samples.py` then `git diff --stat frontend/src/data/geometry-samples.json` (empty).

### ISSUE-OPS-DIST-ACL-OWNERSHIP
- **description:** In the main working tree `frontend/dist/assets` is owned by another Windows account (`CodexSandboxOffline`); `npm run build` cannot replace it and fails with `EPERM`.
- **evidence:** `docs/evaluation/geometry/runs/w11-pedagogical-polish/diagnostics/logs/DIAG1_SUITE_BUILD_EPERM_main-tree.log`.
- **impact:** Builds, browser measurements and T3 must run in a worktree; running them in the main tree fails at the build step.
- **scope:** Local environment (ACL outside git).
- **status:** OPEN — ownership not changed by the agent (needs the user).
- **owner_class:** OPERATIONS
- **suggested_wave:** any
- **default_switch_blocker:** NO
- **acceptance:** `cd frontend && npm run build` succeeds in the main tree.
- **verify:** `icacls frontend\dist\assets`

### ISSUE-ARCH-TEXTLESS-CONTRACT-UNCHECKED
- **description:** Before w14, a `RequestContract` with an empty `problem_text` made `check_grounding` skip every source check, so a contract without its text was treated as trusted by default.
- **evidence:** `docs/evaluation/geometry/runs/w14-generic-formation-assumption/diagnostics/TRUST_POLICY_CALLERS.json` (20 test callers and 44 scripts classified one by one) and `diagnostics/logs/TRUST_POLICY_TRACE.json`.
- **impact:** A production path that lost the text would have served answers no gate had checked against the problem.
- **scope:** `backend/app/simulation/semantic_program/grounding_gate.py`, `route.py`, `backend/app/ai/pipeline.py` (`KHONG_SUA_NGUON`).
- **status:** RESOLVED (w14, `d537cf74`) — `NguonDe.CAN_DE` is the default; an empty text is refused `SOURCE_TEXT_MISSING` at stage `grounding` and never sent to repair; only an explicit `NguonDe.FIXTURE_TIN_CAY` argument takes the unchecked path and records `source_check = UNCHECKED_TRUSTED_FIXTURE`. The policy is a Python argument only: not parsed from HTTP payloads, headers or model output; no reference from `app/ai`, `app/main.py` or `app/api` (AST test).
- **owner_class:** ARCHITECTURE
- **suggested_wave:** —
- **default_switch_blocker:** NO
- **acceptance:** a textless production contract is refused; isolated unit fixtures declare the policy explicitly.
- **verify:** `cd backend && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -m pytest tests/geometry/test_assumption_gate.py -q -k "fixture_tin_cay or thieu_de or bypass or NguonDe"`

### ISSUE-EVAL-HUMAN-VISIBILITY-REGISTRY-PREDATES-S4
- **description:** The frozen human hidden-line expectations (`docs/evaluation/geometry/runs/20260928-cross-family-hidden-line-occlusion-oracle-and-formation-repair/inputs/human_expected_visibility.json`) were reviewed on scenes that w14's formation pass changed: the triangular pyramid, triangular prism and cross-section gain drawn segments/faces, and the rectangular pyramid's lateral IDs are renamed (declared Q1 delta). `transfer_expectation` refuses, by design, to carry a reviewed expectation onto changed geometry.
- **evidence:** `docs/evaluation/geometry/runs/w14-generic-formation-assumption/results/OCCLUSION_MEASUREMENT.json` (product = oracle 24/24; 4 × `SCENE_GEOMETRY_CHANGED`, cuboid and cube transfer) and `diagnostics/OCCLUSION_TRANSFER_DIAGNOSTIC.json` (the oracle reproduces the reviewed sets 4/4 at the registered and the new camera; known-answer fault caught).
- **impact:** For those four scenes the hidden-line gate cannot be green without a person; no visibility regression is measured.
- **scope:** Evaluation evidence (human registry); no product code.
- **status:** OPEN — needs human re-review of the four scenes and a new registry layer (the reviewed registry stays byte-identical).
- **cmerge:** (2026-10-05, `cuboid-merge`) the four scenes are group C of `docs/evaluation/geometry/runs/cuboid-merge/REVIEW.md`; their w18 images transfer to candidate `b2d4187a` (regenerated fixtures equal except the two identity fields). The user ACCEPTED group C on 2026-10-05 (`cuboid-merge/APPROVAL.md`); the issue stays OPEN until a reviewed registry layer of expected visibility sets exists, which that visual approval does not create.
- **w15:** with the opt-in flag `--pending-human-review` (user decision U2), the four scenes count as `HUMAN_REVIEW_PENDING`, not as failures. That holds only while the independent oracle reproduces the reviewed sets at the registered and at the new camera and the product equals the oracle on every state; anything else is still a failure. Measured at `c57ebd1b`: verdict `HUMAN_REVIEW_PENDING`, product = oracle 24/24, cuboid and cube `DECLARED_CAMERA_CHANGE` (`docs/evaluation/geometry/runs/w15-assumption-closure/results/OCCLUSION_MEASUREMENT.json`). The cross-section's closed fill is now visible, so the reviewer also sees that change. Automation writes no `APPROVED_BY_USER`.
- **owner_class:** EVALUATION
- **suggested_wave:** `HUMAN_VISUAL_REVIEW_OF_ASSUMPTION_CLOSURE_EVIDENCE` (W15-H1)
- **default_switch_blocker:** NO
- **acceptance:** a reviewed registry layer for the current scenes; the occlusion measurement passes against it.
- **verify:** `measure_scene3d_occlusion.py` with the new registry (command at the top of `diagnostics/logs/OCCLUSION_c57ebd1b.log` in the w15 run).

### ISSUE-ARCH-SHAPE-CONSTRAINT-VOCABULARY-COVERAGE
- **description:** The assumption certificate's premises come only from what `shape_constraint.doc_rang_buoc` and the existing text-invariant builders read, in a closed vocabulary. A polyhedral problem whose text determines the answer in another phrasing gets no certificate and is refused `ASSUMPTION_INVARIANCE_UNPROVEN` (fail-closed). Examples: an angle (`góc giữa SC và đáy bằng 45°`), an equality of segments (`SA = AB`), `vuông cân`, a length with a radical (`SB = 3√2`), a division ratio written `M thuộc cạnh AB …`, or a regular solid without coordinates. The reader also reads perpendicularity phrases anywhere in the text, so a `Chứng minh …` claim acts as a premise, which is a true consequence in a consistent problem.
- **evidence:** `docs/evaluation/geometry/runs/w15-assumption-closure/diagnostics/assumption_corpus_w15/LABELS.json` and the `W15_OUT_OF_VOCAB` / `W15B_UNREAD_TEXT` groups of `ASSUMPTION_CENSUS_W15_R3.json` (all `UNDETERMINED`, refused); `tests/geometry/test_assumption_certificate.py` (unread-text and ratio-phrasing tests).
- **impact:** Determined problems in those phrasings are refused inside the polyhedral scope instead of served; a learner must rephrase.
- **scope:** `backend/app/simulation/semantic_program/shape_constraint.py`, `segment_relation.py` (division reader), `assumption_gate.py` (template table).
- **status:** OPEN (w15) — coverage limit of the registered scope, not a soundness defect.
- **w16:** the last sentence of the description no longer holds for the certificate. Since `93d4ec69`, `shape_constraint.khoang_muc_tieu` marks goal clauses: `chứng minh`, `chứng tỏ`, `CMR`, `kiểm tra`, `hỏi`, and any clause ending in `?`. Every certificate premise is read from the text with those clauses masked, so a `Chứng minh …` relation is never a premise; it still blocks the counterexample (ASSUMPTION_CERTIFICATE_AMENDMENT §14.2). This is measured on the seven W16 goal rows, all refused. The W16 probe also surfaced one more gap of this issue, one that existed before W16: in `Tính …, biết chiều cao bằng …`, the height comes after `Tính`, and the height reader only reads the data part. The request is refused as `UNDETERMINED` before and after W16 (over-refusal, fail-closed), never as `DEPENDENT` (row `B6b_tinh_biet_chieu_cao`).
- **owner_class:** ARCHITECTURE
- **suggested_wave:** user decision W15-H3, then one reader rule + one registered certificate rule per phrase
- **default_switch_blocker:** NO
- **acceptance:** each added phrase has a reader test (right entity, wrong entity, paraphrase), a certificate rule registered before code, and census rows labelled before the run.
- **verify:** `cd backend && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -m pytest tests/geometry/test_shape_constraint.py tests/geometry/test_assumption_certificate.py -q`

### ISSUE-ARCH-ASSUMPTION-C0-PLANE-EQUATION-ENTITY
- **description:** C0 accepts a plane-equation literal as `SOURCE_DATUM` when it is proportional to *some* plane equation of the text. The `plane_equation` invariant family carries no entity (`points=()`), so in a text with two planes a program could assign one plane's equation to the other plane and still pass C0.
- **evidence:** `backend/app/simulation/semantic_program/assumption_gate.py::_vai_tro` (branch `mat_phang`), `plane_equation.bat_bien_mat_phang`; final self-review of w15 (`docs/evaluation/geometry/runs/w15-assumption-closure/REPORT.md`, limitations).
- **impact:** A misassigned but stated plane equation is not caught by the certificate; other gates may or may not catch it. The amendment says "same entity", which holds for points, lengths and ratios.
- **scope:** `plane_equation.py` (entity binding of the invariant), `assumption_gate.py`.
- **status:** RESOLVED (w16, `24161657` + `6b120036`; `CACHE_VERSION` 107 → 108 in `2ec02b3a`, served → rejected).
  - **How it is fixed.** `plane_equation.doc_mat_phang_de` reads each text equation together with the name written in its clause and its span. `assumption_gate.gan_mat_phang` binds a program plane to its text plane in one of two ways: by name (`ten_mat_phang_cua_bien`, closed Greek table; a written prime or a following `_prime`/`_phay` token is part of the name), or as unique by counting (the text mentions planes once and the program builds one equation plane). The coefficients must then be proportional. Equal numbers never bind.
  - **Measured.** Seven wrong-entity programs are refused: β given α's equation, α/β swapped (it showed 9 where the text gives 16), four unnamed planes without a unique basis, and (P′) given (P)'s equation through the variable `mp_P_prime` (found by the pre-evidence self-review, red in `2dc55f1b`, fixed in `6b120036`). Nine valid bindings, including (P′) with its own equation, and the gold rows p1, p6 and p7 stay C0. Fault injections FA1–FA4 turn the tests red.
  - **Product invariant unchanged.** The product `SourceInvariant plane_equation` (a postcondition that a proportional plane exists) is not modified.
  - **Evidence:** `docs/evaluation/geometry/runs/w16-premerge-closure/` (`diagnostics/PROBE_W16_PHASE1_6d01511.json`, `ASSUMPTION_CENSUS_W16_R2.json` with its decision `ASSUMPTION_MECHANISM_DECISION_W16_R2.json`, `logs/FAULT_INJECTION_W16_FINAL.log`).
  - **Residual:** `ISSUE-ARCH-ASSUMPTION-CONSTRUCTION-RELATION-NOT-SOURCE-BOUND` — a correctly bound plane used by the wrong construction.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** with the next grounding change
- **default_switch_blocker:** NO
- **acceptance:** plane invariants carry the plane's name; C0 compares the literal's owner with it; a swapped-planes test is refused.
- **verify:** the new swapped-planes test in `tests/geometry/test_assumption_certificate.py`.

### ISSUE-EVAL-ASSUMPTION-GATE-UNTESTED-GUARDS
- **description:** Four fail-closed branches of the assumption gate are reached by no test and no census row: `TEMPLATE_CONSTRAINT_VIOLATED` (template vertices that violate the template), `FRAME_DEPENDENT` (a frame-dependent construction on a C1 slice), `CLOSURE_UNSUPPORTED_KIND` (control flow), and `FORMATION_REJECTED` in `danh_gia_doc_lap`.
- **evidence:** w15 ponytail review mandatory check "dead branches in kiem_gia_dinh" (`docs/evaluation/geometry/runs/w15-assumption-closure/diagnostics/PONYTAIL_REVIEW.json`).
- **impact:** Each guard refuses (never serves); a regression that deletes one would go unnoticed by the suite.
- **scope:** `backend/tests/geometry/test_assumption_certificate.py` (tests only, no product change).
- **status:** RESOLVED (w16, `6d015112`) — each branch is reached from a VALID spec, with reason code `ASSUMPTION_INVARIANCE_UNPROVEN` and a valid counterpart that stays C1: a no-op `if` (`CLOSURE_UNSUPPORTED_KIND control flow`), S moved off the normal at A (`T1 TEMPLATE_CONSTRAINT_VIOLATED apex edge ⊥ base`), `(P): z = 2` on a C1 slice (`FRAME_DEPENDENT construct_plane_from_equation` as the only failure), a two-vertex face (`FORMATION_REJECTED`). Fault injections FG1–FG4 remove each branch and turn exactly its test red (`docs/evaluation/geometry/runs/w16-premerge-closure/diagnostics/logs/FAULT_INJECTION_W16_FINAL.log`).
- **owner_class:** TEST HARNESS
- **suggested_wave:** any (test-only; no refreeze)
- **default_switch_blocker:** NO
- **acceptance:** one test per guard, each with a fault injection that removes the guard and turns the test red.
- **verify:** `cd backend && .venv/Scripts/python.exe -m pytest tests/geometry/test_assumption_certificate.py -q`

### ISSUE-ARCH-ASSUMPTION-CONSTRUCTION-RELATION-NOT-SOURCE-BOUND
- **description:** C0 binds every literal on a shown value's slice to its own text entity. It does not check that each construction uses the entity the text names. Example: the text says the section (T) is cut by (β), and the program cuts (T) with (α). Both planes' equations are bound correctly, yet the served area is that of the wrong section (9 instead of 16). This is the same class as a midpoint built on the wrong segment: a reading error of the model, not a literal without a source.
- **evidence:** `backend/tests/geometry/test_assumption_certificate.py::test_gioi_han_A_phay_cat_bang_mat_phang_khac_mat_phang_de_noi` (strict xfail). The declared-limit row `A2b_cat_bang_alpha_khi_de_noi_beta` (PROVEN_SAFE C0, served) is in `docs/evaluation/geometry/runs/w16-premerge-closure/diagnostics/ASSUMPTION_MECHANISM_DECISION_W16_R2.json`. Registered as limit A′ in ASSUMPTION_CERTIFICATE_AMENDMENT §14.1.
- **impact:** A program that substitutes a determined entity for the one the text names can still be certified. If the text's entity is undetermined (an unnamed or unpinned plane), the served value hides a free parameter. With planes, the strict unnamed-binding rule refuses the common forms (A6b, A8); the named form (A2b) is served.
- **scope:** a closed reader for construction relations in `shape_constraint.py`, for example `(X) cắt <khối> theo thiết diện (T)` and `M là trung điểm của XY`, plus a C0 rule that matches each slice construction against it.
- **status:** RESOLVED for section cuts (w17, `2678b363` + the final-review fix `d3817d5f`; `CACHE_VERSION` 108 → 109 in `fadfd10e`, served → rejected).
  - **How it is fixed.** `shape_constraint.doc_quan_he_cat` reads the text's cut relations (closed vocabulary §15.1: three phrasings; a plane named, written as an equation or through three points; the object of "song song/vuông góc với (X)" is never the cutting plane). `assumption_gate._kiem_phep_dung` makes every `construct_section` on a shown value's slice an extra condition of PROVEN_SAFE: same plane identity (by source `source_fact_id` → verbatim fact located once in the text, then the W16 name/unique rule; point-named planes by point set; equal equations never the same entity) and same solid (vertex set).
  - **Verdicts.** A definite mismatch (both identities known and different) refuses with `CONSTRUCTION_NOT_TEXT_BOUND` (cause CONSTRUCTION). An identity the server cannot pin refuses with `ASSUMPTION_INVARIANCE_UNPROVEN` (cause UNKNOWN).
  - **Measured.** A2b (A′) is refused; the W16 strict xfail passes; O1–O10 match their labels; census rounds 1–2 SHIP with A2b the only gate change since W16 (`docs/evaluation/geometry/runs/w17-operation-annotations/diagnostics/ASSUMPTION_MECHANISM_DECISION_W17_R2.json`); the browser wrong-plane fixture is refused and the correct-plane fixture served (area 16).
  - **Residual:** `ISSUE-ARCH-CONSTRUCTION-RELATION-BEYOND-SECTION-CUT` (other constructions) and `ISSUE-ARCH-CUT-PLANE-BY-POINT-AND-PARALLEL` (planes the vocabulary cannot pin).
- **owner_class:** ARCHITECTURE
- **suggested_wave:** with W15-H3
- **default_switch_blocker:** NO
- **acceptance:** the strict xfail turns green, and a census row per relation is labelled before the run.
- **verify:** `cd backend && .venv/Scripts/python.exe -m pytest tests/geometry/test_assumption_certificate.py -q -k gioi_han_A_phay`

### ISSUE-ARCH-GROUNDING-GOAL-CLAUSE-AS-DATUM
- **description:** The goal-clause masking of W16 (§14.2) applies to the assumption certificate only. The product grounding gate (`grounding_gate.bang_chung_doan` and the source-length reader) still reads lengths and coordinates on the whole text. A value written only inside a proof request, as in `Chứng minh rằng SA = 5`, can therefore back a GIVEN.
- **evidence:** `test_quan_he_trong_yeu_cau_chung_minh_khong_la_tien_de[B7_chung_minh_do_dai]`: the certificate refuses, while grounding alone would accept the length (W16 Phase 1 probe, `docs/evaluation/geometry/runs/w16-premerge-closure/diagnostics/PROBE_W16_PHASE1_6d01511.json`).
- **impact:** Inside the polyhedral scope (U3) the certificate refuses such a request. Outside it, the gate only records, so a request whose only data sits in a proof request can be served.
- **scope:** `backend/app/simulation/semantic_program/grounding_gate.py`, `segment_relation.py` (read on `che_muc_tieu(text)`).
- **status:** RESOLVED (w17, `0b71502b` + the final-review fix `d3817d5f`). `check_grounding` reads GIVEN evidence on `che_muc_tieu(text)` in every route (the grounding stage is not limited to the polyhedral scope); a second pass on the unmasked text only classifies the refusal as `GIVEN_ONLY_IN_GOAL_CLAUSE`. `, biết` ends a goal clause, and in "…, biết Y?" the biết clause is a premise. Measured: G1, G3 and G4 (cylinder, outside the polyhedral scope) refused at `grounding`; G2, G5, G6, G7 served (`test_source_grounding_closure.py`, census W17/W17C rows).
- **owner_class:** ARCHITECTURE
- **suggested_wave:** with W15-H2 (enforcement outside the polyhedral scope)
- **default_switch_blocker:** NO
- **acceptance:** a GIVEN backed only by a goal clause is refused at `grounding`; hypotheses before the request stay readable.
- **verify:** a grounding test in `tests/geometry/test_source_grounding_closure.py`.

### ISSUE-ARCH-SECTION-FILL-OPAQUE-AUXILIARY-LINES
- **description:** The W16 fill order (`THU_TU_TO_THIET_DIEN = 7`) puts the section fill under every line in the transparent queue. That covers the canonical solid edges and every dashed hidden part. three.js draws the whole opaque queue first, however, so opaque lines still sit under the fill and are tinted where they cross the section region. Opaque lines here are the solid part of `duongHaiLuot` segments and lines, the section polygon outline, edge-type objects and the perpendicular marker.
- **evidence:** `frontend/src/simulations/domains/geometry/scene3d-section.test.ts` (W16 ordering test, transparent queue only), ASSUMPTION_CERTIFICATE_AMENDMENT §14.4. No auxiliary opaque line crosses a section region in the six evidence scenes.
- **impact:** An auxiliary segment drawn across a section (for example a height inside the cut) would read amber-tinted, still visible at 55 % of its colour.
- **scope:** `scene3d-view.tsx` (`duongHaiLuot` visible pass, polygon outline): make them transparent-queue lines with opacity 1, as `canonicalEdgeMaterial` already is.
- **status:** OPEN (w16) — renderer limit recorded, not in the brief's minimal layering fix.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** next renderer change
- **default_switch_blocker:** NO
- **acceptance:** the W16 ordering test extended to opaque lines; `SECTION_FILL_UNDER_EDGES` on a scene with an auxiliary segment inside a section.
- **verify:** `cd frontend && npx vitest run src/simulations/domains/geometry/scene3d-section.test.ts`

### ISSUE-ARCH-CONSTRUCTION-RELATION-BEYOND-SECTION-CUT
- **description:** The W17 operation check covers `construct_section` only. Other constructions on a shown value's slice are not matched against the text relation that defines them. A midpoint of SB where the text says "M là trung điểm của SA", or a foot of a perpendicular to the wrong plane, is certified when every literal is pinned (C0) or the template holds (C1).
- **evidence:** `docs/architecture/ASSUMPTION_CERTIFICATE_AMENDMENT.md` §15.1 (scope: section cuts); W17 final self-review (`docs/evaluation/geometry/runs/w17-operation-annotations/REPORT.md`, limitations).
- **impact:** A program that builds a determined but wrong point can still serve a wrong value. No registered corpus row exercises it.
- **scope:** a closed reader for midpoint / foot / intersection relations in `shape_constraint.py`, and a matching rule beside `_kiem_phep_dung`.
- **status:** PARTIALLY RESOLVED (w18) — midpoints and projections/feet of perpendiculars, in every route, at their own stage.
  - **How it is fixed.** `construction_binding.doc_quan_he_dung` reads the midpoint ("lần lượt" lists in order) and projection relations the text states (closed vocabulary, ASSUMPTION_CERTIFICATE_AMENDMENT §16.1). `doi_chieu_phep_dung` matches each point construction by identity, never by coordinates or values. The route stage `construction_binding` (after execution, before `source_invariant`) refuses MISMATCHED everywhere (`CONSTRUCTION_NOT_TEXT_BOUND`, cause CONSTRUCTION) and UNVERIFIED in the polyhedral scope (`CONSTRUCTION_BINDING_UNVERIFIED`, cause UNKNOWN); `CACHE_VERSION` 109 → 110 (`1e8c5658`).
  - **Measured.** The 23-row W18 corpus matches its registered expectations (route-level census): the 8 MUST_REFUSE rows are refused at the new stage with both relations named, and the correct out-of-vocabulary row is refused as UNVERIFIED; census SHIP with 18/18 gold and no served row of W14–W17C refused (`docs/evaluation/geometry/runs/w18-binding-focus/diagnostics/CONSTRUCTION_BINDING_DECISION_W18.json`); fault injections FB1–FB8 caught.
  - **Residual:** intersection points, centres, centroids and symmetric points are OUT_OF_SCOPE (unchecked, as before W18); phrasing outside the vocabulary is UNVERIFIED (over-refusal in U3) — `ISSUE-ARCH-CONSTRUCTION-BINDING-VOCABULARY`.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** with W15-H3 (vocabulary)
- **default_switch_blocker:** NO
- **acceptance:** red tests for a midpoint on the wrong segment and a foot on the wrong plane; census rows labelled before the run.
- **verify:** `cd backend && .venv/Scripts/python.exe -m pytest tests/geometry/test_construction_binding.py -q`

### ISSUE-ARCH-CUT-PLANE-BY-POINT-AND-PARALLEL
- **description:** A cutting plane defined by a point and a parallel or perpendicular plane ("(Q) qua M và song song với (ABCD) cắt hình chóp theo thiết diện (T)") cannot be pinned by the closed vocabulary. Since W17 such a request is refused with `ASSUMPTION_INVARIANCE_UNPROVEN` even when the program is right. W16 served it, because the certificate had no operation check. A plane named by four or more points binds only to a `construct_plane` through exactly that point set.
- **evidence:** W17C rows Q1/Q2 (`docs/evaluation/geometry/runs/w17-operation-annotations/diagnostics/ASSUMPTION_MECHANISM_DECISION_W17_R2.json`); `test_mat_phang_cat_khong_ghim_duoc_la_chua_chung_minh_khong_phai_lech_phep_dung`.
- **impact:** An over-refusal on a common textbook phrasing, with a truthful learner message ("chưa chứng minh được … quan hệ theo cách hệ chưa đọc được"). It is never a wrong answer.
- **scope:** `shape_constraint.doc_quan_he_cat` (read "qua <điểm> và song song/vuông góc với (X)"), and a pinning rule in `assumption_gate` that checks, on the executed memory, that the program's plane contains the point and is parallel or perpendicular to (X).
- **status:** OPEN (w17) — needs the user's vocabulary decision W15-H3.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** with W15-H3
- **default_switch_blocker:** NO
- **acceptance:** Q1 served with the right section; a program through another point or not parallel is refused CONSTRUCTION_NOT_TEXT_BOUND; census rows labelled before the run.
- **verify:** `cd backend && .venv/Scripts/python.exe -m pytest tests/geometry/test_assumption_certificate.py tests/geometry/test_shape_constraint.py -q`

### ISSUE-ARCH-ANNOTATION-UNANCHORED-QUANTITIES
- **description:** On-figure labels (W17 §15.4) exist only for quantities with a registered anchor: areas of polygons and sections, volumes of polyhedra, distances with a point operand, and given lengths whose segment the text names. Curved objects, angles, distances between two non-point objects and bare-number data ("hình lập phương cạnh bằng 4") have no label; their values stay in the details panel with an `ANNOTATION_UNBOUND` diagnostic. The served correct-plane caption calls an equation plane "Mặt phẳng cho bằng phương trình", not by its name in the text.
- **evidence:** `backend/app/simulation/semantic_program/quantity_annotations.py` (`_DO`, `_do_dai_de_cho`); `scene3d.diagnostics` of the gold p4–p7 scenes; the W17 browser evidence (`results/BROWSER_EVIDENCE.json`, cube: 3 labels).
- **impact:** Fewer labels on curved scenes and on cubes given by a bare edge; nothing is mislabelled.
- **scope:** registered anchors for angles (vertex), curved solids (axis/centre) and named edges of a cube (edge reader), each decided by the backend; display names for equation planes.
- **status:** OPEN (w17) — outside the W17 brief ("Giữ nguyên phạm vi hình và phép đo hiện có").
  - **W18 update.** A point-to-line or point-to-plane distance now anchors at its exact witness (segment to the kernel foot plus a right-angle mark, drawn only while its label shows; §16.7). Distances between two non-point objects still have no witness and no on-figure label; their value stays in the details. The witness overlay draws on top and is not occlusion-classified (declared limit, §16.7 correction). Display names: the served W18 witness case calls the base plane "(ABC)" while the text says "(ABCD)".
- **owner_class:** PRODUCT
- **suggested_wave:** next presentation wave
- **default_switch_blocker:** NO
- **acceptance:** each new anchor kind has a backend binding test and a browser placement check (≤ 24 px, inside, no overlap).
- **verify:** `cd backend && .venv/Scripts/python.exe -m pytest tests/geometry/test_scene3d_annotations.py -q`

### ISSUE-ARCH-CONSTRUCTION-BINDING-VOCABULARY
- **description:** The W18 construction binding (§16) reads only the closed midpoint/projection vocabulary. Four declared limits follow. (1) A correct construction phrased outside the vocabulary ("Gọi M là điểm chính giữa của đoạn SA", row B16) is UNVERIFIED and refused in the polyhedral scope (U3). (2) Points whose text role is a centre, centroid, orthocentre, intersection or symmetric point are OUT_OF_SCOPE whatever operation builds them, so a wrong construction of them is not identity-checked (§16.3 correction (i)). (3) A receiver line or plane through a point that is not a text entity, an equation plane or a derived line cannot be pinned: UNVERIFIED (§16.3 correction (ii)). (4) A text vertex built by a construction operation without a W18 relation is layout, governed by the W15 certificate, not by the binding (§16.3 correction (iii)).
- **evidence:** W18 corpus rows B16 (`out_of_vocab_ok`, refused UNVERIFIED) and the W15 row `oov:chia_doan_canh` (refused earlier, now at `construction_binding`) in `docs/evaluation/geometry/runs/w18-binding-focus/diagnostics/CONSTRUCTION_BINDING_DECISION_W18.json`; `tests/geometry/test_construction_binding.py`.
- **impact:** Over-refusal of correct programs on unread phrasings, with a truthful message ("AlgoSim chưa đối chiếu được … Đây là giới hạn của hệ, không phải lỗi của đề"). For limit (2), a wrong centre or intersection point is caught only by the coordinate invariants and the W15 certificate, as before W18.
- **scope:** `construction_binding.py` vocabulary (divisions with a ratio, unnamed receivers, centres and intersections), each with labelled corpus rows before the change.
- **status:** OPEN (w18) — the brief keeps the vocabulary narrow ("Giữ vocabulary mở rộng hẹp cho trung điểm và phép chiếu đã hỗ trợ"); widening belongs to the user's vocabulary decision W15-H3.
- **w01:** PARTIAL (regular-square-pyramid-w01, `3bdada32`) — limit (2) narrowed: "X là giao điểm (của) PQ và RT" (two lines named by two points each) and "X là tâm (của) (mặt) đáy / hình vuông ABCD" of the unique solid are bound by identity (`intersect_line_line` on the same two lines, or the midpoint of a diagonal for a centre); corpus rows S7 (MATCHED, served) and N4 (midpoint of AB for O, MISMATCHED, refused CONSTRUCTION), labelled before the change. Centroids, orthocentres, symmetric points and intersections with planes remain OUT_OF_SCOPE; `intersect_line_line` is not added to `PHEP_TRONG_PHAM_VI`.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** with W15-H3
- **default_switch_blocker:** NO
- **acceptance:** each new phrasing has a MATCHED and a MISMATCHED corpus row labelled before the run; no served gold row changes.
- **verify:** `cd backend && .venv/Scripts/python.exe -m pytest tests/geometry/test_construction_binding.py -q`

### ISSUE-ARCH-SCOPE-GATE-LENGTH-CLUE
- **description:** The product scope gate (`co_duong_thuc_thi`) has no clue for "độ dài". A request whose only question is "Tính độ dài đoạn MC", with no other clue in the text (no named solid type, no other measure), is refused at the `scope` stage before any construction is checked.
- **evidence:** W18 Phase 1 reproduction through the product boundary: rows B18/B19 (`docs/evaluation/geometry/runs/w18-binding-focus/diagnostics/CONSTRUCTION_BINDING_REPRODUCTION_84ce7b70.json`) stop at `scope`; the same rows reach `construction_binding` in the route-level census. The gold p1 rows pass only through "hình vuông".
- **impact:** An over-refusal of a plain length question on a text without a solid keyword; never a wrong answer.
- **scope:** the scope-gate clue table (routing policy). A change here moves requests from refused to served, so it needs the corpus re-run and a `CACHE_VERSION` decision.
- **status:** RESOLVED (regular-square-pyramid-w01, `9d66c603`; `CACHE_VERSION` 111 → 112 in `de5b2331`) — `_MANH_MOI_NGHIA_VU["distance"]` += "độ dài" (the length of a segment is the distance between its endpoints). Found again by the W1 cache probe through `run_pipeline` (corpus row S5 "Tính độ dài cạnh bên SA", served by the route, refused at `scope`). Acceptance probe through the product boundary: B18 served, B19 refused at `construction_binding` (`docs/evaluation/geometry/runs/regular-square-pyramid-w01/diagnostics/SCOPE_LENGTH_CLUE_PROBE_1310658b.json`); refused → served only, so no stale cache row (refusals are never cached); the bump is for other served-envelope changes of W1.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** next routing wave
- **default_switch_blocker:** NO
- **acceptance:** B18 served and B19 refused at `construction_binding` through the product boundary; no served gold row changes.
- **verify:** `cd backend && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe ../docs/evaluation/geometry/runs/w18-binding-focus/diagnostics/reproduce_construction_binding.py` (writes `CONSTRUCTION_BINDING_REPRODUCTION_<sha>.json`; refuses to overwrite)

### ISSUE-ARCH-DEFAULT-ROUTE-NON-POSITIVE-LENGTH-CAUSE
- **description:** On the default `LLM_ONLY` route a text that itself states a zero length ("cạnh đáy bằng 0") is refused by the kernel at `execution` (coincident base vertices), with `refusal_cause` UNKNOWN, so the learner is not told the text is at fault. `NON_POSITIVE_LENGTH` (cause SOURCE) is produced only by the deterministic compiler's eligibility check, which the older families' browser negatives use (`DETERMINISTIC_FIRST`).
- **evidence:** fixture `regular_square_pyramid_non_positive` (`docs/evaluation/geometry/runs/regular-square-pyramid-w01/inputs/fixtures/`), first registered with the compiler-route code and corrected before any browser run (`diagnostics/PREREGISTRATION_CORRECTIONS.json` PC1).
- **impact:** Fail-closed (no answer, no scene) but the refusal does not point at the text; the same holds for the six older families on the default route.
- **scope:** a source-level non-positive length check on the default route (server-side reader of the text), shared by every family.
- **status:** PARTIAL (regular-square-pyramid-w02, `c86cf53c`) — when execution fails on the default route and the premise text (goal clauses masked) states a length ≤ 0 that the server reader reads (a named segment, or a single solid's base edge, height, lateral edge, apothem, cube edge), the refusal is `NON_POSITIVE_LENGTH` with cause SOURCE and the learner's subject ("cạnh đáy"); otherwise UNKNOWN stays (a valid text whose program degenerates is not called wrong). Labelled red-then-green rows: `tests/geometry/test_regular_square_pyramid_height.py` (`cạnh đáy bằng 0` ⇒ SOURCE; `cạnh đáy bằng 4` with a degenerate program ⇒ UNKNOWN); the regular-pyramid browser negative now expects SOURCE. **Not closed:** the six older families have no labelled rows on the default route (their browser negatives use the compiler route), and a text-stated ≤ 0 length refused at an EARLIER stage keeps that stage's cause.
- **w01:** OPEN (regular-square-pyramid-w01) — outside the W1 scope (changes every family's refusal).
- **owner_class:** ARCHITECTURE
- **suggested_wave:** next refusal-message wave
- **default_switch_blocker:** NO
- **acceptance:** a text stating a length ≤ 0 is refused with cause SOURCE on the default route for every family; labelled rows before the change.
- **verify:** `cd backend && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe scripts/generate_generic_tier_a_fixtures.py --out <scratch>` (asserts the current refusal of `regular_square_pyramid_non_positive`)

### ISSUE-ARCH-SOURCE-LENGTH-CHAINED-EQUALITY
- **description:** The source length reader binds a number only to the segment written next to it. In "SA = SB = SC = SD = 3" it reads SD = 3 and nothing for SA, SB, SC, so a program that cites SA = 3 is refused at `grounding` with `SOURCE_EVIDENCE_CONFLICT` although the text determines the answer.
- **evidence:** corpus row `R2_L1_chained_equal_lateral_edges` (`docs/evaluation/geometry/runs/regular-square-pyramid-w01/diagnostics/corpus/LABELS_R2.json`, `product_limit: true`; the independent oracle derives V = 16/3); `segment_relation.do_dai_trong_de` on that text returns {AB: 4, SD: 3}.
- **impact:** Over-refusal (never a wrong answer) of a common way to state equal lateral edges; the refusal cause is CONSTRUCTION, so the learner is not told the text is at fault.
- **scope:** `backend/app/simulation/semantic_program/segment_relation.py` (one length reader, shared by grounding and the certificate) — a chain `X1 = X2 = … = v` of segment names.
- **status:** RESOLVED (regular-square-pyramid-w05, `c15e6fab`) — `segment_relation.MAU_DO_DAI` reads the chain prefix and every segment of the chain gets the value (one value per segment, a segment with two values still dropped); `cac_doan_truoc` replaces `nhan_doan_truoc` for GIVEN evidence and quantity annotations. Labels registered first (`runs/regular-square-pyramid-w05/diagnostics/corpus/LABELS_W05.json`, RED log before the fix): R2_L1 and W5_A served V = 16/3; mixed chains, a chain without a value, a wrong value and a segment outside the chain refused. The two W13 probe rows for `AB = AC = 5` moved to the registered-change set (`test_source_length_reader.py`). `CACHE_VERSION` kept at 115 by row proof (`diagnostics/cache_proof/CACHE_DECISION_W05.json`).
- **owner_class:** ARCHITECTURE
- **suggested_wave:** next source-reader wave
- **default_switch_blocker:** NO
- **acceptance:** a chain of segment names ending in one value binds every segment of the chain; a chain mixing segments of different lengths in the text stays a conflict; labelled rows before the change; CACHE_VERSION decided by rows (refused → served).
- **verify:** `cd backend && .venv/Scripts/python.exe -m pytest tests/geometry/test_regular_square_pyramid.py -q -k R2_L1`

### ISSUE-ARCH-CONSTRUCTION-BINDING-LITERAL-TARGET
- **description:** A text relation of the W18 vocabulary (midpoint, projection; amendment §16.1) whose target point the program declares as a literal — coordinates, not a construction operation — is neither matched by `construction_binding` nor recorded `NOT_REALIZED`. The binding only sees construction operations. Safety then rests on backstops: the `segment_division` coordinate invariant for midpoints and the W15 assumption certificate for projections, the latter only inside the polyhedral scope (U3).
- **evidence:** W18 final self-review, deferred minor (`docs/evaluation/geometry/runs/w18-binding-focus/HANDOFF.md` § Known leftovers; `REPORT.md` limitations). No probe through the production boundary exists yet, so whether the backstops block the wrong identity in every case is unmeasured.
- **impact:** unknown until probed. A literal target with the right coordinates but the wrong identity, or a projection outside U3, may be served without the identity check W18 promises for constructed points.
- **scope:** `backend/app/simulation/semantic_program/construction_binding.py` (record `NOT_REALIZED` or check the literal's value against the relation), probes and corpus rows.
- **status:** RESOLVED (w20, `65c90bde`; `CACHE_VERSION` 110 → 111 in `bedb1040`, served → rejected) — `construction_binding` follows each name that directly denotes a §16.1 relation target along its `assign X = var Y` chain; coordinates anywhere on it give `DEFINED_BY_COORDINATES`, refused in every scope with `CONSTRUCTION_REPLACED_BY_COORDINATES`, cause CONSTRUCTION (amendment §17). Probe through `run_pipeline` with labels registered before the fix: 20/27 → 26/27 (the remaining row C7 is refused by the domain gate for a reason recorded before the fix); census of the W14–W18 corpora: 179 rows compared with W18, no route change, AC2 18/18; fault injections FL1–FL7 caught, FL8/FL9 (grounding guards removed) still refused by this stage. No longer blocks merge.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** pre-merge correctness probe
- **default_switch_blocker:** NO
- **acceptance:** a probe through the production boundary (the route, not the census helper) with literal-declared targets for a midpoint and a projection, inside and outside U3, labelled before the run; evidence that each wrong identity is refused with a named code by a backstop, or a fix that makes the binding refuse or record it; no served gold row changes.
- **verify:** `cd backend && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe ../docs/evaluation/geometry/runs/w20-cleanup-premerge/diagnostics/probe_literal_target.py --tag <tag>` (writes a new artifact, refuses to overwrite) + `.venv/Scripts/python.exe -m pytest tests/geometry/test_construction_binding_literal.py tests/geometry/test_construction_binding.py -q`

### ISSUE-DOCS-HISTORICAL-REPORTS-AT-DOCS-ROOT
- **description:** Historical reports formerly occupied the `docs/` root beside living documents.
- **evidence:** `docs/evaluation/HISTORICAL_REPORTS.md`; `docs/evaluation/geometry/runs/docs-cleanup/inventory.md`.
- **impact:** resolved: 156/167 retained reports moved; the root contains only 11 report/contract exceptions with file-level path constraints.
- **scope:** complete; catalog paths, consumers and byte-identity guard updated without rewriting report content.
- **status:** RESOLVED (`docs-cleanup`, lần tổ chức report 2026-10-08).
- **owner_class:** DOCUMENTATION
- **suggested_wave:** none
- **default_switch_blocker:** NO
- **acceptance:** every catalogued report moved byte-identical; migration map; 0 broken links in living documents; frozen artifacts unchanged.
- **verify:** `cd backend && .venv/Scripts/python.exe scripts/audit_docs_information_architecture.py`

### ISSUE-OPS-TMP-LEFTOVERS-UNVERIFIED
- **description:** `D:/tmp` holds 212 entries left by waves before W19: 210 scripts, logs, output folders and stale worktree copies (one folder contains a `.git`), and two settings backups that were not opened. W19 inventoried them but deleted none, because "unknown" outputs must be kept until verified.
- **evidence:** `docs/evaluation/geometry/runs/w19-docs-organization/inventory/INVENTORY.json` (`temp`, class `UNKNOWN_EARLIER_WAVE`).
- **impact:** disk use and confusion with live worktrees; possible unsaved diagnostics inside.
- **scope:** a verification pass (each entry: duplicate of a committed file, reproducible output, or unique) or the user's decision to discard.
- **status:** OPEN (w19); PARTIAL (w20) — a bounded mechanical pass deleted 8 entries by exact path: 6 files equal to blobs reachable from a ref, 1 empty file and 1 clean clone whose HEAD and refs all exist in this repository (`docs/evaluation/geometry/runs/w20-cleanup-premerge/inventory/DELETION_LOG.json`). 204 entries stay `REVIEW_REQUIRED`: 126 loose files and 76 folders that match nothing in git, and the two settings backups (not opened).
- **cfr_check:** (2026-10-05, `cuboid-final-review`) `D:/tmp` holds exactly the 204 registered entries — none new, none gone; nothing outside the repository deleted (no entry verified anew). Inside `docs/`, two git-ignored `__pycache__` folders were deleted by exact path after a hash check (`docs/evaluation/geometry/runs/cuboid-final-review/inventory/CLEANUP_LOG.json`).
- **owner_class:** OPERATIONS
- **suggested_wave:** housekeeping, any time
- **default_switch_blocker:** NO
- **acceptance:** every entry classified with evidence; deletion only by exact path of verified duplicates or reproducible outputs.
- **verify:** re-run `inventory_cleanup_w20.py` of the W20 run (writes a new inventory; refuses to overwrite).

### ISSUE-OPS-TEST-SUITE-WRITES-FROZEN-EVIDENCE
- **description:** Running the full backend suite in the main working tree rewrites committed evidence. `backend/tests/geometry/test_second_family_live_measurement_reconciliation.py` calls `run_reconciliation()` of `backend/scripts/reconcile_second_family_live_measurement.py` (lines 65 and 165), which writes four files into the frozen run folder `docs/evaluation/geometry/photo-problem-to-scene/second-family-live-measurement-reconciliation/`. Three come back byte-identical; `SOURCE_EVIDENCE_INTEGRITY.json` changes its `note` when the scratch raw-response file is absent. A later test that reads `git status` (`test_second_family_preregistration_evidence_repair.py::test_10_working_tree_co_favicon_deletion_khong_ghi_clean`) then sees a tree dirtier than the user's favicon deletion.
- **evidence:** W19 main-tree run (`docs/evaluation/geometry/runs/w19-docs-organization/verification/logs/PYTEST_FULL_MAIN_TREE_DIRTY.log`); file mtime inside the run window; W19 restored the file to its committed blob `4d9fad55` before staging and did not commit the mutation.
- **impact:** a full run outside a detached worktree mutates frozen evidence that can then be committed by accident, and one test becomes dependent on tree state and test order. Detached clean worktrees (the repository's rule for authoritative runs) are not affected in practice: the change is discarded with the worktree.
- **scope:** `backend/scripts/reconcile_second_family_live_measurement.py` (write to a caller-given directory) and its test (use `tmp_path`, compare instead of writing); no product code, no candidate change.
- **status:** RESOLVED (w20, `4e647861` + `654beda3`) — `run_reconciliation(out_dir)` takes a required output folder and refuses the frozen folder and any folder inside it; the CLI needs `--out`; the tests pass `tmp_path` and check that the frozen folder keeps its hashes and its `git status`. Root cause: the frozen `note` depends on a file outside the repository that no longer exists (`docs/evaluation/geometry/runs/w20-cleanup-premerge/diagnostics/FROZEN_WRITER_REPRODUCTION.json`). A full backend run in the main tree (`8b6a1a3a`) left `git status` identical and `test_10_…` passed with only the user's favicon deletion; fault injections FE1–FE3 caught.
- **owner_class:** TEST
- **suggested_wave:** the next wave that touches backend tests
- **default_switch_blocker:** NO
- **acceptance:** a full backend run in the main tree leaves `git status --porcelain -- docs/evaluation` empty, and `test_10_…` passes in the main tree with only the user's favicon deletion.
- **verify:** `cd backend && .venv/Scripts/python.exe -m pytest -q && git status --porcelain -- ../docs/evaluation`

### ISSUE-OPS-DOCS-FAULT-INJECTION-TESTS-WRITE-LIVING-DOCS
- **description:** Five docs fault-injection tests write into the working tree. `test_fi_07` and `test_fi_08` append a line to `AGENTS.md`, `test_fi_11` to `docs/ROADMAP.md`, and each restores the original text in `finally`; `test_fi_14` and `test_fi_17` create a file under `docs/` and delete it.
- **evidence:** `backend/tests/geometry/test_docs_information_architecture.py` (`test_fi_07`, `test_fi_08`, `test_fi_11`, `test_fi_14`, `test_fi_17`); found by the W20 scan for tests that write outside a temporary folder (`docs/evaluation/geometry/runs/w20-cleanup-premerge/REPORT.md`).
- **impact:** a run killed between the write and the restore leaves a living document changed or a stray file at the docs root, and a concurrent reader (another test process, a docs audit) can see the injected line. No frozen evidence is written, so the rule of `AGENTS.md` §4 holds.
- **scope:** the five tests only (inject into a temporary copy of the files the audit function reads); no product code, no candidate change.
- **status:** OPEN (w20) — registered, not fixed (outside the scope of the W20 issues).
- **owner_class:** TEST
- **suggested_wave:** the next wave that touches the docs tests
- **default_switch_blocker:** NO
- **acceptance:** a full backend run leaves the bytes of `AGENTS.md` and of every file under `docs/` unchanged (hash before and after the run).
- **verify:** `cd backend && .venv/Scripts/python.exe -m pytest tests/geometry/test_docs_information_architecture.py -q` with a hash of `AGENTS.md` and `docs/**` before and after.

### ISSUE-OPS-T1-DOMAIN-SCRIPTS-STALE
- **description:** Eight of the ten T1 scripts in `frontend/package.json` (`test:domain:algorithm`, `binary`, `logic`, `network`, `database`, `web`, `generic`, `tree`) point at informatics domain folders removed by `LEGACY_INFORMATICS_REMOVAL` (2026-09-02); only `shared-ui` and `classroom` still select tests. The geometry domain has no T1 script and no owner entry in `frontend/scripts/impact.mjs`, so a change under `src/simulations/domains/geometry/` makes T0 report `IMPACT_MAPPING_MISSING` and escalate to all of `src/` plus pytest.
- **evidence:** `frontend/package.json` lines 13–22; `node frontend/scripts/impact.mjs --dry --files src/simulations/domains/geometry/scene3d-view.tsx` (2026-10-05, `cuboid-final-review`); `docs/TEST_TIERS.md` (dated note under the tier table).
- **impact:** T1 cannot be run for the only product domain; T0 is slow for geometry edits (it still never selects 0 tests, so no false green).
- **scope:** `frontend/package.json` (drop the eight dead scripts, add `test:domain:geometry`) and the owner tables of `frontend/scripts/impact.mjs`; tooling only, no product code, no candidate change.
- **status:** RESOLVED (run `repo-cleanup`, 2026-10-08) — the eight dead scripts are gone, `test:domain:geometry` (33 files) and `test:domain:semantic` exist; `impact.mjs` lists geometry and semantic in `DOMAIN_TESTS` and maps `frontend/src/simulations/domains/geometry/**` by folder (no `IMPACT_MAPPING_MISSING`). The old verify command passed a frontend-relative path, which the selector never matched; the path is repo-relative.
- **owner_class:** OPERATIONS
- **suggested_wave:** the next wave that touches the test tooling
- **default_switch_blocker:** NO
- **acceptance:** every `test:domain:*` script selects at least one test file, a geometry script exists, and `impact.mjs --dry` maps a geometry file without `IMPACT_MAPPING_MISSING`.
- **verify:** `cd frontend && npm run test:domain:geometry && node scripts/impact.mjs --dry --files frontend/src/simulations/domains/geometry/scene3d-view.tsx`

### ISSUE-DOCS-INVARIANT-ENFORCEMENT-POINTERS-STALE
- **description:** In the numbered invariant table of `docs/ARCHITECTURE_MAP.md` §5, the *enforced at* and *test* cells were written when each row was added. In 22 rows (#1–#8, #10, #11, #14–#16, #18, #20–#26, #29) at least one named file no longer exists, mostly removed with the informatics domain; in #1–#8, #11, #14 and #15 none of the named files exists. The principle of such a row may still hold, but its current lock is not recorded.
- **evidence:** `docs/evaluation/geometry/runs/cuboid-final-review/inventory/DOCS_INVENTORY.json` (`architecture_map_invariant_pointers`: per row, the named files that exist and those that do not); dated note under the §5 heading.
- **impact:** a reader can take a row as test-locked when nothing locks it any more; tests and docs cite rows by number (`#11/#12`, `#14`, `#31`), so the numbering must stay.
- **scope:** per row: name the current lock, or mark the row as retired with the date and the removal that retired it; keep every number. Rows #27–#39 already point at live code.
- **status:** RESOLVED (`cuboid-acceptance`, 2026-10-05) — the count was 24, not 22: #9 and #12 write "như trên" and inherited the dead pointers of #8 and #11. Each of the 24 rows was reconciled against the running system down to the assertion: 9 `CURRENT_ENFORCED` (#1, #2, #3, #8, #9, #11, #21, #22, #29), 1 `CURRENT_UNVERIFIED` (#14 → `ISSUE-OPS-LIVE-OPT-IN-NOT-UNIFORM`), 14 `HISTORICAL_NOT_APPLICABLE` (marked **LỊCH SỬ** in the map, with the product-path reason and the successor row), 0 `VIOLATED`. The pointer cells now name only live files; requirement text kept verbatim; every number kept. Old pointers and the commit that deleted each file: `docs/evaluation/geometry/runs/cuboid-acceptance/results/INVARIANT_RECONCILIATION.json`.
- **owner_class:** DOCUMENTATION
- **suggested_wave:** the next architecture or docs wave
- **default_switch_blocker:** NO
- **acceptance:** `architecture_map_invariant_pointers` reports no missing file for a row that is not marked retired. Met: 39/39 rows, 0 missing files (`cuboid-acceptance`, `results/logs/DOCS_GATES_FINAL.log`).
- **verify:** re-run `docs/evaluation/geometry/runs/cuboid-final-review/diagnostics/inventory_docs_cfr.py --check` (or its `invariant_pointers` function) on the updated map.

### ISSUE-OPS-LIVE-OPT-IN-NOT-UNIFORM
- **description:** Invariant #14 (live evaluation is opt-in) has no lock over `backend/scripts` as a whole. Thirty scripts check `ALLOW_LIVE_AI` and five require `--live` or `--execute-live --confirm-live-execution`. Ban đầu ghi nhận hai script gọi live không cần opt-in: `run_live_gemini_semantic_smoke.py` (2026-08-20, đề Tin học; đã xoá/retire vì không còn consumer hay chức năng hình học) và `run_rectangular_pyramid_live_analyze.py` (2026-09-24; một live Analyze request mặc định, `--offline-eval` opts out instead of in). Vấn đề vẫn MỞ và tiếp tục áp dụng cho script hình học còn lại.
- **evidence:** static probe, part 5 of `docs/evaluation/geometry/runs/cuboid-acceptance/diagnostics/invariant_checks_cacc.sh` (54 scripts listed with their opt-in tokens, `call_gemini` stub and call sites), then scripts read by hand. Not reproduced by a run: that would need a live call and reading `backend/.env`.
- **impact:** running the remaining script by name spends quota without the `ALLOW_LIVE_AI=1` decision the repository requires (`CLAUDE.md` §6). No effect on the product, the learner, the candidate or any acceptance measurement (all made 0 live calls).
- **scope:** `backend/scripts` only: `run_live_gemini_semantic_smoke.py` đã retire; cần bổ sung opt-in cho `run_rectangular_pyramid_live_analyze.py` và thêm một AST test chặn script gọi model mà thiếu opt-in; no product code, no candidate change.
- **status:** OPEN (`cuboid-acceptance`) — registered, partially mitigated by retiring the legacy smoke script, not fully fixed for the pyramid script.
- **owner_class:** OPERATIONS
- **suggested_wave:** the next task that touches `backend/scripts`
- **default_switch_blocker:** NO
- **acceptance:** every `backend/scripts/*.py` that can reach the model aborts without `ALLOW_LIVE_AI=1` (or an explicit live flag), locked by a test.
- **verify:** `bash docs/evaluation/geometry/runs/cuboid-acceptance/diagnostics/invariant_checks_cacc.sh --no-vitest` (part 5) plus the new AST test.

### ISSUE-ARCH-INSPECTOR-COLUMN-RESIZES-CANVAS
- **description:** regular-square-pyramid-w02 moved «Các bước dựng» to a floating panel (`scene3d-floating-panel.tsx`) so opening it no longer resizes the canvas. The inspector (`.geo3d-soi`) still becomes a grid COLUMN at ≥ 1100 px when an object is selected (decision recorded in `global.css` §2: a column does not cover the figure), so selecting an object still narrows the canvas and changes the camera aspect; the drawers («Thành phần», «Đề bài», «Đại lượng») are already overlays.
- **evidence:** `frontend/src/styles/global.css` (`.geo3d-san:has(.geo3d-soi)` grid); the W2 brief asks the floating mechanism to be used "for the information panels where it fits" without naming the inspector.
- **impact:** Presentation only; no wrong value. The causal-restore gate already measures the camera at equal selection states.
- **scope:** `Scene3DExplorer.tsx` (inspector), `global.css`, the causal-restore and inspector browser gates.
- **status:** RESOLVED (regular-square-pyramid-w04, `98b1ce8d` + `c8c49f3c`) — the user did not accept the W3 deferral and asked for one shared mechanism: the inspector is a `BangNoi` like every information panel and the ≥ 1100 px grid column is removed (`scene3d-panels.test.tsx` locks its absence). Browser evidence `runs/regular-square-pyramid-w04/results/W04_PANELS_PROBE.json` (canvas and camera unchanged while opening, closing and selecting; 7 families × desktop, 1366×650, mobile). The visual result awaits the human review (`runs/regular-square-pyramid-w04/REVIEW.md`).
- **owner_class:** ARCHITECTURE
- **suggested_wave:** next UI wave, after the user decides
- **default_switch_blocker:** NO
- **acceptance:** the decided layout, with the browser gates re-measured on desktop and mobile.
- **verify:** `node frontend/scripts/check-scene-controls.mjs …` (extend with the inspector) and the main suite's causal restore.
- **W3 note (regular-square-pyramid-w03):** re-assessed as a presentation choice (no wrong value, no lost operation); still a user decision — the W3 `REVIEW.md` §3 proposes keeping the column on this branch. Not accepted by the user yet.

### ISSUE-ARCH-ASKED-SEGMENT-OVER-EXISTING-EDGE
- **description:** regular-square-pyramid-w03 (H-W2-2) builds the segment whose length the problem asks for (`formation._doan_duoc_hoi`) when no segment, polygon edge or solid face edge joins its two points. The check is on endpoint identity only: a requested segment that lies ON an existing edge without sharing both endpoints (SM with M the midpoint of SA) is built and drawn over that edge.
- **evidence:** `backend/app/simulation/semantic_program/formation.py` (`_canh_da_dung`); no row of the construction-binding corpus or the W1/W2 corpora has this shape (`runs/regular-square-pyramid-w03/diagnostics/PROOF_CACHE_ROW_W03.json`).
- **impact:** Presentation only — two coincident strokes; the value and the label are right.
- **scope:** formation planner (IR level, no coordinates) or the renderer's visual-owner rule.
- **status:** RESOLVED (regular-square-pyramid-w04, `ce44eb38`) — observed in the browser before the fix (`runs/regular-square-pyramid-w04/diagnostics/sm_overlap/before/`: SM drawn over SA). `quantity_annotations.doan_tren_canh` decides exactly (collinear + parameter in [0, 1]) that SM lies on edge SA; the scene only looks the edge id up (`boundary_edge_ids` + `edge_span`, no geometry in `scene3d.py`); the renderer lets the canonical edge own the stroke and highlights only the S–M span when SM is selected; selection, label and provenance kept. Verify: `pytest tests/geometry/test_segment_on_solid_edge.py -q`, `npx vitest run src/simulations/domains/geometry/scene3d-sub-edge.test.ts`, browser `runs/regular-square-pyramid-w04/results/SM_OVERLAP_AFTER_<sha>.json`.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** when a corpus row needs it
- **default_switch_blocker:** NO
- **acceptance:** a requested collinear sub-segment is not drawn twice, with a test on a real program.
- **verify:** `pytest tests/geometry/test_asked_segment_construction.py -q`

### ISSUE-ARCH-REGULAR-TRIANGULAR-RATIONAL-EDGES
- **description:** Points live in ℚ³. An equilateral triangle with rational vertices has side² = 2N·q² (N an Eisenstein norm; never a rational square) and the apex height over it is a rational multiple of √3, so a regular triangular pyramid or regular tetrahedron with a RATIONAL edge ("cạnh đáy bằng 3", "tứ diện đều cạnh a = 2") has no exact layout. Template T8 serves only b² ∈ {2k², 6k²}, h² = 3t² (ASSUMPTION_CERTIFICATE_AMENDMENT §18.2); other rational realisations (N = 7, …) have no canonical frame; the apothem of a regular triangular pyramid is not read.
- **evidence:** `runs/regular-triangular-pyramid-w01/PLAN.md` §1 (brute force), `test_regular_triangular_pyramid.py::test_tam_giac_deu_nguyen_khong_bao_gio_co_canh_huu_ti`, corpus rows U1–U4 (refused with `TEMPLATE_NOT_REPRESENTABLE T8`).
- **impact:** most textbook regular-triangular problems (rational or symbolic edges) are refused honestly, not served; the family is narrow (`product_capability.regular_triangular_pyramid` = `foundation_only`).
- **scope:** a similarity frame (lay out a rational similar copy, scale every measured length by λ with λ² ∈ ℚ, area by λ², volume by λ³) — touches interpreter measures, postconditions, grounding and scene labels; decision of the user 2026-10-07: NOT in this task (risk of silently wrong answers).
- **status:** RESOLVED (run `exact-dimensions`, `de6d3e35`, 2026-10-07) — not by a similarity frame (one λ cannot fix an independent base and height) but by an affine chart + rational Gram metric derived from the text's six edge lengths (`geometry/metric.py`, `assumption_gate.do_luong_cua`); rational, fractional and decimal base + height, base + lateral edge and rational tetrahedron edge are served on the route, radical cases byte-identical; corpus 31 rows, oracle 18/18 (`runs/exact-dimensions/labels.json`, `report.md` §1). Remaining limits, still refused: symbolic sizes, sums of radicals; the metric covers this family only. Verify: `pytest tests/geometry/test_exact_dimensions.py -q`.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** —
- **default_switch_blocker:** NO

### ISSUE-ARCH-REGULAR-TRIANGULAR-MODEL-LAYOUT-UNMEASURED
- **exact-dimensions update (2026-10-07):** the layout restriction is gone — any affinely independent chart is served (axis chart, rough chart, tilted frames); what stays unmeasured is whether the model extracts the sizes and declares the four vertices with literal coordinates. Still 0 model calls.
- **description:** The deterministic route serves a regular triangular pyramid only when the program lays the base on a tilted rational plane (x+y+z=k); prompts, grammar card and schema are unchanged, and no live measurement shows that the model chooses such a layout. Offline evidence uses LLM-style programs written in `test_regular_triangular_pyramid.py`.
- **evidence:** `runs/regular-triangular-pyramid-w01/` (0 model calls; model surface fingerprint `b1714b56…` unchanged).
- **impact:** product reach for this family is unknown; the honest product status is `foundation_only`.
- **scope:** a model-surface change (layout hint) + a pre-registered live measurement with budget — needs the user's decision.
- **status:** OPEN (regular-triangular-pyramid-w01)
- **owner_class:** EVALUATION
- **suggested_wave:** the next task with a live budget
- **default_switch_blocker:** NO

### ISSUE-ARCH-MISSING-SIZE-REASON-ON-AFFINE-CHART
- **description:** A regular triangular pyramid whose text lacks a size (no height, no lateral edge) cannot have a metric (`do_luong_cua` returns None), so a program on a non-Euclidean chart is checked in its chart's Euclidean metric: the template sees no regular figure and the gate refuses with `ASSUMPTION_INVARIANCE_UNPROVEN` (cause UNKNOWN) instead of the precise "the missing size determines the answer".
- **evidence:** `runs/exact-dimensions/labels.json` rows N01/N09/N10; fixture `regular_triangular_pyramid_assumption` (expected INVARIANCE_UNPROVEN/UNKNOWN); browser refusal image `runs/exact-dimensions/images/regular-triangular-pyramid/negative/assumption/desktop/refusal.png`.
- **impact:** refusal is correct; its reason is less informative for the learner.
- **scope:** detect "regular family + missing size" before the chart check and report the determining size.
- **status:** RESOLVED (2026-10-08) — cổng chỉ kết luận khi dependency slice thực tế chứa `measure(volume)`, source
  reader đọc trọn đúng quan hệ T8 và `kich_thuoc_t8` xác nhận kích thước thiếu mà không có mâu thuẫn. Quan hệ
  `V = √3·b²·h/12` tạo chứng minh giải tích trước chart check; N01/N09 trả thiếu `chiều cao`, N10 trả thiếu `AB` và
  `chiều cao`, đều giữ `unsupported` nhưng đổi sang `ASSUMPTION_DETERMINES_ANSWER`/`SOURCE`. Ca mâu thuẫn, target
  khác, quan hệ ngoài vocabulary và tứ diện đều vẫn đi đường fail-closed cũ. Test route + API/pipeline:
  `test_exact_dimensions.py`, `test_mocked_production_e2e.py`.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** with the next change to the assumption gate
- **default_switch_blocker:** NO

### ISSUE-ARCH-TETRAHEDRON-OUTSIDE-POLYHEDRAL-REGION
- **description:** A plain "tứ diện ABCD" (not "đều") is not read as a solid, so its problems stay outside the polyhedral region where the assumption gate refuses (decision U3): they are served without a certificate. Before regular-triangular-pyramid-w01 the same held for "tứ diện đều": "Cho tứ diện đều ABCD có cạnh bằng 3" with a non-regular rational layout was SERVED with V = 5/2 (true value 9√2/4) — that case is now refused (row U2).
- **evidence:** `runs/regular-triangular-pyramid-w01/diagnostics/logs/RED_BASELINE.log` (U2 before the change); attempt to read every "tứ diện" as a pyramid turned three served tetrahedron tests red (trirectangular OABC, circumsphere, scalar data) — dated correction to §18.1.
- **impact:** a non-regular tetrahedron problem whose program realises another configuration can be served with a wrong value (no template certifies it).
- **scope:** templates for the common tetrahedra (trirectangular, "AB, AC, AD đôi một vuông góc") before bringing plain "tứ diện" into the region.
- **status:** OPEN (regular-triangular-pyramid-w01)
- **owner_class:** ARCHITECTURE
- **suggested_wave:** a tetrahedron template task
- **default_switch_blocker:** NO

### ISSUE-ARCH-MOBILE-CANVAS-WHITESPACE-AND-PANEL-SCROLL
- **description:** On mobile (390×844) the canvas is 356×517 CSS px and the camera fits the figure to 68 % of its binding dimension: width-bound families fill 32–57 % of the canvas height (regular triangular pyramid 32 %, regular square pyramid 40 %), so the canvas shows blank bands above and below the figure, and an opened panel (steps, detail) lands below the fold — the learner scrolls between figure and panel.
- **evidence:** `runs/regular-triangular-pyramid-w01` diagnostic browser run (label boxes per family, mobile): fill_w 0.68 for seven families, the rectangular pyramid is height-bound (figure aspect 1.77 > canvas 1.45, fill_h 0.68).
- **impact:** usability on phones; no wrong value.
- **scope / options (decision needed):** (a) canvas height tied to width (e.g. 1.25×) removes the blank band but shrinks the height-bound rectangular pyramid by ~14 % — excluded by the brief ("không áp trần … làm hình nhỏ") and by the W5 answer to W4 R4 ("không trần"); (b) a per-scene height from the figure's projected aspect (no shrink, more code, camera-coupled); (c) overlay the two floating buttons on the canvas again (+~50 px for panels) — reverses the w10 fix that moved them out of the apex's way; (d) a one-row tool bar on mobile (+~55 px) — touches W5 review item R3 (2 × 2 grid). Nothing applied in regular-triangular-pyramid-w01.
- **status:** RESOLVED (run `mobile-canvas-fit`, product `c9bcdcdb`) — waiting for the user's visual review (`runs/mobile-canvas-fit/review.md` E-R1–E-R6). The user asked to choose and implement; option (b) kept, narrowed: on the narrow layout only (≤ 48rem, where panels flow below) the canvas is width × projected figure aspect (same points, display rotation and view direction as the camera fit — `scene3d-view.tiLeKhungHinh`), capped by the available height, floored at 320 px (`scene3d-playback.caoKhungVuaHinh`). Height-bound figures keep the full height (no cap, no shrink); desktop/low screens unchanged; the aspect depends on the scene only, so steps, selection and panels never move the canvas or camera. Measured (`results/MOBILE_LAYOUT_PROBE.json`, 8 families × 5 viewports): portrait canvas 519 → 320–485 px for the seven width-bound families (rectangular pyramid, height-bound, stays 519), figure 0.59–0.73 of the canvas height (before: 0.48–0.60). Found on the way and fixed in the same commit: the current step of a long steps panel left the panel's view while stepping (19/40 runs, desktop too). Residuals: `ISSUE-ARCH-PHONE-LANDSCAPE-CONTROLS-BELOW-FOLD`, `ISSUE-ARCH-ORBIT-LABELS-LEAVE-CANVAS-LOW-SCREEN`.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** — (resolved; human review pending)
- **default_switch_blocker:** NO

### ISSUE-ARCH-PHONE-LANDSCAPE-CONTROLS-BELOW-FOLD
- **description:** A phone held in landscape (844×390) is wider than 48rem, so it gets the desktop layout: floating panels, canvas at the 320 px floor (`CAO_KHUNG_MIN`) because less than that is available, and the play bar (Bước trước · Phát · Bước sau · «Bước n/N») sits below the fold — the learner scrolls ~40 px to reach it, and the top row scrolls away when they do.
- **evidence:** `runs/mobile-canvas-fit/results/MOBILE_LAYOUT_PROBE.json` (`landscape` runs: canvas 320 px at y = 60, controls at y ≈ 392 in a 390 px viewport); unchanged before the D5 change (`diagnostics/baseline_38a19c65/`).
- **impact:** usability in landscape on phones; no wrong value.
- **scope / options (decision needed):** lower the floor only for short landscape viewports (the figure there is height-bound, so this shrinks it — the user's rule against shrinking applies), or keep the floor and pin the play bar to the viewport bottom in that layout (overlaps the canvas bottom band).
- **status:** RESOLVED (run `phone-landscape-layout`, product `d8ad153b` + `95a56a17`) — waiting for the user's visual review (`runs/phone-landscape-layout/review.md` F-R1–F-R7). The user asked for neither option above (no lower floor everywhere, no bar pinned over the figure). Short landscape (`(orientation: landscape) and (max-height: 30rem)`): the controls become a 10rem column beside the canvas (width is the spare dimension); the canvas keeps its height, so the figure keeps its size; the view buttons sit at the top of the column; on widths ≤ 48rem the wide layout is used there (floating panels, one-line top row). 360×640 portrait: narrower button padding keeps the play buttons on one row. Measured at `221ec0a0`: 844×390, 667×375, 844×340 8/8 each, last control at y ≤ 334 px; rotation keeps step/selection/camera 40/40. The 320 px floor is kept: at 667×375 and 844×340 only the blank band under the figure falls below the fold.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** — (resolved; human review pending)
- **default_switch_blocker:** NO

### ISSUE-ARCH-LANDSCAPE-FLOATING-PANEL-COVERS-CANVAS
- **description:** In short landscape the information panels float over the canvas, as on desktop (W4). The canvas there is narrow (640 px at 844×390, 463 px at 667×375), so an opened panel (17–20rem wide) covers part of the figure — about half of the canvas at 667×375.
- **evidence:** `runs/phone-landscape-layout/images/mobile/cross-section/{landscape,landscape_small}/steps_last.png`; the probe keeps the figure in the viewport (`panels.*.figure_visible` = 1) but does not measure overlap by a floating panel.
- **impact:** the learner collapses (one tap) or drags the panel; canvas and camera do not change when it opens (W4 invariant). No wrong value.
- **scope / options (decision needed):** keep (W4 floating design); narrower panels in short landscape (less text per line); or give the panel its own column when open — the canvas would resize and the camera re-aspect on open, breaking the approved W4 invariant "opening a panel does not resize the canvas".
- **status:** OPEN (run `phone-landscape-layout`)
- **final-acceptance (2026-10-09):** the user accepts the current behaviour as temporary UX debt, to prioritise architecture work; not fixed, not a final approval — stays OPEN.
- **frontend-freeze (2026-10-09):** frontend development paused by the user to prioritise the geometry architecture and backend; this item stays OPEN/DEFERRED (not accepted as done, not PASS). Fix only if it blocks verifying geometry capability or using a core function.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** after the user decides
- **default_switch_blocker:** NO

### ISSUE-ARCH-ORBIT-LABELS-LEAVE-CANVAS-LOW-SCREEN
- **description:** On the low screen (1366×650, canvas 435 px) a 120 × 40 px drag on the triangular prism moves point labels past the canvas edge. The default view fills 68 % of the binding dimension, and an orbit can enlarge the projection beyond the remaining margin (known since w11: the playback evidence zooms out before its rotated images).
- **evidence:** `runs/mobile-canvas-fit/results/MOBILE_LAYOUT_PROBE.json` row `triangular_prism/low` `FIGURE_LEFT_CANVAS_AFTER_ORBIT`; identical before the change (`diagnostics/baseline_38a19c65/`); the other 39 family × viewport runs keep the labels inside after the same drag.
- **impact:** the learner may need «Xem lại toàn hình» or a zoom after rotating; no wrong value.
- **scope / options (decision needed):** accept (the reset button exists), or fit by the bounding sphere instead of the default projection (smaller figure on every screen).
- **status:** OPEN (run `mobile-canvas-fit`) — pre-existing, not touched. Evaluated in run `phone-landscape-layout`: one family, one viewport, one 120 × 40 px drag (55/56 other runs keep the labels inside); «Xem lại toàn hình» restores the exact initial camera in 56/56 runs over seven viewports and is always in view. The only shared fix (fit over the orbit sweep / bounding sphere) makes the figure smaller on every screen — an approved invariant — so it waits for the user.
- **final-acceptance (2026-10-09):** the user accepts it as temporary UX debt («Xem lại toàn hình» is the recovery); not fixed, not a final approval — stays OPEN.
- **frontend-freeze (2026-10-09):** frontend development paused by the user to prioritise the geometry architecture and backend; this item stays OPEN/DEFERRED (not accepted as done, not PASS). Fix only if it blocks verifying geometry capability or using a core function.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** after the user decides
- **default_switch_blocker:** NO

### ISSUE-ARCH-CLASSROOM-BAND-CROWDS-PHONE-TOP-ROW
- **description:** The classroom band (`daiLop`: assignment label, the teacher's «Giao cho lớp», the live-class dock or the student's indicator + help button) sits in the scene's top row. On short landscape the row is forced onto one line (`.geo3d-thanh { flex-wrap: nowrap }`, `95a56a17`) while the tool group `.geo3d-thanh-nut` may still wrap inside and the lesson title has `min-width: 0`: the band takes the width, the title shrinks to 0 px (gone), the four tool buttons stack vertically, the row grows to 148–224 px and the canvas and control column are pushed below the screen edge. In narrow portrait (360×640) the band adds one or two rows to the top row and the play bar falls below the edge.
- **evidence:** `docs/evaluation/geometry/runs/final-acceptance/results/CLASS_BAND_PROBE.json` (API stubbed, 0 model calls; teacher idle/live, student live × 8 viewports): branch `95a56a17` 11/24, `main` `38d41588` 5/24, no row passes on `main` and fails on the branch; `images/class-band__student__640x360.png`. Witness: without the band the official probe measures a 36–44 px top row and controls in view on every landscape viewport (`runs/phone-landscape-layout/results/MOBILE_LAYOUT_PROBE.json`).
- **impact:** in a class with an assignment open on a phone (landscape ≤ 667 px wide or with the browser bar, 360 px portrait; teacher during a live session also at 844×390) the learner or teacher scrolls to reach the play controls and loses the lesson title in landscape; no wrong value. Pre-existing on `main` (worse there: also horizontal scroll at 360/390 px).
- **scope / options (proposal, not measured):** in the short-landscape block keep the tool group on one line (`.geo3d-thanh-nut { flex-wrap: nowrap; flex-shrink: 0 }`), give the title a floor (`min-width: 5rem`) and let the assignment label shrink first (`.nav-assignment { flex: 0 1 auto; min-width: 0 }`); default the teacher dock to its existing collapsed state (`live-dock-thu`) at ≤ 48rem. Re-measure with the probe above plus `check-mobile-layout.mjs`.
- **status:** RESOLVED (run `classroom-band-fit`, product `45f5a7f0`) — waiting for the user's review (`runs/classroom-band-fit/review.md` H-1…H-3, C-1…C-4). The proposal above was measured as a prototype: title floor + tool group that neither shrinks nor wraps + band on a second line reached 15/24; the remaining nine cases (640×360, 844×340, 360×640 × three roles) lacked 14–103 px of height under the kept 320 px canvas floor and 44 px touch targets. User decision (2026-10-09): compact classroom chip. Shipped: `.geo3d-ten-bai` `min-width: 4rem`; `.geo3d-quay-lai` no shrink/wrap; short-landscape `.geo3d-thanh-nut` `flex: none; flex-wrap: nowrap`; `NhomLop` (disclosure next to `MenuCongCu`) keeps the band as top-row items on wide screens (`display: contents`) and folds it into one chip on tight screens — the chip carries the read-only class status (`LiveClassStrip tomTat`) and opens the full band in a dropdown anchored to the top row; ≤ 48rem with a chip ⇒ icon-only back button (`aria-label` kept); no chip without a class context. Measured at `6a1801e7` (`results/CLASS_BAND_PROBE.json`): 24/24 (baseline 9/24 with the same probe); scenes without a band 55/56 as before; Tier-A 8/8.
- **residual (tracked here, not fixed):** at 640×360 and 667×375 the chip has room only for the status dot + «…» (34–43 px): live/not live reads by colour; mode, class name and the teacher's help count need one tap (the full text stays in the accessibility tree). A student asking for help takes two taps on tight screens. User decision H-3 pending.
- **frontend-freeze (2026-10-09):** frontend development paused by the user to prioritise the geometry architecture and backend; this item stays OPEN/DEFERRED (not accepted as done, not PASS). Fix only if it blocks verifying geometry capability or using a core function.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** — (resolved; human review pending)
- **default_switch_blocker:** NO

### ISSUE-ARCH-MOBILE-HEADER-TOOLBAR-LAYOUT
- **description:** On phones the scene's top row (back button, lesson title, grouped tools) and the tool bar are functional but not visually finished: the 2 × 2 tool grid in portrait, the truncated one-line title in landscape and the spacing of the control column were shaped for fit, not designed.
- **evidence:** the user's review on 2026-10-09 (brief of run `final-acceptance`); images `runs/phone-landscape-layout/images/mobile/<family>/{portrait,landscape,landscape_small}/layout.png`.
- **impact:** appearance only; every control measured in view and usable (`runs/phone-landscape-layout/results/MOBILE_LAYOUT_PROBE.json`).
- **status:** OPEN — accepted by the user as temporary UX debt (2026-10-09) to prioritise architecture work; no redesign now; not a final approval.
- **classroom-band-fit (2026-10-09):** with a classroom chip on tight screens (≤ 48rem) the back button shows only its arrow (label kept in `aria-label`/`title`) — part of this debt, not a redesign.
- **frontend-freeze (2026-10-09):** frontend development paused by the user to prioritise the geometry architecture and backend; this item stays OPEN/DEFERRED (not accepted as done, not PASS). Fix only if it blocks verifying geometry capability or using a core function.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** a later UI design wave
- **default_switch_blocker:** NO

### ISSUE-ARCH-INFORMATICS-MODEL-SURFACE-AND-IR-VOCABULARY
- **description:** After `repo-cleanup` the remaining Informatics content sits on the measured model surface and in the live IR, both outside what a cleanup may change. (1) Prompts `app/ai/skills/{adapt,analyze,classify,edit,explain,simulate,semantic_analyze,semantic_program}.md` still describe the Informatics product; `adapt`, `edit`, `explain`, `simulate` have no loader in `app/` or `scripts/`, `semantic_analyze`/`semantic_program` serve only the `domain=None` branch of `pipeline.stage_semantic_{analyze,program}` that the product never takes (out-of-domain text fails closed first). (2) The Semantic Program IR keeps the container vocabulary (`ContainerType` array/stack/queue/matrix/map/set/tree_node/graph, container operations, visual bindings) with its interpreter, gates, the 2D `domains/semantic` renderer and their tests (`tests/semantic_program/*`, `test_cross_domain_matrix.py` + `scripts/cross_domain_matrix.py`).
- **evidence:** `backend/cache_identity.lock.json` `components.prompts` = hash of every `skills/*.md` (`runtime_identity.skill_fingerprint`); `image_extraction.SEMANTIC_PROMPT_SKILLS` keys the image cache on `semantic_analyze`/`semantic_program`; `components.synthesis_schema` hashes the IR schema; inventory of run `repo-cleanup`.
- **impact:** no wrong value; dead prompt text and IR vocabulary the geometry product never uses.
- **callers (re-read at run `docs-cleanup`, 2026-10-08):** the count above is short by two — `analyze.md` and `classify.md` have no loader either (only dated comments in `main.py` name them), so **six** prompts are unloaded: `adapt`, `analyze`, `classify`, `edit`, `explain`, `simulate`. `pipeline._call_json` (`app/ai/pipeline.py`) has no caller left. The `domain=None` branch: `pipeline.stage_semantic_analyze` (`load_skill(analyze_skill_for(domain) if domain else "semantic_analyze")`, `SEMANTIC_ANALYZE_SCHEMA`) and `stage_semantic_program` (`skill = program_skill_for(domain) if domain else "semantic_program"`, `grammar_card(domain)` full card); `domain_profile.analyze_skill_for`/`program_skill_for` map every non-geometry domain to the same two skills. Image cache key: `image_extraction.SEMANTIC_PROMPT_SKILLS` (all four semantic/geometry skills). Every `skills/*.md` is in `runtime_identity.skill_fingerprint` → `cache_identity.lock.json` `components.prompts`.
- **scope:** a model-surface wave: delete the six unloaded prompts, `_call_json` and the `domain=None` branch (plus the two `semantic_*` skills and their entry in `SEMANTIC_PROMPT_SKILLS`), prune the IR vocabulary (contract, static check, interpreter, schema export, frontend schema copy, semantic renderer), re-lock the cache identity with a `CACHE_VERSION` bump and re-measure — not a cleanup (briefs of `repo-cleanup` and `docs-cleanup`: no DSL/IR change, no live calls).
- **status:** RESOLVED (run `axo-hybrid-local-model1-finalization-test-consolidation`, 2026-11-20). Step A (CACHE 149): `detect_domain` answers `hinh_hoc` / `out_of_scope`; the `tin_hoc` label, its obligation set, snake_case naming descriptions and `SEMANTIC_ANALYZE_SCHEMA` deleted. Step B (CACHE 150): container memory types (`node_ref` too; `null` kept — a SERVED geometry program declares it), container statements/expressions/conditions, `visual_bindings` + `Visual*Binding`, the eleven informatics obligations and checkers, `INPUT_FACT_KINDS` containers, the full `grammar_card(None)` card, the 2D container renderer of `domains/semantic` and its CSS; schema re-exported, cache identity re-locked. The geometry card is byte-identical and served samples regenerate identically. Consequence: 5 non-served LLM-era geometry programs in frozen artifacts (`dev-results*`, `phase7b-official/hp_a04_009-lan3`, `postfix-confirmation/hp_a02_005-lan2`, `hp_a09_022-lan1`) declared `array`/`map` and no longer parse; artifacts unchanged. Remaining archived-history residue stays under `ISSUE-ARCH-SHELL-INFORMATICS-RESIDUE`.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** the next wave that changes prompts or the IR anyway
- **default_switch_blocker:** NO
- **acceptance:** no `skills/*.md` without a loader; `ContainerType` holds only what the geometry route emits; cache identity re-locked; model surface measured.
- **verify:** `git grep -n "ContainerType = Literal" backend/app/simulation/semantic_program/contract.py` · `ls backend/app/ai/skills`

### ISSUE-ARCH-SHELL-INFORMATICS-RESIDUE
- **description:** Live shell code still carries Informatics-era pieces that need a visual/contract pass: `components/SamplePreview.tsx` maps eleven Informatics `simulation_id`s to preview glyphs; the module-contract fields `threeD` and `specDrift`. Artifact M20 và các comment chỉ trỏ tới chúng đã được dọn ở `docs-cleanup`.
- **evidence:** inventory of run `repo-cleanup` (kept items); `frontend/src/components/SamplePreview.tsx` `KIND_BY_SIM_ID`.
- **impact:** presentation/maintenance only; no wrong value.
- **scope:** a UI pass with a before/after visual check (SamplePreview glyphs, dead geo3d CSS) and a shell-contract pass (`threeD`, `specDrift`); comment edits when those files are next touched.
- **status:** PARTIALLY RESOLVED (run `docs-cleanup`, 2026-10-08) — H-W20-4 (Informatics residue in code) is otherwise closed by run `repo-cleanup`.
  - **Done.** Dead CSS: the nine classes above plus `geo3d-focus`, `geo3d-lead`, `geo3d-tree-type` (12 classes, 17 rules; no product module renders them — the first two are named only by absence tests; parser check: every kept rule identical, page unchanged). `offline-catalog.ts` comment now names the geometry samples.
  - **Kept by decision.** The comments that cite removed measurement scripts state how a value was measured at a named commit; they stay true there (git keeps the script), as `RUN_NAMING.md` rules for old evidence.
  - **Left (needs a visual check or a contract pass):** `SamplePreview.tsx` `KIND_BY_SIM_ID` (eleven Informatics ids; old history entries still render with them), the `threeD` policy (`simulations/renderer.ts`, `types.ts`) and `specDrift` (`SimulationWorkspace.tsx`). Also `frontend/scripts/demo-geometry-interaction.mjs` reads `.geo3d-tree-type`, which the product no longer renders (its `loai` field is always empty).
  - **/13 audit (run `axo-hybrid-local-model1-finalization-test-consolidation`, 2026-11-20): no learner-visible informatics icon or label remains.** `KIND_BY_SIM_ID` is gone (main's 2D illustration system: `previewKindOf` answers `geometry` for every id, so an old history entry gets a geometry family glyph). The catalog holds only geometry samples, and `/api/analyze` is geometry-only. The zero-reader `DOMAIN_COLOR`, `DOMAIN_LABEL` (`algorithm: "Thuật toán"`, …) and `FOCUS_SIM_IDS` were deleted from `data/offline-catalog.ts`. **Historical exception, recorded, not learner-visible:** the 24 informatics rows of `simulations/transport-policy.ts` (only `generic.semantic_program` is ever emitted; `transportModeOf` is keyed by the envelope id) and the informatics members of `Domain` in `simulations/types.ts`. Pruning them changes `transport-policy.test.tsx`/`experience-manifest.test.ts` and the unreachable `OPTIONAL_TRACE`/`RESET_ONLY` control branches, which belongs to a shell-contract pass, not the Model 1 wave.
- **owner_class:** ARCHITECTURE
- **suggested_wave:** the next UI wave
- **default_switch_blocker:** NO

### ISSUE-OPS-HYBRID-PERSISTENCE-FAILURE-UNRECOVERED

- **description:** Two independent offline fake certification attempts hit atomic persistence OSError; cause/errno/winerror
  not recovered. Latest failure has SMOKE24 complete, FULL109 durable rows plus pending snapshot110; no automatic resume/retry.
- **evidence:** `docs/evaluation/geometry/runs/hybrid-ab-pilot-readiness/report.md`, `run.json`; original failed journals retained
  in this task's ignored local scratch, not published as a successful experiment. Fresh certificates subsequently completed312.
- **impact:** a real pilot could stop after a billed response when its final row cannot be committed. Fail-closed operation is
  tested; repeated successful fake runs do not establish storage reliability or identify the environmental cause.
- **status:** OPEN — cause UNKNOWN; no claim of antivirus/sharing-lock cause. No raw exception/traceback retained in docs.
- **owner_class:** OPERATIONS / MEASUREMENT_PERSISTENCE
- **suggested_wave:** inspect local storage/locking before real pilot; accept or resolve risk explicitly, preserve uncertain journals.
- **default_switch_blocker:** YES (live operational acceptance is absent).
- **acceptance:** recover the I/O cause or explicitly approve a documented operational-risk basis; never retry a provider request
  whose state/cost is unknown. Existing historical evidence remains unchanged.

### ISSUE-EVAL-HYBRID-PROMPT-TOKEN-BOUND-UNVERIFIED

- **description:** Hybrid A/B runner reserves actual UTF-8 payload bytes+4096 and a combined3072 output/thinking cap, but
  byte length/provider overhead are not a proven input-token/billed-cost bound. Output truncation with real Gemini thinking is unmeasured.
- **evidence:** `docs/evaluation/geometry/runs/hybrid-ab-pilot-readiness/report.md`, `diagnostics/budget_audit.json`, `run.json`.
- **impact:** strict live billed-budget containment cannot be certified by fake usage; a breach may already be billed before stop.
- **status:** OPEN — offline certification only, live Gemini0; both SMOKE_AB and FULL_AB execution NO-GO.
- **owner_class:** EVALUATION / PROVIDER_ACCOUNTING
- **suggested_wave:** human pilot decision with verified full-request prompt-count basis; explicit approval required for real APIs.
- **default_switch_blocker:** YES (live acceptance not established).
- **acceptance:** independently verified token/overhead accounting within unchanged USD0.60/7, exact approved identities;
  real smoke truncation/thinking/billing reviewed before separate full approval. No automatic retry of unknown-cost requests.

### ISSUE-OPS-BROWSER-SESSION-PROFILE-LEAK
- **description:** `frontend/scripts/browser-runner.mjs` created a Chrome user-data profile `%TEMP%\w12-*` (~50 MB, SwiftShader caches) on every `BrowserSession.open()` and never removed it; a failure inside `open()` left the Chrome process running, and `compiler-scene-suite.openFixture` dropped the session (Chrome kept running to the end of the script) when a step after `open()` failed. One `measure.sh` run opens roughly 150 sessions.
- **evidence:** code (pre-fix `browser-runner.mjs` lines 118, 209, 132–135, 390–395; `openFixture`); reproduction `runs/browser-temp-lifecycle/diagnostics/repro-leak.mjs` (3 sessions ⇒ 3 leaked profiles); inventory `runs/browser-temp-lifecycle/results/TEMP_INVENTORY.json` (671 profiles, 33.5 GB left after the user's partial cleanup; the user reports > 1,700 before it).
- **impact:** fills drive C: (free space went from 1.54 GB to 43.32 GB after the user's partial cleanup); orphaned software-WebGL Chrome processes add load during long probe runs. No wrong value.
- **status:** RESOLVED (run `browser-temp-lifecycle`, `3cb0630a`) — sessions own `<root>/w12-XXXX/{owner.json, profile, tmp}` under `D:/tmp/algosim-browser` (`ALGOSIM_BROWSER_TMP`, `%TEMP%/algosim-browser` fallback), Chrome's own TEMP/TMP point inside the session, teardown kills only the session's process tree and removes the directory on close, failed open, reopen and process exit; a hard-killed runner's directory is removed by the next process after `laOrphan` proves the owner dead. Verified with real Chrome: sequential 5, parallel 3, startup death, in-session error, crash, `openFixture` failure, hard kill — 7/7, `%TEMP%` unchanged (`results/LIFECYCLE_VERIFICATION.json`).
- **residual:** the 671 legacy `%TEMP%\w12-*` profiles (`VERIFIED_ORPHAN`) were deleted after the user's confirmation (run `merge-readiness`, `results/TEMP_CLEANUP.json`: 671 deleted, 0 failed, 0 skipped; C: free 43.87 → 77.43 GB); 229 `%TEMP%\scoped_dir*` (1.3 GB) stay `UNKNOWN` and untouched (any Chromium creates them). Twenty standalone scripts (`certify-*`, `accept-*`, `spot-check-*`, `audit-layout`, `measure-*`, `diagnose-refusal-flake`) still create an un-removed profile per run (other prefixes; none present now) — move them to `BrowserSession` when touched.
- **owner_class:** OPERATIONS / TEST HARNESS
- **suggested_wave:** — (resolved; legacy cleanup is the user's decision)
- **default_switch_blocker:** NO

### ISSUE-OPS-LOCAL-SLM-LINUX-RUNTIME-AND-GGUF-PROVISIONING
- **description:** `LLAMA_CPP_RUNTIME_SPEC` originally pinned only Windows (`llama-b12470-bin-win-cpu-x64.zip`), while the shipped image is `python:3.12-slim` (Linux), and the AxoV9 GGUF had no backup/mirror provisioning path.
- **evidence:** run `model1-integration-readiness`, `MODEL1_INTEGRATION_PLAN.md` §5; updated in Session 1 `model1-text-capability-performance/RUNTIME_RELIABILITY_REPORT.md`.
- **impact:** local Model 1 cannot start in production until hosted GGUF mirror and physical Linux container smoke test are verified.
- **status:** PARTIALLY_MITIGATED_IN_SESSION1 — `local_slm_runtime.py` now pins official Linux Ubuntu x64 `llama-b12470-bin-ubuntu-x64.tar.gz` (`23,536,192` B, SHA-256 `84a3de67...`), adds safe `.tar.gz` extraction + `/proc/<pid>/status` RSS + `LOCAL_SLM_SERVER_BIN`/`LOCAL_SLM_MODEL_PATH`/`LOCAL_SLM_MODEL_BACKUP_DIR`/`LOCAL_SLM_MODEL_MIRROR_URLS` with strict checksum verification (unit-tested); still OPEN for physical Linux container execution (`PHYSICAL_LINUX_EXECUTION = NOT_MEASURED`) and Owner hosting of the `AxoV9` GGUF artifact.
- **owner_class:** OPERATIONS / DEPLOYMENT
- **default_switch_blocker:** YES (for any local-only deployment)

### ISSUE-OPS-LOCAL-ROUTE-CAPACITY-AND-DEADLINE
- **description:** one uvicorn process, one llama-server, `Semaphore(1)`, `DEFAULT_LOCAL_SLM_MAX_QUEUE = 4`; originally had no end-to-end deadline (45 s per inference only) and unbounded semaphore wait.
- **evidence:** `RUNTIME_CAPACITY_REPORT.json`; updated in Session 1 `model1-text-capability-performance/RUNTIME_RELIABILITY_REPORT.md` & `MODEL1_PERFORMANCE_PROFILE.json`.
- **impact:** fail-closed 503/504 under burst load, never a wrong scene; multi-worker deployment still needs shared idempotency store if scaled beyond 1 uvicorn worker.
- **status:** PARTIALLY_MITIGATED_IN_SESSION1 — deadline-aware semaphore acquire (`504 LOCAL_SLM_TIMEOUT`), end-to-end `LOCAL_ROUTE_DEADLINE_S`, env-tunable `LOCAL_SLM_THREADS`/`BATCH_SIZE`/`UBATCH_SIZE`/`PARALLEL_SLOTS`/`MAX_QUEUE`, PID+TID atomic temp files/logs, and `-80%` SLM escalations on Holdout-7 implemented; still OPEN for production capacity target measurement on target Linux hardware (`PHYSICAL_LOW_END = NOT_MEASURED`) and distributed idempotency store.
- **owner_class:** OPERATIONS / BACKEND
- **default_switch_blocker:** YES (for public local-only traffic)

### ISSUE-EVAL-PUBLICATION-SAFETY-SYNTHETIC-TEST-PASSWORDS
- **description:** `check_publication_safety.py --range bc6ff5e33..HEAD` reports 12 `HARDCODED_PASSWORD` (the synthetic local test-account password in frozen `/10`–`/12` browser tools, e.g. `runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/tools/live_browser_acceptance.mjs:85`); `main` itself has 96 pending traceback exceptions.
- **evidence:** `CANDIDATE157_INTEGRITY_AUDIT.json` → `publication_safety`.
- **impact:** blocks a publication-safe merge; not a real credential (example.com accounts on a loopback server).
- **status:** OPEN — owner exception entries or relocation (frozen evidence is not edited by agents).
- **owner_class:** EVIDENCE / OWNER
- **default_switch_blocker:** YES (merge)

### ISSUE-ARCH-PARSER-NOT-IN-SEMANTIC-FINGERPRINT
- **description:** `runtime_identity.py::semantic_environment_fingerprint` includes the parser's *version label* (`LOCAL_GEOMETRY_PARSER_VERSION = local-geometry-parser/3`, unchanged since `/12`) in the Hybrid surface, not the parser/normalizer source; parser changes that alter served envelopes leave the shared hash unchanged (`f9df4bf0…`).
- **evidence:** run `model1-integration-readiness`; Session 1 `model1-text-capability-performance/SHARED_CONTRACT_CHANGE_PROPOSAL.md` Proposal 1.
- **impact:** Model 1 local caches are now automatically invalidated via `compute_model1_semantic_fingerprint()`, but the shared `cache_identity.lock.json` / `CACHE_VERSION` gate still depends on coordinated integration.
- **status:** PARTIALLY_MITIGATED_IN_SESSION1 — `compute_model1_semantic_fingerprint()` implemented and bound into all Model 1 local caches (`build_local_slm_cache_identity`, `build_local_first_cache_identity`, `prepare_local_*_hybrid`) without touching shared contracts; wiring into shared `runtime_identity.py` + `cache_identity.lock.json` proposed in `SHARED_CONTRACT_CHANGE_PROPOSAL.md` Proposal 1 for coordinated Session 1 + Session 2 merge.
- **owner_class:** ARCHITECTURE
- **default_switch_blocker:** NO

### ISSUE-ARCH-CAPABILITY-GAP-WORDED-AS-CLARIFICATION
- **description:** when the parser cannot read a goal and AxoV9 reports the clause unresolved, the learner is asked to "nói rõ quan hệ hình học" although nothing in the problem is ambiguous (Holdout-6 C10, S02, L06).
- **evidence:** `RESIDUAL_FAILURE_TRIAGE.json`.
- **impact:** misleading wording; the refusal itself is correct (fail-closed).
- **status:** OPEN
- **owner_class:** UX / BACKEND
- **default_switch_blocker:** NO

### ISSUE-OPS-CONSTRUCTION-ROUTES-NO-ADMISSION-CONTROL
- **description:** `/api/simulation/construction/{plan,analyze-text}` are mounted unauthenticated and are not gated by `AXO_DYNAMIC_CONSTRUCTION_MODE`. They run CPU-bound searches of up to 2 s in the shared AnyIO threadpool (40 tokens, single uvicorn process, no container CPU/memory limit). Under the GIL, throughput stays flat at about 20 req/s and latency grows with concurrency: R1+O2 p95 is 355 ms at N=1 and 1828 ms at N=8.
- **evidence:** run `optimized-engine-production-hardening`, `receipts/concurrency_test2.json`.
- **impact:** past about 8 concurrent heavy requests, searches start hitting the 2 s clock. They fail closed (refusal, never a wrong answer). Many such requests can also starve the threadpool used by `/api/analyze`.
- **status:** RESOLVED 2026-11-27 (run `optimized-engine-final-runtime-closure`, owner decision): shared per-process admission controller (`construction/admission.py`, K=2, 503 `CONSTRUCTION_CAPACITY_EXHAUSTED` on routes, skip in the `/api/analyze` hook) and `AXO_CONSTRUCTION_ROUTES` off (404, default) / authenticated / open, bounded body/depth/facts, no client advisor escalation. Residual light-route latency under load: `ISSUE-OPS-CONSTRUCTION-GIL-CONVOY-LIGHT-ROUTES`.
- **owner_class:** BACKEND / DEPLOYMENT
- **default_switch_blocker:** YES (before exposing the construction routes or enabling the `/api/analyze` hook in production)

### ISSUE-ARCH-CONSTRUCTION-DEADLINE-COOPERATIVE-ONLY
- **description:** The construction search clock (`max_wall_clock_ms`, request `deadline=`) is checked once per state expansion. One expansion is never interrupted (candidates, operator execution, goal-state L0–L4 replay). Scene3D compile, final L0–L4 and bundle validation run after the search, outside the clock. There is no hard execution timeout or cancellation.
- **evidence:** `receipts/deadline_test2.json`: overshoot p50 0.5–2.8 ms, max 28.6 ms on the 20 heaviest test2 problems; post-search route work p50 8.5, p95 26.9, max 37.7 ms over 112 served problems.
- **impact:** measured overshoot is small, but no hard 2000 ms bound may be claimed.
- **status:** OPEN — a hard bound needs worker/process isolation; not justified by current measurements.
- **owner_class:** BACKEND
- **default_switch_blocker:** NO

### ISSUE-ARCH-CONSTRUCTION-ANSWER-AGREEMENT-TEXT-LEVEL
- **description:** `integration.answers_agree` (Hybrid is the answer authority for the `/api/analyze` hook) compares canonical answer text. Value-equal answers in different representations, e.g. planner `90°` vs Hybrid `cos²=0`, are treated as disagreement, so no plans are attached.
- **evidence:** `INDEPENDENT_GEOMETRY_ACCEPTANCE.json` correction layer: 3/37 text-path problems, all verified value-equal by hand.
- **impact:** fail-closed, so nothing wrong is served, but plans are lost for those problems. The planner and Hybrid also show the angle in different forms.
- **status:** RESOLVED 2026-11-27: exact semantic comparator `construction/answer_equivalence.py` (goal identity, exact monomials, cos² on [0°,90°]); accept3 attachments 34/37 → 37/37, accept4 38/38; 0 false equivalences on 212 probes.
- **owner_class:** BACKEND / UX
- **default_switch_blocker:** NO

### ISSUE-EVAL-E2E-SESSION2-EARLY-EXIT-UNDIAGNOSED
- **description:** In run `search-engine-optimization-model2-v3`, the first E2E attempt of each mode exited without a report, and no output was captured.
- **evidence:** `E2E_RELIABILITY_AND_FAILURE_ANALYSIS.md`. Not reproduced in 20 attempts. Three harness defects that could produce it were fixed: an undrained stdout pipe, no failure receipt, and a 25 s boot deadline. Measured boot is 2.4–2.7 s, so the boot hypothesis is not supported.
- **impact:** low-rate intermittency cannot be excluded from 20 attempts.
- **status:** OPEN (UNDIAGNOSED) — failure receipts now exist, so the next occurrence will be diagnosable.
- **owner_class:** TEST_HARNESS
- **default_switch_blocker:** NO

### ISSUE-OPS-CONSTRUCTION-LEGACY-R0-ROLLBACK-CONCURRENCY
- **description:** `AXO_CONSTRUCTION_SEARCH_ENGINE=legacy` (R0, process-global `tracemalloc`) is still selectable. Under concurrency its memory guard is blind (1/3/15 searches at N=2/4/8), and it stops tracing that someone else started.
- **evidence:** `receipts/concurrency_test2.json`; `test_legacy_guard_concurrency_defect_is_documented`.
- **impact:** it is safe only as a single-request debugging engine. The concurrency-safe rollback is `legacy-r1`.
- **status:** OPEN — keep it documented as debug-only, or remove it after coordinated integration.
- **owner_class:** BACKEND
- **default_switch_blocker:** NO

### ISSUE-EVAL-CONSTRUCTION-R1-RSS-DELTA-UNATTRIBUTED
- **description:** Per-search peak Python allocation is equal across engines (max ≈ 7.8 MB, p95 ≈ 4.1–4.4 MB). Process peak working set is higher with R1+O2 (82–97 MB) than with R0 (67–70 MB) in the concurrency cells.
- **evidence:** `receipts/memory_per_search_test2.json`, `receipts/concurrency_test2.json`.
- **impact:** small and bounded in what was measured. It is not explained (allocator arenas and faster churn are hypotheses), so R1 must not be described as using less memory.
- **status:** OPEN
- **owner_class:** BACKEND
- **default_switch_blocker:** NO

### ISSUE-OPS-CONSTRUCTION-GIL-CONVOY-LIGHT-ROUTES
- **description:** Construction searches are CPU-bound Python threads in the API process. Admission bounds them (K = 2 per process), but light routes still slow down because threads blocked on IO/DB wait to reacquire the GIL (GIL convoy):
  - `/api/health` p50 ~20–26 ms when idle; p95 1.5–2.3 s during construction bursts at K = 2;
  - `/api/auth/me` p95 up to 1.3 s.
  - Every request is still answered; nothing is starved or refused.
- **evidence:** run `optimized-engine-final-runtime-closure`, `receipts/admission_capacity_benchmark_e2852fd04.json` (Windows, 1 uvicorn process).
- **impact:** unreachable with the defaults (`AXO_CONSTRUCTION_ROUTES=off`, `AXO_DYNAMIC_CONSTRUCTION_MODE=off`). It must be fixed or bounded before either is enabled in production.
- **status:** RESOLVED ON THE INTEGRATION BRANCH 2026-11-27 (run `construction-worker-isolation`, owner decision): construction search runs in a bounded persistent process pool (`construction/worker_pool.py`, size = admission capacity, default execution `process`, rollback `AXO_CONSTRUCTION_EXECUTION=inline`). Windows, N=16, K=2: `/api/health` p95 2 292 → 31 ms, `/api/auth/me` 1 016 → 6.5 ms, single-request p50 175 → 140 ms, throughput 6.1 → 7.1 req/s, tree peak 136 → 280 MB. Linux container 4 CPU/4 GiB: 932 → 17 ms. No hard kill of a running job (cooperative clock + caller deadline); see `ISSUE-OPS-CONSTRUCTION-WORKER-LIMITS`.
- **owner_class:** OPS / BACKEND
- **default_switch_blocker:** NO for latency (resolved); enabling construction in production still needs its own review

### ISSUE-OPS-SHARED-BACKEND-VENV-DAMAGED
- **description:** At ~13:36 on 2026-11-27 the shared `D:/Documents/projects/algo-sim/backend/.venv` lost most of Pillow: `PIL` kept 22 of 211 files, then `pillow-13.0.0.dist-info` replaced 12.3.0. An external agent (Antigravity language server) was working on the main repo (ACL checks on `PIL/_imaging.pyd`, clean-venv builds). Every worktree's backend failed to import `app.main`.
- **evidence:** `optimized-engine-final-runtime-closure/e2e/candidate-98072b993` (9 INFRASTRUCTURE failures); `receipts/test_environment_freeze.txt` (the isolated venv used instead).
- **impact:** all backend tests, E2E and T3 that use the shared venv are invalid until it is repaired. Session 2 used an isolated venv (owner decision) and did not modify the shared one.
- **second incident:** at 14:26:25 the isolated venv `%TEMP%/axo_s2_closure_venv` was itself deleted (`pyvenv.cfg`, `Lib/` gone) while a Full T3 was running. This session did not delete it. That T3 is recorded as INVALID (`receipts/full_t3_7f2291fc7_INVALID_isolated_venv_deleted_mid_run.log`). The venv was rebuilt in the session scratchpad from the recorded package list and the T3 re-run. Temp is not a safe place for long-lived test environments while other agents clean it.
- **status:** OPEN. Repair the shared venv only after the agents using it coordinate (pin Pillow to the reviewed version).
- **owner_class:** OPS
- **default_switch_blocker:** NO

### ISSUE-OPS-CONSTRUCTION-WORKER-LIMITS
- **description:** Known limits of the construction worker pool (`construction-worker-pool/1`): (1) a worker death fails every job then running in the same `ProcessPoolExecutor` (each is 503 / DEFERRED, none served); (2) no hard kill of a running job — the deadline is the planner's cooperative clock plus the caller's wait (`AXO_CONSTRUCTION_DEADLINE_MS`, 10 s); (3) a replacement worker after a crash starts cold (~2.5–3.7 s on Windows); (4) with `uvicorn --workers N` each API process has its own pool (N × K processes, ~85 MB each idle).
- **evidence:** `docs/evaluation/geometry/runs/construction-worker-isolation/WORKER_LIFECYCLE_AND_FAULT_ACCEPTANCE.json`, `AGGREGATE_MEMORY_AND_CPU_REPORT.json`.
- **status:** OPEN (documented limits, not defects). Pre-warming a replacement and per-job process isolation are possible follow-ups.
- **owner_class:** OPS / BACKEND
- **default_switch_blocker:** NO

### ISSUE-OPS-PUBLICATION-SESSION2-HISTORICAL-LOG-TRACEBACKS
- **description:** `check_publication_safety.py --range bdade3b20..HEAD` reports 220 `PY_TRACEBACK` hits, all in 11 historical logs committed by Session 2 (`00fd025e8`, run `optimized-engine-final-runtime-closure`: 9 `e2e/candidate-98072b993/*/stderr.log` from the shared-venv Pillow damage, and the two `receipts/full_t3_7f2291fc7*.log`). They came in with the merge `1a7d0d408`; this run's own files have 0 hits (its logs are committed redacted, raw copies kept outside git with their SHA-256). Candidate 159 already carried 20 hits in `optimized-engine-production-hardening/receipts/full_t3_176c70cda.log`.
- **impact:** push is BLOCKED until the owner records publication exceptions (`publication_exceptions.json`, `APPROVED_BY_USER` written by the owner only) or decides otherwise. Historical logs are not edited.
- **status:** OPEN — owner decision. Update 2026-11-27 (run `final-main-sync-release-candidate`): the release range `origin/main..HEAD` flags 12 files / 240 hits (the 11 plus `optimized-engine-production-hardening/receipts/full_t3_176c70cda.log`); all 12 audited from their blobs (no secret / PII) and registered as PENDING scoped entries; the owner command is in that run's `SCOPED_PUBLICATION_EXCEPTION_PROPOSAL.md`.
- **owner_class:** OWNER / PUBLICATION
- **default_switch_blocker:** NO (blocks push, not product behaviour)

### ISSUE-OPS-MAIN-ADVANCED-AFTER-08B40CC3C
- **description:** `main` moved from `08b40cc3c` to `dead8cefb` (landing/Vercel/deploy work, 5 commits) and the main worktree holds further uncommitted deployment edits. The integration branch does not contain them.
- **impact:** before any merge into `main`, merge `main` into the integration branch (or the reverse) and re-run cache identity, re-freeze and Full T3 on that tree.
- **status:** RESOLVED ON THE INTEGRATION BRANCH 2026-11-27 (run `final-main-sync-release-candidate`, owner decision): `main` `9809ece5c` merged into the branch (`4aad4bd84`), re-frozen (`b0bb8e8fa`) and Full T3 PASS on `eb9e7254e`. The branch is not yet merged into `main` (owner authorization).
- **owner_class:** OWNER / INTEGRATION
- **default_switch_blocker:** NO

### ISSUE-EVAL-CUBE-MISSING-MUTATION-IS-NOT-A-NEGATIVE
- **description:** `construction_production_hardening.py::_mutate(kind="missing")` removes the first length premise. For a cube that leaves the lateral edge (`FF' = 2a`), which still determines the cube since P3 (`eef3e4cba`, cube edge equality in the engine). 8 cube "negatives" per split (accept3, accept4) are now served — with exactly the answer of the full problem in 16/16 cases (`construction-worker-isolation/receipts/cube_missing_mutation_check_17db75025.json`).
- **impact:** `WRONG_SERVED = 8` in the prospective summary is a mislabelled negative, not a wrong answer: 352/352 true negatives refused per split.
- **status:** OPEN — the mutation generator should skip premises implied by the solid (harness change, re-label the split's negatives as a new artifact; never edit the old one).
- **owner_class:** EVALUATION
- **default_switch_blocker:** NO

### ISSUE-OPS-E2E-GATEWAY-HOST-REWRITE-CSRF
- **description:** Browser E2E harnesses that serve `dist/` through their own gateway and rewrite the proxied `Host` header to the backend port make every mutating `/api` request fail main's CSRF guard (Origin = gateway, Host = backend ⇒ 403). Fixed in `frontend/scripts/verify-session2-dynamic-construction-e2e.mjs` (`1f998ca7b`); `frontend/scripts/verify-hybrid-product-e2e.mjs` still rewrites Host (not run or changed in run `final-main-sync-release-candidate`).
- **impact:** test harness only; the product and real proxies (vite dev proxy, Vercel / VPS) keep Host or use configured origins.
- **status:** OPEN — apply the same one-line fix to `verify-hybrid-product-e2e.mjs` and re-run its node test when it is next used.
- **owner_class:** OPS / TEST
- **default_switch_blocker:** NO

### ISSUE-OPS-VITEST-LOWERCASE-DRIVE-CWD
- **description:** With a real `node_modules` inside a worktree, `vitest` 4.1.12 fails every file with "Vitest failed to find the runner" when started from a lower-case drive path (`d:\…`, the default of some agent shells); from `D:\…` the same files pass. Worktrees whose `node_modules` is a junction did not show it.
- **evidence:** `docs/evaluation/geometry/runs/final-main-sync-release-candidate/receipts/full_t3_eb9e7254e_INVALID_ENVIRONMENT_lowercase_drive.log`.
- **status:** OPEN (environment) — run T3 / vitest from an upper-case drive path.
- **owner_class:** OPS
- **default_switch_blocker:** NO
