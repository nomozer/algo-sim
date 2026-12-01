# SESSION 2 INDEPENDENT TECHNICAL AUDIT — DYNAMIC CONSTRUCTION PLANNER & MODEL 2

**Audited Baseline:** Branch `feat/dynamic-construction-planner-model2` at commit `fe49da3158c10c1c2cfc727726ddbfa4f8d54034` (left completely unmodified in its own worktree and merged into `feat/axo-coordinated-hybrid-integration` via `d62438bc81948d740700fb4352f09c2db3c0fc43`).

---

## 1. Kiến trúc Session 2 & Khả năng sinh phép dựng động

Gói sản phẩm `backend/app/simulation/construction/` (`14` file Python, không import `backend/experimental/`) triển khai kiến trúc hai tầng:

1. **Verified Input Bridge (`bridge.py`):** Mọi đầu vào đi qua `planner.lap_ke_hoach` và **bắt buộc** qua `Source Gate` (`registry.kiem_nguon`) trước khi khởi tạo khung ban đầu `build_initial_frame(...)`.
2. **Dynamic Best-First Planner (`planner.py`, `operators.py`, `state.py`):** Tổ hợp các toán tử trong `OPERATOR_SPECS` (`23` toán tử: `14` ánh xạ trực tiếp `/33`, `4` wrapper primitive/định lý trên Kernel, `5` toán tử đề xuất mở rộng `/33` giữ dạng wrapper đã kiểm) trên đồ thị DAG `verified-construction-graph/1` kèm kiểm tra precondition/effect, phát hiện chu trình, trùng lặp hình học, suy biến, mâu thuẫn cạnh (`_check_explicit_edge_contradictions` Union-Find đóng `HN11`), và tái sử dụng kết quả toán tử (`R1 + O2`, `SearchBudget(resource_guard="structural", reuse_operator_results=True)`).
3. **Algebraic Independent Verifier (`verifier.py`):** Thực thi kiểm định L0–L4 bằng khung tọa độ/metric Gram chính xác (`Fraction`, `Radical`, Sylvester SPD). Không có nhánh nào đưa tọa độ hoặc quan hệ chưa kiểm chứng vào `Scene3D`.
4. **Presentation Step Graph (`presentation_adapter.py`, `graph.py`):** Sinh chuỗi bước dựng liên tục (`presentation-step-graph/1`), bảo toàn đa phương án tương đương đáp số trên `Scene3DExplorer.tsx` + `ConstructionPlanSwitcher.tsx`.

Kết quả đối chứng cho thấy hệ thống **thực sự có Dynamic Geometry Construction** chứ không phải sắp xếp tĩnh:
- Holdout `/2` đạt `60/60`, `v1` `40/40`, `v2` `37/40` (`D02–D04` từ chối tường minh `DEGENERATE_CONSTRUCTION`), cold prospective `48/48` và `16/16 GOAL_VERIFIED` với `L0–L4 PASS` và `7/7` ca đối kháng an toàn.

---

## 2. Kiểm toán Model 2 (`Needle 3` & `Policy V3`)

### 2.1. Needle 3 (`Cactus-Compute/needle3`)
- **Artifact thật:** `C:\Users\Bunny\AppData\Local\axo-slm\models\needle3\needle3.cact` (`35,335,380` bytes, SHA-256 `c9d915eca282ed42d1a09b143b592adb4cc6744ffe2d294adf5cfc5548170c38`).
- **Runtime:** `cactus-compute==4.2.6` + `libcactus.dll 4.1.4` trong worker stdio tách tiến trình (`needle3_worker.py`, `CACTUS_TELEMETRY=0`, `HF_HUB_OFFLINE=1`, tool schema trơ).
- **Suy luận thật vs mock:** Xác nhận suy luận thật ngoài tiến trình qua `MODEL2_ABLATION_RESULTS.json` (`arm_m2_c_needle3`: `valid_rate = 10/11 = 0.9091`, `p50 = 870.17 ms`, `advisor_latency_p50 = 666.875 ms`, `peak_worker_rss_mib = 4.11 MiB`).
- **Tác động:** Needle 3 **không** tạo đối tượng/tọa độ toán học mới nào bỏ qua Kernel và trong benchmark công bằng trước đó có tỷ lệ fallback `53.3%` trên Task A và kém hơn bộ chọn tất định `M5` về cả tỷ lệ đạt lẫn độ trễ (`870.17 ms` so với `27.734 ms` ở `M5` / `30.924 ms` ở `M0`).

### 2.2. Trainable Construction Policy (`Policy V3`)
- **Artifact thật:** `C:\Users\Bunny\AppData\Local\axo-slm\model2-policy\models\v3_s1.json` (`6,572` bytes, SHA-256 `e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa`, phiên bản `axo-construction-policy@v3_s1`, mô hình tuyến tính 70 tham số chuẩn hóa nhãn bất biến chạy thuần Python stdlib).
- **Ablation (`n=11` integrated probe):** `arm_m2_c_policy_v3` có `total_expansions = 327` (so với `304` ở `M0`), `p95 = 994.779 ms` (so với `706.211 ms` ở `M0`), độ chính xác `10/11` tương đương `M0` (`0` sai lệch đáp án). Với fallback timeout/stall về `M0`, kết quả nhất quán hoàn toàn nhưng **không có lợi ích ròng về độ trễ hay tỷ lệ giải**.

---

## 3. So sánh 3 nhánh Ablation (`MODEL2_ABLATION_RESULTS.json`, `ALLOW_LIVE_AI=0`)

| Nhánh | Valid Rate | Exact Answer Match | Latency p50 (ms) | Ghi chú |
|---|---|---|---|---|
| **Arm M2-A** (Static Legacy Route D) | `1.0` | `1.0` | `49.654` | Không tìm đa phương án động |
| **Arm M2-B (`M0`)** (Dynamic Deterministic) | `0.9091 (10/11)` | `1.0` | `30.924` | `total_expansions = 304`, `0` phụ thuộc ngoài |
| **Arm M2-B (`M5`)** (Heuristic Deterministic) | `0.9091 (10/11)` | `1.0` | `27.734` | Nhanh nhất, `0` RAM worker |
| **Arm M2-C (`Needle 3`)** | `0.9091 (10/11)` | `1.0` | `870.17` | `advisor_latency p50 = 666.875 ms`, `peak_worker_rss = 4.11 MiB` |
| **Arm M2-C (`Policy V3`)** | `0.9091 (10/11)` | `1.0` | `~` (p95 `994.779`) | `total_expansions = 327` vs `304` (`M0`), `MODEL2_NO_INCREMENTAL_PRODUCT_GAIN` |

*(Ghi chú: 1/11 ca trong bộ tích hợp vượt trần/trạng thái unsupported của tập toán tử hiện hành trả từ chối an toàn đồng nhất ở cả B và C, không có sai đáp án.)*

---

## 4. Phán quyết Session 2 (§5.5)

| Hạng mục §5.5 | Trạng thái | Căn cứ |
|---|---|---|
| `DYNAMIC_PLANNER_VERIFIED` | **`PASS`** | Best-first `R1+O2` chạy thực tế trên đồ thị DAG kiểm L0–L4 (`47/47` test Session 2 + `16/16` prospective) |
| `NOVEL_CONSTRUCTION_VERIFIED` | **`PASS`** | Tự tổ hợp `23` toán tử và tìm đa phương án không phụ thuộc chuỗi đề định sẵn |
| `CONSTRUCTION_PROOF_INTEGRITY` | **`PASS`** | Toàn bộ bước qua `Source Gate` + `verifier.py` Gram chính xác L0–L4; `7/7` phản ví dụ an toàn |
| `PEDAGOGICAL_STEP_GENERATION_VERIFIED` | **`PASS`** | Sinh bước dựng liên tục `presentation-step-graph/1` + `learner_display_names` |
| `MODEL2_REAL_INFERENCE_VERIFIED` | **`PASS`** | Xác minh `Needle 3` (`c9d915ec…`) qua Cactus 4.2.6 và `Policy V3` (`e3a7f42a…`) chạy thực tế |
| `MODEL2_MARGINAL_GAIN_VERIFIED` | **`FAIL`** | Không vượt `M0`/`M5` tất định về độ chính xác hoặc độ trễ; giữ tùy chọn `EXPERIMENTAL` |
| `SCENE3D_CONTINUITY_VERIFIED` | **`PASS`** | Bất biến đỉnh/đáp số khi chuyển phương án qua `construction-plan-bundle.ts` & Vitest |
| `SESSION2_INTEGRATION_READINESS` | **`PASS`** | Đủ điều kiện tích hợp mã nguồn sau cờ `AXO_DYNAMIC_CONSTRUCTION_MODE="off"`, `AXO_MODEL2_ADVISOR_MODE="off"` |
