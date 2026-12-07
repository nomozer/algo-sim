# Bàn Giao Hợp Đồng Ngữ Nghĩa & Dựng Hình Phase 10 (SS1 ↔ SS2)

Tài liệu bàn giao kết quả kiểm chứng tương thích chéo giữa **SS1 Phase 10** (`compact_clause_refs_v2` / `r2` + `AxoP10R2Full-Q4_K_M.gguf`) và bản chụp Git bất biến chỉ-đọc của **SS2** tại commit `fc9a4bf66211437ebc23011ffb1b673ae6703a6b` (lưu trữ tar SHA-256: `f72f8ea45f934b1cb91fd195843f35853b31a75d83b5d69ad16274231802f4b8` trong [SS2_COMPATIBILITY_REPLAY.json](SS2_COMPATIBILITY_REPLAY.json), động cơ `optimized`, chính sách mặc định không đụng tới `active_model.json`).

---

## 1. Kết Quả Replay Định Lượng Trên Snapshot SS2 Bất Biến

| Tập phát lại | Đã thử (`tested`) | SS2 Kernel `SERVED` | Khớp đáp số (`answers_agree`) | DC `ATTACHED` + `EQUIVALENT` | Khớp `Scene3D` objects | Liên tục hình (`scene_continuity`) | Mã `MISSING_GOAL` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `p9_gold` (40 ca chuẩn gốc P9) | 40 | **40/40** | **40/40** | 34/40 | **40/40** | **40/40** | **6** |
| `p10_gold` (49 ca nhóm chuẩn P10) | 49 | **49/49** | **49/49** | 48/49 | **49/49** | **49/49** | **1** |
| `p10_m1_self_generated` (Model 1 `r2` tự sinh grounded) | 31 *(30 SERVED + 1 REFUSED kernel)* | **30/30** ca SERVED *(1/1 REFUSED khớp SS1)* | **30/30** *(100% ca SERVED)* | **30/30** | **30/30** | **30/30** | **0** |
| `p10_hybrid_grounded` (`P10-Hybrid` grounded) | 31 *(30 SERVED + 1 REFUSED kernel)* | **30/30** ca SERVED *(1/1 REFUSED khớp SS1)* | **30/30** | **30/30** | **30/30** | **30/30** | **0** |

**Bảo toàn quyền sở hữu:** Không sửa bất kỳ file nào trong worktree SS2; quá trình replay giải nén từ `git archive fc9a4bf662` ra thư mục nháp ngoài repo và đã xóa sạch (`SS2_WORK_CLEANED=True`).

---

## 2. Danh Sách Ca `MISSING_GOAL` & Khác Biệt Kernel/DC

1. **`6` ca `midpoint_construction` kế thừa từ Phase 9 (`p9_gold`, DC `ABSENT / MISSING_GOAL`):**
   - `P8L-square_pyramid-midpoint_construction-1` (`square_pyramid/midpoint_construction`)
   - `P8L-tetrahedron-midpoint_construction-1` (`tetrahedron/midpoint_construction`)
   - `P8L-oblique_prism-midpoint_construction-1` (`oblique_prism/midpoint_construction`)
   - `P8L-cube-midpoint_construction-1` (`cube/midpoint_construction`)
   - `P8L-cuboid-midpoint_construction-1` (`cuboid/midpoint_construction`)
   - `P8L-right_prism-midpoint_construction-1` (`right_prism/midpoint_construction`)
2. **`1` ca `midpoint_construction` mới xuất hiện ở Phase 10 (`p10_gold`, DC `ABSENT / MISSING_GOAL`):**
   - `P10H-S1-cuboid-midpoint_construction-9` (`cuboid/midpoint_construction`)
   - *Nguyên nhân:* Đề chỉ yêu cầu dựng trung điểm/hình ảnh (`highlight_geometry`) và đối tượng trình diễn, không có đại lượng số mục tiêu; Exact Kernel + Scene3D tĩnh `SERVED` và khớp `49/49` trên `p10_gold` nhưng cầu nối DC của SS2 yêu cầu mục tiêu số học hoặc cần ánh xạ `highlight_geometry` / mục tiêu dựng hình thuần túy sang DC goal.
3. **`1` ca từ chối nhất quán hai đầu (`p10_m1_self_generated` & `p10_hybrid_grounded`):**
   - `P10H-S1-right_prism-dist_pt_plane-13` (`right_prism/dist_pt_plane`): Model 1 hạ `/2` qua được Source Gate nhưng Exact Kernel từ chối `UNDERDETERMINED_POINT` trên cả SS1 và SS2 (`dc_status = NOT_SERVED`), bảo toàn fail-closed 100%.

---

## 3. Trạng Thái Hợp Đồng Điều Phối `C1–C5` & Khoảng Trống Mới Phát Hiện

| Giao diện | Trạng thái ở Phase 10 | Hành động cần điều phối tiếp |
|---|---|---|
| `r2` wire (`compact_clause_refs_v2`) | Hạ tất định ra đúng `typed-fact-next/2`, bổ sung `derived_sections.constrained` (`C17`) và `construct_intersection_line.target_solid_id`; `41` test wire pass + `100%` tương thích SS2 trên ca `SERVED`. | Giữ nguyên schema `typed-fact-next/2` làm hợp đồng chung duy nhất; SS1 không đụng chạm `typed_fact_next.py` hay `planner`/`engine`. |
| **C1 · Khối vô danh & khối có tên** | `r2` mã hóa đồng nhất qua `solid_id`; `v10` bị `0/69` (13 wrong-served) còn `r2` đạt `37/48` (`77.1%` P9 exposed polyhedra) & `41/69` trên holdout mới. | Mở rộng quy ước Source Gate khi nhiều khối cùng loại xuất hiện trong một đề (chờ fixture chuẩn hóa chung). |
| **C2 / C5 · Thiết diện ràng buộc & đa mục tiêu** | `S2_compositional` trên holdout mới tăng từ **`1/18` (`P8-S`) lên `15/18` (`83.3%`, `p10_full`)**, xác nhận `r2` học được quan hệ điểm dẫn xuất (`@id`) và đa mục tiêu nối tiếp. | SS2 xem xét ánh xạ mục tiêu chỉ-dựng (`highlight_geometry` trong `midpoint_construction`) để xóa nốt `7` ca `MISSING_GOAL` trong DC. |
| **C3 · Khối cong & thiết diện trục (`cone`, `cylinder`, `sphere`)** | `p10_full` giải được `cone`/`sphere`/`cylinder` cơ bản trên `val40` (`5/8`) và `holdout` (`S1/S3`), nhưng `p9_curved8` vẫn `0/8` và một số ca cong `S3` bị `UNGROUNDED_VALUE` / `SOURCE_PREMISE_UNREAD`. | Phối hợp chuẩn hóa lại trích đoạn kích thước cong trong Source Gate (như từ nối giữa bán kính/đường cao/độ dài đường sinh và câu dựng thiết diện trục riêng). |
| **Chốt từ chối (`S4`) & Phục hồi Hybrid** | `wrong_served = 0` trên toàn bộ mọi tập (`val40`, `holdout69`, `p9_54`, `curved8`, `dev4`). Cô lập `p10_full` đạt `11/17` S4, giảm ở biên `missing_dimension` (`UNGROUNDED_VALUE`) và `ambiguous_midpoint` (`WireV2Error`). | Trong tầng điều phối `Hybrid`, cần cho phép `parse_geometry_problem_locally` chuẩn hóa văn bản/từ chối tường minh tương tự `route_text_input` trước khi từ chối `WireV2Error`, và giữ ngưỡng fail-closed. |
