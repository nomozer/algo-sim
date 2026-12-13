# Báo cáo Chiến dịch Final Acceptance Readiness & Security Handoff

- **Run ID:** `final-acceptance-readiness-security-handoff` (`AXO_FINAL_ACCEPTANCE_READINESS_SECURITY_HANDOFF`)
- **Worktree / Nhánh:** `<worktree_sfi>` · `feat/simulation-first-integration`
- **Baseline đầu chiến dịch:** `9ea2a836b41cfd328ceb9d5ef4d343db77a6d6b6`
- **Candidate 167 đóng băng lịch sử:** `27c6bfad7ff474237c5a882a885b6194b8b370d6` (product `6686bf69c401adb44f23ec095872d20d897b2bd6`, `CACHE_VERSION = "167"`, `185` file `9521f544490d8454...`) — **nguyên vẹn**
- **Commit sửa lỗi hậu-C167 hiện hành (`C168` dự kiến):** `9f9c95593df2ba5de0cfc3d166b44cb3fee8d2a6` (16 files) + `5a1797f314ad3fa9139d91440e79117134b30c27` (3 frontend files; backend giống từng byte với `9f9c95593`)
- **Phân loại kết thúc:** **`Exit B — TECHNICALLY_QUALIFIED_DEPENDENCY_PENDING`** (`FINAL_ACCEPTANCE_READINESS_OWNER_REVIEW`)
- **Gói bằng chứng ngoài repo:** `<storage_root>/evidence/final-acceptance-readiness-security-handoff/` (`23/23` file khớp `SHA256SUMS.txt`: `36bbaaa67518b28759da91c751e9e912b08a06c392bc1050ae5f2663f4aed612`)

---

## Tổng hợp 13 câu hỏi bắt buộc (§15)

### 1. Product Security đã được bàn giao và tích hợp chưa?
- **Chưa.** Kiểm tra thực tế cho thấy nhánh `feat/product-security-hardening` đang ở commit `126af3a21063ce30faea4d6ecb0ccee453680d07` (trùng `main`), tức vẫn ở trạng thái **`NOT_YET_HANDED_OFF_UNCOMMITTED_WIP`**.
- Phiên tích hợp tuân thủ quy tắc an toàn tuyệt đối: không đọc chéo hay commit hộ thay đổi WIP của `<worktree_ss1>`. Toàn bộ điều kiện tiếp nhận đã được chuẩn hoá tại [PRODUCT_SECURITY_HANDOFF_REQUEST.md](PRODUCT_SECURITY_HANDOFF_REQUEST.md).

### 2. Candidate 167 có thay đổi subject hay không?
- **Candidate 167 đóng băng được bảo toàn 100% không bị sửa đổi:** `docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json` (`13a3dc81560f22fa5dcea4ee6e34dbf9fa795654696e472c39851805e48e2131`) và `backend/cache_identity.lock.json` vẫn trỏ đúng `27c6bfad7` (`6686bf69c`), kiểm tra `freeze_evaluation_candidate.py --verify-historical --json` cho cả `C167` và `C166` (`prior-EVALUATION_CANDIDATE-166.json`) đều trả **`PASS`**, cùng bộ bằng chứng `22/22` của `C167` còn nguyên vẹn (`dc6dcd8a...`).
- **Tuy nhiên**, trong quá trình kiểm tra thực tế, 5 lỗi bề mặt trình bày/bảo mật `D2` đã được phát hiện và sửa trên `WT-SFI` tại `9f9c95593` & `5a1797f31`. Để không tự ý tăng `CACHE_VERSION` hoặc ghi đè `C167` khi chưa có Product Security và chưa có quyết định Owner, phiên này xuất hồ sơ dự kiến read-only [candidate_168_provisional_manifest.json](candidate_168_provisional_manifest.json) (`tree_hash = fecfdfd5ddd605d4e495336c9be54ce09c8c7d5f5869e6a3844cb07fed44de0d`) và [candidate_168_cache_lock.provisional.json](candidate_168_cache_lock.provisional.json) (`semantic_environment_hash = 17372dacc127d66bac2b53d0ed38e36f62e071253514e204c13c66405eb2ae16`, chỉ đổi `presentation_surface` & `role_projection_surface`).

### 3. Những lỗi thực tế nào được phát hiện và xử lý?
Năm vấn đề thực tế đã được truy vết tận gốc và sửa đồng bộ trên `WT-SFI` (`9f9c95593` + `5a1797f31`):
1. **Bảo mật replay cache `D2` khi tài khoản buộc đổi mật khẩu (`backend/app/accounts/router.py`, `backend/app/main.py`):** `resolve_analysis_replay_access` bỏ sót `must_change_password=bool(user.must_change_password)` khi gọi `resolve_audience_for_role` -> có nguy cơ replay cache qua mặt trạng thái ép đổi mật khẩu. Đã đóng và kiểm định (`60/60` D2/Auth/Projection).
2. **Câu văn mô tả định tính học sinh & thuật ngữ mặt cầu (`backend/app/ai/response_projection.py`, `educational_presentation.py`):** bước mục tiêu ở chế độ Học sinh bị rơi về câu chung chung hoặc còn kẹt `kq_goal` / thuật ngữ sai; đã bổ sung `_safe_qualitative_measure_copy` với các regex chặn rò rỉ (`_QUALITATIVE_*_RE`), giữ `focus_ids` phi-đại-lượng (như `["solid_main"]`) thay cho `kq_goal`, và chuẩn hoá mô tả khối cầu (`"Mặt cầu (S) tâm O và bán kính mặt cầu đã xác định thể tích khối cầu."`, sạch từ khoá nón/trụ).
3. **Nhãn bước cuối nhân chứng khoảng cách (`backend/app/simulation/construction/presentation_adapter.py`, `graph.py`):** đồng nhất nhãn `"Được dựng"` (`constructed`) cho bài khoảng cách một phương án (`PYR_DIST`) và `"Được suy ra"` cho nhân chứng ở phương án suy luận tương đương (`SKEW_DIST` Cách 2/3).
4. **Tiêu đề dễ đọc ở không gian làm việc và liên kết chia sẻ (`/s/<id>`) (`SimulationWorkspace.tsx`, `SharedSimulationView.tsx`, `history.ts`, `store.ts`, `scene3d-validate.ts`):** hiển thị tiêu đề hình học chuẩn (`"Hình chóp S.ABCD — Khoảng cách từ A đến mặt phẳng (SBC)"`, `"Hình chóp S.ABCD — Khoảng cách từ A đến (SBD)"`) thay vì nhầm đề thô ở màn chia sẻ/lịch sử. *(Ghi nhận nhỏ hậu-kiểm E2E Flow 3: tiêu đề `"Hình chóp S.ABCD — Thể tích khối chóp S"` bị cắt tại dấu chấm trước `.ABCD` — không ảnh hưởng toán học hay rò đáp số, ghi nhận minh bạch cho lượt đánh bóng sau.)*
5. **Ranh giới tách miền của `store.ts` (`5a1797f31`):** tách import `normalizeCylinderEnvelopeTitle` qua `frontend/src/state/history.ts` để `store.ts` không phụ thuộc trực tiếp vào `simulations/domains/geometry/`.

### 4. Nội dung bước dựng tự động có đạt chuẩn bài mẫu không?
- **Đạt trong miền kiểm chứng tự động và đối chiếu trực quan 7 ảnh chụp Chromium:**
  - Bộ kiểm định `L6 Closed-Loop` (`9f9c95593`) trên **211 phương án** (`185` từ tập `vietnamese_138` + `26` `property_smoke`) đạt `L1=L2=L4=L6=211/211`, `unused_aux_total=0`, `duplicate_constructions_total=0`, `machine_id_leak_steps=0`, `step0_premature_visibility_leaks=0`, `empty_step_text=0`, `multiplan_switch_failures=0`.
  - Ảnh chụp đại diện trong `<storage_root>/evidence/final-acceptance-readiness-security-handoff/screenshots/`:
    - `01_pyr_dist_readable_title_and_badge.png`: bài `PYR_DIST` hiện đúng tiêu đề đọc được, badge `"Được dựng"`, không lộ đáp số học sinh.
    - `02_skew_dist_clean_prose_and_badge.png`: bài `SKEW_DIST` có bộ chuyển `Cách 1/3 -> Cách 2/3` (`plans_count=3`), badge `"Được suy ra"`, không xuất hiện cụm từ kỹ thuật cấm (`"tái sử dụng"`/`"Hệ kiểm chứng"`).
    - `03_pyr_vol_qualitative_student.png`: bước cuối học sinh mô tả `"Khối hình chóp S.ABCD có đáy ABCD và đường cao hạ từ đỉnh S xác định thể tích."`, `focus_ids=["solid_main"]`, zero answer leak.
    - `04_sphere_vol_accurate_wording.png`: bước cuối khối cầu dùng đúng thuật ngữ mặt cầu, `0` thuật ngữ nón/trụ.
    - `05_docx_upload_served.png`, `06_shared_readonly_readable_title.png`, `07_teacher_answers_and_step_editor_persisted.png`: xác nhận tải file, chia sẻ `/s/<id>` không lộ đáp số, và Giáo viên xem đáp số + chỉnh sửa `mp_tt_AB` bền vững qua tải lại trang (`rev-a89d0876aabc41ee`).

### 5. Những tối ưu chủ động nào được thực hiện?
- **Chính xác hoá kiểm định container Linux `llama.cpp`:** phát hiện thư mục giải nén sẵn trên NTFS Windows thiếu 10 symlink `.so`/`.so.1` ELF (`libllama.so.1`, `libggml.so.1`, v.v.); chuyển quy trình thử nghiệm sang mount trực tiếp `llama-b12470-bin-ubuntu-x64.tar.gz` để `local_slm_runtime._safe_extract_tar_gz` giải nén chuẩn symlink POSIX trong Linux (ghi vào [PRODUCTION_READINESS_CHECKLIST.md](PRODUCTION_READINESS_CHECKLIST.md)).
- **Khử trùng phương án đồng cấu (`deduplicate_isomorphic=True`):** xác minh qua L6 (`duplicate_constructions_total=0`, đa dạng `36` phương pháp khác, `8` phụ khác, `14` chuỗi toán tử khác, `19` biến thể đối xứng, `_multiplan_switch_failures=0`) và Chromium (`PYR_DIST` còn `1` phương án chính; `SKEW_DIST` `SA`/`CD` giữ `3` cách phân biệt).
- **Bảo toàn tối ưu `D2` qua `UsageReservation.audience`:** khép lỗ hổng `must_change_password` mà không làm tăng số truy vấn SQL trên cache hit (`60/60` passed).

### 6. OCR và nhập ảnh thực tế hỗ trợ đến đâu?
- **Đã đo trong luồng E2E `local-only-scoped` (`ALLOW_LIVE_AI=0`) trên `5a1797f31`:**
  - Tệp `.docx` và `.pdf` (có lớp chữ) phân giải cục bộ (`prep_status="ready"`, `vlm_calls=0`) và dựng hình thành công (`SERVED`).
  - Tệp ảnh `.png` ở chế độ offline `local-only-scoped` từ chối **fail-closed HTTP `503`** (`reason_code="LOCAL_ONLY_CLOUD_VISION_DISABLED"`), không tự đoán chữ hoặc trả lời sai khi tắt Vision/SLM đám mây.
- **Lưu ý năng lực OCR chữ in / chữ viết tay nâng cao:** bộ đánh giá lịch sử dual-OCR trên `External16` (xem [`CURRENT_STATE.md`](../../../CURRENT_STATE.md)) đạt trung vị CER `0.0333` / WER `0.2000` ở đường sidecar, nhưng ở đường E2E mặc định không kết nối Gemini Vision và chưa mở `VietOCR-HW ONNX`, hệ thống chủ động chặn ảnh qua cổng fail-closed thay vì nhận dạng sai.

### 7. Các chức năng sản phẩm còn thiếu bằng chứng đã được kiểm chứng chưa?
- **Đã kiểm chứng trên `5a1797f31` (mọi luồng trọng yếu đều có bằng chứng log/JSON/PNG trực tiếp):**
  - Tài khoản Giáo viên / Học sinh & RBAC (`403` khi Học sinh POST `/api/simulation/steps/edit`; Giáo viên xem được `answers["q1"] = "a√2/2"` và sửa bước `mp_tt_AB` được `committed`).
  - Tính bền vững Teacher Step Editor (`rev-a89d0876aabc41ee`) qua `page.reload()` và đối chiếu API `GET /api/simulation/sessions/{id}/state`.
  - Danh sách lịch sử (`history_count=7`), Thư viện cá nhân (`POST` trả `201`), liên kết chia sẻ công khai `/s/<id>` không lộ đáp số.
  - Upload `.docx`/`.pdf`/`.png` qua UI thực tế + PostgreSQL 16 (`21/21`) + Docker Linux `4c/4G --network none` (`P13A-PAR-08` gọi `llama-server` thật).

### 8. Những receipt nào được tái sử dụng?
- **Kế thừa từ `C167` (`27c6bfad7`) với ghi chú phạm vi rõ ràng:**
  - `freeze_evaluation_candidate.py --verify-historical` trên `C167` (`PASS`) & `C166` (`PASS`) và bộ bằng chứng `C167` `22/22` `SHA256SUMS.txt`.
  - **Authoritative Full T3 (`full-gate.mjs` `2929.0s`):** `16,707 passed, 11 skipped, 34 deselected, 13 xfailed, 0 failed` + `2,504` Vitest + demo `5/5 + 1/1` + crash boundary `6/6` — chạy trên `27c6bfad7` (**trước** 2 commit `9f9c95593` & `5a1797f31`).
- **Tường minh danh mục `11 skipped / 34 deselected / 13 xfailed` trong `backend/tests/`:**
  - `34 deselected` do `backend/pytest.ini` (`addopts = -m "not postgres and not external_evidence"`): gồm `21` test `@pytest.mark.postgres` (đã chạy riêng và đạt `21/21` trên PG16 thật) và `13` test `@pytest.mark.external_evidence`.
  - `11 skipped` (tại runtime T3) là các skip có điều kiện khi không mount kho SS2/Phase8 bên ngoài hoặc không có virtualenv OCR worker cô lập trong worktree (`test_student_ready_contracts.py:185,288` cũng ghi nhận `2 skipped` trong lượt chạy 13-suite).
  - `13 xfailed` gồm các case fixture xfail nội bộ trong `test_cleanup_safety_and_pytest_hygiene.py` và 5 biên đã ghi nhận trong `test_certified_scale_normalization.py:58`, `test_hybrid_reasoning_generalization.py:147`, `test_hybrid_simulation_capability_probes.py:199`, `test_premise_source_coverage.py:66`, `test_source_gate_generalization_p13.py:99`.

### 9. Những formal gates nào phải chạy lại và kết quả ra sao?
Các cổng đã được **chạy lại trực tiếp** hậu-chỉnh sửa (`9f9c95593` / `5a1797f31`, backend trùng byte):
1. **D2 / Auth / Projection targeted pytest (`9f9c95593`):** **`60 passed`**, `0 failed` (`108.87s`).
2. **Presentation / Step Editor / Upload / Sharing 13-file pytest (`9f9c95593`):** **`111 passed, 2 skipped, 2 deselected`**, `0 failed` (`130.49s`).
3. **Full Frontend Vitest + `tsc -b` + `vite build` (`5a1797f31`):** **`224/224` files (`2,505/2,505` tests)**, `0` lỗi TypeScript, build cô lập thành công (`5.34s`, `dist_index_sha256 = f3ac5845...`). *(Tăng `2,504 -> 2,505` nhờ test mới trong `history.test.ts`.)*
4. **Live PostgreSQL 16 (`9f9c95593`):** **`21 passed`**, `16,746 deselected`, `0 failed` (`305.72s`), `PG_PROCS = 0`.
5. **L6 Closed-Loop Quality (`9f9c95593`):** **`14 passed`** pytest (`3.17s`) + **211/211 plans** (`L1=L2=L4=L6`, `0` lỗi).
6. **Live Chromium E2E (`5a1797f31`):** **`BROWSER_E2E_ALL_PASS`**, `0` console/page/external errors, `0` lingering procs, 7 screenshots kiểm tra trực quan.
7. **Docker Linux `4c/4G --network none` P11 (`5a1797f31`):** **`LINUX_4C4G_P11_PASS`**, `7/7` Teacher (incl. `P13A-PAR-08` `cos²=3/4` via `LOCAL_SLM_FALLBACK` + `LOCAL_SLM_GROUNDED`), `3/3` parallel Student zero-leak, `remaining_child_procs = []`, peak `1105.77 MiB`, `oom = 0`, `oom_kill = 0`, Docker Desktop & WSL đã tắt sạch.
8. **Kiểm thử kiến trúc tài liệu (`tests/geometry/test_docs_information_architecture.py`):** **`41 passed, 1 failed`** (`test_inv_20_candidate_and_cache_verify_only`). Toàn bộ 41 bất biến tài liệu/liên kết/index/secret và bước kiểm đóng băng lịch sử `EVALUATION_CANDIDATE.json` đều đạt; bài `test_inv_20` chỉ báo lệch đúng dự kiến ở `lock_cache_identity.py --verify` trên `presentation_surface` (`63fed00cdd99e27d... -> ec3f335232c9b0c1...`) và `role_projection_surface` (`1b5efeee7c26cefc... -> 362287e4a8a74b7d...`) vì giữ nguyên `backend/cache_identity.lock.json` (`167`) & `CACHE_VERSION = "167"` chờ bàn giao Product Security và phê duyệt nâng `C168`.

### 10. Danh tính ứng viên cuối là gì?
- **Subject đóng băng chính thức hiện giữ:** Candidate `167` tại `27c6bfad7ff474237c5a882a885b6194b8b370d6` (`CACHE_VERSION = "167"`, `9521f544490d8454...`).
- **Subject kỹ thuật mới nhất sau 5 bản vá trên `WT-SFI`:** `5a1797f314ad3fa9139d91440e79117134b30c27` (`fecfdfd5ddd605d4...`, hồ sơ dự kiến `C168`), **chưa đóng băng chính thức** cho tới khi tích hợp Product Security và Owner phê duyệt nâng `CACHE_VERSION = "168"` kèm chạy lại Full T3 cuối.

### 11. Có còn blocker bảo mật hoặc regression nghiêm trọng không?
- **Regression sản phẩm đã test:** **Không** (0 failed trên toàn bộ 7 cổng chạy lại).
- **Blocker bảo mật & phát hành còn tồn tại:**
  1. `PRODUCT_SECURITY_HANDOFF = NOT_YET_HANDED_OFF_UNCOMMITTED_WIP` (`feat/product-security-hardening == main`).
  2. Chưa có biên dịch Full T3 cuối hậu-`5a1797f31` và hậu-ghép Product Security (`C168`).
  3. `PRODUCTION_DEPLOYMENT_VERIFIED = NO` (chưa xác thực thực địa VPS/Vercel/SSL/CORS/DB backup).

### 12. H-1 đã đủ điều kiện mở chưa?
- **Chưa (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`).** Phải tiếp nhận xong Product Security, chốt subject đóng băng (`C168`), chạy đủ Full T3 trên ứng viên cuối và nhận phê duyệt tường minh từ Owner mới được phép mở `H-1`. Chi tiết tại [H1_READINESS_CHECKLIST.md](H1_READINESS_CHECKLIST.md).

### 13. Những quyết định thực sự cần Owner phê duyệt là gì?
1. Đôn đốc / phê duyệt phiên `WT-SS1` bàn giao commit chính thức trên nhánh `feat/product-security-hardening`.
2. Quyết định sau khi ghép Product Security: nâng `CACHE_VERSION = "168"`, đóng băng `EVALUATION_CANDIDATE.json` mới và chạy Full T3 1-shot làm subject cho `H-1`.
3. Phê duyệt chủ trương cho `3` template C21 (`K-1`, `S-2`, `R-1`, hiện `PENDING_OWNER_DECISION` / `paid_project_confirmed = false`) và ngân sách Live AI nếu muốn đo pha live.
4. Quyết định mở `H-1` và quy trình triển khai `main` / VPS / Vercel chỉ sau khi các bước 1–2 hoàn tất.

---

## Phân giới Trung thực Khoa học & Sản phẩm (`Honest Non-Claims`)

- `Rel98` (`unified_rel98_consolidated`) là **learned linear ranking policy**; `ResMLP16-Rel98` không vượt `Rel98` trong đối chứng lịch sử.
- `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`; `AXO_VACL_MODE = "off"`.
- `LEGACY_FULLY_RETIRED = NO` (`RequestContract` trong `backend/app/simulation/semantic_program/route.py` vẫn giữ vai trò `COMPATIBILITY_REQUIRED`).
- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`; `PRODUCTION_DEPLOYMENT_VERIFIED = NO`; `PRODUCT_SECURITY_HANDOFF = NOT_YET_HANDED_OFF_UNCOMMITTED_WIP`.
- Tài liệu này kết thúc tại `FINAL_ACCEPTANCE_READINESS_OWNER_REVIEW` với phân loại **`Exit B — TECHNICALLY_QUALIFIED_DEPENDENCY_PENDING`**. Không có sự phê duyệt tự động nào được ghi nhận.
