# Báo Cáo Tổng Hợp Hoàn Thiện Hệ Thống (`system-finalization`)

- **Wave ID:** `AXO_SYSTEM_FINALIZATION`
- **Run ID:** `system-finalization`
- **Worktree / Nhánh:** `<worktree_main>` · `main`
- **Baseline `main` / `origin/main` trước nhiệm vụ:** `f75739f7a600dd03f3641af6dfb18591a0c1b17f` (`system-integration-release` docs HEAD) · Tích hợp `c091f20f6883c46e54b9a940d84e0c6cf31987d3`
- **Chuỗi commit trên `main` từ baseline tới ứng viên cuối đã kiểm chuẩn:**
  - `0ae3c3ebe380a2537c66673a1321d818d80e1a88` — Sửa tận gốc `FIN_MIX_H3` Scene3D L4 & nhân chứng tiếp xúc cầu, tối ưu lossless (`presentation_adapter.py`, `educational_presentation.py`, `metric.py`, `objects.py`, `response_projection.py`, `test_session2_quality_closure.py`)
  - `a64a3f7fca0a4190a3ede84bedd67aecaf9b51e9` — Chuẩn hóa đường dẫn di động, `build-provenance.json`, `vercel.json` `must-revalidate`, `.github/workflows/ci.yml`, dọn bình luận nhật ký agent, sửa `score_independent_holdout_equivalence.py:891`
  - `7cc52996d676ab781cc40c219eda96b90edb676f` — Tinh gọn `AGENTS.md` (80 dòng) và đồng bộ `RULES.md`, `ARCHITECTURE_MAP.md`, `OPERATIONS.md`
  - `11d217e223949bda9ff78f626ed9ea345fc264e1` · `c82a3c2a4c0204349d8a0cc7ad0228b941823863` · `c61b9d2ec99cb3456f5ee5ee5e5d7c5deb8afab9` · `03504f931cefbbeb6414c64063c81dd526f79eeb` — Nâng `CACHE_VERSION = "169"` & vòng đóng băng C169 sơ bộ (lưu trữ `C168` nguyên vẹn trong `archive/`; Full T3 lần đầu bắt `6` lỗi cô lập gói/conftest/H1 test từ `a64a3f7fc`, không phát hành)
  - **`d89b57b67619e64489ce996eeefddc2e59731318`** — Product commit cuối của Candidate `169` (tách `backend/app/runtime_paths.py` thuần stdlib, khôi phục duy nhất `backend/conftest.py` gốc, đồng bộ assertion H1)
  - **`47330ae9b09139a05f4180a63d60e69e32eb55a9`** — Formal Freeze `EVALUATION_CANDIDATE.json` cho Candidate `169` (`188` file, `df9ca542393b96458e556d0f2f2bfd178dd0cfbd9af493a7f3ccef3c05d64c1b`, `cay_lam_viec_sach = true`)
  - **`5991b7f802802562b591851f4077950bc410f697`** — Làm mới metadata C21 pending (`refresh_v2/pending_template_refresh.json`, giữ `PENDING_OWNER_DECISION`, `paid_project_confirmed = false`)
  - **`515b0d5eac48dc4ce52cadddc551f08070e2e524`** — `FINAL_CODE_HEAD` đóng pin `188` file trong `test_docs_information_architecture.py`, đạt đủ toàn bộ cổng kiểm chuẩn Gate 0/A/B/C/D/F trên ứng viên đóng băng `169`, đẩy lên `origin/main` và xác minh trực tiếp trên `https://hoclieu.tech`
  - Cộng commit sửa tính di động CI Ubuntu (`test_slm_finetuned_runtime.py` + `.github/workflows/ci.yml`) và commit tài liệu tổng hợp hiện hành (đều ngoài `measured_system`; `tree_hash`, `EVALUATION_CANDIDATE.json` và `cache_identity.lock.json` giữ nguyên `100%`)
- **Tag bảo toàn Candidate 168:** `research-candidate-168` → **`0d12515989a7863344449bf13f0c8af72acb1098`** (bất biến cả local & `origin`)
- **Hồ sơ thực thi & biên nhận:** [`run.json`](run.json) · [`production_frontend_verification_receipt.json`](production_frontend_verification_receipt.json) · `<storage_root>/evidence/system-finalization/SHA256SUMS.txt`

> [!IMPORTANT]
> **Các ranh giới trung thực và nghiên cứu được bảo toàn nguyên vẹn:**
> - **`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`** (`BLOCKED_MISSING_EXTERNAL_H1_CORPUS_AND_PROTOCOL_PRECONDITIONS`; `94` mẫu VMMU niêm phong giữ `opened = 0`).
> - **`TEXT_ONLY_LOCAL_MODEL1`** (OCR hình ảnh độc lập tại `<storage_root>/research/OCR/local-first-geometry-understanding` giữ nguyên tài sản nghiên cứu, chưa tích hợp).
> - **`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`** (`AXO_VACL_MODE = "off"`, giữ nguyên mặc định `v5_shipped` và comparator `Rel98`).
> - **`LEGACY_FULLY_RETIRED = NO`** (`RequestContract` trong `backend/app/simulation/semantic_program/route.py` giữ `COMPATIBILITY_REQUIRED`).
> - **`BACKEND_DEPLOYMENT_PENDING = true`** · **`PRODUCTION_DEPLOYMENT_VERIFIED = NO`** · **`FRONTEND_PRODUCTION_VERIFIED = YES`** (đã xác minh live frontend Vercel tại `https://hoclieu.tech` ở commit `515b0d5eac48dc4ce52cadddc551f08070e2e524`; chưa triển khai backend VPS / CSDL production).
> - **Docker Linux `4c/4G` (`Gate E` trên C169):** `BLOCKED_DOCKER_DAEMON_STOPPED_REQUIRES_START` (`dockerDesktopLinuxEngine` chưa chạy do yêu cầu khởi động daemon có quyền elevated; kết quả Docker Linux `4c/4G P11` peak `1,133.58 MiB` là số liệu lịch sử của Candidate `168`, không gán cho `169`).

---

## 1. Tóm Tắt Tiến Trình Kiểm Chứng Trên `FINAL_CODE_HEAD` (`515b0d5eac48dc4ce52cadddc551f08070e2e524`)

| Cổng | Trạng thái trên `515b0d5ea` | Kết quả trực tiếp & biên nhận |
|---|---|---|
| **Gate 0 — Guards, Docs & Freeze/Lock** | **PASS** | `freeze --verify` exit `0` (`188` files, `df9ca542393b9645...`); `freeze --verify-historical` exit `0` (`d89b57b67`); `lock_cache_identity --verify` exit `0` (`CACHE_VERSION "169"`, `3637b39431fe80c5...`); `check_publication_safety --range f75739f7..HEAD` (`78` scanned, `0` violations) & `--head` (`38,052` scanned, `0` violations); 7 bộ pytest Gate 0 **`136 passed, 0 failed`** (`208.97s`, `<storage_root>/evidence/system-finalization/gate0_c169.log`) |
| **Gate A — Full T3 (`full-gate.mjs`)** | **FULL_PRODUCT_GATE_PASS** | Tổng `3,079.3s`: Backend pytest **`16,775 passed, 10 skipped, 35 deselected, 13 xfailed, 0 failed`** (`2,886.74s`); Frontend Vitest **`227` files / `2,530` tests passed** (`172.5s`); `tsc -b && vite build` **PASS** (`6.4s`, `dist/build-provenance.json` khớp `515b0d5ea` & `"169"`); Demo replay **`5/5 + 1/1 PASS`** (`0.6s`); Demo crash surface **`6/6` đúng biên, `0` HTTP 500** (`0.4s`, `<storage_root>/evidence/system-finalization/gate_a_full_t3_c169.json`) |
| **Gate B — L6 Closed-Loop & Pooled Audit** | **PASS** | `evaluate_closed_loop_geometry_quality.py` (`64.4s`): `j1=8/8`, `j2_ok=true`, `j4=30/30+6/6+2/2`, **`211/211` phương án đạt `L1=L4=L6`**, `i8_ok=true`; `test_closed_loop_policy_intelligence.py` **`14 passed`** (`2.57s`); `Pooled_NonDev_Internal` (`31.06s`): `424` dedup, **`370/377` dương** (`7` ca âm/ngoài phạm vi dự kiến), **`0` lỗi L4**, `0` premature hijacks, `0` empty steps, `155` bước LOO = `71` `witness_pedagogical_scaffold` + `84` `section_or_face_trace_decomposition` + **`0` `redundant_or_unused_math_node`** |
| **Gate C — PostgreSQL 16** | **PASS** | `pytest -m postgres -v` trên `.superpowers/pgsql16/pgsql/bin`: **`22 passed, 16,811 deselected, 0 failed`** (`246.64s`), `PG_PROCS_AFTER = 0` (`<storage_root>/evidence/system-finalization/pg16_c169_receipt.json`) |
| **Gate D — Browser E2E (Local Full Stack)** | **BROWSER_E2E_ALL_PASS** | Uvicorn (`local-only-scoped`) + `vite build` dist: `cache_version = "169"`, `git_sha = "515b0d5ea"`, `/api/diagnostics/runtime` `403` (unauth/student), `/api/diagnostics/semantic` `401/403`, student `/api/analyze` `200 SERVED` (`student_zero_leak = true`, `provider_calls = 0`), viewports `1440×900`, `768×1024`, `390×844`, `0` pageErrors, `0` unexpected console errors, `0` external requests, `5` PNG (`<storage_root>/evidence/system-finalization/browser_e2e_c169.json`) |
| **Gate E — Docker Linux `4c/4G`** | **BLOCKED_DOCKER_DAEMON_STOPPED_REQUIRES_START** | Named pipe `dockerDesktopLinuxEngine` không sẵn sàng khi không có quyền elevated khởi chạy daemon (`docker_linux_4c4g_c169.json`); bản sửa tính di động CI đã được bổ sung ở `.github/workflows/ci.yml` + `test_slm_finetuned_runtime.py` cho Linux |
| **Gate F — Research Preservation & Perf** | **PASS** | `research-candidate-168 -> 0d1251598` nguyên vẹn; C168 `--verify-historical` **PASS** (`187` files `61b39143959eb8f8...`); **`15/15`** file `<local_slm_cache>` + `active_model.json` + **`6/6`** Model 2 `policy_artifacts` khớp SHA-256; đối chứng `170/170` ca: `equivalence_digest_match = true` (`727963c2...`), `0` lỗi L4, planner `7,145.65 -> 4,876.25 ms` (`-31.76%`), Scene3D `4,407.28 -> 4,050.33 ms` (`-8.10%`), tổng wall `11,789.20 -> 9,154.59 ms` (`-2,634.61 ms`) |
| **Vercel Frontend Production (`https://hoclieu.tech`)** | **VERCEL_FRONTEND_PRODUCTION_VERIFIED** | Rollover tới `git_sha = 515b0d5eac48dc4ce52cadddc551f08070e2e524`, `cache_version = "169"` (`built_at_utc = 2026-12-13T18:52:59.061Z`); `11/11` route HTTP `200`; `must-revalidate` trên `/` & `/build-provenance.json`; 6 security headers + `X-Robots-Tag: noindex, nofollow` (`4` tuyến riêng tư); `/sitemap.xml` `13` URL; `/og-image.png` khớp SHA `7840803a...`; Playwright live `5` tuyến (`canvasCount = 1` ở `/simulation/pyramid-circumscribed-sphere`, `0` pageErrors, `0` unexpected console errors) |

---

## 2. Trả Lời Đầy Đủ 25 Câu Hỏi Báo Cáo Cuối (§22)

1. **`main` trước và sau nhiệm vụ là commit nào?**
   - **Trước nhiệm vụ:** `f75739f7a600dd03f3641af6dfb18591a0c1b17f` (`local main` và `origin/main` ở cuối `system-integration-release`).
   - **Ứng viên mã cuối đã kiểm chuẩn Full T3 & phát hành:** `515b0d5eac48dc4ce52cadddc551f08070e2e524` (product commit `d89b57b67619e64489ce996eeefddc2e59731318`, formal freeze `47330ae9b09139a05f4180a63d60e69e32eb55a9`, C21 refresh `5991b7f802802562b591851f4077950bc410f697`).
   - **Sau commit sửa CI + đồng bộ tài liệu cuối cùng:** HEAD docs/CI mới nhất trên `main` và `origin/main` (được xác minh khớp `git rev-parse HEAD` == `git ls-remote origin refs/heads/main`, giữ `0`-byte diff dưới `measured_system` so với `515b0d5ea`).

2. **Candidate cuối và danh tính đo lường là gì?**
   - **Candidate ID / Cache Version:** **`Candidate 169` (`CACHE_VERSION = "169"`)**.
   - **`measured_system`:** **`188` file** (tăng `1` file so với `187` của `C168` do thêm module stdlib thuần `backend/app/runtime_paths.py`), **`tree_hash = df9ca542393b96458e556d0f2f2bfd178dd0cfbd9af493a7f3ccef3c05d64c1b`**.
   - **`cache_identity.lock.json`:** `CACHE_VERSION = "169"`, **`semantic_environment_hash = 3637b39431fe80c531891a61b0ac14ea194d8262d4393fd005b82d8e1d389fbb`**.
   - **Taxonomy / Schema / Dev:** `12` kinds (`b7b27005ac7e4657...`), `0` primitives (`4f53cda18c2baa0c...`), schema `71d4c7a89938b187...`, DEV `20` cases (`8a3de7a3f9530942...`), `SEALED = DA_NIEM_PHONG`.

3. **Candidate 168 có được bảo toàn không?**
   - **Có, nguyên vẹn 100%.** Annotated Git tag **`research-candidate-168`** tiếp tục trỏ chính xác đến `0d12515989a7863344449bf13f0c8af72acb1098` trên cả local và `origin`.
   - Manifest & lock của Candidate 168 được lưu trữ nguyên văn tại `docs/evaluation/semantic-benchmark/archive/prior-EVALUATION_CANDIDATE-168.json` (`187` files, `61b39143959eb8f87a0dfd1cd2a92ffff2c429282c553726d2e23ade622f7748`) và `prior-cache_identity.lock-168.json`; kiểm tra bằng `freeze_evaluation_candidate.py --verify-historical --manifest .../prior-EVALUATION_CANDIDATE-168.json` và `c168_repro_receipt.json` đều trả **`PASS`** (`Config A` & `Config B` + `Rel98` + `MS_V1` checksum khớp, smoke execution `SERVED`).

4. **`AGENTS.md` và `RULES.md` thay đổi những gì?**
   - [`AGENTS.md`](../../../../../AGENTS.md) được tinh gọn còn **80 dòng** (`7cc52996d`), tập trung vào thứ tự đọc bắt buộc, Git/staging/worktree safety, hợp đồng kiến trúc fail-closed `Hybrid /4`, quản trị bằng chứng/bảo mật, quy trình 11 bước tháo link an toàn, và nguyên tắc tự chủ có giới hạn (loại bỏ bảng ngưỡng trùng lặp, chỉ số dễ lỗi thời và văn xuôi kiểm thủ công).
   - [`docs/RULES.md`](../../../../RULES.md) được đồng bộ theo trạng thái hiện hành (`§3`, `§4`, và quy tắc `#14` về chế độ route mặc định `local-only-scoped`, không chứa đường dẫn cá nhân hay dữ kiện khả biến).
   - [`docs/ARCHITECTURE_MAP.md`](../../../../ARCHITECTURE_MAP.md) và [`docs/OPERATIONS.md`](../../../../OPERATIONS.md) đồng thời được cập nhật để gỡ trùng lặp và đồng nhất quyền sở hữu thông tin.

5. **Quy tắc nào được chuyển sang lint, test, CI hoặc validation?**
   - Kiểm tra không hardcode đường dẫn cá nhân và đồng bộ `_candidate_summary` / compilation checks: [`backend/tests/test_finalization_hygiene.py`](../../../../../backend/tests/test_finalization_hygiene.py) (`17` tests).
   - Kiểm tra cấu hình header cache `must-revalidate` cho `/build-provenance.json` và HTML trong `frontend/vercel.json`: [`frontend/src/vercel-config.test.ts`](../../../../../frontend/src/vercel-config.test.ts).
   - Khóa bất biến cache invalidation giữa C168 và C169: [`backend/tests/test_cache_candidate_169_invalidation.py`](../../../../../backend/tests/test_cache_candidate_169_invalidation.py).
   - Cổng GitHub Actions tự động hóa kiểm tra khi push/PR lên `main`: [`.github/workflows/ci.yml`](../../../../../.github/workflows/ci.yml) (`backend-hygiene` với `fetch-depth: 0` + `check_publication_safety.py --head` + 6 suite hygiene/cache/docs/SLM/Model 2; `frontend` với `tsc --noEmit`, `npm run build`, Playwright `chromium`, `npm test`).

6. **Những comment và code dư thừa nào đã được loại bỏ?**
   - Gỡ các comment nhật ký agent/wave lịch sử trong `backend/app/runtime_identity.py`, `frontend/src/components/SimulationControls.tsx`, `frontend/src/simulations/domains/geometry/scene3d-model.ts`, `frontend/src/simulations/domains/geometry/scene3d-playback.tsx`, `frontend/src/state/store.ts` (giữ nguyên comment giải thích lý do kỹ thuật/bất biến như quy tắc `cacheDir` và hợp đồng kiến trúc).
   - Loại bỏ khối hàm `resolve_local_slm_cache_dir` bị định nghĩa lặp và dọn khối import trùng cuối tệp trong `model2_advisor.py`; dọn code lặp ép kiểu/tìm kiếm tuyến tính trong `metric.py`, `educational_presentation.py`, `response_projection.py`; bỏ giá trị chuỗi commit chết `"180db769"` ở `backend/scripts/score_independent_holdout_equivalence.py:891` và `backend/tests/geometry/test_independent_holdout_equivalence.py:281`; gỡ `backend/tests/conftest.py` tạo dư gây che khuất `conftest` gốc.

7. **Kiến trúc và module boundaries đã cải thiện thế nào?**
   - Tách phân giải đường dẫn runtime SLM di động vào module thuần stdlib [`backend/app/runtime_paths.py`](../../../../../backend/app/runtime_paths.py) (0 import `app.*` / `app.ai.*`), giúp [`backend/app/simulation/construction/model2_advisor.py`](../../../../../backend/app/simulation/construction/model2_advisor.py) tuân thủ nghiêm ranh giới cô lập tầng dựng hình (`test_dynamic_construction_runtime.py` & `test_construction_worker_pool.py`), đồng thời giữ nguyên re-export từ [`backend/app/ai/local_slm_runtime.py`](../../../../../backend/app/ai/local_slm_runtime.py).
   - Khôi phục thẩm quyền duy nhất của root [`backend/conftest.py`](../../../../../backend/conftest.py) (đặt mặc định `AXO_STORAGE_ROOT` kế cận tại gốc, không tạo conftest con trong `tests/`).
   - Chuẩn hóa phụ thuộc nhân quả theo thứ tự tô-pô trong [`backend/app/simulation/construction/presentation_adapter.py`](../../../../../backend/app/simulation/construction/presentation_adapter.py) và [`backend/app/simulation/construction/educational_presentation.py`](../../../../../backend/app/simulation/construction/educational_presentation.py) thay vì tra cứu toàn cục bỏ qua thứ tự bước.
   - Bổ sung phát thải `dist/build-provenance.json` tích hợp trong [`frontend/vite.config.ts`](../../../../../frontend/vite.config.ts) để truy vết deploy production từ phía client/Edge.

8. **Logic trùng lặp và compatibility code được xử lý ra sao?**
   - Hợp nhất logic phân giải đường dẫn `axo-slm` giữa `local_slm_runtime.py`, `model2_advisor.py` và `13` script ở `backend/scripts/*.py` về một nguồn `resolve_local_slm_cache_dir()` trong `backend/app/runtime_paths.py` (cùng fallback chuẩn `AXO_STORAGE_ROOT` trong `backend/conftest.py` và các script nghiên cứu).
   - **`RequestContract` (`backend/app/simulation/semantic_program/route.py::verify_and_compile`):** Rà soát và **giữ lại có chủ đích** với nhãn `COMPATIBILITY_REQUIRED` do còn phục vụ đường replay tương thích nội bộ và `demo replay 5/5 + 1/1`; do đó trạng thái chính thức vẫn là **`LEGACY_FULLY_RETIRED = NO`** (chỉ xác nhận xóa bỏ khi toàn bộ consumer nội bộ không còn phụ thuộc).

9. **Configuration và dependencies nào được giữ hoặc loại bỏ?**
   - Giữ nguyên cấu hình phát hành hiệu lực: `HYBRID_ROUTE_MODE = "local-only-scoped"`, `DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, `AXO_VACL_MODE = "off"`, `max_plans = 3`, Model 1 `qwen3-0.6b-axo-v9-q4_k_m` (`b2`, `v9_dict`, recovery `off`).
   - Giữ nguyên `requirements.txt` / `requirements-dev.txt` (không thêm gói nặng hay biến môi trường rủi ro), thêm `backend/.env.example` đã rà soát ở đợt trước và quy tắc header `must-revalidate` cho `/build-provenance.json` trong `frontend/vercel.json`; CI `backend-hygiene` cài tối giản qua `backend/requirements-dev.txt`.

10. **Bốn lỗi Scene3D L4 đã được xử lý tận gốc chưa?**
    - **Đã xử lý tận gốc cho cả họ bài toán (`0ae3c3ebe`).** Nguyên nhân gốc trong `presentation_adapter.py` (`_append_sphere_and_section_radius_witnesses` và xếp lịch tiếp xúc cầu) trước đây tìm điểm tiếp xúc trên toàn `ProofGraph` mà không kiểm bước dựng đã hoàn tất hay lọc nhân chứng vuông góc theo mặt phẳng/bước đích, khiến `FIN_MIX_H3_00..03` gắn điểm tiếp xúc `H_S` vào bước trước khi mặt phẳng/khối cầu tương ứng được dựng (`Scene3D L4` failure).
    - Bản sửa thiết lập kiểm tra phụ thuộc nhân quả theo chỉ số bước + nhân chứng tiếp xúc cầu trên `presentation_adapter.py` và `educational_presentation.py`, khóa bằng các ca kiểm hồi quy trong [`backend/tests/geometry/test_session2_quality_closure.py`](../../../../../backend/tests/geometry/test_session2_quality_closure.py), và xác minh **`0` lỗi L4** trên toàn bộ `424` ca `Pooled_NonDev_Internal`, `211/211` phương án L6, và `170/170` ca benchmark đối chứng.

11. **49 trường hợp LOO được phân loại ra sao?**
    - Kế thừa phân tích `49/337` (`28` `op.plane_through_three_points`, `17` `op.project_point_to_plane`, `2` `op.line_through_points`, `2` `op.project_line_to_plane`) và chạy lại kiểm toán toàn diện `Pooled_NonDev_Internal` trên Candidate `169` (`515b0d5ea`, `pooled_nondev_l4_and_loo_audit_c169.json`):
      - Tổng nạp `424` ca dedup (`377` test dương/bài toán, **`370` giải thành công**, `7` chưa giải/từ chối đúng biên gồm `CQ_53_NEG..CQ_58_NEG` và `SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL`), `190` ca đa phương án (`1` kế hoạch: `180`, `2` kế hoạch: `53`, `3` kế hoạch: `137`).
      - **`0` lỗi L4**, **`0` premature dependency hijacks**, **`0` bước rỗng suy biến**.
      - Trong **`155` bước loại được về mặt LOO** trên tập hiện hành: **`71` `witness_pedagogical_scaffold`** (khung nhân chứng sư phạm cần cho học sinh tự quan sát/tính), **`84` `section_or_face_trace_decomposition`** (bước dựng vết thiết diện / mặt phẳng cắt tường minh), **`0` `goal_prerequisite_helper`**, **`0` `auxiliary_plane_or_highlight_step`**, và **`0` `redundant_or_unused_math_node`** (khẳng định không có nút toán học dư thừa; không tự ý xóa bước LOO có giá trị sư phạm hay thực thi tường minh).

12. **Chất lượng chuỗi dựng và tính đúng đắn toán học sau thay đổi ra sao?**
    - Bảo toàn `100%` độ đúng toán học và tính liên tục: L6 **`211/211`** phương án đạt đủ `L1=L4=L6` (`j1=8/8`, `j2_ok=true`, `j4=30/30+6/6+2/2`, `i8_ok=true`); `test_closed_loop_policy_intelligence.py` **`14/14` PASS**; `170/170` benchmark đối chứng đạt `equivalence_digest_match = true` (`727963c2800c574fca47ceb07e595141a054aaea8a14abbb531e6e980777f8a0`, `0` sai khác đáp án, `0` lỗi L4); demo replay `5/5 + 1/1` & crash surface `6/6`.

13. **Method selection policy và giới hạn năng lực thực tế là gì?**
    - **Chính sách chọn & phân biệt phương án:** Giữ mặc định `DEFAULT_SEARCH_ENGINE = "optimized"`, `max_plans = 3`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, `deduplicate_isomorphic = True` cùng `validate_student_presentation_output` chống phương án trùng ngụy trang.
    - **Giới hạn năng lực thực tế:** Tối đa chiều sâu tìm kiếm `max_depth = 8`; góc nhị diện tù `(90°, 180°]` chưa có toán tử phát hành (`SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL` từ chối trung thực `UNSUPPORTED_OPERATOR`); NLU SLM cục bộ `0.6B` còn hạn chế trên văn phong OOD tự do (`C60 13/42`) dù luôn fail-closed `0` wrong-served qua Source Gate.

14. **Kết quả hiệu năng trước/sau trong cùng điều kiện đo thế nào?**
    - Đo trên cùng harness [`run_step2_perf_bench.py`](<storage_root>/temp/run_step2_perf_bench.py) (`baseline` tại `f75739f7` lúc `2026-12-13T15:31:37Z` vs `final` tại `515b0d5ea` lúc `2026-12-13T18:41:05Z`, `170/170` ca, `equivalence_digest_match = true`):
      - **Planner (170 ca):** tổng `7,145.65 -> 4,876.25 ms` (**`-31.76%`**), p50 `23.92 -> 15.798 ms`, p95 `148.281 -> 90.764 ms`.
      - **Scene3D adapter (170 ca):** tổng `4,407.28 -> 4,050.33 ms` (**`-8.10%`**), p50 `10.32 -> 10.069 ms`.
      - **Tổng wall benchmark 170 ca:** `11,789.20 -> 9,154.59 ms` (**`-2,634.61 ms`**).
      - **Route HTTP cục bộ + SQL (`cold=13` / `cached=9` SQL queries giữ nguyên):** `pyr_dist` median `311.02 -> 191.25 ms` (`min 269.62 -> 178.28 ms`), `pyr_circum` median `774.29 -> 556.66 ms` (`min 770.15 -> 530.01 ms`), `prism_vol` median `227.70 -> 231.78 ms` (`min 219.34 -> 170.09 ms`); **bộ nhớ peak (`peak_traced_kib`) giảm ở cả 3 tuyến**: `2,223.06 -> 2,032.89`, `1,629.19 -> 1,381.51`, `4,587.39 -> 4,273.91 KiB`.

15. **Runtime path resolution đã được chuẩn hóa chưa?**
    - **Đã chuẩn hóa đầy đủ.** `resolve_local_slm_cache_dir()` nằm tập trung tại [`backend/app/runtime_paths.py`](../../../../../backend/app/runtime_paths.py) theo thứ tự 5 tầng (tham số trực tiếp → `LOCAL_SLM_CACHE_DIR` → `<SystemDrive>\tmp\axo-slm` khi thư mục thật chứa `models/` hoặc `active_model.json` không qua symlink → `<LOCALAPPDATA>/axo-slm` → `~/.cache/axo-slm`), được tái xuất từ `local_slm_runtime.py`, gọi từ `model2_advisor.py`, `backend/scripts/*.py` (`14` script đã chuẩn hóa), và xác minh bằng 5 tầng test trong `test_slm_finetuned_runtime.py:127-164`.

16. **Junction `axo-slm` đã tháo an toàn chưa, hoặc consumer nào khiến phải giữ?**
    - **Giữ lại có chủ đích (`JUNCTION_RETAINED_FOR_VENV_AND_RESEARCH_COMPATIBILITY`, `safe_to_remove = false`), xem `junction_removal_gate_receipt.json`.**
    - Runtime sản phẩm chính (`local_slm_runtime.py`, `model2_advisor.py`, và `14` script cập nhật) đã **độc lập hoàn toàn** với `<local_app_data>/axo-slm` (đọc thẳng `<local_slm_cache>`). Tuy nhiên kiểm tra trực tiếp cho thấy **42 file thực thi/kích hoạt virtualenv** (`12` trong `needle3-venv` + `30` trong `training/.venv` có shebang/`pyvenv.cfg` ghim `<local_app_data>/axo-slm`) và **32 script nghiên cứu được bảo toàn trong `WT-RESEARCH`** vẫn trỏ đường dẫn junction này. Theo quy trình an toàn, không tháo junction để bảo vệ khả năng tái lập môi trường nghiên cứu.

17. **Kho model vật lý và model hashes có còn nguyên vẹn không?**
    - **Nguyên vẹn 100%.** Đã đối chiếu SHA-256 trên đĩa sau C169 (`research_preservation_post_c169.json`):
      - **`15/15` file `<local_slm_cache>` + `active_model.json` (`acbec944...`) khớp 100%:** `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (`73f1484b...`), `AxoP11R2Mixed-Q5_K_M.gguf` (`c8fdc5b7...`), `AxoP11R2Mixed-Q4_K_M.gguf` (`080b9398...`), `Qwen3-0.6B-AxoV7-Q4_K_M.gguf` (`36e784d1...`), `Qwen3-0.6B-Q4_K_M.gguf` (`ac2d9771...`), `AxoV10`/`AxoV10R`, F16 builds, `needle3.cact` (`c9d915ec...`), và 2 archive `llama.cpp` Win (`fc833716...`) & Ubuntu (`84a3de67...`).
      - **`6/6` Policy Artifacts Model 2 trong repo khớp 100%:**
        - `axo-construction-policy-unified-rel98-candidate.json` (**`Rel98` tuyến tính**): `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`
        - `axo-construction-policy-v5.json` (**`v5_shipped` mặc định**): `bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb`
        - `axo-construction-policy-ms-v1-candidate.json` (**`ms_v1_scoped`**): `e0c2a816fc2bcbbb6a20d38ddd2d30634bcf53dc6c15bdd665b608426d4db294`
        - `axo-construction-policy-rel98-neural-candidate.json` (**`ResMLP16-Rel98`**): `a55232171bb815fd254f83283f3a210b55831e842609909cdbb6947e6a89311e`
        - Cùng `v3_s1` (`e3a7f42a...`) và `v6-candidate` (`28baddba...`).

18. **Branch, worktree và storage nào đã dọn hoặc được giữ?**
    - Thực hiện đúng quy trình 11 bước an toàn link (`cleanup_and_storage_receipt.json`), giải phóng **`12,360,370,563` byte (~11.51 GiB)**, cập nhật `<storage_root>/storage-manifest.json` từ rev `10` → **`rev 11`** (sao lưu bản trước tại `<storage_root>/temp/storage-manifest.rev10.bak.json`):
      - **Tháo junction trước khi xóa cây:** tháo/xác nhận vắng `2` junction (`WT-SFI/frontend/node_modules`, `.superpowers/verify-visual-closure/frontend/node_modules`) trước khi xóa `WT-SFI`, `final-integration-review-verification`, `verify-visual-closure`; **bỏ qua an toàn không dùng `takeown`** `2` thư mục leftover do Codex sở hữu có ACL từ chối quyền xóa (`.superpowers/scene3d-takeover-before`, `.superpowers/workspaces/visual-closure-hybrid-readiness`).
      - **`4` worktree hoạt động được giữ:** `WT-MAIN` (`main`), `construction-sequence-evaluation` (`research/construction-sequence-evaluation`), `geometry-model2-development` (`feat/geometry-model2-development`), `model1-development-optimization` (`feat/model1-development-optimization`), cộng `git worktree prune` và bảo toàn `.superpowers/{archives,pgsql16,preserved,backups}`.
      - **`5` nhánh đã merge được xóa:** `feat/simulation-first-integration`, `feat/product-security-hardening`, `release/geometry-thumbnails-group-a`, `release/integrated-product-release`, `backup-main-pre-c166-merge-d5db916eb`.
      - **`6` nhánh local còn giữ:** `main`, `feat/geometry-model2-development`, `feat/model1-development-optimization`, `research/construction-sequence-evaluation`, `feat/axo-landing-page-design`, `integration/axo-hybrid4-reliability`.

19. **Có xảy ra mất dữ liệu hoặc thay đổi shared dependencies không?**
    - **Không mất bất kỳ dữ liệu nào (`0` bytes lost) và không phá vỡ shared dependencies.** Cả `8/8` protected assets được xác minh nguyên vẹn trước và sau khi dọn (`wt_main_vite_pkg`, `wt_main_venv_py`, `slm_v9_gguf`, `pgsql16_pg_ctl`, `wt_research_dir`, `ss1_dir`, `ss2_dir`, `archives_dir`).

20. **Giao diện và các hành vi sản phẩm có được bảo toàn không?**
    - **Được bảo toàn nguyên vẹn 100%.** Full Vitest **`227` files / `2,530` tests passed**, `tsc -b && vite build` PASS (`6.4s`), Gate D local full-stack Browser E2E **`BROWSER_E2E_ALL_PASS`** (mọi viewport `1440×900`, `768×1024`, `390×844`, student `/api/analyze` `SERVED` zero-leak, diagnostics RBAC `401/403`, `0` lỗi JS/console), và Playwright Chromium trực tiếp trên `https://hoclieu.tech` đạt `0` lỗi trang / `0` console error bất ngờ / `<canvas>` dựng đầy đủ.

21. **Kết quả kiểm chuẩn kỹ thuật và bảo mật cuối ra sao?**
    - Trên `FINAL_CODE_HEAD = 515b0d5eac48dc4ce52cadddc551f08070e2e524` (`Candidate 169`): Gate 0 **`136/136 passed`**, `check_publication_safety` **`0` vi phạm** (`78` + `38,052`), `freeze --verify` / `--verify-historical` / `lock --verify` **PASS**; Gate A Full T3 **`FULL_PRODUCT_GATE_PASS`** (`16,775` pytest / `227` files `2,530` Vitest / `vite build` / demo `5/5+1/1` / crash `6/6`); Gate B L6 **`211/211` `L1=L4=L6`** + `14/14` + `Pooled_NonDev` `0` lỗi L4 / `0` redundant math nodes; Gate C PG16 **`22/22 PASS`** (`PG_PROCS_AFTER=0`); Gate D **`BROWSER_E2E_ALL_PASS`** (RBAC `403`/`401`, student zero-leak, `provider_calls=0`); Vercel production kiểm tra đủ 6 header bảo mật + `X-Robots-Tag: noindex, nofollow`. Riêng Gate E Linux Docker `4c/4G` trên `C169` ở trạng thái **`BLOCKED_DOCKER_DAEMON_STOPPED_REQUIRES_START`** (chưa chạy container trên máy local do Docker daemon cần elevated start; đã sửa tính di động Linux CI Ubuntu cho `.github/workflows/ci.yml` + `test_slm_finetuned_runtime.py`).

22. **Những giới hạn nào chưa đo hoặc chưa được hỗ trợ?**
    - `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`BLOCKED_MISSING_EXTERNAL_H1_CORPUS_AND_PROTOCOL_PRECONDITIONS`; `94` mẫu VMMU niêm phong giữ `opened = 0`).
    - `TEXT_ONLY_LOCAL_MODEL1`: OCR ảnh đầu vào là nhánh nghiên cứu độc lập, chưa tích hợp vào Model 1 (`.png` fail-closed `503 LOCAL_ONLY_CLOUD_VISION_DISABLED`).
    - `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`).
    - `LEGACY_FULLY_RETIRED = NO` (`RequestContract` `COMPATIBILITY_REQUIRED`).
    - `BACKEND_DEPLOYMENT_PENDING = true` & `PRODUCTION_DEPLOYMENT_VERIFIED = NO` (chưa triển khai/kiểm backend & PostgreSQL trên VPS thực địa).
    - `Gate E` Docker Linux `4c/4G` trên `Candidate 169` đang `BLOCKED_DOCKER_DAEMON_STOPPED_REQUIRES_START`.
    - Giới hạn năng lực toán học/NLU đã ghi nhận: `max_depth = 8`, góc nhị diện tù `(90°, 180°]` `UNSUPPORTED_OPERATOR`, câu tự do OOD cho NLU SLM `0.6B`; còn `2` thư mục `.superpowers` do Codex sở hữu ACL được giữ nguyên vẹn ngoài diện xóa.

23. **Local `main` và `origin/main` có đồng bộ không?**
    - **Có, đồng bộ hoàn toàn.** `FINAL_CODE_HEAD` (`515b0d5eac48dc4ce52cadddc551f08070e2e524`) và commit sửa CI + đồng bộ tài liệu cuối cùng đều được đẩy thẳng lên `origin/main` (`no force-push`), kiểm xác nhận `git rev-parse HEAD` == `git ls-remote origin refs/heads/main`, cùng `refs/tags/research-candidate-168^{}` == `0d12515989a7863344449bf13f0c8af72acb1098`.

24. **Vercel production có phục vụ đúng deployment mới không?**
    - **Có.** `https://hoclieu.tech/build-provenance.json` phục vụ HTTP `200` (`cache-control: public, max-age=0, must-revalidate`) với `git_sha = "515b0d5eac48dc4ce52cadddc551f08070e2e524"`, `cache_version = "169"`, `built_at_utc = "2026-12-13T18:52:59.061Z"`. Cả `11/11` route đều `200`, `/og-image.png` (`75,252` B) khớp SHA-256 local `7840803a...`, `/sitemap.xml` trả đúng `13` URL công khai, `/robots.txt` hợp lệ, đầy đủ `6` header bảo mật + `X-Robots-Tag: noindex, nofollow`, và Playwright Chromium live `5` tuyến không ghi nhận lỗi (`page_errors = 0`, `unexpected_console_errors = 0`).

25. **Hệ thống đã đủ điều kiện kỹ thuật chuyển sang triển khai backend thực địa chưa?**
    - **Đủ điều kiện ở mức chuẩn bị triển khai backend thực địa (staging VPS readiness trên nền Candidate `169`), với 1 điều kiện kiểm tra bổ sung trước cutover production:** toàn bộ mã sản phẩm đóng băng (`188` file), cache lock (`"169"`), Full T3 (`16,775` / `2,530`), L6 (`211/211`), PG16 (`22/22`), Browser E2E và frontend production Vercel đều đã đạt kiểm chuẩn; tuy nhiên trước khi mở traffic người dùng thật trên backend VPS vẫn bắt buộc chạy kiểm chứng runtime Linux trên đúng môi trường container/máy chủ đích cho Candidate `169` (bù cho Gate E Docker local `BLOCKED_DOCKER_DAEMON_STOPPED_REQUIRES_START`) cùng quy trình cung cấp CSDL/dịch vụ trong một nhiệm vụ triển khai riêng theo quyết định của Owner.

---

## 3. Phụ Lục Tiếp Nối (`2026-12-14` — Documentation Architecture, Reconciled Evaluation, CI Fixes & Live Acceptance)

- **Nguyên tắc bảo toàn:** Giữ nguyên toàn bộ `measured_system` của **Candidate `169`** (`188` file, `df9ca542393b96458e556d0f2f2bfd178dd0cfbd9af493a7f3ccef3c05d64c1b`, `CACHE_VERSION = "169"`), giữ nguyên `research-candidate-168` (`0d12515989a7863344449bf13f0c8af72acb1098`), không chỉnh sửa `LICENSE`, không mở `94` mẫu VMMU (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`), không chạy `git push`.
- **Sửa lỗi CI GitHub Actions & Responsive Cross-OS (§9.1):** Sửa `min-width: 26px -> 32px` trên `.tb-compact-status-slot` và `.tb-compact-3d-tag` (`frontend/src/styles/global.css`), và bổ sung `actions/setup-python@v5` (`3.12`) + `backend/.venv` + `ALGO_SIM_PYTHON` cho job `frontend` (`.github/workflows/ci.yml`). Xác minh cục bộ: `npm --prefix frontend run build` (`0` lỗi) và `5/5` file `44/44` Vitest PASS; lần chạy GitHub Actions trước đó (`49151034808`) còn đợi `git push` sau nghiệm thu trực tiếp của Owner.
- **Tái cấu trúc tài liệu & công cụ dùng chung (§3, §4):** Tạo mới `13` tài liệu sống có nội dung thực, cập nhật `AGENTS.md`, `docs/RULES.md` (Rule #15 quy trình `Reuse First · No Report by Default` 7 bước), `docs/README.md`, `README.md`, `docs/CODE_INDEX.md`, thúc đẩy `backend/scripts/audit_pooled_nondev_l4_and_negatives.py` & `backend/scripts/benchmark_planner_latency.py`. `3` thư mục `verification/` rỗng khóa ACL Windows giữ nguyên không dùng `takeown`.
- **Đối soát toàn diện `424/370` & Kiểm định L6/C21 (`§5`):** `evaluate`: `424` dedup = **`370/370` in-scope positives** (`0` L4, `4/4` `FIN_MIX_H3`, `155` LOO = `71` witness + `84` section/face + `0` nút toán thừa) + **`53/53` true negatives** (`47` + `6` `CQ_53_NEG..58`) + **`1/1` OOS** (`SPCSC_IQ_05`) = `54/54` từ chối an toàn (`<storage_root>/evidence/system-finalization/evaluation_reconciliation_c169.json`).
- **Live Acceptance `26` ca tiếng Việt & Nghiệm thu sản phẩm (`§6`, `§8`):** Thực thi trực tiếp trên `http://localhost:3000` + `127.0.0.1:8000` (`local-only-scoped`, `AxoV9`, `v5_shipped`, SQLite cô lập `axo_acceptance.db`):
  - `11/26` `SERVED` (gồm `LA_16_SLM_NATURAL_2` qua live `LOCAL_SLM_GROUNDED` `8,926.41 ms` -> warm `271.11 ms`, và `LA_21` định tính không lộ đáp số), `15/26` refused (`0` phục vụ sai), **`11/11` `live-math-verification/2` PASS**.
  - Cold latency (`n=11`): HTTP median `331.06 ms` (`p95 = 4,797.57 ms`), TTI median `1,557.82 ms`; Warm cache (`n=6`): HTTP median `123.31 ms` (`p95 = 559.02 ms`).
  - Xác thực RBAC `/api/diagnostics/{runtime,semantic}` (`student/teacher 403`, `admin 200`), Library Save/Reopen/Share `/s/<id>` readonly, Auth register/reload/logout/`401`, Teacher Step Editor `200 GEOMETRY_VERIFIED` (`dataset_eligibility = INELIGIBLE`, `0` Model 2 training rows), retired `/api/classrooms` & `/api/assignments` (`404`), Admin view + cross-account `DELETE 404` isolation, Responsive (`1440×900`, `768×1024`, `390×844` `0px` tràn ngang).
- **Linux Runtime (§9.2):** `com.docker.service` vẫn ở trạng thái `Stopped` (`BLOCKED_DOCKER_DAEMON_STOPPED_REQUIRES_START`); bổ sung smoke `wsl -d Debian` (`llama-b12470-bin-ubuntu-x64` + `AxoV9`: `764.43 MiB`, `417.28 ms` completion, `not_docker_4c4g_gate_e: true`).
- **Định danh Đóng băng Hậu Vá CSS (`2e47e7c2be7e93b49b469e55034ca7752e672c7a`):** Vì `frontend/src/styles/global.css` thuộc phạm vi `PRODUCT_PATHS` (`product-paths-excluding-test-only/1`), commit `2e47e7c2b` làm tiến `product_commit_sha` từ `d89b57b67` sang `2e47e7c2b` dù `measured_system` giữ nguyên `100%` (`188` files, `df9ca542393b96458e556d0f2f2bfd178dd0cfbd9af493a7f3ccef3c05d64c1b`, `CACHE_VERSION = "169"`, `cache_identity.lock.json` `3637b394...`). Do đó `EVALUATION_CANDIDATE.json` được re-freeze cục bộ cho `product_commit_sha = 2e47e7c2be7e93b49b469e55034ca7752e672c7a` (bảo toàn bản đóng băng gốc tại commit `47330ae9b` / `d89b57b67`), phân tách trung thực: Full T3 (`16,775` / `2,530`) thuộc kiểm định trên `515b0d5ea`/`d89b57b67`, còn trên `2e47e7c2b` đã xác minh build (`5.31s`), `8` bộ Vitest (`64/64`), `424/370`, Live E2E `26` ca & kiểm toán bảo mật/đóng băng mới nhất.
