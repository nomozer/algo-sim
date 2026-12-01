# Backend Core Handoff — Phase D.2 Closure (`targeted-runtime-optimization`)

> **Verdict đóng Phase D.2:** **`PHASE_D2_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`**
> **Đối tượng nhận bàn giao:** Session 1 (`feat/axo-coordinated-hybrid-integration` · Local SLM / Model 1) & Session 2 (`feat/geometry-capability-expansion` · Dynamic Construction Planner / Model 2).
> **Giới hạn thẩm quyền của Session hiện tại:** Kể từ campaign `operational-activation-release`, session hiện tại chấm dứt phát triển/tối ưu Backend lõi (AI, Parser, Source Gate, Registry, Planner, Exact Kernel, Dynamic Construction, Model 1/2, `CACHE_VERSION`, `backend/app/main.py`) và **không tự triển khai** `PHASE_D3_SCALABILITY_PLAN.md`. Hai session Backend chủ động đối soát các thay đổi D.2 trên `main` khi tích hợp công việc của mình.

---

## 1. Các Commit Phase D.2 Đã Tích Hợp Trên Local `main` (`7bafca6cc..5b1ebeddb`)

| # | Commit | Phạm vi & Tệp thay đổi | Ảnh hưởng tích hợp cho Session 1 & Session 2 |
|---|---|---|---|
| 1 | `7bafca6cc` | Đối soát baseline D.1 (`D1_BASELINE_RECONCILIATION_*`, `CORRECTED_PERFORMANCE_BASELINE.json`) | Không đụng mã nguồn. |
| 2 | `3941753d3` | `backend/app/accounts/{router,service}.py`, `backend/app/persistence/db.py`, `backend/app/ai/{hybrid_offline,typed_fact_next_extraction}.py`, `backend/app/main.py`, `backend/tests/test_d2_db_session_and_cache_opt.py` | **Chú ý Session 1/2:** `typed_fact_next_surface_fingerprint()` được memoize theo `SCHEMA_VERSION`, `hybrid_offline_policy()` bỏ tính thử legacy `"flat"` `preview_identity()` bị loại bỏ (`CACHE_VERSION` giữ nguyên), `S05_cache_lookup` chỉ đọc và dời cập nhật `hit_count` + `bump_metrics()` (single-statement `ON CONFLICT DO UPDATE` tại `db.py`) sang post-response `BackgroundTask` qua ContextVar `_analyze_bg_meta`. |
| 3 | `bc7a43436` | `backend/app/observability/single_flight.py`, `backend/app/main.py`, `backend/tests/test_d2_single_flight.py` | **Chú ý `backend/app/main.py`:** `_analyze_hybrid_route` dùng `SingleFlightGroup(max_entries=512)` key theo `(id(loop), cache_key, ...)` bọc riêng compute cache-miss sau cổng auth/quota, `deepcopy` kết quả, trả header `X-Algosim-Cache: coalesced`. |
| 4 | `84a2675a2` | `backend/app/ai/local_geometry_parser.py`, `backend/tests/test_d2_local_parser_perf.py` | **Chú ý Session 1:** `234` lệnh regex tĩnh được kéo lên thành `191` compiled regex cấp module, bỏ `re.escape(not_str)` compile động khi tách chiều cao, thêm `_RE_TRIG_KW_GUARD` trước 11 mẫu tỉ số lượng giác (`224 -> 2` runtime compiles; `120/120` bit-exact parity). |
| 5 | `c8a36bdd7` | `backend/app/simulation/geometry_functions/registry.py` | **Chú ý Session 1/2:** B06 Source Gate cache an toàn monkeypatch theo `(tuple(id(v) for v in REGISTRY.values()), tuple(id(v) for v in POINT_DEFINITIONS.values()))`, gom nhóm guard dùng chung `_mau_hoi_tat_ca_grouped()`, thêm `@lru_cache(maxsize=2048)` trên hàm thuần `_bo_cum()` (`Stage 8c -45.2%`). |
| 6 | `5d4f0b711`, `7ff8de329` | `frontend/src/utils/simulation-prefetch.ts`, `frontend/src/App.tsx`, `frontend/src/components/ProblemInput.tsx`, `frontend/src/utils/simulation-prefetch.test.ts`, `docs/CODE_INDEX.md` | Nạp trước chunk `SimulationWorkspace` + `controls` **sau** khi dispatch `POST /api/analyze`, giữ 0 eager Three.js trên Landing/Auth/Admin. |
| 7 | `fc311b237` | `backend/app/main.py`, `backend/tests/test_d2_{db_session_and_cache_opt,single_flight}.py` | Giữ đúng tên biến `response["route_d"]["status"] == "SERVED"` mà `test_visual_obligation_gate.py` kiểm tra; làm sạch 2 fixture literal trên HEAD. |
| 8 | `d9f5fb67a`, `ea706e08b`, `f76e902c9`, `5b1ebeddb` | `EVALUATION_CANDIDATE.json`, `candidate_lineage.json`, 3 C21 templates (`PENDING_OWNER_DECISION`), `targeted-runtime-optimization/*` | Candidate đóng băng tại `fc311b237` (`133` files, `tree_hash = 0443e2ad0d85706c…`, `CACHE_VERSION = 158`). |

---

## 2. Xung Đột Bề Mặt Tích Hợp Cần Hai Session Backend Lưu Ý Khi Merge

1. **`backend/app/main.py` & `CACHE_VERSION`:**
   - `main` hiện ở `CACHE_VERSION = 158` (`fc311b237`).
   - Theo kiểm tra chỉ đọc: nhánh `feat/geometry-capability-expansion` (Session 2) đang dùng `CACHE_VERSION = 161` và nhánh `feat/axo-coordinated-hybrid-integration` (Session 1) đang dùng `CACHE_VERSION = 163`.
   - Khi merge vào `main`, Session 1/2 chịu trách nhiệm rebase/reconcile `backend/app/main.py` (bảo toàn `_analyze_bg_meta`, read-only `S05_cache_lookup`, `SingleFlightGroup` và biến `response` cho `test_visual_obligation_gate.py`) và đồng bộ `cache_identity.lock.json` lên đúng phiên bản đã thống nhất — **session vận hành hiện tại không ghi đè ngược `158` lên nhánh của hai session.**
2. **`backend/app/ai/local_geometry_parser.py` & `backend/app/simulation/geometry_functions/registry.py`:**
   - Mọi quy tắc mới thêm bởi Session 1/2 nên tuân thủ mẫu biên dịch regex cấp module và giữ hàm `_bo_cum` thuần (hoặc giữ khóa identity trên `REGISTRY` / `POINT_DEFINITIONS`).

---

## 3. Bộ Kiểm Thử Hồi Quy D.2 Cần Bảo Toàn Khi Tích Hợp

- `backend/tests/test_d2_db_session_and_cache_opt.py` (`4` tests — SQLite & PG16)
- `backend/tests/test_d2_single_flight.py` (`14` tests — cô lập multi-user auth/quota/telemetry, huỷ/timeout, refusal non-caching, SQLite & PG16)
- `backend/tests/test_d2_local_parser_perf.py` (`2` tests — runtime compile budget & `120/120` bit-exact parity)
- `backend/tests/semantic_program/test_visual_obligation_gate.py` & `test_evaluation_candidate.py` (`118` tests)
- `backend/tests/test_model2_access_control.py` + `tests/geometry/test_axo_construction_v2_integrity_and_integration.py` + `tests/geometry/test_verified_construction_graph_and_planner.py` (`40` tests)
- `frontend/src/utils/simulation-prefetch.test.ts` (`3` tests)

---

## 4. Giới Hạn Kỹ Thuật Đã Ghi Nhận (Chuyển Giao Cho Session 1 & Session 2 — Không Xử Lý Trong `operational-activation-release`)

Theo [`TARGETED_RUNTIME_OPTIMIZATION_REPORT.md`](../targeted-runtime-optimization/TARGETED_RUNTIME_OPTIMIZATION_REPORT.md) và [`PHASE_D3_SCALABILITY_PLAN.md`](../targeted-runtime-optimization/PHASE_D3_SCALABILITY_PLAN.md):

1. **Model 1 grounding ceiling:** Trên 12 ca phân tầng của `Qwen3-0.6B-AxoV9-Q4_K_M`: `4/12` `extraction_ok`, `0/12` direct `canonical_payload` `SERVED`, `1/12` production `offline-lab` `SERVED`, `0/6` pure SLM không có parser reconcile (`SOURCE_OBJECT_MISMATCH`, `QUESTION_CONTEXT_UNSUPPORTED`).
2. **Local SLM serving throughput chưa đạt:** `end_to_end_successful_serving_throughput = INSUFFICIENT_SUCCESSFUL_WORKLOAD` (độc lập với lỗi D.1 harness dùng `wire_payload`).
3. **Local SLM CPU latency:** Trung bình `3,790.88 ms` (`25.37 tok/s` trên i5-11400H 6 nhân, `94%` thời gian ở token generation; `threads=6, ctx=2048, cache_prompt=True` đã tối ưu cho CPU).
4. **GPU acceleration chưa thử nghiệm:** GTX 1650 (`3,530 MiB` VRAM trống) chứa vừa model `378.3 MiB`, nhưng chỉ có binary CPU pinned (`llama-b12470-bin-win-cpu-x64`) được cấp phát (`GPU_ACCELERATION_NOT_EVALUATED_NO_PROVISIONED_GPU_BINARY`).
5. **Single-worker GIL ceiling:** Dù `c=1` uncached giảm `-68.0%` (`310.6 -> 99.3 ms`), một tiến trình uvicorn đơn vẫn chạm trần `5.9–10.3 SERVED RPS` tại `c=4..16` trên 10 bài hình học CPU-bound khác nhau.
6. **Phối hợp đa worker (distributed coordination):** `SingleFlightGroup` hiện chỉ ở mức tiến trình (`per-(loop, key)`); multi-worker Uvicorn/Gunicorn cần Redis/distributed single-flight, distributed rate-limiting & idempotency trước khi nâng `UVICORN_WORKERS > 1` (cũng như phân tán khoá phiên step-editor đang giữ trong tiến trình).
7. **Dynamic Planner optimization:** Tối ưu tốc độ Dynamic Construction Planner / Model 2 thuộc phạm vi Session 2.
8. **Ngân sách hiệu năng Production:** Chưa đạt toàn bộ mục tiêu uncached SLM / multi-worker concurrent miss theo kế hoạch D.3.

---

## 5. Mốc `main` Đã Công Bố Phục Vụ Tích Hợp Hai Session Backend (`operational-activation-execution`)

- **Published `main` SHA trên `origin/main` (mốc đồng bộ sản phẩm & tài liệu D.2):** `07c7a705c662e1d4e874e04b54cb4f889fc0c82d` (`43` commit đã push fast-forward từ `d482ae988`, `0` ahead / `0` behind; các commit báo cáo vận hành tiếp theo chỉ cập nhật tài liệu vận hành/nghiệm thu).
- **Product Candidate SHA:** `fc311b2376196638961617a9f19b17b53aa7fd37`
- **Measured System Identity:** `133` files · `tree_hash = 0443e2ad0d85706c…`
- **Cache Identity trên `main`:** `CACHE_VERSION = 158` (`f9df4bf0c8bd458a…`)

### Danh mục Thành phần Bắt buộc Đối chiếu Khi Tích hợp

1. SQL/session optimization (`db.py`, `_analyze_bg_meta`, read-only `S05_cache_lookup`).
2. Quota enforcement (`analysis_usage_ledger`, `atomic_consume_or_refuse_quota`).
3. Idempotency (`POST /api/analyze` `Idempotency-Key`, bảng `idempotency_keys`).
4. Single-flight (`backend/app/observability/single_flight.py`, `X-Algosim-Cache: coalesced`).
5. Route fingerprint memoization (`typed_fact_next_surface_fingerprint()`).
6. Local Parser regex optimization (module-level compiled regexes & `_RE_TRIG_KW_GUARD`).
7. Source Gate optimization (`_mau_hoi_tat_ca_grouped()`, `@lru_cache` trên `_bo_cum()`, identity guard trên `REGISTRY` / `POINT_DEFINITIONS`).
8. Visual Obligation Gate (`response["route_d"]["status"] == "SERVED"`).
9. Scene3D contract (`Scene3D` validation, lazy chunking).
10. Construction Steps & continuity.
11. Model 2 Step Editor RBAC (`canEditConstructionSteps`, `AXO_DYNAMIC_CONSTRUCTION_MODE`, `step_edit_*`).
12. Authentication, Admin & Account Lifecycle (Alembic `c7e3a1f9d2b4`, single Admin, Resend tokens).
13. Frontend compatibility (SPA relative `/api/...` + `credentials: "include"`, `frontend/vercel.json`, lazy-loading Three.js).

### Quy trình Tích hợp Tuần tự Bắt buộc cho Session 1 & Session 2

1. Đối chiếu trực tiếp với mốc `main` đã công bố trên `origin/main` (`git fetch origin main`).
2. Kiểm tra xung đột mã nguồn (nhất là `backend/app/main.py`, `registry.py`, `local_geometry_parser.py`, `backend/cache_identity.lock.json`).
3. Kiểm tra xung đột ngữ nghĩa (không làm hỏng read-only cache lookup, single-flight isolation, hay RBAC step-editor).
4. Bảo toàn toàn bộ các tối ưu Phase D.2 hợp lệ đã nghiệm thu trên `main`.
5. Chạy đầy đủ bộ hồi quy liên quan trên phiên bản đã tích hợp.
6. Thống nhất `CACHE_VERSION` và `cache_identity.lock.json` (**không** ép quay ngược `161`/`163` của nhánh Backend về `158`, và **không** coi số version lớn hơn tự nó là bằng chứng tương thích cache).
7. Đăng ký Research Candidate mới theo đúng quy trình `freeze_evaluation_candidate.py` khi có thay đổi hệ đo lường.
8. Tích hợp tuần tự từng nhánh vào `main`, tuyệt đối **không** merge đồng thời hai nhánh hoặc tự ý thao tác thay session kia.

---

## 6. Mốc `main` Đã Công Bố Sau Final Operational Release (`operational-final-closure`)

- **Published Product Deployment `main` SHA trên `origin/main`:** `49ee2b6f0bccef46beba640232ee58e0a3ac567c` (`12` commit fast-forward từ `094709b32`; các commit báo cáo tài liệu sau mốc này không sửa mã sản phẩm).
- **Published Product Provenance (`product_commit_sha`):** `67e44739c` (`fix(ux): surface logout failure toast and reconcile history clear timeout`).
- **Research Candidate Identity:** `133` files · `tree_hash = 2b325f166687bca1…` (`EVALUATION_CANDIDATE.json`, `candidate_lineage.json` tại `operational-final-closure`, không chuyển điểm lịch sử).
- **Cache Identity trên `main`:** `CACHE_VERSION = 158` (`f9df4bf0c8bd458a…`) — **không** ép hai nhánh Backend (`161`/`163`) hạ ngược về `158`.
- **PostgreSQL Alembic Revision:** `c7e3a1f9d2b4 (head)` (không thay đổi schema trong `operational-final-closure`).

### Thay Đổi Authentication, Accounts & Frontend Contracts Mới Cần Bảo Toàn Khi Tích Hợp

1. **Backend Accounts Token & Recovery Hardening (`bdaeb396d`):**
   - `backend/app/accounts/email_templates.py`, `router.py`, `tokens.py`: row-lock khôi phục mật khẩu (`FOR UPDATE`), khóa OTP xuyên resend theo cửa sổ 15 phút (`MAX_OTP_WINDOW_ATTEMPTS=10`), thu hồi chéo token reset/verify và thu hồi reset grant khi đổi mật khẩu.
2. **Frontend Authentication & Account Closure (`e4c0988fd`, `ad3ba6acf`, `1638c5354`, `3feba3e9d`, `67e44739c`):**
   - **Authentication UI Frozen (V16):** Concept B (`GeoPolyhedralAssemblySvg`) trên `/verify-email` và `/activate`, bỏ Stepper/Progress Bar, giữ Segmented OTP Input & các SVG Login/Register/Recovery/Landing.
   - **FG-01 (`AccountSettingsModal`):** Nút `#btn-acc-open-verify-email` cho tài khoản chưa xác minh non-admin đi thẳng `/verify-email` và reset trạng thái resend theo `[open, user?.id]`.
   - **FG-02 (`AuthGateModal`):** Hỗ trợ `Escape`, xóa input nhạy cảm khi đổi tab, `#btn-auth-gate-forgot`, ưu tiên điều hướng `mustChangePassword` → `/reset`, `"queued"|"pending"` → `/verify-email`, `admin` → `/admin`.
   - **FG-03 (`HistoryView` + `state/history.ts`):** `clearServerHistory(): Promise<boolean>`, khóa đồng thời `clearingAll`, và đối soát `fetchServerHistory()` khi `DELETE /api/history` lỗi/timeout để không báo xóa nhầm.
   - **FG-04 (`state/auth.ts`, `TopNav`, `LeftSidebar`, `AdminWorkspaceView`, `/account`):** `logout(): Promise<boolean>` fail-closed + error toast `#auth-logout-failed` khi máy chủ/mạng lỗi, chỉ dọn `intendedDestination` / draft attachments và chuyển về guest sau khi thu hồi phiên xác nhận xong.

### Bộ Kiểm Thử Đối Chứng Bắt Buộc Sau Khi Hai Session Backend Tích Hợp Lên `main`

- Frontend full regression & build: `npx tsc -b`, `npm run build`, `npx vitest run --maxWorkers=2` (baseline hiện tại `200/200` files, `2359/2359` tests — chú ý giữ nguyên `navigation-account-and-history.test.tsx` tests `8a`–`8d` và `auth-account-recovery.test.tsx`).
- Backend Auth/Accounts/RBAC/Publication safety: `pytest tests/test_auth_api.py tests/test_auth_account_recovery.py tests/test_account_lifecycle_regression.py tests/test_admin_notifications_and_activation.py tests/test_model2_access_control.py`, `freeze_evaluation_candidate.py --verify`, và `check_publication_safety.py --head`.

