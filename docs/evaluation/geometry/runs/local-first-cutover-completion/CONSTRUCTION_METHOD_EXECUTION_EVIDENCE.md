# CONSTRUCTION METHOD & EXECUTION EVIDENCE (`Dynamic Construction Planner /2` + `Model 2`)

- **Run:** `local-first-cutover-completion`
- **Nguồn chứng cứ máy:** [`CONSTRUCTION_EXECUTION_TRACES.json`](CONSTRUCTION_EXECUTION_TRACES.json) (`schema: axo-construction-execution-traces/1`, tạo ngày `2026-11-30`, `ALLOW_LIVE_AI=0`, `AXO_DYNAMIC_CONSTRUCTION_MODE=experimental`, `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized`)
- **Mã sản phẩm tham chiếu (chỉ đọc, không chỉnh sửa trong Session 1):**
  - `backend/app/simulation/construction/bridge.py` (`bridge_verified_facts_to_construction_input`)
  - `backend/app/simulation/construction/planner.py` (`DynamicConstructionPlanner(mode="v2")`, `SearchBudget`)
  - `backend/app/simulation/construction/operators.py` (`OPERATOR_SPECS` — 23 toán tử, `SUPPORTED_GOAL_KINDS` — 14 loại mục tiêu)
  - `backend/app/simulation/construction/verifier.py` (`verify_full_proof_and_scene`, L0–L4)
  - `backend/app/simulation/construction/presentation_adapter.py` (`compile_proof_graph_to_scene3d`, `compile_multiplan_scene3d_bundle`, `validate_multiplan_switching`)
  - `backend/app/simulation/construction/integration.py` (`plans_agree_with_authority`, `verified_construction_for_served_result`)

---

## 1. Phân Định Trung Thực Mọi Tuyên Bố Khoa Học

- **[Implemented method]:** Kiến trúc tìm kiếm best-first giới hạn ngân sách (`DynamicConstructionPlanner(mode="v2")`, `SearchBudget`), trích xuất tiền điều kiện tất định qua Source Gate (`bridge.py`), mở rộng trạng thái bằng 23 toán tử Exact Kernel trên tọa độ/Gram chính xác (`Fraction` + `Radical`), dựng `ConstructionProofGraph`, chiếu thành `PresentationStepGraph` và `Scene3D`, rồi replay chặt chẽ L0–L4 (`strict_node_replay=True`) và đối chiếu tương đương với Hybrid Authority (`plans_agree_with_authority`).
- **[Measured result]:** Toàn bộ 7 lớp bài toán đại diện (`rep_01..07`) và 6 cặp kiểm định độ nhạy mục tiêu / ablation (`P1..P6`) trong [`CONSTRUCTION_EXECUTION_TRACES.json`](CONSTRUCTION_EXECUTION_TRACES.json) đều chạy qua planner + L0–L4 (`l0_l4_passed=true`) + `multiplan_validation_valid=true` offline (`0` gọi Gemini). Các số liệu chi tiết bên dưới đều trích xuất trực tiếp từ file trace máy.
- **[Hypothesis]:** Chính sách học máy Model 2 (`axo-construction-policy@v3_s1`, 69 đặc trưng bất biến nhãn) được giả thuyết là có thể ưu tiên các nhánh tìm kiếm gần mục tiêu tốt hơn tìm kiếm heuristic M0 trên các đồ thị nhiều kế hoạch / nhiều điểm phụ.
- **[Limitation]:**
  - Trong `P6_m0_vs_model2_ranking`, Model 2 `v3_s1` thực hiện `13` `policy_calls` nhưng mở rộng `34` trạng thái — bằng đúng M0 (`34` trạng thái) với cùng đáp án xác minh `EQUIVALENT`. Thực nghiệm hiện có chưa chứng minh Model 2 vượt trội hơn M0, vì vậy mặc định production giữ `AXO_MODEL2_ADVISOR_MODE=off`.
  - Trên `rep_05_auxiliary_transfer` (`Gọi M là trung điểm SC`, `d(M, (ABCD))`), cả Hybrid Authority và Dynamic Planner cùng trả về `'a'`, nhưng `plans_agree_with_authority` trả `UNKNOWN` — cơ chế fail-closed ở hook `/api/analyze` sẽ từ chối gắn bước dựng động (`SKIPPED`) nếu không đạt `EQUIVALENT`, bảo vệ tính nhất quán đáp án.
- **[Not measured]:** Chưa chạy đánh giá trên H-1 độc lập hay đo kiểm trên tập đề mới ngoài corpus của Candidate 162 / Session 1.

---

## 2. Trả Lời 5 Câu Hỏi Giải Thích Cốt Lõi (§XXXII)

### Câu 1: Vì sao Dynamic Construction /2 khác biệt căn bản với cơ chế gắn bước dựng tĩnh theo template cố định?
- **[Implemented method]:** Hệ cũ gắn chuỗi bước dựng cứng theo loại hình khối/mục tiêu bất kể cấu hình cụ thể. Dynamic Planner `/2` khởi tạo `InitialGeometryFrame` từ dữ kiện đã qua Source Gate (`bridge.py`), đánh giá tiền điều kiện hình học trực tiếp trên `ConstructionState` chính xác (`E.Vec3`, `E.Line3`, `E.Plane3` trong `Metric`), rồi tìm kiếmbest-first trên không gian 23 toán tử để sinh một `ConstructionProofGraph` (DAG có chứng chỉ nhân quả và `dependency_ids` tường minh) trước khi chiếu xuống `PresentationStepGraph` và `Scene3D`.
- **[Measured result]:** Ví dụ trong cùng file trace [`CONSTRUCTION_EXECUTION_TRACES.json`](CONSTRUCTION_EXECUTION_TRACES.json):
  - `rep_01_point_plane_distance` tạo `1` toán tử dựng `op.project_point_to_plane(plane=mat_SBC,point=A)`, `3` đối tượng phụ (`H_A`, `ln_A_H`, `seg_A_H`), `2` kế hoạch khác nhau (`plans_count=2`).
  - `rep_03_dihedral_angle` tự động chuỗi hóa `op.intersect_planes(plane1=mat_SBC,plane2=day_ABCD)` → `op.construct_dihedral_linear_angle(edge=ln_B_C,plane1=mat_SBC,plane2=day_ABCD)` (`3` bước `PresentationStepGraph`).
  - `rep_04_skew_line_distance` gọi `op.common_perpendicular_skew_lines(line1=ln_S_A,line2=ln_B_C)` và sinh `plans_count=3` kế hoạch hợp lệ.
  - `rep_05_auxiliary_transfer` tự nối hai bước phụ thuộc: `op.midpoint_segment(a=S,b=C)` → `op.project_point_to_plane(plane=day_ABCD,point=M)` (`4` bước, `3` đối tượng phụ).

### Câu 2: Thay đổi mục tiêu (cùng hình khối) hoặc thay đổi cấu hình khối (cùng mục tiêu) làm biến đổi đồ thị dựng hình như thế nào?
- **[Measured result]** (trích trực tiếp từ 6 cặp `goal_sensitivity_pairs`):
  - **`P1_same_solid_diff_goal`** (cùng khối `S.ABCD` vuông cạnh `2a`, `SA=2a`): hỏi `d(A, (SBC))` dùng `['op.project_point_to_plane(plane=mat_SBC,point=A)']` (`3` đối tượng phụ, đáp án `a√2`), còn hỏi `cos((SBC),(ABCD))` dùng `['op.intersect_planes(...)', 'op.construct_dihedral_linear_angle(...)']` (`0` đối tượng phụ khoảng cách, đáp án `√2/2`, `lineages_differ=true`).
  - **`P2_same_goal_diff_solid`** (cùng hỏi `d(A, (SBC))`): đáy vuông `S.ABCD` cho đáp án `a√2` (`3` bước, chân trên `(SAB)`), còn đáy tam giác vuông `S.ABC` cho `a√2` trên khung 4 đỉnh tam giác (`lineages_differ=true` về `input_object_ids`/đối tượng `mat_SBC`).
  - **`P3_renamed_vertices`** (`S.ABCD` với `SA=3a` vs `S.MNPQ` với `SM=3a`): đổi nhãn đỉnh hoàn toàn cho cùng đáp án chính xác `'6a√13/13'` (`identical_answer=true`), minh chứng tính bất biến nhãn đỉnh.
  - **`P4_scaled_dimensions`** (`a` → `2a`): chuỗi toán tử giữ nguyên, đáp án tỷ lệ tuyến tính từ `'a√2/2'` lên `'a√2'`.
  - **`P5_direct_vs_auxiliary`**: `d(A, (SBC))` vs `d(D, (SBC))` tự động chọn đối tượng chiếu tương ứng (`H_A` vs `H_D`, `lineages_differ=true`), cả hai đều `a√2`.
  - **`P6_m0_vs_model2_ranking`**: M0 (`advisor_mode=off`) và Model 2 (`v3_s1`) cùng mở rộng `34` trạng thái và ra cùng đáp án `EQUIVALENT` (`a√2`).

### Câu 3: Đối tượng dựng phụ (`auxiliary objects`) nảy sinh, được đánh dấu và truyền tới người học ra sao?
- **[Implemented method]:** Các điểm/đoạn/đường mới do toán tử dựng sinh ra được gắn `origin="AUXILIARY_CONSTRUCTION"` (thay vì `GIVEN_OBJECT`) trong `ConstructionProofGraph.objects`. Khi chiếu qua `project_to_presentation_graph` (`graph.py:578-590`), các bước có đầu ra `AUXILIARY_CONSTRUCTION` mang `action_type="CONSTRUCT_AUXILIARY"` (hoặc `CONSTRUCT_DERIVED` / `ESTABLISH_RELATION` / `MEASURE_GOAL`), được gắn nhãn hiển thị thân thiện qua `learner_display_names` trong `presentation_adapter.py`, và đưa vào `Scene3D.formation.steps` cùng nhóm hiển thị `"auxiliary"`.
- **[Measured result]:** Trên `rep_01` (`H_A`, `ln_A_H`, `seg_A_H`) và `rep_05` (`M`, `H_M`, `ln_M_H`, `seg_M_H` — `auxiliary_count=3`), `Scene3D` ghi nhận đầy đủ cả bước dựng phụ lẫn sự kiện trình bày kiểm chứng continuity.

### Câu 4: Các nhánh sai/suy biến hoặc trùng lặp bị từ chối/cắt tỉa tại đâu?
- **[Implemented method]:** Nhiều lớp bảo vệ độc lập:
  1. Source Gate (`bridge.py` → `registry.kiem_nguon`) từ chối trước tìm kiếm nếu dữ kiện không đối chiếu được nguyên văn đề.
  2. Mỗi `execute_operator` chạy kiểm tra suy biến Exact Kernel L1–L2 (`verify_points_distinct`, `verify_non_collinear`, `verify_point_on_line`, `verify_line_perp_plane_gram`, v.v.); ngoại lệ `VerificationError` khiến nhánh bị loại ngay lúc mở rộng và ghi vào `ExperienceLog`.
  3. Đồ thị hoàn chỉnh phải qua `verify_full_proof_and_scene(..., strict_node_replay=True)` kiểm tra toàn bộ 5 tầng `L0`–`L4` trước khi đóng gói vào `RankedPlan`.
  4. `validate_multiplan_switching` kiểm tra nhất quán đáp án và tập đỉnh `GIVEN` giữa các phương án thay thế.
- **[Measured result]:** Trong 7 lớp trace đại diện, `l0_l4_passed=true` đạt `7/7`, `multiplan_validation_valid=true` đạt `7/7`.

### Câu 5: Vì sao Model 2 và Exact Kernel không thể hoán đổi thẩm quyền?
- **[Implemented method]:** Model 2 chỉ nhận vector `69` float (`candidate_features_batch`) và xuất `offsets = beta * (-log softmax(scores))` cộng vào khóa ưu tiên heap của thuật toán tìm kiếm best-first (`planner.py:1593-1595`). Model 2 **không** tạo điểm, **không** tính số đo, **không** chứng minh quan hệ, và **không** can thiệp kiểm định L0–L4. Mọi lỗi/NaN/quá giờ (`max_call_ms=50ms`)/cạn ngân sách đều quay về thứ tự tất định M0 (`plan_with_policy_fallback`). Hơn nữa tại biên `/api/analyze`, Hybrid Exact Kernel là **thẩm quyền đáp án duy nhất**: kế hoạch động chỉ được gắn nếu `plans_agree_with_authority` đạt `EQUIVALENT`.
