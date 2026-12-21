# docs/ — Cổng Tài Liệu Sống

> Tài liệu của AlgoSim được tổ chức theo chức năng sống lâu dài (**Single Source of Truth · Reuse First · No Report by Default**).
> Gốc `docs/` là **danh sách đóng** được kiểm tra tự động bởi `backend/scripts/audit_docs_information_architecture.py`.
> Nếu tài liệu mâu thuẫn với mã nguồn hoặc kiểm thử đang chạy: **mã nguồn và kiểm thử thắng**.

---

## 0. Thứ Tự Đọc Nhanh

[`../AGENTS.md`](../AGENTS.md) → [`RULES.md`](RULES.md) → [`CURRENT_STATE.md`](CURRENT_STATE.md) → [`architecture/overview.md`](architecture/overview.md) → [`OPEN_ISSUES.md`](OPEN_ISSUES.md) → [`evaluation/results.md`](evaluation/results.md) → truy vấn **Graphify** (`graphify query/path/explain`) → code & test thực tế.

---

## 1. Bản Đồ Tài Liệu Chuẩn Tắc (`docs/`)

| Nhóm chức năng | Tài liệu chính | Phạm vi sở hữu |
|---|---|---|
| **Trạng thái & Chuyển giao** | [`CURRENT_STATE.md`](CURRENT_STATE.md) | Điểm neo duy nhất về phiên bản, cấu hình hiệu lực, cổng kiểm chuẩn, vấn đề mở và chuyển giao ngữ cảnh |
| **Quy tắc & Điều phối** | [`../AGENTS.md`](../AGENTS.md) · [`RULES.md`](RULES.md) · [`../.github/CONTRIBUTING.md`](../.github/CONTRIBUTING.md) · [`../.github/SECURITY.md`](../.github/SECURITY.md) | Ranh giới R0, chuẩn kỹ thuật bền vững, vòng đời tài liệu, Graphify, bảo mật xuất bản |
| **Kiến trúc & Hợp đồng** | [`architecture/overview.md`](architecture/overview.md) · [`architecture/README.md`](architecture/README.md) | Đường đi `Hybrid /4`, tách quyền AI vs Exact Kernel, hợp đồng kiến trúc |
| **Giao diện & Chuẩn Hình học 3D (kèm minh họa 2D)** | [`frontend/design-system.md`](frontend/design-system.md) | Token UI web light-mode (`tokens.css`), ngôn ngữ thị giác Scene3D chính, bảng màu/nét, `Single-Stroke Priority`, `Oxyz`, ranh giới 3D chính vs 2D minh họa và 22 bài mẫu (11 public + 11 internal_fixture) |
| **Phát triển & Kiểm thử** | [`development/setup.md`](development/setup.md) · [`development/testing.md`](development/testing.md) · [`development/storage.md`](development/storage.md) | Cài đặt local/Docker, 4 tầng kiểm thử T0–T3 (`TEST_TIERS`), chính sách chụp ảnh/tạm & dọn dẹp an toàn NTFS junction |
| **Tham chiếu Cấu hình & API** | [`reference/configuration.md`](reference/configuration.md) · [`reference/data-contracts.md`](reference/data-contracts.md) · [`reference/changelog.md`](reference/changelog.md) | Biến môi trường, Model 1/2, Docker/PostgreSQL `pg_restore`, schema `TypedFactNext /2`, `/api/*` và nhật ký thay đổi |
| **Triển khai Production** | [`deployment/production.md`](deployment/production.md) | Frontend Vercel (`https://hoclieu.tech`), readiness backend/PostgreSQL 16 |
| **Vấn đề Mở** | [`OPEN_ISSUES.md`](OPEN_ISSUES.md) | Vấn đề kỹ thuật đang mở, giới hạn đã xác nhận, điều kiện đóng |
| **Đánh giá & Tái lập** | [`evaluation/README.md`](evaluation/README.md) · [`evaluation/results.md`](evaluation/results.md) · [`evaluation/reproducibility.md`](evaluation/reproducibility.md) | Số liệu kiểm chuẩn, đối soát `424/370`, tái lập Candidate `168`–`177` (danh tính trong `reproducibility.md`) |

> **Phân tách kho nghiên cứu:** Kho sản phẩm `algo-sim/` chỉ lưu mã nguồn, kiểm thử, công cụ đánh giá tái sử dụng, tài liệu kỹ thuật sống và các mốc tái lập đóng băng (`docs/evaluation/`). Bản thảo bài báo và khóa luận 3 chương thuộc `research-paper/`; trọng số model, bộ dữ liệu và gói bằng chứng thực nghiệm thuộc `<storage_root>/` (`axo-storage/`). Thư mục `0e6424a80:docs/research/` đã tách khỏi kho sản phẩm và bị chặn tái tạo tự động.

---

## 2. Chống Phình Tài Liệu & Vòng Đời Báo Cáo

- Mọi cập nhật lâu dài được ghi thẳng vào tài liệu sở hữu tương ứng ở bảng trên (xem quy trình 7 bước trong [`RULES.md`](RULES.md) §4).
- Không tạo file báo cáo rời (`REPORT.md`, `HANDOFF.md`, `run.json`, `BROWSER_EVIDENCE.json`, thư mục `runs/<wave>`) cho công việc sửa lỗi/tối ưu thường ngày; `audit_docs_hygiene` và `audit_runtime_docs_decoupling` trong `audit_docs_information_architecture.py` kiểm tự động để chặn `.pyc` lạc, thư mục rỗng, thư mục mới dưới `runs/`, blob > 1 MiB phát sinh ngoài allowlist và ngăn mã/test phụ thuộc fixture dưới `docs/` (fixture runtime đặt trực tiếp theo suite tại `backend/tests/fixtures/` và `frontend/tests/fixtures/`, tiện ích đánh giá tại `backend/scripts/eval_tools/`).
- Hiện vật bằng chứng lịch sử và bộ tiêu chuẩn được bảo toàn nguyên vẹn byte theo [`evaluation/README.md`](evaluation/README.md).
