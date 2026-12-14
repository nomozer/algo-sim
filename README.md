# Nghiên cứu và xây dựng hệ thống mô phỏng 3D hình học không gian

Khoá luận. Học sinh nhập một bài hình học không gian bằng **tiếng Việt**; hệ thống dựng lại hình trong không gian ba chiều, chạy từng bước dựng, và trả lời bằng **số chính xác tuyệt đối** — không làm tròn ở bất kỳ đâu.

**[Hệ thống làm gì](#1-hệ-thống-làm-gì) · [Chức năng](#2-chức-năng-chính) · [Giới hạn](#3-giới-hạn-chính) · [Chạy nhanh](#4-chạy-nhanh) · [Tài liệu](#5-tài-liệu)**

---

## 1. Hệ thống làm gì

**AI đọc đề, engine tất định diễn hoạt.** Mục tiêu của sản phẩm là **mô phỏng 3D hình học không gian tương tác**, không phải hệ thống tự động giải và chứng minh mọi bài toán.

Kiến trúc xử lý chính thức trên `POST /api/analyze` là **Hybrid `/4`** (`HYBRID_ROUTE_MODE = local-only-scoped` mặc định, `0` lượt gọi AI đám mây; tuyến `LLM_ONLY`, `Adapter /3` và `Compiler C` cũ đã gỡ bỏ):

```text
đề tiếng Việt
   → Model 1 nội địa: trích xuất → TypedFactNext /2 (dữ kiện, quan hệ, mục tiêu + trích dẫn nguyên văn)
   ─────────────────── từ đây trở đi KHÔNG có LLM ───────────────────
   → Source Gate (xác minh trích dẫn nguồn, vai trò mệnh đề, phủ định, số đo)
   → FactGraph & Planner /26 (tất định tự chọn và phối hợp hàm từ Registry /33)
   → Exact Kernel /24 (khung affine + metric Gram chính xác Fraction / Radical + chứng chỉ hình học)
   → Adapter /4 (kiểm định Scene3D + bước dựng tích lũy liên tục + ký hiệu hình học + kết quả chính xác)
   → Scene3D + 2D Illustration + Construction Steps + Results
```

Chi tiết kiến trúc xem tại [`docs/architecture/overview.md`](docs/architecture/overview.md) và [`docs/reference/data-contracts.md`](docs/reference/data-contracts.md).

---

## 2. Chức năng chính

- Dựng hình 3D & minh hoạ 2D đồng nhất từ đề: điểm, đoạn, mặt phẳng, đa giác, khối đa diện, khối tròn xoay cơ bản, thiết diện, hình chiếu, giao tuyến, mặt cầu ngoại tiếp/nội tiếp.
- Đo chính xác: khoảng cách, góc (dưới dạng `cos`/`cos²`/độ chuẩn), diện tích, thể tích — đáp số dạng `3√89/5`, không làm tròn thập phân.
- Tua từng bước dựng theo ngữ nghĩa: nét thấy liền, nét khuất đứt, ký hiệu góc vuông / vạch bằng nhau / mặt phẳng phụ xuất hiện và thu hồi đúng vòng đời từng bước.
- Từ chối có cấu trúc khi đề thiếu dữ kiện, mâu thuẫn hoặc ngoài phạm vi năng lực (`backend/app/simulation/product_capability.py`).
- Lưu cá nhân, chia sẻ chỉ-đọc `/s/<share_id>`, và Trình sửa bước dựng cho Giáo viên (RBAC).

---

## 3. Giới hạn chính

- Chỉ phục vụ các bài biểu diễn được trong thư viện toán tử và ngữ pháp nguồn đã đăng ký (`Registry /33`); không giải mọi bài hình học không gian tuỳ ý.
- Kiểm định độc lập `H-1` chưa đo (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`); ảnh chụp trực tiếp tạm khoá fail-closed trong `local-only-scoped` (`TEXT_ONLY_LOCAL_MODEL1`); triển khai backend VPS thực địa chưa thực hiện (`PRODUCTION_DEPLOYMENT_VERIFIED = NO`).
- Mọi giới hạn đang mở được theo dõi tại [`docs/OPEN_ISSUES.md`](docs/OPEN_ISSUES.md) và [`docs/research/CLAIM_EVIDENCE_MAP.md`](docs/research/CLAIM_EVIDENCE_MAP.md).

---

## 4. Chạy nhanh

Yêu cầu: Python 3.12+ (`backend/.venv`), Node 20+ (`frontend/node_modules`). Hướng dẫn đầy đủ xem tại [`docs/development/setup.md`](docs/development/setup.md).

```bash
# --- Frontend (http://localhost:3000) ---
cd frontend && npm ci && npm run dev

# --- Backend (http://127.0.0.1:8000) ---
cd backend && .venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# --- Kiểm thử offline (0 lượt gọi AI) ---
cd backend  && .venv\Scripts\python.exe -m pytest -q
cd frontend && npx vitest run && npm run build
```

---

## 5. Tài liệu

- [`AGENTS.md`](AGENTS.md) & [`docs/RULES.md`](docs/RULES.md) — quy tắc cốt lõi, scope guard, Graphify workflow và 9 nguyên tắc kỹ thuật bền vững.
- [`docs/README.md`](docs/README.md) — cổng tài liệu sống: kiến trúc ([`overview.md`](docs/architecture/overview.md)), thiết kế 2D/3D ([`design-system.md`](docs/frontend/design-system.md)), phát triển ([`setup.md`](docs/development/setup.md), [`testing.md`](docs/development/testing.md), [`storage.md`](docs/development/storage.md)), tham chiếu ([`configuration.md`](docs/reference/configuration.md), [`data-contracts.md`](docs/reference/data-contracts.md)), đánh giá & tái lập ([`results.md`](docs/evaluation/results.md), [`reproducibility.md`](docs/evaluation/reproducibility.md)), triển khai ([`production.md`](docs/deployment/production.md)).
- [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`CHANGELOG.md`](CHANGELOG.md) — quy trình đóng góp Reuse-First và nhật ký phiên bản.
