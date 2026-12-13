# FINAL_MASTER_REPORT.md — Semantic Presentation Contract & SS2 Closure (`SPCSC`)

- **Campaign:** `semantic-presentation-contract-and-ss2-closure` (`AXO_SS2_SPCSC`)
- **Worktree / Branch:** `<WT01>` / `feat/geometry-model2-development`
- **Baseline commit:** `b5264a06d2025daea6de729a692cb099381152b2` (`CPPFV`)
- **Locked Source Diff SHA-256 (`backend/app`, `frontend/src` excl. new test files):** `8efa69d30f9a4bda3a96763ff646610f108008c554714194e476f5163d825a9c`
- **Qualification Set SHA-256 (`16` cases):** `111829488f18f1d9bf9b7c6edfce11a7c579a83f77e26c25f510168b879b3705`
- **Closure Verdict:** **`SS2_PRESENTATION_CLOSURE_BLOCKED`**
- **Stop State:** **`SESSION2_SEMANTIC_PRESENTATION_CONTRACT_AND_CLOSURE_REVIEW`**
- **Preserved Boundary Flags:**
  - `OWNER_VISUAL_REVIEW_PENDING`
  - `OWNER_INTEGRATION_APPROVAL_PENDING`
  - `UI_REDESIGN_DEFERRED_TO_INTEGRATION`
  - `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`
  - `CANDIDATE_167_CREATED = NO`
  - `PRODUCTION_DEPLOYMENT_VERIFIED = NO`
  - `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`

---

## 1. Tóm tắt điều hành và Phán quyết Trung thực

Chiến dịch SPCSC đã giải quyết triệt để **toàn bộ các lỗi gốc của tầng trình bày, độ trung thực ngữ nghĩa, nhãn/vòng đời hiển thị, over-highlight, bộ quét rò rỉ đáp số và thông báo cô lập Teacher Step Editor** từ GCRPQ/CPPFV theo cơ chế dùng chung (0 hardcode, 0 chỉnh M0/`Rel98`/`planner.py`), đạt **`85/85` Headless Chromium WebGL**, **`13/13` ca khả dựng** của tập kiểm định SPCSC, **`22/22` bài mẫu chính thức**, **`33/33` ca hồi quy**, **`14+2/16` GCRPQ diagnostic**, **`17+3/20` CPPFV diagnostic** (đóng toàn bộ 5 ca từng hỏng `IH_08/09/10/16/17`), và **`12/12` lớp đột biến validator (`FP=0`)**.

Tuy nhiên, theo đúng kỷ luật khóa 1-shot tại §14 và cổng đóng gói tại §21, chiến dịch kết luận trung thực **`SS2_PRESENTATION_CLOSURE_BLOCKED`** do hai blocker ghi nhận dưới đây (không tự ý sửa mã hoặc nới tiêu chí sau khi chạy tập khóa):

### Danh sách Blocker cụ thể

1. **Blocker 1 — Gate L (`INTERNAL_QUALIFICATION_NOT_PASSED`, Mức độ: `BLOCKER` — Tầng chịu trách nhiệm: `Frozen Planner GoalSpec Inventory + Qualification Fixture`):**
   - **Bằng chứng:** Trong `GENERALIZATION_AND_VALIDATOR_QUALIFICATION.json`, `SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL` (`expected_outcome = "GOAL_VERIFIED"`) trả `planner_status = "UNSUPPORTED_OPERATOR"` (`renderable = False`, `plan_ms = 0.123`).
   - **Nguyên nhân gốc đã kiểm chứng:** Tệp preregistered `spcsc_internal_qualification_set.json` (khóa trước khi sửa mã) khai báo `"goal_kind": "dihedral_angle"` (góc nhị diện có hướng `[E, PU, V] = 120°`), trong khi `operators.py::ALL_GOAL_KINDS` (`SUPPORTED_GOAL_KINDS | RESEARCH_V3_GOAL_KINDS`), `bridge.py:1222` và `planner.py:3184` chỉ hỗ trợ `angle_plane_plane` trong `[0°, 90°]` (`dihedral_angle` mới chỉ tồn tại ở `geometry_functions/registry.py`). Vì vậy `SPCSC_IQ_05` chưa tới tầng trình bày đã bị từ chối ở tiền kiểm toán toán tử của planner đóng băng (`ALL_GOAL_KINDS`).
2. **Blocker 2 — Khiếm khuyết fixture nội bộ trong script `run_spcsc_eval.py` (Mức độ: `MINOR_HARNESS_DEFECT` — Tầng chịu trách nhiệm: `Evaluation Script`, đã giữ nguyên sau lock):**
   - **Bằng chứng:** Trong `metamorphic_invariance_suite` (`3/5` pass), 3 biến thể hình thoi góc tù đạt `3/3`, nhưng 2 biến thể hình nón `meta_cone_unit_a` và `meta_cone_unit_cm_scaled2` trong `_run_metamorphic_suite` (`run_spcsc_eval.py:486-502`) lỗi `KeyError: 'points'` do khai báo nhầm khóa inline `center`/`apex`/`cut_plane` thay cho schema `curved_frame_v1` (`points`/`planes`/`center_label`/`top_label`). Biến thể đơn vị/ký hiệu hình nón thật (`SPCSC_IQ_01` `cm`, `SPCSC_IQ_02` `a`, `CPPFV_IH_10`, `CPPFV_IH_17` và `test_spcsc_semantic_contract.py`) đều đạt `100%`.

---

## 2. Kết quả Tổng hợp Các Nhóm Kiểm Chứng (Không che giấu qua điểm trung bình)

| Nhóm đánh giá | Phạm vi & Số lượng | Kết quả thực đo | Ghi chú kiểm chứng |
|---|---:|---|---|
| Official Axo Samples | `22` ca mẫu | **`22/22` PASS** | `validate_official_sample_scene_presentation` + `0` `"Kết luận mục tiêu"` |
| Regression + Generalization Pool | `33` ca | **`33/33` PASS** | Toàn bộ 19 check + 7 semantic contract check pass |
| Demoted GCRPQ Blind (Diagnostic) | `16` (`14` pos + `2` neg) | **`14/14` + `2/2` PASS** | `16/16` diagnostic pass |
| Demoted CPPFV Holdout (Diagnostic) | `20` (`17` pos + `3` neg) | **`17/17` + `3/3` PASS** | Đóng sạch `CPPFV_IH_08`, `IH_09`, `IH_10`, `IH_16`, `IH_17` |
| Mutation Testing & Empirical FP | `12` lớp đột biến / `5` pool sạch | **`12/12` detected (`FP=0`)** | Phủ G1–G7 + Workstream H (`INIT`/`given` spoofing) |
| Metamorphic Suite (`run_spcsc_eval.py`) | `5` biến thể | **`3/5` PASS** | `3/3` rhombus PASSED; `2` inline cone harness bug (`KeyError: 'points'`) |
| Locked SPCSC Qualification Set (`1-shot`) | `16` (`14` pos + `2` neg) | **`13/14` pos + `2/2` neg (`FAIL`)** | `13/13` ca planner hỗ trợ đạt `19+7` checks + `0` leak; `IQ_05` `UNSUPPORTED_OPERATOR` |
| Headless Chromium WebGL (Zero-port) | `85` ca khả dựng (`SPCSC_IQ_05` skipped) | **`85/85` PASS, `5/5` behaviors** | `16` PNG (`4.781 MiB` < `20 MiB`), `0` console/page error, đã kiểm từng ảnh |

---

## 3. §16 Hiệu năng, Kích thước Payload và Tài nguyên So với CPPFV

- **Chi phí Validator (`validate_student_presentation_output`, 19 check + 7 semantic contract checks) trên `77` ca khả dựng:**
  - SPCSC: `median = 1.351 ms`, `p95 = 2.441 ms`, `max = 3.836 ms`
  - CPPFV baseline (`19` check trên `64` ca): `median = 1.066 ms`, `p95 = 2.103 ms`, `max = 7.149 ms`
  - Độ lệch trung vị `+0.285 ms` đến từ 7 kiểm tra ngữ nghĩa sâu + bộ quét xuất xứ mệnh đề Workstream H (`student_zero_leak`), chi phí đỉnh thực tế giảm từ `7.149 ms` xuống `3.836 ms`.
- **Kích thước `scene3d` JSON payload (`85` ca Chromium):** `median = 37,517 bytes`, `p95 = 65,169 bytes`, `max = 76,166 bytes`.
- **Độ trễ chuyển bước trên DOM UI (`85` ca Chromium):** `median = 139.377 ms`, `p95 = 327.522 ms`, `max = 708.66 ms`, `85/85` `data-webgl-phase="healthy"`.
- **Dung lượng bằng chứng trực quan & Đĩa:** `16` PNG = `4.781 MiB` (giảm từ `19` PNG / `6.308 MiB` ở CPPFV, < ngưỡng `20 MiB`); junction tạm `WT-01/frontend/node_modules` đã gỡ an toàn bằng `cmd /c rmdir`, `D:\` còn trống **`34.07 GiB`**, `MAIN/frontend/node_modules` nguyên vẹn.

---

## 4. §17 Kiểm tra Hồi quy, Điều tra `cs_rect` và Phân tách Kết quả Chạy

### Điều tra lỗi `test_session2_learnable_policy_and_closure.py:250` (`cs_rect`)
- **Nguyên nhân:** Ghi nhận trong CPPFV cho thấy `planner.py:615` sinh chuỗi PSG thô cho `cs_rect` chưa có dấu chấm cuối khi `CRPF` / `GCRPQ` tắt phụ câu mục đích.
- **Hướng xử lý:** Bảo toàn nguyên vẹn `planner.py` đã đóng băng; xử lý chuẩn hóa dấu chấm cuối câu tại tầng trình bày `graph.py::_finalize_step_sentence` khi dựng `PresentationStepGraph`. Kết quả: `test_session2_learnable_policy_and_closure.py` đạt **PASS hoàn toàn**.

### Phân tách trung thực PASS / FAIL / SKIPPED / DESELECTED / NOT_RUN

- **PASS:**
  - `lock_cache_identity.py --verify`: exit `0` (`CACHE_VERSION = "166"`).
  - `npm run build` (`tsc -b && vite build` trong `WT-01/frontend`): exit `0`.
  - Vitest toàn bộ `src/simulations/domains/geometry` + `src/state`: **`111/111` file (`1,480/1,480` test) PASS**.
  - Backend 16-file regression suite (gồm `test_spcsc_semantic_contract.py` + `cs_rect` + `cppfv` + `gcrpq` + `vacl` + `crpf` + `ecq` + `svaf`): **`139 passed`**.
  - Headless Chromium: **`85/85` smoke, `5/5` behavioral suites, `16/16` curated PNG**.
  - `audit_docs_information_architecture.py` & `reproduce_spcsc.py --verify --json`: exit `0` (`ok: true`, kiểm tra lại ở bước xác nhận cuối).
- **FAIL:**
  - `SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL` (`UNSUPPORTED_OPERATOR` ở planner đóng băng).
  - `meta_cone_unit_a`, `meta_cone_unit_cm_scaled2` trong `_run_metamorphic_suite` (`KeyError: 'points'` ở script eval).
- **SKIPPED:**
  - `SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL` trong `render_spcsc_chromium.mjs` do không có `scene3d` khả dựng.
- **DESELECTED:**
  - `0` test bị skip trong suite SPCSC/geometry trên SQLite tại chỗ; các test `@pytest.mark.postgres` không nằm trong run cô lập SS2.
- **NOT_RUN:**
  - Triển khai production PostgreSQL 16 + Linux container + Nginx/Vercel (`PRODUCTION_DEPLOYMENT_VERIFIED = NO`).
  - Đánh giá độc lập H-1 với Gemini live (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`).
  - Huấn luyện mới Model 2 / tạo Candidate 167 (`CANDIDATE_167_CREATED = NO`, `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`).

---

## 5. §18 Bảng Truy Xuất Nguồn Gốc (Traceability Matrix)

| Root cause | General rule | Implementation | Regression coverage | Mutation coverage | Holdout / Qualification evidence | Remaining limitations |
|---|---|---|---|---|---|---|
| Đổi tên mặt phẳng nguồn `(β)` / `(γ)` thành `(P)` (`IH_08`) & alias bịa `(BAC)` (`IH_16`) | Giữ nguyên ký hiệu mặt phẳng/góc và đa giác đáy canonical từ `problem_text` & proof graph | `graph.py` (`_CONTEXT_PLANE_SYM_RE`, `_GREEK_PLANE_ID_MAP`), `educational_presentation.py` (`detect_reused_foot_perp_witness`, `build_plane_angle_witness`), `presentation_adapter.py` | `test_spcsc_semantic_contract.py` (C3, D1), `spcsc-contract-and-visibility.test.ts` | `G3_renamed_source_plane_beta_to_P`, `G4_fabricated_plane_alias_BAC` | `CPPFV_IH_08`, `IH_16`, `SPCSC_IQ_03`, `IQ_04`, `IQ_09` + Chromium `03`, `04`, `05` | Chưa bao phủ `goal_kind="dihedral_angle"` trong planner (`IQ_05`) |
| Trộn tâm đường tròn với điểm trên vành (`"qua H"`, `IH_10`) & sai vai trò đối tượng | Phân tách tuyệt đối tâm (`circle_center`) và điểm biên (`circle_boundary_point`) qua vị trí trên trục & khoảng cách | `educational_presentation.py` (`classify_circle_section_points`), `presentation_adapter.py` | `test_spcsc_semantic_contract.py` (C2) | `G2_circle_center_listed_on_rim`, `G2_center_mislabeled_boundary_role` | `CPPFV_IH_10`, `SPCSC_IQ_01`, `IQ_02`, `IQ_09` + Chromium `06`, `14`, `15` | Khi điểm người dùng trùng tọa độ với đầu mút thiết diện trục (`IQ_10`), nhãn ghép `U ≡ B` |
| Thiếu lập luận kề bù `180° − obtuse` hoặc mất chứng cứ 2 tia | Luôn phát hiện góc đáy tù từ chứng từ metric để gắn supplement và phát tia hữu hạn góc nhị diện | `educational_presentation.py` (`_extract_verified_source_base_angle`, `build_plane_angle_witness`), `presentation_adapter.py` (`angle_witness_meta`, không ghi đè `objects`) | `test_spcsc_semantic_contract.py` (C4) | `G4_obtuse_angle_missing_supplement`, `G4_missing_two_ray_angle_witness` | `CPPFV_IH_16`, `SPCSC_IQ_04`, `IQ_06` + Chromium `03`, `04` | `IQ_05` (true oriented `[E,PU,V]=120°`) bị chặn ở tầng planner `ALL_GOAL_KINDS` |
| Câu filler vô nghĩa sinh ở frontend fallback & dấu chấm thô `cs_rect` | Frontend tôn trọng `pedagogical_subtitle` rỗng; chuẩn hóa dấu chấm cuối tại `graph.py` | `graph.py` (`_finalize_step_sentence`), `scene3d-semantic-policy.ts` (bỏ fallback, mở rộng `_CPPFV_SUBTITLE_FILLER_RE`) | `test_session2_learnable_policy_and_closure.py`, `spcsc-contract-and-visibility.test.ts` | `G5_continuity_filler_subtitle` | `85/85` Chromium DOM clean (`0` filler), `13/13` IQ clean | Các ca mẫu legacy tĩnh không có `semantic_presentation_contract` đầy đủ |
| Rò rỉ nhãn `.geo3d-nhan-mp` `(P)` khi retired (`IH_17`) & over-highlight `solid_main` (`Beat 3`, `quantity`) | Mặt phẳng phụ + badge ẩn/hiện nguyên tử qua `retired_ids`/`hide_after_step`; `solid_main` chỉ highlight ở bước toàn khối | `graph.py` (`equidistant_check` highlight đỉnh), `presentation_adapter.py`, `scene3d-auxiliary.ts`, `scene3d-semantic-policy.ts`, `scene3d-view.tsx` (`stepVisualRoles` cho `nhanMatPhang`) | `spcsc-contract-and-visibility.test.ts`, `test_spcsc_semantic_contract.py` | `G6_wiped_retired_ids`, `G7_whole_solid_over_highlight`, `G1_missing_semantic_contract` | `CPPFV_IH_17`, `IH_04`, `IH_13`, `IQ_11`, `IQ_12` + Chromium `01`, `02`, `04`, `07`, `08` | Bước trung gian rất nhỏ giữa các hình chiếu vẫn phụ thuộc tốc độ render WebGL khi quay màn hình |
| Dương tính giả bộ quét đáp số `ctx_only` ở `INIT`/`given` khi đề trùng đáp số (`IH_09`) & nguy cơ lọt giả mạo `origin="given"` | Đối soát xuất xứ mệnh đề (`_extract_verified_source_premises`, lát cắt cục bộ, chặn `origin="given"` giả mạo và `readout_ids` dư) | `presentation_adapter.py` (`_build_answer_leak_scanner`, `validate_projected_student_bundle`, `readout_ids` trong pre-projection) | `test_spcsc_semantic_contract.py` (H, J3) | `H_cross_subject_spoof_in_INIT_step0`, `H_spoofed_origin_given_quantity` | `CPPFV_IH_09`, `SPCSC_IQ_07` (`13/13` + `17/17` `zero_leak=True`) + Chromium `09` | Bộ quét không phân tích đại số tương đương phức tạp nằm hoàn toàn ngoài regex biểu thức đơn giản |
| Teacher sửa làm sai giả thiết hiện thông báo mơ hồ về lỗi toán học | Phân tách rõ `PREMISE_MUTATING_EXPLORATORY` với thông báo cô lập thử nghiệm và chặn ghi đè bản chuẩn | `construction-step-edits.ts` (handler trước `!isVerifiedStepEditCommitResponse` + alert cô lập tiếng Việt) | `construction-step-edits.test.ts` (`2` test mới) | DB eligibility & UI canonical preservation tests | Live ASGI Teacher Step Editor (`SM/SA = 1/4`) + Student HTTP `403` + Chromium `10`, `11`, `12` | UX nâng cao (ví dụ tách tab thử nghiệm riêng cho giáo viên) để sang pha tích hợp UI |

---

## 6. §19 Bảng Đánh Giá Độc Lập 14 Gate Bắt Buộc (A–N)

| Gate | Tên cổng | Trạng thái | Bằng chứng xác minh |
|---|---|---|---|
| **Gate A** | Frozen research preservation | **PASS** | `Rel98` (`efc30dde...`), `weights_sha256` (`3417fb26...`), `operator_contract_hash_v2` (`be5d09cb...`), `CACHE_VERSION=166`, `M0` đều nguyên vẹn |
| **Gate B** | Source semantic fidelity | **PASS** | `IH_08` giữ `(β)`, `IH_16` giữ `(ABCD)` bỏ `(BAC)`, `IQ_03`/`04`/`09` giữ đúng ký hiệu và đơn vị |
| **Gate C** | Mathematical object-role consistency | **PASS** | `IH_10`/`IQ_01`/`IQ_02`/`IQ_09` tách rạch ròi tâm vs điểm vành (`0` lỗi `"qua H"`), `G2` detection `100%` |
| **Gate D** | Goal witness completeness | **PASS (với biên Gate L)** | `IH_16`, `IQ_04`, `IQ_06`, `IQ_13`, `IQ_14` đủ 2 tia/chứng cứ vuông góc/thiết diện; `IQ_05` ngoài `ALL_GOAL_KINDS` |
| **Gate E** | Three-tier pedagogical language | **PASS** | `0` boilerplate/filler, `0` `"Kết luận mục tiêu"`, `cs_rect` dấu chấm PASS, `85/85` DOM sạch |
| **Gate F** | Construction granularity | **PASS** | DAG folding `MEASURE_GOAL` sạch, giữ bước `OBSERVATION` thực chất, `editable` đúng trên mọi ca khả dựng |
| **Gate G** | Generalized visibility & focus | **PASS** | `solid_main` không highlight ở bước cục bộ (`Beat 3`, dihedral, `quantity`), `IH_17` `(P)` quad + `.geo3d-nhan-mp` ẩn/hiện đồng bộ |
| **Gate H** | Reversible playback & plan switching | **PASS** | `diff=0.0` khi tua lùi trên `IH_10`, `IH_17`, `IH_13`, `Cách 1/3 <-> 2/3` `IQ_12`, live 4-beat `0.05 -> 1.0` |
| **Gate I** | Semantic validator & mutation detection | **PASS** | `19+7` bất biến, `12/12` đột biến phát hiện (`FP=0` trên 5 pool sạch), `median = 1.351 ms` |
| **Gate J** | Answer-leak provenance & fail-closed behavior | **PASS** | `13/13` IQ + `17/17` CPPFV (`IH_09`, `IQ_07` trùng số đo) `student_zero_leak=True`, `2/2` âm fail-closed |
| **Gate K** | Teacher Editor & VACL safety | **PASS** | Live ASGI `SM/SA=1/2` verified, `1/4` cô lập đúng thông báo tiếng Việt + `INELIGIBLE_PREMISE_MUTATED`, Student `403`, `VACL=off` |
| **Gate L** | Locked internal qualification | **FAIL (`INTERNAL_QUALIFICATION_NOT_PASSED`)** | `13/14` dương + `2/2` âm (`SPCSC_IQ_05` lỗi `UNSUPPORTED_OPERATOR` do `goal_kind="dihedral_angle"` ngoài `ALL_GOAL_KINDS`) |
| **Gate M** | Browser acceptance | **PASS (`85/85` khả dựng)** | `85/85` WebGL healthy, `5/5` behaviors pass, `16` PNG (`4.781 MiB`) tự đọc kiểm đủ; `IQ_05` skipped rõ ràng |
| **Gate N** | Source integrity & integration readiness | **CONDITIONAL PASS (Blocked bởi Gate L)** | `139` pytest + `111/1480` Vitest + `build` + `lock_cache_identity` + `audit_docs` + `reproduce_spcsc` xanh; chưa mở rộng `MAIN`/`SS1` |

---

## 7. §20 Trả Lời 20 Câu Hỏi Bắt Buộc

1. **Lỗi từ CPPFV bắt nguồn từ tầng nào?** Chủ yếu từ tầng biên dịch trình bày (`graph.py`, `educational_presentation.py`, `presentation_adapter.py`), tầng chính sách hiển thị/nhãn frontend (`scene3d-semantic-policy.ts`, `scene3d-auxiliary.ts`, `scene3d-view.tsx`, `construction-step-edits.ts`), và một lỗi ngoài phạm vi tầng trình bày ở preregistered fixture `SPCSC_IQ_05` dùng `goal_kind="dihedral_angle"` ngoài `ALL_GOAL_KINDS` của planner đóng băng.
2. **Các lỗi đã được tổng quát hóa hay vẫn xử lý theo từng dạng hình riêng?** Tổng quát hóa 100% qua đồ thị phụ thuộc, chứng từ `chart_metric`, regex phân tích câu đề tổng quát, `classify_circle_section_points`, `build_plane_angle_witness`, và `semantic_presentation_contract/1` (`0` nhánh theo `case_id`, nhãn đỉnh hoặc tọa độ cứng).
3. **Câu văn và hình 3D có cùng nguồn ngữ nghĩa không?** Có — cùng lấy từ `ProofGraph` + `PresentationStepGraph` + `semantic_presentation_contract/1` (`object_roles`, `retired_ids`, `angle_witness_meta`, `visibility_lifecycle`), tránh tình trạng câu chữ nói một đằng mà badge/plane 3D hiện một nẻo.
4. **Cơ chế bảo toàn ký hiệu, đại lượng và đơn vị hoạt động thế nào?** `_CONTEXT_PLANE_SYM_RE` & `_GREEK_PLANE_ID_MAP` giữ `(β)`, `(γ)`, `(R)`, `(P)` từ đề vào tên hiển thị và ID cảnh; `_extract_verified_source_base_angle` + canonical polygon lookup giữ đúng đa giác đáy `(ABCD)`/`(MNPQ)` và góc tù nguồn; hàm sinh cụm cạnh bị chặn xuất số đo nội suy trên bài không văn xuôi.
5. **Validator có phát hiện được câu văn sai dù hình học nội bộ đúng không?** Có — 7 kiểm tra ngữ nghĩa mới phát hiện `(1)` đổi tên mặt phẳng nguồn, `(2)` bịa alias mặt phẳng không có trong đề/graph, `(3)` gọi tâm đường tròn là điểm nằm trên đường tròn, `(4)` thiếu giải thích kề bù góc tù hoặc thiếu 2 tia vuông góc, `(5)` filler rỗng, `(6)` mất `retired_ids`, `(7)` highlight `solid_main` ở bước cục bộ (`12/12` mutation classes bị bắt).
6. **Đã phân biệt đúng các loại góc chưa?** Có — phân biệt góc đường-mặt, góc hai mặt phẳng `[0°, 90°]` (kèm giải thích kề bù `180° − obtuse` khi góc giữa hai tia pháp tuyến nhị diện > 90°), và ghi nhận trung thực ranh giới planner đóng băng hiện chưa hỗ trợ `goal_kind="dihedral_angle"` có hướng `[0°, 180°]` (`SPCSC_IQ_05`).
7. **Mỗi mục tiêu có đủ chứng cứ hình học để học sinh quan sát không?** Có trên mọi loại mục tiêu khả dựng: góc nhị diện/hai mặt phẳng có 2 tia hữu hạn + ký hiệu góc vuông tại chân, mặt cầu ngoại tiếp có điểm cách đều ở Beat 3 + 4 nhịp hình thành, thiết diện có điểm trung gian & cạnh khép kín, chéo nhau có đoạn vuông góc chung.
8. **Các bước dựng đã gần chất lượng bài mẫu ở điểm nào?** Ngắn gọn đúng 3 cấp sư phạm, câu đầu gọn như bài mẫu, ẩn phụ trợ sạch khi hết nhiệm vụ, đối chiếu trực quan `04_...` và `13_sample_vs_generated_circumsphere_parity_sheet.png` tương đồng rõ ràng (`22/22` bài mẫu + `85/85` WebGL).
9. **Có còn câu diễn giải mặc định vô nghĩa không?** Không — đã loại sạch ở cả backend lẫn `scene3d-semantic-policy.ts`, bỏ cơ chế lấp `pedagogical_subtitle` rỗng bằng mô tả chung (`85/85` Chromium DOM sạch).
10. **Số bước dựng có hợp lý về mặt sư phạm không?** Có — giữ tách bước khi cần lập luận quan trọng (trung trực, chân vuông góc, kiểm chứng cách đều), gộp DAG `MEASURE_GOAL` thừa ở đa mục tiêu mà không mất `OBSERVATION` có nghĩa (`13/13` IQ, `17/17` CPPFV diag, `33/33` reg).
11. **Chính sách ẩn hình phụ bao phủ những loại đối tượng nào?** Bao phủ `superseded_math_helper`, `cutting_plane`, `solid_face_plane`, trục/mặt phẳng trung trực/bán kính mặt cầu ngoại tiếp, đoạn phụ chéo mục tiêu, cùng nhãn `.geo3d-nhan-mp` tương ứng thông qua `retired_ids`, `hide_after_step` và `reappear_steps`.
12. **Có còn hiện tượng điểm xuất hiện trước phép dựng không?** Không — kiểm soát bởi `point_provenance`, hoãn lộ giao điểm đường tròn/thiết diện trước khi mặt cắt tác động (`validate_point_provenance_and_visibility` pass `100%` trên mọi pool khả dựng).
13. **Có còn mặt phẳng, nhãn hoặc highlight mồ côi không?** Không — `.geo3d-nhan-mp` gắn trực tiếp `stepVisualRoles.get(o.id)?.visible`, `CPPFV_IH_17` xác minh ảnh & DOM `(P)` tắt hoàn toàn khi retired và bật lại đúng với `Hình phụ`; `solid_main` và `quantity`/`curved_solid` không còn bị lôi vào highlight bước cục bộ.
14. **Các bài đa mục tiêu và đa phương án có hoạt động nhất quán không?** Có — `CPPFV_IH_13` và `SPCSC_IQ_11`/`IQ_12` cô lập từng mục tiêu, thu hồi phụ trợ chéo mục tiêu (`missing_retired_entries = 0`), và `Cách 1/3 <-> Cách 2/3` đổi và khôi phục pixel-đều (`diff = 0.0`).
15. **Bộ quét đáp số đã xử lý được trường hợp dữ kiện trùng đáp số chưa?** Có — `_build_answer_leak_scanner` kiểm xuất xứ mệnh đề (`problem_text`) + lát cắt đối tượng cục bộ và vẫn bắt lỗi giả mạo `origin="given"` hoặc nhét đáp số vào `INIT`/`step_0` (`CPPFV_IH_09` & `SPCSC_IQ_07` đều `student_zero_leak=True`, `2/2` mutation Workstream H bị bắt).
16. **Có làm suy yếu bảo mật hoặc VACL safety không?** Không — Teacher `1/4` bị cô lập `EXPLORATORY_PREMISE_MUTATED` / `INELIGIBLE_PREMISE_MUTATED` với cảnh báo tiếng Việt rõ ràng và không sửa bước chuẩn; Student gọi endpoint chỉnh sửa nhận HTTP `403`; `AXO_VACL_MODE="off"`, `STUDENT_TRAINING_ALLOWED=False`.
17. **Kết quả kiểm định nội bộ mới là gì?** Locked 1-shot `spcsc_internal_qualification_16`: **`13/14` dương + `2/2` âm (`INTERNAL_QUALIFICATION_NOT_PASSED`)**; `13/13` ca trong năng lực planner pass `100%` toàn bộ 19+7 validator, không rò đáp số, `85/85` WebGL; `SPCSC_IQ_05` không qua vì `goal_kind="dihedral_angle"` ngoài `ALL_GOAL_KINDS` đóng băng.
18. **Validator vẫn chưa phát hiện được những loại lỗi nào?** Validator kiểm 19 bất biến cấu trúc + 7 bất biến ngữ nghĩa trên proof/scene/student bundle, nhưng chưa kiểm chứng độc lập đồng thời các yếu tố ngoài đồ thị như: chồng chéo nhãn 2D trên viewport camera cụ thể (ví dụ `U ≡ B` trên `IQ_10`), độ thẩm mỹ bố cục CSS, hay biểu thức đại số biến đổi phức tạp chưa từng xuất hiện dưới dạng chuẩn/chuỗi trong `answers` (cần mở rộng kiểm tra đại số symbolic nếu muốn phủ sâu hơn ở pha sau).
19. **M0, Model 2 và Rel98 có được bảo toàn không?** Có — xác minh bằng hash mật mã trong `tested_source_identity.json` và `reproduce_spcsc.py`: `Rel98` (`efc30dde...`), `weights_sha256` (`3417fb26...`), `operator_contract_hash_v2` (`be5d09cb...`), `CACHE_VERSION=166` giữ nguyên tuyệt đối.
20. **SS2 còn blocker gì trước khi tích hợp SS1 và MAIN?** Còn Blocker 1 (`Gate L = FAIL`: chốt quyết định Owner về phạm vi `dihedral_angle` có hướng `120°` vs `angle_plane_plane` `[0°, 90°]` trong `ALL_GOAL_KINDS`) + Blocker phụ harness cone `run_spcsc_eval.py`, cùng các hạng mục tích hợp liên tầng đã phân ranh (`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` trên `/api/analyze` `MAIN`, nối session thật với `TrustedActorContext`, PostgreSQL + Linux, `UI_REDESIGN_DEFERRED_TO_INTEGRATION`, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`).
