# Danh sách Kiểm tra Điều kiện Mở Kiểm định Độc lập `H-1` (`H1_READINESS_CHECKLIST.md`)

- **Trạng thái `H-1` hiện hành:** `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`
- **Cam kết toàn vẹn:** Bộ đề `H-1` và kho chuẩn không bị đọc, không bị chỉnh sửa và không bị dùng trong bất kỳ thử nghiệm nào của phiên này.
- **Đánh giá sẵn sàng hiện tại:** **`TECHNICALLY_QUALIFIED_APPROVAL_PENDING`** — Toàn bộ điều kiện kỹ thuật trước `H-1` trên **Candidate 168** (`0d12515989a7863344449bf13f0c8af72acb1098`) đã đạt; chỉ còn chờ quyết định mở `H-1` và phê duyệt ngân sách của Owner.

## 1. Các cổng kỹ thuật đã đóng trên Frozen Candidate 168 (`0d1251598` / product `fae8aa4c3`)

| Cổng / Bề mặt | Subject kiểm chứng | Trạng thái | Tóm tắt bằng chứng |
|---|---|---|---|
| **Product Security Integration (`b49cfc8b9`/`266efa91f`) & `main` UI (`3f049e758`)** | Tích hợp vào `0d1251598` | CLOSED | Toàn bộ lớp gia cố Product Security (`d1fc601af`, `branding.py`, `ingestion/admission.py`, F-01–F-14, F-11 `/api/diagnostics/runtime` separation) và UI `64cd61b9c` đã tích hợp & kiểm định đầy đủ trên C168 |
| **Candidate 168 Freeze & Cache Lock** | Freeze `52179f15d` · Head `0d1251598` | PASS | `187` files (`61b39143959eb8f8...`), `CACHE_VERSION = "168"` (`57ad012388ff078c...`), `freeze --verify` exit `0`, `--verify-historical` exit `0`, `lock_cache_identity --verify` exit `0`, `215/215` guard suites; `C166` & `C167` nguyên vẹn trong `archive/` |
| **Authoritative Full T3 Gate (`full-gate.mjs`)** | `0d1251598` | `FULL_PRODUCT_GATE_PASS` | `3,098.4s`: Backend `16,750 passed, 11 skipped, 35 deselected, 13 xfailed, 0 failed`; Frontend Vitest `227 files, 2,530 tests passed`; `tsc -b && vite build` `5.16s`; demo `5/5 + 1/1`; crash `6/6`, `0` 500s |
| **L6 Closed-Loop & Semantic Quality** | `0d1251598` | PASS | `14/14` pytest (`2.56s`) + `211/211` plans (`L1=L2=L4=L6=211/211`, `0` phụ thừa/trùng/rò ID/empty step, `0` lỗi đổi cách), `Selected_MS_V1_Integrated` & `k2_k4` (`20/20`, `41` plans) PASS |
| **PostgreSQL 16 Live Persistence** | `0d1251598` | PASS | `22/22` `@pytest.mark.postgres` PASS (`231.31s`, `16,787 deselected`), `PG_PROCS = 0` |
| **Chromium E2E & Visual Audit** | `0d1251598` | `BROWSER_E2E_ALL_PASS` | `12/12` PNG đã kiểm tra trực quan (`03a`/`03b`/`03c` quay đường tròn lớn trục `OX` `axisDot=0.000e+0`), `0` page/console/external errors, F-11 `403/200`, `TEXT_ONLY_LOCAL_MODEL1` DOCX/PDF/PNG verified |
| **Docker Linux `4c/4G --network none` P11** | `0d1251598` | `LINUX_4C4G_P11_PASS` | `34.39s`, `7/7` Teacher (incl. `P13A-PAR-08` `cos²=3/4` via `LOCAL_SLM_GROUNDED`), `3/3` parallel Student (`ATTACHED` zero-leak), F-11 `403/200`, peak `1,133.58 MiB`, `oom=0`, `remaining_child_procs=[]` |

## 2. Quyết định còn chờ trước khi mở `H-1`

1. **[GATE-H1-OWNER] Phê duyệt mở `H-1` từ Owner & Chốt cấu hình / ngân sách đo lường:** toàn bộ blocker kỹ thuật trước đây (`BLOCKER-H1-01` Product Security, `BLOCKER-H1-02` C168 freeze + Full T3) đã **ĐÓNG**. Chỉ còn quyết định của Owner phê duyệt chạy 1-shot `H-1` trên đúng subject Candidate `168` (`52179f15d` / product `fae8aa4c3`) với OCR scope hiện hành (`TEXT_ONLY_LOCAL_MODEL1`) và ngân sách pha live (nếu áp dụng).

## 3. Quy tắc bất biến khi tới lúc mở `H-1`

- Chạy **đúng 1 lần (1-shot)** trên commit đóng băng chính thức (`cay_lam_viec_sach = true`), không tinh chỉnh toán tử, prompt, ngưỡng, hay trọng số sau khi xem kết quả `H-1`.
- Phân tách rõ mặc định phát hành (`HYBRID_ROUTE_MODE="local-only-scoped"`, `DEFAULT_SEARCH_ENGINE="optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE="v5_shipped"`, `V9_LOCAL_SLM_MODEL_KEY="qwen3-0.6b-axo-v9-q4_k_m"`, `AXO_VACL_MODE="off"`) với cấu hình kiểm chuẩn opt-in (`p11-r2-mixed-q5_k_m`, `capability_dual_v10_r2`, profile `p4`, recovery `off`, `Rel98` SHA `efc30dde...`, weights `3417fb26...`, `operator_contract_hash = a6dd514b48a50638`, `operator_contract_hash_v2 = be5d09cbf387319c`).
- Không đánh đồng `SERVED` với strict semantic correctness (Model 1 vẫn còn giới hạn semantic generalization ở một số cách diễn đạt phức hợp ngoài miền chuẩn hóa).
