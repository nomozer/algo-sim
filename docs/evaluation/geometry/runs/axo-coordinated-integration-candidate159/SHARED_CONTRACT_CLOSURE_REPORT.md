# SHARED CONTRACT CLOSURE REPORT — PROPOSALS P1–P4

**Quyết định phê duyệt:** Chủ sở hữu phê duyệt Phương án 1 (`Option 1`), cấp quyền tích hợp hợp đồng dùng chung `P1–P4` trên nhánh phối hợp `feat/axo-coordinated-hybrid-integration` (không sửa `main`, không đẩy remote, giữ `ALLOW_LIVE_AI=0` và giữ các cờ mặc định `HYBRID_ROUTE_MODE="live"`, `AXO_DYNAMIC_CONSTRUCTION_MODE="off"`, `AXO_MODEL2_ADVISOR_MODE="off"`).

---

## 1. Bốn thay đổi hợp đồng dùng chung đã triển khai

| Đề xuất | Commit SHA | Phạm vi tệp | Nội dung & Kiểm chứng |
|---|---|---|---|
| **P1** (`runtime_identity` + `hybrid_offline`) | `af9ab7be486699a6a99b8145a552b52678731f75` | `backend/app/runtime_identity.py`, `backend/app/ai/hybrid_offline.py` | Gắn `compute_model1_semantic_fingerprint(force_recompute=True)` (`9074c5babeb6206c…`) và `dynamic_construction_surface` (`c1075aaff083b653…`) vào hàm băm danh tính cache dùng chung. Kiểm định qua `backend/cache_identity.lock.json` (`CACHE_VERSION = "159"`). |
| **P2** (`Wire Diagnostics`) | `c03c0086da0d4c8051266de9b0a04c037157c365` | `backend/app/ai/typed_fact_next_extraction.py` | Thêm `summarize_wire_payload_shape()` phát hành lược đồ `typed-fact-next-wire-diagnostic/1` khi bật `AXO_CAPTURE_WIRE_DIAGNOSTICS=1`. Lược bỏ sạch khóa nhạy cảm (`<REDACTED>`) và không ghi văn bản đề bài hay token thô. Kiểm: `test_p2_wire_diagnostics_hook_captures_secret_free_shape_offline`. *Lưu ý:* Live capture thực tế với Gemini vẫn `BLOCKED_LIVE_CAPTURE_APPROVAL` khi `ALLOW_LIVE_AI=0`. |
| **P3** (`Cube from Diagonal C10`) | `cbb6c6840c43e655c56ecd05e0eb5a687ed9a676`, `eef3e4cba9c30069712b37fb1bcd006602d7df0c` | `backend/app/simulation/geometry_functions/planner.py`, `backend/app/simulation/geometry_functions/engine.py` | Tổng quát hóa dẫn xuất cạnh hình lập phương từ đường chéo khối (`d = a√3`, chứng chỉ `CUBE_SPACE_DIAGONAL_TO_EDGE`) và đường chéo mặt (`df = a√2`, chứng chỉ `CUBE_FACE_DIAGONAL_TO_EDGE`) trên mọi đỉnh hợp lệ trực tiếp trong `engine.py` (không phát lời gọi `equal_length` phụ từ `planner.py`, bảo toàn provenance `served-H01_CUBE` & Source Gate), giữ kiểm mâu thuẫn `INCONSISTENT_FACTS` / `NON_POSITIVE_LENGTH`. Kiểm: `test_cube_from_diagonal.py` (`9` ca PASS) + 394/394 kiểm thử hồi quy liên quan. |
| **P4** (`/api/analyze` Dynamic Hook & Parity) | `83249b9d40000b762fa1a5923b404242a74c04a9`, `fbe46ecadc03e954a8adbd4ea9a9ea7045ea96bc` | `backend/app/ai/adapter4_route.py`, `backend/app/simulation/construction/bridge.py`, `backend/app/simulation/construction/integration.py`, `backend/app/simulation/construction/verifier.py` | Khắc phục Lỗi #4 (`adapter4_route.py` nhận cả `TypedFactNextPayloadV2` ngoài `dict` tại `run_typed_fact_next_v2_route`) và Lỗi #5 (`bridge.py` + `verifier.py` chuẩn hóa `length_unit="1"` không gắn chữ `'a'` khi đề không có đơn vị tham số `a`, đồng thời giải quyết lỗi `DUPLICATE_GEOMETRIC_CONSTRUCTION`), chuẩn hóa `answers_agree()` hỗ trợ căn thức (`15√34/34 == 15*sqrt(34)/34`). |

---

## 2. Xử lý 5 toán tử hoãn trong Registry `/33`

`5` toán tử dựng phụ (`op.midpoint_of_segment`, `op.centroid_of_triangle`, `op.circumcenter_of_triangle`, `op.orthocenter_of_triangle`, `op.line_through_two_points`) không bổ sung hàm mới phá vỡ hợp đồng cố định `Registry /33`; chúng hoạt động dưới dạng wrapper đã kiểm chứng trên toán tử/định lý Kernel có sẵn trong `OPERATOR_SPECS` (`backend/app/simulation/construction/operators.py`), giữ nguyên hoàn toàn bất biến `Registry /33` và `geometry-functions/33`.
