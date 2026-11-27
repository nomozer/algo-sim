# INTEGRATED ARCHITECTURE REPORT — MODEL 1 + SESSION 2 + CANDIDATE 159

**Phạm vi kiểm toán:** Tương thích kiến trúc phối hợp của Hybrid `/4` (`live` mặc định), Local Model 1 (`AxoV9`), Dynamic Construction Planner (`/2` `R1+O2`, mặc định `off`), và Model 2 (`M0`/`M5`/`Needle 3`/`Policy V3`, mặc định `off`) trên Candidate 159 (`ALLOW_LIVE_AI=0`).

---

## 1. Kiểm chứng 10 Bất biến Kiến trúc (§6)

1. **Quyền lực toán học duy nhất thuộc Exact Kernel /24:** Model 1 chỉ trích xuất cấu trúc trung gian trước Source Gate; Model 2 chỉ xếp hạng bước/tìm kiếm. Toàn bộ tọa độ, quan hệ và đáp số đi qua `Kernel /24` (`Fraction`/`Radical`) và kiểm định L0–L4 (`verifier.py`).
2. **Không bỏ qua Source Gate (`registry.kiem_nguon`):** Mọi luồng kể cả `bridge.py` trong tuyến dựng hình động đều bắt buộc chạy `planner.lap_ke_hoach` → `registry.kiem_nguon` trước khi dựng khung hình học.
3. **Bất biến đáp số (`Answer Invariance = True`):** Kiểm chứng qua ma trận 5 cấu hình (`INTEGRATED_TWO_MODEL_EVALUATION.json`, `15/15` kịch bản kiểm tra ĐẠT). Khi đáp số của Dynamic Planner sai khác Hybrid `/4`, `integration.py::answers_agree` từ chối gắn phương án động (Hybrid là nguồn thẩm quyền đáp số duy nhất).
4. **Cách ly khóa Cache theo cờ vận hành:** Mỗi tổ hợp `(HYBRID_ROUTE_MODE, AXO_DYNAMIC_CONSTRUCTION_MODE, AXO_MODEL2_ADVISOR_MODE)` phát sinh khóa cache tách biệt (5 khóa phân biệt cho 5 chế độ trong `INTEGRATED_TWO_MODEL_EVALUATION.json`), ngăn rò rỉ chéo dữ liệu giữa `live`, `local-only-scoped`, và chế độ thử nghiệm dựng hình động.
5. **Danh tính môi trường Cache 159 (`runtime_identity.py`):** `model1_semantic_fingerprint` (`9074c5ba…`) và `dynamic_construction_surface` (`c1075aaf…`) đều khóa trong `backend/cache_identity.lock.json` (`CACHE_VERSION = "159"`).
6. **Chẩn đoán wire L4/L5 không làm yếu chuẩn vào (P2):** `summarize_wire_payload_shape` chỉ ghi cấu trúc loại trừ bí mật khi bật `AXO_CAPTURE_WIRE_DIAGNOSTICS=1`, không làm dịu `parse_typed_fact_next_v2` hay Source Gate.
7. **Khép tổng quát C10 không hardcode (P3):** Dùng bất biến đại số `d² = 3a²` và `df² = 2a²` trong `Planner /26` + `Kernel /24`, hoạt động tổng quát trên mọi bộ đỉnh lập phương và mọi giá trị dương hợp lệ.
8. **Tính liên tục Scene3D & đa phương án:** `construction-plan-bundle.ts` khóa tập đỉnh ban đầu và đáp số khi chuyển phương án; giữ mặc định `AXO_DYNAMIC_CONSTRUCTION_MODE="off"` trên production.
9. **Không rò rỉ dữ liệu import hoặc side-effect khởi động:** Khởi tạo `construction/` không đặt mặc định `ALLOW_LIVE_AI=0` hay import `experimental/` (`0` import sai phạm).
10. **Giữ nguyên cấu hình mặc định an toàn:** `HYBRID_ROUTE_MODE="live"`, `AXO_DYNAMIC_CONSTRUCTION_MODE="off"`, `AXO_MODEL2_ADVISOR_MODE="off"`, `LOCAL_TEXT_MODEL1_VERIFIED=false`, `FULL_GEMINI_ROLE_REPLACEMENT_VERIFIED=false`.

---

## 2. Kết quả Ma trận Tích hợp 5 Chế độ (`INTEGRATED_TWO_MODEL_EVALUATION.json`)

| Chế độ | Mô tả | Served (trên 8 bài thử) | Cache Key riêng | Sai khác đáp số Hybrid |
|---|---|---|---|---|
| **1. `historical`** | `offline-replay/parser` (`dyn=off, m2=off`) | `6/8` | Riêng biệt | Baseline |
| **2. `integrated`** | Candidate 159 default flags (`parser`, `dyn=off, m2=off`) | `6/8` | Riêng biệt | `0` |
| **3. `local_text`** | Candidate 159 + Model 1 (`local-only-scoped`, `dyn=off`) | `7/8` (`+C10` via P3) | Riêng biệt | `0` (`Answer Invariance = True`) |
| **4. `dyn_det`** | Candidate 159 + Model 1 + Dynamic Planner `M0/M5` (`R1+O2`) | `7/8` | Riêng biệt | `0` |
| **5. `dyn_assisted`** | Candidate 159 + Model 1 + Dynamic Planner + `Needle 3` | `7/8` | Riêng biệt | `0` |

*(Toàn bộ 15/15 kiểm định chéo tự động của ma trận đều PASS.)*

---

## 3. Hồ sơ Hiệu năng & Bộ nhớ Hai Mô hình (`INTEGRATED_PERFORMANCE_PROFILE.json`, Host Windows CPU)

| Cấu hình đo | Latency p50 (ms) | Latency p95 (ms) | Combined Working Set RSS (MiB) | Peak RSS (MiB) |
|---|---|---|---|---|
| **Config 1:** Parser tất định (`dyn=off, m2=off`) | `27.96` | `82.404` | `110.2` (Python) | — |
| **Config 2:** + Model 1 `AxoV9` (`llama-server b12470`, warm) | `4,075.983` | `8,274.833` | `1,013.24` (`901.66` llama + `111.58` py) | — (Cold `8,967.82 ms`) |
| **Config 3:** + Dynamic Planner + `Needle 3` (không Model 1) | `37.91` (first scene) / `753.338` (complete) | — | `~117.14` + `~4.1` worker | Cold `Needle 3` `2,294.369 ms`; M2 add p50 `356.171 ms` |
| **Config 4:** Tích hợp đầy đủ M1 + Dynamic + `Needle 3` | `3,537.598` (first scene) / `5,384.043` (E2E) | — | Đồng cư trú như Config 5 | M2 add p50 `267.584 ms` |
| **Config 5:** Dual-resident RSS footprint | — | — | **`1,020.34`** (`114.66` py + `901.59` llama + `4.09` n3) | **`1,020.79`** |
| **Config 6:** Concurrency (`c=4` 8 req; `c=7` burst) | — | `c=4 max = 29,993.043` (< 30s) | — | **`c=7`: `3×503 LOCAL_SLM_BUSY`, `0×504`**, max `21,687.396 ms` |

**Chu kỳ khởi động worker:** Model 1 spawn = `14,144.8 ms`; Needle 3 spawn = `3,893.7 ms`. Thiết bị vật lý yếu 4–8 GiB RAM và container Linux vật lý **chưa được đo thực tế (`NOT_MEASURED`)**.
