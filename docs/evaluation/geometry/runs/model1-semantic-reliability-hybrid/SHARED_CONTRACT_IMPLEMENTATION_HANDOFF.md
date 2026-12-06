# Bàn Giao Hợp Đồng Ngữ Nghĩa & Dựng Hình Phase 11 (SS1 ↔ SS2)

Tài liệu bàn giao kết quả kiểm chứng tương thích chéo giữa **SS1 Phase 11** (`compact_clause_refs_v2` / `r2` + `AxoP11R2Mixed-Q5_K_M.gguf`, định tuyến Hybrid Đã Sửa) và bản chụp Git bất biến chỉ-đọc của **SS2** tại commit `fc9a4bf66211437ebc23011ffb1b673ae6703a6b` (lưu trữ tar SHA-256 xác minh thực tế: `5ffac1e8b756a0c1260fadbc16525ac00f9763909329f68675fd9b3b2e287ea2`, động cơ `optimized`, bảo toàn `active_model.json` mặc định `AxoV10-R + P8-S`).

> **Đính chính SHA-256 tar SS2 từ Phase 10:** Qua kiểm toán độc lập ([PHASE10_EVIDENCE_AUDIT.json](PHASE10_EVIDENCE_AUDIT.json)), chuỗi `f72f8ea45f934b1cb91fd195843f35853b31a75d83b5d69ad16274231802f4b8` trong tài liệu văn xuôi Phase 10 chỉ là lỗi ghi chép cục bộ; `git archive` bất biến của commit `fc9a4bf66211437ebc23011ffb1b673ae6703a6b` có SHA-256 thực là `5ffac1e8b756a0c1260fadbc16525ac00f9763909329f68675fd9b3b2e287ea2`.

---

## 1. Kết Quả Replay Định Lượng Trên Snapshot SS2 Bất Biến ([SS2_COMPATIBILITY_REPLAY.json](SS2_COMPATIBILITY_REPLAY.json))

| Tập phát lại | Đã thử (`tested`) | SS2 Kernel `SERVED` | `REFUSED` | Khớp đáp số (`answers_agree`) | DC `EQUIVALENT` | Khớp `Scene3D` objects | Liên tục hình (`scene_continuity`) | Mã `MISSING_GOAL` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `p9_gold` | 40 | **40/40** | 0 | **40/40** | 34/40 | **40/40** | **40/40** | 6 |
| `p10_gold` | 49 | **49/49** | 0 | **49/49** | 48/49 | **49/49** | **49/49** | 1 |
| `p11_gold_positive` | 75 | **75/75** | 0 | **75/75** | **75/75** | **75/75** | **75/75** | **0** |
| `p11_gold_negative` | 25 | 0 | **25/25** | **25/25** | 0 | **25/25** | 0 | **0** |
| `p11_m1_self_generated` (`p11_hybrid_prod`) | 70 | **70/70** | 0 | **70/70** | **70/70** | **70/70** | **70/70** | **0** |

- **Bảo toàn sở hữu (`read_only_worktree_guarantee = true`):** Worktree SS2 song song hoàn toàn không bị chỉnh sửa; toàn bộ replay chạy từ bản giải nén `git archive fc9a4bf662` trong thư mục nháp ngoài repo và đã dọn sạch ngay sau khi hoàn tất.
- **Không suy thoái hợp đồng (`zero schema regressions`):** Toàn bộ **75/75** ca dương tính chuẩn P11 (`p11_gold_positive`) và **70/70** ca `Model 1` tự sinh qua tuyến Hybrid P11 (`p11_m1_self_generated`) đạt `100%` đồng thuận đáp số, `100%` `dc_equivalent`, `100%` khớp đối tượng `Scene3D`, `100%` liên tục dựng hình và **0** lỗi `MISSING_GOAL`. Toàn bộ **25/25** ca âm tính (`p11_gold_negative`) đều bị từ chối nhất quán (`0` serve sai).
- **Kế thừa `7` ca `MISSING_GOAL` cũ trên `p9_gold` (`6`) & `p10_gold` (`1`):** Đây là `6` ca `midpoint_construction` từ P9 và `1` ca `P10H-S1-cuboid-midpoint_construction-9` từ P10 dùng mục tiêu `highlight_geometry` không gắn mục tiêu số/DC — giữ nguyên trạng thái đã biết từ Phase 10, không có lỗi mới phát sinh.

---

## 2. Bộ Fixture Chỉ-Dựng (`10` Ca) & Đa Mục Tiêu (`10` Ca)

Trong `p11_gold_positive` (`75` ca), Phase 11 bao gồm **`10` ca dựng hình thuần túy (`p11_construction_only_count = 10`)** và **`10` ca đa mục tiêu (`p11_multi_goal_count = 10`)** với **`missing_goal_fixture_count = 0`**. Toàn bộ `10` ca chỉ-dựng đã được trích xuất vào [inputs/ss2_construction_only_fixtures.json](inputs/ss2_construction_only_fixtures.json) và đạt **`ss2_dc_status = "ATTACHED"`**, **`ss2_dc_reason_code = null`**, **`ss2_kernel_status = "SERVED"`**:

1. `P11H-S2-right_prism-constrained_section-3` (`right_prism/constrained_section`) — `[construct_object, construct_plane_section]`
2. `P11H-S2-oblique_prism-intersection_line-4` (`oblique_prism/intersection_line`) — `[construct_object, construct_intersection_line]`
3. `P11H-S2-square_pyramid-constrained_section-8` (`square_pyramid/constrained_section`) — `[construct_object, construct_plane_section]`
4. `P11H-S2-right_prism-intersection_line-9` (`right_prism/intersection_line`) — `[construct_object, construct_intersection_line]`
5. `P11H-S2-tetrahedron-constrained_section-13` (`tetrahedron/constrained_section`) — `[construct_object, construct_plane_section]`
6. `P11H-S2-square_pyramid-intersection_line-14` (`square_pyramid/intersection_line`) — `[construct_object, construct_intersection_line]`
7. `P11H-S2-cuboid-constrained_section-18` (`cuboid/constrained_section`) — `[construct_object, construct_plane_section]`
8. `P11H-S2-tetrahedron-intersection_line-19` (`tetrahedron/intersection_line`) — `[construct_object, construct_intersection_line]`
9. `P11H-S2-cube-constrained_section-23` (`cube/constrained_section`) — `[construct_object, construct_plane_section]`
10. `P11H-S2-cuboid-intersection_line-24` (`cuboid/intersection_line`) — `[construct_object, construct_intersection_line]`

*Ghi chú điều phối DC:* Các ca `constrained_section` và `intersection_line` dùng `derived_sections` / `derived_lines` + `simulation_goals` (`construct_plane_section`, `construct_intersection_line`) nên cầu nối DC của SS2 gắn được ngay (`ATTACHED`), khác với `7` ca `midpoint_construction` cũ (`p9_gold` / `p10_gold`) chỉ dùng `highlight_geometry`.

---

## 3. Trạng Thái Giao Diện Điều Phối `C1–C5` & Giới Hạn Kernel Đã Xác Minh Ở Bước 4

- **Hợp đồng wire `r2` (`compact_clause_refs_v2` → `typed-fact-next/2`):** Đã khóa chặt GBNF ở đầu ra Model 1 (`336/336` mẫu gold P10 hợp lệ, `9/9` mẫu sai cấu trúc bị từ chối); `bridge_v2`, Source Gate (`registry.kiem_nguon`) và Exact Kernel trên SS1 giữ nguyên tương thích 100% với SS2 `fc9a4bf662`.
- **Ba sửa lỗi biên SS1 giữ nguyên hợp đồng chung (`adaptive_input_router.py`, `local_slm_runtime.py`, `local_slm_extractor.py`):**
  1. `adaptive_input_router.py`: Giữ phục hồi parser `det_v3` `v4` (`L2073–2118`) và truyền văn bản đã làm sạch nguyên gốc (`cleaned_input`, không truyền tiền-phân-tích local) khi leo thang sang `r2` SLM (`L2123–2158`), đưa Hybrid đạt `51/69` (bằng Oracle Union) trên tập P10 69 ca và `94/100` trên tập khóa P11 100 ca.
  2. `local_slm_extractor.py`: Tắt bậc thang thử lại `n_predict` lặp 4 lần khi gặp cắt cụt đầu ra trên GBNF siết chặt cho `compact_clause_refs_v2` (`L5647–5648`), cắt độ trễ `p95` từ `45117.63ms` xuống `11476.65ms` trên P10 (`0` `LOCAL_SLM_TIMEOUT`) và `6297.06ms` trên P11.
  3. `local_slm_runtime.py`: Yêu cầu khớp `exp_spec.model_key.lower()` cho cấu hình thử nghiệm `v10`/`v10r` (`L630–639`) để thông số thử nghiệm `r2` không chiếm quyền nạp `AxoV10-R` (bảo toàn đối chứng `AxoV10-R` chính xác `100%`).
- **Ranh giới Kernel / Bridge / Source Gate đã xác minh ở Bước 4 (không thuộc lỗi của Model 1, giữ nguyên hợp đồng không vượt quyền SS2):**
  - `cone_frustum` → `BRIDGE_UNSUPPORTED_CURVED`
  - `cone_slant_height_only` → `CURVED_RELATION_UNSUPPORTED`
  - `trig_line_plane_angle_sin` → `SCHEMA_INVALID`
  - `cone_axial` với diễn đạt `"tam giác cân"` → `CURVED_WORDING_UNSUPPORTED` (ghi nhận thêm `P11H-S3-circum-right_prism-4` bị từ chối `CURVED_WORDING_UNSUPPORTED` khi chạy Hybrid)
  - Điểm mô tả dây chuyền `@p1` phụ thuộc `@m1` → `BRIDGE_UNSUPPORTED_DESCRIBED_POINT`
  - Cụm ngữ cảnh đầu câu `"V."` đỉnh / `"Cho trước"` / `"Xét bài toán cho"` → `QUESTION_CONTEXT_UNSUPPORTED`
- **Các ca Hybrid còn lỡ trên `locked_p11_100` (`6/100` miss ở `p11_hybrid_prod`, `0` wrong-served):**
  - `P11H-S1-tetrahedron-ang_lp-7` → `ROLE_NOT_IN_QUOTE` (Source Gate từ chối do trích dẫn không mang đủ vai trò)
  - `P11H-S3-circum-right_prism-4` → `CURVED_WORDING_UNSUPPORTED` (Kernel/Parser biên khối cong nội/ngoại tiếp)
  - `P11H-S3-circum-right_prism-10`, `P11H-S4-undef_plane-3`, `P11H-S4-undef_plane-6`, `P11H-S4-ambig_mid-1` → `WIRE_V2_REJECTED` (Biên wire `r2` từ chối an toàn, không serve sai).
