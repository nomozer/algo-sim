# Axo

Hệ thống mô phỏng dựng hình không gian 3D tương tác từ đề bài tiếng Việt, kết hợp trí tuệ nhân tạo cục bộ với lập kế hoạch hướng mục tiêu và nhân hình học đại số chính xác.

## 1. Giới thiệu

Axo giúp học sinh và giáo viên quan sát, tua từng bước và tương tác trực tiếp với quá trình dựng hình không gian 3D ngay từ đề bài hình học tiếng Việt (chương trình Toán THPT).

Kiến trúc của Axo tách biệt rõ vai trò giữa trí tuệ nhân tạo và tính toán toán học:

- **AI cục bộ** đọc đề tiếng Việt để trích xuất dữ kiện, quan hệ hình học và mục tiêu có căn cứ trích dẫn nguyên văn.
- **Bộ lập kế hoạch hướng mục tiêu** kết hợp chính sách xếp hạng bước dựng để tìm các phương án dựng hợp lệ và dễ theo dõi.
- **Nhân hình học chính xác** tính toán bằng đại số chính xác (phân số, căn thức, metric), kiểm chứng tính hợp lệ từng bước và biên dịch sang không gian 3D tương tác.

Axo tập trung vào mô phỏng quá trình dựng hình trong phạm vi các khối hình, quan hệ và mục tiêu đã hỗ trợ; hệ thống không giải mọi bài toán hình học tùy ý và sẽ từ chối có cấu trúc khi đề bài thiếu dữ kiện, mâu thuẫn hoặc nằm ngoài phạm vi.

## 2. Tính năng chính

- **Mô phỏng dựng hình 3D từng bước:** Hỗ trợ hình chóp, lăng trụ, hình hộp, lập phương, hình nón, hình trụ, mặt cầu, thiết diện, giao tuyến, hình chiếu, khoảng cách, góc và mặt cầu nội tiếp/ngoại tiếp.
- **Nhiều phương án dựng và ngữ nghĩa sư phạm:** Sinh và xếp hạng các phương án dựng khác nhau khi có căn cứ hình học; quản lý tự động nét thấy/nét khuất, ký hiệu góc vuông, đoạn bằng nhau, mặt phẳng phụ và lời giải thích chọn lọc theo từng bước.
- **Tương tác 3D trực tiếp:** Xoay, thu phóng, cô lập đối tượng, tua tiến/lùi bước dựng và kéo thay đổi tham số hình học cục bộ có bảo toàn ràng buộc, kèm khôi phục một chạm.
- **Tính toán đại số chính xác:** Xuất giá trị khoảng cách, góc, diện tích, thể tích dạng chính xác khi đủ dữ kiện; hỗ trợ nhập đề dạng văn bản, `.docx` và `.pdf` có lớp văn bản.
- **Thư viện, chia sẻ và chỉnh sửa bước dựng:** Tích hợp thư viện bài mẫu, lịch sử làm mới an toàn, chia sẻ chỉ-đọc và công cụ chỉnh sửa bước dựng có kiểm chứng dành cho Giáo viên và Quản trị viên.

## 3. Cài đặt và khởi chạy

### Yêu cầu hệ thống

- **Python:** 3.12 trở lên
- **Node.js:** 22 trở lên (đi kèm `npm`)
- **Model cục bộ (Model 1):** Thư mục chứa cấu hình `active_model.json` và trọng số GGUF nội địa, đặt tại `<thư mục lưu trữ>/models/model1/`. Khai báo vị trí bằng biến môi trường `AXO_STORAGE_ROOT` (gốc lưu trữ) hoặc `LOCAL_SLM_CACHE_DIR` (thẳng tới thư mục model). Thiếu model hoặc cấu hình sai thì hệ thống báo lỗi rõ ràng; hệ thống không bao giờ chuyển sang AI đám mây.

### Cài đặt phụ thuộc (Windows PowerShell)

```powershell
# Backend
Set-Location backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env   # tùy chọn nếu cần tùy chỉnh cấu hình cục bộ
Set-Location ..

# Frontend
Set-Location frontend
npm ci
Set-Location ..
```

### Khởi chạy cục bộ

Mở hai cửa sổ PowerShell riêng tại thư mục gốc dự án:

```powershell
# Terminal 1 — Backend (http://127.0.0.1:8000)
Set-Location backend
$env:AXO_STORAGE_ROOT = "<thư mục lưu trữ>"   # gốc chứa models/model1/
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
# Terminal 2 — Frontend (http://localhost:3000)
Set-Location frontend
npm run dev
```

Mở trình duyệt tại **`http://localhost:3000`** (Vite tự động chuyển tiếp `/api` tới `http://127.0.0.1:8000`).  
Hướng dẫn cài đặt trên Linux/macOS và khởi chạy bằng Docker Compose cùng PostgreSQL 16 xem tại [`docs/development/setup.md`](docs/development/setup.md).

## 4. Tài liệu

- **Cổng tài liệu đầy đủ:** [`docs/README.md`](docs/README.md)
- **Kiến trúc hệ thống:** [`docs/architecture/overview.md`](docs/architecture/overview.md)
- **Hệ thống thiết kế & quy ước 3D:** [`docs/frontend/design-system.md`](docs/frontend/design-system.md)
- **Cài đặt, kiểm thử & lưu trữ:** [`docs/development/setup.md`](docs/development/setup.md) · [`docs/development/testing.md`](docs/development/testing.md) · [`docs/development/storage.md`](docs/development/storage.md)
- **Cấu hình, hợp đồng dữ liệu & triển khai:** [`docs/reference/configuration.md`](docs/reference/configuration.md) · [`docs/reference/data-contracts.md`](docs/reference/data-contracts.md) · [`docs/deployment/production.md`](docs/deployment/production.md)
- **Đóng góp, bảo mật & lịch sử thay đổi:** [`.github/CONTRIBUTING.md`](.github/CONTRIBUTING.md) · [`.github/SECURITY.md`](.github/SECURITY.md) · [`docs/reference/changelog.md`](docs/reference/changelog.md)

## 5. Trích dẫn và giấy phép

- **Trích dẫn:** Thông tin trích dẫn chuẩn nằm tại [`CITATION.cff`](CITATION.cff).
- **Giấy phép:** Tệp `LICENSE` chính thức đang chờ xác nhận phương án phát hành đối với thư viện xử lý PDF (`PyMuPDF`) và điều khoản tách riêng ngữ liệu đề bài tham khảo; chi tiết xem tại [`docs/OPEN_ISSUES.md`](docs/OPEN_ISSUES.md).
