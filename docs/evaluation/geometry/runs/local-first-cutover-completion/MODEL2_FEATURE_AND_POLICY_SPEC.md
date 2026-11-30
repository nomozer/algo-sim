# MODEL 2 FEATURE & POLICY SPECIFICATION (`construction-policy/1`)

- **Run:** `local-first-cutover-completion`
- **Tệp nguồn tham chiếu (chỉ đọc, không sửa đổi trong Session 1):** [`backend/app/simulation/construction/policy.py`](file:///D:/Documents/projects/algo-sim/.superpowers/worktrees/simulation-intent-slm-recovery/backend/app/simulation/construction/policy.py) · [`backend/app/simulation/construction/model2_advisor.py`](file:///D:/Documents/projects/algo-sim/.superpowers/worktrees/simulation-intent-slm-recovery/backend/app/simulation/construction/model2_advisor.py) · [`backend/scripts/construction_policy_pipeline.py`](file:///D:/Documents/projects/algo-sim/.superpowers/worktrees/simulation-intent-slm-recovery/backend/scripts/construction_policy_pipeline.py)
- **Shipped Opt-In Artifact (`V3_S1`):** [`axo-construction-policy-v3_s1.json`](file:///D:/Documents/projects/algo-sim/.superpowers/worktrees/simulation-intent-slm-recovery/backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json)
  - **Model ID:** `axo-construction-policy@v3_s1`
  - **SHA-256:** `e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa`
  - **Contract Hash (`operator_contract_hash()`):** `dd2bb4efebf760a4`

---

## 1. Kiến Trúc Vector Đặc Trưng (`FEATURE_DIM = 69`)

Xác minh trực tiếp lúc chạy từ [`CONSTRUCTION_EXECUTION_TRACES.json`](CONSTRUCTION_EXECUTION_TRACES.json) và `policy.py:63-85`:

| Nhóm đặc trưng | Số chiều | Thành phần chính xác |
|---|---:|---|
| 1. Toán tử (`op=*`) | **23** | One-hot trên `OPERATOR_IDS` (23 toán tử đã sắp xếp) |
| 2. Nhóm toán tử (`cat=*`) | **6** | One-hot trên `OP_CATEGORIES` (`line`, `plane`, `point`, `relation`, `section`, `segment`) |
| 3. Mục tiêu (`goal=*`) | **14** | One-hot trên `SUPPORTED_GOAL_KINDS` (`angle_line_plane`, `angle_lines`, `angle_plane_plane`, `construct_point`, `distance_line_plane`, `distance_point_line`, `distance_point_plane`, `distance_skew_lines`, `point_distance`, `polygon_area`, `section_area`, `segment_length`, `solid_volume`, `unsupported_goal`) |
| 4. Biến cấu trúc & lịch sử nhánh | **16** | `origin_aux`, `is_pending`, `n_inputs`, `inputs_goal_operand`, `inputs_goal_operand_frac`, `inputs_from_aux`, `inputs_from_derived`, `inputs_from_last_step`, `op_uses_in_lineage`, `depth`, `aux_count`, `pending_count`, `unmet_goals`, `goal_count`, `state_heuristic`, `log_siblings` |
| 5. Cờ quan hệ chứng nhân (`rel=*`) | **10** | Multi-hot trên `WITNESS_RELATIONS` (`common_perpendicular_witness`, `dihedral_linear_angle_witness`, `distance_transfer_line_to_point`, `line_plane_intersection_witness`, `parallel_line_plane`, `perp_line_plane`, `perp_point_line_witness`, `perp_point_plane_witness`, `planes_intersection_line`, `section_of_solid_plane`) |
| **Tổng cộng** | **69** | Bất biến hoàn toàn theo nhãn đỉnh/tọa độ thô; chỉ dùng số thực (`float`) chuẩn hóa (`mean`/`std`) |

---

## 2. Cơ Chế Chấm Điểm, Điều Khiển Tìm Kiếm & Fail-Closed

1. **Chuẩn hóa & Lan truyền tiến (`policy.py:329-375`):**
   - Với mô hình tuyến tính (`hidden == 0`, như V1): $f(x) = b + \sum w_i x_i$.
   - Với MLP 1 lớp ẩn (`hidden > 0`, như `v3_s1` và V2/V4): $h = \tanh(b_1 + W_1 x)$, $f(x) = b_2 + w_2^\top h$ (đã gộp trước hằng số chuẩn hóa `mean`/`inv_std` vào `_W1_s`, `_b1_s` lúc nạp để chạy thuần Python nhanh không cần NumPy).
2. **Độ lệch ưu tiên (`PolicyGuide.offsets`, `policy.py:600-625`):**
   - Điểm logit của tập ứng viên anh em (`cands`) đi qua softmax thành log-xác suất âm: $\text{offset}_i = \beta \cdot \left(\log\sum_j e^{s_j - m} - (s_i - m)\right)$ ($\beta = 1.0$).
   - Planner cộng dồn `path_nll` vào độ ưu tiên hàng đợi `heapq` (`planner.py:1593-1595`).
3. **Kiểm soát ngân sách & Hồi quy về M0 (`fail-closed`):**
   - Kiểm tra `operator_contract == dd2bb4efebf760a4`, chiều đặc trưng `69`, và SHA-256 ghim (`AXO_MODEL2_POLICY_SHA256`) lúc tải; sai lệch ⇒ `PolicyLoadError` ⇒ rơi về M0.
   - Giới hạn thời gian mỗi lần gọi `max_call_ms = 50.0` ms, chống `NaN`/`Inf` (`NON_FINITE_SCORES`), sai độ dài (`UNKNOWN_ACTION_IDS`), và tối đa 1 lần lỗi (`max_failures=1`) ⇒ tự ngắt về M0 (`POLICY_TIMEOUT` / `POLICY_RUNTIME_FAULT`).
   - Hỗ trợ bộ điều khiển `first_plan_only`, `stall_expansions`, `warmup_m0_expansions`, `share_operator_results` và `plan_with_policy_fallback` (chạy lại M0 hoàn chỉnh nếu tìm kiếm có hướng dẫn cạn ngân sách).
   - Danh tính cache chỉ đổi khi bật `AXO_MODEL2_ADVISOR_MODE=trained_policy` (`trained_policy_cache_identity()`, `integration.py:52-53`); mặc định `"off"` giữ nguyên chuỗi `:dyn:` của M0.

---

## 3. Hiện Trạng Nghiên Cứu Các Phiên Bản Model 2 (V1–V4) & Needle 3

- **Tồn kho artifact đầy đủ:** Xem [`MODEL_ARTIFACT_INVENTORY.json`](MODEL_ARTIFACT_INVENTORY.json) và [`UNIFIED_MODEL_ARTIFACT_MANIFEST.json`](UNIFIED_MODEL_ARTIFACT_MANIFEST.json) (đã kiểm đếm thực tế toàn bộ **23** file chính sách V1–V4 trong `backend/app/simulation/construction/policy_artifacts/` và các tập `experience_v1..v4` + kết quả đánh giá Needle 3 trong `backend/tmp/`).
- **Lý do giữ mặc định `AXO_MODEL2_ADVISOR_MODE=off` (M0):**
  - **[Measured result]** (trong `P6_m0_vs_model2_ranking` của phiên này): Bật `v3_s1` dùng `13` `policy_calls`, `m0_restart=False`, cùng `34` trạng thái mở rộng và cùng đáp án `a√2` như M0 (`off`), có thêm chi phí gọi policy.
  - **[Measured result]** (từ các vòng đánh giá V1–V4 & Needle 3 trước cutover — được bảo toàn nguyên vẹn ở Candidate 162): Model 2 (`v3_s1`, V4 `pv_value`, Needle 3) cho thấy độ an toàn toán học tuyệt đối (`0` hồi quy đáp án nhờ L0–L4 và fallback M0), nhưng lợi ích rút gọn số trạng thái/độ trễ trên tập chuẩn chưa vượt được Optimized M0 một cách ổn định để thay thế mặc định. Do đó **giữ M0 làm mặc định, bảo toàn toàn bộ nghiên cứu Model 2 (V1–V4) ở chế độ opt-in `trained_policy`, không huấn luyện V5 mới trong phiên này**.
