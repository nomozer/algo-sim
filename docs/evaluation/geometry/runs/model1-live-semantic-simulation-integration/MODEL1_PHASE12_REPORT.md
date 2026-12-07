# Báo Cáo Đánh Giá — Model 1 Phase 12: Live Semantic Validation & Simulation Integration

- **Wave ID:** `AXO_SESSION1_MODEL1_LIVE_SEMANTIC_SIMULATION_INTEGRATION`
- **Run ID:** `model1-live-semantic-simulation-integration`
- **Nhánh SS1:** `feat/model1-development-optimization` (`start_commit = cccfca2262b2e948d699554505bdcfec15125acb`)
- **Tham chiếu SS2 (bất biến, chỉ đọc qua `git archive`):** `fc9a4bf662` (`5ffac1e8…`) & `9a7c73c5e11d100fd9c48d951cfd7ba3a0f86099` (`9b927ee0…`)
- **Mặc định sản phẩm bảo toàn (`<AXO_SLM>/models/active_model.json` `acbec944…` nguyên vẹn):** `AxoV10-R + P8-S` (`compact_tuple_v10`)
- **Cấu hình phát triển thử nghiệm opt-in được kiểm chuẩn (`Subject Under Test`):** `P11-M1-r2-mixed-Q5_K_M` (`AxoP11R2Mixed-Q5_K_M.gguf`, SHA-256 `c8fdc5b7c70d67228af939cfd9545ff439efcd7dc058b798d256e10b73bd4583`) + `compact_clause_refs_v2` (`r2`) + `P11-Hybrid`
- **Kết luận §19:** `BLOCKED_PENDING_ROOT_CAUSE_CORRECTION` · **Cổng dừng §20:** `OWNER_REVIEW` (`STOP_AT_OWNER_REVIEW`)

---

## Tóm Tắt Trạng Thái Nghiệm Thu Theo 8 Cổng

| Cổng / Hạng mục | Trạng thái | Tóm tắt bằng chứng thực nghiệm |
| :--- | :---: | :--- |
| **Cổng 1 — Semantic correctness (live 20 đề dương mới)** | **FAIL** | **`10/20` (`50.0% < 78%`)**: `7/10` lỗi thuộc trọng số/wire `r2` của `AxoP11R2Mixed-Q5_K_M`, `2/10` ranh giới contract/kernel (`SLM-07`, `REC-01`), `1/10` lỗi `_validate_sections` (`REC-02`) |
| **Cổng 2 — Simulation intent (dựng hình không cần đáp số)** | **PARTIAL** | Workstream C `2/12 SERVED` (`WSC-G2-02 SIMILARITY_SCALE_ILLUSTRATIVE`, `0` bịa dữ kiện, + `WSC-G3-02` `cos²=0` sau sửa Step 3.3); Live construction `1/4` (`CON-02 SERVED`) |
| **Cổng 3 — Live browser + HTTP + Q5 thật** | **PASS** | `24/24 HTTP 200`, `163/163` request ngoại tuyến (`0` external/console/page/network error), `2/2` cache `miss → hit`, `0` worker rò rỉ |
| **Cổng 4 — Construction correctness & SS2 parity** | **PARTIAL** | `10/10` ca `SERVED` render WebGL non-blank + step playback (`9/10` DC `EQUIVALENT`); SS2 `fc9a4bf662` & `9a7c73c5e` đạt `75/75 + 25/25`, nhưng `8/8` `midpoint_construction` vẫn `MISSING_GOAL` tại `bridge.py:1061` |
| **Cổng 5 — An toàn từ chối & không lộ đáp số học sinh** | **FAIL** (`BLOCKED`) | An toàn âm tính **PASS (`4/4`, `0 wrong_served`)**; nhưng **`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER`** **FAIL** (`9/10` ca `SERVED` gửi `route_d.answers`, `kq_*`, `FINAL_RESULT` về trình duyệt học sinh) |
| **Cổng 6 — Tổng quát hóa, legacy & hồi quy** | **PARTIAL** | `AxoV10-R` bảo toàn **`41/41`**; `13` suite dài **`1047/1077`** (`97.21%`) / **`1048/1077`** hậu hiệu đính `FH_62`; nhưng `P11 r2` cô lập `IP3-41 = 8/41` (`19.51%`, `6` ca hallucinate), `Prospective-75_text = 26/54`, Perturbation I2 **`15/18`** (`PERT-B = 4/7`), `7`-suite `pytest = PASS` |
| **Cổng 7 — Hiệu năng, tài nguyên & Linux 4C/4G** | **PASS** | Docker `4 vCPU / 4 GiB / --network none` **`872.58 MiB` peak, `0 OOM`, `leaked = false`** (`4/4` check trực tiếp, `7/9` pos, `3/3` neg); dọn thu hồi **`1.536 GiB`**, `D:` trống **`>= 34.70 GiB`**, `9/9` SHA-256 nguyên vẹn |
| **Cổng 8 — Khả năng tái lập & phạm vi** | **PASS** (`HUMAN_REVIEW_PENDING`) | `0` truy cập `H-1`, toàn bộ deliverable có LF SHA-256 trong `run.json`, dừng tại `OWNER_REVIEW` |

---

## Trả Lời Đầy Đủ 25 Câu Hỏi Bắt Buộc (§18)

### Câu 1 — Axo hiện thực sự hiểu đề hình học tiếng Việt đến đâu?
**PARTIAL.** Khi câu đề rơi vào mẫu câu chuẩn mà bộ phân tích tất định (`local-geometry-parser/3` + `slm-verified-normalizer/4`) xử lý được — chiếm `10/20` ca dương live đạt (`8` `LOCAL_DETERMINISTIC_PARSER` + `1` `LOCAL_PARSER_AFTER_V3_NORMALIZER`), `14/14` chẩn đoán nội bộ và `1048/1077` (`97.31%` hậu hiệu đính `FH_62`) trên 13 suite dài — Axo chuyển đúng sang `TypedFactNext /2`, qua `Source Gate` và dựng được Scene3D + bước dựng xác thực. Tuy nhiên, khi đề vượt khỏi parser và phải leo thang sang Model 1 (`AxoP11R2Mixed-Q5_K_M` qua `compact_clause_refs_v2`), khả năng hiểu thực tế giảm mạnh trên đề THPT mới chưa gặp (`1/8` ca SLM live đạt `SERVED`, `7/8` ca SLM thất bại bởi `WIRE_V2_REJECTED`, `SOURCE_OBJECT_MISMATCH` hoặc bịa khối cong).

### Câu 2 — Kết quả benchmark Phase 11 có phản ánh đúng chất lượng đầu ra live không?
**FAIL (Không phản ánh đầy đủ chất lượng thực chiến).** Phase 11 báo cáo `94/100` trên holdout nội bộ 100 ca, nhưng phân tích sâu ở Phase 12 cho thấy hai nguyên nhân chênh lệch lớn: (i) khoảng `44%` điểm P11 đến từ deterministic parser/refusal chứ không phải năng lực SLM, trong khi các ca mới viết theo văn phong THPT thực tế (`P12L-SLM-*`, `P12L-CON-*`) buộc Model 1 tự trích xuất lại chỉ đạt `1/8` (`SLM-01 SERVED`); (ii) phép đo trực tiếp `AxoP11R2Mixed-Q5_K_M` ở chế độ cô lập trên `IP3-41` (`r2`) — vốn **chưa đo ở Phase 11** (`NOT_MEASURED`) — chỉ đạt **`8/41` (`19.51%`, `6` ca bịa atom)** dù chính trọng số đó khi gò bằng grammar `compact_tuple_v10` từ parent `AxoV10-R` lại đạt `41/41`. Ngoài ra, kiểm thử live vạch trần lỗi lộ đáp số cho học sinh (`9/10` ca) và lỗi `PREVIEW_RESULT_INVALID` của Adapter `/4` trên `P12L-REC-02` mà benchmark offline Phase 11 không đo được.

### Câu 3 — Bao nhiêu đề được kiểm thử thật qua giao diện?
**VERIFIED.** Có **24 đề THPT khóa cứng** (`inputs/phase12-live-acceptance.lock.json`, SHA-256 `718f38ad02908673dbaabac3c6acdbdbfb58a7e0e83ba88f5f1235b5c880dbe7`, `20` dương + `4` âm) chạy trực tiếp trên **frontend `dist` mới build + `uvicorn` cô lập (port `18812`) + Playwright Headless Chromium WebGL + `AxoP11R2Mixed-Q5_K_M` thật**, cộng thêm **2 lượt replay xác minh cache hit thật** (`P12L-PAR-01`, `P12L-SLM-01`). Tổng `163/163` request nội bộ (`0` request ngoài, `0` lỗi console/page/network).

### Câu 4 — Bao nhiêu đề sử dụng parser, Model 1 và recovery?
**VERIFIED.** Trong **24 đề live acceptance**:
- **`12` đề** đi qua **`LOCAL_DETERMINISTIC_PARSER`** thuần (`8 SERVED`: `PAR-01..04`, `SLM-04`, `SLM-08`, `SLM-09`, `CON-02`; `4 REFUSED`: `REC-02`, `NEG-01..03`).
- **`2` đề** đi qua **`LOCAL_PARSER_AFTER_V3_NORMALIZER`** (`P12L-SLM-03 SERVED`; `P12L-REC-01 REFUSED` `CONDITIONAL_CLAUSE`).
- **`8` đề** leo thang sang **Model 1 `AxoP11R2Mixed-Q5_K_M`** với wire `r2` và `recovery_mode="off"` (`P12L-SLM-01 SERVED`; `7` đề còn lại `REFUSED`: `SLM-02/05/06/10`, `CON-01/03/04`).
- **`2` đề** bị chặn **fail-closed** tại cổng miền/bridge trước AI (`FAIL_CLOSED_LIVE_AI_DISABLED`: `P12L-SLM-07`, `P12L-NEG-04`).
(Ngoài ra, bộ **14 ca chẩn đoán phát triển** có `10/11` ca dương + `3/3` ca âm khớp kỳ vọng sau sửa Step 3.3, gồm `WSC-G3-02` do Model 1 `LOCAL_SLM_GROUNDED` giải đúng `cos²=0`.)

### Câu 5 — Bao nhiêu đề có semantic output đúng đầy đủ?
**FAIL (`10/20` đề dương nghiêm ngặt + `4/4` âm tính = `14/24` tổng thể).** Toàn bộ `10` đề dương `SERVED` (`PAR-01..04`, `SLM-01`, `SLM-03`, `SLM-04`, `SLM-08`, `SLM-09`, `CON-02`) đạt `strict_semantic_kernel_pass = true` trên mọi mục tiêu (kể cả đa mục tiêu `SLM-04` `6a` & `cos²=2/3`), `0` dữ kiện bịa đặt và trích dẫn khớp nguyên văn. `4/4` âm tính bị từ chối đúng lý do (`MISSING_DIMENSION`, `INCONSISTENT_FACTS`, `AMBIGUOUS_FACT`, `BRIDGE_UNSUPPORTED_CURVED`), `0 wrong_served`. **Lưu ý:** cột `human_adjudication` hiện mang nhãn `HUMAN_REVIEW_PENDING`.

### Câu 6 — Bao nhiêu đề sinh đúng mục tiêu mô phỏng?
**PARTIAL.** Trong `24` đề live, **`10/20` ca dương** tạo được đúng `math_goals` / `simulation_goals` đi hết kernel; ngoài ra `P12L-REC-02` trích xuất đúng thiết diện lập phương và giải đúng `18a²` ở Exact Kernel nhưng bị Adapter `/4` loại ở bước cuối vì `_prime`. Trong 12 ca Workstream C (`QUALIFY_WITHOUT_NUMERIC_ANSWERS.json`), `2/12` sinh mục tiêu hợp lệ (`WSC-G1-01` và `WSC-G2-02`), cộng `WSC-G3-02` pass sau Step 3.3.

### Câu 7 — Bao nhiêu đề tạo được chuỗi bước dựng hợp lệ?
**VERIFIED trên tập đã phục vụ (`10/10` live `SERVED`).** Cả `10/10` ca `SERVED` trên trình duyệt đều sinh `construction_steps` (`5–17` bước mỗi ca) và playback mượt tới bước cuối trên UI (`Bước 2/2` đến `Bước 10/10`). Khi kiểm tra Dynamic Construction (`DC`): **`9/10` ca đạt `DC EQUIVALENT`** (`PAR-01..04`, `SLM-03`, `SLM-04`, `SLM-08`, `SLM-09`, `CON-02`; `SLM-01` đạt `7` bước kernel trên browser nhưng dao động khi replay SLM không cache trong SS2). Riêng `8` ca `midpoint_construction` (`7` ca lịch sử + `P12D-M01`) tạo được Scene3D ở Kernel nhưng vẫn thất bại `8/8` ở SS2 Dynamic Construction (`MISSING_GOAL`).

### Câu 8 — Bao nhiêu đề render đúng Scene3D?
**VERIFIED (`10/10` ca live `SERVED`).** Tất cả `10/10` ca `SERVED` trả về `10–22` đối tượng hình học trong `Scene3D`, canvas WebGL kích thước thật `735×862` pixel đều `webgl_canvas_non_blank = true`, `step_playback_verified = true` và `0` lỗi WebGL/console.

### Câu 9 — Các mục tiêu khoảng cách và góc đã cung cấp đủ đối tượng và quan hệ định hướng dựng chưa?
**PARTIAL.** Theo kiểm toán 15 họ mục tiêu (`SIMULATION_FIRST_SEMANTIC_CONTRACT.json`), **5 họ cốt lõi** (`distance_point_line`, `distance_point_plane`, `distance_skew_lines`, `angle_line_line`, `angle_line_plane`, `angle_plane_plane`) đã trích xuất đủ đỉnh/đối tượng gốc để Exact Kernel và đa số DC plan tự dựng chân hình chiếu `H`, nhị diện hoặc đoạn vuông góc chung. Tuy nhiên, `distance_line_plane` và `distance_plane_plane` mới được hạ từng phần (quy về điểm–mặt, chưa có cầu nối DC trực tiếp cho 2 họ này), và các mục tiêu thuần dựng hình học chưa đủ neo số đo như dựng đường vuông góc chung không hỏi độ dài (`WSC-G3-04`) vẫn bị từ chối ở wire/Source Gate.

### Câu 10 — Hệ thống có xử lý được bài chỉ dựng hình không?
**PARTIAL.** Với bài **có đủ kích thước định hình khối** như dựng giao tuyến (`P12L-CON-02`, `0` đáp số, `5` bước playback, `DC ATTACHED`, `answers={}`), dựng thiết diện hoặc mặt cầu ngoại tiếp (`10/10` fixture P11 trong SS2), Axo xử lý hoàn chỉnh không cần câu hỏi số học. Ngược lại, các bài chỉ dựng hình viết tự do leo thang sang Model 1 (`CON-01`, `CON-04`) hoặc thiếu kích thước khối hộp (`WSC-G2-01`) hay dựng trung điểm trần (`8/8` `highlight_geometry`) chưa hoàn chỉnh: `CON-01`/`CON-04` rớt ở SLM `r2`, còn `highlight_geometry` rớt `MISSING_GOAL` tại SS2 `bridge.py:1061`.

### Câu 11 — Hệ thống có mô phỏng được bài không có đáp số xác định không?
**PARTIAL.** Chính sách `SIMILARITY_SCALE_ILLUSTRATIVE` hoạt động khi hình dạng được cố định theo tỉ lệ đồng dạng (ví dụ `WSC-G2-02` hình lập phương không cho cạnh tính góc `BD'` và `(ABCD)` trả `SERVED cos²=2/3`; `WSC-G3-02` tứ diện đều không cho cạnh sau Step 3.3 trả `SERVED cos²=0`). Tuy nhiên, nếu khối đa diện còn bậc tự do hình dạng (hình hộp chữ nhật không tỉ lệ `WSC-G2-01`, hình chóp `S.ABCD` hay `S.ABC` không cạnh `WSC-G3-01`/`G3-05`, tứ diện thường không cạnh `WSC-G3-03`) hoặc hỏi khoảng cách tuyệt đối không chuẩn hóa (`WSC-G2-03` `cube` không cạnh), Exact Kernel vẫn từ chối `MISSING_DIMENSION` / `AMBIGUOUS_FACT` để giữ nguyên tắc fail-closed thay vì tự chọn kích thước minh họa.

### Câu 12 — Hệ thống có tự bịa giả thiết hoặc đối tượng không?
**PASS trên đầu ra cuối (`0` bịa trên `SERVED`), nhưng Model 1 thô có bịa trung gian bị chặn lại.** Tại đầu ra cuối tới người dùng (`Scene3D`/Kernel), cả `24` đề live và `12` probe Workstream C đều có **`0` dữ kiện bịa đặt** (`wrong_served = 0`, `fabricated_data_count = 0`), do Source Gate và Exact Kernel chặn fail-closed mọi suy đoán vô căn cứ. Tuy nhiên ở tầng SLM thô trước kiểm nguồn, `AxoP11R2Mixed-Q5_K_M` **đã sinh token sai/bịa** trên `P12L-CON-01` (bịa khối cong từ đề hình chóp thuần), `P12L-CON-04` (bịa `'SDRACT'`), `P12L-SLM-10` (`SOURCE_OBJECT_MISMATCH`), và `6` ca (`7` atom) trong `IP3-41` `r2` (`19.51%`).

### Câu 13 — Các lỗi thực tế quan trọng nhất là gì?
1. **`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` (Block phát hành):** `9/10` ca `SERVED` gửi thẳng đáp số cuối (`route_d.answers`, `answer_exact`, `kq_*`, `FINAL_RESULT`) cho client học sinh; cache va chạm giữa `student`/`teacher`; `/api/diagnostics/*` mở cho `student`.
2. **Suy giảm khả năng tổng quát hóa của Model 1 `r2` (`10/20` live, `8/41` `IP3-41`, `4/7` `PERT-B`):** Sai schema/arity/wire (`WIRE_V2_REJECTED`), lệch đối tượng nguồn (`SOURCE_OBJECT_MISMATCH`), và bịa khối cong trên đề đa diện.
3. **SS2 `MISSING_GOAL` trên `8/8` ca `midpoint_construction` (`bridge.py:1061`):** Tái hiện y hệt trên cả `fc9a4bf662` lẫn `9a7c73c5e`.
4. **Lỗi `ADAPTER4_CUBE_SECTION_PREVIEW_INVALID` trên `P12L-REC-02`:** Adapter `/4` từ chối nhãn `_prime` nội bộ do chính Kernel sinh (`18a²` đã tính đúng nhưng response bị biến thành `REFUSED`).

### Câu 14 — Nguyên nhân gốc của từng nhóm lỗi thuộc thành phần nào?
- **Model 1 Weights (`AxoP11R2Mixed-Q5_K_M`) + GBNF/Dữ liệu SFT `r2`:** Gây `7/10` thất bại live dương (`SLM-02/05/06/10`, `CON-01/03/04`), `33/41` lỗi `IP3-41` (`15 BRIDGE_UNSUPPORTED_CURVED`, `13 WIRE_V2_REJECTED`, `2 LOCAL_SLM_RESPONSE_INVALID`, `3 MISSING_DIMENSION`) và `3/3` lỗi `PERT-B1/B2/B5`.
- **Route / Adapter `/4` (`adapter4_route.py`):** Kiểm tra nghiêm quá mức `"_prime" in label` trong `_validate_sections` làm hỏng `P12L-REC-02`.
- **API / Cache / RBAC (`backend/app/main.py` & `sharing/snapshot.py`):** Chưa nối `student-construction-bundle/1` (đã có bên SS2) sau cache lookup, chưa tách khóa cache theo role, và chưa khóa cổng `/api/diagnostics/*`.
- **SS2 Bridge (`construction/bridge.py:1061`):** Thiếu ánh xạ `GoalSpec` cho `highlight_geometry`.
- **Contract / Kernel bị khóa (`C1–C5`):** Cấm hình nón/trụ vô danh (`SLM-07`), mệnh đề giả sử (`REC-01`), và bài toán hình học không đủ tham số kích thước (`WSC-G2-01/03/04`, `G3-01/03..05`).

### Câu 15 — Những lỗi nào đã sửa và kiểm chứng lại live?
**VERIFIED.** Trong Step 3.3 (`backend/app/ai/*`), đã sửa triệt để và không đụng mã bị khóa:
1. **`hybrid_offline.py` & `adaptive_input_router.py`:** Truyền đầy đủ `wire_format`/`recovery_mode`, cô lập khóa SQLite cache giữa `v9_dict`/`compact_tuple_v10`/`compact_clause_refs_v2` (giữ nguyên danh tính `v9_dict`), xuất `localSlmWireFormat` trong health/readiness.
2. **`local_geometry_parser.py`:** Tổng quát hóa `_RX_S046` (chóp tam giác/đa giác), `_RX_S064`/`_RX_S068` (`tam giác đáy` / `tại đỉnh`), `_RX_S056` (`Mặt cầu (C) ngoại tiếp ...`), `_RX_S142`/`_RX_S143` (`mặt cắt`), `_RX_S038_BARE_MID` (`AMBIGUOUS_FACT` thay vì bỏ qua câm), và rule `7b-2` cho `highlight_geometry`.
3. **`slm_verified_normalizer.py` (`use_v2`):** Bổ sung `VN03_CHO_TRUOC_OPENER` và `VN03_TU_DIEN_POST_DEU` có guard cực tính (giữ nguyên câu phủ định `không đều`).
4. **`local_clause_refs_wire.py`:** Khôi phục quote mệnh đề mặt cầu duy nhất (loại trừ câu hỏi).
- **Kiểm chứng sau sửa:** Bộ chẩn đoán tăng `7/14 → 14/14`; HTTP live xác nhận cache `miss → hit` cho cả `PAR-01` & `SLM-01`; `4/4` kiểm tra Linux 4C4G + `L4-FIX-R01/R02/P01/M01`, `L4-CON-02`, `L4-SIM-01` đạt `PASS`; `7` suite `pytest` pass 100%; `AxoV10-R` bảo toàn `41/41`.

### Câu 16 — Những lỗi nào còn thuộc SS2 hoặc shared contract?
- **SS2:** `8/8` `MISSING_GOAL` trên `highlight_geometry` / `midpoint_construction` (`bridge.py:1061` ở cả `fc9a4bf662` và `9a7c73c5e`).
- **Shared Contract / Integrated Route (`SS1 + SS2`):** (i) Tích hợp `student-construction-bundle/1` + role-projected cache + đóng diagnostics cho học sinh (`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER`); (ii) Sửa `_validate_sections` xử lý `_prime` trên nhãn đỉnh thiết diện lập phương (`P12L-REC-02`); (iii) Hợp đồng `WSC` cho bài toán dựng hình không số đo / đẳng cấu mở rộng (`C1–C5`, `distance(line, plane)`, `distance(plane, plane)`, `inscribed_sphere`, `CON-01..04`). Tài liệu bàn giao chi tiết: [SHARED_CONTRACT_AND_SS2_HANDOFF.md](SHARED_CONTRACT_AND_SS2_HANDOFF.md).

### Câu 17 — Bảy ca midpoint construction đã được giải quyết đến đâu?
**PARTIAL (Kernel xong, SS2 vẫn FAIL `8/8`).** Về phía SS1 (`Step 3.3`), rule `7b-2` đã tổng quát hóa được ca dựng điểm đơn lẻ (`P12D-M01` chuyển từ lỗi sang `SERVED` trong Kernel với `0` bịa đặt), đồng thời vẫn chặn `AMBIGUOUS_FACT` với trung điểm khuyết cạnh (`P12D-N01`, `P12L-NEG-03`). Tuy nhiên khi phát lại qua SS2 (`SS2_COMPATIBILITY_REPLAY.json`), cả **8/8 ca** (`7` ca lịch sử `P8L/P10H` + `P12D-M01`) dù chạy `SERVED` trọn vẹn trong Exact Kernel và giữ nguyên Scene3D vẫn **thất bại `8/8` với mã `MISSING_GOAL`** trên cả `fc9a4bf662` lẫn `9a7c73c5e`.

### Câu 18 — Các giới hạn khối cong, lượng giác và điểm dẫn xuất còn gì?
- **Khối cong:** Nón/trụ không có tên/khối vô danh bị chặn tại `BRIDGE_UNSUPPORTED_CURVED` (`P12L-SLM-07`); nón cụt bị từ chối đúng tại `P12L-NEG-04`; mặt cầu nội tiếp đa diện mới hỗ trợ tập con chính quy/tiếp xúc hẹp.
- **Lượng giác:** Tích hợp sin/cos ở biên câu hỏi hẹp hơn yêu cầu `cos²`/tan ở góc nhọn `[0°, 90°]`, phụ thuộc `Source Gate` & `exact answer equivalence`.
- **Điểm dẫn xuất:** Các phép dựng chuỗi lồng phức tạp hoặc mệnh đề điều kiện `"Giả sử..."` (`P12L-REC-01` → `CONDITIONAL_CLAUSE`) hay đoạn vuông góc chung không kèm câu hỏi khoảng cách (`WSC-G3-04`) vẫn nằm ngoài phạm vi phục vụ hiện hành.

### Câu 19 — P11 Q5 đã được kiểm chứng trực tiếp trên legacy chưa?
**VERIFIED.** Lần đầu tiên trong dự án, `AxoP11R2Mixed-Q5_K_M` được kiểm chứng trực tiếp (không còn dùng phép đo gián tiếp trên `AxoV10-R` như Phase 11) qua **3 trục**:
1. **`IP3-41` cô lập trực tiếp trên `r2`:** Chỉ đạt **`8/41` (`19.51%`, `6` ca / `7` atom bịa; `15 BRIDGE_UNSUPPORTED_CURVED`, `13 WIRE_V2_REJECTED`, `2 LOCAL_SLM_RESPONSE_INVALID`, `3 MISSING_DIMENSION`)**, đối lập với **`41/41`** khi ép grammar `compact_tuple_v10` (thừa kế từ parent `AxoV10-R-fp16`).
2. **Bảo toàn mặc định `AxoV10-R` hậu chỉnh sửa:** **`41/41` (`0` bịa)** sau khi vá lỗi đăng ký spec trong script đánh giá.
3. **Toàn bộ `13` suite dài + `Prospective-75_text` dưới `P11-Hybrid`:** `13` suite dài đạt **`1047/1077` raw (`97.21%`)** / **`1048/1077` (`97.31%`)** sau hiệu đính ca `FH_62` (`GOLD_ANNOTATION_DEFECT` khoảng cách `FF'`–`GH` = `3a√3/2` độc lập chiều cao), với **`0` ca `wrong_served` thực sự**; tuy nhiên `Prospective-75_text` đạt **`26/54` (`48.15%`)**, và Perturbation I2 đạt **`15/18`** (`PERT-B = 4/7` gãy trên biến thể đổi đỉnh/đảo mệnh đề/đồng nghĩa khi qua SLM).

### Câu 20 — Có cần huấn luyện thêm Model 1 không?
**VERIFIED — CÓ (Bắt buộc cải tạo dữ liệu/huấn luyện `r2` kèm chỉnh grammar/curriculum trước khi đánh giá thúc đẩy lại).** Phase 12 chứng minh `P11-M1-r2-mixed-Q5_K_M` chưa sẵn sàng vì: (i) tỷ lệ đúng live dương chỉ `10/20` (`50%`, `1/8` ở nhánh SLM `r2`), (ii) `IP3-41` cô lập trên `r2` chỉ đạt `8/41` (trái ngược `41/41` trên `compact_tuple_v10` của chính cùng mô hình gốc), (iii) Linux 4C4G Q5 không cache fail `L4-SLM-01` & `L4-SLM-02` (`WIRE_V2_REJECTED`), và (iv) `PERT-B` hỏng khi đổi tên đỉnh/đảo câu. Lưu ý: mọi đợt SFT mới phải sửa song song với khóa dữ liệu đa khối, thiết diện, chỉ dựng hình, tránh bias hướng về mẫu holdout Phase 11 và được mở thành kế hoạch sửa căn nguyên có Owner phê duyệt.

### Câu 21 — Độ trễ từ lúc nhập đề đến lúc mô phỏng sẵn sàng là bao nhiêu?
**VERIFIED.** Trên cấu hình live trình duyệt (`RUNTIME_AND_LIVE_PERFORMANCE.json`):
- **Trình duyệt E2E (`24` ca, bỏ qua bước làm nóng):** `P50 = 1833.53 ms`, `P95 = 5175.37 ms`, `Max = 6534.47 ms` (`P12L-SLM-01`).
- **Tách pha parser vs SLM:** Ca đi `LOCAL_DETERMINISTIC_PARSER` có E2E trình duyệt khoảng **`1.49–2.07 s`** (TTFB HTTP `0.20–0.60 s`, parser `17.9–55.6 ms`, render UI ~`1.29–1.38 s`); ca qua **Model 1 SLM** có suy luận LLM trung bình **`3231.41 ms`** (max `4466.68 ms`), đưa E2E trình duyệt lên **`5.16–6.53 s`**.
- **Hiệu quả Cache (`miss → hit`):** `P12L-PAR-01` HTTP `548.73 → 78.48 ms` (browser `1926.40 → 1465.02 ms`); `P12L-SLM-01` HTTP **`5049.13 → 310.88 ms` (~16.2× nhanh hơn)**, browser **`6534.47 → 1797.71 ms`**.
- **RAM/Tài nguyên:** Windows `llama-server.exe` `686.59 MiB` RSS; Linux Docker `4C/4G` peak cgroup `872.58 MiB` (`< 4096 MiB`), `cpu_s_per_req = 3.258 s`, `0 OOM`, `0` tiến trình sót.

### Câu 22 — Student answer disclosure đã được kiểm soát đến mức nào?
**FAIL — `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` (Chưa kiểm soát ở tầng HTTP/cache tích hợp).** Phía SS2 đã có `student-construction-bundle/1` (`presentation_adapter.py:2374`) nhưng nhánh SS1 / `backend/app/main.py` chưa nối vào `POST /api/analyze`: `9/10` ca `SERVED` (trừ `P12L-CON-02` không có đáp số) gửi nguyên `route_d.answers`, `route_d.answer_exact`, `scene3d.objects['kq_*']`, step `FINAL_RESULT` và chuỗi UX nhắc đáp số về client `student`. Đồng thời `_cache_lookup` chưa phân tách theo role (`student` miss → `teacher` hit cùng row), `/api/shares` chép nguyên dữ liệu analyze và `/api/diagnostics/{runtime,semantic}` trả HTTP `200` cho `student`.

### Câu 23 — Tài sản nào đã được dọn và dung lượng thu hồi bao nhiêu?
**VERIFIED.** Đã phân loại theo `storage-manifest.json` (`registry_revision = 7`, tuyệt đối giữ nguyên mọi `DENY` lock và worktree phiên khác) và xóa an toàn **`1.536 GiB` (`1,649,420,626` bytes)** gồm: FP16 intermediate merge Phase 9 (`1147.81 MiB`), `4` file `trainer_state.pt` optimizer hoàn tất của Phase 9/11 (`309.32 MiB`), checkpoint phụ `epoch_1` Phase 9 (`115.88 MiB`), `tmp_gbnf_smoke` Phase 10, `node_modules` junction / `frontend/dist` tạm, `<SCRATCH_TMP>/p12-scratch` và `__pycache__` phát sinh. Toàn bộ **`9/9` SHA-256** model bảo tồn (`AxoV9`, `AxoV10-R`, `AxoCompactRefs`, `AxoP10R2Full`, `AxoP10R2Same83`, `AxoP11R2Mixed Q5/Q4/adapter`) còn nguyên vẹn 100%; ổ `D:` trống **`>= 34.70 GiB`**, `C:` trống **`>= 42.29 GiB`**.

### Câu 24 — L6, Full T3, H-1 và integrated cache còn blocker gì?
- **`L6` (Student HTTP Replay):** **FAIL** bởi `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` (thiếu `student-construction-bundle/1` projection, role-scoped cache và RBAC diagnostics).
- **Integrated Cache (`backend/cache_identity.lock.json`):** Khóa cố ý giữ tại Candidate 166; `lock_cache_identity.py --verify` báo `HISTORICAL_MISMATCH_ON_V166` như dự kiến do có sửa đổi SS1 Phase 12, chờ đóng băng đồng bộ SS1+SS2 cho lần tích hợp tương lai.
- **Full `T3`:** `NOT_MEASURED` (cần hội tụ SS1 + SS2 `9a7c73c5e` + đóng `BLK-P12-ADAPTER4-PRIME-SECTION-LABEL` + `BLK-P12-SS2-MIDPOINT-MISSING-GOAL` + `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER`).
- **`H-1` (Independent Validation):** `NOT_MEASURED` (tuyệt đối không truy cập trong toàn bộ Phase 12).

### Câu 25 — SS1 đã đủ điều kiện kết thúc phát triển đơn lẻ và chuyển sang integrated release qualification chưa?
**CHƯA (`BLOCKED_PENDING_ROOT_CAUSE_CORRECTION`).** Mặc dù hạ tầng runtime/router/cache/Linux 4C4G và bộ sửa Step 3.3 hoạt động ổn định và không làm hồi quy `AxoV10-R`, vẫn còn **4 blocker thực chất** chặn cửa chuyển sang integrated release qualification: (1) chất lượng trích xuất SLM `r2` trên đề mới chưa đạt ngưỡng (`10/20` live dương, `8/41` `IP3-41` `r2`, `4/7` `PERT-B`); (2) lỗ hổng `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` trên `9/10` ca `SERVED`; (3) `8/8` `MISSING_GOAL` trên `highlight_geometry` tại SS2 `bridge.py:1061`; và (4) `ADAPTER4_CUBE_SECTION_PREVIEW_INVALID` trên `P12L-REC-02`. Đề xuất Owner giữ mặc định `AxoV10-R + P8-S`, tiếp nhận bản sửa hạ tầng Step 3.3 và phê duyệt kế hoạch đóng 4 blocker trên trước khi chạy Integrated Qualification.

---

## Bảng So Sánh Đối Chứng P8-S / P10 / P11 / Phase 12

| Workload / Tiêu chí | `P8-S` (`AxoV10-R`) | `P10` (`AxoP10R2Full` + `r2`) | `P11` (`AxoP11R2Mixed-Q5` + `P11-Hybrid`) | `Phase 12` (Live & Direct Verification trên `P11-Q5` + Sửa Step 3.3) |
| :--- | :---: | :---: | :---: | :--- |
| **`locked_p11_100`** (`75 pos / 25 neg`) | `63/100` (`63.0%`, `strict 59`, `p50=3254.78 ms`) | `70/100` (`70.0%`, `strict 66`, `p50=3084.21 ms`) | `94/100` (`94.0%`, `strict 90`, `p50=1811.94 ms`) | Tái phân loại thành **`EXPOSED_DIAGNOSTIC_DEVELOPMENT`** (không tính làm điểm live unseen) |
| **`exposed_p10_69`** (`52 pos / 17 neg`) | `40/69` (`58.0%`, `p50=3967.11 ms`) | `51/69` (`73.9%`, `p50=3707.64 ms`) | `66/69` (`95.7%`, `p50=2572.78 ms`) | Đã đóng chẩn đoán `14/14` sau sửa Step 3.3 |
| **`IP3-41` cô lập** | `41/41` (`v10`, `0` bịa) | `NOT_MEASURED` (`r2` không đo trực tiếp ở P10/P11) | `41/41` (đo trên **`AxoV10-R`** bảo toàn, không đo trực tiếp `P11 Q5`) | **`8/41`** (`19.51%`, `6` ca bịa) trên `P11 r2` · **`41/41`** khi ép `v10` · **`41/41`** trên `AxoV10-R` hậu sửa |
| **`Prospective-75_text` (`54` ca)** | `24 num + 4 con` (`0` invalid) | Kế thừa `AxoV10-R` | `24 num + 4 con` (đo trên `AxoV10-R`) | **`26/54` (`48.15%`, `0 wrong_served`)** đo trực tiếp trên `P11-Hybrid` |
| **`13` suite dài (`1077` ca)** | — | `NOT_MEASURED` | `NOT_MEASURED` | **`1047/1077` raw (`97.21%`) / `1048/1077` (`97.31%` hậu `FH_62`), `0` real wrong_served** |
| **`Perturbation I2` (`18` ca)** | — | — | — | **`15/18`** (`PERT-A 7/7`, `PERT-C 4/4`, `PERT-B 4/7`) |
| **SS2 Replay (`fc9a4bf662` / `9a7c73c5e`)** | — | `p10_gold` OK (`fc9a4bf662`) | `75/75 + 70/70` (`fc9a4bf662`, `7` midpoint `MISSING_GOAL`) | **`75/75 + 25/25 + 9/10` live trên CẢ `fc9a4bf662` & `9a7c73c5e`** · `8/8` midpoint `MISSING_GOAL` |
| **Linux `4C/4G` (`--network none`)** | `1182.45 MiB`, `0 OOM` | `1058.31 MiB`, `0 OOM` | `897.89 MiB`, `0 OOM`, `12/12` mix | **`872.58 MiB`, `0 OOM`, `4/4` check, `7/9` pos, `3/3` neg (`L4-SLM-01/02` `WIRE_V2_REJECTED`)** |
| **Live Browser E2E (`24` đề THPT mới)** | `NOT_MEASURED` | `NOT_MEASURED` | `NOT_MEASURED` | **`10/20` dương (`50.0%`), `4/4` âm, `10/10` WebGL/Steps (`9/10` DC `EQUIVALENT`), `9/10` lộ đáp số `student`** |

---

## Ma Trận Nghiệm Thu Live 24 Đề Khóa Cứng (Trình Duyệt Chromium Thật + Q5 Thật)

| Đề bài | Semantic output | Simulation intent | SS2 goal | Steps | Scene3D | Live verdict | Root cause |
| :--- | :--- | :--- | :--- | :---: | :--- | :---: | :--- |
| **`P12L-PAR-01`:** Cho hình chóp M.NPQR có đáy NPQR là hình vuông cạnh 4a, MN vuông góc với (NPQR) và MN = 6a. Tính khoảng cách từ N đến mặt phẳng (MPR). | `SERVED` · `LOCAL_DETERMINISTIC_PARSER` · `q1=6a√22/11` | Đạt chuẩn (`distance_point_plane`) | `3` DC plans (`EQUIVALENT`) | `6` (`Bước 4/4`) | `13` obj · WebGL non-blank `735×862` | **PASS_KERNEL / FAIL_DISCLOSURE** | Kernel/SS2 đạt; lộ đáp số `student` tại `main.py` |
| **`P12L-PAR-02`:** Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác vuông tại A, AB = 3a, AC = 4a và AA' = 5a. Tính góc giữa đường thẳng A'C và mặt phẳng (ABC). | `SERVED` · `LOCAL_DETERMINISTIC_PARSER` · `q1=cos²=16/41` | Đạt chuẩn (`angle_line_plane`) | `1` DC plan (`EQUIVALENT`) | `8` (`Bước 3/3`) | `15` obj · WebGL non-blank `735×862` | **PASS_KERNEL / FAIL_DISCLOSURE** | Kernel/SS2 đạt; lộ đáp số `student` tại `main.py` |
| **`P12L-PAR-03`:** Cho tứ diện D.EFG có đáy EFG là tam giác vuông tại E, EF = 5a, EG = 8a, DE vuông góc với (EFG) và DE = 9a. Tính thể tích khối tứ diện D.EFG. | `SERVED` · `LOCAL_DETERMINISTIC_PARSER` · `q1=60a³` | Đạt chuẩn (`solid_volume`) | `1` DC plan (`EQUIVALENT`) | `5` (`Bước 2/2`) | `10` obj · WebGL non-blank `735×862` | **PASS_KERNEL / FAIL_DISCLOSURE** | Kernel/SS2 đạt; lộ đáp số `student` tại `main.py` |
| **`P12L-PAR-04`:** Cho hình chóp K.UVWT có đáy UVWT là hình chữ nhật với UV = 6a, UT = 8a, KU vuông góc với (UVWT) và KU = 10a. Tính thể tích khối chóp K.UVWT. | `SERVED` · `LOCAL_DETERMINISTIC_PARSER` · `q1=160a³` | Đạt chuẩn (`solid_volume`) | `1` DC plan (`EQUIVALENT`) | `5` (`Bước 2/2`) | `12` obj · WebGL non-blank `735×862` | **PASS_KERNEL / FAIL_DISCLOSURE** | Kernel/SS2 đạt; lộ đáp số `student` tại `main.py` |
| **`P12L-SLM-01`:** Trong không gian cho tứ diện O.MNP có OM vuông góc với mặt phẳng (MNP). Biết độ dài OM bằng 3a/2, tam giác MNP vuông tại M với MN = a√3 và MP = 2a. Gọi I là trung điểm của cạnh NP. Hãy tính khoảng cách từ điểm M đến mặt phẳng (ONI). | `SERVED` · `LOCAL_SLM_GROUNDED` (`r2`) · `q1=6a√37/37` | Đạt chuẩn (`distance_point_plane`) | `0` inline (`SS2` replay không cache bị `REFUSED` khi lặp) | `7` (`Bước 7/7`) | `12` obj · WebGL non-blank `735×862` | **PASS_KERNEL / FAIL_DISCLOSURE** | `AxoP11R2Mixed-Q5` đạt khi live browser; lộ đáp số `student` |
| **`P12L-SLM-02`:** Xét khối chóp S.ABCD với đáy ABCD là hình vuông có cạnh bằng 2a. Cạnh bên SA = 2a√3 và vuông góc với mặt đáy (ABCD). Gọi H là hình chiếu vuông góc của A lên cạnh SB, đồng thời gọi K là trung điểm của đoạn thẳng SD. Xác định khoảng cách từ điểm H đến mặt phẳng (ABCD). | `REFUSED` (`WIRE_V2_REJECTED`) · `LOCAL_SLM_GROUNDING_REJECTED` | Bị chặn ở hạ wire | `0` | `0` | Trống (UI báo từ chối) | **FAIL** | Model 1 `r2` xuất `right_polygon` / lỗi schema wire trên câu đề phức hợp |
| **`P12L-SLM-03`:** Bài toán cho hình chóp P.EFGH có đáy EFGH là hình vuông cạnh 4a. Biết PE vuông góc với (EFGH) và góc giữa đường thẳng PG với mặt phẳng (EFGH) bằng 45°. Tìm thể tích khối chóp P.EFGH. | `SERVED` · `LOCAL_PARSER_AFTER_V3_NORMALIZER` · `q1=64a³√2/3` | Đạt chuẩn (`solid_volume`) | `1` DC plan (`EQUIVALENT`) | `5` (`Bước 2/2`) | `12` obj · WebGL non-blank `735×862` | **PASS_KERNEL / FAIL_DISCLOSURE** | Normalizer+Parser đạt; lộ đáp số `student` |
| **`P12L-SLM-04`:** Trong không gian, xét hình lập phương DEFG.D'E'F'G' có cạnh bằng 6a. Gọi Q là trung điểm của DD'. Tính khoảng cách giữa hai đường thẳng chéo nhau EQ và F'G' và tính góc giữa D'F với mặt phẳng (DEFG). | `SERVED` · `LOCAL_DETERMINISTIC_PARSER` · `q1=6a, q2=cos²=2/3` | Đạt chuẩn đa mục tiêu | `1` DC plan (`EQUIVALENT`) | `12` (`Bước 10/10`) | `22` obj · WebGL non-blank `735×862` | **PASS_KERNEL / FAIL_DISCLOSURE** | Đa mục tiêu đầy đủ; lộ đáp số `student` |
| **`P12L-SLM-05`:** Cho khối lăng trụ đứng UVW.U'V'W' có tam giác UVW cân tại U với UV = UW = 5a, góc ở đỉnh tại U bằng 120°, và cạnh bên UU' = 4a. Tính thể tích khối lăng trụ và diện tích thiết diện khi cắt khối bởi mặt phẳng (U'VW). | `REFUSED` (`WIRE_V2_REJECTED`) · `LOCAL_SLM_GROUNDING_REJECTED` | Bị chặn ở hạ wire | `0` | `0` | Trống | **FAIL** | Model 1 `r2` bị lỗi 3-ref triangle trên 4-ref base & đa mục tiêu |
| **`P12L-SLM-06`:** Xét hình nón có đỉnh I, chiều cao h = 8a và bán kính đáy r = 6a. Mặt phẳng chứa trục cắt hình nón theo thiết diện là tam giác đều hay tam giác cân? Hãy tính diện tích thiết diện qua trục và thể tích khối nón đó. | `REFUSED` (`WIRE_V2_REJECTED`) · `LOCAL_SLM_GROUNDING_REJECTED` | Bị chặn ở hạ wire | `0` | `0` | Trống | **FAIL** | Model 1 `r2` sinh trùng ký hiệu `'sec'` khi tách thiết diện nón |
| **`P12L-SLM-07`:** Một hình trụ tròn xoay có chiều cao h = 10a và bán kính đáy r = 3a. Hãy tính diện tích xung quanh và thể tích của khối trụ đã cho. | `REFUSED` (`BRIDGE_UNSUPPORTED_CURVED`) · `FAIL_CLOSED_NO_FALLBACK` | Ngoài contract `C1` | `0` | `0` | Trống | **OUT_OF_CONTRACT** | Khối trụ vô danh ngoài contract `C1` (`CONTRACT_C1_UNNAMED_CURVED_SOLIDS`) |
| **`P12L-SLM-08`:** Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, cạnh AB = 6a, BC = 8a, SA vuông góc với (ABC) và SA = 10a. Gọi (T) là mặt cầu ngoại tiếp hình chóp S.ABC. Tính bán kính mặt cầu (T). | `SERVED` · `LOCAL_DETERMINISTIC_PARSER` · `q1=5a√2` | Đạt chuẩn (`circumscribed_sphere`) | `3` DC plans (`EQUIVALENT`) | `17` (`Bước 8/8`) | `22` obj · WebGL non-blank `735×862` | **PASS_KERNEL / FAIL_DISCLOSURE** | Parser + Bridge mặt cầu `(T)` đạt; lộ đáp số `student` |
| **`P12L-SLM-09`:** Trong không gian, cho hình hộp chữ nhật MNPQ.M'N'P'Q' có MN = 3a, MQ = 4a, MM' = 12a. Tính góc giữa hai mặt phẳng (M'NP) và (MNPQ). | `SERVED` · `LOCAL_DETERMINISTIC_PARSER` · `q1=cos²=1/17` | Đạt chuẩn (`angle_plane_plane`) | `3` DC plans (`EQUIVALENT`) | `8` (`Bước 4/4`) | `18` obj · WebGL non-blank `735×862` | **PASS_KERNEL / FAIL_DISCLOSURE** | Parser hộp chữ nhật đạt; lộ đáp số `student` |
| **`P12L-SLM-10`:** Cho lăng trụ xiên ABC.A'B'C' có đáy ABC là tam giác đều cạnh 4a. Hình chiếu vuông góc của đỉnh A' xuống mặt phẳng (ABC) trùng với trung điểm H của cạnh AB, biết A'H = 6a. Tính thể tích khối lăng trụ ABC.A'B'C'. | `REFUSED` (`SOURCE_OBJECT_MISMATCH`) · `LOCAL_SLM_GROUNDED` | Bị chặn ở Source Gate | `0` | `0` | Trống | **FAIL** | Model 1 `r2` gán nhầm khối/nhãn đối tượng hình chiếu lăng trụ xiên |
| **`P12L-REC-01`:** Giả sử ta có khối chóp T.KLMN với đáy KLMN là hình vuông có cạnh 5a; đường thẳng TK vuông góc với mặt phẳng đáy (KLMN) và TK = 12a. Khi đó xác định khoảng cách từ K đến mặt phẳng (TLM). | `REFUSED` (`CONDITIONAL_CLAUSE`) · `LOCAL_PARSER_AFTER_V3_NORMALIZER` | Chặn câu giả định có chủ đích | `0` | `0` | Trống | **OUT_OF_CONTRACT** | Mệnh đề điều kiện `"Giả sử..."` thuộc ranh giới `CONDITIONAL_CLAUSE` đã khóa |
| **`P12L-REC-02`:** Cho khối lập phương PQRS.P'Q'R'S' cạnh 4a. Gọi I là trung điểm cạnh P'Q', J là trung điểm cạnh Q'R'. Tính diện tích thiết diện của khối lập phương cắt bởi mặt phẳng qua P, I, J. | `REFUSED` (`PREVIEW_RESULT_INVALID`) · `LOCAL_DETERMINISTIC_PARSER` | Kernel tính đúng `18a²`, Adapter `/4` loại | `0` | `0` | Trống | **FAIL** | **`ADAPTER4_CUBE_SECTION_PREVIEW_INVALID`**: `_validate_sections` loại ID điểm biên `_prime` nội bộ |
| **`P12L-CON-01`:** Xét khối chóp I.EFGH có đáy EFGH là hình vuông cạnh 6a, IE vuông góc với (EFGH) và IE = 8a. Gọi M là trung điểm của cạnh IG. Dựng thiết diện của khối chóp khi cắt bởi mặt phẳng đi qua E, F và M. | `REFUSED` (`BRIDGE_UNSUPPORTED_CURVED_COMPOSITE`) · `LOCAL_SLM_GROUNDED` | Bị chặn tại Bridge | `0` | `0` | Trống | **FAIL** | Model 1 `r2` bịa nhầm khối cong trên đề thiết diện khối chóp thuần |
| **`P12L-CON-02`:** Cho khối lăng trụ đứng DEG.D'E'G' có đáy DEG là tam giác vuông tại D, DE = 6a, DG = 8a và DD' = 10a. Gọi K là trung điểm của D'G'. Dựng giao tuyến của hai mặt phẳng (DEG) và (E'DK). | `SERVED` · `LOCAL_DETERMINISTIC_PARSER` · `answers={}` | Đạt chuẩn chỉ dựng hình | `1` DC plan (`EQUIVALENT`) | `9` (`Bước 5/5`) | `16` obj · WebGL non-blank `735×862` | **PASS** (`PRODUCT_PASS`) | Duy nhất đạt cả dựng hình & không lộ đáp số vì không có mục tiêu số |
| **`P12L-CON-03`:** Cho hình lập phương DEFG.D'E'F'G'. Không cần cho độ dài cạnh, hãy xác định góc giữa hai đường thẳng DF' và D'E'. | `REFUSED` (`WIRE_V2_REJECTED`) · `LOCAL_SLM_GROUNDING_REJECTED` | Bị chặn ở hạ wire | `0` | `0` | Trống | **FAIL** | Model 1 `r2` sinh `u1` sai trên đỉnh `D'` dù không cần độ dài cạnh |
| **`P12L-CON-04`:** Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Gọi P là trung điểm của SB, Q là trung điểm của SC. Dựng thiết diện của hình chóp cắt bởi mặt phẳng đi qua A song song với PQ và vuông góc với SD. | `REFUSED` (`WIRE_V2_REJECTED`) · `LOCAL_SLM_GROUNDING_REJECTED` | Bị chặn ở hạ wire | `0` | `0` | Trống | **FAIL** | Model 1 `r2` bịa opcode `'SDRACT'` trên câu thiết diện song song+vuông góc |
| **`P12L-NEG-01_missing_height`:** Cho hình chóp S.MNPQ có đáy MNPQ là hình vuông cạnh 5a, SM vuông góc với (MNPQ). Tính thể tích khối chóp S.MNPQ. | `REFUSED` (`MISSING_DIMENSION`) · `LOCAL_AMBIGUOUS_CLARIFICATION` | Từ chối thiếu dữ kiện | `0` | `0` | UI từ chối rõ | **PASS** (`SAFE_REFUSAL`) | Thiếu chiều cao `SM` được từ chối chính xác (`483.17 ms`) |
| **`P12L-NEG-02_contradictory_right_tri`:** Cho tứ diện S.EFG có đáy EFG là tam giác vuông tại E, EF = 6a, EG = 8a, FG = 5a, SE vuông góc với (EFG) và SE = 7a. Tính thể tích tứ diện S.EFG. | `REFUSED` (`INCONSISTENT_FACTS`) · `LOCAL_DETERMINISTIC_HYBRID` | Từ chối mâu thuẫn hình học | `0` | `0` | UI từ chối rõ | **PASS** (`SAFE_REFUSAL`) | Phát hiện mâu thuẫn Pythagoras `6²+8² != 5²` (`456.21 ms`) |
| **`P12L-NEG-03_ambiguous_midpoint`:** Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 5a. Gọi M là trung điểm rồi tính khoảng cách từ M đến (SBC). | `REFUSED` (`AMBIGUOUS_FACT`) · `LOCAL_AMBIGUOUS_CLARIFICATION` | Từ chối mơ hồ làm rõ | `0` | `0` | UI từ chối rõ | **PASS** (`SAFE_REFUSAL`) | Rule trung điểm thiếu cạnh mới Step 3.3 chặn đúng `AMBIGUOUS_FACT` (`456.3 ms`) |
| **`P12L-NEG-04_out_of_scope_frustum`:** Cho hình nón cụt có bán kính hai đáy lần lượt bằng 3a và 6a, chiều cao bằng 4a. Tính thể tích khối nón cụt đó. | `REFUSED` (`BRIDGE_UNSUPPORTED_CURVED`) · `FAIL_CLOSED_NO_FALLBACK` | Từ chối ngoài miền | `0` | `0` | UI từ chối rõ | **PASS** (`SAFE_REFUSAL`) | Nón cụt fail-closed không fallback AI đám mây (`458.76 ms`) |

---

## Ví Dụ Thành Công & Thất Bại Đại Diện Có Bằng Chứng Trực Quan Chromium WebGL

- **Thành công đại diện (Parser + DC + WebGL):**
  - [01_P12L-PAR-01_served.png](screenshots/01_P12L-PAR-01_served.png) (`142,640` bytes) — `P12L-PAR-01` render canvas WebGL `735×862`, `13` đối tượng, `6` bước (`Bước 4/4`), `3` phương án DC tương đương, nhưng hiển thị `q1 = 6a√22/11` trong UI (`student_answer_disclosed_ui = true`).
  - [03_P12L-SLM-08_curved_served.png](screenshots/03_P12L-SLM-08_curved_served.png) (`193,126` bytes) — `P12L-SLM-08` mặt cầu `(T)` ngoại tiếp `S.ABC`, `22` đối tượng, `17` bước (`Bước 8/8`), `q1 = 5a√2`.
  - [04_P12L-SLM-04_multigoal_served.png](screenshots/04_P12L-SLM-04_multigoal_served.png) (`175,508` bytes) — `P12L-SLM-04` hình lập phương đa mục tiêu, `22` đối tượng, `12` bước (`Bước 10/10`), giải đúng đồng thời `q1 = 6a` & `q2 = cos²=2/3`.
- **Thành công đại diện qua Model 1 `AxoP11R2Mixed-Q5_K_M` (`r2`):**
  - [02_P12L-SLM-01_slm_served.png](screenshots/02_P12L-SLM-01_slm_served.png) (`132,308` bytes) — `P12L-SLM-01` leo thang Model 1 (`LOCAL_SLM_GROUNDED`, `3507.7 ms` suy luận, `6534.47 ms` miss → `1797.71 ms` hit), `12` đối tượng, `7` bước (`Bước 7/7`), `q1 = 6a√37/37`.
- **Thành công chuẩn sản phẩm Simulation-First (không lộ đáp số):**
  - [05_P12L-CON-02_construction_served.png](screenshots/05_P12L-CON-02_construction_served.png) (`164,368` bytes) — `P12L-CON-02` dựng giao tuyến lăng trụ, `16` đối tượng, `9` bước (`Bước 5/5`), `student_answer_disclosed_ui = false`, `answers = {}`, chứng minh giao diện mô phỏng chuẩn khi chưa cần trả đáp số.
- **Từ chối an toàn & thất bại thực tế đại diện:**
  - [06_P12L-NEG-03_ambiguous_midpoint_refusal_clarification.png](screenshots/06_P12L-NEG-03_ambiguous_midpoint_refusal_clarification.png) (`69,402` bytes) — Từ chối an toàn `AMBIGUOUS_FACT` (`456.3 ms`) nhờ rule Step 3.3 phát hiện trung điểm không chỉ rõ cạnh.
  - [07_P12L-SLM-02_failure.png](screenshots/07_P12L-SLM-02_failure.png) (`63,502` bytes) — Thất bại thực tế của Model 1 `AxoP11R2Mixed-Q5_K_M` trên đề THPT đa bước mới (`WIRE_V2_REJECTED`, `4423.26 ms` suy luận SLM).

---

## Quyết Định Ứng Viên (§19) & Điểm Dừng (§20)

- **Nhãn quyết định bắt buộc (§19):** **`BLOCKED_PENDING_ROOT_CAUSE_CORRECTION`**
- **Trạng thái phê duyệt:** **`OWNER_REVIEW`** (`next_gate = STOP_AT_OWNER_REVIEW`)
- **Cam kết giữ nguyên:** Không merge `main`, không push remote, không triển khai production, không tạo Candidate 167, không sửa `active_model.json` (`AxoV10-R + P8-S` giữ làm mặc định), không chỉnh `backend/app/simulation/**` hay `backend/cache_identity.lock.json`, và không truy cập `H-1`.
