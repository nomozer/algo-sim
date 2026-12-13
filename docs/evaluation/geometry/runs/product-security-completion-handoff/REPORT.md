# Product Security — Hoàn tất & Bàn giao tích hợp

- **Run:** `product-security-completion-handoff` (`AXO_PRODUCT_SECURITY_COMPLETION_HANDOFF`)
- **Trạng thái:** `PRODUCT_SECURITY_HANDOFF_READY_OWNER_REVIEW` · **Exit A — `PRODUCT_SECURITY_READY_FOR_INTEGRATION`**
- **Nhánh nguồn:** `feat/product-security-hardening`
- **Nhánh tiếp nhận:** `feat/simulation-first-integration` (`WT-SFI`, đầu nhánh đã đối chiếu `208ff6b7bacd5d428334170426a55ee2f87c8cf8`)
- **Bằng chứng ngoài kho:** `<storage_root>/evidence/product-security-completion-handoff/` (`SHA256SUMS.txt`)

> Báo cáo này nằm trên nhánh Product Security nên không ghi SHA của chính commit tài liệu; SHA bàn giao cuối nằm ở `run.json` của thư mục bằng chứng và ở phần tổng kết gửi Owner.

## 1. Trạng thái ban đầu (đã kiểm lại, không mặc định theo báo cáo cũ)

| Hạng mục | Báo cáo trước | Thực tế khi kiểm |
|---|---|---|
| `feat/product-security-hardening` | `126af3a21`, `NOT_YET_HANDED_OFF_UNCOMMITTED_WIP` | **`94f099a4c`** (`feat(product): finalize security hardening and release readiness`, 105 file) — đã commit |
| `main` / `origin/main` | `126af3a21` | `94f099a4c` đã merge vào `main` (`0b2ae71b0`) và có thêm 3 sửa lỗi phát hành `7cf085564`, `9bd24ccc8`, `19644b963` |
| WIP chưa commit | có | **Không còn**: không worktree nào giữ nhánh Product Security; `WT-MAIN` sạch |
| Tương thích Integrated | chưa đối chiếu | merge-base với `WT-SFI` = `126af3a21`; **9 xung đột văn bản**, 24 file sửa ở cả hai phía |

Nhánh Product Security đã được fast-forward tới `main` `19644b963` (không viết lại lịch sử) để một ref duy nhất chứa toàn bộ phần đã phát hành.

## 2. Lỗi phát hiện và đã sửa trên nhánh Product Security

| # | Lỗi | Nguyên nhân gốc | Sửa (commit `d1fc601af`) | Phòng tái diễn |
|---|---|---|---|---|
| PS-01 | Tài khoản bị Quản trị viên buộc đổi mật khẩu, sau khi đăng nhập lại, bị đưa tới màn "liên kết đặt lại đã hết hạn" thay vì form tạo mật khẩu mới → không tự hoàn tất được | `syncServerHistoryForUser` (`frontend/src/state/store.ts`) coi **mọi** 403 của `GET /api/history` là đăng xuất và xoá `user`; máy chủ trả 403 `PASSWORD_CHANGE_REQUIRED` đúng chính sách | 401 vẫn xoá danh tính; 403 (hạn chế tài khoản) xác minh lại qua `/api/auth/me`; không gọi lịch sử khi `mustChangePassword`; tự đồng bộ lại khi cờ chuyển `true → false`. `library.ts` không gọi thư viện cá nhân khi `mustChangePassword` | `SEC-5` trong `product-security-reliability-hardening.test.tsx` (đỏ trên `store.ts` cũ, xanh sau sửa) + Chromium luồng E |
| PS-02 | `test_ind6_concurrent_session_edit_serialization` trả 500 trên `main` | Product Security thêm tham số `allow_during_maintenance` cho `_require_step_editor_actor`; monkeypatch trong test không nhận `**kwargs` → `TypeError` | Test chuyển tiếp `**kwargs` | Chạy lại toàn bộ bộ Step Editor (`test_step_editor_*`) |

## 3. Kiểm thử trên đầu nhánh Product Security (`d1fc601af`)

| Cổng | Kết quả |
|---|---|
| `tsc -b` · `vite build` | 0 lỗi · thành công |
| Vitest toàn bộ | **223/223 file · 2.509/2.509 test** |
| 29 bộ backend bảo mật/tài khoản/Step Editor/lịch sử/thư viện/chia sẻ/tải tệp | **374 passed, 2 skipped, 3 deselected, 0 failed** (2 skipped: `test_student_ready_contracts.py:185,288` — venv OCR worker cô lập không cài trong worktree; 3 deselected do `pytest.ini` loại `postgres`/`external_evidence`) |
| PostgreSQL 16 (`pytest -m postgres`) | **22/22**, `PG_PROCS=0` |

## 4. Hợp nhất thử với Integrated (cô lập, không đụng `WT-SFI`)

Commit hợp nhất đã kiểm chứng (không nằm trên nhánh nào, có bundle trong thư mục bằng chứng):

- `b49cfc8b9c578854b8408e9c17efa8e0e9e028ed` = `208ff6b7b` (Integrated) + `d1fc601af` (Product Security)
- Bundle: `<storage_root>/evidence/product-security-completion-handoff/integration_trial_merge_b49cfc8b9.bundle` (yêu cầu sẵn có `208ff6b7b` và `d1fc601af`)

### 4.1. Giải quyết xung đột

| File | Quyết định |
|---|---|
| `backend/app/main.py` (`analyze`) | Cổng phiên trước idempotency của Product Security (`verify_analyze_session_access`, `scope_key` = phiên + token + người dùng + vai trò, `verify_before_replay`) **rồi** chiếu quyền của Integrated lên mọi response 200 (`project_api_response_for_role`; replay và cache-miss chậm luôn gọi `resolve_analysis_replay_access`, cache-hit nhanh dùng audience vừa tính trong chính request). Import giữ cả `AnalysisAccessDenial`, `AnalyzeSessionIdentity`, `AnalyzeSessionRefusal`. `_analysis_access_response` uỷ quyền cho `_analyze_refusal_response` (bỏ logic trùng) |
| `backend/tests/test_analyze_idempotency.py` | Giữ phiên bản Integrated; cập nhật kỳ vọng: đổi vai trò **không replay** (phạm vi mới) mà chạy lại dưới vai trò mới, **không trừ lượt lần hai** (`used_today == 1`), vẫn chiếu theo vai trò hiện hành |
| `frontend/src/components/ConstructionPlanSwitcher.tsx` | Lấy nguyên bản Product Security (tab phương pháp thích ứng đã duyệt: nhãn phương pháp từ `diagnostics`, bàn phím, `locked`, overflow) — là tập chứa chức năng của bản pager `‹ Cách i/n ›` của Integrated |
| `frontend/src/components/SimulationWorkspace.tsx` | Vị trí switcher của Product Security + giữ `setFitToken` (camera canh lại khi đổi phương án) của Integrated; bỏ khối pager trùng ở header |
| `frontend/src/simulations/domains/geometry/hybrid-preview-adapter.ts` | Câu mục tiêu không lượng giác của Integrated + `BRAND_NAME` của Product Security |
| `frontend/src/state/history.ts` | `fetchServerHistoryWithStatus` của Product Security + `pendingServerUpserts` của Integrated |
| 2 test frontend về switcher | Theo thiết kế tab của Product Security |
| `docs/CODE_INDEX.md` | Giữ cả hai mục |

### 4.2. Kiểm chứng trên `b49cfc8b9`

| Cổng | Kết quả |
|---|---|
| `tsc -b` · `vite build` | 0 · thành công |
| Vitest toàn bộ | **227/227 file · 2.528/2.528 test** |
| 35 bộ backend (29 bộ ở §3 + bộ riêng Integrated: `test_cache_candidate_167_invalidation`, `test_gaclq_vacl_and_feedback_qualification`, `test_gce_output_policy_and_no_answer_leakage`, `test_simulation_first_and_coordinated_integration`, `test_vacl_closed_loop_implementation`, `test_docs_information_architecture`) | **452 passed, 1 failed, 2 skipped, 3 deselected**. Lỗi duy nhất: `test_inv_20_candidate_and_cache_verify_only` — lệch khoá cache `presentation_surface`/`role_projection_surface` **đã có sẵn trên `WT-SFI` `208ff6b7b`** (chờ đóng băng C168), không do Product Security |
| PostgreSQL 16 | **22/22**, `PG_PROCS=0` |
| Chromium thật (`BROWSER_MERGED_SECURITY_PASS`, SQLite cô lập, `local-only-scoped`, chặn mọi yêu cầu ngoài loopback) | Giáo viên thấy đáp số, Học sinh dùng cache-hit nhưng không nhận khoá `answers`; 3 tab phương pháp; replay idempotent được chiếu lại; đổi vai trò Giáo viên → Học sinh (cùng/khác key) bị chiếu Học sinh; buộc đổi mật khẩu: phiên cũ 401, đăng nhập lại → `analyze` 403 `PASSWORD_CHANGE_REQUIRED` (mới, replay key cũ, không key) và **form tạo mật khẩu mới hiển thị**, chỉ gọi `/api/auth/me`; khoá tài khoản: phiên 401, đăng nhập 403; đăng xuất: replay 401; `.docx` `ready` (`vlm_calls=0`), `.png` 503 `LOCAL_ONLY_CLOUD_VISION_DISABLED`; Học sinh sửa bước 403; POST khác origin 403; người xem liên kết chia sẻ không thấy đáp số trong DOM lẫn payload |

`main` sau đó có thêm `64cd61b9c` (`fix(ui): refine composer corners and library illustration sizing`). Kiểm `git merge-tree` cho thấy commit này hợp nhất **không xung đột văn bản** với cả `b49cfc8b9` và `d1fc601af`; hành vi của tổ hợp đó **chưa được chạy kiểm thử** trong chiến dịch này.

## 5. Phạm vi thay đổi Product Security (đối chiếu từ `126af3a21`)

- **Phiên & xác thực:** `verify_analyze_session_access`, `AnalyzeSessionIdentity.scope_key`, `AnalyzeSessionRefusal`; thu hồi phiên khi khoá/chờ kích hoạt/buộc đổi mật khẩu (`_revoke_user_sessions`); `idempotency.invalidate_user`/`invalidate_scope`/`verify_before_replay`; giới hạn số lần thử theo IP có cấu hình (`_scoped_ip_max_attempts`); `enforce_not_in_maintenance`.
- **Giới hạn đầu vào:** `_StreamingBodyLimitAndDocsGateMiddleware` (`_body_limit_for_path`; `/docs` tắt mặc định khi `ALGOSIM_ENV=production`, ghi đè bằng `ENABLE_API_DOCS`), giới hạn kích thước/độ sâu JSON cho lịch sử, chia sẻ (`_scrub_and_validate_json_value`, `MAX_JSON_NODES`) và Step Editor; chống công thức CSV khi xuất (`_CSV_FORMULA_RE`).
- **Tải tệp:** `backend/app/ingestion/admission.py` (`run_bounded_ingestion`, hàng đợi có thời hạn, `IngestionBusyError`/`IngestionTimeoutError`), `document_reader.py`, `unified_input.py`, `local_ocr.py`.
- **Chẩn đoán & cấu hình:** `/api/diagnostics/runtime` ở production chỉ mở khi `EXPOSE_RUNTIME_DIAGNOSTICS` bật hoặc header `x-algosim-diagnostics-token` khớp `ALGOSIM_DIAGNOSTICS_TOKEN` (≥ 16 ký tự, so sánh hằng thời gian); `resolve_database_url` (`ALGOSIM_ENV=production` bắt buộc PostgreSQL); CORS/CSP/HSTS, `frontend/vercel.json`, `public-origin-policy.mjs`, cấu hình thương hiệu/tên miền và ảnh Open Graph.
- **Frontend:** `client-state-owner.ts` (cô lập dữ liệu giữa khách/người dùng/tab), `auth.ts`, `store.ts`, `use-dialog-focus-trap.ts`, `ConstructionPlanSwitcher.tsx`.
- **Kiểm thử:** `test_product_security_hardening.py`, `test_deployment_security.py`, `approved-ui-closure.test.tsx`, `frontend-readiness-closure.test.tsx`, `product-security-reliability-hardening.test.tsx`.

## 6. Tác động tích hợp

- **Migration:** không có Alembic migration mới. PostgreSQL 16 đạt 22/22 trên cả đầu nhánh lẫn bản hợp nhất.
- **Cấu hình môi trường:** thêm `ALGOSIM_ENV`, `ALGOSIM_DIAGNOSTICS_TOKEN`; `.env.example` rút gọn (các biến như `HYBRID_ROUTE_MODE`, `AXO_*`, `LOCAL_SLM_MODEL` không còn liệt kê nhưng vẫn được đọc — xác nhận bằng health `routeMode=local-only-scoped` trong lượt Chromium). Production phải đặt `DATABASE_URL` PostgreSQL. Build production lấy `VITE_PUBLIC_SITE_URL` từ `frontend/.env.production` cho liên kết chia sẻ.
- **Cache identity:** `lock_cache_identity --verify` trên `b49cfc8b9` cho cùng `semantic_environment_hash` `17372dacc127d66b…` như `WT-SFI` `5a1797f31` — Product Security **không đổi** thành phần cache nào. Mã sản phẩm đo được tăng từ 185 lên **187 file** (thêm `backend/app/branding.py`, `backend/app/ingestion/admission.py`), nên đóng băng C168 phải đo lại `measured_system`.
- **Hợp đồng bảo mật giữ nguyên:** `resolve_analysis_replay_access` vẫn truyền `must_change_password` (bản sửa `9f9c95593`); `project_api_response_for_role`/`project_student_facing_construction_bundle` không đổi chữ ký; `CACHE_VERSION = "167"`; Model 1/Model 2/`Rel98`/`AXO_VACL_MODE=off` không đổi.

## 7. Việc Integrated cần làm khi tiếp nhận

1. Trên `WT-SFI`: `git merge --ff-only b49cfc8b9` (hoặc `git fetch <bundle> HEAD` rồi fast-forward) — commit này đã chứa kết quả giải quyết xung đột ở §4.1. Sau đó `git merge feat/product-security-hardening` để nhận commit tài liệu bàn giao (chỉ thêm tài liệu).
2. Hợp nhất `main` (`64cd61b9c` trở đi) và chạy lại kiểm thử frontend vì chưa được kiểm trong chiến dịch này.
3. Cập nhật kịch bản E2E riêng của `WT-SFI` còn dùng `plan-switcher-indicator`/`plan-switcher-prev`/`plan-switcher-next` sang `role="tab"` / `plan-option-<i>`.
4. Đóng băng C168 theo governance: nâng `CACHE_VERSION`, khoá lại cache identity, đo lại `measured_system` (187 file), rồi chạy Full T3, Docker Linux 4c/4G, PostgreSQL 16, Chromium trên đúng commit đóng băng. Sau đó mới xét mở H-1.

## 8. Rollback

- Bản hợp nhất thử chưa nằm trên nhánh nào; bỏ qua là đủ.
- Trên nhánh Product Security: `git revert` commit tài liệu và/hoặc `d1fc601af` (không viết lại lịch sử).
- Trên `WT-SFI` sau khi fast-forward: `git revert -m 1 b49cfc8b9` hoặc quay về `208ff6b7b` theo quy trình rollback của dự án.

## 9. Giới hạn còn lại (trung thực)

- `PRODUCTION_DEPLOYMENT_VERIFIED = NO`; không kết nối VPS/Vercel/DB production.
- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`; không mở H-1; không bump `CACHE_VERSION`.
- Chưa chạy Full T3, Docker Linux 4c/4G trên bản hợp nhất — thuộc cổng đóng băng C168 của Integrated.
- Không tuyên bố toàn bộ Axo an toàn hay sẵn sàng production chỉ dựa trên các bộ kiểm thử này.
- Sự cố trong quá trình: gọi nhầm `freeze_evaluation_candidate.py --help` (script không có `--help`) đã ghi đè `EVALUATION_CANDIDATE.json` **trong worktree xác minh cô lập**; đã khôi phục ngay về byte của commit (`git hash-object` = blob HEAD `1daa0400…`), không ảnh hưởng `WT-SFI` hay nhánh nào.
