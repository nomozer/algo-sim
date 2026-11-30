# FINAL MASTER REPORT — `LOCAL-FIRST CUTOVER COMPLETION & MODEL ARTIFACT CONSOLIDATION`

- **Run ID:** `local-first-cutover-completion`
- **Branch / Worktree:** `feat/axo-coordinated-hybrid-integration` · WT3 (`D:\Documents\projects\algo-sim\.superpowers\worktrees\simulation-intent-slm-recovery`)
- **Base Commit:** `0ce3514a38f1c36048e791fca03ba141345f115d`
- **Trạng thái hiện hành:** **`AWAITING_OWNER_PHASE_K_LIVE_APPROVAL`** (`ALLOW_LIVE_AI=0`, **0** lượt gọi live Gemini trong toàn bộ pha offline; `HYBRID_ROUTE_MODE="live"` và `CACHE_VERSION="162"` được giữ nguyên cho tới khi hoàn tất Phase L live acceptance)

---

## 1. Tóm Tắt Thực Thi & Bằng Chứng Đã Kiểm Chứng (Phases A–J, M, O, P)

1. **Baseline Candidate 162 & Cô lập Session 2 (`BASELINE_162_VERIFICATION.json`, `SESSION2_CONTRACT_HANDOFF.md`):**
   - `freeze_evaluation_candidate.py --verify` & `--verify-historical` **PASS** (`150` tệp, `tree_hash = 3e7b6cd9e08d9fcc...`, commit lịch sử `051da8416`, `CACHE_VERSION = 162`).
   - Toàn bộ thay đổi chỉ nằm trong các module sở hữu của Session 1 (`typed_fact_next_extraction.py`, `local_curved_sphere_lowering.py`, `adaptive_input_router.py`, `hybrid_offline.py`, `cache_identity.lock.json`, scripts & tests liên quan). **0** tệp trùng lặp với nhánh Session 2 (`feat/geometry-capability-expansion`, 492fb758..acd618e4).
   - Giữ nguyên đóng băng `GOAL_TARGET_ALTERNATIVES` và `MathGoalSpec._validate_goal_target` trong `typed_fact_next.py`.

2. **Đóng Kín 21/21 Lỗi Stage 2 Live Offline (`LIVE_FALLBACK_ROOT_CAUSE_MATRIX.json`, `TYPED_FACT_CONTRACT_CLOSURE_REPORT.md`, `LOCAL_FIRST_OFFLINE_ACCEPTANCE.json`):**
   - Khôi phục đủ **20/20** ca `tg_nf_01..20` hoàn toàn cục bộ (`0` gọi Gemini, khớp công thức toán học độc lập) qua `local_curved_sphere_lowering.py` (`local-curved-sphere-lowering/1`).
   - Đóng toàn bộ các mẫu lỗi wire từ Gemini (`INVALID_MATH_GOAL` target toàn khối cong, `BRIDGE_UNSUPPORTED_CURVED` ký hiệu `(N)`/`(T)`/`(S)`, `UNGROUNDED_VALUE` đơn vị `'a'`, và `tg_lp_ip3l04` -> `125√3/6` qua chuẩn hóa `v4` có canh gác `VN05_`) mà không làm hỏng kiểm tra từ chối an toàn (`n.sphere_lateral`, `n.area_unqualified`, `n.wrong_value`, `MISSING_DIMENSION`, `GATE_OUT_OF_SCOPE`).
   - Bảo toàn `prior_local_attempt` (`slm_invoked`, `slm_grounding_envelope`) trong `LocalFirstHybridRun.run`.
   - Bộ kiểm thử offline sau chỉnh sửa mã cuối: **1,996 passed, 0 failed** (`test_local_first_cutover_completion.py` 32/32 + `1,810` contract tests + `154` router/DC/Model 1 tests). Kiểm tra lại gần nhất nhóm lõi + cache + prompt guard: **52 passed in 11.87s**, `lock_cache_identity.py --verify` **PASS**.

3. **Hợp Nhất Vòng Đời Artifact Model 1 & Model 2 (`MODEL_ARTIFACT_INVENTORY.json`, `UNIFIED_MODEL_ARTIFACT_MANIFEST.json`, `MODEL_BACKUP_RESTORE_REPORT.json`, `LINUX_MODEL_PROVISIONING_REPORT.json`, `VPS_MODEL_STORAGE_GUIDE.md`):**
   - Kiểm kê & hợp nhất **32** mục manifest (**4** Model 1 + **28** Model 2 bao gồm đầy đủ **23** chính sách V1–V4) dưới 1 lược đồ chung (`axo-unified-model-manifest/1`), **0** DB migration, **0** thay đổi byte trọng số.
   - Diễn tập Backup / Restore / Rollback không phá hủy (`manage_model_artifacts.py --verify-backup-restore`): **PASS** (SHA-256 `V9` `73f1484b...`, `V7` `36e784d1...`, `v3_s1` `e3a7f42a...` khớp 100%, rollback `V9 -> V7 -> V9` thành công, Model 2 load & score thành công).
   - Kiểm chứng Linux Docker sạch trên `wt3-p13-backend:model1` (`4 vCPU / 4 GiB / --network none / LOCAL_SLM_THREADS=4`, `/opt/axo/storage:ro` + `/opt/axo/storage/logs:rw`): `output_consistency_after_restart_and_recreate = true`, Model 1 `AxoV9`, DC M0, Model 2 `v3_s1`, V7 rollback đều **PASS**, **6/6** kiểm tra lỗi (`MODEL_RUNTIME_UNAVAILABLE`, `MODEL_CHECKSUM_MISMATCH`, `CHECKSUM_MISMATCH`, `CORRUPTED_WEIGHTS`, `INCOMPATIBLE_OPERATOR_CONTRACT`) từ chối đúng, **0** tiến trình rò rỉ, **0** container `wt3-c163-*` còn sót (`polish-backend` và `polish-pg` giữ nguyên). **Lưu ý:** chỉ xác nhận provisioning container cục bộ; triển khai VPS thực tế vẫn là `NOT_DEPLOYED`.

4. **Dynamic Construction M0, Model 2 & Bằng Chứng Khoa Học (`CONSTRUCTION_EXECUTION_TRACES.json`, `CONSTRUCTION_METHOD_EXECUTION_EVIDENCE.md`, `MODEL2_FEATURE_AND_POLICY_SPEC.md`, `SCIENTIFIC_REPRODUCIBILITY_HANDOFF.md`):**
   - Trích xuất trace thực thi thật (`0` gọi Gemini) cho **7** lớp bài toán đại diện và **6** cặp độ nhạy (`P1`–`P6`): `l0_l4_passed=true` **7/7**, `multiplan_validation_valid=true` **7/7**, `FEATURE_DIM = 69` (`23 op + 6 cat + 14 goal + 16 cấu trúc/nhánh + 10 rel`), `operator_contract_hash = dd2bb4efebf760a4`.
   - Trong `P6_m0_vs_model2_ranking`: M0 và Model 2 `v3_s1` (`13` `policy_calls`) cùng mở rộng `34` trạng thái và ra cùng đáp án xác minh `EQUIVALENT` (`a√2`) ⇒ giữ mặc định `AXO_MODEL2_ADVISOR_MODE=off`, bảo toàn nghiên cứu V1–V4 ở chế độ opt-in.

5. **Cổng Xuất Bản & Tiền Đăng Ký Live (`PUBLICATION_OWNER_DECISION_PACKAGE.md`, `LOCAL_FIRST_ACCEPTANCE_PREREGISTRATION.md`, `LOCAL_FIRST_ACCEPTANCE_MANIFEST.json`):**
   - Quét `check_publication_safety.py`: `--range 4154fbff1..HEAD` **PASS (`0` vi phạm)**; toàn bộ file mới/sửa trên WT3 **CLEAN (`0` vi phạm)**. `--head` (`336` vi phạm, `336` `PENDING_OWNER_DECISION`) và `origin/main..HEAD` (`241` vi phạm: `240` `PENDING_OWNER_DECISION` + `1` blob lịch sử `32ee88c2b545aeaba570c755d04ff690fa432d96`) vẫn `BLOCKED` chờ Owner quyết định.
   - Đã khóa `LOCAL_FIRST_ACCEPTANCE_MANIFEST.json` gồm **110** trường hợp trên **8** tầng: tách riêng `20` `exposed_regression_local` (`tg_nf_01..20`) khỏi mẫu số Gemini fallback, và kiểm chứng offline **12/12** `natural_gemini_fallback` (`dropped_local=0`, `dropped_gold=0`) đều buộc phải chuyển sang Gemini ở chế độ local-first đồng thời giải `SERVED` qua hợp đồng `TypedFactNext /2` + khớp công thức toán học độc lập.

---

## 2. Completion Contract — Trả Lời Đầy Đủ 18 Câu Hỏi Bắt Buộc

1. **Vì sao 20 natural fallback cases thất bại?**
   `15/20` gặp `INVALID_MATH_GOAL` (Gemini phát `target=['solid_id=...']` thay vì `['solid=...']` cho mục tiêu `radius`/`lateral_area`/`area` toàn khối cong), `4/20` gặp `BRIDGE_UNSUPPORTED_CURVED` (Gemini phát `notation='()'` trên hình nón/trụ/cầu có tên `(N)`/`(T)`/`(S)`), và `1/20` (`tg_nf_11`) gặp `UNGROUNDED_VALUE` do tước ký hiệu `'a'` khi `length_unit='a'`. Ngoài ra `tg_lp_ip3l04` ở `direct_live_rollback_smoke` thất bại `UNGROUNDED_VALUE` do câu ghép hai mệnh đề nối bằng dấu phẩy.
2. **Những nguyên nhân nào đã được khắc phục?**
   Toàn bộ **21/21** nguyên nhân (`INVALID_MATH_GOAL`, `BRIDGE_UNSUPPORTED_CURVED`, `UNGROUNDED_VALUE` unit `'a'`, `tg_lp_ip3l04` comma-joined clause, cộng thêm bảo toàn `prior_local_attempt`) đã được khắc phục hoàn toàn trong mã thuộc phạm vi Session 1 (`TYPED_FACT_NEXT_SYSTEM_INSTRUCTION`, wire-only repairs `W1`/`W2`/`W3`, `local_curved_sphere_lowering.py`, và `VN05_`-guarded `v4` normalizer).
3. **Bao nhiêu ca có thể xử lý bằng local sau sửa?**
   **20/20** ca `tg_nf_01..20` (`100%`), **10/10** ca `fresh_prospective_local` mới (`100%`), cùng **20/20** `local_parser_positive` và **20/20** `model1_slm_positive` trong bảng nghiệm thu Candidate 162 đều xử lý cục bộ với **0** lượt gọi Gemini.
4. **Bao nhiêu ca vẫn cần Gemini?**
   Các bài toán vẫn thuộc phạm vi hình học hỗ trợ nhưng diễn đạt tự do ngoài mẫu tất định/luật hạ bậc hoặc cấu hình nhiều bước phức tạp (ví dụ lăng trụ đứng tam giác vuông tính khoảng cách đường–mặt / mặt cầu ngoại tiếp / thể tích, hình nón/trụ/cầu khai báo không mở đầu bằng `"Cho ..."` chuẩn của parser, hình chóp đều dùng `height` + mặt cầu nội/ngoại tiếp): đã khóa **12** ca `natural_gemini_fallback` thực sự cần Gemini trong manifest mới + **3** ca `direct_live_rollback_smoke`. Không tuyên bố thay thế hoàn toàn Gemini.
5. **Bao nhiêu ca cần Session 2 mở rộng capability?**
   **0/21** ca lỗi của Stage 2 Live cần Session 2 mở rộng động cơ hình học (tất cả 21 ca đã được `Source Gate + Planner /26 + Registry /33 + Exact Kernel /24` hỗ trợ sẵn). Các bài toán cần bổ sung toán tử hình học/lập kế hoạch động hoặc parser tổng quát mới (ngoài `23` toán tử hiện hành) thuộc phạm vi mở rộng song song của Session 2 (`feat/geometry-capability-expansion`).
6. **Model 1 đã đủ điều kiện làm source default chưa?**
   **Đã đạt đủ toàn bộ điều kiện kỹ thuật offline và Docker Linux**, nhưng **CHƯA chuyển `HYBRID_ROUTE_MODE="local-first"` ở source default** (`backend/app/main.py` vẫn giữ `"live"`). Chỉ thực hiện chuyển default (Phase L) sau khi Owner duyệt Phase K và lượt chạy live thực tế đạt toàn bộ cổng nghiệm thu (`≥ 9/12` `natural_gemini_fallback`, `3/3` `direct_live_rollback_smoke`, `0` `wrong_served`).
7. **Dynamic Construction còn giữ được toàn bộ năng lực đã nghiệm thu không?**
   **Có.** Giữ nguyên mặc định `AXO_DYNAMIC_CONSTRUCTION_MODE=experimental`, `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized`, `AXO_CONSTRUCTION_EXECUTION=process`; **0** tệp trong `backend/app/simulation/construction/` bị sửa; bộ `test_dynamic_construction_runtime.py` nằm trong `154/154` tests PASS và `7/7` lớp đại diện + `6/6` cặp độ nhạy xác minh đầy đủ L0–L4 & Scene3D.
8. **Model 2 V1–V4 có được bảo toàn không?**
   **Có.** Toàn bộ **28** mục Model 2 (bao gồm `23` tệp JSON V1–V4 tại `backend/app/simulation/construction/policy_artifacts/`, dữ liệu `experience_v1..v4`, và dữ liệu đánh giá Needle 3 trong `backend/tmp/`) còn nguyên vẹn byte-for-byte; `axo-construction-policy@v3_s1` (`e3a7f42a...`) giữ ở chế độ opt-in `trained_policy`, mặc định giữ `AXO_MODEL2_ADVISOR_MODE=off`, không tuyên bố Model 2 vượt trội M0.
9. **Model 1 và Model 2 thực tế được lưu ở đâu?**
   - **Model 1 (`GGUF` + `llama.cpp`):** Lưu ngoài Git tại `%LOCALAPPDATA%\axo-slm\` trên Windows (`models/`, `runtime/`, `archives/`, `active_model.json`) và mount cố định vào `/opt/axo/storage/` (`:ro` cho trọng số/runtime/manifest + submount `:rw` cho `logs/`) trên Linux container.
   - **Model 2 (Policy JSON V1–V4):** Tệp nhỏ gọn (`~1.9–26 KB`) lưu theo phiên bản tại `backend/app/simulation/construction/policy_artifacts/` (sản phẩm mặc định opt-in là `axo-construction-policy-v3_s1.json`) cùng dữ liệu huấn luyện/kiểm thử nghiên cứu tại `backend/tmp/`.
10. **Các artifact training và deployment còn đầy đủ không?**
    - **Deployment artifacts:** Đầy đủ **100%** và khớp SHA-256 (Model 1 `Qwen3-0.6B-AxoV9-Q4_K_M.gguf`, `AxoV7`, base `Q4_K_M`, cả 2 archive `llama.cpp b12470` Windows/Linux, và toàn bộ **23** policy JSON của Model 2 V1–V4).
    - **Training artifacts:** Đầy đủ toàn bộ datasets V1–V9 và Model 2 `experience_v1..v4` + LoRA `v9_merged_fp16`/`v7`; tuy nhiên ghi nhận trung thực **2** mục phụ trợ training cục bộ (`adapters/base_hf` và `v9 trainer_state.pt`) ở trạng thái `MISSING` trong [`MODEL_ARTIFACT_INVENTORY.json`](MODEL_ARTIFACT_INVENTORY.json) (không ảnh hưởng suy luận GGUF đã merge).
11. **Backup/restore đã được kiểm chứng chưa?**
    **Đã kiểm chứng PASS** bằng [`manage_model_artifacts.py`](file:///D:/Documents/projects/algo-sim/.superpowers/worktrees/simulation-intent-slm-recovery/backend/scripts/manage_model_artifacts.py) (`--verify-backup-restore`) trên thư mục tạm: sao lưu -> phục hồi -> kiểm SHA-256 (`V9`, `V7`, `v3_s1`) -> suy luận khói Model 1 + diễn tập rollback `V9 -> V7 -> V9` -> nạp & chấm điểm Model 2 -> dọn sạch (`MODEL_BACKUP_RESTORE_REPORT.json`).
12. **Container bị recreate có làm mất model không?**
    **Không.** Thử nghiệm cô lập trên Docker image `wt3-p13-backend:model1` (`4 vCPU / 4 GiB / --network none`) với persistent host mount `/opt/axo/storage:ro` chứng minh cả sau `docker restart` lẫn `docker rm -f` rồi dựng container mới hoàn toàn, toàn bộ trọng số Model 1 (`V9`/`V7`), Model 2 (`v3_s1`) và đầu ra suy luận đều giữ nguyên 100% (`output_consistency_after_restart_and_recreate = true` tại [`LINUX_MODEL_PROVISIONING_REPORT.json`](LINUX_MODEL_PROVISIONING_REPORT.json)).
13. **External backup đã thực sự được cấu hình hay chưa?**
    **Chưa (`EXTERNAL_BACKUP_NOT_CONFIGURED`).** Quy trình xuất/nhập bản sao lưu cục bộ đã kiểm chứng và hướng dẫn đồng bộ S3/`rclone`/VPS volume đã viết tại [`VPS_MODEL_STORAGE_GUIDE.md`](VPS_MODEL_STORAGE_GUIDE.md), nhưng chưa cấu hình kho sao lưu đám mây ngoài máy chủ trong phiên này.
14. **Có thể truy vết vì sao hệ thống lựa chọn từng bước dựng không?**
    **Có.** [`CONSTRUCTION_EXECUTION_TRACES.json`](CONSTRUCTION_EXECUTION_TRACES.json) và [`CONSTRUCTION_METHOD_EXECUTION_EVIDENCE.md`](CONSTRUCTION_METHOD_EXECUTION_EVIDENCE.md) ghi nhận đầy đủ chuỗi nhân quả từng bước (`GoalSpec` → `ExperienceLog` các ứng viên được thử/bị loại → `ConstructionProofGraph` với `dependency_ids`, chứng nhân hình học & bằng chứng L0–L4 → `PresentationStepGraph` → `Scene3D`), cùng bằng chứng độ nhạy mục tiêu (`P1`–`P5`) và so sánh điểm ưu tiên M0 vs Model 2 `v3_s1` (`P6`).
15. **Candidate 162 historical evidence còn nguyên vẹn không?**
    **Còn nguyên vẹn 100%.** `scripts/freeze_evaluation_candidate.py --verify-historical` xác nhận khớp nguyên bản tại commit `051da8416` (`150` tệp, `3e7b6cd9e08d9fcc...`) và toàn bộ báo cáo dưới `docs/evaluation/geometry/runs/production-runtime-default-cutover/` không bị ghi đè.
16. **Candidate 163 có đủ điều kiện freeze không?**
    **Chưa đủ điều kiện freeze tại thời điểm này.** Việc nâng `CACHE_VERSION` lên `163`, chạy `Final Full T3`, và đóng băng Candidate 163 chỉ được thực hiện **sau khi** Owner phê duyệt Phase K và lượt chạy Live Acceptance (Phase L) đạt mọi cổng đề ra.
17. **Những blocker nào còn tồn tại trước merge và push?**
    (1) Chờ Owner phê duyệt và hoàn tất Live Acceptance Phase L + chuyển default / `CACHE_VERSION` + `Final Full T3` + freeze Candidate 163; (2) Cổng xuất bản `check_publication_safety.py` còn `BLOCKED` do `39` mục `PENDING_OWNER_DECISION` trong `publication_exceptions.json` và `1` blob lịch sử `32ee88c2b545aeaba570c755d04ff690fa432d96` (xem [`PUBLICATION_OWNER_DECISION_PACKAGE.md`](PUBLICATION_OWNER_DECISION_PACKAGE.md)); (3) Cần phối hợp hợp nhất sau cùng với nhánh Session 2 (`feat/geometry-capability-expansion`); (4) Triển khai VPS production thật chưa thực hiện (`NOT_DEPLOYED`).
18. **Cần owner phê duyệt những gì?**
    (1) **Phase K Live Budget:** cho phép chạy **đúng 1 lượt** kiểm định live theo [`LOCAL_FIRST_ACCEPTANCE_MANIFEST.json`](LOCAL_FIRST_ACCEPTANCE_MANIFEST.json) trên `gemini-2.5-flash` với trần cứng `20` logical calls, `45` HTTP attempts, trần chi phí `$1.00 USD` (tự dừng `$0.80 USD`); (2) **Phase M Publication Decisions:** quyết định của Owner đối với `39` mục `PENDING_OWNER_DECISION` và blob lịch sử `32ee88c2b545aeaba570c755d04ff690fa432d96`.
