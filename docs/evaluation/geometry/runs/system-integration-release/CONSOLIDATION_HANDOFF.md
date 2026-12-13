# Bàn Giao Pha Chuẩn Hóa Hệ Thống (`CONSOLIDATION_HANDOFF.md`)

- **Nhiệm vụ tiếp nhận dự kiến:** `architecture-and-code-consolidation`
- **Nguồn bàn giao:** [`system-integration-release`](REPORT.md) trên nhánh `main` (commit tích hợp `c091f20f6883c46e54b9a940d84e0c6cf31987d3`, bảo toàn nguyên vẹn Candidate `168` qua tag `research-candidate-168` → `0d12515989a7863344449bf13f0c8af72acb1098`).
- **Quy tắc thực thi:** Toàn bộ 16 hạng mục dưới đây là **một phạm vi thống nhất duy nhất** của chiến dịch `architecture-and-code-consolidation` (**không** chia thành 16 task rời rạc). **Không** có thay đổi chuẩn hóa nào trong danh sách này được thực hiện trước trong đợt `system-integration-release`.

---

## 1. Phạm vi 16 hạng mục đã được Owner thống nhất

### Nhóm I — Quản trị quy tắc Agent & Tự động hóa ràng buộc (Hạng mục 1–4)

1. **Tinh gọn `AGENTS.md`:** Giữ trọng tâm vào nguyên tắc làm việc, an toàn Git/worktree và luồng ra quyết định cốt lõi.
2. **Làm sạch [`AGENTS.md`](../../../../../AGENTS.md) và [`RULES.md`](../../../../RULES.md):** Gỡ bỏ các quy ước/ngưỡng/bảng kiểm lặp lại vốn lẽ ra phải được thực thi tự động bằng lint, test hoặc validation.
3. **Chuẩn hóa quy tắc kỹ thuật & khử trùng lặp:** Hợp nhất các quy định chồng chéo giữa `AGENTS.md`, `RULES.md` và các hướng dẫn kỹ thuật liên quan.
4. **Chuyển ràng buộc kiểm chứng được sang cổng tự động:** Đưa các bất biến có thể kiểm bằng máy sang lint, pytest/vitest, type system, CI hoặc build checks thay vì ép đọc bằng văn xuôi.

### Nhóm II — Làm sạch mã nguồn, kiến trúc & tài liệu (Hạng mục 5–10)

5. **Loại bỏ nhiễu mã nguồn:** Dọn comment dư thừa, nhật ký agent để lại trong code, mã bị comment-out và ghi chú lỗi thời.
6. **Bảo toàn comment có giá trị kỹ thuật:** Giữ nguyên các comment giải thích quyết định thiết kế/kiến trúc, chứng minh toán học, ranh giới bảo mật, concurrency, hợp đồng API và compiler/linter directives.
7. **Rà soát code chết, logic trùng & ranh giới phụ thuộc:** Phát hiện dead code, helper lặp lại giữa `ai/`, `simulation/`, `frontend/`, và ranh giới module vi phạm kiến trúc lớp.
8. **Chuẩn hóa kiến trúc & cấu trúc module:** Thu gọn/đồng nhất bố cục các gói lõi (`backend/app/`, `frontend/src/`) khi không làm vỡ hợp đồng đang dùng; đồng thời xét phạm vi tương thích `RequestContract` (`LEGACY_FULLY_RETIRED = NO` hiện giữ `COMPATIBILITY_REQUIRED`).
9. **Hợp nhất tài liệu hiện hành & lưu trữ tài liệu lịch sử:** Đưa các tài liệu định hướng đang phân mảnh về đúng chủ sở hữu chuẩn tắc, và lưu trữ tài liệu điểm-thời-gian lịch sử đúng vai trò.
10. **Rà soát cấu hình môi trường, feature flags & dependencies:** Kiểm kê biến môi trường (`backend/.env.example`, `route_policy`, `construction/integration.py`, `policy.py`), cờ bật/tắt thử nghiệm và gói phụ thuộc Python/Node dư thừa hoặc chồng chéo.

### Nhóm III — Chất lượng dựng hình & Đo hiệu năng có kiểm soát (Hạng mục 11–12)

11. **Kiểm tra các hạn chế Construction Quality còn tồn tại:**
    - Xử lý tận gốc lỗi thứ tự phụ thuộc `Scene3D L4` trên **`4/337`** trường hợp `FIN_MIX_H3_00..03` phát hiện trong báo cáo nghiên cứu `WT-RESEARCH`: `presentation_adapter.py` dòng 564–601 (`backend/app/simulation/construction/presentation_adapter.py`) (`_append_sphere_and_section_radius_witnesses` tìm điểm tiếp xúc cầu nội tiếp qua `_find_point_id_by_vec` trên toàn bộ `ProofGraph` không lọc theo bước dựng, làm gắn `H_S` vào bước 2 trước khi `mp_base` được dựng ở bước 3).
    - Kiểm tra **`49/337`** bước có thể lược về mặt LOO (`op.plane_through_three_points` = `28`, `op.project_point_to_plane` = `17`, `op.line_through_points` = `2`, `op.project_line_to_plane` = `2` trong `WT-RESEARCH`): giữ phân định giữa **cần thiết toán học**, **cần thiết thực thi evaluator tường minh** (`30/49` mất khi tắt dựng ngầm 3-điểm/2-điểm trong `evaluate_goal_if_witnessed`), và **giá trị sư phạm trực quan** (`19/49` nhân chứng chứng nhận trên khung cho trước); tuyệt đối **không** xóa tự động chỉ vì LOO cho kết quả tính toán tương đương.
    - Rà soát cùng các giới hạn đã ghi nhận khác trong [`OPEN_ISSUES.md`](../../../../OPEN_ISSUES.md) (`max_depth = 8`, góc nhị diện tù `(90°, 180°]` `UNSUPPORTED_OPERATOR`, NLU SLM OOD).
12. **Đo hiệu năng trước khi tối ưu (Measure First):** Đo benchmark tách tầng trước bất kỳ bản tối ưu nào (đặc biệt chi phí trích xuất đặc trưng 98D Model 2 so với `2.97 ms` suy luận tuyến tính `Rel98`, `exact_verify_ms` + `goal_match_ms`, và luồng `Scene3D`), bảo toàn chuẩn đối chứng nếu chạm tới `measured_system`.

### Nhóm IV — Hạ tầng cục bộ, An toàn lưu trữ & Bảo toàn tái lập Candidate 168 (Hạng mục 13–16)

13. **Rà soát đường dẫn `<local_slm_cache>` (`MODEL-STORAGE-01`), phân giải đường dẫn runtime & mọi consumer của junction cũ:** Kiểm kê toàn bộ nơi đọc đường dẫn mô hình cục bộ, `<local_app_data>/axo-slm -> <local_slm_cache>`, biến môi trường và kịch bản thử nghiệm.
14. **Tháo junction an toàn có điều kiện:** Chỉ tháo junction/reparse point sau khi **chứng minh đầy đủ**: (a) không còn consumer nào phụ thuộc, (b) không còn tiến trình nào giữ file handle mở, và (c) việc tháo liên kết (theo đúng quy trình 11 bước an toàn link trong [`AGENTS.md`](../../../../../AGENTS.md)) hoàn toàn không làm mất dữ liệu gốc ở `<local_slm_cache>`.
15. **Quản lý an toàn branch, worktree, shared dependencies & storage:** Thực hiện rà soát/dọn dẹp `WT-SFI`, `WT-01`, `WT-03`, `WT-RESEARCH`, detached `final-integration-review-verification`, các junction `.venv`/`node_modules`, `<storage_root>/storage-manifest.json` và thư mục tạm phân quyền đọc theo quy trình an toàn liên kết.
16. **Bảo toàn tuyệt đối khả năng tái lập Candidate 168 & bằng chứng nghiên cứu lịch sử:** Giữ nguyên tag `research-candidate-168` (`0d12515989a7863344449bf13f0c8af72acb1098`), `EVALUATION_CANDIDATE.json` / `archive/` (`C166`–`C168`), các mô hình Config A/B (`AxoV9 Q4_K_M`, `P11-r2 Q5_K_M`), Model 2 (`v5_shipped`, `Rel98`, `ms_v1_scoped`, `ResMLP16`), archive `llama.cpp`, OCR `<storage_root>/research/OCR/local-first-geometry-understanding`, và 94 dòng `VMMU` đang niêm phong (`opened = 0`). Nếu chiến dịch chuẩn hóa làm thay đổi bất kỳ tệp nào thuộc `MEASURED_SYSTEM_PATHS` trên `main`, tuyệt đối **không** sửa lại `research-candidate-168`; mọi đánh giá sau chuẩn hóa phải đóng băng trên ứng viên mới theo đúng governance.

---

## 2. Điểm lưu ý kỹ thuật cho pha H-1 tương lai (không sửa Candidate 168 hiện tại)

- Trong mã đóng băng hiện tại, `score_independent_holdout_equivalence.py` dòng 891 (`backend/scripts/score_independent_holdout_equivalence.py`) ghi cứng chuỗi siêu dữ liệu `"frozen_candidate_commit": "180db769"` trong phần tạo biên nhận H-1A (trong khi manifest `EVALUATION_CANDIDATE.json` chuẩn thực tế nằm ở `52179f15d` / `fae8aa4c3` / `61b39143959eb8f8...`).
- Trước khi mở phép đo độc lập ưu tiên **`H-1C`** khi có bộ đề văn bản bên ngoài và ngưỡng Owner phê duyệt, cần chốt làm rõ bộ cấu hình đối chứng **Nhóm B** giữa `Rel98` (`unified_rel98_consolidated`), `Selected_MS_V1_Integrated` (`ms_v1_scoped`) và biến thể động cơ tìm kiếm (`optimized` vs `optimized-s2-cinsl-symbolic`), đồng thời chuẩn hóa lại siêu dữ liệu script cho khớp hoàn toàn với [`candidate_168_preservation_receipt.json`](candidate_168_preservation_receipt.json).
