# AXO Local-Native Architecture Finalization & Learned Construction Policy Adoption — Final Master Report (Pre-Step 21 Owner Gate)

- **Campaign:** `LOCAL-NATIVE ARCHITECTURE FINALIZATION & LEARNED CONSTRUCTION POLICY ADOPTION`
- **Run ID:** `local-native-finalization-learned-policy-adoption`
- **Worktree / Branch / Baseline:** `.superpowers/worktrees/simulation-intent-slm-recovery` · `feat/axo-coordinated-hybrid-integration` · baseline `6da4aeb10` (`rollback-pre-165-6da4aeb10`)
- **External AI Calls / Spend:** `0` Gemini / external AI calls · `\$0.00` (`ALLOW_LIVE_AI = 0`, `GEMINI_API_CALLS = 0`)
- **Current Gate Position:** Phases A–M complete and verified; **STOPPED at Step 21 Owner Decision Checkpoint** prior to Candidate 165 freeze (`Step 23`) and Final Full T3 (`Step 24`).

---

## 1. Separated Readiness Flags (Mandatory Contract Separation)

| Readiness Flag | Status | Verified Basis & Scope Boundaries |
|---|---|---|
| `GEMINI_RUNTIME_REMOVAL_COMPLETE` | **YES** | `backend/app/ai/gemini.py` deleted; `0` Gemini SDK packages in `backend/requirements.txt`; `0` Google API URLs or active key reads in `backend/app/`; legacy modes (`live`, `local-first`, `local-shadow`, `off`) fail closed HTTP `503 INVALID_HYBRID_ROUTE_MODE`. |
| `LOCAL_NATIVE_ENGINEERING_READY` | **YES (Pre-Freeze)** | All local-native Phases B–M engineering gates passed offline on Windows and `--cpus=4 --memory=4g --network none` Linux Docker (`8/8` Profile B gates, `19/19` offline browser flows `ext_cdn=0`, `0` wrong-served). **Pre-freeze status:** Candidate 165 freeze (`Step 23`) and Final Full T3 (`Step 24`) wait for Step 21 Owner decision. |
| `MODEL2_V5_DEFAULT_ADOPTION_READY` | **SELECTIVE_ADOPTION_READY (Pending Step 21 Approval)** | `MODEL2_V5_FULL_ADOPTION_READY = NO` (`Arm_B_V5_Full` incurred `+37.1%` full-bundle p95 latency). **`Arm_C_Runtime_Adaptive_V5`** (`first_plan_only=1`, `stall_expansions=24`, `share_operator_results=1`) passed Gate 1 (`0` wrong-served, `0` L0–L4 failures), Gate 2 (`41/41` multi-plan preserved), and Gate 3 (`14` wins / `58` ties / `0` losses, `fp_exp_mean` `-32.7%`, full p95 `+4.0%`, Profile B PASS). Default remains `M0` (`off`) on `HEAD` until Owner approves switching. |
| `SCIENTIFIC_REPRODUCIBILITY_READY` | **INTERNAL = YES · EXTERNAL H-1 = NOT_MEASURED** | Method formalized in 16 components (`SCIENTIFIC_CONSTRUCTION_METHOD_SPEC.md`), `12` machine-executed 19-field traces + Integrated Gradients (`m=32`) verified (`100%` L0–L4), exact SHA-256 locks recorded; **`EXTERNAL_INDEPENDENT_VALIDATION = NOT_MEASURED`** (H-1 protocol locked awaiting external educators). |
| `PUBLICATION_READY` | **BLOCKED** | Campaign diff (`--range 6da4aeb10..HEAD`) has **`0` violations (`PASS`)**, but `--head` (`336` pending exception lines) and `--range main..HEAD` (`241` violation lines / `240` pending exception lines) remain **BLOCKED** pending Owner disposition of `39` `PENDING_OWNER_DECISION` items in `publication_exceptions.json` and historical blob `32ee88c2...` in pre-baseline history. |
| `PRODUCTION_RELEASE_READY` | **BLOCKED** | Blocked pending: (1) Step 21 Owner decision (`Arm C` default vs `M0` default), (2) Steps 22–24 Candidate 165 freeze + Final Full T3, (3) external off-host backup configuration (`EXTERNAL_BACKUP_NOT_CONFIGURED`), (4) publication blocker resolution, and (5) explicit Owner approval for merge/push/deployment. |

---

## 2. Separated Evaluation Denominators (Zero Conflation)

| Suite | Scope / Role | Verified Metrics |
|---|---|---|
| `D-144` | Legacy NLU understanding regression (`100` pos + `44` neg) | Tier 1 `77/100`, Tier 2 `98/100`, Tier 3 (`+AxoV9`, `16` SLM calls) **`100/100`**, Neg **`44/44`**, `0` wrong-served, `p95=1958.48 ms` |
| `lfa_nf_12` | Legacy SLM-needed natural wording slice (`12` pos) | Tier 1 `6/12`, Tier 2 `12/12`, Tier 3 **`12/12`**, `0` wrong-served |
| `SLM_V9_UNSEEN_40_STRATIFIED` | Stratified `30` pos + `10` neg from `SLM_V9_UNSEEN_150` (raw legacy `Unseen-40` prompts marked `NOT_RECOVERABLE_FROM_REPO`) | Tier 1 `19/30`, Tier 2 `23/30`, Tier 3 (`13` SLM calls) **`30/30`**, Neg **`10/10`**, `0` wrong-served, `p95=4585.64 ms` |
| `Prospective-28` | Fresh internal NLU prospective (`20` pos + `8` neg) | Tier 1 `11/20`, Tier 2 `20/20`, Tier 3 (`2` SLM calls) **`20/20`**, Neg **`8/8`**, `0` wrong-served, `p95=2879.76 ms` |
| `Prospective-75` (`max_plans=3`) | Preregistered construction suite (`15` categories × `5`, `0` overlap w/ V5 splits & S2) | `Arm A (M0)`: `72/75`, `fp_exp_mean=6.375`, `full_p95=200.458 ms`, `41/41` multi-plan.<br>`Arm B (V5 Full)`: `73/75`, `14` wins/`58` ties/`0` losses, `fp_exp_mean=5.685`, `full_p95=274.828 ms` (`+37.1%`).<br>**`Arm C (Adaptive V5)`**: **`72/75`**, `14` wins/`58` ties/`0` losses (`sign_p=0.000122`), **`fp_exp_mean=4.292` (`-32.7%`)**, `full_p95=208.532 ms` (`+4.0%`), **`41/41` multi-plan**, `100%` answer invariant |
| `S2_48` | Session 2 construction suite (`34` pos + `14` neg) | `Arm A/B/C`: `34/34` pos, `14/14` neg, `14/14` multi-plan preserved (`Arm C` `7` wins/`27` ties/`0` losses, `sign_p=0.015625`), `0` wrong-served |
| `Bridged_D144_DC_and_LFA12` | End-to-end text -> bridge -> DC (`63` eligible; `26` pre-planner bridge skips) | `Arm A/B/C`: `50/63` solved, `15/15` multi-plan preserved, `50/50` exact invariance, `0` wrong-served |
| `V5 Historical Audit` | Internal splits `dev` + `frozen_internal_holdout` + `structural_holdout` (`424`) | `M0` `387/424` (`105/108` + `109/120` + `173/196`), `V5` `394/424` (`107/108` + `111/120` + `176/196`), `30` unsolved classified |
| `Runtime Profile B` | HTTP `uvicorn` (Win & Linux `--cpus=4 --memory=4g --network none`, `n=32` Parser+DC, `n=30` SLM+DC) | Win M0: `514.65 ms` / `5666.93 ms` · Win V5: `599.19 ms` / `8594.23 ms`<br>Linux M0: `742.45 ms` / `7474.06 ms` · Linux V5: `624.84 ms` / `7148.91 ms` (8/8 Profile B PASS; stretch `<=5000 ms` honestly `false`) |

---

## 3. Completion Contract — Explicit Answers to All 30 Questions

### 1. Gemini đã bị loại bỏ khỏi active runtime hoàn toàn chưa?
**Có.** `backend/app/ai/gemini.py` đã bị xóa hoàn toàn; các thành phần độc lập provider đã được tách sạch sang `backend/app/ai/skill_loader.py` và `backend/app/ai/api_budget.py`. Quét AST và mã nguồn toàn bộ `backend/app/` cho `0` import `gemini`, `0` URL `generativelanguage.googleapis.com` và `0` đọc khóa `GEMINI_API_KEY` trong luồng chạy chính. Xem [GEMINI_RUNTIME_REMOVAL_REPORT.md](GEMINI_RUNTIME_REMOVAL_REPORT.md).

### 2. Còn SDK, client, transport hoặc cloud route nào có khả năng gọi Gemini không?
**Không.** `backend/requirements.txt` có `0` gói Gemini SDK (`google-generativeai`, `google-genai`); `backend/app/ai/function_calling.py` đã xóa `live_transport` và `ProviderHTTPError`; `backend/app/ai/hybrid_offline.py` đã xóa `_live_provider_transport`, `resolve_hybrid_gemini_model`, `LiveHybridRun`, `LocalFirstHybridRun`, `LocalShadowHybridRun`; `adaptive_input_router.py` và `image_extraction.py` không còn nhánh gọi cloud transport (`GEMINI_API_CALLS = 0`).

### 3. AXO có chạy được khi không có Gemini SDK và API key không?
**Có.** Cả backend Python (`local-only-scoped`, `ALLOW_LIVE_AI=0`, `GEMINI_API_KEY=""`), production build frontend (`npm run build`), Linux Docker `--cpus=4 --memory=4g --network none` (`wt3-p13-backend:model1`) và Playwright offline E2E (`19/19` luồng PASS, `88` browser requests, `ext_cdn=0`, `ext_ai=0`) đều vận hành đầy đủ không cần Gemini SDK hay API key.

### 4. Cấu hình legacy live được xử lý như thế nào?
**Fail-closed HTTP `503`.** Chỉ các chế độ local/offline (`staging-replay`, `local-slm`, `offline-lab`, `local-only-scoped`, `local-only-general`) còn hợp lệ, với mặc định là `local-only-scoped`. Bất kỳ cấu hình `HYBRID_ROUTE_MODE` bằng `live`, `local-first`, `local-shadow`, `off` hoặc giá trị không nhận diện đều bị từ chối fail-closed với HTTP `503` (`Cache-Control: no-store`, `reason_code = "INVALID_HYBRID_ROUTE_MODE"`, `failure_kind = "INFRASTRUCTURE_FAILURE"`). Xem [LOCAL_NATIVE_ARCHITECTURE_SPEC.md](LOCAL_NATIVE_ARCHITECTURE_SPEC.md).

### 5. Chức năng đọc ảnh chưa có OCR được xử lý ra sao?
**Fail-closed minh bạch (`503 LOCAL_ONLY_CLOUD_VISION_DISABLED`), không bịa dữ kiện hay gửi ảnh ra ngoài.** `POST /api/image/extract`, `POST /api/input/prepare` trên ảnh hoặc PDF scan khi chưa gắn `LocalImageOcrBoundary`, và `ingest_to_text("image", ...)` đều từ chối cục bộ fail-closed với mã lỗi rõ ràng; lỗi `AccountRole("admin")` trước đó trong `main._cong_luot_thu` cũng đã được sửa để admin nhận cùng phản hồi từ chối sạch không crash HTTP `500`. Đã kiểm chứng ở `Flow 19` trong [OFFLINE_BROWSER_ACCEPTANCE.json](OFFLINE_BROWSER_ACCEPTANCE.json).

### 6. PDF text và DOCX còn hoạt động không?
**Có.** `unified_input.py` vẫn trích xuất tất định offline `100%` văn bản PDF (`pymupdf`) và DOCX+OMML (`python-docx` + `lxml`) với `0` lệnh gọi mạng (`vlm_calls = 0`). Trên bộ unit/integration (`test_unified_input_20_cases` đạt `6 passed`) và trình duyệt offline thực tế (`Flow 17` PDF text HTTP `200`, `Flow 18` DOCX HTTP `200`), cả hai luồng đều hoạt động hoàn chỉnh.

### 7. Model 1 AxoV9 có giữ nguyên weights không?
**Có.** File GGUF `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (`396,704,736` bytes, SHA-256 `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35`) và rollback `Qwen3-0.6B-AxoV7-Q4_K_M.gguf` (`36e784d135627225e0b9c11b097c9a36222ee1e0e3f6f1d6116cc3060ac5e148`) được giữ nguyên vẹn từng byte; mọi test, drill và đánh giá đều kiểm SHA-256 `originals_modified = false`.

### 8. Ba lỗi hiểu đề còn tồn tại đã được phân loại và xử lý chưa?
**Đã phân loại và xử lý xong (`0` residual failure trên `D-144`).** Cả 3 case tồn đọng từ Candidate 163 trên `D-144` (`ln_064 = 144a³`, `ln_082 = 2a√3`, `ln_094 = 32a³`) đều được xử lý sạch qua lớp Normalizer v3/v4 + Deterministic Parser; thêm `ln_099` (`LOCAL_DETERMINISTIC_PARSER`) và `ln_098` (AxoV9) đều đạt ở Tier 3, đưa `D-144` lên **`100/100` positive + `44/44` negative + `0` wrong-served**. Các điểm lệch oracle lịch sử được ghi nhận minh bạch (`ln_029` giá trị đúng toán học là `4a`; `cos²=p/q` đối chiếu đại số chính xác; `u9_136`, `u9_149` đã tốt nghiệp nhờ năng lực mặt cầu ngoại tiếp của Session 2). Xem [LOCAL_MODEL1_QUALITY_REPORT.json](LOCAL_MODEL1_QUALITY_REPORT.json).

### 9. Có bằng chứng cần fine-tune Model 1 mới không?
**Không.** Với `D-144` `100/100`, `lfa_nf_12` `12/12`, `SLM_V9_UNSEEN_40_STRATIFIED` `30/30` (`10/10` negative), `Prospective-28` `20/20` (`8/8` negative), và `0` wrong-served trên tất cả các tập đánh giá nội bộ, không có bằng chứng thiếu hụt NLU cần huấn luyện Model 1 V10 mới; theo chỉ thị chiến dịch, giữ nguyên `AxoV9` làm mô hình trích xuất chính thức.

### 10. Model 2 V5 có thực sự được gọi trong Planner không?
**Có.** Lỗi cấu hình `MODEL_ARTIFACT_NOT_CONFIGURED` trước đây trong đánh giá mặc định đã được phân tách rõ (và test riêng fail-closed vẫn giữ). Trong mọi phép đo Model 2 tại Phase F, G, I, L: `AXO_MODEL2_POLICY_PATH` (`axo-construction-policy-v5.json`) và `AXO_MODEL2_POLICY_SHA256` (`bd190eae...479abb`) được nạp thật qua `policy_guide_from_env` / `plan_for_advisor_mode`, với `telemetry["model2_policy"]["loaded"] == True` ở `75/75` ca `Prospective-75`, tổng `1,293` policy calls (`Arm B`) / `263` calls (`Arm C`), và `64` policy calls trên `32/32` ca HTTP runtime cả ở Windows và Linux Docker.

### 11. Model 2 V5 học được những năng lực gì?
Model 2 `V5` (`axo-construction-policy@v5`, kiến trúc MLP `hidden=16`, `tanh`, `86` đặc trưng, `1,409` tham số) học được xếp hạng ưu tiên hành động theo **ngữ cảnh mục tiêu + quan hệ nhân chứng + phân số toán hạng trùng mục tiêu**, thể hiện qua dữ kiện mở rộng trên `424` bài lịch sử (`M0` `387/424` → `V5` `394/424`, thắng thêm `7` ca gồm `dev` `+2`, `frozen_internal_holdout` `+2`, `structural_holdout` `+3`, giảm số trạng thái mở rộng trung bình `dev` `14.62 → 6.481`, `structural_holdout` `10.434 → 6.02`), trên `Prospective-75` (cải thiện mở rộng first-plan `14` thắng / `58` hòa / `0` thua, `sign_p = 0.000122`, thắng thêm `P75_47_mg_rtri` ở Arm B), và quy nạp Integrated Gradients (`m=32`) trên `12` trace nêu rõ trọng số tại các đặc trưng như `inputs_goal_operand_frac`, `rel=perp_point_plane_witness`, `goal=*`, `op=op.intersect_planes`, `op=op.triangle_circumcenter`, `log_siblings`. Lưu ý nhận thức luận: IG chỉ đo độ nhạy cục bộ của hàm điểm MLP, không phải bằng chứng nhân quả toán học.

### 12. Model 2 ảnh hưởng thế nào đến lựa chọn và tổ hợp phép dựng?
Policy chỉ cộng chi phí định hướng $-\beta \log p_\theta(a_i \mid s)$ ($\beta = 0.5$) vào hàm ưu tiên min-heap $f(s') = g(s') + h(s', G) + \text{path\_nll}(s')$, giúp tìm nhân chứng mục tiêu trực diện hơn trên các bài tìm khoảng cách hai đường chéo nhau (`P75_06_skew_cuboid`: `12 → 11` expansions), đa mục tiêu (`P75_46_mg_cuboid`: `142 → 121`), khoảng cách cần chân đường cao (`P75_72_po_foot_b1_rect`: `10 → 9`). Policy **không** sửa điều kiện tiên quyết, **không** vượt rào thoái hóa hình học, và **không** có quyền quyết định tính đúng của lời giải.

### 13. Model 2 có bảo toàn đầy đủ các phương án dựng hợp lệ không?
**Có.** Với `max_plans = 3`, cả `Arm B` và `Arm C` đều vượt Gate 2 Multi-Plan Preservation (`MODEL2_MULTIPLAN_PRESERVATION_REPORT.json`): bảo toàn **`41/41`** ca đa phương án trên `Prospective-75`, **`14/14`** trên `S2_48`, **`15/15`** trên `Bridged_D144_DC_and_LFA12`, đạt **`100%` bất biến đáp số chính xác** so với M0 và `0` lỗi chuyển đổi multi-plan hoặc Scene3D.

### 14. Model 2 ảnh hưởng thế nào đến first-plan và full-bundle search?
Đây là khác biệt mấu chốt giữa `Arm B` và `Arm C` trên `Prospective-75`:
- **First-plan:** Cả `Arm B` và `Arm C` đều đạt **`14` thắng / `58` hòa / `0` thua** trước `M0` (`sign_p = 0.00012207`), trong đó `Arm C` giảm trung bình số trạng thái mở rộng first-plan từ `6.375` (`M0`) xuống **`4.292` (`-32.7%`)** và rút ngắn `first_plan_wall_ms` trung bình từ `10.976 ms` xuống **`9.063 ms`**.
- **Full-bundle (`max_plans = 3`):** Khi giữ V5 bật xuyên suốt cả Plan 2–3 (`Arm B`), số lượng policy calls tăng lên `1,293` đẩy `full_bundle_wall_ms` `p95` từ `200.458 ms` lên `274.828 ms` (`+37.1%`) và `m0_fast` `p95` từ `449.515 ms` lên `755.889 ms`. Ngược lại, **`Arm C` (Runtime-Adaptive V5)** chỉ định hướng Plan 1 (`first_plan_only=1`), ngắt về `M0` khi bế tắc 24 bước (`stall_expansions=24`) và dùng chung bộ nhớ đệm toán tử (`share_operator_results=1`), nên tổng số calls giảm còn `263` và **`full_bundle_wall_ms` `p95 = 208.532 ms` (`+4.0%`, `m0_fast` `448.394 ms` tương đương `M0`)**, giữ nguyên toàn bộ `41/41` ca đa phương án của `M0`.

### 15. Model 2 có gây regression hoặc latency overhead đáng kể không?
- Về toán học & tỷ lệ giải: **`0` mất mát** ca baseline của `M0` trên mọi tập (`lost_vs_m0 = []` ở cả `Prospective-75`, `S2_48`, `Bridged_D144_DC_and_LFA12`), `0` wrong-served, `0` lỗi L0–L4.
- Về độ trễ: `Arm B` có overhead đáng kể ở full-bundle (`+37.1%` trên `Prospective-75`, `+141.5%` ở `S2_48` p95 `646.809 vs 267.881 ms`); **`Arm C` loại bỏ overhead này** (`+4.0%` trên `Prospective-75` full p95, `599.19 ms` Windows Parser+DC và `624.84 ms` Linux 4-CPU Parser+DC đều nằm gọn trong ngân sách Profile B).

### 16. Model 2 đủ điều kiện full default, selective default hay opt-in?
**`MODEL2_V5_SELECTIVE_ADOPTION_READY` (qua `Arm_C_Runtime_Adaptive_V5`)**, **không** đủ điều kiện `FULL_ADOPTION_READY` (`Arm B`). Theo đúng luật nghiệm thu preregistered tại `MODEL2_DEFAULT_ADOPTION_PREREGISTRATION.md`, `Arm C` sử dụng thuần bộ đếm runtime không dùng nhãn bài toán hay oracle, đủ điều kiện làm mặc định có điều kiện (selective default) nếu Owner phê duyệt tại **Bước 21**; cấu hình hiện tại trên `HEAD` vẫn giữ `AXO_MODEL2_ADVISOR_MODE = "off"` cho tới khi có quyết định của Owner.

### 17. M0 fallback có còn hoạt động không?
**Có.** Đã kiểm chứng đa tầng: (i) khi `trained_policy` thiếu đường dẫn/checksum trả về `load_failure = "MODEL_ARTIFACT_NOT_CONFIGURED"` và chạy sạch bằng `M0`; (ii) khi checksum sai (`CHECKSUM_MISMATCH`) trong `Phase K`, planner tự rơi về `M0` cho đáp số trùng khớp hoàn toàn (`12a/5`); (iii) khi bế tắc hoặc chưa xong Plan 1 trong `plan_with_policy_fallback` / `Arm C` (`stall_expansions=24`), hệ thống chuyển sạch về `M0`.

### 18. Các chuỗi dựng có được kiểm chứng toán học đầy đủ không?
**Có.** Mọi lời giải sinh ra đều đi qua 3 lớp tường xác minh tất định: `evaluate_goal_if_witnessed` (kiểm tra nhân chứng mục tiêu và trị số đại số chính xác), kiểm toán 5 mức `verify_full_proof_and_scene(..., strict_node_replay=True)` (`L0`–`L4` bằng số học `Fraction`/`Radical`/Gram metric không sai số dấu phẩy động), và `plans_agree_with_authority` đối chiếu biểu thức chính xác với Hybrid `/4`. Kết quả kiểm chứng: `0` lỗi L0–L4 trên toàn bộ `Prospective-75`, `S2_48`, `Bridged_D144_DC_and_LFA12`, `116/116` Scene3D, và `12/12` execution traces.

### 19. Trình tự bước dựng có quan hệ nhân quả rõ ràng không?
**Có.** `materialize_proof_graph_from_state` thực hiện bao đóng phụ thuộc tối thiểu ngược từ `GOAL_WITNESS` về các đỉnh `GIVEN` (`prune_to_goal_closure`) để loại bỏ nhánh thăm dò dư thừa; `PresentationStepGraph` xếp lớp topo bảo đảm mọi bước trung gian và ký hiệu điểm `H_*` / đối tượng phụ luôn xuất hiện **sau** tiền đề cần thiết và không đụng nhãn điểm đề bài (đã vá triệt để lỗi bảo lưu điểm trong `graph.py`, `planner.py`, `presentation_adapter.py`). Mọi `5/5` cặp kiểm thử nhạy mục tiêu & bất biến ký hiệu/tỉ lệ và `116/116` cảnh Scene3D đều đạt `11/11` bất biến liên tục. Xem [CONSTRUCTION_STEP_QUALITY_REPORT.json](CONSTRUCTION_STEP_QUALITY_REPORT.json).

### 20. Hệ thống có truy vết được vì sao từng phép dựng được chọn không?
**Có.** Tài liệu [SCIENTIFIC_CONSTRUCTION_METHOD_SPEC.md](SCIENTIFIC_CONSTRUCTION_METHOD_SPEC.md) chuẩn hóa đầy đủ 16 thành phần hình thức của thuật toán *Bounded Goal-Directed Forward Best-First Search*, và [CONSTRUCTION_EXECUTION_TRACES.json](CONSTRUCTION_EXECUTION_TRACES.json) ghi lại đầy đủ **12 trace** (đại diện `12` danh mục dựng hình) với **đủ 19 trường khoa học** (từ đề gốc, typed facts, trạng thái ban đầu, mục tiêu, tập ứng viên, lý do sinh ứng viên theo mục tiêu, điều kiện tiên quyết, vector 86 chiều, điểm V5 kèm Integrated Gradients `m=32` sai số hoàn chỉnh `< 0.05`, heuristic M0, độ ưu tiên, hành động được chọn, chuyển trạng thái, lý do bác bỏ nhánh khác, kết quả L0–L4, nhân chứng mục tiêu, đồ thị chứng minh DAG, chuỗi bước học sinh, đến Scene3D).

### 21. Corrective learning lifecycle có hoạt động và tái lập được không?
**Có.** `backend/scripts/verified_corrective_lifecycle.py` thực thi offline 100% quy trình 9 giai đoạn với hợp đồng `8` trường / `7` loại lỗi + bộ lọc PII cho Model 1, và `13` trường / `7` nhãn nguyên nhân phân biệt rành mạch `INVALID_ACTION` khỏi `INSUFFICIENT_EVIDENCE` / `VALID_BUT_*` cho Model 2. Chạy thử tái huấn luyện cô lập trong `TemporaryDirectory` hội tụ loss `0.554492 → 0.000701`, từ chối fail-closed fixture 69 chiều (`INCOMPATIBLE_FEATURE_SCHEMA`), rollback sạch về `V5`, không chạm trọng số sản phẩm, và pass `18/18` pytest (`test_verified_corrective_learning_lifecycle.py` + `test_cache_identity.py`). Xem [VERIFIED_CORRECTIVE_LEARNING_LIFECYCLE.md](VERIFIED_CORRECTIVE_LEARNING_LIFECYCLE.md).

### 22. Trọng số, LoRA adapters và datasets lịch sử có còn nguyên vẹn không?
**Có cho toàn bộ trọng số/adapter/dataset đóng băng đã ghi nhận, với thiếu sót trung thực được báo cáo rõ.** Toàn bộ GGUF sản phẩm (`AxoV9`, `AxoV7`, `base qwen3-0.6b-q4_k_m`, comparator `qwen2.5-0.5b`), LoRA best weights, datasets Model 1 (`datasets_v7`, `datasets_v9`), Model 2 `v5_integrated` + `V1`–`V4` (`27` + `30` bản ghi), và `axo-construction-policy-v5.json` / `v3_s1` đều `PRESENT` và khớp SHA-256. Hai thành phần không có sẵn trên đĩa cục bộ được ghi rõ **`MISSING`** (không bịa): `base_hf_local_dir` (thư mục gốc HuggingFace `Qwen/Qwen3-0.6B`) và `v9_trainer_state` (`trainer_state.pt` của phiên LoRA cũ), nên không thể nối tiếp optimizer epoch cũ từ điểm dừng giữa chừng dù phục vụ suy luận GGUF hiện tại không bị ảnh hưởng. Xem [MODEL_ARTIFACT_READINESS_REPORT.json](MODEL_ARTIFACT_READINESS_REPORT.json).

### 23. Backup/restore có đạt không?
**Đạt ở mức cục bộ (`PASS`)**, đã kiểm xác qua cả `manage_model_artifacts.py --verify-backup-restore` (khôi phục ra thư mục tạm, đối chiếu SHA-256 4 mô hình chính `AxoV9`, `AxoV7`, `V5`, `V3_S1`, smoke Model 1 & rollback V7↔V9, loader Model 2 V5 & fail-closed V3_S1, không sửa bản gốc), 5 fault drills, và drill khởi động lại / tạo lại container Docker `--network none` (`wt3-p13-backend:model1`, `ensure_local_slm_provisioned` offline + `V5.score` PASS cả 3 vòng initial / `restart` / `recreate`, `0` container sót).

### 24. External backup đã thực sự được cấu hình chưa?
**Chưa (`EXTERNAL_BACKUP_NOT_CONFIGURED`).** Hiện hệ thống chưa có đích sao lưu ngoài máy chủ / object store độc lập do Owner cung cấp; mọi bài test backup/restore chỉ chứng minh quy trình xuất/nhập và xác minh checksum cục bộ, chưa tính là sao lưu thảm họa ngoài host.

### 25. AXO có thể chạy sau provisioning mà không cần Internet không?
**Có.** Sau khi nạp sẵn cache mô hình/runtime (`%LOCALAPPDATA%/axo-slm` hoặc `/opt/axo-slm` + `/mnt/axo/models` trong Docker), toàn bộ hệ thống (FastAPI backend, llama.cpp `llama-server` CPU, Parser/Kernel/DC/Model 2 V5, frontend tĩnh `dist/`, Playwright Chromium) chạy 100% offline trong container `--network none` và trình duyệt chặn toàn bộ request ngoài (`ext_ai = 0`, `ext_cdn = 0`, `blocked = 0`).

### 26. Còn external CDN dependency nào bắt buộc không?
**Không.** Thẻ Google Fonts `<link>` trong `frontend/index.html` và script tạo báo cáo `scene3d-acceptance-report.mjs` đã được gỡ bỏ; font CSS hiện sử dụng font hệ thống an toàn, WebGL Three.js đóng gói cục bộ trong bundle Vite, và kiểm thử `verify-offline-browser-acceptance.mjs` ghi nhận `external_cdn_calls = 0` trên toàn bộ `88` HTTP requests.

### 27. H-1 độc lập đã được thực hiện chưa?
**Chưa (`EXTERNAL_INDEPENDENT_VALIDATION = NOT_MEASURED`).** Không có tập đánh giá nội bộ nào (`D-144`, `SLM_V9_UNSEEN_40_STRATIFIED`, `Prospective-28`, `Prospective-75`, hay `Full T3` offline) được gắn nhãn thành kiểm định giáo viên độc lập H-1. Giao thức preregistered cho H-1 (blind corpus `>= 60`, 2 grader độc lập, rubric sư phạm 5 tiêu chí R1–R5, kiểm dịch chống rò rỉ train) đã được khóa trong [SCIENTIFIC_REPRODUCIBILITY_REPORT.md](SCIENTIFIC_REPRODUCIBILITY_REPORT.md).

### 28. Candidate 165 có được freeze và Full T3 PASS không?
**Chưa.** Theo đúng `EXECUTION ORDER` (Bước 21 → Bước 22–24), trên `HEAD` vẫn bảo toàn `CACHE_VERSION = "164"` và `EVALUATION_CANDIDATE.json` Candidate 164 chưa chỉnh sửa cho tới khi Owner quyết định lựa chọn Model 2 tại Bước 21. Chỉ sau quyết định đó, Bước 22–24 mới cấu hình mặc định, bump `CACHE_VERSION = "165"`, archive 164 → freeze Candidate 165 và chạy Final Full T3 trên sản phẩm đóng băng cuối cùng.

### 29. Những publication blockers nào còn tồn tại?
Dù dải thay đổi chiến dịch `--range 6da4aeb10..HEAD` hoàn toàn sạch (**`0` vi phạm, `verdict = PASS`**), toàn bộ nhánh vẫn **BLOCKED** ở `--head` (`336` dòng pending exception) và `--range main..HEAD` (`241` dòng vi phạm / `240` pending exception) do **`39` mục `PENDING_OWNER_DECISION`** trong `publication_exceptions.json` (`29` false positive traceback, `9` synthetic test credential gồm `backend/tests/test_curved_acceptance_manifest.py`, `1` `UNKNOWN_REQUIRES_OWNER` là `backend/.env.example` đã khớp `False` với `.env` thật) và blob lịch sử `32ee88c2...` (đã vá sạch trên `HEAD` nhưng còn trong commit lịch sử tiền baseline). Chi tiết trong [PUBLICATION_OWNER_DECISION_PACKAGE.md](PUBLICATION_OWNER_DECISION_PACKAGE.md).

### 30. Cần owner phê duyệt những gì trước merge, push và production?
Trước khi đi tiếp, Owner cần quyết định theo từng bước độc lập:
1. **Ngay tại Bước 21 (mở khóa Bước 22–25):** Chọn mặc định cho Candidate 165 là **Phương án 1 (`Arm_C_Runtime_Adaptive_V5` làm mặc định)** hay **Phương án 2 (giữ `M0 = off` làm mặc định, Model 2 V5 là opt-in)** trước khi freeze Candidate 165 và chạy Final Full T3.
2. **Trước Publication / Push:** Phê duyệt hoặc xử lý `39` ngoại lệ lịch sử đang chờ trong `publication_exceptions.json` (gồm `backend/.env.example` và `test_curved_acceptance_manifest.py`) và quyết định hướng xử lý (`HISTORY_ONLY` exception hay rewrite có ủy quyền trước push công khai) cho blob lịch sử `32ee88c2...`.
3. **Trước Production Release:** Cấu hình đích sao lưu ngoài host (`external backup target`), đảm bảo runtime Linux ảnh sản phẩm có `libgomp1`, hoàn tất Final Full T3 trên Candidate 165 đã đóng băng, cân nhắc thực hiện đánh giá H-1 độc lập cho tuyên bố sư phạm, và cấp lệnh merge `main` / push / deploy riêng biệt.
