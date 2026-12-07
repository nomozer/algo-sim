# Construction Reasoning & Pedagogical Fidelity (`CRPF`) — Final Master Report

- **Run ID:** `construction-reasoning-pedagogical-fidelity`
- **Worktree / Branch:** `WT-01` / `feat/geometry-model2-development`
- **Baseline Commit (UCPFSQ):** `9a7c73c5e11d100fd9c48d951cfd7ba3a0f86099`
- **Mandatory Stop States:**
  - `SESSION2_CONSTRUCTION_REASONING_AND_PEDAGOGICAL_FIDELITY_REVIEW`
  - `OWNER_VISUAL_REVIEW_PENDING`
  - `OWNER_INTEGRATION_APPROVAL_PENDING`
  - `UI_REDESIGN_DEFERRED_TO_INTEGRATION`
  - `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`

## 1. Tóm Tắt Điều Hành (Executive Summary)

CRPF xử lý tận gốc các khiếm khuyết về **xuất xứ điểm (point provenance)**, **lý luận dựng hình không gian 3D**, **độ trung thực theo đề bài (D4)**, **chất lượng câu văn sư phạm tiếng Việt**, và **timeline hình thành mặt cầu 4 nhịp trong một bước** (`Workstream G2`) dựa hoàn toàn trên Gram metric chính xác và proof graph — **không hardcode** case ID, tên đỉnh hay kích thước.

- **Kiểm chứng toán học & xuất xứ (Backend):** `33/33` ca sinh (`21` UCPFSQ + `12` ca tổng quát hóa độc lập) đều đạt `L4` (`strict_node_replay=True`), `0` lỗi `validate_construction_continuity`, `provenance_valid=True`, `multiplan_valid=True`, `20/20` điểm rubric, và `0` lộ đáp số học sinh; `1` ca biên (`P10V-tetrahedron-midpoint_construction-6`) giữ từ chối trung thực `MISSING_GOAL`.
- **Kiểm thử tự động Backend:** `110/110` tests qua trên 9 bộ suite (gồm `tests/test_crpf_point_provenance_and_pedagogy.py` mới + 8 suite hiện hành với 1 dòng đối soát hợp đồng tiến độ step tại `test_session2_learnable_policy_and_closure.py:141`). `lock_cache_identity.py --verify` khớp `CACHE_VERSION 166` (`e47b13a2da5acda4`).
- **Kiểm thử tự động Frontend:** `77/77` tests qua trên 5 file UI/UX & geometry hardening (`axo-ui-ux-and-pedagogical-presentation-audit.test.tsx`, `scene3d-semantic-policy.test.tsx`, `scene3d-hybrid-generalization.test.tsx`, `axo-semantic-construction-hardening.test.tsx`, `axo-pedagogical-presentation-hardening.test.tsx`); `npm run build` build sạch `dist/index.html` (`7.26s`). (Audit toàn thư mục `src/simulations/domains/geometry/` 101 file ghi nhận `1427 passed, 3 failed` sẵn từ `HEAD` trước CRPF ngoài phạm vi: `axo-pedagogical-presentation-policy.test.tsx`, `scene3d.test.tsx:220`, `semantic-dumb-frontend.test.ts:108`).
- **Nghiệm thu Chromium Zero-Port (`WT-01/frontend/dist` tươi):** `55/55` ca (`21` UCPFSQ + `12` generalization + `22` official samples) đều `webgl_ready=True`, `canvas_non_blank_final=True`, `0` console error, `0` page error, `6` bảng contact sheet và `46` ảnh chứng minh chi tiết được kiểm tra trực quan bằng `read_file`.

## 2. Trả Lời Trung Thực 11 Câu Hỏi Sư Phạm & Kỹ Thuật Trọng Tâm

1. **Các điểm trên nón/trụ/thiết diện có còn xuất hiện trước cơ sở xác định không?** Không. Trên `CPSEQ_CURVED_CONE_1` (`probe Chromium`), `A, B, C` chỉ xuất hiện tại bước `3` sau `csolid_main` (bước `2`) với vai trò điểm đại diện trên đường tròn đáy, còn `M, N, K` bị hoãn đến bước `6` cùng lúc mặt phẳng `(Q)` cắt hình nón (`csec_1`). Trên `CPSEQ_CURVED_CYL_1`, `D` mở khóa tại bước `3` sau hình trụ, `A, B, C` mở khóa cùng mặt cắt `(ABC)` tại bước `4`.
2. **Hệ thống có phân biệt điểm lấy đại diện và điểm xác định duy nhất không?** Có. `classify_and_attach_point_provenance` gắn `point_provenance` lên mọi `point3` (`is_free_representative=True` cho `A, B, C` trên đáy nón, `D` trên đáy trụ, điểm đại diện bán kính mặt cầu; `is_free_representative=False` cho trung điểm, giao điểm cạnh, chân đường cao). Kiểm tra ở [`POINT_PROVENANCE_AND_CONSTRUCTION_REASONING_REPORT.json`](POINT_PROVENANCE_AND_CONSTRUCTION_REASONING_REPORT.json).
3. **Thiết diện song song mặt phẳng (`S2_19`, `CRPF_GEN_08`) có bị đổ hàng loạt `H, K, I` cùng lúc không?** Không. Multi-pass wave propagation phân rã tuần tự qua các bước: `S5` dựng `MH // AB -> H` (`H` mở), `S6` dựng `HK // BC -> K` (`K` mở), `S7` dựng `KI // CD -> I` (`I` mở).
4. **Hạ đường cao tới mặt nghiêng (`P75_01`, `P75_02`, `P75_47`, `CRPF_GEN_09`) có thể hiện phương pháp 3 đường vuông góc không?** Có. `detect_perp_face_altitude_witness` kiểm tra metric Gram chính xác và tách 2 bước: lập mặt phẳng phụ `(KEF)` / `(SAM)` chứng minh cạnh giao tuyến đáy vuông góc với mặt phẳng phụ ở bước 1, rồi kẻ `EH ⊥ KF` / `AH ⊥ SM` ở bước 2 — hoạt động tổng quát cả khi chân đáy nằm trên cạnh (`P75_01`, `CRPF_GEN_01`) lẫn nội điểm trên cạnh đáy (`CRPF_GEN_09` `S.ABC` tại trung điểm `M ∈ BC`).
5. **Góc nhị diện (`P75_17`, `S2_17`, `CRPF_GEN_03`, `CRPF_GEN_10`) đã định hướng tia đúng gốc giao tuyến chưa?** Đúng. `_resolve_dihedral_ray_rays_and_angle` chọn đỉnh trên giao tuyến làm gốc (`tia FT và tia FE`, góc phẳng `∠TFE` trên `P75_17`; `tia XT và tia XW`, góc `∠TXW` trên `CRPF_GEN_03`), và loại bỏ ký hiệu máy `d, d'` trên `S2_17`.
6. **Khoảng cách dây cung hình trụ (`CPSEQ_CURVED_CYL_1`, `CRPF_GEN_07`) có chứng minh tường minh và hết lộ `3a` chưa?** Đúng. Bước 6 giải thích rõ `Gọi H là trung điểm dây cung AB: vì OH ⊥ AB và OH ⊥ OO' nên OH ⊥ (ABC)`, và sau khi bỏ `dist_note` ở bước mặt cắt song song trục, kiểm toán học sinh đạt `0` lộ đáp số `'3a'`.
7. **Dữ kiện và tỷ lệ từ đề bài (`D4`) có trung thực không?** Có. `_pick_source_edge_from_group` chọn đúng tên cạnh trong nguyên văn đề (`EF = 3a, EH = 5a` thay vì `FG`; `MN = 4a, MQ = 6a`; `PQ = 4a, PP' = 7a`) và giữ tỷ lệ chính xác `(1/4)` trên `P75_57`, `(2/3)` trên `CRPF_GEN_11`. Tên tâm khối nón/trụ đổi tên (`CRPF_GEN_06` tâm `P`, `CRPF_GEN_07` tâm `I`) không rơi về `'tâm O'` nhờ tra tọa độ hợp nhất `proof_graph` + `frame.points`.
8. **Các cụm từ máy móc gượng gạo đã bị loại bỏ chưa?** Toàn bộ cụm `'Chứng nhận điểm'`, `'đại lượng mục tiêu'`, `'điều kiện trực giao'`, `'mặt phẳng quy chiếu'` đều bằng `0` trên `55/55` ca và toàn bộ Step GOAL đã gọi tên đúng nhân chứng hình học (`đoạn EH`, `góc phẳng ∠TFE`, `đoạn PQ2`, mặt cầu đi qua `đỉnh S và đường tròn đáy`).
9. **Timeline hình thành mặt cầu 4 nhịp trong 1 bước (`Workstream G2`) đã hoạt động khi chạy thật chưa?** Có. Trên cả 3 đại diện (`SEC_SPHERE_AT_DIST`, `P75_47_mg_rtri`, `CPSEQ_CURVED_CONE_1`), cả capture có điều khiển (`p = 0.10, 0.38, 0.74, 1.00`) lẫn telemetry thời gian thực (`overrideProgress = null`: `SEC [0.076, 0.429, 0.972, 1]`, `P75_47 [0.076, 0.418, 0.863, 1, 1]`, `CONE [0.062, 0.406, 0.847, 1, 1]`) đều tiến đơn điệu qua 4 nhịp; đỉnh sẵn có (`K`, `S`) không bị ẩn ở nhịp 1; `sphere_radius_guide` hiển thị rõ nét bán kính ở nhịp 2 ngay cả khi trùng cạnh `KG`, và ẩn hoàn toàn khi hoàn tất; ẩn/hiện hình phụ đảo ngược (`chop-mat-cau-ngoai-tiep`, `P75_47`) khôi phục pixel difference `= 0`.
10. **Có hardcode hay chạm vùng cấm không?** `0` hardcode case ID/nhãn đỉnh/đáp số (`12/12` ca đổi tên/biến thể tổng quát qua sạch); `Rel98`, `WT-MAIN`, `H-1`, `holdout69`, `UCPFSQ/` nguyên vẹn.
11. **Step Editor giáo viên, RBAC học sinh và ranh giới VACL có giữ nguyên không?** Đúng. Teacher edit sống trên `chop-thiet-dien-ba-diem` thành công (`SM/SA = 1/4`) và từ chối nội tuyến edit sai (`SZ`), Student POST `/api/simulation/steps/edit` bị backend ASGI WT-01 chặn HTTP `403`, nút bút chì ẩn với học sinh trên `55/55` ca, `AXO_VACL_MODE = 'off'`, chưa tạo Candidate 167.

## 3. Bảng Cổng Kiểm Chứng (Gates A–I)

| Gate | Phạm Vi | Kết Quả | Bằng Chứng Chính |
| --- | --- | --- | --- |
| **Gate A** | Preflight, git lineage, frozen Rel98 & CACHE_VERSION 166 | **PASS** | [`receipts/cycle0_preflight_receipt.json`](receipts/cycle0_preflight_receipt.json) |
| **Gate B** | Xuất xứ điểm (provenance & zero premature visibility) | **PASS** | [`POINT_PROVENANCE_AND_CONSTRUCTION_REASONING_REPORT.json`](POINT_PROVENANCE_AND_CONSTRUCTION_REASONING_REPORT.json) |
| **Gate C** | Lý luận dựng hình (3-perp, nhị diện, dây cung, chéo nhau, vết song song) | **PASS** | `110/110` backend tests + [`contact_sheets/proof_reasoning_3perp_dihedral_multiplan_editor.png`](contact_sheets/proof_reasoning_3perp_dihedral_multiplan_editor.png) |
| **Gate D** | Độ trung thực D4 & tỷ lệ | **PASS** | `EF=3a, EH=5a`, `tâm P`/`tâm I`, `(1/4)`, `(2/3)` trong `test_crpf_point_provenance_and_pedagogy.py` |
| **Gate E** | Chất lượng văn phong tiếng Việt & zero answer leak | **PASS** | [`PEDAGOGICAL_STEP_QUALITY_AND_GENERALIZATION_REPORT.json`](PEDAGOGICAL_STEP_QUALITY_AND_GENERALIZATION_REPORT.json) (`33/33` `20/20`) |
| **Gate F** | Bảo toàn `Rel98`, multi-plan & 22 bài mẫu chính thức | **PASS** | `Rel98` SHA256 khớp + `22/22` mẫu sạch |
| **Gate G** | Step Editor, RBAC 403 & Workstream G2 mặt cầu 4 nhịp | **PASS** | [`contact_sheets/proof_sphere_formation_4beats_all3.png`](contact_sheets/proof_sphere_formation_4beats_all3.png) + HTTP `403` |
| **Gate H** | Chromium 0-port 55 ca + kiểm tra ảnh `read_file` | **PASS** | [`SCREENSHOT_MANIFEST.json`](SCREENSHOT_MANIFEST.json) (`55/55` WebGL, `0` lỗi console) |
| **Gate I** | Sạch junction/worktree, zero path leak, `reproduce_crpf.py` | **PASS** | [`receipts/cleanup_receipt.json`](receipts/cleanup_receipt.json) + `SHA256SUMS.txt` |

## 4. Ranh Giới Chưa Tuyên Bố (Honest Non-Claims)

- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` · `PRODUCTION_DEPLOYMENT_VERIFIED = NO` · `CANDIDATE_167_CREATED = NO`.
- `UI_REDESIGN_DEFERRED_TO_INTEGRATION` · `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`.
