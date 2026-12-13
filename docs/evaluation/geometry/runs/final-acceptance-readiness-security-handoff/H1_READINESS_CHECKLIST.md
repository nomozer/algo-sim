# Danh sách Kiểm tra Điều kiện Mở Kiểm định Độc lập `H-1` (`H1_READINESS_CHECKLIST.md`)

- **Trạng thái `H-1` hiện hành:** `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`
- **Cam kết toàn vẹn:** Bộ đề `H-1` và kho chuẩn không bị đọc, không bị chỉnh sửa và không bị dùng trong bất kỳ thử nghiệm nào của phiên này.
- **Đánh giá sẵn sàng hiện tại:** `Exit B — TECHNICALLY_QUALIFIED_DEPENDENCY_PENDING` (chưa đủ điều kiện mở `H-1` cho tới khi khép 3 cổng phụ thuộc bên dưới).

## 1. Các cổng kỹ thuật đã kiểm chứng

| Cổng / Bề mặt | Subject kiểm chứng | Trạng thái | Tóm tắt bằng chứng |
|---|---|---|---|
| **C167 Freeze Integrity** | `27c6bfad7` (product `6686bf69c`) | PASS (Preserved) | `freeze_evaluation_candidate.py --verify-historical` PASS; `EVALUATION_CANDIDATE.json` & `C166` nguyên vẹn; `22/22` `SHA256SUMS.txt` |
| **L6 Closed-Loop & Semantic Quality** | `9f9c95593` (backend trùng `5a1797f31`) | PASS | `14/14` pytest + `211/211` plans (`L1=L2=L4=L6=211/211`, `0` phụ thừa/trùng/rò ID/empty step, `0` lỗi đổi cách) |
| **Frontend Vitest & Typecheck/Build** | `5a1797f31` | PASS | `224/224` files (`2,505/2,505` tests), `tsc -b` 0 lỗi, `vite build` cô lập thành công (`5.34s`) |
| **PostgreSQL 16 Live Persistence** | `9f9c95593` (backend trùng `5a1797f31`) | PASS | `21/21` `@pytest.mark.postgres` PASS (`305.72s`), `PG_PROCS = 0` |
| **Docker Linux `4c/4G --network none` P11** | `5a1797f31` | PASS | `LINUX_4C4G_P11_PASS`: `7/7` Teacher (incl. `P13A-PAR-08` `cos²=3/4` via `LOCAL_SLM_GROUNDED`), `3/3` parallel Student zero-leak, peak `1105.77 MiB`, `oom=0`, `0` tiến trình sót |
| **Chromium E2E & Visual Audit** | `5a1797f31` | PASS | `BROWSER_E2E_ALL_PASS` (`0` page/console/external errors, `7/7` ảnh chụp đã kiểm tra trực quan, Persistence & RBAC xác nhận) |
| **Full T3 Product Gate** | `27c6bfad7` (C167) | PASS (Inherited; cần chạy lại nếu đóng băng `C168`) | `16,707` passed, `11` skipped, `34` deselected (21 PG16 + 13 external), `13` xfailed, `0` failed trong `2929.0s` |

## 2. Các điều kiện còn chặn trước khi mở `H-1`

1. **[BLOCKER-H1-01] Bàn giao và tích hợp Product Security (`feat/product-security-hardening`):** hiện vẫn ở `126af3a21063ce30faea4d6ecb0ccee453680d07` (`NOT_YET_HANDED_OFF_UNCOMMITTED_WIP`). Không nên đánh giá `H-1` cuối trên mã sản phẩm chưa có lớp gia cố bảo mật.
2. **[BLOCKER-H1-02] Quyết định đóng băng Subject cuối (`C167` vs `C168`):** `5a1797f31` sửa 5 lỗi thực tế so với `27c6bfad7` (`tree_hash` dịch chuyển `9521f544490d8454...` -> `fecfdfd5ddd605d4...`, bề mặt `presentation_surface` & `role_projection_surface`). Owner cần chọn sau khi hợp nhất Product Security: đóng băng chính thức Candidate `168` (`CACHE_VERSION = "168"`) + chạy Full T3 1-shot rồi mới mở `H-1`.
3. **[BLOCKER-H1-03] Phê duyệt mở `H-1` từ Owner & Ngân sách Live AI:** theo quy định, việc mở khóa và chạy `H-1` chỉ được phép thực hiện sau khi Owner chỉ đạo rõ ràng và chốt ngân sách đo lường (nếu có pha `live` Gemini).

## 3. Quy tắc bất biến khi tới lúc mở `H-1`

- Chạy **đúng 1 lần (1-shot)** trên commit đã đóng băng chính thức (`cay_lam_viec_sach = true`), không tinh chỉnh toán tử, prompt, hay trọng số dựa trên kết quả `H-1`.
- Giữ nguyên ranh giới khoa học: `Rel98` (`v5_shipped` / `optimized`), `operator_contract_hash = a6dd514b48a50638`, `operator_contract_hash_v2 = be5d09cbf387319c`, `AXO_VACL_MODE = "off"`, `p11-r2-mixed-q5_k_m` (`capability_dual_v10_r2`, profile `p4`, recovery `off`).
