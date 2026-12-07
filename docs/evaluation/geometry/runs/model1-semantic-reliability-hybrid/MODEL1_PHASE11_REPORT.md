# Báo Cáo Nghiên Cứu & Phát Triển Model 1 Phase 11 — Semantic Reliability & Hybrid Qualification

- **Nhánh SS1:** `feat/model1-development-optimization` (`start_commit = 1d2fed64134657784fe10b980df32b023d7f654a`)
- **Snapshot SS2 đối chứng (chỉ đọc):** `fc9a4bf66211437ebc23011ffb1b673ae6703a6b` (tar SHA-256: `5ffac1e8b756a0c1260fadbc16525ac00f9763909329f68675fd9b3b2e287ea2`)
- **Mặc định sản phẩm được bảo toàn (`active_model.json` nguyên vẹn `acbec944…`):** `AxoV10-R + P8-S` (`compact_tuple_v10`)
- **Ứng viên thử nghiệm Phase 11 được chọn (`OPTION_A`):** `P11-M1-r2-mixed-Q5_K_M` (`AxoP11R2Mixed-Q5_K_M.gguf`, SHA-256 `c8fdc5b7c70d67228af939cfd9545ff439efcd7dc058b798d256e10b73bd4583`, `444,414,816` B) + `compact_clause_refs_v2` (`r2`, GBNF siết chặt) + định tuyến `P11-Hybrid` đã sửa
- **Trạng thái quản trị:** `OWNER_REVIEW` (`governance_action = STOP_AT_OWNER_REVIEW`; chưa merge `main`, chưa push remote, chưa đổi `active_model.json`, chưa tạo Candidate `167`, `L6 = NOT_MEASURED`, `Full T3 = NOT_MEASURED`, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`)

---

## 1. Bảng Phân Loại Trạng Thái Kiểm Chứng Theo Workstream & Hạng Mục

| Workstream / Hạng mục | Phân loại | Bằng chứng định lượng & artifact |
|---|---|---|
| **A1–A2.** Kiểm toán SHA-256 Phase 10 & đối chứng Same-83 `r1` matched | `VERIFIED` / `PASS` | `100%` `lf_sha256` khớp trên artifact Phase 10; sửa lỗi ghi chép prose tar SHA SS2 (`5ffac1e8…`); `same83_r1_matched` đạt **`13/20`** ở `best_epoch=4` (vs `r2 same83 = 16/20` FP32) → [PHASE10_EVIDENCE_AUDIT.json](PHASE10_EVIDENCE_AUDIT.json), [TRAINING_CURRICULUM_AND_LEARNING_CURVES.json](TRAINING_CURRICULUM_AND_LEARNING_CURVES.json) |
| **B.** Sửa 3 lỗi Hybrid/Extractor/Runtime & kiểm chứng ghép cặp 69 ca | `VERIFIED` / `PASS` | Sửa `adaptive_input_router.py` (RC-1), `local_slm_extractor.py` (RC-2), `local_slm_runtime.py` (RC-3); trên 69 ca nâng `p11_hybrid_prod_r2_fixed` lên **`51/69` (`100%` Oracle Union)** vs `p8s = 40/69`, giảm `p95` `45.12s → 11.48s` (`0` timeout) → [HYBRID_ROUTING_DIAGNOSIS_AND_EVALUATION.json](HYBRID_ROUTING_DIAGNOSIS_AND_EVALUATION.json) |
| **C.** Quy kết lỗi ngữ nghĩa (`28/69`) & siết chặt GBNF `r2` | `VERIFIED` / `PASS` | `336/336` mẫu gold `r2` vượt qua `build_grammar()`, `9/9` mẫu sai cấu trúc bị chặn; trên `p10_isolated` giảm `7_invalid_schema_or_arity` từ `17 → 9` (`41/69 → 43/69`, `0` regression) → [SEMANTIC_FAILURE_ATTRIBUTION.json](SEMANTIC_FAILURE_ATTRIBUTION.json) |
| **D–E.** Thăm dò Kernel/Bridge, mở rộng dữ liệu & khóa Holdout Phase 11 (`100` ca) | `VERIFIED` / `PASS` | `train_r2=341`, `train_mixed=373` (`+114` mới D1–D4 + `32` V10 replay), `val_p11=60`, `holdout_p11=100` (`75` dương + `25` âm); `0` trùng chuẩn hóa/skeleton/chùm semantic mới/lịch sử (`protected_overlap = NOT_MEASURED`) → [DATASET_AUDIT_AND_NONOVERLAP.json](DATASET_AUDIT_AND_NONOVERLAP.json), [inputs/phase11-internal-holdout.lock.json](inputs/phase11-internal-holdout.lock.json) |
| **F.** SFT có kiểm soát (dừng sớm ở Run 1/2) & chẩn đoán lượng tử hóa `FP32 vs Q4 vs Q5` | `VERIFIED` / `PASS` | Ep 4 (`best_epoch=4`): FP32 `val_p11 = 57/60` (`46/49 + 11/11, wrong=0`); `Q4_K_M + GBNF = 52/60`; **`Q5_K_M + GBNF = 58/60`** (`47/49 + 11/11, schema=60/60, atom_micro_f1=0.9962, p50=3479.52ms, RSS=683.47 MiB, wrong=0`), thắng `P10-Q4` (`44/60`) `+14/60` → [TRAINING_CURRICULUM_AND_LEARNING_CURVES.json](TRAINING_CURRICULUM_AND_LEARNING_CURVES.json), [QUANTIZATION_DIAGNOSIS.json](QUANTIZATION_DIAGNOSIS.json) |
| **G.** Đánh giá Holdout khóa `100` ca, Chẩn đoán `69` ca, Legacy & Pytest 5 suite | `VERIFIED` / `PASS` | **`p11_hybrid_prod = 94/100`** (`72/75` pos, `22/25` neg, `wrong=0`, `100%` Oracle Union); **`p11_selected_isolated = 92/100`** (`wrong=0`); `66/69` trên P10 diagnostic; `IP3-41 = 41/41`; `Prospective-75_text = 24+4` (`0` invalid); **`71/71 pytest`** pass → [ISOLATED_AND_HYBRID_EVALUATION.json](ISOLATED_AND_HYBRID_EVALUATION.json), [LEGACY_REGRESSION_EVALUATION.json](LEGACY_REGRESSION_EVALUATION.json) |
| **H.** Replay SS2 bất biến (`fc9a4bf662`) & bàn giao hợp đồng `C1–C5` | `VERIFIED` / `PASS` | `p11_gold_positive 75/75`, `p11_gold_negative 25/25` refused, `p11_m1_self_generated 70/70` (`100%` parity, `0` `MISSING_GOAL` mới); `10/10` fixture chỉ-dựng `ATTACHED`; `p9_gold 40/40` & `p10_gold 49/49` giữ nguyên parity (`7` `midpoint_construction` cũ) → [SS2_COMPATIBILITY_REPLAY.json](SS2_COMPATIBILITY_REPLAY.json), [SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md](SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md) |
| **I.** Kiểm chuẩn Docker Linux `4 vCPU / 4 GiB / --network none` (`4` arm) | `VERIFIED` / `PASS` | `p11_hybrid`: `matched_20 = 20/20`, `hybrid_mix = 12/12` (`p50=1572.01ms`), `c4 = 18/18`, `c8 = 8/8 (0 timeouts)`, `peak RSS = 897.89 MiB`, **`0 OOM`**, **`worker_process_leaked=false`**, `keys_disjoint=true` → [LINUX_4C4G_QUALIFICATION.json](LINUX_4C4G_QUALIFICATION.json) |
| **J.** Đánh giá cổng chọn lọc ứng viên & sẵn sàng tích hợp | `PASS` *(SS1 gates -> `OPTION_A`, `OWNER_REVIEW`)* | Đạt toàn bộ ngưỡng `primary_hybrid`, `isolated_model`, `regression_and_safety` → [CANDIDATE_SELECTION_DECISION.json](CANDIDATE_SELECTION_DECISION.json), [INTEGRATED_READINESS_AND_BLOCKERS.json](INTEGRATED_READINESS_AND_BLOCKERS.json) |
| **`L6`, `Full T3`, `Independent H-1 Validation`, `lock_cache_identity V166`** | `NOT_MEASURED` / `BLOCKED` | Ngoài phạm vi SS1 đơn lẻ (`L6`, `Full T3`, `H-1 = NOT_MEASURED`); `cache_identity.lock.json` chủ ý giữ ở Candidate 166 (`HISTORICAL_MISMATCH_ON_V166`) cho đến pha tích hợp |

---

## 2. Bảng So Sánh 5 Thế Hệ (`P6-C`, `P8-S / AxoV10-R`, `P9-E / r1`, `P10-M1-r2-full`, `Phase 11`)

*Nguyên tắc so sánh trung thực: chỉ đặt cạnh nhau trên đúng tập dữ liệu và phương pháp tương thích; các ô khác bộ test, không tương thích wire hoặc chưa đo được ghi rõ `NOT_COMPATIBLE`, `NOT_SCORABLE_IN_R2_ISOLATED_SCORER` hoặc `NOT_MEASURED`.*

| Trục đo tương thích | **P6-C** (Comparator cũ) | **P8-S / AxoV10-R** (`V10` mặc định) | **P9-E (`r1`, cũ)** | **P10 (`r2`, `AxoP10R2Full-Q4`)** | **Phase 11 (`P11-Q5_K_M` + Hybrid Đã Sửa)** |
|---|---|---|---|---|---|
| **Vai trò hiện hành** | Comparator lịch sử | **Mặc định sản phẩm (giữ nguyên)** | Bị thay thế (`r1`) | Baseline thử nghiệm đầu Phase 11 | **Ứng viên khuyến nghị (`OPTION_A`, `OWNER_REVIEW`)** |
| **Held-out Phase 11 `100` ca (`Hybrid toàn chuỗi`, `75+ / 25-`)** | `NOT_MEASURED` | `63/100` (`41/75 + 22/25`, `wrong=0`, `p50=3254.78ms`) | `NOT_COMPATIBLE` *(bỏ qua ở P11)* | `70/100` (`54/75 + 16/25`, `wrong=0`, `p50=3084.21ms`) | **`94/100` (`72/75 + 22/25`, `wrong=0`, `100%` Oracle Union, `p50=1811.94ms`)** |
| **Held-out Phase 11 `100` ca (`Model 1 cô lập`, `Q/GBNF`)** | `NOT_MEASURED` | `NOT_SCORABLE_IN_R2_ISOLATED_SCORER` *(chỉ scorer `r1/r2`)* | `NOT_COMPATIBLE` | `46/100` (`36/75 + 10/25`, `schema=72/100`, `wrong=0`) | **`92/100` (`70/75 + 22/25`, `schema=96/100`, `F1=0.9894`, `wrong=0`)** |
| **Held-out Phase 11 `26` ca khối cong/ngoại tiếp** | `NOT_MEASURED` | `7/26` (Hybrid) | `NOT_MEASURED` | `9/26` (Hybrid) / `3/26` (cô lập) | **`24/26` (cả `P11-Hybrid` & `P11 Cô lập`)** |
| **Tập chẩn đoán P10 `69` ca (`Hybrid`, `52+ / 17-`)** | `NOT_MEASURED` | `40/69` (`27/52 + 13/17`, đo lại sau sửa RC-3) | `NOT_MEASURED` | `51/69` (`40/52 + 11/17`, định tuyến P11 đã sửa) | **`66/69` (`49/52 + 17/17`, `100%` từ chối sạch, `wrong=0`)** |
| **Tập chẩn đoán P10 `69` ca (`Cô lập`)** | `NOT_MEASURED` | `NOT_SCORABLE_IN_R2_ISOLATED_SCORER` *(0/69 wrong=13 ở scorer P10)* | `0/69` (`29` infra/trunc ở P10) | `43/69` (`32/52 + 11/17`, GBNF siết chặt) | **`66/69` (`49/52 + 17/17`, `schema=69/69`, `F1=0.9946`)** |
| **Phase 11 Validation `60` ca (`Cô lập`)** | `NOT_MEASURED` | `NOT_MEASURED` | `NOT_MEASURED` | `44/60` (`38/49 + 6/11`, `Q4+GBNF`) | **`58/60` (`Q5+GBNF`, `F1=0.9962`, `60/60` schema)** / `57/60` (`FP32`) |
| **Kế thừa `IP3-41` (`compact_tuple_v10`)** | *Trước V10R* | `41/41` (`p50=2130.18ms`, P10) | `41/41` (`p50=2359.84ms`, P9) | `41/41` (`p50=2576.12ms`, P10) | **`41/41` hậu chỉnh sửa** (bảo toàn trên `AxoV10-R` + `32` V10 replay) |
| **Docker Linux `4 vCPU / 4 GiB` (`matched_20` P10 `val_labels[:20]` + `c8`)** | `NOT_MEASURED` | `9/20` (`c8=3/8`, `p95=13.01s`, `RSS=1182.45 MiB`, `0 OOM`) | *(P9 `val20`: `2/20`, `RSS=1865.38 MiB`)* | `20/20` (`c8=6/8`, `p95=8.26s`, `RSS=1058.31 MiB`, `0 OOM`) | **`20/20`** (`hybrid_mix=12/12` `p50=1572.01ms`, **`c8=8/8` `0` timeout**, **`RSS=897.89 MiB`**, `0 OOM`) |
| **Tương thích SS2 bất biến (`fc9a4bf662`)** | Base cũ | `104` ca P8 (`66` dc_eq, P9) | `p9_gold 40/40` (P9) | `p9 40/40, p10 49/49, m1 30/30` | **`p11_pos 75/75, p11_neg 25/25, m1 70/70, 0 MISSING_GOAL mới`** |

---

## 3. Trả Lời Đầy Đủ 20 Câu Hỏi Nghiệm Thu (§16)

### 1. Vì sao P10-Hybrid không có parser-only successes trên holdout 69 ca?
Do [HYBRID_ROUTING_DIAGNOSIS_AND_EVALUATION.json](HYBRID_ROUTING_DIAGNOSIS_AND_EVALUATION.json) xác nhận lại `phase10_old_harness_bypassed_parser`: kịch bản đo `P10-Hybrid` ở Phase 10 (`evaluate_phase10_hybrid.py`) không chạy luồng `route_text_input_local_slm` qua `Local Parser` trước khi gọi SLM mà đẩy thẳng qua đường SLM `r2`, dẫn tới `attribution_counts = {"failed": 28, "model1_only": 30, "clean_refusal": 11}` (`0` `parser_only`), dù thực tế bản thân `local_parser_only` giải đúng ngay **`26/69`** ca (**`21/52` dương + `5/17` từ chối**, `p50 = 17.18 ms`).

### 2. Đây là regression runtime hay vấn đề của evaluation harness?
**Là sự kết hợp của cả hai**, trong đó phần mất trắng `parser_only` là **lỗi của harness Phase 10 bỏ qua `Local Parser`**, nhưng đồng thời quá trình kiểm toán Phase 11 phát hiện **3 lỗi runtime thật** trong tầng phối hợp `r2` (`RC-1`, `RC-2`, `RC-3`):
- **RC-1 (`adaptive_input_router.py` L2123–2158):** Khi `det_v3` (`v4`) không tự giải được bằng parser và leo thang sang SLM, router lại truyền văn bản đã bị `v4` chuẩn hóa/viết lại cho mô hình `r2` thay vì văn bản sạch nguyên gốc (`cleaned_input`), làm tỷ lệ đúng của `S2_compositional` tụt từ `15/18` xuống `10/18` (`44/69` xuống so với `51/69` `Oracle Union`).
- **RC-2 (`local_slm_extractor.py` L5647–5648):** Bậc thang `P3_ADAPTIVE_N_PREDICT_LADDER` kích hoạt 4 lần thử lại khi GBNF siết chặt gặp cắt cụt, thổi phồng `total_slm_calls` từ `43 → 55` và đẩy `p95` trên `69` ca lên `45117.63 ms` (`4` `LOCAL_SLM_TIMEOUT`).
- **RC-3 (`local_slm_runtime.py` L630–639):** Thiết lập `LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC` cho `r2` chiếm quyền phân giải `v10r` khiến `43/43` cuộc gọi của `P8-S` lỗi `MODEL_CHECKSUM_MISMATCH`.

### 3. Hybrid mới bảo toàn được bao nhiêu ca Local Parser đã xử lý đúng?
**Bảo toàn `100%` (`0` ca rơi mất):**
- Trên `exposed_p10_69`: `Local Parser` giải đúng `26/69` (`21` dương + `5` từ chối); `p11_hybrid_prod_r2_fixed` (`P10-M1-r2-full` sau sửa router) và `p11_hybrid_prod` (`AxoP11R2Mixed-Q5_K_M`) **giữ nguyên cả `21` `parser_only` dương và `5` `clean_refusal_parser`** (`parser_won_but_hybrid_raw_lost = []`).
- Trên `locked_p11_100`: `Local Parser` giải đúng `44/100` (`31` dương + `13` từ chối); `p11_hybrid_prod` **bảo toàn trọn vẹn `31` `parser_only` + `13` `clean_refusal_parser` = `44/44`**, trong khi chỉ phải gọi SLM **`56/100`** lần (`44` ca được parser xử lý tức thì ở mức `~10–22 ms`).

### 4. Model 1 và Local Parser bổ sung năng lực cho nhau như thế nào?
Hai thành phần bù trừ rõ rệt theo cấu trúc ngôn ngữ và chi phí:
- Trên **`locked_p11_100`**, `Local Parser` mạnh ở câu chuẩn/ngắn (`44/100` ở `p50 = 21.55 ms`, `0` SLM calls) và có `2` ca `parser_only` trong `oracle_union_p11` (`both_correct=42, parser_only=2, slm_only=50`), còn `Model 1 P11` giải thêm **`50` ca `slm_only`** (nơi `Local Parser` thất bại vì đảo mệnh đề, điểm dẫn xuất `@p/@m`, thiết diện ràng buộc hoặc khối cong/ngoại tiếp mới) giúp **`p11_hybrid_prod` đạt đúng `94/100` — bằng `100%` trần `Oracle Union (94/100)`**.
- Trên **`exposed_p10_69`** với mô hình P10 cũ (`43/69`), `Hybrid` ghép `8` ca `parser_only` + `25` ca `slm_only` + `18` ca cả hai đều đúng = **`51/69` (`100%` Oracle Union)**; sang `P11-Q5_K_M`, `Model 1` mạnh tới `66/69` và `Hybrid` vẫn giữ `44` ca fast-path/parser + `22` ca SLM = **`66/69`** với tốc độ `p50` giảm từ `3707.64 ms` (`P10`) xuống **`2572.78 ms`**.

### 5. Những nguyên nhân schema/arity đã được xác minh là gì?
Từ [SEMANTIC_FAILURE_ATTRIBUTION.json](SEMANTIC_FAILURE_ATTRIBUTION.json) trên `28` ca lỗi của `p10_full` ở `exposed_p10_69`:
- **`17/28` lỗi rơi vào nhóm `7_invalid_schema_or_arity` (`LAYER = WIRE_GBNF`):**
  - **`14` ca `1_grammar_allows_invalid_structure`:** Ngữ pháp GBNF `r2` ban đầu quá lỏng (cho phép `seg-arr` nhận `!= 2` điểm như `["E'", "G"]` vs mặt phẳng cần `3–4` điểm, tham chiếu thiếu nhãn đỉnh/khối hợp lệ, hoặc khóa sai arity).
  - **`3` ca `2_model_semantic_or_id_violation`:** Mô hình tự bịa/sai ID tham chiếu như `'d1'` chưa khai báo (`UNKNOWN_DERIVED_REFERENCE`).
- **Tác dụng của siết GBNF `r2` trong `local_clause_refs_wire.py`:** `336/336` nhãn gold `r2` đều qua ngữ pháp mới, `9/9` mẫu sai cấu trúc bị chặn; trên `exposed_p10_69`, `p10_isolated` giảm `7_invalid_schema_or_arity` từ **`17 → 9`**, tăng tỷ lệ hợp lệ schema `52 → 56` và nâng kết quả `41/69 → 43/69` (`0` regression); riêng `4` ca `WireV2Error` do siết cấu trúc chuyển thành `LOCAL_SLM_RESPONSE_INVALID` và được `P11` train thêm để giải quyết dứt điểm (`schema_valid = 69/69` trên `69` ca, `96/100` trên `100` ca).

### 6. Những lỗi source grounding nào được xử lý?
- **`curved_height_before_radius_swap` (`5` ca trên `exposed_p10_69`):** Lỗi `UNGROUNDED_VALUE` / `SOURCE_PREMISE_UNREAD` khi đề khối cong viết chiều cao trước bán kính (như `"chiều cao h = ..., bán kính đáy r = ..."` hoặc câu hỏi kết hợp `lateral_area+sec`), làm mô hình gắn sai trích dẫn câu nguồn. Dữ liệu `train_d1_curved_h` & `train_d1_axial` đã khắc phục: trên `10` ca cong của `exposed_p10_69`, `p11_selected_isolated` & `p11_hybrid_prod` tăng từ **`2/10` (`p10_full_isolated`) lên `10/10` (`100%`)**.
- **`clause_grounding_or_order` & quote không khớp trên paraphrase (`S1`):** Dữ liệu `train_d1_shuffled` (`30` mẫu đảo thứ tự mệnh đề) đưa `S1_language` cô lập trên `locked_p11_100` từ `19/25` (`p10_full`) lên `22/25` và Hybrid lên **`24/25`** (trên `100` ca chỉ còn duy nhất `1` ca quote ở S1: `P11H-S1-tetrahedron-ang_lp-7` bị Source Gate từ chối an toàn `ROLE_NOT_IN_QUOTE`).

### 7. Khả năng hiểu tiếng Việt tự nhiên cải thiện bao nhiêu?
Tăng mạnh và đồng đều trên cả cô lập lẫn Hybrid ([ISOLATED_AND_HYBRID_EVALUATION.json](ISOLATED_AND_HYBRID_EVALUATION.json)):
- **Trên phân tầng `S1_language` (`25` ca diễn đạt tiếng Việt biến thể, đảo thứ tự mệnh đề) của `locked_p11_100`:**
  - `local_parser_only`: **`13/25` (`52.0%`)**
  - `p10_full_isolated`: **`19/25` (`76.0%`)**
  - `p8s_hybrid_prod`: **`20/25` (`80.0%`)**
  - **`p11_selected_isolated`**: **`22/25` (`88.0%`)**
  - **`p11_hybrid_prod`**: **`24/25` (`96.0%`)** (chỉ lỡ `P11H-S1-tetrahedron-ang_lp-7` do `ROLE_NOT_IN_QUOTE`, `0` wrong-served).
- **Trên `exposed_p10_69`:** từ `26/69` (`parser`), `40/69` (`P8-S`), `43/69` (`p10_full_isolated`), `51/69` (`p10_hybrid_prod`) lên **`66/69` (`95.7%`, `49/52` dương)** ở cả `p11_selected_isolated` và `p11_hybrid_prod`.

### 8. Khả năng hiểu quan hệ tổ hợp có được bảo toàn không?
**Không chỉ bảo toàn mà còn đạt mức trần tuyệt đối (`100%`) trên bộ kiểm định khóa mới:**
- Trên phân tầng **`S2_compositional` (`25` ca điểm chiếu, trung điểm kép, thiết diện ràng buộc, đa mục tiêu) của `locked_p11_100`:**
  - `local_parser_only`: `12/25` (`48.0%`)
  - `p10_full_isolated`: `14/25` (`56.0%`)
  - `p8s_hybrid_prod`: `15/25` (`60.0%`)
  - `p10_hybrid_prod`: `21/25` (`84.0%`)
  - **`p11_selected_isolated`**: **`25/25` (`100.0%`)**
  - **`p11_hybrid_prod`**: **`25/25` (`100.0%`)** (`wrong_served = 0`).

### 9. Khả năng xử lý các tổ hợp vật chủ và mục tiêu mới cải thiện đến đâu?
Đây là bước tiến quyết định của Phase 11 trên phân tầng **`S3_unseen_host_goal` (`25` ca `axial_section` cong, ngoại tiếp `circum_*` và tổ hợp vật chủ–mục tiêu mới) của `locked_p11_100`:**
- `p10_full_isolated`: **`3/25` (`12.0%`)**
- `local_parser_only`: **`6/25` (`24.0%`)**
- `p8s_hybrid_prod`: **`6/25` (`24.0%`)**
- `p10_hybrid_prod`: **`8/25` (`32.0%`)**
- **`p11_selected_isolated` & `p11_hybrid_prod`**: **`23/25` (`92.0%`)** — tăng gần **`3x`** so với `P10-Hybrid` (`8/25 → 23/25`) và **`3.8x`** so với `P8-S` (`6/25 → 23/25`)! Hai ca còn sót đều bị chặn an toàn (`P11H-S3-circum-right_prism-4` `CURVED_WORDING_UNSUPPORTED`, `P11H-S3-circum-right_prism-10` `WIRE_V2_REJECTED`).

### 10. Khả năng từ chối đề không hợp lệ cải thiện bao nhiêu?
- **An toàn tuyệt đối (`0` phục vụ sai) trên mọi tập đo Phase 11:** **`wrong_served = 0`** ở `val_p11` (`0/11`), `exposed_p10_69` (`0/17`), `locked_p11_100` (`0/25`), và `LINUX_4C4G_QUALIFICATION.json` (`0`).
- **Tỷ lệ phân loại đúng từ chối (`S4_hard_negative`) vượt mọi comparator trên cả hai tập:**
  - Trên **`locked_p11_100` (`25` ca âm):** tăng từ **`10/25` (`40.0%`, `p10_full_isolated`)** và **`16/25` (`64.0%`, `p10_hybrid_prod`)** lên **`22/25` (`88.0%`)** cho cả `p11_selected_isolated` và `p11_hybrid_prod` (ngang `P8-S` `22/25`, trong khi `negative_strict_refusal = 18/25`; `3` ca còn lại `undef_plane-3`, `undef_plane-6`, `ambig_mid-1` bị chặn sớm bằng `WIRE_V2_REJECTED`, `0` wrong-served).
  - Trên **`exposed_p10_69` (`17` ca âm):** tăng từ `11/17` (`p10_full` / `p10_hybrid`) và `13/17` (`p8s_hybrid`) lên **`17/17` (`100%`)** cho cả `p11_selected_isolated` và `p11_hybrid_prod`.

### 11. Các dạng bài khối cong nào đã xử lý được và chưa xử lý được?
- **Đã xử lý được (`24/26 = 92.3%` trên `locked_p11_100` và `10/10 = 100%` trên `exposed_p10_69`):**
  - Hình nón (`cone`), hình trụ (`cylinder`), mặt cầu (`sphere`) kể cả khi đảo **chiều cao viết trước bán kính** (`height_before_radius`), tổ hợp diện tích/thể tích/thiết diện, **thiết diện trục (`axial_section`) của nón/trụ** (`P11H-S3-axial-cylinder-*`, `P11H-S3-axial-cone-*` — nơi `P8-S` báo `OUT_OF_SCOPE` và `P10` chỉ đạt `9/26` Hybrid), và **mặt cầu ngoại tiếp** (`circum-square_pyramid`, `circum-regular_pyramid`, và phần lớn `circum-right_prism`).
- **Chưa xử lý được (ranh giới Kernel/Bridge/Parser xác minh ở Bước 4 và Holdout):**
  - Hai ca ngoại tiếp trên `locked_p11_100`: `P11H-S3-circum-right_prism-4` (`CURVED_WORDING_UNSUPPORTED`) và `P11H-S3-circum-right_prism-10` (`WIRE_V2_REJECTED`).
  - Các giới hạn ngoài hợp đồng Kernel/Bridge hiện hành đã xác minh ở Bước 4 ([SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md](SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md)): hình nón cụt `cone_frustum` (`BRIDGE_UNSUPPORTED_CURVED`), nón chỉ cho đường sinh thiếu cạnh/góc `cone_slant_height_only` (`CURVED_RELATION_UNSUPPORTED`), lượng giác góc đường–mặt sin `trig_line_plane_angle_sin` (`SCHEMA_INVALID`), và diễn đạt `"tam giác cân"` trực tiếp trong `cone_axial` (`CURVED_WORDING_UNSUPPORTED`).

### 12. Có thực sự cần huấn luyện trọng số mới không?
**Có — chứng minh định lượng rạch ròi giữa sửa Hybrid và SFT:**
- Chỉ sửa định tuyến + siết GBNF trên mô hình cũ `P10-M1-r2-full` đưa `exposed_p10_69` từ `41/69 → 51/69`, nhưng **không đủ trên năng lực mới**: trên `locked_p11_100`, `p10_hybrid_prod` (dù đã sửa Hybrid!) chỉ đạt **`70/100`** (`S3_unseen_host_goal = 8/25`, `S4_hard_negative = 16/25`), và `val_p11` chỉ đạt **`44/60`**.
- Ngược lại, **chỉ 1 lượt SFT có kiểm soát (`p11-r2-mixed`, `373` mẫu)** cùng lượng tử hóa `Q5_K_M` nâng `val_p11` lên **`58/60` (`+14/60`)**, nâng `Model 1` cô lập trên `holdout_100` từ **`46/100 → 92/100` (`+46` điểm phần trăm)** và đẩy `P11-Hybrid` từ **`70/100 → 94/100` (`S3 = 23/25`, `S4 = 22/25`)**, đồng thời dừng sớm ngay ở Run 1/2 mà không cần chạy Run 2.

### 13. FP32 và GGUF còn chênh lệch bao nhiêu?
Chẩn đoán lượng tử hóa trên `val_p11 (60 ca)` ([QUANTIZATION_DIAGNOSIS.json](QUANTIZATION_DIAGNOSIS.json)) chỉ ra sự khác biệt rõ rệt giữa `Q4_K_M` và `Q5_K_M`:
- **`FP32` sau merge (chọn `best_epoch=4`):** **`57/60`** (`46/49` dương, `11/11` âm, `schema=58/60`, `atom_micro_f1=0.9749`, `wrong_served=0`).
- **`Q4_K_M` (`396.7 MB`, SHA `080b9398…`):** tụt xuống **`52/60`** (`-5/60` so với FP32, `42/49 + 10/11`, `schema=57` không GBNF / `58` có GBNF, `p50=4294.42 ms`, `peak_rss=844.50 MiB`).
- **`Q5_K_M` (`444.4 MB`, SHA `c8fdc5b7…`, chỉ nặng hơn `+47.7 MB`):** đạt **`58/60`** cả không GBNF lẫn có GBNF siết chặt (`47/49` dương, `11/11` âm, **`60/60` schema hợp lệ**, **`atom_micro_f1=0.9962`**, **`wrong_served=0`**) — **`+1/60` so với `FP32`**, **`+6/60` so với `Q4_K_M`**, thậm chí **nhanh hơn** (`p50=3479.52 ms`, `p95=4794.30 ms` vs `Q4 4294.42 / 6743.16 ms`) và **ít RAM tiến trình hơn** (`683.47 MiB` vs `844.50 MiB`). Không còn suy giảm `FP32 → GGUF` ở `Q5_K_M`.

### 14. Hybrid mới có nhanh hơn và sử dụng tài nguyên hợp lý hơn không?
**Có — chứng minh trên cả benchmark holdout lẫn Docker Linux `4 vCPU / 4 GiB / --network none`** ([LINUX_4C4G_QUALIFICATION.json](LINUX_4C4G_QUALIFICATION.json), [ISOLATED_AND_HYBRID_EVALUATION.json](ISOLATED_AND_HYBRID_EVALUATION.json)):
- **Trên `locked_p11_100` (host):** `p11_hybrid_prod` đạt **`p50 = 1811.94 ms`** (giảm **`44.3%`** so với `p8s_hybrid_prod` `3254.78 ms` và **`41.2%`** so với `p10_hybrid_prod` `3084.21 ms`), nhờ `44` ca đi đường parser cực nhanh và cắt `n_predict` ladder lặp ở SLM (`p95 = 6297.06 ms`, `total_slm_calls = 56`).
- **Trên Docker Linux `4 vCPU / 4 GiB / --network none`:**
  - `matched_20`: **`20/20`** (`wall_s = 68.22s`, `10.079s` CPU/req), nhanh hơn `35.0%` so với `p8s_hybrid` (`104.98s`, `9/20`), và nhanh hơn `38.9%` / giảm `54.6%` CPU/req so với `p11_isolated` (`111.68s`, `22.188s` CPU/req).
  - `hybrid_mix` (`12` ca): **`12/12` (`wrong=0`)**, **`p50 = 1572.01 ms`, `p95 = 7309.98 ms`** (vượt xa `p10_hybrid` `3583.46 / 8258.72 ms` và `p8s_hybrid` `4669.16 / 10293.67 ms`).
  - Quá tải đồng thời `c=8`: **`8/8 (0 timeouts, 0 busy)`** (trong khi `p10_hybrid` timeout `2/8`, `p8s_hybrid` timeout `1/8`).
  - **Cgroup peak RSS:** **`897.89 MiB`** (`p11_hybrid`) và `841.19 MiB` (`p11_isolated`) — **thấp hơn `-284.56 MiB` so với `p8s_hybrid` (`1182.45 MiB`)** và **`-160.42 MiB` so với `p10_hybrid` (`1058.31 MiB`)**, với **`0 OOM`**, **`worker_process_leaked = false`** và **`keys_disjoint = true`**.

### 15. Năng lực legacy được bảo toàn đến mức nào?
**Bảo toàn `100%` không có bất kỳ hồi quy nào** ([LEGACY_REGRESSION_EVALUATION.json](LEGACY_REGRESSION_EVALUATION.json)):
- Cấu hình sản phẩm mặc định `AxoV10-R + P8-S` và `active_model.json` (`acbec944…`) hoàn toàn không bị chạm tới; `v10r` model guard (RC-3) đảm bảo biến môi trường thử nghiệm `r2` không làm lệch `AxoV10-R`.
- Sau toàn bộ chỉnh sửa router/extractor/runtime của Phase 11:
  - **`IP3-41` (`compact_tuple_v10`, `AxoV10-R`):** **`41/41 served`**, **`41/41 exact oracle`**, **`41/41 raw Source Gate`**, **`0` hallucination**, `strict_relation_f1 = 0.9756`, `entailed_relation_f1 = 1.0`, `p50 = 4086.05 ms`.
  - **`Prospective-75_text` (`54` ca):** **`24` numeric + `4` construction verified**, **`0` invalid serves** (`p50 = 2219.068 ms` — đồng nhất `100%` với `P4-C` và `P8`).
  - **Bộ `5` test suite mục tiêu (`pytest` kèm `AXO_STORAGE_ROOT`):** **`71 passed, 0 failed, 0 skipped in 49.37s`**.
- *(Ghi chú trung thực: `13` suite dài lịch sử khác như `D-144`, `LFCA-120`, `Phase4-60` và bộ bảo vệ `H-1` / `--suite holdout` không chạy trong Phase 11 như đã phân định rõ trong `suite_accounting`.)*

### 16. SS2 tiếp nhận các dữ kiện và mục tiêu mới như thế nào?
Replay trên ảnh chụp bất biến `git archive fc9a4bf662` (`5ffac1e8…`, bảo toàn worktree SS2 hoàn toàn sạch) chứng minh tiếp nhận thông suốt `100%` dữ kiện Phase 11 ([SS2_COMPATIBILITY_REPLAY.json](SS2_COMPATIBILITY_REPLAY.json), [SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md](SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md)):
- **`p11_gold_positive` (`75` ca):** **`75/75` `SERVED`**, **`75/75` khớp đáp số**, **`75/75` `dc_equivalent`**, **`75/75` khớp `Scene3D` objects**, **`75/75` `scene_continuity`**, **`0` `missing_goal_failures`** (gồm trọn vẹn `10/10` fixture chỉ-dựng `constrained_section` / `intersection_line` đều `ATTACHED` và `10/10` đa mục tiêu).
- **`p11_gold_negative` (`25` ca):** **`25/25` `REFUSED` (`0` serve sai)**, `25/25` đồng thuận trạng thái.
- **`p11_m1_self_generated` (`70` ca `SERVED` từ `p11_hybrid_prod`):** **`70/70` `SERVED`**, **`70/70` `dc_equivalent`**, **`70/70` khớp đáp số & `Scene3D` & liên tục**, **`0` `missing_goal_failures`**.
- **`p9_gold` (`40`) & `p10_gold` (`49`):** `40/40` và `49/49` `SERVED` khớp đáp số, giữ nguyên không suy thoái (`34/40` và `48/49` DC do kế thừa `7` ca `midpoint_construction` cũ dùng `highlight_geometry`).

### 17. Các blocker C1–C5, L6, Full T3 và H-1 còn gì?
Được ghi nhận chi tiết trong [INTEGRATED_READINESS_AND_BLOCKERS.json](INTEGRATED_READINESS_AND_BLOCKERS.json):
- **SS2 / Shared Contract (`C1–C5`):** Còn `7` ca `midpoint_construction` kế thừa từ P9 (`6`) & P10 (`1`: `P10H-S1-cuboid-midpoint_construction-9`) trả `MISSING_GOAL` trong DC vì chưa ánh xạ `highlight_geometry`; mở rộng đa vật chủ cùng loại không ký hiệu (`C1`); và các giới hạn ngoài hợp đồng kernel/bridge xác minh ở Bước 4 (`cone_frustum`, `cone_slant_height_only`, `trig_line_plane_angle_sin`, `cone_axial` `"tam giác cân"`, điểm `@p1` nối dây chuyền qua `@m1`, tiền tố `"V."` / `"Cho trước"` / `"Xét bài toán cho"`).
- **SS1 Residual (`6/100` trên holdout):** `P11H-S1-tetrahedron-ang_lp-7` (`ROLE_NOT_IN_QUOTE`), `P11H-S3-circum-right_prism-4` (`CURVED_WORDING_UNSUPPORTED`), `P11H-S3-circum-right_prism-10` & `3` ca S4 (`WIRE_V2_REJECTED`) — đều fail-closed an toàn với `0` wrong-served.
- **Công cụ đánh giá:** `score_predictions_p11.py` không chấm được trực tiếp `v10r_isolated` (`NOT_SCORABLE_IN_R2_ISOLATED_SCORER`); `lock_cache_identity.py --verify` giữ trạng thái `HISTORICAL_MISMATCH_ON_V166` vì `cache_identity.lock.json` đang khóa ở Candidate 166.
- **Tích hợp & Phát hành (`NOT_MEASURED`):** `L6` (`student-construction-bundle/1`), `Full T3` sau tích hợp SS2, và **Independent H-1 Validation** chưa chạy trong phiên SS1 đơn lẻ.

### 18. Ứng viên mới đã đạt đầy đủ điều kiện promotion nội bộ chưa?
- **Về tiêu chuẩn kỹ thuật nội bộ SS1 (`inputs/phase11-acceptance-criteria.json`):** **ĐẠT TOÀN BỘ (`OPTION_A`: `RECOMMEND_OPT_IN_PRODUCTION_TRIAL_PENDING_OWNER_REVIEW`)** — `p11_hybrid_prod` đạt **`94/100`** (`>= 78%`), dương **`72/75` (`96% >= 76%`)**, âm **`22/25` (`88% >= 84%`)**, `wrong_served = 0`, thắng `Local Parser` (`44`) + `P8-S` (`63`) + `P10-Hybrid` (`70`); cô lập **`92/100`** (`>= 70%`, thắng `P10` `46/100` & `44->58` trên `val_p11`); SS2 parity **`100%`** (`75/75` & `70/70`, `0` new `MISSING_GOAL`); Linux 4c/4g **`0 OOM, 0 leaked`**, `71/71 pytest`, `IP3-41 41/41`.
- **Về quy trình phát hành sản phẩm (`PRODUCTION_DEPLOYMENT_VERIFIED = NO`):** **CHƯA tự động promote làm mặc định sản phẩm** và dừng đúng cổng **`OWNER_REVIEW`**, vì còn thiếu kiểm định tích hợp `L6`, `Full T3` và `Independent H-1 Validation`, cần sự phê duyệt của Owner để bật thử nghiệm opt-in hoặc bước vào Candidate `167`.

### 19. Model nào nên được sử dụng làm baseline phát triển tiếp theo?
- **Trong phát triển SS1 tiếp theo:** Khuyến nghị lấy **`P11-M1-r2-mixed-Q5_K_M` (`AxoP11R2Mixed-Q5_K_M.gguf`) + `compact_clause_refs_v2` (GBNF siết chặt) + `P11-Hybrid` (`adaptive_input_router.py` đã sửa RC-1/2/3)** làm development baseline mới thay thế `P10-M1-r2-full` (`Q4`).
- **Mặc định sản phẩm hiện hành:** Tiếp tục giữ nguyên **`AxoV10-R + P8-S`** (`active_model.json` SHA-256 `acbec944…`) cho tới khi Owner phê duyệt thử nghiệm opt-in `P11-Q5_K_M` và mở pha integrated qualification.

### 20. SS1 còn cần phát triển thêm hay đã đủ điều kiện chuyển sang integrated qualification?
**SS1 đã đủ điều kiện chuyển sang pha Integrated Qualification (cùng SS2) để chạy `L6`, `Full T3` và `Independent H-1` dưới phê duyệt của Owner.** Không cần mở thêm chiến dịch huấn luyện SS1 đơn lẻ trước khi kiểm tích hợp, vì SFT đã chạm mức `94/100` Hybrid (`100%` `Oracle Union`), `92/100` cô lập, `100%` SS2 `fc9a4bf662` parity (`75/75` & `70/70`) và ổn định ở `897.89 MiB` / `0` timeout trên Linux 4c/4g; các phần việc nhỏ còn lại (`6` ca residual holdout, `7` ca `midpoint_construction` cũ phía DC của SS2, và `C1–C5` mở rộng) nên được giải quyết đồng bộ sau hoặc trong khuôn khổ integrated track khi đã có kết quả `H-1` và `L6`.
