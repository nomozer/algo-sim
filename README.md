# Nghiên cứu và xây dựng hệ thống mô phỏng 3D hình học không gian

Khoá luận về mô phỏng hình học không gian. Học sinh nhập đề bằng **tiếng Việt**, xem hình trong không gian ba chiều và tua từng bước dựng. Các đại lượng có đủ dữ kiện được nhân hình học tính và chứng nhận theo dạng chính xác.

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
   → Scene3D (mô phỏng dựng hình 3D duy nhất trong workspace; 2D chỉ minh họa thẻ thư viện) + Construction Steps + Results
```

Chi tiết kiến trúc xem tại [`docs/architecture/overview.md`](docs/architecture/overview.md) và [`docs/reference/data-contracts.md`](docs/reference/data-contracts.md).

---

## 2. Chức năng chính

- Mô phỏng dựng hình 3D tương tác (công cụ mô phỏng duy nhất trong workspace; lớp minh hoạ 2D chỉ dùng cho thẻ thư viện và thumbnail tĩnh) từ đề tiếng Việt: điểm, đoạn, mặt phẳng, đa giác, khối đa diện, khối tròn xoay cơ bản, thiết diện, hình chiếu, giao tuyến, mặt cầu ngoại tiếp/nội tiếp.
- Đo chính xác: khoảng cách, góc (dưới dạng `cos`/`cos²`/độ chuẩn), diện tích, thể tích — đáp số dạng `3√89/5`, không làm tròn thập phân.
- Tua từng bước dựng theo ngữ nghĩa: nét thấy liền, nét khuất đứt, ký hiệu góc vuông / vạch bằng nhau / mặt phẳng phụ xuất hiện và thu hồi đúng vòng đời từng bước.
- Từ chối có cấu trúc khi đề thiếu dữ kiện, mâu thuẫn hoặc ngoài phạm vi năng lực (`backend/app/simulation/product_capability.py`).
- Lưu cá nhân, chia sẻ chỉ-đọc `/s/<share_id>`, và Trình sửa bước dựng cho Giáo viên (RBAC).

---

## 3. Giới hạn chính

- Chỉ phục vụ các bài biểu diễn được trong thư viện toán tử và ngữ pháp nguồn đã đăng ký (`Registry /33`); không giải mọi bài hình học không gian tuỳ ý.
- Kiểm định độc lập `H-1` chưa đo (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`); ảnh chụp trực tiếp tạm khoá fail-closed trong `local-only-scoped` (`TEXT_ONLY_LOCAL_MODEL1`); triển khai backend VPS thực địa chưa thực hiện (`PRODUCTION_DEPLOYMENT_VERIFIED = NO`).
- Mọi giới hạn đang mở được theo dõi tại [`docs/OPEN_ISSUES.md`](docs/OPEN_ISSUES.md); trạng thái bàn giao và kiểm chuẩn hiện hành nằm ở [`docs/CURRENT_STATE.md`](docs/CURRENT_STATE.md). (Bản thảo bài báo và khóa luận 3 chương được quản lý độc lập ngoài kho sản phẩm tại `research-paper/`, bằng chứng thực nghiệm và trọng số nằm tại `<storage_root>/`.)

---

## 4. Chạy nhanh

Dùng Python 3.12 và Node.js 22 theo [hướng dẫn cài đặt](docs/development/setup.md). Chạy frontend ở `http://localhost:3000` và backend ở `http://127.0.0.1:8000` trong hai terminal. Các lệnh kiểm thử offline và build nằm trong [hướng dẫn kiểm thử](docs/development/testing.md).

---

## 5. Tài liệu

- [`AGENTS.md`](AGENTS.md) & [`docs/RULES.md`](docs/RULES.md) — quy tắc cốt lõi, scope guard, Graphify workflow và các nguyên tắc kỹ thuật bền vững (gồm bảo toàn nội dung đã nghiệm thu).
- [`docs/README.md`](docs/README.md) — cổng tài liệu sống: kiến trúc ([`overview.md`](docs/architecture/overview.md)), thiết kế Scene3D & ranh giới minh họa 2D ([`design-system.md`](docs/frontend/design-system.md)), phát triển ([`setup.md`](docs/development/setup.md), [`testing.md`](docs/development/testing.md), [`storage.md`](docs/development/storage.md)), tham chiếu ([`configuration.md`](docs/reference/configuration.md), [`data-contracts.md`](docs/reference/data-contracts.md)), đánh giá & tái lập ([`results.md`](docs/evaluation/results.md), [`reproducibility.md`](docs/evaluation/reproducibility.md)), triển khai ([`production.md`](docs/deployment/production.md)).
- [`.github/CONTRIBUTING.md`](.github/CONTRIBUTING.md) · [`docs/reference/changelog.md`](docs/reference/changelog.md) · [`.github/SECURITY.md`](.github/SECURITY.md) · [`CITATION.cff`](CITATION.cff) — quy trình đóng góp Reuse-First, nhật ký phiên bản, chính sách bảo mật và thông tin trích dẫn. (Giấy phép `LICENSE` đang chờ quyết định chính thức của Owner về tương thích phụ thuộc bên thứ ba và dữ liệu trích đề SGK.)
