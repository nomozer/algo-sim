# Báo Cáo Nghiên Cứu & Phát Triển Model 1 Phase 10 — Semantic Learning & Generalization

**Trạng thái phát hành:** `OWNER_REVIEW` (`governance_action = STOP_AT_OWNER_REVIEW`; giữ nguyên `AxoV10-R` + `P8-S` làm mặc định sản phẩm; chấp nhận `r2` + `AxoP10R2Full-Q4_K_M.gguf` làm ứng viên phát triển thử nghiệm opt-in thay thế `r1` / `P9-E`; `L6 = NOT_MEASURED`, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `PRODUCTION_DEPLOYMENT_VERIFIED = NO`).

---

## 1. Bảng Phân Loại Trạng Thái Kiểm Chứng Theo Workstream

| Workstream / Hạng mục | Phân loại | Bằng chứng định lượng & artifact |
|---|---|---|
| **A.** Chẩn đoán thất bại Phase 9 (`r1`) & quy kết từng ca (`18` nhóm lỗi) | `VERIFIED` / `PASS` | Tái lập `20/20 raw_sha256` khớp tuyệt đối Phase 9, loại trừ lỗi template/BOS/EOS/Q4 đơn thuần → [FAILURE_ATTRIBUTION_AND_TRAINING_DIAGNOSIS.json](FAILURE_ATTRIBUTION_AND_TRAINING_DIAGNOSIS.json) |
| **B.** Biểu diễn `compact_clause_refs_v2` (`r2`), GBNF, lowering & Same-83 Causal Ablation | `VERIFIED` / `PASS` | `41 passed` tests (`test_local_clause_refs_wire.py` + `test_local_semantic_wire.py`), giảm `2.48x–3.11x` completion tokens, giữ nguyên 83 mẫu tăng `2/20 -> 14/20` Q4+GBNF (`7.0x`) → [REPRESENTATION_ABLATION_RESULTS.json](REPRESENTATION_ABLATION_RESULTS.json) |
| **C.** Phát triển dữ liệu đa năng lực, chống trùng & khóa holdout độc lập nội bộ (`69` ca) | `VERIFIED` / `PASS` | `train=259` (`227 r2 + 32 V10 replay`), `val=40`, `holdout=69` (`0` trùng exact/skeleton/lịch sử; `protected_overlap = NOT_MEASURED`) → [DATASET_AUDIT_AND_NONOVERLAP.json](DATASET_AUDIT_AND_NONOVERLAP.json), [phase10-internal-holdout.lock.json](inputs/phase10-internal-holdout.lock.json) |
| **D.** Huấn luyện Curriculum (`Half 130` vs `Full 259`), chọn checkpoint free-running & đo delta `FP32 -> Q4` | `VERIFIED` / `PASS` | `val40` FP32 `37/40 (92.5%)` (`pos=30/32, neg=7/8, wrong=0`), `Q4+GBNF` `33/40` (`polyhedra 24/24`) → [TRAINING_CURRICULUM_AND_LEARNING_CURVES.json](TRAINING_CURRICULUM_AND_LEARNING_CURVES.json) |
| **E.** Đánh giá cô lập Cấp 1, toàn chuỗi `Hybrid` Cấp 2, kế thừa `IP3-41` & pytest hồi quy | `PARTIAL` *(vượt toàn bộ baseline, chưa đạt 3 ngưỡng promotion cô lập)* | `p10_full` Holdout `41/69` vs `v10r 0/69` & `r1 0/69`; `P10-Hybrid 41/69` (`model1_only=30`) & P9 exposed `45/54` (`93.8%` dương); `IP3-41 = 41/41`; `pytest 119 passed` → [ISOLATED_AND_HYBRID_EVALUATION.json](ISOLATED_AND_HYBRID_EVALUATION.json) |
| **F.** Replay chỉ-đọc SS2 bất biến (`fc9a4bf66211437ebc23011ffb1b673ae6703a6b`) & bàn giao `C1–C5` | `VERIFIED` / `PASS` | `p9_gold 40/40`, `p10_gold 49/49`, `p10_m1_self_generated 30/30` SERVED parity (`1/1` matched kernel refusal `UNDERDETERMINED_POINT`), `7` ca `MISSING_GOAL` → [SS2_COMPATIBILITY_REPLAY.json](SS2_COMPATIBILITY_REPLAY.json), [SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md](SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md) |
| **G.** Kiểm chuẩn Docker offline Linux `4 vCPU / 4 GiB / --network none` (`V10` vs `r1` vs `r2`) | `VERIFIED` / `PASS` | `p10_full`: `p95 = 4.81s` (`19.16s` ở `r1`), `peak RSS = 1023.88 MiB` (`1865.38 MiB` ở `r1`), `17/20 served`, `15/15 mixed c=4`, `8/8 c=8 (0 timeout)`, `0 OOM` → [LINUX_4C4G_QUALIFICATION.json](LINUX_4C4G_QUALIFICATION.json) |
| **H.** Lựa chọn ứng viên tiền đăng ký & cổng phát hành | `PASS` (đúng quy trình giữ default) / `FAIL` (3 ngưỡng promotion cô lập) | `7/10` tiêu chí đạt, `3/10` tiêu chí ngưỡng accuracy holdout cô lập chưa đạt (`59.4% < 72%`, `57.7% < 70%`, `64.7% < 88%`) → [CANDIDATE_SELECTION_DECISION.json](CANDIDATE_SELECTION_DECISION.json) |
| Tích hợp `L6` (student bundle HTTP end-to-end) & **Independent H-1 Validation** | `NOT_MEASURED` | Ngoài phạm vi SS1 đơn lẻ (chờ phối hợp SS2 & chủ tích hợp) |

---

## 2. Bảng So Sánh Đối Chiếu P6-C, P8-S, P9-E (`r1`) và P10 (`r2` / `P10-Hybrid`)

*Ghi chú về tính tương thích khi so sánh: mỗi dòng chỉ đặt cạnh nhau các hệ đo trên cùng tập/phương pháp tương thích; những metric dùng tập đo khác thế hệ (`P6-C` / `P8-S` trên `IP-3`/`40`-ca P8 vs `P10` trên holdout khóa `69` ca) được ghi tách rõ, không trộn mẫu.*

| Trục so sánh (cùng tập & phương pháp đo) | **P6-C** (Comparator lịch sử) | **P8-S (`AxoV10-R`, `V10`)** | **P9-E (`r1`, `AxoCompactRefs`)** | **P10 (`r2`, `AxoP10R2Full`)** |
|---|---|---|---|---|
| **Trạng thái khuyến nghị** | Comparator đóng băng | **Giữ làm mặc định sản phẩm (`active_model.json` nguyên vẹn)** | Thử nghiệm cũ (`r1`) — bị thay thế | **Ứng viên phát triển thử nghiệm opt-in mới** |
| **Kế thừa legacy `IP3-41` (`compact_tuple_v10`, cô lập)** | — *(trước V10R)* | `41/41` (`p50=2130.18 ms`, đo lại Phase 10) | `41/41` (`p50=2359.84 ms`, Phase 9) | **`41/41`** (`p50=2576.12 ms`, `41/41 raw_sg & oracle`) |
| **Phase 8 case-level (`1077`) & holdout Phase 8 (`40` ca)** | `30/40` adjudicated strict (`P6-C`) | `1072/1077`; `34/40` adj strict (`22/40` grounded) | Không đo lại trên bộ 40 P8 (`P8-S` kế thừa) | `NOT_MEASURED` *(dùng tập 69 ca khóa mới & P9 exposed)* |
| **Same-20 Validation P9 (`compact_refs` / `r2`, cô lập Q4+GBNF)** | — | `1/20` (Phase 9 win iso) / `2/20` (Docker mới) | `2/20` (`schema=3`, `wrong=0`, Phase 9) | **`17/20 (85.0%)`** (`schema=20, gate=18, wrong=0`) |
| **Exposed P9 Holdout Polyhedra (`54` ca, cô lập Q4+GBNF)** | — | `0/54` (`schema=54, gate=0`) | `2/54` (`schema=6, gate=3, wrong=0`) | **`37/54` (`37/48 = 77.1%` dương, `wrong=0`)** |
| **Exposed P9 Holdout Polyhedra (`54` ca, Hybrid toàn chuỗi)** | — | `24/54` (`24/48` dương, `parser_only=24`, `wrong=0`) | `NOT_MEASURED` *(P9 chỉ đo cô lập)* | **`45/54` (`45/48 = 93.8%` dương, `m1=37, rec=8, wrong=0`)** |
| **Exposed P9 Curved Holdout (`8` ca, cô lập / Hybrid)** | — | `0/8` | `0/8` | `0/8` (`wrong=0`; vẫn vướng quote/gate cong P9) |
| **Locked Phase 10 Holdout (`69` ca, cô lập Q4+GBNF)** | — | `0/69` (`v10r`, `wrong_served=13`) | `0/69` (`p9_r1`, `infra/trunc=29`, `wrong=0`) | **`41/69 (59.4%)`** (`pos=30/52, neg=11/17, wrong=0, infra=0`) |
| **Locked Phase 10 Holdout (`69` ca, Hybrid toàn chuỗi)** | — | `36/69` (`m1=6, parser=21, ref=9, wrong=0`) | — *(trên `p10_same83` cô lập = `3/69`)* | **`41/69`** (`m1=30, clean_refusal=11, wrong=0`) |
| **Độ dài token hoàn thành (`P9 val 20`, GBNF/warm)** | — | `p50=82 / mean=68.4 tok` (`prompt p50=934`) | `p50=278 / mean=281.2 tok` (`prompt p50=435`) | **`p50=93 / mean=91.55 tok`** (`prompt p50=442`, giảm `3.07x` vs `r1`) |
| **Docker Linux 4c/4g (`P9 val 20`, 1 slot/4t, matched)** | *(P7/P8 ABBA 24 slm: p95 ~2.98–4.79s)* | `p95=11.10s`, `RSS=1130.62 MiB`, `2/20 served`, `restarts=2` | `p95=19.16s` (`20.47s` P9 ref), `RSS=1865.38 MiB` (`1789.5` P9), `2/20 served`, `infra=3` | **`p95=4.81s`, `RSS=1023.88 MiB`, `17/20 served`, `restarts=0`, `infra=0`, `0 OOM`** |
| **Tương thích SS2 bất biến (`fc9a4bf662`)** | Base trước expansion | `104` ca P8 (`66` dc_eq) | `p9_gold 40/40` (`2/2` learned val, `2/3` learned hold) | **`p9_gold 40/40`, `p10_gold 49/49`, `30/30` (100% M1 SERVED)** |

---

## 3. Trả Lời Trực Tiếp 15 Câu Hỏi Nghiệm Thu (§14)

### 1. Nguyên nhân chính khiến Phase 9 không học tốt là gì?
Nguyên nhân gốc nằm ở **sự cộng hưởng giữa thiết kế wire `compact_refs_v1` (`r1`) quá dài/dư thừa cú pháp và quy mô + chiến lược huấn luyện hạn chế của Phase 9**, chứ không phải do lỗi ống dẫn tokenization hay chat template:
- Wire `r1` bọc mọi phần tử bằng từ khóa tường minh lặp lại, khiến trung bình `completion_tokens` lên tới `285.93` (tối đa `383`) trên tập train và `324.28` (tối đa `419`, vượt trần `max_tokens=400` trên nhiều ca holdout dẫn đến `29` ca cắt ngắn/timeout trong `holdout_p9_r1.json`). Mô hình `0.6B` dễ gãy giữa chừng ở độ dài `> 250` token nếu chỉ train `2` epochs trên `75+8=83` mẫu đơn mục tiêu đa diện.
- Ngoài ra Phase 9 chỉ chọn checkpoint bằng teacher-forcing loss, chưa có negative/abstention examples, chưa có curriculum và thiếu dữ liệu cho hình chiếu/trung điểm lồng/đa mục tiêu/khối cong.

### 2. Có bằng chứng nào hỗ trợ và phản bác từng giả thuyết?
- **Chứng minh giả thuyết “tokenization/chat-template hoặc kích thước `0.6B` không đủ năng lực” bị BÁC BỎ:** [FAILURE_ATTRIBUTION_AND_TRAINING_DIAGNOSIS.json](FAILURE_ATTRIBUTION_AND_TRAINING_DIAGNOSIS.json) tái lập chính xác `20/20 raw_sha256` của Phase 9 và kiểm tra chat template/masking bình thường; `AxoV10-R` giữ `41/41` trên `IP3-41`. Quan trọng nhất, trong **Same-83 Causal Ablation** ([REPRESENTATION_ABLATION_RESULTS.json](REPRESENTATION_ABLATION_RESULTS.json)) giữ nguyên chính xác **83** ví dụ huấn luyện của Phase 9 và chỉ đổi `r1 → r2`, kết quả trên `P9 validation 20` tăng ngay **`4.0x` ở FP32 (`4/20 → 16/20`, `schema=20/20`)**, **`7.0x` ở Q4+GBNF (`2/20 → 14/20`, `wrong_served=0`)** và **`13.0x` ở Q4 no-GBNF (`1/20 → 13/20`)**.
- **Chứng minh giả thuyết “chỉ đổi wire `r2` chưa đủ cho tổng quát hóa ngoài phân phối” được ỦNG HỘ:** Cùng mô hình `Same-83 r2` dù đạt `14/20` trên `P9 validation` nhưng chỉ đạt `4/54` trên `P9 exposed holdout`, `0/8` trên `curved`, và **`3/69 (4.3%)`** trên holdout mới — vì `83` mẫu ban đầu chưa có đa mục tiêu tổ hợp, điểm chiếu, khối cong đa dạng hay mẫu âm từ chối.
- **Chứng minh giả thuyết “thiếu hụt dữ liệu đa năng lực & curriculum mới là nút thắt tổng quát” được ỦNG HỘ:** Mở rộng từ `83 → 130 (Half) → 259 (Full curriculum)` đẩy `val40` (FP32) từ `33/40` (`130` mẫu) lên `37/40` (`259` mẫu) và đẩy holdout khóa `69` ca từ `3/69 (4.3%)` (`Same-83`) lên **`41/69 (59.4%)`** (`p10_full`).
- **Bằng chứng định lượng ảnh hưởng của GBNF và Q4:** Trên `val40`, `p10_full` đạt FP32 `37/40` → Q4 no-GBNF `31/40` (`-6`) → Q4+`r2`-GBNF `33/40` (`-4`, trong đó `24/24` ca đa diện đúng hoàn toàn); GBNF đóng vai trò hàng rào cú pháp hữu ích ở Q4 nhưng không thay thế được học đúng trích dẫn nguồn (`11_wrong_source_quote`) hay arity (`7_invalid_schema_or_arity`).

### 3. Phương pháp biểu diễn nào phù hợp nhất sau thực nghiệm?
**`compact_clause_refs_v2` (`r2`)** là lựa chọn phù hợp nhất cho Model 1, thay thế hoàn toàn `r1` (`compact_refs_v1`) trong phát triển và tách bạch vai trò với `compact_tuple_v10` (chỉ giữ cho đường mặc định `AxoV10-R` nhằm không gây hồi quy). `r2` lưu dạng mảng vị trí gọn có khóa tên phần, tham chiếu `@id`, tách riêng `solids` / `points` / `derived_sections` / `premises` / `math_goals` / `simulation_goals` / `unresolved`, kèm cặp `[mã, trích_đoạn_nguyên_văn]` nên vẫn bảo toàn Source Gate và hạ xác định thành `typed-fact-next/2` trong `0.29–0.59 ms` với `0` vi phạm trên `41` test unit/lịch sử, giảm `2.48x–3.11x` số token sinh (`91.4 tok` ở val, `130.81 tok` ở P9 holdout).

### 4. Dữ liệu huấn luyện thay đổi như thế nào?
So với Phase 9 (`75 + 8 = 83` mẫu dương đa diện đơn mục tiêu, `0` mẫu âm, không có `cone/cylinder/sphere` hay điểm chiếu đa tầng), tập huấn luyện Phase 10 ([DATASET_AUDIT_AND_NONOVERLAP.json](DATASET_AUDIT_AND_NONOVERLAP.json)) gồm **`259` mẫu verified**:
- **`227` mẫu `r2` mới có phân tầng `6` giai đoạn curriculum (`stages 1:18, 2:105, 3:22, 4:13, 5:51, 7:18`)**, phủ **9 họ hình học dương** (`tetrahedron:32, square_pyramid:32, right_prism:35, oblique_prism:30, cube:26, cuboid:32, cone:6, cylinder:10, sphere:6`) và **3 họ mẫu âm có lý do từ chối chuẩn** (`undefined_plane:6, ambiguous_midpoint:6, unsupported_surface:6`).
- **`32` mẫu replay `V10`** giúp bảo toàn năng lực tương thích ngược `41/41` trên `compact_tuple_v10`.
- Kiểm toán chống trùng ghi nhận **`0` trùng lặp chính xác, `0` trùng skeleton, `0` trùng lịch sử** giữa `train (259)`, `val (40)` và `holdout khóa (69)`.

### 5. Model 1 thực sự học thêm được những năng lực gì?
Mô hình `AxoP10R2Full` thực sự nắm vững cấu trúc dựng hình tham chiếu chéo, đa mục tiêu nối tiếp, mục tiêu dựng không gian (`intersection_line`, `constrained_section`, `midpoint_construction`) và từ chối an toàn:
- Trên tập kiểm tra `40` ca (`val_labels.jsonl`, Q4+GBNF): **`24/24 (100%)` đa diện**, **`5/8` khối cong**, **`4/8` ca âm** (`wrong_served=0`).
- Trên P9 exposed holdout (`54` ca): giải trực tiếp cô lập **`37/54` (`37/48 = 77.1%` ca dương, tăng `18.5x` so với `r1` `2/54`)** và `45/54` (`93.8%` dương) trong `P10-Hybrid`.
- Trên holdout khóa `69` ca: tầng `model1_only` giải thành công **`30/52` ca dương** (`5x` so với chỉ `6/52` `model1_only` của `P8-S`!) và **`11/17` từ chối sạch** với `wrong_served=0`.

### 6. Có cải thiện khả năng hiểu đề tiếng Việt chưa từng gặp không?
**Có cải thiện rõ rệt nhưng chưa toàn diện (PASS đối chứng / FAIL ngưỡng promotion):**
- Đối chiếu công bằng trên cùng tập holdout khóa `69` ca (`S1_language` chứa cách diễn đạt tiếng Việt chưa thấy khi train): cô lập **`p10_full` đạt `41/69 (59.4%)`** trong đó **`S1_language = 9/18 (50.0%)`**, vượt xa **`v10r` (`0/69`, trong đó `S1 = 0/18` và gây `10` ca `wrong_served`)** và **`p9_r1` (`0/69`, `29` timeout/truncation)**.
- Tuy nhiên `9/18` ca `S1` còn lại vẫn vấp `4` lỗi quote không khớp (`11_wrong_source_quote`), `2` lỗi schema/arity, `2` lỗi Source Gate và `1` lỗi thiếu điểm (`16_kernel_refused`), khiến tỷ lệ dương tổng `57.7%` chưa chạm ngưỡng promotion `70%`.

### 7. Khả năng hiểu điểm vô danh, điểm lồng và nhiều mục tiêu cải thiện bao nhiêu?
Đây là bước nhảy vọt lớn nhất của Phase 10:
- Trên phân tầng **`S2_compositional` (`18` ca điểm chiếu, trung điểm kép `proj_midpoint_area` / `double_midpoint_area`, và đa mục tiêu `multi_area_volume` / `multi_constructions` / `multi_dist_volume`)** của holdout khóa:
  - **`p10_full` (cô lập) & `P10-Hybrid` đạt `15/18 (83.3%)`** (`model1_only = 15`, `wrong_served = 0`), chỉ rớt `3` ca do `7_invalid_schema_or_arity`.
  - So với **`P8-S` (`AxoV10-R` hybrid) chỉ đạt `1/18 (5.6%)`** và **`v10r` cô lập `0/18`**, **`p9_r1` cô lập `0/18`**, **`p10_same83` `1/18`** — năng lực hiểu điểm lồng/đa mục tiêu của Model 1 tăng **`15x`**.
- Trên `P9 exposed holdout 54` (vốn toàn là cặp dựng hình + diện tích/thể tích đa mục tiêu), `model1_only` tăng từ `0/48` (`v10r`) và `2/48` (`r1`) lên **`37/48` cô lập (`45/48` hybrid)**.

### 8. Khả năng hiểu các dạng khối cong và biểu thức ký hiệu hiện đến đâu?
Mức **`PARTIAL`**:
- **Khối cong (`cone`, `cylinder`, `sphere`):** Trên `val40` (`Q4+GBNF`), `p10_full` giải thành công **`5/8` ca cong cơ bản** (`P10V-cone-volume-1`, `P10V-cone-volume-7`, `P10V-sphere-volume-5`, `P10V-sphere-area-6`, `P10V-cylinder-volume+area-3`), thất bại `3/8` ở `cone-lateral_area` (`UNGROUNDED_VALUE`), `cylinder-area` (`UNGROUNDED_VALUE`), `cylinder-volume-4` (`TypedFactNextValidationError`). Trên holdout khóa `S1/S3` cong kết hợp thiết diện/nhiều mục tiêu (`cone-lateral_area+sec`, `cylinder-area+sec`...) và trên `P9 curved 8` (`RUN9-*-axial-and-volume`), cả `p10_full` lẫn `P10-Hybrid` chỉ giải được một số ca `S3` không cong còn nhóm cong tổ hợp `S3` và `p9_curved_8` đa phần vấp `SOURCE_GATE` / `WireV2Error` (`0/8` trên `p9_curved_8`).
- **Biểu thức ký hiệu:** Hỗ trợ ổn định biểu thức chứa `a`, căn thức `√`, phân số và góc (`ang_lp`, diện tích/khoảng cách biểu thức symbolic) trên toàn bộ `24/24` đa diện `val40` và `15/18` `S2_compositional` nhờ bộ ký tự GBNF mới của `r2`.

### 9. Những dạng bài nào hệ thống vẫn chưa hỗ trợ?
- Thiết diện trục khối cong phối hợp thể tích theo văn phong P9 (`p9_curved_8 = 0/8` ở cả `P8-S` và `P10-Hybrid`) và bài khối cong đa mục tiêu có thiết diện (`S3`).
- `C1–C5` mở rộng ngoài hợp đồng `/2` hiện hành: đa vật chủ cùng loại chưa có ký hiệu nguồn, mặt cầu ngoại tiếp có cấu hình hình cụt/tiếp xúc tổng quát (`C2`, `C4`), và cầu nối DC cho bài chỉ dựng trung điểm (`MISSING_GOAL` trên `7` ca).
- Trong holdout cô lập: mô hình đôi lúc sinh `WireV2Error` hoặc `UNGROUNDED_VALUE` khi gặp câu `S4 missing_dimension` hoặc `S4 ambiguous_midpoint` (`11/17 = 64.7%` thay vì `>= 88%`), tuy nhiên lớp Source Gate chặn `100%` không để xảy ra `wrong_served` (`0/17`).
- Ngoài ra, kiểm định độc lập **H-1** và luồng người dùng **L6** (`student-construction-bundle/1`) chưa được đo trong phase này (`NOT_MEASURED`).

### 10. Năng lực cũ có bị suy giảm không?
**Không suy giảm (`VERIFIED`):**
- Trên **`IP3-41` (`compact_tuple_v10`)**, `AxoP10R2Full` đạt **`41/41 served`, `41/41 exact oracle`, `41/41 raw Source Gate`** (`latency p50 = 2576.12 ms`), ngang bằng `100%` với `AxoV10-R` (`41/41`, `p50 = 2130.18 ms`) và vượt ngưỡng `>= 39/41`.
- Bộ kiểm thử hồi quy **`6` file pytest trọng tâm** (`local_clause_refs_wire`, `local_semantic_wire`, `slm_compact_extraction`, `local_slm_understanding`, `adaptive_input_router`, `hybrid_offline`) đạt **`119 passed, 0 failed in 58.24s`**.
- Toàn bộ cấu hình mặc định `AxoV10-R` + `P8-S` và `active_model.json` không thay đổi.

### 11. Hiệu năng trên Linux thay đổi như thế nào?
Trên môi trường Docker offline Linux giới hạn nghiêm ngặt `--cpus=4 --memory=4g --memory-swap=4g --network none` (image `sha256:614de08f...`, `1 slot`, `4 threads`, `ctx=1536`, cùng 20 ca P9 validation):
- **Độ trễ End-to-End p95 giảm `3.98x` (vượt ngưỡng `< 20.47s`):** `p10_full` **`4813.46 ms (4.81s)`** (`p50 = 3174.06 ms`) so với `p9_r1` **`19163.52 ms (19.16s)`** (`p50 = 10201.74 ms`) và `v10r` **`11097.56 ms (11.10s)`** (`p50 = 6776.35 ms`).
- **Bộ nhớ đỉnh Cgroup giảm `841.5 MiB` (vượt ngưỡng `< 1789 MiB`):** `p10_full` đạt **`1023.88 MiB`** (còn thấp hơn `v10r` `1130.62 MiB`), so với `p9_r1` **`1865.38 MiB`**; **`0` OOM kill**, **`worker_process_leaked = False`**.
- **Thông lượng & CPU:** `p10_full` đạt **`16.78 grounded req/min`** (gấp `33.6x` `r1` `0.50 req/min` và `19.7x` `v10r` `0.85 req/min`), decode **`42.33 tok/s`**, **`12.748s` CPU/req** (giảm `3.71x` vs `47.262s` của `r1`), **`0` restarts, `0` infra failures**, chịu tải đồng thời `mixed c=4` `15/15 (p95 = 10.13s)` và `busy c=8` `8/8 (0 timeouts)`.

### 12. SS2 nhận được những dữ kiện và mục tiêu mới nào?
Replay trên bản chụp bất biến SS2 (`fc9a4bf662`) xác nhận ([SS2_COMPATIBILITY_REPLAY.json](SS2_COMPATIBILITY_REPLAY.json), [SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md](SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md)):
- SS1 hạ xác định từ `r2` sang đầy đủ `typed-fact-next/2`, bao gồm các **điểm chiếu vuông góc, trung điểm lồng (`midpoint_of`), trọng tâm, mặt cắt ràng buộc (`derived_sections.constrained` — C17), giao tuyến có `target_solid_id`, mục tiêu chỉ dựng (`midpoint_construction`), mục tiêu góc/khoảng cách/diện tích/thể tích đa mục tiêu và khối cong (`cone`/`cylinder`/`sphere`)**.
- **Kết quả replay:** `40/40 p9_gold` và `49/49 p10_gold` đều `SERVED` với **`100%` khớp đáp số, Scene3D objects và tính liên tục**; toàn bộ **`30/30` ca `SERVED` tự sinh bởi `AxoP10R2Full` và `P10-Hybrid` đều đạt `100%` parity trên kernel, DC `EQUIVALENT`, `Scene3D` và `continuity` (`0` `MISSING_GOAL`)**, cộng thêm `1/1` ca `UNDERDETERMINED_POINT` khớp trạng thái từ chối hai đầu.

### 13. Các blocker còn lại thuộc SS1, SS2 hay integrated release?
- **Thuộc SS1 (cô lập Model 1):** Nâng tỷ lệ holdout cô lập từ `59.4%` lên `>= 72%` (`S1` quote/paraphrase đa dạng hơn, `S3` khối cong tổ hợp + đa mục tiêu mới, `S4` tăng từ chối tường minh `AMBIGUOUS_FACT`/`MISSING_DIMENSION` thay vì `WireV2Error` từ `64.7%` lên `>= 88%`), và trong tầng `Hybrid` cần đồng bộ tiền chuẩn hóa văn bản + phục hồi từ chối deterministic parser (giúp giữ toàn bộ phần `parser_only` ở các ca cong mà `P8-S` từng xử lý được).
- **Thuộc SS2 / Shared Contract:** Hiện còn **`7` ca `MISSING_GOAL` trong DC** (`6` ca `P8L-*-midpoint_construction-1` từ Phase 9 + `1` ca mới `P10H-S1-cuboid-midpoint_construction-9`) do mục tiêu dựng hình thuần túy `highlight_geometry` chưa ánh xạ thành DC goal; ngoài ra cần thống nhất quy ước Source Gate cho thiết diện cong (`cone`/`cylinder`) với từ nối/đoạn trích nguồn (`C3`) và mở rộng `C1, C2, C4`.
- **Thuộc Integrated Release (ngoài SS1/SS2 đơn lẻ):** Tích hợp `r2` + runtime cache policy, đo `L6` (`student-construction-bundle/1`), mở `Full T3`, và đo **Independent H-1 validation** (`NOT_MEASURED`).

### 14. Model mặc định nên tiếp tục là AxoV10-R hay một ứng viên mới?
**Tiếp tục giữ `AxoV10-R` + `P8-S` làm mặc định sản phẩm hiện hành (`active_model.json` giữ nguyên SHA-256 `acbec944...`),** KHÔNG tự ý promote `AxoP10R2Full` vì candidate chưa đạt `3` ngưỡng promotion holdout cô lập tiền đăng ký (`59.4% < 72%`, `57.7% < 70%`, `64.7% < 88%`) và chưa qua `L6` / `Full T3` / `H-1`. Đồng thời **đề xuất Owner phê duyệt thay thế ứng viên phát triển thử nghiệm `r1` (`P9-E`) bằng `r2` + `AxoP10R2Full-Q4_K_M.gguf`** vì đã chứng minh vượt trội toàn diện trên mọi trục năng lực, tài nguyên Linux và an toàn `wrong_served=0`.

### 15. Hướng nghiên cứu tiếp theo dựa trên kết quả thực tế là gì?
1. **Giữ cố định wire `r2` & curriculum free-running selection**, bổ sung dữ liệu có đối chứng nhắm trực tiếp 3 nhóm lỗi còn lại của `p10_full`: (a) `7_invalid_schema_or_arity` (`17/69` ca lỗi — đặc biệt tổ hợp chưa thấy ở `S3` và nhánh từ chối có cấu trúc ở `S4`), (b) `11_wrong_source_quote` (`6/69` ca — huấn luyện chọn chuỗi trích dẫn sát đề hơn cho paraphrase `S1`), và (c) cặp đôi curved axial/section đã chuẩn hóa trích đoạn nguồn sau khi chốt chung với Source Gate.
2. **Thử nghiệm nhẹ DPO / rejection-sampled preference tuning hoặc 1 epoch SFT tinh chỉnh hậu lượng tử hóa (QAT/calibration nhẹ trên `r2`)** để thu hẹp khoảng cách `-4` đến `-6` ca từ FP32 → Q4 (`37/40 → 33/40`) chủ yếu ở phân biệt ranh giới `S4`.
3. **Đồng bộ hóa đường `P10-Hybrid` với tầng tiền chuẩn hóa của `route_text_input`**, để giữ lại được các ca parser giải trực tiếp trên khối cong/từ chối sạch mà vẫn phát huy gấp `5x` sức mạnh `model1_only` của `p10_full`.
4. **Phối hợp SS2 & Chủ tích hợp:** Bổ sung mapping DC cho `highlight_geometry` (`7` ca `MISSING_GOAL`), đồng bộ Source Gate `C3` cong, sau đó chạy `L6`, `Full T3` và `H-1` ở pha tích hợp được phê duyệt riêng.
