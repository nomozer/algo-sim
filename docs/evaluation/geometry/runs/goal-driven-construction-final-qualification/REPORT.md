# Báo cáo Chiến dịch Goal-Driven Construction & Final Integrated Qualification (`goal-driven-construction-final-qualification`)

**Ngày lập báo cáo:** 2026-12-07 · **Nhánh tích hợp:** `feat/simulation-first-integration` · **Base commit:** `b9673eabe8bcfa7bb40f2a8276872c0261330876` · **Thư mục run:** `docs/evaluation/geometry/runs/goal-driven-construction-final-qualification/`

---

## 1. Tóm tắt điều hành & Trạng thái kết thúc

Chiến dịch hai chu kỳ **Goal-Driven Construction & Final Integrated Qualification** hoàn thành việc xác minh nhân quả và loại bỏ sự phụ thuộc bắt buộc vào đáp số vô hướng cuối cùng khi lập kế hoạch dựng hình, vá dứt điểm toàn bộ rò rỉ phụ thuộc tìm thấy (kể cả lỗi metadata nhân chứng mặt cắt cong `P6_AXIAL_1` phát hiện trong sweep toàn cục), đồng thời thực thi kiểm chuẩn tích hợp cuối cùng trên Windows và container Linux cô lập mạng `4 vCPU / 4 GiB`.

- **Trạng thái kết thúc (`Terminal State`):** `EXIT_B_INTEGRATED_SUBJECT_READY_INDEPENDENT_VALIDATION_PENDING` · **`STOP_AT_OWNER_REVIEW`**
- **Trạng thái khoá & phát hành:**
  - `HYBRID_DEFAULT_CUTOVER_COMPLETE = YES` · `LEGACY_EXECUTION_RETIRED = YES` · `LEGACY_FULLY_RETIRED = NO`
  - `PRODUCTION_DEPLOYMENT_VERIFIED = NO` · `OWNER_APPROVAL_RECORDED = NO`
  - `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`H-1` được giữ nguyên chưa mở, chưa truy cập trong suốt cả hai chu kỳ)
  - `CACHE_IDENTITY_LOCK = PRESERVED_AT_166` (`fe18bab40`); hồ sơ chuẩn bị **`candidate_167_manifest.json`** ở trạng thái **`PROVISIONAL_AWAITING_OWNER_APPROVAL`**
  - `LINUX_4C4G_DOCKER_QUALIFICATION = EXIT_A_LINUX_VERIFIED` (`cgroup_memory_peak_mib = 910.28 MiB`, `oom_count = 0`, `worker_process_leaked = false`)
  - `ORPHAN_LLAMA = 0` trên toàn bộ mọi lượt chạy.

### 1.1. Phân tách rành mạch Dữ kiện đã xác minh · Suy luận · Giả thuyết chưa kiểm chứng

1. **Dữ kiện đã xác minh trực tiếp (Observed & Scripted):**
   - `DynamicConstructionPlanner(mode="v2")` với `compute_scalar_answer=False` đạt **15/15 họ mục tiêu** (`0` lệnh tính vô hướng cuối cùng khi tắt đáp số, `15/15` vượt qua kiểm định L0–L4 chặt `strict_node_replay=True`, quỹ đạo tìm kiếm và số trạng thái mở rộng trùng khớp 100% với chế độ bật đáp số trên cả `M0` và `Rel98`; xem `workstream_d_causal_verification.json`).
   - Nghiên cứu `Rel98` bảo toàn nguyên vẹn hash artifact (`efc30dde...`) & weights (`3417fb26...`), giữ `0` phương án bị mất trên `Prospective_75` (`75/75`) và `Holdout_150` (`116/120 + 30/30`), đạt `CPPFV 17/17 + 3/3` và `17/17` cặp bất biến theo `compute_scalar_answer=False/True` (`workstream_e_ss2_scientific_preservation.json`).
   - Thử nghiệm 4 nhánh Model 1 (Workstream F) xác nhận `Arm_H_NoFallback` (`p11-r2-mixed-q5_k_m | capability_dual_v10_r2`) và `Arm_H_Stabilized_OptInFallback` (`bounded_fallback_r2_v10`) đạt điểm bài toán giống hệt nhau nhưng `bounded_fallback_r2_v10` cho **0/26 ca cứu vãn** trong khi làm P95 trên `Prospective-75_text` tăng từ `3923.39ms` lên `9652.47ms` (`workstream_f_model1_h2h.json`).
   - Toàn bộ bề mặt HTTP đa vai trò (Workstream H: `16/16`), Chromium E2E thật (Workstream I: `16/16` ca `F1`–`F9` + `P13A-PAR-08` đi qua `LOCAL_SLM_GROUNDED` + 3 ca âm tính + Share/RBAC + `13` ảnh WebGL không rỗng), và Docker Linux `4c/4G --network none` (Workstream J: `4/4` kiểm tra hệ thống + `10/10` probe, đỉnh bộ nhớ `910.28 MiB`) đều đạt `EXIT 0` hậu-vá `operators.py`.
2. **Suy luận kỹ thuật có căn cứ (Reasoned Inference):**
   - Do toàn bộ heuristic `M0` và chính sách học `Rel98` (`G1`–`G6`) chỉ đọc cấu trúc đồ thị hình học `State` và `GoalSpec`, việc bỏ hoàn toàn tính vô hướng cuối (`compute_scalar_answer=False`) không làm thay đổi phân bố chọn nhánh hay độ chính xác nghiệm hình học của bộ lập kế hoạch SS2.
   - Việc `bounded_fallback_r2_v10` không phục hồi ca nào (`0/26`) chủ yếu do khi nhánh `r2` ban đầu không trích xuất đủ/đúng trên ca phức tạp hoặc ca ngoài khả năng parser/SLM, lượt gọi thứ hai trên cùng model `0.6B` lặp lại cùng lỗi ngữ nghĩa hoặc vượt trần độ trễ mà không bổ sung tri thức mới.
3. **Giả thuyết / Phạm vi chưa kiểm chứng (`NOT_MEASURED` / `NO`):**
   - Năng lực tổng quát hóa độc lập hoàn toàn trên tập mù **`H-1`** (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`).
   - Hành vi trên hạ tầng **PostgreSQL 16 + môi trường production thực** (`PRODUCTION_DEPLOYMENT_VERIFIED = NO`).
   - Mức cải thiện thực tế của SLM `0.6B` nếu thay bằng model mạnh hơn hoặc tái huấn luyện quy mô mới (bị cấm theo phạm vi ổn định hiện tại để tránh vòng lặp vô hạn).

### 1.2. Phân tách Khóa luận vs Nghiên cứu khoa học / Bài báo

| Hạng mục | Bằng chứng phục vụ **Khóa luận (Hệ thống giáo dục Axo)** | Bằng chứng phục vụ **Nghiên cứu khoa học / Bài báo** |
|---|---|---|
| Trọng tâm đóng góp | Kiến trúc tích hợp Simulation-First end-to-end (VN → Parser/SLM → Source Gate → Planner/Kernel → Scene3D), chiếu không rò rỉ đáp án theo vai trò (`F6`), minh họa coprime không bịa giả thiết (`F4`) | Thuật toán lập kế hoạch dựng hình hướng mục tiêu chứng thực bất biến đáp số (`compute_scalar_answer=False`), chính sách học `Rel98` (`G1`–`G6`) cắt tỉa không mất nghiệm (`0 lost plans` vs `V5` mất `15` trên `Prospective_75` & `21` trên `Holdout_150`) |
| Nguồn bằng chứng chính | `workstream_h_projection_zero_leakage.json`, `workstream_i_final_live_e2e.json`, `workstream_j_docker_linux_qualification.json`, `workstream_f_model1_h2h.json`, `workstream_e` (`cppfv_internal_holdout_20` `17+3`), `workstream_k` (`Legacy-13`) | `workstream_d_causal_verification.json` (`15/15` causal witness-only & paired counterfactual), `workstream_e` (`scientific_paper_evidence`: `Prospective_75` & `Holdout_150` ablation `M0 vs V5 vs Rel98` + `17/17` paired Rel98 answer-independence) |
| Chuẩn đánh giá & giới hạn | Đạt chuẩn sẵn sàng sản phẩm nội bộ (`CPPFV 17/17`, E2E `16/16`, Linux `910.28 MiB`), nhưng bị giới hạn bởi `SLM positive` còn yếu trên đề diễn đạt tự nhiên và chưa kiểm production/PG16 | Định lý thực nghiệm về tính tách rời giữa chứng thực nhân chứng hình học (`L0`–`L4`) và lượng hóa vô hướng; bảo toàn hash bất biến của `Rel98`; chưa công bố kết quả mù độc lập trên `H-1` |

---

## 2. Kiến trúc thực tế Trước và Sau sửa (`Goal-Driven Witness-Only Construction`)

### 2.1. Trước chiến dịch (Answer-Coupled Dependencies tồn tại ở L3, `engine._thu_mo_phong_minh_hoa` và Adapter admission)

```mermaid
flowchart TD
    In1["Đề tiếng Việt (Kể cả đề thiếu số đo hoặc chỉ yêu cầu dựng hình)"] --> P1["Parser / SLM + TypedFactNext /2 + Source Gate"]
    P1 --> E1["engine._thu_mo_phong_minh_hoa: chạy _dung_mot_nhanh CÓ danh sách asks"]
    E1 --> E2["Tính vô hướng kq_* nội bộ qua ask_section_area / measure, sau đó mới XÓA answers={}"]
    P1 --> Pl1["SS2 Planner.plan(): trạng thái -> operators.evaluate_goal_if_witnessed()"]
    Pl1 --> W1["Kiểm tra nhân chứng hình học (thẳng hàng, vuông góc, thiết diện, mặt cầu)"]
    W1 -->|"Luôn chạy tiếp"| S1["BẮT BUỘC gọi MS.sqrt_rational / area_section / CV.the_tich ngay cả trên mục tiêu dựng hình"]
    S1 -->|"Nếu không thuộc miền căn thức"| Fail1["Ném RadicalDomainError / FAIL L3 strict replay"]
    S1 --> I1["integration._agreement: Đòi hỏi plan_answers[q1] khác None + compare_answers EQUIVALENT"]
    I1 --> Ad1["integration._hook_work tính đáp số SS2 rồi _scrub_illustrative_plan_payloads xóa trước khi trả Scene3D"]
```

### 2.2. Sau chiến dịch (Goal-Driven Witness-Only Construction đã khóa sau Cycle 1 & vá `operators.py:3104,3170`)

```mermaid
flowchart TD
    In2["Đề tiếng Việt (Đủ số đo / Thiếu số đo Simulation-First / Chỉ dựng hình)"] --> P2["Parser / SLM (Arm_H_NoFallback) + TypedFactNext /2 + Source Gate"]
    P2 --> E_Sim["Trường hợp Simulation-First minh họa: engine._Dung(_skip_scalar_answers=True) dựng hệ tọa độ nguyên tố cùng nhau, asks=[], guard ask_section_area (and cid in hoi)"]
    P2 --> Pl2["SS2 Planner (M0 / Rel98 G1-G6): truyền compute_scalar_answer = (not illustrative and not construct_only)"]
    Pl2 --> Branch{"compute_scalar_answer?"}
    Branch -->|"False (Dựng hình / Minh họa / Phản chứng)"| WO["operators._witness_only_result(): trả witness_verified=True, answer='', answer_exact={mode:'witness_only', kind/section_type/circle_key}, 0 lệnh gọi sqrt/det3/area/volume"]
    Branch -->|"True (Bài toán số đo chuẩn)"| Exact["Exact Kernel L3 (Fraction, Radical) -> answer_exact + đáp số chính xác"]
    WO --> Ver["verifier.py (L3 strict_node_replay): kiểm tra witness_verified, tập khóa witness_keys không rỗng và khớp trường cấu trúc"]
    Exact --> Ver
    Ver --> Int["integration._agreement & response_projection.py: Student nhận bundle không rò rỉ (0 FINAL_RESULT, 0 đáp án), Teacher nhận oracle nguyên vẹn"]
```

---

## 3. Phân tích Phụ thuộc Nhân quả & Execution Traces đại diện (Workstream A & D)

Theo kiểm định cấu trúc (`workstream_a_architecture_audit.json`) và xác minh nhân quả (`workstream_d_causal_verification.json`):

1. **Case A (Đã vốn dĩ goal-driven từ trước):** `DynamicConstructionPlanner` (`M0`), hàm chấm điểm `Rel98` (`G1`–`G6`), `state.build_initial_frame` (chỉ đọc tiền đề), và nửa đầu các nhánh trong `evaluate_goal_if_witnessed` chỉ phụ thuộc `State` + `GoalSpec`.
2. **Case B (Tính vô hướng không cần thiết trong chứng thực & replay):**
   - *Điểm sửa:* Thêm tham số `compute_scalar_answer: bool = True` vào `evaluate_goal_if_witnessed` (`backend/app/simulation/construction/operators.py:2283`), tách `_witness_only_result(...)` (`L2292-2314`) có `answer_exact_extra` mang siêu dữ liệu cấu trúc thuần túy (`kind`, `section_type`, `circle_key`) cho `construct_curved_section` (`L3169-3171`) và `construct_sphere_plane_circle` (`L3103-3105`).
   - *Replay L3:* `verifier.py:832-848` nhận diện nhánh `witness_only`, kiểm tra `re_eval.get("witness_verified") is True`, tập `re_keys` khác rỗng và bất biến trường cấu trúc (`resolved_object_id`, `xyz`, `vertex_count`, `line_key`, `segment_key`) thay vì so sánh chuỗi `answer`.
   - *Kernel Engine:* `engine._Dung._skip_scalar_answers` bỏ qua `ask_*` khi chạy minh họa, kèm guard `and cid in hoi` tại `engine.py:6274` (`ask_section_area`) và loại bỏ tính sẵn `kq` trong `_thu_mo_phong_minh_hoa`.
3. **Case C (Admission theo đáp số ở Adapter):** `integration.py:148-161` (`_agreement`) và `_hook_work` (`L244-252`, `L334`) cho phép gắn kế hoạch chứng thực hình học khi `scrub_numeric=True` hoặc `SIMULATION_FIRST_ILLUSTRATIVE` nếu mọi mục tiêu đều có `mode="witness_only"` và `witness_verified=True`.
4. **Case D (Tính rồi mới xóa trên cấu hình minh họa):** Đã loại bỏ triệt để bằng việc đặt `compute_scalar=False` ngay từ lúc gọi `plan_for_advisor_mode` trong `_hook_work`, bảo toàn bước `GEOMETRY_CONSTRUCTION` liên tục mà không tạo bước `FINAL_RESULT`.

### 3.1. Các Execution Trace đại diện đã xác minh trực tiếp

| Mã trace / ca | Cơ chế được chứng minh | Diễn biến hệ thống thực tế | Kết quả xác minh |
|---|---|---|---|
| **Trace 1 (`WD_15_FAMILIES`, `D1/D2`)** | `Case B` & `Case C`: Bỏ tính vô hướng trong `evaluate_goal_if_witnessed` | 15 họ mục tiêu (`solid_volume`, `polygon_area`, `distance_point_plane`, `distance_point_line`, `distance_skew_lines`, `angle_line_plane`, `angle_plane_plane`, `angle_lines`, `construct_section`, `section_area`, `construct_intersection_line`, `circumscribed_sphere_radius`, `curved_solid_surface_area`, `curved_solid_volume`, `multi_goal_volume_and_distance`) chạy dưới `compute_scalar_answer=False`. | **0/15** gọi `OP._format_angle_answer`, `format_exact_unit_answer`, `MS.sqrt_rational`, `area_*`, `cos_sq_*`, `det3`, `CV.*`; **15/15** L0–L4 PASS; **15/15** quỹ đạo khớp hệt `compute_scalar_answer=True` trên cả M0 & Rel98 (`workstream_d_causal_verification.json`). |
| **Trace 2 (`E2E_F4_SIMFIRST_CUBOID`)** | `Case D` & `F4` (`SIMULATION_FIRST_ILLUSTRATIVE`) | Hình hộp chữ nhật không cho kích thước, dựng thiết diện `(MNP)`. Bridge dựng khung coprime tổng quát; `engine._Dung` chạy với `_skip_scalar_answers=True`; Planner chạy với `compute_scalar_answer=False`. | HTTP `200`, `SERVED`, `scene_configuration="SIMULATION_FIRST_ILLUSTRATIVE"`, `answers=null` (Teacher cũng `answers={}` không bịa), 1 plan hợp lệ, WebGL không rỗng, play bước hoạt động (`05_student_f4_simfirst.png`). |
| **Trace 3 (`P6_AXIAL_1`, hậu-vá Sweep)** | Vá `operators.py:3169` `answer_exact_extra` cho `construct_curved_section` | Trước vá: `authority.answers == {}` ⇒ `scrub_numeric=True` ⇒ `_witness_only_result` thiếu `kind`/`section_type` ⇒ `SKIPPED / SIMULATION_ONLY_WITNESS_MISSING`. Sau vá: `_witness_only_result(..., answer_exact_extra={"kind": "curved_section3", "section_type": sw.section_type})`. | `answer_equivalence.py:774` khớp `SIMULATION_ONLY_WITNESS_MATCHED`; `verified_construction_for_served_result` trả `ATTACHED`; `test_cicesq_consolidation_and_capability.py` đạt `42/42 PASS` (`task-39960`). |
| **Trace 4 (`E2E_SLM_INVOKED_PARAPHRASE` = `P13A-PAR-08`)** | Tích hợp thật `Local SLM` (`p11-r2-mixed-q5_k_m`, `capability_dual_v10_r2`) | Đề chóp `M.ABC` đáy đều `6a`, `MA=3a`, hỏi góc `(MH, (ABC))` với `H` trung điểm `BC`. Local Parser không khớp trực tiếp ⇒ chuyển SLM (`llama-server`, `slm_inference_calls=1`) ⇒ Source Gate ⇒ Planner ⇒ chiếu Student. | HTTP `200`, `SERVED`, `extraction_mode="LOCAL_SLM_GROUNDED"`, `alt_plans_count=1`, WebGL render đúng (`11_student_slm_invoked.png`), `0` rò rỉ `"30°"`. |
| **Trace 5 (`E2E_F6_NUMERIC_MULTIPLAN`)** | Chiếu hai chiều Student vs Teacher & cache isolation | Đề chóp `S.ABC` (`2a√5/5`): Student nhận `audience="student"`, `answers=null`, `alt_plans_count=2`, `0` token đáp án trong DOM/HTTP; ngay sau đó Teacher nhận `X-Algosim-Cache: hit` kèm `answers={"q1": "2a√5/5"}` không nhiễm độc cache. | `0` rò rỉ Student (`workstream_h`: `16/16`), Teacher bảo toàn oracle (`07_student_f6_multiplan.png`, `12_teacher_internal_answers.png`), Share URL `/s/...` cũng `0` rò rỉ (`13_guest_shared_readonly.png`). |
| **Trace 6 (`E2E_NEG_P12L_NEG_01`, `02`, `FRUSTUM`)** | Fail-closed với thiếu số đo bán phần, mâu thuẫn & ngoài phạm vi | `NEG_01` (đáy `5a`, thiếu `SM`, hỏi thể tích) -> `REFUSED / MISSING_DIMENSION`; `NEG_02` (tam giác vuông `6a, 8a, 5a`) -> `REFUSED / INCONSISTENT_FACTS`; `FRUSTUM` (hình nón cụt) -> `REFUSED / FAIL_CLOSED_NO_FALLBACK`. | Cả 3 từ chối an toàn cả trên Windows E2E (`workstream_i`) và Docker Linux (`workstream_j`, `wrong_served=0`). |

---

## 4. Ma trận năng lực chuẩn 9 cột (`F1`–`F9`, `SLM_INVOKED` & `NEG`)

| Capability | Semantic | GoalSpec | Answer dependency | Planner | Witness | Geometric verification | Scene3D | Live verdict |
|---|---|---|---|---|---|---|---|---|
| **F1 — Dựng hình thuần (Midpoint)** | `LOCAL_DETERMINISTIC_PARSER` → `TypedFactNext /2` → Source Gate | `construct_point(M)` | Đã gỡ (`compute_scalar_answer=False`, chỉ witness tọa độ & tỉ lệ) | `DynamicConstructionPlanner(v2)` sinh 1 phương án không cần `sqrt` | `point:M` kèm `xyz` chính xác | L0–L4 `strict_node_replay=True` PASS | WebGL render đầy đủ, playback Step 0→cuối (`02_student_f1_midpoint.png`) | **PASS** (`E2E_F1_MIDPOINT`, `http_ms=304.4`) |
| **F2 — Lăng trụ xiên (Oblique Prism)** | `LOCAL_PARSER_AFTER_V3_NORMALIZER` (chiếu `A'` lên `H` là trung điểm) | `solid_volume(ABC.A'B'C')` | Không còn phụ thuộc giả trong dựng khối nền; chỉ đo ở bước đọc cuối cho Teacher | M0 + Rel98 dựng khối từ tiền đề | `polyhedron_volume` witness | L0–L4 PASS; không bịa `answers` khi chiếu Student | Chuyển đổi nhiều phương án (`alt_plans_count=2`, `03_student_f2_oblique_prism.png`) | **PASS** (`E2E_F2_OBLIQUE_PRISM`) |
| **F3 — Thiết diện chứa nhãn phẩy (Primed Section)** | `LOCAL_DETERMINISTIC_PARSER` xử lý `P', Q', I` trên lập phương phẩy | `section_area(P', Q', I)` / `construct_section` | Đã gỡ cho nhánh dựng/xác định thiết diện; diện tích `16a²` ẩn hoàn toàn khỏi Student | Sinh tuần tự các đoạn giao tuyến khép kín | `section` witness (`vertex_count >= 3`) | `L3` kiểm chứng bảo toàn cạnh biên trên mặt khối (`P6_AXIAL_1` cũng vá xong) | Playback & highlight mặt cắt trơn tru (`04_student_f3_primed_section.png`) | **PASS** (`E2E_F3_PRIMED_SECTION`) |
| **F4 — Simulation-First không số đo (Illustrative)** | `LOCAL_DETERMINISTIC_PARSER` cho phép minh họa khi đề thiếu hoàn toàn kích thước | `construct_section((MNP))` | **0 phụ thuộc đáp số:** `engine._Dung(_skip_scalar_answers=True)`, `asks=[]`, `compute_scalar=False` | Lập kế hoạch dựng hình trên khung coprime tổng quát | `witness_only` + section vertices | L0–L4 PASS; không đổi giả thiết vuông/song song; Teacher & Student đều `answers={}` | Hiển thị `SIMULATION_FIRST_ILLUSTRATIVE`, `0` bước `FINAL_RESULT` (`05_student_f4_simfirst.png`) | **PASS** (`E2E_F4_SIMFIRST_CUBOID` + `CPPFV` / `D3`) |
| **F5 — Hình học cong & fail-closed (Curved)** | `LOCAL_DETERMINISTIC_PARSER` / hạ bậc cục bộ mặt cầu, nón, trụ | `curved_solid_surface_area` / `construct_curved_section` / `frustum` | Đã vá `operators.py:3104,3170` bổ sung `kind`/`section_type` thuần cấu trúc cho `witness_only` | Tạo nhân chứng mặt cầu / thiết diện cong; từ chối khối không tên hoặc nón cụt | `curved_section3` / `circle3` / `sphere` witness | L0–L4 & `answer_equivalence` khớp `SIMULATION_ONLY_WITNESS_MATCHED` | Mặt cầu `36πa²` ẩn đáp số với Student (`06_student_f5_sphere.png`); `E2E_NEG_FRUSTUM_REFUSED` từ chối sạch | **PASS** (`E2E_F5_CURVED_SPHERE`, `P6_AXIAL_1` 42/42) |
| **F6 — Multi-plan & Chiếu đa vai trò (Numeric QA + Role Projection)** | `LOCAL_DETERMINISTIC_PARSER` + `response_projection.py` (`student-construction-bundle/1`) | `distance_point_plane(A, (SBC))` | Lập kế hoạch & kiểm L3 độc lập với đáp số; chỉ Teacher/Admin thấy oracle `2a√5/5` | Sinh 2 phương án hợp lệ (`alt_plans_count=2`) | `distance_point_plane` + chân đường cao | FIX-03 `validate_projected_student_bundle` `0` vi phạm | DOM Student `0` token đáp án (`07`), Teacher có đáp số (`12`), Share read-only `0` rò rỉ (`13`) | **PASS** (`WS-H 16/16`, `WS-I` Multi-role) |
| **F7 — Góc nhị diện (Dihedral Angle)** | `LOCAL_DETERMINISTIC_PARSER` | `angle_plane_plane((SBC), (ABCD))` | Chứng minh nhân chứng 2 tia vuông góc giao tuyến trước; không tính góc ở `compute_scalar_answer=False` | M0/Rel98 chọn cặp tia dựng vuông góc tối ưu | `dihedral_ray_witness` + giao tuyến | L3 kiểm chứng trực giao với giao tuyến; `0` lỗi góc bệt/góc bù | Switcher chuyển 2 plan ổn định (`08_student_f7_dihedral.png`) | **PASS** (`E2E_F7_DIHEDRAL_ANGLE`, `WS-D`) |
| **F8 — Khoảng cách đường chéo nhau (Skew)** | `LOCAL_DETERMINISTIC_PARSER` + `SimulationGoalSpecV2.target_lines` | `distance_skew_lines(SB, AD)` | Chứng minh đường vuông góc chung bằng tọa độ & vuông góc hình học (`0` gọi `sqrt` khi tắt đáp số) | Sinh 3 phương án (`alt_plans_count=3`), gồm `CPPFV_IH_09` | `common_perpendicular` witness (`segment_key`) | `verify_full_proof_and_scene` + kiểm tra trực giao 2 chiều | Đổi plan & playback qua 3 phương án thành công (`09_student_f8_skew.png`) | **PASS** (`E2E_F8_SKEW_DISTANCE`, `CPPFV_IH_09`) |
| **F9 — Bất biến đồng dạng (Similarity)** | `LOCAL_DETERMINISTIC_PARSER` cho `Vẽ hình lập phương ABCD.A'B'C'D'` | `construct_solid` | Khung tọa độ coprime mặc định bất biến dưới co giãn tỉ lệ, `answers={}` | Dựng trực tiếp từ tiền đề hình lập phương | Khung đỉnh + mặt lập phương | L0–L4 PASS với `scene_configuration=SIMILARITY_SCALE_ILLUSTRATIVE` | RenderWebGL chuẩn tỷ lệ lập phương (`10_student_f9_similarity.png`) | **PASS** (`E2E_F9_SIMILARITY_CUBE`) |
| **SLM_INVOKED — Paraphrase qua Model 1** | `LOCAL_SLM_GROUNDED` (`p11-r2-mixed-q5_k_m \| capability_dual_v10_r2`, `slm_inference_calls=1`) | `angle_line_plane(MH, (ABC))` | Source Gate xác thực trích dẫn nguyên văn trước khi planner nhận `GoalSpec` | Sinh plan dựng hình chiếu và góc | `line_plane_angle_witness` | L0–L4 PASS; Student `0` rò rỉ `"30°"` | Hiển thị WebGL hợp lệ (`11_student_slm_invoked.png`), cả Windows & Linux | **PASS** (`E2E_SLM_INVOKED_PARAPHRASE` / `P13A-PAR-08`) |
| **NEG — Từ chối an toàn (Missing H / Contra / Frustum)** | Parser phát hiện thiếu `SM` / tam giác trái định lý Pytago / khối ngoài hỗ trợ | Từ chối trước hoặc tại Source Gate / Kernel | Không có đáp số bịa; `Simulation-First=on` vẫn từ chối đề thiếu số đo bán phần khi hỏi tính số đo | Không kích hoạt tìm kiếm sai | Không tạo witness sai | `MISSING_DIMENSION` / `INCONSISTENT_FACTS` / `FAIL_CLOSED_NO_FALLBACK` | UI hiển thị từ chối rõ ràng, không tạo canvas giả, `wrong_served=0` | **PASS** (`3/3` UI NEG, `2/2` Linux, `3/3` CPPFV neg) |

---

## 5. Tổng hợp kết quả các Workstream Kiểm chuẩn (D → M)

### 5.1. Workstream D — Kiểm chứng Nhân quả Goal-Driven & Witness-Only (`15/15` họ mục tiêu)
- **Thời gian chạy hậu-vá:** `11.916s` · **Toàn bộ check (`all_checks_passed`):** **`True`** (`workstream_d_causal_verification.json`).
- **D1 (`compute_scalar_answer=False`):** Cả **15/15** họ đều ghi nhận **`0` lệnh gọi tính vô hướng cuối** (trong khi bật `True` gọi từ `4` đến `80` lệnh trên từng bài toán có số đo) và đạt **15/15 `L0–L4` `strict_node_replay=True` PASS**.
- **D2 (Paired Counterfactual):** **15/15** cặp `False vs True` đạt `plan_count`, `operator_lineage`, `witness_keys`, `step_counts` và `expanded_states` trùng khớp 100% trên cả `M0` và `Rel98`.
- **D3 & D4:** Xác nhận 2 bộ tọa độ đồng dạng coprime minh họa khác nhau đều phục vụ `answers={}` bất biến với hoán đổi nhãn đỉnh/thứ tự mệnh đề; từ chối chặt đề thiếu số đo bán phần & mâu thuẫn khi tắt minh họa; `compare_answers` từ chối fail-closed mọi chứng chỉ giả mạo.

### 5.2. Workstream E — Bảo toàn Nghiên cứu `Rel98` & `CPPFV 17+3`
Theo `workstream_e_ss2_scientific_preservation.json` (chạy hậu-vá `74.602s`):
- **Khóa bất biến:** `rel98_artifact_sha256` (`efc30dde...`), `rel98_weights_sha256` (`3417fb26...`), `operator_contract_hash` (`a6dd514b48a50638`) và `operator_contract_hash_v2` (`be5d09cbf387319c`) khớp 100%.
- **CPPFV Internal Holdout (`17 + 3`):** `17/17` bài toán dương tính đạt đủ 19 tiêu chí trình bày & 0 rò rỉ; `CPPFV_IH_09_SKEW_MULTIPLAN` (`3` phương án) đạt; `3/3` bài âm tính từ chối an toàn; **`17/17` bài dương tính đạt quỹ đạo bất biến 100% khi tắt đáp số (`paired_answer_independence_passed="17/17"`)**.
- **Bảng đối chứng Ablation (`M0` vs `V5_Shipped` vs `Unified_Rel98_Consolidated`):**

| Tập dữ liệu | Nhánh (`Arm`) | Giải đúng / Từ chối | Tổng plan hợp lệ | Plan mất vs `M0` | Method mất vs `M0` | Expanded mean (`p95`) | Wall `mean / p95` (ms) | Policy calls / skipped |
|---|---|---|---|---|---|---|---|---|
| `Prospective_75` | `M0_Symbolic_Certified_Deep` | `75/75` pos (`0` false) | `160` | `0` | `0` | `26.013` (`129`) | `141.51 / 364.27` | `0 / 0` |
| `Prospective_75` | `V5_Shipped` | `75/75` pos (`0` false) | `142` | **`15` mất** | **`16` mất** | `21.427` (`129`) | `93.29 / 285.79` | `241 / 0` |
| `Prospective_75` | **`Unified_Rel98_Consolidated`** | **`75/75` pos (`0` false)** | **`162`** | **`0`** | **`0`** | **`26.653`** (`129`) | `92.33 / 415.13` | `222 / 295` |
| `Holdout_150` | `M0_Symbolic_Certified_Deep` | `116/120` pos · `30/30` neg | `232` | `0` | `0` | `13.673` (`47`) | `96.17 / 153.25` | `0 / 0` |
| `Holdout_150` | `V5_Shipped` | `116/120` pos · `30/30` neg | `206` | **`21` mất** | **`21` mất** | `12.873` (`46`) | `97.80 / 143.76` | `778 / 25` |
| `Holdout_150` | **`Unified_Rel98_Consolidated`** | **`116/120` pos · `30/30` neg** | **`232`** | **`0`** | **`0`** | **`11.547`** (`38`) | **`82.89 / 103.50`** | `341 / 556` |

### 5.3. Workstream F — Đối chứng 4 nhánh Model 1 & Quyết định `bounded_fallback_r2_v10`
Chạy tuần tự không tranh chấp CPU với `llama-server.exe` thật (`ORPHAN_LLAMA=0`, `workstream_f_model1_h2h.json`):

| Tập dữ liệu | `Arm_H_NoFallback` (`p11-r2-mixed` \| `capability_dual_v10_r2`) | `Arm_H_Stabilized_OptInFallback` (`bounded_fallback_r2_v10`) | `Arm_D_Incumbent_AxoV10R_P8S` (`axo-v10r` \| `compact_tuple_v10`) | `Arm_V9_StableRef` (`axo-v9` \| `v9_dict`) | Ghi chú phục hồi & p50/p95 (`NoFallback` vs `OptInFallback`) |
|---|---|---|---|---|---|
| `Phase12_Live_24` | `22/24` (Par `18/18`, SLM `0/2`, `0` wrong, `0` leak) | `22/24` (`fb=0/1`, `0` leak) | `22/24` (`0` wrong, `0` leak) | `22/24` (`0` wrong, `0` leak) | `p50/p95`: `48.77/4093.36` vs `45.13/3768.67 ms` (`fb=0/1`) |
| `PERT-ABC` | `18/18` (Par `15/15`, `0` wrong, `0` leak) | `18/18` (`fb=0/0`, `0` leak) | `18/18` (`0` wrong, `0` leak) | `18/18` (`0` wrong, `0` leak) | `p50/p95`: `39.58/61.78` vs `34.25/48.72 ms` |
| `Primitives_Compositional_12` | `12/12` (Par `9/9`, `0` wrong, `0` leak) | `12/12` (`fb=0/1`, `0` leak) | `12/12` (`0` wrong, `0` leak) | `12/12` (`0` wrong, `0` leak) | `p50/p95`: `52.27/3663.43` vs `54.16/4454.90 ms` (`fb=0/1`) |
| `Phase13_PostPub_54` | `51/54` (Par `38/39`, SLM `1/3`, `0` wrong, `0` leak) | `51/54` (`fb=0/4`, `0` leak) | `51/54` (`0` wrong, `0` leak) | `51/54` (`0` wrong, `0` leak) | `p50/p95`: `44.81/2659.36` vs `44.38/5301.28 ms` (`fb=0/4`) |
| `Prospective-75_text` | `28/54` (Par `26/26`, SLM `2/28`, `0` wrong, `0` leak) | `28/54` (`fb=0/20`, `0` leak) | `28/54` (`0` wrong, `0` leak) | `28/54` (`0` wrong, `0` leak) | **`p50`: `1715.0 -> 2468.4ms` · `p95`: `3923.39 -> 9652.47ms` (`fb=0/20`)** |

- **Peak RSS (`llama-server`):** `Arm_H_NoFallback = 871.0 MiB` · `Arm_H_Stabilized_OptInFallback = 864.54 MiB` · `Arm_D = 869.34 MiB` · `Arm_V9 = 868.41 MiB`.
- **Kết luận định lượng:** Trên tổng **26 lượt kích hoạt fallback** của `bounded_fallback_r2_v10`, số ca phục hồi thành công là **`0/26`** trong khi làm p95 trên `Prospective-75_text` tăng gấp **2.46 lần** (`3923.39ms -> 9652.47ms`). Cấu hình giữ `bounded_fallback_r2_v10` **TẮT mặc định** (`DEFAULT_LOCAL_SLM_WIRE_FORMAT = "v9_dict"`, tuyến tích hợp khuyến nghị `Arm_H_NoFallback` với đường `opt-in` bảo toàn) được xác nhận bằng thực nghiệm.

### 5.4. Workstreams H, I, J, K, G4, Candidate 167 & M
- **Workstream H (Multi-Role HTTP Zero-Leak):** **`16/16 checks PASS`** (`anonymous` 401/200 không lộ đáp án; cache MISS/HIT hai chiều giữa Teacher/Admin/Student/Pending Teacher không nhiễm độc cache; Simulation-First Teacher & Student đều không bịa số; History/Library/Share không rò rỉ đáp án hay vi phạm FIX-03).
- **Workstream I (Live Chromium E2E trên `backend/app` + `frontend/dist` đã đóng băng):** **`16/16` ca PASS** (`F1`–`F9` + `E2E_SLM_INVOKED_PARAPHRASE` [`P13A-PAR-08`, `LOCAL_SLM_GROUNDED`, `slm_inference_calls=1`] + `NEG_01`/`NEG_02`/`FRUSTUM` + `pending_teacher` + `teacher`), Share read-only PASS, RBAC diagnostics (`guest=401, student=403, teacher=403, admin=200, runtime={hasAt:false, hasAns:false}`), `258` HTTP requests, **`0` page/console/network/unexpected HTTP errors**, `13` ảnh chụp PNG không rỗng, `ORPHAN_LLAMA_AFTER_E2E=0`.
- **Workstream J (Docker Linux `4c/4G --network none`):** **`EXIT_A_LINUX_VERIFIED` PASS** (`29.10.1 linux`, image `sha256:614de08fe5317d8caac65ec01ef1a0d262624d72fbed17278972432c277f7cf6`): `4/4` checks (`fastapi_health_200`, `student_zero_leak_projection_linux`, `witness_only_goal_verification_linux`, `p13a_par_08_slm_grounded_linux`), `10/10` probes (`pos=8/8, neg=2/2, wrong=0, wall_s=14.69s, cpu_s_per_req=2.875s`), **`cgroup_memory_peak_mib = 910.28 MiB`** (giới hạn `4096 MiB`), **`oom_count = 0`**, **`worker_process_leaked = False`**.
- **Workstream K (Legacy-13 & Bảo toàn Holdout):** `Legacy-13` (1077 ca) đạt **`1064/1077` raw · `1072/1077` adjudicated** (`wrong_raw=9`, gồm 5 ca graduated curved `Z3C01/02/03, IP3O01/02`, 3 ca `F4` illustrative `N3M07, IP3NM08, u9_116` đều xác nhận `REFUSED / MISSING_DIMENSION` khi tắt `AXO_SIMULATION_FIRST_MODE=off`, và 1 ca `Fresh-72` pre-existing baseline). `H-1` chưa bao giờ mở (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`).
- **Workstream G4 (Regression & Hòa giải):**
  - `backend/tests/geometry` sweep: **`14212 passed, 9 failed, 7 skipped, 14 deselected, 13 xfailed`**; vá dứt điểm `1/9` (`P6_AXIAL_1` trong `test_cicesq_consolidation_and_capability.py`) nâng tổng kiểm tra 5 bộ trọng tâm hậu-vá lên **`42 passed, 0 failed`**; **8** node còn lại đều thuộc các chốt khóa lịch sử `Candidate 166`, `fa4a8f6dc`, quyền sở hữu handoff & isolation SS2.
  - `backend/tests --ignore=backend/tests/geometry`: **`2366 passed, 37 failed, 2 skipped, 16 deselected`** (tất cả 37 ca thuộc pre-F6 anonymous `answers` expectations, chốt khóa Candidate 166 / freeze `fa4a8f6dc`, chuyển dịch hợp đồng `AXO_SIMULATION_FIRST_MODE=on`, số bảng DB `25 vs 24` / số truy vấn DB `13 <= 10` khi có auth/telemetry, mock git worktree & kiểm tra portability path `tests/geometry`).
  - Frontend: **`npx vitest run` = `216/216` file (`2462/2462` tests PASS, `133.71s`)** + `npm run build` PASS (`index.html` SHA-256 `a1dc1c3bb44517032b58d66da3953dd2c7a63c237e587627b306cfc56c9eb0e8`).
- **Candidate 167 & Workstream M:** `backend/cache_identity.lock.json` (`166` / `fe18bab40`) được giữ nguyên; `freeze_evaluation_candidate.py --verify-historical` thoát `0`; `lock_cache_identity.py --verify` chỉ báo lệch ở 2 thành phần dự kiến (`model1_semantic_fingerprint` và `hybrid_route_surface`); Workstream M xác nhận `all_protected_assets_matched=true`, `all_contracts_matched=true`, `orphan_llama=0`, `workspace_drive_free_gib=33.99 GiB`.

---

## 6. Blocker Register & Candidate Decision

| ID | Trạng thái | Phân loại & Biện pháp kiểm soát |
|---|---|---|
| `BLK-CANDIDATE-167-LOCK` | `READY_FOR_OWNER_BUMP` | Giữ `cache_identity.lock.json` tại `166` (`fe18bab40`); hồ sơ dự thảo `candidate_167_manifest.json` (`PROVISIONAL_AWAITING_OWNER_APPROVAL`) chờ Owner duyệt nâng `167`. |
| `BLK-INDEPENDENT-H1` | `UNMEASURED_BY_RULE` | `H-1` còn nguyên vẹn chưa mở (`NOT_MEASURED`); cần Owner ủy quyền chính thức cho đánh giá mù độc lập hậu-tích hợp. |
| `BLK-SLM-POSITIVE-RATE` | `KNOWN_CAPABILITY_LIMIT` | Parser định sẵn gánh ~100% tập `standard`, nhưng `Model 1` (`0.6B`) chỉ giải đúng `0/2` (`Live-24`), `1/3` (`PostPub-54`), `2/28` (`Prospective-75_text`) trên phần rơi khỏi parser; không tự bịa nhờ fail-closed (`wrong_raw=0`). |
| `BLK-LEGACY-37-NONGEOM-8-GEOM` | `RECONCILED_CONTRACT_SHIFT` | 37 fail ngoài geometry + 8 guard lịch sử trong `tests/geometry` phản ánh thay đổi hợp đồng F6 ẩn danh / Candidate 166 lock / freeze `fa4a8f6dc` / SimFirst mặc định `on`; 0 regression chức năng hay hình học chưa xử lý. |
| `BLK-PROD-PG16-RESEND` | `DEFERRED_OUT_OF_SCOPE` | Chưa kiểm trên PostgreSQL 16 live và Resend email thật; không cho phép merge `main` / deploy khi chưa có lệnh Owner. |

**Quyết định ứng viên kiến nghị (chờ Owner phê duyệt):** Đóng băng bộ tích hợp `feat/simulation-first-integration` với **SS2 Witness-Only Planner + `Rel98`** (`0 lost plans`, `0` scalar calls khi `compute_scalar_answer=False`), kết hợp **Model 1 `Arm_H_NoFallback`** (`p11-r2-mixed-q5_k_m | capability_dual_v10_r2`, tắt mặc định `bounded_fallback_r2_v10`), giữ `active_model.json` & `Candidate 166` nguyên vẹn tới khi Owner duyệt nâng `Candidate 167` và mở `H-1`.

---

## 7. Giải đáp đầy đủ 30 câu hỏi (§20)

### Nhóm 1 — Kiến trúc và thuật toán

**1. Trước chiến dịch, Axo có bắt buộc tính đáp số rồi mới sinh bước dựng không?**
**Có một phần ở khâu kiểm chứng, cấp phép gắn kết và mô phỏng minh họa.** Dù nhân tìm kiếm `M0` và `Rel98` không dùng đáp số để chọn bước dựng, trước chiến dịch toàn bộ chứng chỉ L3 (`operators.evaluate_goal_if_witnessed`, `verifier.py`), cổng hòa giải (`integration._agreement`), `engine._thu_mo_phong_minh_hoa`, và `_hook_work` đều buộc phải tính hoặc có sẵn đáp số vô hướng trước khi công nhận kế hoạch dựng hợp lệ hoặc buộc phải "tính xong rồi mới xóa".

**2. Sự phụ thuộc tồn tại ở Planner, Registry, Kernel, Bridge hay Adapter?**
Tập trung tại **3 tầng chính**: (i) **SS2 Operator/Verifier & Engine (`Kernel/Verifier`)**: `operators.py` ép tính `sqrt_rational`/`area_section`/`the_tich`, `verifier.py` so sánh chuỗi `answer`, `engine.py` chạy `asks` trong mô phỏng minh họa; (ii) **SS2 Integration & Presentation (`Adapter`)**: `integration._agreement` yêu cầu `q1 != None` và `compare_answers == EQUIVALENT`, `presentation_adapter.py` chèn bước đọc `FINAL_RESULT`; (iii) Phần **Bridge (`state.py`, `bridge.py`)** và **Search Core (`planner.py` M0, `policy.py` Rel98)** đã tách tiền đề (`math_goals=[]`) nhưng chỉ truyền `compute_scalar_answer` xuống `operators`/`verifier` ở chu kỳ này.

**3. `M0` thực sự sử dụng thuật toán tìm kiếm nào?**
`DynamicConstructionPlanner(mode="v2")` sử dụng thuật toán **Best-First Search có ngưỡng ngân sách và bộ kiểm chứng tiền điều kiện hữu hạn (`SearchBudget`)**, mở rộng đồ thị chứng minh dựng hình (`ConstructionProofGraph`) từ `InitialGeometryFrame` bằng cách ghép nối tất định các toán tử trong `operators.py` theo chuỗi phụ thuộc `GoalSpec → prerequisites` và kiểm tra tính chứng thực trực tiếp trên `Exact Kernel` (`Fraction`/`Radical`).

**4. `Model 2` thực sự hướng dẫn phần nào của quá trình tìm kiếm?**
`Model 2` (`Rel98` tại `PolicyGuide`) **chỉ tham gia vào thứ tự ưu tiên (ranking) các toán tử ứng viên ở mỗi trạng thái mở rộng** dựa trên các đặc trưng cấu trúc hình học thuần túy `G1`–`G6` (loại mục tiêu, cấu trúc quan hệ, điều kiện đã có). `Model 2` không tạo toán tử mới, không bỏ qua kiểm tra điều kiện tiên quyết, không nới lỏng `L0`–`L4` và không đọc đáp số.

**5. `GoalSpec` được hình thành từ ngữ nghĩa hay từ đáp số?**
**Hoàn toàn từ ngữ nghĩa câu đề (`TypedFactNext /2 → Source Gate → bridge_v2 / bridge`)**, không bao giờ suy ngược từ đáp số. Parser cục bộ hoặc Model 1 SLM trích xuất mục tiêu kèm trích dẫn nguyên văn câu hỏi (thể tích, khoảng cách, góc, thiết diện, dựng điểm, giao tuyến), Source Gate xác minh ánh xạ thực thể trước khi tạo `GoalSpec`.

**6. Quan hệ phụ thuộc và các điểm neo được xác định như thế nào?**
Từ tiền đề hình học (`InitialGeometryFrame` dựng bởi `engine.py` bằng `Fraction`/`Radical` không đọc mục tiêu) và tập `GoalSpec`, planner xác định đồ thị phụ thuộc hướng ngược thông qua chuỗi tiên quyết toán học (ví dụ: góc mặt bên-đáy hoặc khoảng cách điểm-mặt cần chân đường vuông góc trên giao tuyến/mặt đáy → chiếu điểm → dựng đường thẳng → mặt phẳng). Điểm neo là các thực thể sẵn có hoặc đối tượng phụ trợ đã chứng thực hợp lệ trên trạng thái hiện hành (`witness_keys` & `witness_object_ids`).

**7. Những dependency nào đã được sửa?**
Đã sửa dứt điểm 4 nhóm dependency (`Case B/C/D`): (1) tham số `compute_scalar_answer: bool = True` xuyên suốt `planner → operators.evaluate_goal_if_witnessed` kèm `_witness_only_result` + `answer_exact_extra` cho `construct_curved_section` & `construct_sphere_plane_circle` (`operators.py:2283,3104,3169`); (2) `verifier.py:832-848` kiểm replay L3 theo nhân chứng & trường cấu trúc thay vì `answer` chuỗi; (3) `engine._Dung._skip_scalar_answers` + `ask_section_area` guard (`engine.py:6274`) + bỏ tính `kq` trong `_thu_mo_phong_minh_hoa`; (4) `integration.py:148-161,244,334` cho phép `SIMULATION_FIRST_ILLUSTRATIVE` & dựng hình thuần túy gắn trực tiếp dưới `witness_only`.

**8. Những phép tính nội bộ nào cần bảo toàn và vì sao?**
Cần bảo toàn **toàn bộ phép toán hình học giải tích chính xác của giai đoạn dựng hình (`Kernel Construction Algebra`)** gồm hệ metric Gram, tích vô hướng/tích có hướng tọa độ vectơ `Vec3(Fraction, Radical)` để dựng trực giao, tìm giao tuyến/giao điểm, kiểm tra đồng phẳng, kiểm chứng bán kính mặt cầu ngoại tiếp/nội tiếp, và chọn cặp 3 số nguyên tố cùng nhau hợp lệ cho khung minh họa. Đây là toán học nội tại định nghĩa **hình có tồn tại đúng hay không**, khác hoàn toàn với bước tính trị số đáp án cuối (`sqrt_rational`, định dạng `2a√5/5`, `90π`) cho mục đích chấm đáp số.

---

### Nhóm 2 — Kiểm chứng khả năng dựng

**9. Khi không tính giá trị cuối cùng, Planner có tiếp tục sinh được chuỗi dựng không?**
**Có, đạt 100% trên mọi tập kiểm thử đối chứng.** Trong `workstream_d_causal_verification.json` (`15/15` họ) và `workstream_e` (`17/17` cặp CPPFV), khi đặt `compute_scalar_answer=False`, Planner sinh ra cùng số lượng phương án (`1` đến `3`), cùng chuỗi toán tử (`operator_lineage`), cùng số trạng thái mở rộng và vượt qua `L0`–`L4 strict_node_replay=True` hoàn toàn giống khi bật tính đáp số.

**10. Những họ mục tiêu nào đã được kiểm chứng?**
Tổng cộng **15 họ mục tiêu độc lập ở mức nhân quả (D1/D2)** plus các họ `F1`–`F9` đầu cuối: `solid_volume`, `polygon_area`, `distance_point_plane`, `distance_point_line`, `distance_skew_lines`, `angle_line_plane`, `angle_plane_plane`, `angle_lines`, `construct_section`, `section_area`, `construct_intersection_line`, `circumscribed_sphere_radius`, `curved_solid_surface_area`, `curved_solid_volume`, `multi_goal_volume_and_distance`, cộng thêm `construct_point`, `construct_curved_section` (`P6_AXIAL_1`) và `construct_sphere_plane_circle`.

**11. Hệ thống xử lý các cấu hình thiếu số đo ra sao?**
Phân tách rạch ròi 2 tình huống: (i) **Đề định hướng trực quan / dựng hình thiếu toàn bộ kích thước** (`F4`, `N3M07`, `IP3NM08`, `u9_116`): dưới `AXO_SIMULATION_FIRST_MODE=on` (mặc định), chuyển vào chế độ `SIMULATION_FIRST_ILLUSTRATIVE` dựng bằng bộ thông số tổng quát coprime và trả `answers={}` minh bạch cho mọi vai trò; dưới `off`, từ chối fail-closed `MISSING_DIMENSION`; (ii) **Đề yêu cầu tính giá trị số nhưng thiếu một số đo bán phần** (`P12L-NEG-01` đáy `5a`, thiếu đường cao `SM`): luôn từ chối fail-closed `REFUSED / MISSING_DIMENSION` ngay cả khi bật `Simulation-First=on`.

**12. Các cấu hình minh họa có làm sai lệch giả thiết không?**
**Không.** Khung dựng minh họa chỉ sinh kích thước khuyết bằng các tham số nguyên tố cùng nhau tổng quát (`2, 3, 5...`) sau khi đã giữ nguyên tuyệt đối mọi quan hệ vuông góc, song song, trung điểm, góc hay tỉ lệ mà đề cho, và bắt buộc phải qua toàn bộ kiểm tra tính phi suy biến `DEGENERATE_SOLID` + `L0`–`L4` (`workstream_d` mục D3 kiểm tra tính bất biến dưới hai phép gán coprime khác nhau & hoán vị nhãn).

**13. Kết quả kiểm thử trên nhiều realization như thế nào?**
Cả hai bộ realization minh họa khác biệt trên `workstream_d` D3 đều đạt `SERVED`, `answers={}`, bảo toàn đúng số đỉnh & cấu trúc hình học, không đổi kết quả khi hoán đổi tên đỉnh hoặc thứ tự mệnh đề đề bài (`renaming_and_reordering_invariant=true`), và đổi mục tiêu sai luôn bị từ chối/phát hiện (`goal_substitution_sensitive=true`).

**14. Có còn trường hợp chỉ tính đáp số rồi dựng hình minh họa không?**
**Không trên toàn bộ tuyến chứng thực đã kiểm kiểm soát (`Case D` đã đóng).** `_hook_work` chỉ dùng `compute_scalar=False` cho mọi yêu cầu dựng hình hoặc minh họa (`answers={}`), còn `engine._thu_mo_phong_minh_hoa` dùng `_skip_scalar_answers=True` (0 lệnh tính kết quả đáp số). Mọi yêu cầu có số đo cho giáo viên vẫn tính đáp số bằng nhân chứng L3 thật đồng bộ với hình dựng.

---

### Nhóm 3 — Model và nghiên cứu

**15. `Arm_H_NoFallback` hay `AxoV10-R` phù hợp hơn?**
Trong thử nghiệm H2H 4 nhánh (Workstream F), **`Arm_H_NoFallback` (`p11-r2-mixed-q5_k_m | capability_dual_v10_r2`) và `Arm_D_Incumbent_AxoV10R_P8S` đạt điểm bài toán ngang nhau tuyệt đối** (`Live-24: 22/24`, `PERT-ABC: 18/18`, `Comp-12: 12/12`, `PostPub-54: 51/54`, `Prospective-75_text: 28/54`, `0` wrong_raw, `0` leak). `Arm_H_NoFallback` được giữ làm cấu hình khuyến nghị của nhánh tích hợp nhờ độ trễ `p95` trên `Prospective-75_text` thấp hơn rõ rệt (`3923.39ms` vs `5116.18ms`) và tương thích wire `r2` nâng cao, trong khi `AxoV9` và `AxoV10-R` giữ nguyên làm đối chứng/fallback ổn định.

**16. `Bounded fallback` có còn lợi ích thực tế không?**
**Không cho thấy lợi ích thực tế ở trạng thái model hiện tại.** Dữ liệu Workstream F chứng minh `bounded_fallback_r2_v10` kích hoạt `26` lần (`1 + 0 + 1 + 4 + 20`) nhưng thu về **`0/26` ca phục hồi**, đồng thời đẩy độ trễ `p95` trên `Prospective-75_text` từ `3923.39ms` lên `9652.47ms` (gấp `2.46×`). Do đó tắt mặc định trong runtime và giữ làm đường opt-in kiểm chứng.

**17. `Model 1` còn hạn chế ngữ nghĩa nào?**
Hạn chế chính nằm ở phần câu diễn đạt tự nhiên dài/lệch mẫu rơi khỏi Local Parser (`0/2` SLM đúng trên `Phase12_Live_24`, `1/3` trên `Phase13_PostPub_54`, `2/28` trên `Prospective-75_text` trong `workstream_f_model1_h2h.json`). Tuy nhiên cơ chế Source Gate đảm bảo `wrong_served_raw = 0` trên toàn bộ 5 bộ dữ liệu H2H: khi Model 1 hiểu thiếu hoặc sai thực thể, hệ thống từ chối an toàn thay vì dựng hình sai.

**18. `Rel98` có được bảo toàn không?**
**Có, bảo toàn tuyệt đối nguyên vẹn từng byte và về mặt khoa học.** Cả SHA-256 artifact (`efc30dde...`), SHA-256 weights (`3417fb26...`), hai hash hợp đồng (`a6dd514b48a50638`, `be5d09cbf387319c`), kết quả `Prospective_75` (`75/75`, `0 lost plans`), `Holdout_150` (`116/120 + 30/30`, `0 lost plans`), và `17/17` bất biến khi tắt đáp số đều giữ nguyên.

**19. `Learned policy`, `heuristic` và `cache` đóng góp như thế nào theo bằng chứng hiện có?**
- **`Heuristic` (`M0`)** là nền tảng bảo đảm tính đầy đủ hình học (`completeness` & `soundness`), tự giải được 100% `Prospective_75` (`75/75`) và `116/120` dương tính `Holdout_150` mà không mất phương án nào (`160` và `232` plan).
- **`Learned policy` (`Rel98`)** giảm đáng kể chi phí tìm kiếm trung bình trên tập khó `Holdout_150` (`expanded_mean` từ `13.673` xuống `11.547`, `p95` từ `47` xuống `38`, `wall_p95` từ `153.25ms` xuống `103.50ms`, bỏ qua có chọn lọc `556` lần gọi dư) trong khi khắc phục hoàn toàn hiện tượng đánh rơi nhánh (`0` vs `V5` làm mất `15` và `21` plan).
- **`Cache` (`SimulationCache`)** giúp giảm độ trễ lặp lại xuống mức tức thì trên API thực tế (ví dụ `E2E_F6_NUMERIC_MULTIPLAN` `cache_header="hit"` chỉ `303.59ms`, Teacher `123.7ms`) mà vẫn cách ly an toàn qua `response_projection` cho từng vai trò (`Workstream H`).

**20. Kết quả nào phục vụ khóa luận và kết quả nào phục vụ bài báo khoa học?**
(Đã hệ thống hóa chi tiết tại Bảng **Mục 1.2** ở trên: tích hợp hoàn chỉnh Simulation-First, projection đa vai trò, E2E trình duyệt, Docker Linux và `CPPFV 17+3` phục vụ **Khóa luận**; định lý chứng thực bất biến đáp số `Workstream D 15/15`, cặp `17/17` trên `Rel98` và đối chứng 3 nhánh `M0 vs V5 vs Rel98` trên `Prospective_75` & `Holdout_150` phục vụ **Bài báo khoa học**.)

---

### Nhóm 4 — Qualification

**21. Bao nhiêu lỗi trong 88 lỗi lịch sử đã được sửa hoặc giải quyết hợp lệ?**
Toàn bộ **80/88** mục khác biệt chức năng & hợp đồng trước Cycle 1 đã được sửa dứt điểm (gồm `4` parity, `10` F1/F5, `7` F6, `13` Simulation-First và `1` lỗi hậu-sweep `P6_AXIAL_1` ở `operators.py` vừa vá và chạy lại `42/42 PASS`), chỉ còn **8 nút kiểm định** thuộc loại chốt khóa Candidate 166 / đóng băng lịch sử `fa4a8f6dc` / đối chiếu allowlist SS2 / sai khác CRLF artifact SVAF (được phân loại rõ trong `workstream_g_regression_reconciliation.json`).

**22. Năm parity tests còn tồn tại được xử lý thế nào?**
Đã xác minh và đóng toàn bộ parity thuộc phạm vi Cycle 1 (`4` file parity + Cycle 1 Gate `41/41`) ngay trước Cycle 2; phần rà soát toàn bộ `tests/geometry` xác nhận chỉ còn các nút guard đóng băng/allowlist/SVAF hash lịch sử chứ không còn lệch toán học hay lệch đáp số giữa Hybrid Kernel và SS2 Planner.

**23. Full backend và frontend regression đạt kết quả gì?**
- `backend/tests/geometry` (deselect 11 nút đóng băng Candidate 166): **`14212 passed, 9 failed, 7 skipped, 14 deselected, 13 xfailed`** (`1` trong `9` fail là `P6_AXIAL_1` đã vá xong & kiểm lại `42/42 PASS`; `8` còn lại là guard lịch sử).
- `backend/tests --ignore=backend/tests/geometry`: **`2366 passed, 37 failed, 2 skipped, 16 deselected`** (tất cả `37` fail thuộc nhóm test cũ đòi hỏi đáp số trên route ẩn danh pre-F6, khóa 166/freeze `fa4a8f6dc`, `AXO_SIMULATION_FIRST_MODE=on` và đếm bảng DB/portability SS2).
- Frontend: **`npx vitest run` = `216/216` file (`2462/2462` tests PASS)** và `npm run build` thoát `0`.

**24. Chromium E2E trên subject cuối đạt kết quả gì?**
`workstream_i_final_live_e2e.json` (hậu-vá `operators.py`) đạt **`16/16` ca PASS**, bao gồm guest, student `F1`–`F9`, ca `LOCAL_SLM_GROUNDED` thật (`P13A-PAR-08`), 3 ca âm tính từ chối (`P12L-NEG-01`, `P12L-NEG-02`, `FRUSTUM`), `pending_teacher`, `teacher`, Share read-only, RBAC `/api/diagnostics/*`, `258` HTTP request, **`0` console/page/network/unexpected HTTP errors**, `13` ảnh PNG render WebGL hợp lệ và `ORPHAN_LLAMA_AFTER_E2E=0`.

**25. Student projection có còn đường rò rỉ dữ liệu nào?**
**Không phát hiện đường rò rỉ nào trên toàn bộ các bề mặt kiểm tra.** Cả `Workstream H` (`16/16` API: `/api/analyze` hai chiều hit/miss, `/api/history`, `/api/library`, `/api/sharing`, `/api/diagnostics/runtime`, FIX-03 bundle check) lẫn `Workstream I` (DOM + network payload của 14 ca guest/student/pending_teacher/share) đều ghi nhận **`0` prohibited keys, `0` oracle tokens, `0` bước `FINAL_RESULT`**.

**26. Linux `4c/4G` đã thực sự chạy chưa?**
**Đã chạy thật và đạt `EXIT_A_LINUX_VERIFIED`** (`workstream_j_docker_linux_qualification.json`) trong container `Docker 29.10.1 linux` giới hạn `--cpus=4 --memory=4g --memory-swap=4g --network none` trên image offline `sha256:614de08f...`. Hệ thống qua `4/4` kiểm tra (`fastapi_health_200`, `student_zero_leak_projection_linux`, `witness_only_goal_verification_linux`, `p13a_par_08_slm_grounded_linux`) và `10/10` probes (`wrong_served=0`), đỉnh bộ nhớ cgroup **`910.28 MiB` < `4096 MiB`**, **`oom_count = 0`**, **`worker_process_leaked = False`**.

**27. Cache identity và Candidate 167 được chuẩn bị đến đâu?**
`backend/cache_identity.lock.json` (`166` / `fe18bab40`) vẫn giữ nguyên trạng; `freeze_evaluation_candidate.py --verify-historical` thoát `0`; `lock_cache_identity.py --verify` chỉ ghi nhận sai khác ở `model1_semantic_fingerprint` và `hybrid_route_surface`. Toàn bộ hash chính thức hậu-vá (gồm `backend_app_tree_sha256`, `frontend_build_identity`, `semantic_environment_hash = 234b27e83b86d6b1...`) đã được đóng gói trong `candidate_167_manifest.json` ở trạng thái **`PROVISIONAL_AWAITING_OWNER_APPROVAL`**.

**28. `H-1` đã được bảo toàn như thế nào?**
`H-1` **chưa bao giờ được mở, đọc hoặc sử dụng** trong cả hai chu kỳ của chiến dịch (kiểm chứng lại bởi `workstream_k_evaluation_integrity.json`: `h1_unopened_confirmed = true`, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`).

**29. Những giới hạn nào vẫn còn?**
(1) `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`; (2) `SLM` (`0.6B`) còn yếu trên các bài toán văn xuôi rơi ra ngoài parser (`2/28` `Prospective-75_text`, `0/2` `Live-24`); (3) Chưa có kiểm chứng hạ tầng `PostgreSQL 16`, `Resend` live và deploy thực tế (`PRODUCTION_DEPLOYMENT_VERIFIED = NO`); (4) Vẫn giữ `lock_cache_identity` ở `166` chờ quyết định nâng `167` và các bài test cũ pre-F6 chưa sửa lại kỳ vọng.

**30. Subject đã đủ điều kiện chuyển sang formal independent qualification chưa?**
**ĐỦ ĐIỀU KIỆN chuyển sang bước xem xét của Owner (`STOP_AT_OWNER_REVIEW`) để ủy quyền formal independent qualification**, với điều kiện Owner chấp thuận 4 cổng quyết định: (i) duyệt nâng `CACHE_VERSION` `166 -> 167` & chốt lock; (ii) xác nhận `Arm_H_NoFallback` (tắt mặc định `bounded_fallback_r2_v10`); (iii) cấp phép mở giao thức kiểm định độc lập chính thức (`H-1` hoặc bộ đề độc lập tương đương); (iv) giữ nguyên trạng chưa merge `main`/deploy cho tới khi có kết quả đánh giá độc lập.
