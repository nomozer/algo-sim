# Báo Cáo Phát Hành Tích Hợp Hệ Thống (`system-integration-release`)

- **Wave ID:** `AXO_SYSTEM_INTEGRATION_RELEASE`
- **Run ID:** `system-integration-release`
- **Worktree / Nhánh phát hành:** `<worktree_main>` · `main`
- **Commit `main` trước merge:** `64cd61b9c67757012584d2adc3a9d4fd4f422b51`
- **Nhánh nguồn tích hợp (không tạo nhánh tích hợp mới):** `feat/simulation-first-integration` @ `cd56d2023137de32115fd97acd4e2a6886c93d63`
- **Commit merge `--no-ff` vào `main`:** `c091f20f6883c46e54b9a940d84e0c6cf31987d3` (tree `018025267e15c471627aec664474ee84b231be9f`, parent 1 = `64cd61b9c677...`, parent 2 = `cd56d2023137...`)
- **Tag bảo toàn Candidate 168:** `research-candidate-168` (`d67881e34c9c211fbc7c67ec385ec56d9c20638e`) → commit **`0d12515989a7863344449bf13f0c8af72acb1098`** (formal freeze `52179f15d`, product `fae8aa4c3`, tree `1488740e193e95ae30fa322d63bc0b32dc0a357c`)
- **So sánh cây mã sản phẩm hậu merge:** `git diff 0d12515989a7863344449bf13f0c8af72acb1098..c091f20f6883c46e54b9a940d84e0c6cf31987d3 -- backend frontend` = **`0` byte**
- **`CACHE_VERSION` & Lock:** `"168"` · `ROUTE_D_CACHE_POLICY = "168:route-d:dyn:21ba81796c75"` · `187` files (`61b39143959eb8f87a0dfd1cd2a92ffff2c429282c553726d2e23ade622f7748`) · `57ad012388ff078c8864f64ee3e02f0d518bff9cfea8340c42f6ed90bf95dc6e`
- **Kiểm chứng Frontend Production (`https://hoclieu.tech`):** **PASS** (Rollover attempt 12 → `/assets/index-D8PWhfma.js` + `/assets/index-DUMwYacA.css`, `etag="15ce037806d148bef28245b7e593733a"`)
- **Bàn giao pha tiếp theo:** [`CONSOLIDATION_HANDOFF.md`](CONSOLIDATION_HANDOFF.md) (`architecture-and-code-consolidation`)

> [!IMPORTANT]
> **Các ranh giới trung thực được bảo toàn nguyên vẹn:**
> - **`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`** (`BLOCKED_MISSING_EXTERNAL_H1_CORPUS_AND_PROTOCOL_PRECONDITIONS`; `94` dòng VMMU niêm phong giữ `opened = 0, downloaded = 0, ocr = 0`; hướng ưu tiên tương lai là `H-1C` khi có dữ liệu văn bản độc lập ngoài).
> - **`PRODUCTION_DEPLOYMENT_VERIFIED = NO`** · **`BACKEND_DEPLOYMENT_PENDING = true`** — Đã xác minh **frontend production trên Vercel (`https://hoclieu.tech`)** hoạt động đúng ở mọi tuyến tĩnh, công khai và thoái lui êm khi chưa có backend; **chưa** triển khai hay xác minh backend/PostgreSQL/VPS thực địa.
> - **`LEGACY_FULLY_RETIRED = NO`** (`RequestContract` trong `backend/app/simulation/semantic_program/route.py` giữ `COMPATIBILITY_REQUIRED`).
> - **`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`** (`AXO_VACL_MODE = "off"`, `Rel98` và `v5_shipped` giữ nguyên).
> - **`TEXT_ONLY_LOCAL_MODEL1`** (OCR độc lập được giữ nguyên tài sản nghiên cứu tại `<storage_root>/research/OCR/local-first-geometry-understanding`, chưa tích hợp).

---

## 1. Xác Thực Trạng Thái & Bảo Toàn Candidate 168 (§1–§3)

Toàn bộ danh tính `WT-MAIN`, `WT-SFI`, `SS1`, `SS2`, `WT-RESEARCH`, `final-integration-review-verification`, `<local_slm_cache>` (thư mục thật `MODEL-STORAGE-01` + junction `<local_app_data>/axo-slm`), thư mục OCR và bằng chứng C168/IRV đều được kiểm tra sạch trước và sau khi thực hiện:

- **Tag nghiên cứu độc lập `research-candidate-168`:** Được tạo mới dạng annotated tag (object `d67881e34c9c211fbc7c67ec385ec56d9c20638e`) trỏ chính xác đến commit **`0d12515989a7863344449bf13f0c8af72acb1098`** (KHÔNG tạo branch mới, KHÔNG sửa/dịch chuyển bất kỳ tag lịch sử nào), và đã push lên `origin` (`refs/tags/research-candidate-168^{}` = `0d12515989a7863344449bf13f0c8af72acb1098`).
- **Tài nguyên tái lập ngoài Git đã xác thực checksum:** Xem [`candidate_168_preservation_receipt.json`](candidate_168_preservation_receipt.json) — đầy đủ Model 1 Config A (`qwen3-0.6b-axo-v9-q4_k_m` `73f1484b...`, `396,704,736` B, `b2`, `v9_dict`, recovery `off`, `active_model.json`), Config B (`p11-r2-mixed-q5_k_m` `c8fdc5b7...`, `444,414,816` B, `p4`, `capability_dual_v10_r2`, recovery `off`), Model 2 (`v5_shipped` `bd190eae...`, `Rel98` `efc30dde...`/`3417fb26...`, `ms_v1_scoped` `e0c2a816...`, `ResMLP16` `a5523217...`), archive `llama.cpp` Win (`fc833716...`) & Ubuntu (`84a3de67...`), bản lưu `C166` & `C167`, `7` runner/scorer LF SHA-256, `25/25` `C168` `SHA256SUMS.txt` và `9/9` `IRV` `SHA256SUMS.txt`.
- **Cấu hình phát hành hiệu lực trên `main` không đổi:** `HYBRID_ROUTE_MODE = "local-only-scoped"`, `default_route_mode = "HYBRID"`, Model 1 `qwen3-0.6b-axo-v9-q4_k_m` (`b2`, `v9_dict`, recovery `off`), Dynamic Construction `experimental`, Search engine `optimized`, `max_plans = 3`, Model 2 `trained_policy` / `v5_shipped`, `AXO_VACL_MODE = "off"`.

---

## 2. Hợp Nhất `feat/simulation-first-integration` → `main` & Kiểm Chứng (§4–§7)

Vì `64cd61b9c67757012584d2adc3a9d4fd4f422b51` đã là tổ tiên trực tiếp của `feat/simulation-first-integration` (`cd56d2023137de32115fd97acd4e2a6886c93d63`), thao tác `git merge --no-ff feat/simulation-first-integration` trên `WT-MAIN` diễn ra sạch với `0` xung đột, tạo mốc tích hợp chính thức **`c091f20f6883c46e54b9a940d84e0c6cf31987d3`** và giữ `git diff 0d1251598..HEAD -- backend frontend` bằng **`0` byte**.

### 2.1. Phân tách rạch ròi bằng chứng kế thừa vs bằng chứng chạy mới trên `main`

| Hạng mục | Phân loại | Kết quả xác minh |
|---|---|---|
| **Full T3 (`full-gate.mjs`), L6 `211/211`, PG16 `22/22`, Chromium `12/12` PNG, Docker Linux `4c/4G P11`, Guard `215/215`** | **Kế thừa hợp lệ từ `C168` (`0d1251598`)** | Hợp lệ 100% vì `git diff 0d1251598..c091f20f6 -- backend frontend` = `0` byte (`16,750` pytest, `227/2,530` Vitest, `211/211` L6, `22/22` PG16, Docker peak `1,133.58 MiB`) |
| **IRV doc/identity check (`45 passed`) & §2 Correction Layer** | **Kế thừa từ `cd56d2023`** | [`evidence_consistency_correction_receipt.json`](../independent-research-validation/evidence_consistency_correction_receipt.json) & `SHA256SUMS.txt` `9/9` |
| **`freeze --verify`, `--verify-historical` (`fae8aa4c3`), `lock_cache_identity --verify`** | **Chạy mới hậu merge trên `WT-MAIN`** | Đều **`exit 0`**: `187` files (`61b39143959eb8f8...`), `CACHE_VERSION = "168"`, lock `57ad012388ff078c...` |
| **Pytest Guards & Docs/Cache/Freeze/Pub Gate (6 suites)** | **Chạy mới hậu merge trên `WT-MAIN`** | **`124 passed, 0 failed`** (`168.88s`, `ALLOW_LIVE_AI=0`) |
| **Pytest Security / Idempotency / Input Scope / Runtime / Step Editor (8 suites)** | **Chạy mới hậu merge trên `WT-MAIN`** | **`112 passed, 2 skipped, 1 deselected, 0 failed`** (`125.83s`; `2` skipped là OCR worker venv cô lập ngoài phạm vi trong `test_student_ready_contracts.py`) |
| **Runtime config & Public vs Internal catalog boundary check** | **Chạy mới hậu merge trên `WT-MAIN`** | Khớp **11** `public` vs **11** `internal_fixture` trong `22` slug chuẩn; toàn bộ mặc định phát hành đúng C168 |
| **`npm run og:check` + `npm run build` (`tsc -b && vite build`) + SEO/`vercel.json`** | **Chạy mới hậu merge trên `WT-MAIN`** | `OG_IMAGE_SYNC_OK` (`75,252` B, `7840803a...`); build **`6.24s`** (`index-CCmifHgL.js`, `dist_index_sha256 = 3b814271...`); `sitemap.xml` `13` URL (`/` + `/library` + `11` công khai, `0` fixture nội bộ); canonical + `robots.txt` + 7 khóa header bảo mật `vercel.json` PASS |
| **Vitest mục tiêu (UI, SEO/OG, Security, Pedagogy, Sphere narration, Step Edits)** | **Chạy mới hậu merge trên `WT-MAIN`** | **`6` files / `37 passed, 0 failed`** (`14.89s`) |
| **Playwright Chromium smoke cục bộ (`vite preview` loopback)** | **Chạy mới hậu merge trên `WT-MAIN`** | **PASS** trên `/`, `/app` (`borderRadius: 14px`, giữ nguyên draft khi thiếu backend, `0` banner lỗi cố định), `/library` (`2` tab, `11` thẻ SVG), `/simulation/pyramid-three-point-section` (`canvas`), `/login` (`0` pageError, `0` lỗi ngoài `/api/*`, `0` request ngoài) |
| **`check_publication_safety.py --head` & `--range origin/main..HEAD`** | **Chạy mới trước push & hậu docs commit** | Pre-push: `--head` `38,033` `0 violations` `PASS`, `--range` `2,642` `0 violations` `PASS` (kèm lượt hậu docs commit cuối) |

### 2.2. Bảo toàn bảo mật, giao diện, phạm vi đầu vào & hạn chế nghiên cứu

- **Bảo mật sản phẩm:** Toàn bộ bề mặt trong [`product-security-completion-handoff/REPORT.md`](../product-security-completion-handoff/REPORT.md) (`verify_analyze_session_access`, `ScopeKey`, forced `must_change_password` 403 UI handling & `D2` cache replay fix, RBAC Teacher/Student, role-demotion `project_api_response_for_role`, CSRF/CORS/CSP, `admission.py` bounded ingestion, `/api/diagnostics/runtime` gate, account deletion & sharing snapshot allowlist) giữ nguyên byte từ C168 và đạt `0` lỗi ở 8 bộ pytest hậu merge.
- **Tách biệt bài mẫu công khai vs fixture nội bộ:** Đã kiểm chứng `11` bài công khai (`PUBLIC_SAMPLE_CATALOG` ↔ `visibility: "public"`) xuất hiện trong `/library` và `sitemap.xml`, tách biệt với `11` `internal_fixture` trong `sample-catalog-meta.ts` (không lộ lên thư viện công khai hay sitemap).
- **Hạn chế nghiên cứu còn giữ nguyên:** Đã rà soát lại `CONSTRUCTION_QUALITY_DEEP_AUDIT.json` (`<storage_root>/research/construction-sequence-research-validation-20261213/artifacts/CONSTRUCTION_QUALITY_DEEP_AUDIT.json`) xác nhận trên `0d1251598` vẫn giữ: (a) **`4/337` `FIN_MIX_H3_00..03`** lỗi thứ tự `Scene3D L4` ở `presentation_adapter.py:564-601` (tìm tọa độ trên toàn `ProofGraph` không lọc chỉ số bước); (b) **`49/337`** bước `op.plane_through_three_points` (`28`) / `project_point_to_plane` (`17`) / `line_through_points` (`2`) / `project_line_to_plane` (`2`) có thể lược theo LOO nhưng `0` đi vòng vô ích (`30/49` cần cho kiểm đánh giá tường minh, `19/49` có giá trị sư phạm); (c) NLU SLM OOD (`C60 30.95%`), `max_depth = 8`, nhị diện tù `(90°, 180°]` `UNSUPPORTED_OPERATOR`, cùng `2` lưu ý siêu dữ liệu H-1 trước khi chạy đợt sau. Tất cả đều là hạn chế đã biết không chặn phát hành hiện hành và đã chuyển giao vào [`OPEN_ISSUES.md`](../../../../OPEN_ISSUES.md) & [`CONSOLIDATION_HANDOFF.md`](CONSOLIDATION_HANDOFF.md).

---

## 3. Push `main` & Xác Minh Frontend Production `https://hoclieu.tech` (§8)

Chi tiết máy đầy đủ lưu tại [`production_frontend_verification_receipt.json`](production_frontend_verification_receipt.json):

- **GitHub `origin`:** `main` (`c091f20f6883c46e54b9a940d84e0c6cf31987d3`) và tag `research-candidate-168` (`d67881e34c9c211fbc7c67ec385ec56d9c20638e` → `0d12515989a7863344449bf13f0c8af72acb1098`) khớp qua `git ls-remote origin`.
- **Vercel rollover:** Sau `12` chu kỳ thăm dò có giới hạn (`~2m48s`), `https://hoclieu.tech/` chuyển từ `/assets/index-DjJBznR0.js` (`etag="2333687d..."`) sang **`/assets/index-D8PWhfma.js` + `/assets/index-DUMwYacA.css`** (`etag="15ce0378..."`, `x-vercel-id="hkg1::pqhql-..."`), chứa đúng marker hậu merge (`h12snrp1`, `mat-phang-tiep-xuc-mat-cau`, `Thể tích khối cầu`).
- **Kiểm tra HTTP/Header/SEO & Chromium thực tế trên `https://hoclieu.tech` (`0` call AI live, `0` đăng ký/email thật):**
  - HTTP `200` trên `/`, `/app`, `/workspace`, `/library`, `/login`, `/register`, `/simulation/pyramid-three-point-section`, `/og-image.png`, `/robots.txt`, `/sitemap.xml`.
  - Đầy đủ header bảo mật (`Content-Security-Policy`, `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`), `X-Robots-Tag: noindex, nofollow` trên `/app`, `/workspace`, `/login`, `/register`, canonical `https://hoclieu.tech/`, `/og-image.png` khớp `7840803a...` (`75,252` B), `/sitemap.xml` có đúng `13` URL.
  - Playwright Chromium qua `6` màn hình (`/`, `/app` `border-radius: 14px` + giữ draft khi submit lỗi thiếu backend `/api/analyze` `404`, `/library` `2` tab / `11` SVG, `/simulation/pyramid-three-point-section`, `/simulation/sphere-tangent-plane-contact`, `/login`): **`0` `pageErrors`**, **`0` `unexpectedConsoleErrors`**, **`0` `unexpectedHttpErrors`**, **`0` `externalRequestsBlocked`**.

---

## 4. Trả Lời Đầy Đủ 15 Câu Hỏi Báo Cáo Cuối (§10)

1. **Candidate 168 được bảo toàn như thế nào?**
   Qua annotated Git tag **`research-candidate-168`** (`d67881e34c9c211fbc7c67ec385ec56d9c20638e`) trên cả local và `origin` trỏ đúng vào qualified HEAD `0d12515989a7863344449bf13f0c8af72acb1098` (freeze `52179f15d`, product `fae8aa4c3`), không tạo branch phụ mới, cùng `EVALUATION_CANDIDATE.json`, `cache_identity.lock.json` và bản lưu `C166`/`C167` nguyên vẹn.
2. **Model artifacts và runner/scorer còn khả năng tái lập không?**
   **Có 100%.** Đã xác minh SHA-256 và dung lượng trên đĩa cho `AxoV9 Q4_K_M`, `P11-r2 Q5_K_M`, `active_model.json`, `<local_slm_cache>` + junction `<local_app_data>/axo-slm`, cả `4` artifact Model 2 (`v5_shipped`, `Rel98`, `ms_v1_scoped`, `ResMLP16`), `2` archive `llama.cpp` Win/Ubuntu, `7` runner/scorer LF SHA-256, `25/25` `C168` và `9/9` `IRV` `SHA256SUMS.txt` ([`candidate_168_preservation_receipt.json`](candidate_168_preservation_receipt.json)).
3. **`main` trước và sau merge là commit nào?**
   Trước merge: **`64cd61b9c67757012584d2adc3a9d4fd4f422b51`**. Commit merge `--no-ff`: **`c091f20f6883c46e54b9a940d84e0c6cf31987d3`** (cùng commit đồng bộ tài liệu hậu kiểm chứng được ghi ở [`CURRENT_STATE.md`](../../../../CURRENT_STATE.md) / `git log main`).
4. **Merge có đúng hướng SFI vào `main` không?**
   **Có.** Chạy `git merge --no-ff feat/simulation-first-integration` trực tiếp trong `WT-MAIN` (`HEAD^1 = 64cd61b9c677...` [`main`], `HEAD^2 = cd56d2023137...` [`feat/simulation-first-integration`]).
5. **Có tạo nhánh tích hợp mới không?**
   **Không.** Không tạo nhánh tích hợp mới hay worktree mới.
6. **Mã sản phẩm sau merge có giống qualified subject không?**
   **Giống tuyệt đối 100% từng byte:** `git diff 0d12515989a7863344449bf13f0c8af72acb1098..c091f20f6883c46e54b9a940d84e0c6cf31987d3 -- backend frontend` trả về rỗng (`0` byte), và `freeze --verify` xác nhận `187` files (`61b39143959eb8f8...`).
7. **Cache identity có được bảo toàn không?**
   **Có.** `CACHE_VERSION = "168"`, `ROUTE_D_CACHE_POLICY = "168:route-d:dyn:21ba81796c75"`, `lock_cache_identity.py --verify` trả exit `0` với `57ad012388ff078c8864f64ee3e02f0d518bff9cfea8340c42f6ed90bf95dc6e`. Không bump `CACHE_VERSION` hay re-freeze.
8. **Những cổng kiểm thử nào được kế thừa?**
   Toàn bộ 5 cổng nặng từ Candidate `168` (`0d1251598`): Full T3 (`16,750` backend pytest, `227` files / `2,530` Vitest), L6 (`211/211` plans), PostgreSQL 16 (`22/22`), Chromium E2E (`12/12` PNG), Docker Linux `4c/4G` P11 (`1,133.58 MiB`), `215` guard suites và `45` docs checks từ `cd56d2023`.
9. **Những cổng kiểm thử nào được chạy mới?**
   Hậu merge trên `WT-MAIN`: `freeze --verify`, `--verify-historical`, `lock_cache_identity --verify` (`exit 0`); pytest guards (`124 passed`), pytest runtime/security/editor (`112 passed, 2 skipped, 1 deselected`), runtime config & catalog `11` public / `11` internal check; `og:check`, `tsc -b && vite build`, SEO/`sitemap.xml`/`robots.txt`/`vercel.json`; Vitest mục tiêu (`6` files / `37 passed`); Playwright local `vite preview` smoke; `check_publication_safety.py --head` (`38,033`, `0` violations) & `--range origin/main..HEAD` (`2,642`, `0` violations); xác minh Vercel rollover + HTTP/headers/SEO + Playwright live trên `https://hoclieu.tech`; và bộ test tài liệu + an toàn xuất bản cuối trước push đồng bộ tài liệu.
10. **Các hạn chế nghiên cứu nào còn tồn tại?**
    `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`), `LEGACY_FULLY_RETIRED = NO`, `TEXT_ONLY_LOCAL_MODEL1`, NLU SLM OOD (`C60 30.95%`), `max_depth = 8`, nhị diện tù `(90°, 180°]` `UNSUPPORTED_OPERATOR`, `4/337` `FIN_MIX_H3` Scene3D L4, `49/337` LOO (giữ phân định sư phạm/evaluator), và 2 ghi chú siêu dữ liệu H-1A/Config B trước khi mở `H-1C`.
11. **Local `main` và `origin/main` có đồng bộ không?**
    **Có.** Local `main` đã đẩy lên `origin/main` tại merge commit `c091f20f6883...` và tiếp tục đồng bộ commit tài liệu cuối trong bước đóng gói cuối phiên (`git rev-parse main == git rev-parse origin/main == git ls-remote origin refs/heads/main`).
12. **Vercel frontend production có phục vụ đúng commit mới không?**
    **Có.** Đã xác nhận `https://hoclieu.tech/` chuyển từ `index-DjJBznR0.js` sang `index-D8PWhfma.js` + marker C168 (`h12snrp1`, `mat-phang-tiep-xuc-mat-cau`, `Thể tích khối cầu`), mọi tuyến `/`, `/app`, `/library`, `/simulation/*`, `/login`, OG/robots/sitemap/headers đạt chuẩn và không có lỗi JS runtime (`PRODUCTION_DEPLOYMENT_VERIFIED = NO` do backend/VPS chưa triển khai).
13. **OCR worktree và các tài nguyên nghiên cứu có được bảo toàn không?**
    **Có.** Toàn bộ worktree nghiên cứu (`WT-SFI`, `SS1`, `SS2`, `WT-RESEARCH`, detached `final-integration-review-verification`), `<storage_root>/research/OCR/local-first-geometry-understanding`, `<local_slm_cache>`, junction `<local_app_data>/axo-slm` và `94` dòng VMMU (`opened = 0`) được giữ nguyên vẹn 100%.
14. **`H-1` có giữ nguyên `NOT_MEASURED` không?**
    **Có.** `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`BLOCKED_MISSING_EXTERNAL_H1_CORPUS_AND_PROTOCOL_PRECONDITIONS`).
15. **Đã đủ điều kiện chuyển sang `Architecture & Code Consolidation` chưa?**
    **Có.** `main` đã trở thành nguồn mã tích hợp thống nhất (`local main == origin/main`), frontend production đã xác minh trên `https://hoclieu.tech`, Candidate 168 đã bảo toàn qua `research-candidate-168`, và tài liệu bàn giao 16 hạng mục đã sẵn sàng tại [`CONSOLIDATION_HANDOFF.md`](CONSOLIDATION_HANDOFF.md) (dừng chờ Owner bắt đầu chiến dịch mới, **không** tự mở).

---

## 5. Chỉ Mục Bằng Chứng Tạo Mới

- Báo cáo phát hành: `docs/evaluation/geometry/runs/system-integration-release/REPORT.md`
- Hồ sơ bàn giao chuẩn hóa (16 hạng mục): [`CONSOLIDATION_HANDOFF.md`](CONSOLIDATION_HANDOFF.md)
- Biên nhận bảo toàn Candidate 168: [`candidate_168_preservation_receipt.json`](candidate_168_preservation_receipt.json)
- Biên nhận xác minh Frontend Production (`https://hoclieu.tech`): [`production_frontend_verification_receipt.json`](production_frontend_verification_receipt.json)
- Manifest run: [`run.json`](run.json)
- Kho bằng chứng ngoài repo (`15/15` checksum khớp qua `SHA256SUMS.txt` = `1b633b14fcb47ea57be0807a03683b0b83b3e96305b35028371455c2062caa4e`, kèm ảnh chụp `local_screenshots/` & `prod_screenshots/`): `<storage_root>/evidence/system-integration-release/`
