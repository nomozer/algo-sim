# Model 1 Phase 9 · Owner Review

Chọn **P8-S** làm baseline phát triển cô lập. Giữ **AxoV10-R**, một slot, context 1536 và `compact_tuple_v10` trong preset đang dùng. Đưa `compact_refs_v1` vào thử nghiệm ngữ nghĩa. Mốc rollback là P6-C. Cache và nghiệm thu tích hợp vẫn chờ điều phối.

## Biểu diễn và hợp đồng

Triển khai tại `c1151b4d70`. Mỗi row có loại, ID cục bộ và trích đoạn nguyên văn. Điểm dẫn xuất dùng `@id` với cùng kiểu toán hạng và thứ tự như TypedFactNext /2. Codec tách ký hiệu nguồn khỏi ID nội bộ, giữ các ký hiệu prime trong trích đoạn và giữ số đo ký hiệu. Source Gate đánh giá vai trò mệnh đề và giả thiết. Exact Kernel, Planner và SS2 giữ quyền xác minh toán học và dựng hình.

| Năng lực | Tuple V10 | Wire mở rộng | Round-trip | Source Gate | SS2 |
|---|---|---|---|---|---|
| Đa diện đặt tên và số đo ký hiệu | Có | Có | 72 cặp label cùng nguồn để đo chi phí | Các label đã xác minh | Trên các probe gold đã chọn |
| Điểm mô tả, trung điểm lồng, hình chiếu và trọng tâm | Thiếu alias vô danh được chứng minh nguồn | Row kiểu hóa, `@id`, tối đa hai mức | Kiểm arity, graph, lỗi tham chiếu và cycle | Kiểm theo vai trò mệnh đề | Điểm lồng trong probe diện tích đa giác |
| Khối cong đặt tên và thiết diện trục | Giới hạn từ vựng và mục tiêu | Giữ khối, mặt phẳng và mục tiêu dựng/lượng đo | Tám fixture bổ sung | 8/8 cùng kernel và witness | Hai họ thiết diện trục trong gold replay |
| Chỉ dựng thiết diện, giao tuyến và nhiều mục tiêu | Thiếu biểu diễn mục tiêu native | Section rows và simulation goals | Giữ đúng mục tiêu và toán hạng | Mệnh đề phải yêu cầu đúng đối tượng | Giao tuyến có DC, sáu witness dựng trung điểm thiếu goal cho DC |
| Khối cong vô danh và tiếp xúc tổng quát | Chờ contract | Có thể định danh nội bộ | Chờ schema cho khối vô danh | Cần ký hiệu và điều kiện nguồn | Chờ C1/C4 |

Mở rộng opcode V10 sẽ trộn ID mới với cách diễn giải nhãn cũ. Dùng row thực thể chung cho ký hiệu nguồn và tham chiếu kiểu hóa. Độ sâu hai mức đáp ứng miền đã xác minh, nên không cần một bộ thực thi biểu thức riêng.

Giới hạn gồm 16.000 byte, 48 row, 48 mục trong một container và chiều sâu dữ liệu tối đa 5. Đo 285 lượt lower trên 95 labels cho p50/p95 0.275/0.42 ms, với 26403 byte peak theo tracemalloc cho fixture lớn nhất được đo. 23 kiểm thử wire và V10 giữ nguyên hành vi dự kiến, gồm cả dựng không có đáp số, prime và nguyên văn quote. [Bằng chứng biểu diễn](SEMANTIC_REPRESENTATION_QUALIFICATION.json)

## Dữ liệu và học

Đã tái kiểm cả 195 bản ghi geometry-verified Phase 8. Có 123 bản ghi trước đây vướng wire V10 nay round-trip và xác minh được. Trong 95 mẫu nhắm mục tiêu mới có 75 train và 20 validation, cộng 8 mẫu replay V10 vào lượt học. Nhóm được tách theo họ khối và cấu trúc. Các bản ghi cách ly chưa được tự động chuyển nhóm. Overlap cấu trúc với tập protected chưa được đo.

| Metric | Phase 8 | Phase 9 | Delta |
|---|---:|---:|---:|
| Bản ghi geometry-verified từ nguồn Phase 8 dùng để tái kiểm | 195 | 195 | 0 |
| Train đủ điều kiện | 52 | 75 | +23 |
| Validation đủ điều kiện | 20 | 20 | 0 |
| Mẫu lần đầu biểu diễn được và qua kiểm chứng | — | 123 | +123 |
| Nhóm train/validation đủ điều kiện | 13/5 | 21/5 | +8/0 |
| Train chỉ dựng / khối cong / điểm vô danh | — | 40 / 12 / 23 | — |
| Train điểm lồng có quan hệ phụ thuộc | — | 3 | — |
| Replay legacy trong epoch | 0 | 8 | +8 |
| Quarantine Phase 8 được giữ ngoài training | 45 | 45 | 0 |

Scorer khóa trước khi học dùng hệ số exact, đơn vị, bậc và witness dựng. Đối chứng chấp nhận biểu thức tương đương và từ chối sai bậc, sai đơn vị hoặc sai hệ số. Kiểm prime dùng notation chuẩn trong payload và trích đoạn nguyên văn trong source. Đối chứng dựng hoàn chỉnh yêu cầu witness ngay cả khi đáp số rỗng.

Trên validation, V10 sinh JSON hợp lệ 20/20, qua Source Gate 2/20 và đạt đủ mục tiêu 1/20. Một ca đã phục vụ thiếu witness dựng được yêu cầu. Thử trực tiếp AxoV10-R với grammar mới cho 4/4 JSON nhưng 0/4 schema canonical trên bốn ca đã chọn. Thử này kiểm khả năng chạy grammar của format mới. Khả năng sinh format sau huấn luyện được đánh giá riêng.

Lượt LoRA cục bộ gồm hai epoch trên parent FP16 AxoV10-R, 83 mẫu train và 20 mẫu validation. Loss validation từ 1.25862 xuống 0.01570 ở checkpoint chọn. Huấn luyện và export mất 1120.3 giây, peak 3440.5 MiB GPU. GGUF Q4_K_M thử nghiệm có hash `871f64109f9f` và kích thước 378.3 MiB. Manifest giữ digest của parent, active pointer, checkpoint và các tập cũ.

| Validation metric | AxoV10-R V10 | Phase 8 LoRA V10 | Phase 9 LoRA r1 |
|---|---:|---:|---:|
| Raw JSON | 20/20 | 20/20 | 16/20 |
| TypedFactNext /2 hợp lệ | 10/20 | 10/20 | 3/20 |
| Khớp ngữ nghĩa exact | 0/20 | 0/20 | 1/20 |
| Qua Source Gate | 2/20 | 2/20 | 2/20 |
| Đáp ứng đủ mục tiêu và witness | 1/20 | 1/20 | 2/20 |
| Phục vụ sai hoặc thiếu witness | 1/20 | 1/20 | 0/20 |
| Atom ngữ nghĩa khớp / kỳ vọng | 50/88 | 50/88 | 14/88 |
| Section điểm mô tả | 0/4 | 0/4 | 0/4 |
| Section điểm lồng | NOT_MEASURED | NOT_MEASURED | NOT_MEASURED |
| Section khối cong | 0/8 | 0/8 | 0/8 |
| Section mục tiêu chỉ dựng | 0/8 | 0/8 | 3/8 |
| Tokens sinh p50/p95 | 82/122 | 83/117 | 249/383 |
| Tokens prompt p50/p95 | 934/972 | 934/972 | 434/447 |
| Native inference p50/p95 ms | 3857.42/4789.04 | 4851.74/5861.38 | 7376.45/14996.29 |
| Kích thước GGUF byte | 396704704 | 396704608 | 396704608 |

Holdout nội bộ khóa 62 ca gồm 54 ca đa diện/mơ hồ và tám ca cong có mục tiêu ghép. Số ca đáp ứng đủ mục tiêu là **0/62** với V10 và **2/62** với r1. Wrong-served lần lượt là 0/62 và 0/62. Các họ mục tiêu ghép được giữ ngoài train/validation. Một số thành phần hình học và vật chủ đã xuất hiện trong phát triển.

Trên các ca có yêu cầu khả giải, số ca đạt đủ mục tiêu là 0/56 với V10 và 2/56 với r1. Ca mơ hồ được từ chối đúng mã là 0/6 và 0/6.

Ở lần tạo đầu, witness mặt cắt dùng tên canonical `P` trong khi Scene3D hiển thị `(P)`, làm tám ca cong bị loại. Đã kiểm lại trong supplement riêng rồi khóa trước khi chấm. Receipt lần tạo đầu và bộ 54 ca được giữ nguyên.

| Nhóm đối tượng vô danh đã phơi Phase 7 | AxoV10-R V10 | LoRA r1 |
|---|---:|---:|
| Đọc đúng section điểm mô tả | 0/5 | 0/5 |
| Qua Source Gate | 0/5 | 0/5 |

D05 giữ nhãn ngữ nghĩa chẩn đoán và oracle độc lập. D05 vẫn vướng `SOURCE_OBJECT_MISMATCH` trên gold typed từ nguyên văn. Năm probe cũ giữ nhãn development. [Kết quả từng ca và evidence hash](MODEL1_PHASE9_EXPERIMENT_RESULTS.json) · [Dữ liệu và checkpoint](MODEL1_DATASET_AND_LEARNING_REPORT.json)

## Dựng hình và SS2

CIRC `fc9a4bf662` giữ receipt lịch sử 66 ca DC tương đương trên 104 đầu vào. Trên 40 probe gold mới, 40 qua Kernel, 40 giữ đáp số exact, 40 có Scene3D trùng hash và 34 gắn DC tương đương. Sáu ca chỉ dựng trung điểm có scene và witness hợp lệ, nhưng Bridge hiện chưa cho planner một mục tiêu phù hợp.

| Năng lực | SS1 baseline | SS1 r1 | Snapshot CIRC | DC | L6 | Blocker |
|---|---|---|---|---|---|---|
| Giao tuyến và mục tiêu ghép | V10 giới hạn mục tiêu | Giữ giao tuyến và target canonical | Kernel giữ Scene3D | Tương đương trên các probe đã chọn | NOT_MEASURED | Replay toàn tuyến |
| Dựng trung điểm | Thiếu mục tiêu native | `highlight_geometry` và witness | 6/6 scene khớp | 0/6, `MISSING_GOAL` | NOT_MEASURED | Mapping goal cho SS2 |
| Thiết diện trục kèm đo khối cong | Wire V10 hạn chế | 8/8 fixture typed qua cổng | Hai họ qua kernel | 2/2 CIRC gold | NOT_MEASURED | Mệnh đề dựng standalone cần Source Gate |
| Điểm lồng trong mục tiêu diện tích | Không truyền được tham chiếu mô tả | Canonical hai mức | 3/3 scene khớp | 3/3 CIRC gold | NOT_MEASURED | Kiểm replay và học sinh mục tiêu |

Từ lượt sinh trực tiếp trên validation, 2 payload đã qua nguồn được replay trên SS2. Kernel phục vụ 2 và SS2 gắn DC tương đương cho 2.

Từ lượt sinh trực tiếp trên holdout đa diện, 3 payload đã qua nguồn được replay trên SS2. Kernel phục vụ 2 và SS2 gắn DC tương đương cho 2.

Đối chiếu sáu ca Phase 8 còn mở cho thấy mã chặn ở Source Gate hoặc bước ràng buộc mệnh đề, gồm câu đo đạc của khối cong, dấu đường kính và mục tiêu dựng thiết diện. Chi tiết từng ca và chủ sở hữu thay đổi nằm trong bàn giao. L6 và phép chiếu dành cho học viên qua HTTP chờ subject điều phối. [Ma trận hình học](GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json) · [Bàn giao](SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md)

## Runtime và cache

Đo Linux 4 vCPU, 4 GiB, không mạng trên archive chính xác của P6-C và P8-S. Cùng image và AxoV10-R, một slot, bốn thread. Mỗi lượt có 32 parser, 24 genuine và 16 repeat-cache. Bốn lượt genuine đều 24/24 served và 24 DC, không OOM hoặc cross-request leakage quan sát được. ABBA dùng cùng cây simulation đi kèm hai commit. Replay tương thích CIRC ở trên có subject SS2 riêng.

| Lượt | Inference p50/p95 ms | Queue p95 ms | HTTP E2E p95 ms | Phục vụ/phút | CPU ms/yêu cầu | Peak MiB | Served |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 P6-C | 2457.27/2882.74 | 0.007 | 3170.5 | 22.359 | 9751.67 | 1264.76 | 24/24 |
| 2 P8-S | 2563.67/2908.36 | 0.008 | 3314.02 | 21.318 | 10269.17 | 1210.68 | 24/24 |
| 3 P8-S | 2410.07/2888.58 | 0.007 | 3160.87 | 22.42 | 9722.08 | 1211.53 | 24/24 |
| 4 P6-C | 2373.28/2627.45 | 0.006 | 3088.2 | 23.031 | 9453.75 | 1209.32 | 24/24 |

Trên 72 cặp gold tương thích V10, prompt content p50 giảm 928 → 421 token. Completion p50 tăng 85 → 312 token do r1 giữ thêm cấu trúc và quote. Các số đó chưa tính chat template. Giữ bốn thread ở comparator và giữ kết quả mixed một slot của Phase 8 cho incumbent. Native latency của format mới nằm trong bảng validation.

Lượt Linux riêng dùng cùng 20 đề validation cho mỗi arm, không cache, không recovery và không gắn DC. CPU bình quân gồm chi phí khởi động. Phép đo này có một lượt mỗi arm.

| Arm | Native p50/p95 ms | Queue p95 ms | E2E p95 ms | Ca đúng/phút | CPU ms/yêu cầu | Peak MiB | Served | OOM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| AxoV10-R V10 | 5125.69/7111.44 | 0.007 | 7324.451 | 0.577 | 19366.837 | 1064.328 | 2/20 | 0 |
| Phase 9 LoRA r1 | 8901.03/20467.13 | 0.018 | 15545.637 | 0.546 | 42479.076 | 1789.488 | 2/20 | 0 |

Đối với r1, chưa đo cold startup riêng, mixed traffic, recovery có điều kiện hoặc Linux sustained.

Kiểm thử cache đã gieo một phản hồi từ chối cũ dưới đúng key. Hai lượt HTTP đều chạy chẩn đoán hiện hành và trả `UNRESOLVED_REFERENCE`. Row cũ vẫn có hit_count bằng 0. Response `SERVED` giữ khả năng cache hit. Semantic extraction cache mang hợp đồng và cấu hình của wire. Phép đo r1 tắt cache và reconciliation.

## Quyết định nghiệm thu

83 kiểm thử mục tiêu đã qua. P8-S giữ các verdict của 13 suite Phase 8 với 1.072/1.077 lượt đúng và IP3 41/41 exact. Ứng viên LoRA sử dụng wire thử nghiệm cùng checkpoint tách riêng. Các phép đo cho trọng số thử nghiệm có scope riêng.

Khi chạy LoRA Phase 9 lại trên V10, IP3 exact đạt 41/41 (0 ảo giác). Tuy nhiên, giữ trọng số AxoV10-R làm mặc định phát triển do kết quả mục tiêu mới còn thấp (2/20 validation, 2/62 holdout) và chi phí trễ/RAM của r1 cao hơn đáng kể.

Giữ nguyên mốc lịch sử Candidate 166. Bảng phân loại 14 guard kế thừa ở receipt Phase 8 giữ thẩm quyền cho subject lịch sử. Khóa tích hợp còn lệch. Full T3, L6 và H‑1 độc lập chờ subject điều phối và phê duyệt Owner. [So sánh](MODEL1_PHASE9_COMPARISON.json) · [33 điều kiện nghiệm thu](run.json)

## Tiếp nối phiên thực thi (Session continuation)

- **Previous agent execution state:** Agent trước dừng sau khi commit `c1151b4d70`, cập nhật nháp `docs/CODE_INDEX.md`, `docs/EVIDENCE_INDEX.md` và bộ báo cáo sơ bộ `08:40:38` trong thư mục run; tiến trình chạy cuối `trained-holdout.json` bị ngắt tại ca `33/54` (`08:41:04`) để lại file `0` byte, không còn tiến trình Python/`llama-server`/Docker hoặc Git lock đang mở.
- **Recovered context:** Khôi phục đầy đủ quy tắc repo, kiến trúc `Hybrid /4`, chứng cứ Phase 8 (`0f4b4eeeb`), `plan.md`, hợp đồng 33 mục trong `run.json`, snapshot SS2 chỉ-đọc (`fc9a4bf662`, preflight quan sát `864cbe26d2`), sổ lưu trữ rev `7` và bộ script/receipt trong `research/SS1/semantic-representation-20261206`. Nguyên văn prompt đầu phiên của agent trước không được lưu nguyên bản trong repo và được tái dựng nhất quán từ `plan.md`, `run.json` và chỉ thị tiếp quản.
- **Preserved changes:** Bảo toàn nguyên vẹn commit `c1151b4d70` (`backend/app/ai/local_semantic_wire.py`, `backend/tests/geometry/test_local_semantic_wire.py`, `backend/tests/test_hybrid_route_d_cache_and_rollback.py`), hai file `wire` và `evaluate_learning.py` bị khóa SHA-256 trong `inputs/internal-holdout.lock.json`, các tool/handoff của Phase 9 và cập nhật ở `docs/CODE_INDEX.md`, `docs/EVIDENCE_INDEX.md`.
- **Preserved artifacts:** Giữ nguyên toàn bộ tài sản được bảo vệ (`active_model.json` `acbec944512b...`, `AxoV10-R` `3b32eaeefdc8...`, Phase 8 LoRA `5195b52c24e2...`, các tập `datasets_v9..v11`, Candidate 166 `fa4a8f6dc`), checkpoint/GGUF đã train (`AxoCompactRefs-Q4_K_M` `871f64109f9f...`), log bị ngắt được sao lưu sang `trained-holdout-interrupted-084104.log` và log `llama-server` tương ứng.
- **Resumed task:** Xóa riêng file stub `trained-holdout.json` `0` byte, hoàn thành phần đánh giá còn lại trong `run-learning.ps1`, chạy trọn vẹn `run-supplements.ps1`, `run-development.ps1`, `run-linux-comparison.ps1`, kết xuất lại báo cáo, đồng bộ `run.json`, kiểm chứng cổng cuối và commit trên nhánh SS1.
- **Reused experiment evidence:** Tái sử dụng nguyên trạng (không chạy lại) các kết quả đã xác minh trước đó: ABBA Linux `P6-C` vs `P8-S` (`4` lượt × `24` SLM), huấn luyện/xuất `AxoCompactRefs-Q4_K_M`, `representation-cost.json`, `baseline-validation.json` (`20`), `untrained-wire-smoke.json` (`4`), `trained-validation.json` (`20`), `ss2-gold-replay` (`40`), `ss2-native-validation-replay` (`2`) và 13 suite kế thừa Phase 8 (`1.072/1.077`, IP3 `41/41`).
- **Rerun experiments và lý do:** Chạy lại đủ `54` ca `trained-holdout.json` do lượt trước bị ngắt giữa ca `33/54` để lại file `0` byte (`evaluate_learning.py` ghi JSON nguyên khối khi kết thúc), và thực thi các lượt còn thiếu: `baseline-holdout.json` (`54`), `baseline-curved.json` (`8`), `trained-curved.json` (`8`), `trained-ip3.json` (`41`), `phase8-lora-validation.json` (`20`), `ss2-learned-replay` (`3` grounded payloads), `baseline-dev-composition.json` / `trained-dev-composition.json` (`5×2`) và cặp Linux 4c/4g validation (`20×2`), sau đó xác minh lại test mục tiêu và docs audit.
- **Remaining blockers:** Lệch khóa cache tích hợp với Candidate 166 (`model1_semantic_fingerprint`, `hybrid_route_surface`), `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` (chiếu `student-construction-bundle/1`), điều chỉnh `Source Gate` / contract `C1–C5` cần chủ sở hữu chung, nghiệm thu dựng hình `L6`, `Full T3` trên subject điều phối và bộ kiểm định độc lập `H-1`.
- **Final implementation identity:** Nhánh `feat/model1-development-optimization`, mã sản phẩm giữ nguyên tại `c1151b4d70a81411ca4c7af2d6bf0502d0f1c43f` + commit bằng chứng Phase 9 sau phiên tiếp quản; baseline chọn `P8-S` (`170251f706`), rollback `P6-C` (`cfd1b19bd`), model chính `AxoV10-R` (`3b32eaeefdc80c32b85fd8b93fb8fa28c1a04a14b6cd7c7a8559fbcb0303e844`, wire `compact_tuple_v10`), model thử nghiệm giữ cô lập `AxoCompactRefs-Q4_K_M` (`871f64109f9ff55d1958f7c1e845458a0f29fda2af902cdcc1a972b1086189f1`, wire `compact_refs_v1`), SS2 ghim `fc9a4bf66211437ebc23011ffb1b673ae6703a6b` (HEAD quan sát `864cbe26d2`), `active_model.json` giữ nguyên (`acbec944512b6fcdc589f844876bb7f1802d472d1b43702c9e6af99232db211d`), `0` lượt gọi AI ngoài.
