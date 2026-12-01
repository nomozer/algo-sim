# AXO Local-Native Architecture Finalization & Learned Construction Policy Adoption — Final Master Report (Candidate 165 Finalized)

- **Campaign:** `LOCAL-NATIVE ARCHITECTURE FINALIZATION & LEARNED CONSTRUCTION POLICY ADOPTION`
- **Run ID:** `local-native-finalization-learned-policy-adoption`
- **Worktree / Branch / Baseline:** `.superpowers/worktrees/simulation-intent-slm-recovery` · `feat/axo-coordinated-hybrid-integration` · baseline `6da4aeb10` (`rollback-pre-165-6da4aeb10`)
- **External AI Calls / Spend:** `0` Gemini / external AI calls · `\$0.00` (`ALLOW_LIVE_AI = 0`, `GEMINI_API_CALLS = 0`)
- **Candidate 165 Freeze & Step 21 Status:** **Owner Approved Step 21 Option 1 (`Arm_C_Runtime_Adaptive_V5`)** -> promoted default in Step 22 (`18c13ccb1`), Candidate 164 archived (`215a243e7`), **Candidate 165 frozen (`584548dc0` / `5f6ffdfa7`, `153` files, `f8423d2a749ff48c`, `CACHE_VERSION = "165"`)**, and **Final Full T3 Run #2 PASSED cleanly (`15,843 passed, 0 failed`)** on `e22083487`.

---

## 1. Separated Readiness Flags (Mandatory Contract Separation)

| Readiness Flag | Status | Verified Basis & Scope Boundaries |
|---|---|---|
| `GEMINI_RUNTIME_REMOVAL_COMPLETE` | **YES** | `backend/app/ai/gemini.py` deleted; `0` Gemini SDK packages in `backend/requirements.txt` and `axo-backend-c165:prod`; `0` Google API URLs or active key reads in `backend/app/`; legacy modes (`live`, `local-first`, `local-shadow`, `off`) fail closed HTTP `503 INVALID_HYBRID_ROUTE_MODE`. |
| `LOCAL_NATIVE_ENGINEERING_READY` | **YES** | Candidate 165 frozen cleanly (`584548dc0`/`5f6ffdfa7`), Final Full T3 Run #2 PASS (`15,843 passed, 0 failed` after disclosing & fixing `6` test/docs-sync items from Run #1 `15,837/6` with `0` product diffs), Vitest `198/198 (2,337/2,337)`, build `5.61s`, Playwright offline E2E `19/19 PASS` (`ext_cdn=0`), `5/5+1/1` demo, `manage_model_artifacts --verify-backup-restore PASS`, and un-overridden Profile B PASS on Windows and `4c/4g --network none` Linux Docker (`axo-backend-c165:model1` with `libgomp1`). |
| `MODEL2_V5_SELECTIVE_ADOPTION_READY` | **PROMOTED_DEFAULT_IN_CANDIDATE_165** | `MODEL2_V5_FULL_ADOPTION_READY = NO` (`Arm_B_V5_Full` incurred `+37.1%` full-bundle p95 latency). Following Step 21 Owner Approval of Option 1, **`Arm_C_Runtime_Adaptive_V5`** (`AXO_MODEL2_ADVISOR_MODE="trained_policy"`, V5 `bd190eae…`, `first_plan_only=1`, `stall_expansions=24`, `share_operator_results=1`) is promoted default on Candidate 165 with instant `"off"` rollback and automatic `M0` fallback. Verified `14` wins / `58` ties / `0` losses (`sign_p=0.000122`, `fp_exp_mean -32.7%`, `full_p95 +4.0%`), `41/41` multi-plan preservation, `100%` answer invariance, and un-overridden HTTP Profile B PASS. |
| `SCIENTIFIC_REPRODUCIBILITY_READY` | **INTERNAL = YES · EXTERNAL H-1 = NOT_MEASURED** | Method formalized in 16 components (`SCIENTIFIC_CONSTRUCTION_METHOD_SPEC.md`), `12` machine-executed 19-field traces + Integrated Gradients (`m=32`) verified (`100%` L0–L4), exact SHA-256 locks recorded; **`EXTERNAL_INDEPENDENT_VALIDATION = NOT_MEASURED`** (H-1 protocol locked awaiting external educators). |
| `PUBLICATION_READY` | **BLOCKED** | Campaign diff (`--range 6da4aeb10..HEAD`) has **`0` violations (`PASS`)**, while `--head` (`336` pending exception lines), `--range main..HEAD`, and `--range origin/main..HEAD` (`241` violation lines / `240` pending exception lines) remain **BLOCKED** pending Owner disposition of `39` `PENDING_OWNER_DECISION` items in `publication_exceptions.json` (`17` `OWNER_APPROVED_ON_ORIGIN_MAIN`, `10` `PENDING_ON_ORIGIN_MAIN` incl. `backend/.env.example`, `12` `BRANCH_ONLY`) and historical blob `32ee88c2...`. |
| `PRODUCTION_RELEASE_READY` | **BLOCKED** | Engineering & Candidate 165 gates pass, but production/remote release stays **BLOCKED** pending: (1) Owner publication blocker resolution (`39` exceptions + `32ee88c2`), (2) external off-host backup configuration (`EXTERNAL_BACKUP_NOT_CONFIGURED`), (3) independent H-1 validation planning for pedagogical claims, and (4) explicit separate Owner authorization to merge `main`, push, and deploy. |

---

## 2. Separated Evaluation Denominators (Zero Conflation)

| Suite | Scope / Role | Verified Metrics |
|---|---|---|
| `D-144` | Legacy NLU understanding regression (`100` pos + `44` neg) | Tier 1 `77/100`, Tier 2 `98/100`, Tier 3 (`+AxoV9`, `16` SLM calls) **`100/100`**, Neg **`44/44`**, `0` wrong-served, `p95=1958.48 ms` |
| `lfa_nf_12` | Legacy SLM-needed natural wording slice (`12` pos) | Tier 1 `6/12`, Tier 2 `12/12`, Tier 3 **`12/12`**, `0` wrong-served |
| `SLM_V9_UNSEEN_40_STRATIFIED` | Stratified `30` pos + `10` neg from `SLM_V9_UNSEEN_150` (raw legacy `Unseen-40` prompts marked `NOT_RECOVERABLE_FROM_REPO`) | Tier 1 `19/30`, Tier 2 `23/30`, Tier 3 (`13` SLM calls) **`30/30`**, Neg **`10/10`**, `0` wrong-served, `p95=4585.64 ms` |
| `Prospective-28` | Fresh internal NLU prospective (`20` pos + `8` neg) | Tier 1 `11/20`, Tier 2 `20/20`, Tier 3 (`2` SLM calls) **`20/20`**, Neg **`8/8`**, `0` wrong-served, `p95=2879.76 ms` |
| `Prospective-75` (`max_plans=3`) | Preregistered construction suite (`15` categories × `5`, `0` overlap w/ V5 splits & S2) | `Arm A (M0)`: `72/75`, `fp_exp_mean=6.375`, `full_p95=200.458 ms`, `41/41` multi-plan.<br>`Arm B (V5 Full)`: `73/75`, `14` wins/`58` ties/`0` losses, `fp_exp_mean=5.685`, `full_p95=274.828 ms` (`+37.1%`).<br>**`Arm C (Adaptive V5 — Candidate 165 Default)`**: **`72/75`**, `14` wins/`58` ties/`0` losses (`sign_p=0.000122`), **`fp_exp_mean=4.292` (`-32.7%`)**, `full_p95=208.532 ms` (`+4.0%`), **`41/41` multi-plan**, `100%` answer invariant. Unsolved (3): `P75_23_int_mid_sq`, `P75_34_proj_cuboid_foot`, `P75_47_mg_rtri` |
| `S2_48` | Session 2 construction suite (`34` pos + `14` neg) | `Arm A/B/C`: `34/34` pos, `14/14` neg, `14/14` multi-plan preserved (`Arm C` `7` wins/`27` ties/`0` losses, `sign_p=0.015625`), `0` wrong-served |
| `Bridged_D144_DC_and_LFA12` | End-to-end text -> bridge -> DC (`63` eligible; `26` pre-planner bridge skips) | `Arm A/B/C`: `50/63` solved (`13` unsolved: `ln_057..ln_063` `MISSING_PRECONDITION` + `lfa_nf_04..09` curved solids), `15/15` multi-plan preserved, `50/50` exact invariance, `0` wrong-served |
| `V5 Historical Audit` | Internal splits `dev` + `frozen_internal_holdout` + `structural_holdout` (`424`) | `M0` `387/424` (`105/108` + `109/120` + `173/196`), `V5` `394/424` (`107/108` + `111/120` + `176/196`), `30` unsolved classified |
| `Runtime Profile B (Pre-Freeze Phase I + Post-Freeze Candidate 165 Default)` | HTTP `uvicorn` (`n=32` Parser+DC, `n=30` SLM+DC) | **Pre-freeze Phase I:** Win M0 `514.65/5666.93 ms`, Win V5 `599.19/8594.23 ms`; Linux M0 `742.45/7474.06 ms`, Linux V5 `624.84/7148.91 ms`.<br>**Post-freeze Candidate 165 Un-overridden Default:** Win `586.44 ms` (`p50=159.05`) / **`5646.93 ms`** (`p50=5070.98`, both Phase I `8594.23 ms` & post-freeze `5646.93 ms` disclosed); Linux `axo-backend-c165:model1` (`4c/4g --network none`, `libgomp1 14.2.0-19`, `0` Gemini SDK): **`589.72 ms`** (`p50=164.95`) / **`6872.83 ms`** (`p50=6118.21`, `cgroup=1323.8 MiB`) |
| `Final Full T3 (Candidate 165)` | Frozen `584548dc0` / `5f6ffdfa7`, `0` product diffs | Backend Run #1 (`7ffcbaa9e` disclosed): `15,837 passed / 6 failed` (`5` pre-`f00231a4a` legacy tests + `1` `CURRENT_STATE` `165` pin, `0` product defects). **Run #2 (`e22083487`, clean tree):** **`15,843 passed / 0 failed` (`2245.18s`)**. Frontend Vitest: **`198/198 (2,337/2,337)` (`142.53s`)**, `npm run build` `5.61s`, Playwright **`19/19 PASS`** (`0` console errors before intentional 503 flows 16 & 19), Demo **`5/5+1/1`**, Artifact drill **`PASS`** |

---

## 3. Completion Contract — Explicit Answers to All 30 Questions

### 1. Gemini đã bị loại bỏ khỏi active runtime hoàn toàn chưa?
**Có.** `backend/app/ai/gemini.py` đã bị xóa hoàn toàn; các thành phần độc lập provider đã được tách sạch sang `backend/app/ai/skill_loader.py` và `backend/app/ai/api_budget.py`. Quét AST và mã nguồn toàn bộ `backend/app/` lẫn ảnh Docker sản phẩm (`axo-backend-c165:prod`, `axo-backend-c165:model1`) cho `0` import `gemini`, `0` gói SDK Gemini, `0` URL `generativelanguage.googleapis.com` và `0` đọc khóa `GEMINI_API_KEY` trong luồng chạy chính. Xem [GEMINI_RUNTIME_REMOVAL_REPORT.md](GEMINI_RUNTIME_REMOVAL_REPORT.md).

### 2. Còn SDK, client, transport hoặc cloud route nào có khả năng gọi Gemini không?
**Không.** `backend/requirements.txt` có `0` gói Gemini SDK; `backend/app/ai/function_calling.py` đã xóa `live_transport` và `ProviderHTTPError`; `backend/app/ai/hybrid_offline.py` đã xóa `_live_provider_transport`, `resolve_hybrid_gemini_model`, `LiveHybridRun`, `LocalFirstHybridRun`, `LocalShadowHybridRun`; `adaptive_input_router.py` và `image_extraction.py` không còn nhánh gọi cloud transport (`GEMINI_API_CALLS = 0`).

### 3. AXO có chạy được khi không có Gemini SDK và API key không?
**Có.** Cả backend Python (`local-only-scoped` mặc định, `ALLOW_LIVE_AI=0`, `GEMINI_API_KEY=""`), production build frontend (`5.61s`), Linux Docker `--cpus=4 --memory=4g --network none` (`axo-backend-c165:prod` & `axo-backend-c165:model1` build sạch `--no-cache` cài đủ `libgomp1 14.2.0-19`, `35` pip package, `0` Gemini SDK), và Playwright offline E2E sau đóng băng (`19/19` luồng PASS, `88` requests, `ext_cdn=0`, `ext_ai=0`) đều vận hành đầy đủ không cần Gemini SDK hay API key.

### 4. Cấu hình legacy live được xử lý như thế nào?
**Fail-closed HTTP `503`.** Chỉ các chế độ local/offline (`staging-replay`, `local-slm`, `offline-lab`, `local-only-scoped`, `local-only-general`) còn hợp lệ, với mặc định là `local-only-scoped`. Bất kỳ cấu hình `HYBRID_ROUTE_MODE` bằng `live`, `local-first`, `local-shadow`, `off` hoặc giá trị không nhận diện đều bị từ chối fail-closed với HTTP `503` (`Cache-Control: no-store`, `reason_code = "INVALID_HYBRID_ROUTE_MODE"`, `failure_kind = "INFRASTRUCTURE_FAILURE"`). Xem [LOCAL_NATIVE_ARCHITECTURE_SPEC.md](LOCAL_NATIVE_ARCHITECTURE_SPEC.md).

### 5. Chức năng đọc ảnh chưa có OCR được xử lý ra sao?
**Fail-closed minh bạch (`503 LOCAL_ONLY_CLOUD_VISION_DISABLED`), không bịa dữ kiện hay gửi ảnh ra ngoài.** `POST /api/image/extract`, `POST /api/input/prepare` trên ảnh hoặc PDF scan khi chưa gắn `LocalImageOcrBoundary`, và `ingest_to_text("image", ...)` đều từ chối cục bộ fail-closed với mã lỗi rõ ràng; lỗi `AccountRole("admin")` trước đó trong `main._cong_luot_thu` cũng đã được sửa. Đã kiểm chứng ở `Flow 19` trong [OFFLINE_BROWSER_ACCEPTANCE.json](OFFLINE_BROWSER_ACCEPTANCE.json) (đồng thời giải thích rõ `3` console error HTTP 503 trong `OFFLINE_BROWSER_ACCEPTANCE.json` đều đến từ các bước test âm tính cố ý ở Flow 16 và Flow 19; `console_errors_before_expected_503_flows = 0`).

### 6. PDF text và DOCX còn hoạt động không?
**Có.** `unified_input.py` vẫn trích xuất tất định offline `100%` văn bản PDF (`pymupdf`) và DOCX+OMML (`python-docx` + `lxml`) với `0` lệnh gọi mạng (`vlm_calls = 0`), đạt `6 passed` trên unit/integration và HTTP `200` ở Flow 17–18 trên trình duyệt offline Candidate 165.

### 7. Model 1 AxoV9 có giữ nguyên weights không?
**Có.** File GGUF `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (`396,704,736` bytes, SHA-256 `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35`) và rollback `Qwen3-0.6B-AxoV7-Q4_K_M.gguf` (`36e784d135627225e0b9c11b097c9a36222ee1e0e3f6f1d6116cc3060ac5e148`) được giữ nguyên vẹn từng byte; `manage_model_artifacts.py --verify-backup-restore` sau khi thúc đẩy mặc định V5 vẫn xác nhận `originals_modified = false`.

### 8. Ba lỗi hiểu đề còn tồn tại đã được phân loại và xử lý chưa?
**Đã phân loại và xử lý xong (`0` residual failure trên `D-144`).** Cả 3 case tồn đọng từ Candidate 163 (`ln_064 = 144a³`, `ln_082 = 2a√3`, `ln_094 = 32a³`), cùng `ln_099` và `ln_098`, đều đã PASS ở Tier 3, đưa `D-144` lên **`100/100` positive + `44/44` negative + `0` wrong-served**. Xem [LOCAL_MODEL1_QUALITY_REPORT.json](LOCAL_MODEL1_QUALITY_REPORT.json).

### 9. Có bằng chứng cần fine-tune Model 1 mới không?
**Không.** `D-144` `100/100`, `lfa_nf_12` `12/12`, `SLM_V9_UNSEEN_40_STRATIFIED` `30/30`, `Prospective-28` `20/20`, `0` wrong-served: giữ nguyên `AxoV9`.

### 10. Model 2 V5 có thực sự được gọi trong Planner không?
**Có.** Trên cấu hình mặc định không ghi đè Candidate 165 (`Arm_C_Runtime_Adaptive_V5`), `AXO_MODEL2_ADVISOR_MODE="trained_policy"` nạp `axo-construction-policy-v5.json` (`bd190eae…`): `flow_02` E2E xác nhận `loaded=true, policy_calls=2, SWITCH_TO_M0_AFTER_FIRST_PLAN`; kiểm HTTP mặc định không ghi đè đạt `32/32` ca Parser+DC gọi thật (`64` policy calls trên cả Windows & Linux Docker).

### 11. Model 2 V5 học được những năng lực gì?
Model 2 `V5` (`axo-construction-policy@v5`, MLP `hidden=16`, `tanh`, `86` đặc trưng, `1,409` tham số) học được xếp hạng ưu tiên hành động theo **ngữ cảnh mục tiêu + quan hệ nhân chứng + phân số toán hạng trùng mục tiêu** (`424` bài lịch sử `387 -> 394/424`; `Prospective-75` first-plan `14/58/0`, `sign_p=0.000122`, Integrated Gradients `m=32` trên `12` trace — độ nhạy cục bộ hàm điểm, không phải bằng chứng nhân quả).

### 12. Model 2 ảnh hưởng thế nào đến lựa chọn và tổ hợp phép dựng?
Policy cộng chi phí định hướng $-\beta \log p_\theta(a_i \mid s)$ ($\beta = 0.5$) vào min-heap best-first, giảm mở rộng ở các bài khoảng cách/đa mục tiêu/hình chiếu (`P75_06_skew_cuboid`: `12→11`, `P75_46_mg_cuboid`: `142→121`, `P75_72_po_foot_b1_rect`: `10→9`) mà không sửa điều kiện tiên quyết hay tự kết luận toán học.

### 13. Model 2 có bảo toàn đầy đủ các phương án dựng hợp lệ không?
**Có.** Với `max_plans = 3`, bảo toàn **`41/41`** (`Prospective-75`), **`14/14`** (`S2_48`), **`15/15`** (`Bridged_D144_DC_and_LFA12`), `100%` bất biến đáp số chính xác, `0` lỗi multi-plan hoặc Scene3D.

### 14. Model 2 ảnh hưởng thế nào đến first-plan và full-bundle search?
- **First-plan:** `14` thắng / `58` hòa / `0` thua (`sign_p = 0.00012207`), giảm mở rộng trung bình `6.375 -> 4.292` (`-32.7%`).
- **Full-bundle:** `Arm C` chỉ định hướng Plan 1 (`first_plan_only=1`), ngắt về `M0` khi bế tắc `24` bước (`stall_expansions=24`) và dùng chung cache toán tử (`share_operator_results=1`), nên `full_p95` chỉ tăng `+4.0%` (`208.532 ms` vs `200.458 ms`) thay vì `+37.1%` của `Arm B`.

### 15. Model 2 có gây regression hoặc latency overhead đáng kể không?
- **`0` regression toán học:** `lost_vs_m0 = []`, `0` wrong-served, `0` lỗi L0–L4.
- **Latency overhead (công bố minh bạch cả hai phép đo):** Trên `Prospective-75` offline, `Arm C` chỉ `+4.0%`. Trong Phase I HTTP trước đóng băng, Windows Adaptive V5 SLM+DC ghi nhận `p95 = 8594.23 ms` (so với `M0 5666.93 ms` do tải nền CPU); khi đo lại không ghi đè trên cây Candidate 165 cô lập đạt **`5646.93 ms`** trên Windows (`<= 10,000 ms`) và **`6872.83 ms`** trên Linux Docker 4c/4g (`<= 11,000 ms`, `Parser+DC 589.72 ms <= 750 ms`). Cả hai số đo đều nằm trong Profile B đã duyệt.

### 16. Model 2 đủ điều kiện full default, selective default hay opt-in?
**`PROMOTED_DEFAULT_IN_CANDIDATE_165` dưới dạng selective default (`Arm_C_Runtime_Adaptive_V5`)**, **không** đủ điều kiện `FULL_ADOPTION_READY` (`Arm B`). Owner đã phê duyệt Phương án 1 tại Bước 21 và hệ thống đã thúc đẩy `Arm_C_Runtime_Adaptive_V5` thành mặc định nguồn trên Candidate 165 (`18c13ccb1`), kèm M0 fallback tức thì khi thiếu/hỏng artifact, stall `24` hoặc `AXO_MODEL2_ADVISOR_MODE="off"`.

### 17. M0 fallback có còn hoạt động không?
**Có.** Đã xác minh thực tế trên Candidate 165: (i) missing/corrupted SHA-256 fail-closed fallback sang `M0`; (ii) `SWITCH_TO_M0_AFTER_FIRST_PLAN` (`24/32` ca Parser+DC); (iii) `SWITCH_TO_M0_ON_STALL` trực tiếp trên `P75_47_mg_rtri` (`policy_calls=24`, `m0_restart=True`); (iv) rollback tức thì `AXO_MODEL2_ADVISOR_MODE="off"` trên `ln_004` cho `policy_calls=0` và đáp số trùng khớp tuyệt đối (`32/3 a³`).

### 18. Các chuỗi dựng có được kiểm chứng toán học đầy đủ không?
**Có.** Đi qua 3 lớp tường xác minh tất định (`evaluate_goal_if_witnessed`, 5 mức `verify_full_proof_and_scene(..., strict_node_replay=True)` số học chính xác `Fraction`/`Radical`/Gram, và `plans_agree_with_authority`): `0` lỗi L0–L4 trên toàn bộ `Prospective-75`, `S2_48`, `Bridged_D144_DC_and_LFA12`, `116/116` Scene3D và `12/12` execution traces.

### 19. Trình tự bước dựng có quan hệ nhân quả rõ ràng không?
**Có.** Bao đóng phụ thuộc tối thiểu ngược từ `GOAL_WITNESS` + xếp lớp topo bảo toàn điểm gốc (`5/5` cặp kiểm thử nhạy mục tiêu, `116/116` Scene3D `11/11` bất biến). Xem [CONSTRUCTION_STEP_QUALITY_REPORT.json](CONSTRUCTION_STEP_QUALITY_REPORT.json).

### 20. Hệ thống có truy vết được vì sao từng phép dựng được chọn không?
**Có.** Xem [SCIENTIFIC_CONSTRUCTION_METHOD_SPEC.md](SCIENTIFIC_CONSTRUCTION_METHOD_SPEC.md) (16 thành phần hình thức) và [CONSTRUCTION_EXECUTION_TRACES.json](CONSTRUCTION_EXECUTION_TRACES.json) (`12` trace × `19` trường + Integrated Gradients `m=32`).

### 21. Corrective learning lifecycle có hoạt động và tái lập được không?
**Có.** `verified_corrective_lifecycle.py` cô lập (`0.554492 → 0.000701`), từ chối fail-closed fixture 69 chiều, rollback sạch về `V5`, `18/18` pytest PASS, `0` chạm trọng số thật. Xem [VERIFIED_CORRECTIVE_LEARNING_LIFECYCLE.md](VERIFIED_CORRECTIVE_LEARNING_LIFECYCLE.md).

### 22. Trọng số, LoRA adapters và datasets lịch sử có còn nguyên vẹn không?
**Có cho toàn bộ trọng số/adapter/dataset đóng băng; công bố minh bạch 2 thành phần `MISSING`:** `base_hf_local_dir` và `v9_trainer_state` không có trên đĩa cho LoRA resume (inference GGUF bình thường). Xem [MODEL_ARTIFACT_READINESS_REPORT.json](MODEL_ARTIFACT_READINESS_REPORT.json).

### 23. Backup/restore có đạt không?
**Đạt ở mức cục bộ (`PASS`).** `manage_model_artifacts.py --verify-backup-restore` sau nâng cấp Candidate 165 (`982a5601e`) PASS toàn bộ 4 SHA-256, smoke + V7↔V9 rollback, V5 load + score, V3_S1 fail-closed và `originals_modified = false`; đã xác minh thêm drill restart/recreate container Docker `--network none`.

### 24. External backup đã thực sự được cấu hình chưa?
**Chưa (`EXTERNAL_BACKUP_NOT_CONFIGURED`).** Cần Owner cấu hình đích sao lưu ngoài host trước production release.

### 25. AXO có thể chạy sau provisioning mà không cần Internet không?
**Có.** Đã kiểm chứng trên container sạch `--no-cache` `axo-backend-c165:model1` chạy `--cpus=4 --memory=4g --network none` và Playwright offline `19/19 PASS` (`ext_ai = 0`, `ext_cdn = 0`, `blocked = 0`).

### 26. Còn external CDN dependency nào bắt buộc không?
**Không.** Google Fonts `<link>` đã gỡ khỏi `frontend/index.html`; `88/88` browser requests đều là local (`ext_cdn = 0`).

### 27. H-1 độc lập đã được thực hiện chưa?
**Chưa (`EXTERNAL_INDEPENDENT_VALIDATION = NOT_MEASURED`).** Giao thức blind `>= 60` câu hỏi với 2 grader độc lập và rubric R1–R5 nằm trong [SCIENTIFIC_REPRODUCIBILITY_REPORT.md](SCIENTIFIC_REPRODUCIBILITY_REPORT.md).

### 28. Candidate 165 có được freeze và Full T3 PASS không?
**Có.** Sau phê duyệt Bước 21 của Owner: Step 22 (`18c13ccb1`) thúc đẩy `Arm_C_Runtime_Adaptive_V5` và `CACHE_VERSION = "165"`; Candidate 164 được archive (`215a243e7`); **Candidate 165 được đóng băng tại commit `584548dc0` / `5f6ffdfa7` (`153` file sản phẩm `f8423d2a749ff48c`, `cay_lam_viec_sach = true`)** với `lock_cache_identity.py --verify`, `freeze_evaluation_candidate.py --verify`, `--verify-historical`, và archive 164 đều `PASS`. Công bố trung thực: Full Backend `pytest` Run #1 (`7ffcbaa9e`) đạt `15,837 passed / 6 failed` (`5` bài test cũ trước `f00231a4a` chưa cập nhật cùng `1` chốt bảng `CURRENT_STATE.md` `**164** -> **165**`, `0` lỗi mã sản phẩm); sau khi vá sạch test+docs (`982a5601e`, `e22083487`) không đụng mã sản phẩm, **Final Full T3 Run #2 PASS tuyệt đối: `15,843 passed, 0 failed` (`2245.18s`), Vitest `198/198 (2,337/2,337)`, `npm run build` `5.61s`, Playwright `19/19`, Demo `5/5+1/1`, Artifact Drill `PASS`, Windows & Linux Docker `axo-backend-c165:model1` Profile B `PASS`.** *(Ghi chú bàn giao Session 2 hình học ngoài phạm vi thay đổi trọng số/planner của Candidate 165: trên `Bridged_D144_DC_and_LFA12` có `26` ca bị chặn trước planner ở bridge và `13/63` ca unsolved [`ln_057..ln_063` `MISSING_PRECONDITION` + `lfa_nf_04..09` hình nón/trụ/mặt cầu ngoài miền đa diện — đã phục vụ đúng trên Route D], và trên `Prospective-75` có `3` ca unsolved [`P75_23_int_mid_sq`, `P75_34_proj_cuboid_foot`, `P75_47_mg_rtri`].)*

### 29. Những publication blockers nào còn tồn tại?
Dải chiến dịch `--range 6da4aeb10..HEAD` hoàn toàn sạch (**`0` vi phạm, `PASS`**), nhưng `--head` (`336` dòng pending exception), `--range main..HEAD`, và `--range origin/main..HEAD` (`241` dòng vi phạm / `240` pending exception) vẫn **`BLOCKED`** do **`39` mục `PENDING_OWNER_DECISION`** trong `publication_exceptions.json` (`17` mục đã được Owner duyệt trên `origin/main` ở commit `07c7a705c`, `10` pending giống `origin/main` gồm `backend/.env.example` blob `fa87951a8d...` đã sạch trên `HEAD`, `12` log nhánh này) và blob lịch sử `32ee88c2...` (đã vá trên `HEAD` tại `30a8a7eb2`, còn trong commit `11f3e633`). Toàn bộ 39 dòng chi tiết và runbook hậu blocker (`NOT AUTHORIZED`) nằm tại [PUBLICATION_OWNER_DECISION_PACKAGE.md](PUBLICATION_OWNER_DECISION_PACKAGE.md).

### 30. Cần owner phê duyệt những gì trước merge, push và production?
Bước 21 đã xong. Trước khi merge, push hay triển khai production, Owner vẫn cần quyết định riêng:
1. **Publication Blockers (`PUBLICATION_READY = BLOCKED`):** Xử lý `39` mục `PENDING_OWNER_DECISION` trong `publication_exceptions.json` (có thể đối chiếu `17` mục đã duyệt sẵn trên `origin/main`) + quyết định `HISTORY_ONLY` hoặc clean history cho blob `32ee88c2...`.
2. **Merge & Push:** Chỉ sau khi publication blockers được giải quyết và Owner cấp lệnh riêng mới thực hiện `git merge --no-ff` vào `main`, chạy lại cổng sau merge và push theo Mục 5 trong [PUBLICATION_OWNER_DECISION_PACKAGE.md](PUBLICATION_OWNER_DECISION_PACKAGE.md).
3. **Production Ops & Nghiên cứu H-1:** Cấu hình external off-host backup (`EXTERNAL_BACKUP_NOT_CONFIGURED`), triển khai Docker với `libgomp1`, và tổ chức đánh giá độc lập `H-1` nếu muốn khẳng định năng lực sư phạm với người học thực tế.
