# FINAL_TECHNICAL_REPORT — Model 1 Evidence Integrity, Full Regression Recovery & Independent Acceptance Preparation

**Run ID:** `model1-evidence-integrity-regression-recovery`  
**Worktree / Branch:** `D:\Documents\projects\algo-sim\.superpowers\worktrees\model1-text-capability-performance` (`feat/model1-text-capability-performance` @ `a4fd6fb026539c973b150c2b7fb7437593074493`, base `main = 08b40cc3cff9c2a66adec60dfa0b5b3808f82a62`)  
**Product Fingerprint:** `measured_system_tree_hash = 378be3b7766eb656f4d9ca64cf17724ded1e71d2799f6b9a0668dc27cbcd604f` (`127` files) · `model1_semantic_fingerprint = 9074c5babeb6206cfbd7dc642eacf33b5680a00e70614c4acc85be4ccd3517cf`  
**Model 1 / Runtime:** `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (`396,704,736` B, SHA-256 `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35`) + `llama.cpp b12470` (`ALLOW_LIVE_AI=0`, `external_ai_calls=0`, `CACHE_VERSION=158`, `HYBRID_ROUTE_MODE=live`)

---

## Phán Quyết Cuối Cùng — Trả Lời 12 Câu Hỏi Bắt Buộc (§13)

### 1. Benchmark cũ có chạy đúng AxoV9 không?
**Có — toàn bộ suy luận thực tế trong benchmark cũ (`model1-independent-acceptance`) ĐÃ chạy trên đúng `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (`73f1484b...`, `396,704,736` bytes).** Bằng chứng: script đo truyền tường minh `model_key="v9"`; log `llama-server-qwen3-0.6b-axo-v9-q4_k_m-5064.log` và `-14848.log` ghi rõ `loading model '...\Qwen3-0.6B-AxoV9-Q4_K_M.gguf'`; và probe `/health` trực tiếp ghi `"active_model_key": "qwen3-0.6b-axo-v9-q4_k_m"`. Chi tiết tại [`MODEL_IDENTITY_FORENSIC_AUDIT.json`](MODEL_IDENTITY_FORENSIC_AUDIT.json).

### 2. Nguyên nhân khác nhau của hai SHA-256 là gì?
Là **lỗi tuần tự hóa metadata sau khi tắt server (`POST_SHUTDOWN_METADATA_SERIALIZATION_BUG`)**: ở cuối script benchmark trước, sau khi gọi `shutdown_global_local_slm_runtimes()`, phần ghi block `measurement_environment` gọi `ensure_local_slm_provisioned(allow_download=False)` với **`model_key=None`**, khiến hàm phân giải về `DEFAULT_LOCAL_SLM_MODEL_KEY = "qwen3-0.6b-q4_k_m"` (`ac2d9771...`, `396,705,472` B, bản base được giữ cho các test lịch sử `/5`–`/8`), trong khi `LocalSlmRuntime.status()` cũng xoá trắng `active_model_key` sau `shutdown()` và chưa lưu `model_path` / `model_size_bytes` / `server_log_path`. Đã sửa tận gốc trong `local_slm_runtime.py` (`loaded_model_identity()`, trường mới trên `LocalSlmInferenceResult`), `local_slm_extractor.py`, và `run_model1_independent_acceptance.py` (`verify_runtime_model_identity`), kèm regression test `test_p0_runtime_loaded_model_identity_and_mismatch_fail_closed` (`PASS`).

### 3. Có cần chạy lại benchmark không?
**Có — dù suy luận cũ là `AxoV9`, quy trình kiểm toán yêu cầu một bộ đo mới sạch tuyệt đối, có log `llama-server` + SHA-256 kiểm chứng trực tiếp trên từng chặng.** Đã chạy mới hoàn toàn không tranh chấp CPU tại [`BENCHMARK_REVALIDATION.json`](BENCHMARK_REVALIDATION.json) (lưu đủ cả raw rows + run config + p50/p95/p99): Det warm uncached `p50/p95 = 29.42 / 39.51 ms`, Det cached `26.05 / 39.82 ms`, SLM `6T` warm uncached (`n=24`) `p50/p95 = 4,697.13 / 6,594.77 ms` (`23.25 tok/s`, Python overhead chỉ `12.86 ms`), SLM cached `3.04 ms`, Peak Combined RSS `973.69 MiB`, `0` timeout khi `c=4` burst across `4T/6T/8T`, và tối ưu stat-sig fingerprint cache nhanh hơn `15.1x` (`0.42` vs `6.34 ms`) mà vẫn phát hiện sửa đổi ngay lập tức.

### 4. Đã xử lý nguyên nhân sáu timeout Frontend chưa?
**Đã xử lý tận gốc.** Cả 6 ca (`axo-runtime-recovery.test.tsx:126` [20s -> 45s] với `esbuild` + Playwright Chromium SwiftShader; và 5 bài quét đa cảnh Three.js đồng bộ `1.2s–3.5s` cô lập / `7.5s–9.3s` khi chạy 2 worker trong `axo-continuous-construction-invariants.test.tsx:140`, `axo-cross-family-scene3d-acceptance.test.tsx:370,383,830`, `step-continuity-and-scene-invariants.test.tsx:255` [5s -> 20s]) đều là tranh chấp CPU 2 worker (`maxWorkers: 2`), không rò rỉ handle (`await browser.close()` nằm trong `finally`). Sau sửa có mục tiêu (giữ nguyên mặc định `5,000 ms` cho ~`2,296` test còn lại): Run A (4 file): **`36/36 PASS (12.64s)`**; Full Vitest #1: **`189/189` files, `2,302/2,302 PASS (143.25s)`**; Full Vitest #2: **`189/189` files, `2,302/2,302 PASS (134.36s)`**; và **ngay trong Fresh Full T3: `189/189` files, `2,302/2,302 PASS (110.3s)`**.

### 5. Full T3 có PASS thực sự không?
**KHÔNG — giữ nhãn trung thực `FULL_T3_NOT_PASSED` (`FULL_PRODUCT_GATE_FAIL`, `1,525.5s`).** Trong Fresh Full T3 (`ALLOW_LIVE_AI=0`, SHA-256 log `7e39455d...`), toàn bộ Frontend Vitest (`189/189` / `2,302/2,302` PASS), Typecheck+Build (`10.7s` PASS), Demo Replay (`0.7s` PASS), và Crash-Surface (`6/6 PASS`) đều XANH, và Backend đạt `15,237 passed` với **`0` lỗi chức năng**, nhưng **13 test quản trị** vẫn đỏ như dự kiến: `12` test là `BLOCKED_PENDING_COORDINATED_FREEZE` (lệch `MEASURED_SYSTEM_PATHS` so với bản đóng băng `/20` `4978ac01f`) và `1` test `test_cat16` kiểm tra working tree sạch (`BLOCKED_PENDING_CLEAN_COMMIT`). Chi tiết trong [`FULL_T3_ROOT_CAUSE_REPORT.md`](FULL_T3_ROOT_CAUSE_REPORT.md).

### 6. Grounding và Source Gate có còn an toàn không?
**Có — giữ nguyên 100% bất biến an toàn (`0` wrong-served, `0` bịa số đo, `100%` từ chối âm).** Toàn bộ `19` bộ kiểm định miền & grounding (`633/633 PASS`), kiểm tra `freeze_evaluation_candidate --verify-historical` (`PASS`), `lock_cache_identity --verify` (`PASS`), và `check_publication_safety` (`0` violations) đều XANH. Không sửa `registry.py` (Source Gate), `planner.py`, hay `engine.py`.

### 7. SLM có tạo lợi ích thực tế vượt Normalizer + Parser không?
**Có trên ca tự do/khó khi Parser+v3 bó tay, nhưng phần lớn trường hợp chuẩn hiện đã được Arm B giải tất định.** Trên Holdout-7 (`58+22`), Arm B (`Normalizer v3 + Parser`) đạt `55/58`, còn **Arm D (`Full Local` với `AxoV9`) đạt `57/58` (+2 ca thuần nhờ SLM: `G06`, `G08`), và Arm C (`Isolated SLM AxoV9`) đạt `56/58`** với `0` wrong-served. Trên `Generalization-30` (`20+10`), Arm B đã đạt `20/20`, Arm C đạt `19/20`, Arm D đạt `20/20` (`slm_marginal_gain = 0`). Trên tổng `110` ca (`Holdout-7 + Gen-30`), tần suất leo thang lên SLM là `14/110 (12.73%)` (`3/78 = 3.85%` dương, `11/32 = 34.38%` âm). Vì vậy, lợi ích ròng của SLM trên tập *thật sự ngoài khả năng Arm B* chỉ có thể kết luận dứt khoát trên bộ đề mù độc lập `N=120-160`.

### 8. Có dữ liệu độc lập mới chưa?
**Chưa — giữ trạng thái `BLOCKED_MISSING_INDEPENDENT_DATASET` (`PROSPECTIVE_ACCEPTANCE = NOT_MEASURED`, `EXTERNAL_INDEPENDENCE = NOT_MEASURED`).** Agent từ chối tự bịa đề thi; đã hoàn thiện & kiểm thử đủ 5 lệnh trong `run_model1_independent_acceptance.py` (gồm chặn fail-closed `--require-external-independent` exit 1 trên tập nội bộ), tài liệu hướng dẫn người đánh giá/giáo viên chuẩn bị `120–160` ca qua 10 tầng, phân tích tại sao `E2E 85%` không đủ chứng minh tương đương Gemini, và thiết kế giao thức đối chứng bắt cặp `Gemini vs AxoV9` (`0` live Gemini calls) tại [`INDEPENDENT_ACCEPTANCE_READINESS.json`](INDEPENDENT_ACCEPTANCE_READINESS.json).

### 9. Model 1 đã đủ điều kiện thay Gemini ở phạm vi văn bản chưa?
**CHƯA — quyết định dứt khoát là `NO-GO` (`PRODUCTION_REPLACEMENT_READINESS = NO-GO`).** Giữ nguyên `LOCAL_TEXT_MODEL1_VERIFIED = false`, `FULL_GEMINI_ROLE_REPLACEMENT_VERIFIED = false`, và `HYBRID_ROUTE_MODE = live`.

### 10. Những điều kiện nào vẫn chặn production?
Sáu rào chắn rõ ràng: (1) `BLOCKED_MISSING_INDEPENDENT_DATASET` (`N=120–160` đề độc lập ngoài nhóm + oracle độc lập); (2) `PENDING_THRESHOLD_APPROVAL` & chưa chạy đối chứng bắt cặp `Gemini vs AxoV9`; (3) `BLOCKED_PENDING_COORDINATED_FREEZE` (`Full T3` còn `13` guard đóng băng/clean-tree); (4) `PHYSICAL_LOW_END_NOT_MEASURED` (máy thật `4 GiB` / `8 GiB` Windows); (5) `PHYSICAL_LINUX_NOT_MEASURED` (chưa chạy `llama-server` Linux thật / Docker daemon đang tắt); (6) `BLOCKED_LIVE_CAPTURE_APPROVAL` (cho Gemini `L4`/`L5` Proposal P2).

### 11. Tích hợp Session 1 với Session 2 hiện an toàn đến mức nào?
**Rất an toàn ở cấp mã nguồn (`0` xung đột code), sẵn sàng cho đợt tích hợp có điều phối.** Đã đối soát lại nhánh Session 2 `feat/dynamic-construction-planner-model2` tại HEAD mới nhất **`f1ef150bb`** (`+2` commit sau `bf48cbe8a`): **`0` file shared contract sửa đổi, `0` file Model 1 backend bị đụng, `0` file frontend chồng lấn** (Session 2 sửa `SimulationWorkspace.tsx` được Model 1 giữ nguyên byte; Model 1 chỉ chỉnh 4 `.test.tsx` không đụng Session 2). Chỉ có 5 canonical docs cần gộp tuần tự, sau đó mới mở khóa P1/P2/P3 + Session 2 `adapter4_route.py`, bump `CACHE_VERSION` một lần, lock cache, và chạy một lần `--freeze` chung ([`SHARED_CONTRACT_COORDINATION.md`](SHARED_CONTRACT_COORDINATION.md)).

### 12. Cần chủ sở hữu phê duyệt những gì trước bước tiếp theo?
1. Cung cấp / nghiệm thu bộ đề độc lập bên ngoài (`120–160` ca, `author_role ∈ {teacher, student, external_auditor}`, oracle độc lập).
2. Phê duyệt bộ ngưỡng nghiệm thu & giao thức đối chứng bắt cặp Gemini (`PENDING_THRESHOLD_APPROVAL`), cùng ngân sách live Gemini tối thiểu cho paired benchmark & P2 (`BLOCKED_LIVE_CAPTURE_APPROVAL`).
3. Phê duyệt trình tự commit/merge Session 1 (`feat/model1-text-capability-performance`) + Session 2 (`feat/dynamic-construction-planner-model2`), áp dụng P1/P3 + đề xuất Session 2, bump `CACHE_VERSION`, và chạy `--freeze` chung để mở khoá `FULL_PRODUCT_GATE_PASS`.
4. Xác nhận kế hoạch đo trên phần cứng mục tiêu (`4 GiB`/`8 GiB` Windows + môi trường Linux/Docker chạy thật).
