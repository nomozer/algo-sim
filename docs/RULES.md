# RULES.md — Quy tắc cứng, Scope Guard & Chuẩn Kỹ Thuật Bền Vững

> **Thứ tự đọc bắt buộc:**
> 1. [`../AGENTS.md`](../AGENTS.md)
> 2. `docs/RULES.md` (file này)
> 3. [`CURRENT_STATE.md`](CURRENT_STATE.md) · [`README.md`](README.md) · [`architecture/overview.md`](architecture/overview.md)
> 4. [`OPEN_ISSUES.md`](OPEN_ISSUES.md) · [`evaluation/results.md`](evaluation/results.md) · [`evaluation/reproducibility.md`](evaluation/reproducibility.md)
> 5. **Graphify** (`graphify query` / `path` / `explain` trên `graphify-out/graph.json`, kèm kiểm chéo registry động) → source file và test liên quan.
>
> **Khi phát hiện bất kỳ mâu thuẫn nào giữa tài liệu và code/test thật: CODE THẮNG, TEST THẮNG. Tài liệu phải được cập nhật theo code — không bao giờ viết code theo một rule đã lỗi thời.**

---

## 1. Luận điểm (`R0`) — Bất biến tối cao

> **AI trích xuất ngữ nghĩa có kiểm chứng; engine tất định lập kế hoạch, tính toán, kiểm chứng và sở hữu mô phỏng.**

1. Mục tiêu của sản phẩm là **mô phỏng 3D hình học không gian tương tác** cho Toán 11–12 THPT, không phải hệ thống giải và chứng minh mọi bài toán hình học bất kỳ.
2. **Nếu AI phải đoán kết quả hay sinh tự do toàn bộ lời giải thì kiến trúc đang đi sai hướng.** Hệ thống chỉ xuất mô phỏng hoặc giá trị số khi được Exact Kernel + Adapter chứng nhận hợp lệ; ngoài phạm vi hoặc thiếu dữ kiện thì **từ chối trung thực**.

---

## 2. Giới hạn đề tài & Anti-Overengineering (`Scope Guard`)

| Loại | Nghĩa | Hành động cho phép |
|---|---|---|
| **CORE** | Tạo/hoàn thiện chức năng cốt lõi phục vụ hiểu đề, lập kế hoạch, tính toán, trình bày mô phỏng 3D (và giữ ổn định minh họa 2D hiện có) | Triển khai đầy đủ theo root-cause |
| **SUPPORTING** | Test, refactor có căn cứ, tài liệu sống, dọn dẹp kho | Làm phần sạch gọn, không tạo bloat |
| **DEEP_HARDENING / OUT_OF_SCOPE** | Self-healing LLM orchestration nhiều tầng, vá một prompt hiếm bằng patch wave nối tiếp, mở rộng thành interpreter/CAD tự do, redesign UI đã nghiệm thu | **DỪNG — trình bày phương án tối thiểu & xin quyết định Owner** |

Không tạo thêm subsystem, layer bọc trung gian hay bảng cấu hình trùng lặp khi cơ chế hiện có đáp ứng được yêu cầu.

---

## 3. Hợp đồng `Hybrid /4` & Ranh giới Kiến trúc

1. **Đọc đề tiếng Việt có kiểm chứng nguồn:** Model 1 (`local-only-scoped` mặc định phát hành) trích xuất JSON `TypedFactNext /2` kèm trích dẫn nguyên văn → `bridge_v2` → `registry.kiem_nguon` → `planner.py /26` → `engine.py /24` (`Fraction`/`Radical`/Gram) → `adapter4_route.py /4` + `construction_continuity.py`.
2. **Fail-closed tất định:** Cổng tĩnh, grounding nguồn, phủ nghĩa vụ, hậu điều kiện, chứng chỉ giả định đều fail-closed; ngoài khả năng hoặc thiếu dữ kiện thì báo rõ chặng dừng (`route-d-clarification/1`, `capability_gap`, `GATE_OUT_OF_SCOPE`).
3. **Renderer là consumer của trạng thái đã kiểm chứng (`3D` chính · `2D` minh họa):** `Scene3D` (3D) là công cụ mô phỏng quá trình dựng hình không gian duy nhất trên không gian mô phỏng (`SimulationWorkspace.tsx`, không còn nút chuyển đổi 2D/3D trên thanh công cụ và không có nhánh mô phỏng 2D song song); `IllustrationRenderer` / `IllustrationSurface` (2D) phục vụ minh họa/thumbnail chỉ-đọc cho thẻ thư viện (`LibraryView` / `SamplePreview`), dùng chung bảng màu và ký hiệu. Camera, cô lập, chọn đối tượng, xoay nhìn và tua bước thuộc về renderer, không sửa state toán học.
4. **Học sinh được tách khỏi đáp số ở Mode A:** `response_projection.py` loại đáp số cuối khỏi lượt mở đầu/chia sẻ; Mode B, giáo viên và kiểm thử tự động tuân thủ RBAC và `0` external AI call mặc định (`backend/conftest.py`, `frontend/src/test-setup.ts`).
5. **Bảo mật & Xuất bản:** Không commit secrets, token, traceback thô hay đường dẫn cá nhân; luôn xác minh bằng `backend/scripts/check_publication_safety.py`, `backend/tests/test_finalization_hygiene.py`, `backend/tests/geometry/test_docs_information_architecture.py`.

---

## 4. Quy trình Tài liệu Sống, Graphify & Kiểm thử (`Reuse First · Single Source of Truth · No Report by Default`)

### 4.1. Vòng đời tài liệu (7 bước bắt buộc)
1. Xác định tài liệu sống chuẩn tắc đang sở hữu chủ đề trong [`README.md`](README.md) và [`CURRENT_STATE.md`](CURRENT_STATE.md).
2. Chỉ đọc phần liên quan; không nhân bản tài liệu tóm tắt chồng chéo.
3. Cập nhật trực tiếp tại chỗ (**Update in Place · Single Source of Truth**): [`CURRENT_STATE.md`](CURRENT_STATE.md) giữ tóm tắt chuyển giao hiện hành (không tạo `CURRENT_STATE_V2.md` hay bản sao theo ngày), còn số liệu/hợp đồng chi tiết cập nhật thẳng tại `architecture/`, `development/`, `reference/`, `evaluation/`, `frontend/`, `deployment/`, `OPEN_ISSUES.md`, `../CHANGELOG.md`.
4. Không tạo `REPORT.md`, `HANDOFF.md`, `run.json` hay thư mục `runs/` mới cho công việc thường ngày; bằng chứng kỹ thuật thô đặt dưới `<storage_root>`.
5. Xóa bỏ tài liệu/nội dung cũ ngay khi đã hợp nhất xong vào nguồn chuẩn (không tạo thư mục `archive/` mới) và bảo toàn bằng chứng nghiên cứu còn hiệu lực (**Evidence Preservation**).
6. Chạy `audit_docs_information_architecture.py` (gồm `audit_docs_hygiene` và `audit_runtime_docs_decoupling` chặn `.pyc` lạc, thư mục rỗng, thư mục con mới dưới `runs/`, blob > 1 MiB, `REPORT*`/`HANDOFF*`/`run.json`/`BROWSER_EVIDENCE.json` phát sinh mới và đọc/import fixture từ `docs/evaluation/geometry/runs/` hay probe cũ trong code/test), hygiene tests và `check_publication_safety.py`.
7. Báo cáo kết quả trực tiếp trong hội thoại.

### 4.2. Graphify Code Intelligence (Thay thế chỉ mục thủ công)
- Cấu hình loại trừ nằm ở `.graphifyignore`; đầu ra cục bộ `graphify-out/` bị gitignore (không commit vào Git).
- Trước khi thay đổi diện rộng, cập nhật đồ thị AST mã nguồn sản phẩm/script (`backend/app`, `backend/scripts`, `frontend/src`) và truy vấn thực tế bằng `graphify query`, `graphify path`, `graphify explain`.
- Kết hợp kiểm tra chéo registry/dynamic import (`git grep` trên loader JSON, router mount, simulation registry) để không bỏ sót phụ thuộc runtime.
- Tra cứu đường dẫn và quan hệ mã nguồn bằng `graphify-out/graph.json`. Mô tả trách nhiệm từng tầng tại [`architecture/overview.md`](architecture/overview.md).

### 4.3. Chính sách Kiểm thử & Tài nguyên Tạm
- Định nghĩa bốn tầng `IMPACT_GATE_PASS` (T0), `DOMAIN_GATE_PASS` (T1), `WAVE_GATE_PASS` (T2), `FULL_PRODUCT_GATE_PASS` (T3) và quy tắc **không bao giờ được chọn 0 test** xem tại [`development/testing.md`](development/testing.md).
- Bổ sung regression test vào suite miền hiện có thay vì tạo file test theo tên session (ví dụ gom kiểm tra vô hiệu hóa cache theo tham số tại `backend/tests/test_cache_policy_invalidation.py`); không nới lỏng assertion; tách biệt ranh giới nghiên cứu `H-1` và ứng viên đã đóng băng. Fixture chạy test được tổ chức theo miền chức năng trực tiếp dưới `backend/tests/fixtures/` (`solids/`, `parsing/`, `planning/`, `presentation/`, `rendering/`, `integration/`, `research/`, `probes/`) và `frontend/tests/fixtures/` (`preview/`, `solids/`, `planning/`, `presentation/`, `rendering/`, `integration/`, `probes/` — đã xóa hoàn toàn thư mục gốc `tests/` và `backend/experimental/`, không sao chép trùng gói `frontend/tests/fixtures/preview/`, không đặt tên fixture mới theo mã chiến dịch), tiện ích đánh giá hợp nhất theo miền chức năng dưới `backend/scripts/eval_tools/` (`benchmark_workloads.py`, `presentation/educational_rubric.py`, `common_io.py`, `output_paths.py`, `legacy_paths.py`, kèm các miền `geometry/`, `parsing/`, `planning/`, `presentation/`, `integration/`, `research/` — cấm duy trì cây `runs/` lịch sử hay thư mục `archive/`/`old/`/`legacy/`/`deprecated/`/`backup/`/`scratch/`), còn đầu ra script ghi về `<storage_root>/evidence/script-runs/`.

---

## 5. Chuẩn Kỹ Thuật Bền Vững (`Permanent Engineering Contract`)

1. **Root Cause First & Quality Before Completion:** Khi có lỗi, truy vết toàn bộ pipeline từ hiểu đề → lập kế hoạch → chuyển đổi bước dựng → trình bày 3D (và phần minh họa 2D nếu bị ảnh hưởng) → UI để sửa tận gốc tại tầng chịu trách nhiệm; không đánh đổi tính đúng và chất lượng trình bày để đóng nhanh.
2. **Example Generalization:** Mọi ví dụ, đề toán, Case ID hay ảnh Owner gửi chỉ là đại diện cho một nhóm lỗi tổng quát; phải chủ động tìm biến thể, đổi tên, đa mục tiêu và phản ví dụ cùng cơ chế.
3. **No Case-Specific Patching:** Cấm tuyệt đối hardcode theo đề bài, tên điểm, tên mặt phẳng, số bước cố định hay Case ID trong mã sản phẩm hoặc trong test giả.
4. **System-wide Impact Analysis & Regression Prevention:** Đánh giá mọi consumer dùng chung hợp đồng trước khi sửa và khóa mọi lớp lỗi đã sửa bằng regression test tổng quát trong suite miền hiện có.
5. **Unified Geometry Presentation (`Unified Presentation Policy`):** Bài mẫu thư viện, bài live từ người học, mô phỏng đã lưu và chia sẻ `/s/<id>` dùng chung một chuẩn màu, nét, ký hiệu, mặt phẳng 5 trạng thái và hợp đồng trình bày trên công cụ mô phỏng 3D chính (`scene3d-view.tsx`); lớp minh họa 2D (`illustration-renderer.ts`) đọc cùng bảng màu/ký hiệu cho mục đích minh họa mà không tạo pipeline mô phỏng song song (`frontend/design-system.md`).
6. **Step-aware Rendering & Minimal Sufficient Representation:** Mọi đối tượng chính, đối tượng phụ, mặt phẳng, nhãn, cung góc và dấu vuông góc chỉ xuất hiện khi bước dựng tương ứng có hiệu lực, dùng mức biểu diễn tối giản đủ nghĩa, và thu hồi đúng lúc khi vai trò kết thúc.
7. **Preserve Semantic Context:** Không ẩn sớm đối tượng đang làm ngữ cảnh cho bước hiện tại hoặc các bước tiêu thụ kế tiếp trong cùng nhóm mục tiêu.
8. **Reuse First:** Ưu tiên mở rộng module, helper, tài liệu sống và bộ kiểm thử sẵn có; không đẻ wrapper hoặc báo cáo dư thừa mỗi lần làm việc.
9. **Active Cleanup:** Tháo bỏ logic, tài liệu, nhánh và tài nguyên tạm đã hết vai trò ngay trong phạm vi thay đổi (luôn an toàn với NTFS junction theo [`development/storage.md`](development/storage.md)).
10. **Live Verification (`Live Evidence`):** Các thay đổi ảnh hưởng đến hiểu đề, dựng hình hoặc hiển thị bắt buộc được xác minh trên runtime và trình duyệt thật kèm ảnh trước/sau trước khi coi là hoàn tất.
11. **Accepted Content Preservation:** Bảo toàn nội dung toán học, phương pháp đúng và các phần đã được nghiệm thu; cho phép sửa những lỗi thực sự tồn tại trong văn phong, chuỗi bước, ký hiệu, mặt phẳng, đường phụ và trình bày. Phạm vi: 11 bài mẫu thư viện (`frontend/src/data/*geometry-samples.json`: đề, dữ kiện, tên điểm, mô hình, phương pháp), thumbnail `frontend/public/samples/*.svg`, giao diện/layout/màu/typography. Không thay bài mẫu bằng đầu ra pipeline live, không sinh lại toàn bộ, không "làm cho nhất quán" một phần đang đúng để chữa một phần đang sai. Bài mẫu và bài sinh dùng chung luật ngữ nghĩa và renderer — không có pipeline thứ ba; lỗi trình bày sửa ở tầng sở hữu (`presentation_adapter.py`, `educational_presentation.py`, renderer) rồi mới áp vào bài mẫu, từng lỗi một, có bằng chứng. Guard: `src/data/sample-catalog-meta.test.ts` (băm cấu trúc dựng từng bài, loại trừ dữ liệu ký hiệu) và `sample-thumbnail-assets.test.ts` (SHA-256 từng SVG); chỉ cập nhật khoá cho thay đổi cấu trúc Owner cho phép, không nới guard. Test PASS không thay được việc giữ nguyên nội dung đã nghiệm thu.
