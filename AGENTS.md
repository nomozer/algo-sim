# AGENTS.md — AlgoSim Agent Entry Point & Safety Rules

> Entry point ngắn gọn cho Coding Agents & AI Sessions. Quy tắc chi tiết, scope guard và PRE-FLIGHT nằm tại [`docs/RULES.md`](docs/RULES.md).
> Nếu tài liệu mâu thuẫn với code hoặc test thật: **CODE/TESTS THẮNG** ([`docs/RULES.md`](docs/RULES.md) §1).

---

## 1. Thứ Tự Đọc Bắt Buộc

1. `AGENTS.md` và [`docs/RULES.md`](docs/RULES.md)
2. [`docs/AI_CONTEXT_BUNDLE.md`](docs/AI_CONTEXT_BUNDLE.md) · [`docs/architecture/overview.md`](docs/architecture/overview.md)
3. [`docs/CURRENT_STATE.md`](docs/CURRENT_STATE.md) · [`docs/OPEN_ISSUES.md`](docs/OPEN_ISSUES.md) · [`docs/ROADMAP.md`](docs/ROADMAP.md)
4. [`docs/CODE_INDEX.md`](docs/CODE_INDEX.md) · [`docs/EVIDENCE_INDEX.md`](docs/EVIDENCE_INDEX.md)
5. Code và test thực tế liên quan trực tiếp (bắt buộc mở file trước khi sửa).

---

## 2. Git & Working Tree Safety

- **Bảo toàn thay đổi của user:** Không sửa, restore, stage hay commit thay đổi ngoài phạm vi nhiệm vụ.
- **Staging Allowlist:** Luôn dùng `git add <file>` cụ thể (cấm `git add .` / `-A`); kiểm `git diff --cached --name-only` trước khi commit.
- **Nhánh & Lịch sử:** Làm việc trên nhánh được chỉ định; không merge `main`, không push và không sửa lịch sử (`commit --amend`, `rebase`, force-push) khi chưa được Owner cho phép rõ ràng.
- **Run & Branch Naming:** Việc mới rẽ từ `main` đã cập nhật; đặt tên run theo việc, không dùng `W1`/`W2` trần trong manifest hay chỉ mục ([`docs/evaluation/RUN_NAMING.md`](docs/evaluation/RUN_NAMING.md)).

---

## 3. Architecture & Fail-Closed Contract (`Hybrid /4`)

- **Pipeline chính thức trên `POST /api/analyze` (`backend/app/main.py`):**
  `Vietnamese Problem → Model 1 (TypedFactNext /2) → Source Gate → FactGraph & Planner /26 → Registry /33 → Exact Kernel /24 → Adapter /4 → Scene3D + Construction Steps + Results`
  - **Model 1 (`local-only-scoped`, mặc định phát hành):** chỉ trích xuất JSON dữ kiện, quan hệ và mục tiêu theo `TypedFactNext /2` (`typed-fact-next/2` qua `bridge_v2`), kèm trích dẫn nguyên văn; tuyệt đối không sinh hay sửa chương trình giải theo từng đề.
  - **Chế độ route (`hybrid_route_mode()`):** chỉ cho phép `local-only-scoped` (mặc định, 0 cloud call), `local-slm`, `offline-lab`, `local-only-general`, `staging-replay`. Các chế độ cloud/legacy đã ngừng (`live`, `local-first`, `local-shadow`, `off` hoặc giá trị lạ) fail-closed HTTP `503 INVALID_HYBRID_ROUTE_MODE`.
  - **Tất định sau trích xuất:** `registry.kiem_nguon` (Source Gate) → `planner.py` → `engine.py` (`Fraction`, `Radical`, metric Gram) → `adapter4_route.py` (`hybrid-simulation-adapter/4`, `CACHE_VERSION` hiện hành trong `backend/app/main.py`) + `construction_continuity.py`.
  - **`RequestContract` (`semantic_program/route.py::verify_and_compile`):** chỉ giữ vai trò tương thích nội bộ (`COMPATIBILITY_REQUIRED`, `LEGACY_FULLY_RETIRED = NO`), không phải đầu ra LLM. `LLM_ONLY`, `Adapter /3` và `Compiler C` đã xóa (`LEGACY_EXECUTION_RETIRED = YES`).
  - **Không hardcode:** Cấm hardcode case ID, tên đỉnh, tọa độ hoặc đáp án kỳ vọng vào mã sản phẩm.
- **Fail-closed theo enum/schema thực tế (`backend/app/`):**
  - `MISSING_DATA` → `failure_category="insufficient_specification"` (`MISSING_DIMENSION`, `UNDERDETERMINED_POINT`, `AMBIGUOUS_FACT`, …).
  - `INVALID_DATA` → `failure_category="geometry_generation_failed"` (`INCONSISTENT_FACTS`, `DEGENERATE_SOLID`, `LINES_NOT_SKEW`, …); lỗi đối chiếu nguồn → `verification_gap`.
  - `CAPABILITY` / ngoài miền → cổng miền trả `GATE_OUT_OF_SCOPE` (`status="unsupported"`); ngoài thư viện hàm → `failure_category="capability_gap"`.
  - `INFRASTRUCTURE_FAILURE` → HTTP `502`/`503`/`504` (`Cache-Control: no-store`, không ghi cache).
- **Giới hạn kiểm chứng:** Xem trạng thái cập nhật tại [`docs/CURRENT_STATE.md`](docs/CURRENT_STATE.md) và [`docs/MIGRATION_CHECKLIST.md`](docs/MIGRATION_CHECKLIST.md). Không suy diễn kết quả nội bộ thành kiểm định độc lập `H-1`.

---

## 4. Evidence, Living Documentation & Test Reusability

- **Quy trình tài liệu Reuse-First / No-Report-by-Default (7 bước bắt buộc):**
  1. Xác định tài liệu sống hiện có liên quan đến nhiệm vụ ([`docs/README.md`](docs/README.md)).
  2. Chỉ đọc phần nội dung cần thiết cho thay đổi.
  3. Cập nhật trực tiếp tài liệu chuẩn tắc đang quản lý chủ đề nếu đổi thông tin lâu dài (`architecture/`, `development/`, `reference/`, `evaluation/`, `deployment/`, `frontend/`, `OPEN_ISSUES.md`, `CURRENT_STATE.md`).
  4. Chỉ tạo tài liệu mới khi chưa có chủ sở hữu phù hợp (không tạo báo cáo `runs/`, `REPORT.md`, `HANDOFF.md`, `run.json` hay ADR cho việc thường ngày).
  5. Hợp nhất hoặc gỡ bỏ nội dung bị thay thế khi không cần bảo toàn lịch sử.
  6. Kiểm tra liên kết, `check_publication_safety.py`, `audit_docs_information_architecture.py` và các guard liên quan.
  7. Báo cáo kết quả nhiệm vụ thông thường trực tiếp trong hội thoại.
- **Tái sử dụng kiểm thử & harness:** Bổ sung regression test vào suite miền sẵn có (không tạo suite theo tên task/session); không làm yếu assertion hay gộp test làm mất ranh giới nghiên cứu `H-1`; harness dùng chung đặt tại `backend/scripts/` và đăng ký trong [`docs/CODE_INDEX.md`](docs/CODE_INDEX.md).
- **Bảo toàn bằng chứng đang dùng:** Không sửa byte artifact/manifest còn làm căn cứ sản phẩm hoặc nghiên cứu; đính chính sai sót qua run mới + `CORRECTED_BY` trong [`docs/EVIDENCE_INDEX.md`](docs/EVIDENCE_INDEX.md). Nháp `.superpowers/` và phê duyệt `APPROVED_BY_USER` chỉ thuộc về con người.
- **Trung thực & bảo mật:** Thiếu/lỗi đo ghi `UNKNOWN` hoặc `NOT_RECOVERABLE` (không gán `0`); khẳng định `PROVED` cần hash bằng chứng máy; cấm lưu API key, token, traceback thô hay đường dẫn cá nhân vào Git (kiểm tự động qua `check_publication_safety.py`, CI và hygiene tests).

---

## 5. Storage Governance & Link-Safe Cleanup (11 Bước)

- Tài sản dùng chung tham chiếu qua `<storage_root>` (`<storage_root>/storage-manifest.json` và `governance/STORAGE_POLICY.md`); giải quyết đường dẫn runtime SLM qua `resolve_local_slm_cache_dir()`, không phụ thuộc junction/user path cứng.
- **Quy trình bắt buộc khi dọn thư mục / retire worktree (11 bước an toàn link):**
  1. Xác định ownership và tiến trình/handle đang mở.
  2. Kiểm tra `git worktree list --porcelain` và active sessions.
  3. Liệt kê mọi NTFS junction / symlink **không đệ quy xuyên link** (`os.scandir`/`lstat`).
  4. Phân giải canonical target, phân loại `protected_assets` (`.venv`, `node_modules`, models, datasets, archives).
  5. Xác minh checkpoint/provenance & checksum khôi phục.
  6. **Tháo link trước khi xóa cây** (`[System.IO.Directory]::Delete($link, $false)` trên Windows hoặc `os.unlink` / `os.rmdir`).
  7. Xác minh mọi canonical target còn nguyên vẹn trước và sau khi xóa cây thư mục.
- **Cấm tuyệt đối:** Không `rm -rf`, `Remove-Item -Recurse`, `shutil.rmtree` hay `git worktree remove` trên cây chưa tháo junction; không chạy `takeown`/nới ACL để xóa vùng chưa xác minh.

---

## 6. Tự Chủ Có Giới Hạn & Kiểm Chứng

- Chủ động truy nguyên nhân gốc trên cả lớp bài toán và khóa bằng regression test / validator dùng chung; **bắt buộc chờ Owner** trước khi đổi đề tài, kiến trúc lớn, chính sách bảo mật/dữ liệu, hạ tiêu chí nghiệm thu, thao tác phá hủy không khôi phục, hoặc merge/push/deploy ngoài quyền cấp.
- Phân biệt rõ `đã triển khai` / `đã kiểm thử` / `đã xác minh độc lập` / `đã phát hành`; kiểm chứng theo bằng chứng chạy thực tế trên ứng viên cuối.
