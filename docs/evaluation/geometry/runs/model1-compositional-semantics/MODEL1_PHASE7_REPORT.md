# Model 1 Phase 7 · Owner Review

Commit SS1 `7b5e1d3131` bổ sung cách đọc nhiều điểm phụ trong cùng một mục tiêu diện tích và nhận vật chủ thiết diện qua tên loại khối. Ứng viên phục vụ thêm ba ca dương trong dev và thêm hai ca dương trên holdout nội bộ. P6-C tiếp tục là baseline đã được chấp nhận. Phase 7 được chuyển đến Owner Review với cùng AxoV10-R và preset `p4_c_selected`. [Kiến trúc](COMPOSITIONAL_SEMANTIC_ARCHITECTURE_REPORT.md) · [Manifest](run.json)

## Năng lực đã kiểm chứng

- Trên holdout nội bộ khóa trước lượt đo, strict tăng **26/28 → 28/28**. Chứng cứ tách riêng 17/17 ca dương đúng và 11/11 ca âm từ chối an toàn. H01 đọc hai trung điểm trong tam giác mô tả. H08 dựng thiết diện của lăng trụ. Wrong-served là 0/28 theo oracle và witness có sẵn. Gold âm kiểm từ chối và không có scene. Mức chính xác của taxonomy từ chối được theo dõi riêng.
- Bộ 28 đề lớn hơn 22 đề Phase 6. Một số họ cấu trúc trùng các bài đã biết. Mỗi case có oracle đại số hoặc witness hay lý do từ chối, với hash của câu hỏi, scorer và subject. Chưa đủ nguồn độc lập và nhãn kiểm định để mở rộng đến khoảng 60 đề. [Đầu vào và oracle](inputs/internal-holdout.json) · [Lock](inputs/internal-holdout.lock.json)
- Ứng viên qua 274 test mục tiêu và còn 1 lỗi chẩn đoán đã tái hiện trên P6-C. Hai hồi quy mới và toàn bộ 21 test của mô-đun dựng hình đã qua. Có 1072/1077 lượt đúng trên 13 suite routed. Mẫu có thể xuất hiện ở nhiều suite. Fresh-72 giữ 70/72 và một ca wrong-served raw, với hiệu chỉnh lịch sử 71/72 và 0 wrong-served sau adjudication. IP3-41 isolated giữ 41/41 exact oracle, F1 quan hệ strict 0.9756 và entailed 1.0. PH4_27 được kiểm case-level trong Phase4-60. Phase 5 internal giữ 7/8. Trên P75 raw-text, 24/54 có đầu ra số và 4 ca chỉ dựng có witness. [Kết quả theo case](MODEL1_PHASE7_EXPERIMENT_RESULTS.json)

## Ghép với SS2

Đối chiếu cả hai bản Model 1 trên cùng Git archive SS2 `b289d6b10c`, mốc xác minh Stage B. Lượt ghép dùng `optimized` và advisor `trained_policy`. Kết quả nghiên cứu Stage B giữ trong nguồn riêng. Báo cáo SS2 ghi 62/62 phép dựng đủ điều kiện gắn DC sau khi cập nhật bridge và comparator. Replay 91 đầu vào cũ xác nhận cùng 62/62 và tái hiện cả năm attachment còn thiếu. Ba bản ghi diện tích gồm hai câu nguồn khác nhau.

Tính thêm tám đầu vào dev, Kernel phục vụ **63 → 66 trên 99 bản ghi**. DC gắn **62 → 63** với plan tương đương exact authority. Trong các ca phục vụ ở P7-S, 66 có cùng hash đối tượng Scene3D và 66 qua kiểm continuity. Ba ca dev mới còn thiếu plan gồm D02, D03, D04. D04 có `PLANNER_GOAL_NOT_MATCHED`. Bảng ghi riêng GoalSpec, mã bridge/hook, số bước và đối chiếu cảnh. SYNC_H04 vẫn bị Source Gate từ chối trong raw-text replay, dù SS2 đã chứng nhận phạm vi payload được tiếp nhận. L0–L4 của báo cáo CICESQ là bằng chứng riêng. L6, sequence replay toàn phần và bề mặt học viên chờ lượt tích hợp. [Ma trận năng lực](GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json) · [Bàn giao hợp đồng](SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md)

## Sáu ca mở từ Phase 6

Cùng scorer sau hiệu chỉnh, strict tăng từ 16/22 lên 18/22, witness yêu cầu dựng từ 8/10 lên 9/10. Điểm trước hiệu chỉnh 14/22 giữ trong receipt lịch sử. Lượt chạy đồng thời bị timeout ở CS07. Receipt ghi cả lượt đầu và lượt chạy lại toàn bộ 22 đề với runtime riêng.

| Ca | P6-C | P7-S | Kết quả kiểm |
|---|---|---|---|
| CS02 | capability_gap | SERVED | Đọc mục tiêu “của lăng trụ”, dựng đúng thiết diện KLM’ và đối chiếu chứng chỉ khép kín. Câu đề chỉ yêu cầu dựng. |
| CS10 | verification_gap | verification_gap | Quan hệ hai đường song song vẫn vướng Source Gate hoặc biểu diễn mục tiêu. Cần kiểm cả target line và chứng chỉ song song. |
| CS15 | insufficient_specification | insufficient_specification | Hai hình trụ vô danh và đại từ không rõ vật chủ. Từ chối mơ hồ an toàn. Gold lịch sử dùng nhóm capability nên vẫn trượt strict. |
| CS16 | capability_gap | capability_gap | Cạnh bên 3a nhỏ hơn bán kính đáy cần cho chóp đều có cạnh đáy 10a. Đường hiện tại chưa nhận được mâu thuẫn hình học và trả nhóm capability. |
| CS18 | capability_gap | insufficient_specification | Parser nhận mục tiêu với danh từ “tứ diện”. Mặt phẳng Ω chưa khai dẫn tới yêu cầu làm rõ, đúng nhóm thiếu dữ kiện. |
| CS22 | capability_gap | capability_gap | Đề hình phẳng bị từ chối an toàn. Runner nội bộ khác cổng HTTP pre-provider trong cách gán failure category, do đó gold strict chưa khớp. |

## Dữ liệu và trọng số

Bốn bản ghi tổng hợp qua Source Gate, Exact Kernel và oracle độc lập được lưu ở split development. Nhóm gồm hai trung điểm, hình chiếu của trung điểm kèm toán hạng phụ, trung điểm của hai điểm dẫn xuất và trung điểm kết hợp trọng tâm. Ba phản ví dụ được kiểm từ chối, một ca singleton ở giữa danh sách được đưa vào quarantine. Kiểm sáu tập train/val V9–V11 bằng chuẩn hóa và độ giao tập token. Cùng cấu trúc chóp xuất hiện trong các ca dev, vì vậy số nhóm biểu thức không chứng tỏ phân tách huấn luyện.

AxoV10-R ở isolated mode đọc năm probe dương development, xuất payload đúng lược đồ trong cả năm nhưng cả năm không qua Source Gate và đều thiếu điểm mô tả. Bộ này xác nhận khiếm khuyết trong đường extraction ở cụm đang xét. Để quy nguyên nhân cho trọng số cần thử tách điều kiện prompt, wire và grammar với nhiều cấu trúc khác nhau. Có 0 bản ghi đủ điều kiện train và 0 bản ghi đủ điều kiện validation. Giữ checkpoint đã chọn. [Dữ liệu và quyết định học](MODEL1_DATASET_AND_LEARNING_REPORT.json)

## Runtime và điều kiện tích hợp

Pilot Windows chạy isolated SLM trên commit trước rà soát, với parser reconciliation tắt. Phép đo dùng bốn đề, bốn client, ABBA và 48 lượt sau warmup. Một slot qua nguồn 24/24 và đạt 16.517 lượt/phút, queue p95 12014.513 ms, inference p95 4262.02 ms. Hai slot qua nguồn 24/24 và đạt 19.851 lượt/phút, queue p95 8099.959 ms, inference p95 8087.62 ms. Trên các ca đo, hai arm có cùng tập hash payload từng ca. E2E p95 giảm từ 15471.1 xuống 13863.14 ms và CPU/request giảm từ 26.574 xuống 22.447 giây. RSS tăng từ 917.37 lên 1305.47 MiB. Vì vậy hai slot được giữ ở phạm vi thử nghiệm tải c4, còn preset tiếp tục dùng một slot.

Docker offline 4 vCPU và 4 GiB, 24 yêu cầu SLM mỗi arm. P6-C phục vụ 24/24 và P7-S phục vụ 24/24. p95 HTTP là 3703.05 và 6286.84 ms, cgroup peak là 1264.49 và 1184.77 MiB. Mỗi arm có 24 và 24 lượt gắn DC tương ứng. Hai lượt nối tiếp giúp đối chiếu tài nguyên trên cùng image. Pilot dùng commit đã harden sau rà soát. Biến động máy chủ giới hạn suy luận nguyên nhân.

Bộ guard tích hợp đạt 220/234. Có 14 test thất bại và 0 lỗi thiết lập, với 0 tên lỗi mới so với receipt P6-C. Candidate 166 khớp subject đóng băng. Hai cache key của preset development khác fingerprint giữa P6-C và P7-S. Khóa mặc định vẫn lệch ở `model1_semantic_fingerprint` và `hybrid_route_surface`. Gate tích hợp, Full T3, L6 và H-1 độc lập chưa đạt điều kiện ký duyệt. Mốc rollback là `cfd1b19bd41dce3f21cef7b534b0f5889118a2c4`. [Số đo và guard](MODEL1_PHASE7_EXPERIMENT_RESULTS.json) · [Trình tự tích hợp](SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md)

## So sánh từng chỉ số

| Metric | P6-C | Ứng viên Phase 7 | Delta | Verdict |
|---|---|---|---|---|
| Entity extraction | NOT_MEASURED | NOT_MEASURED | NOT_MEASURED | NOT_MEASURED |
| Coreference accuracy | NOT_MEASURED | NOT_MEASURED | NOT_MEASURED | NOT_MEASURED |
| Compositional semantic accuracy | 1/2 | 2/2 | +1 | IMPROVED_ON_FIXED_FIXTURE |
| Described auxiliary objects | 1/5 | 4/5 | +3 | IMPROVED_ON_DEV |
| Construction target accuracy | 6/7 | 7/7 | +1 | MORE_TARGET_WITNESSES |
| Geometry entity coverage | NOT_MEASURED | NOT_MEASURED | NOT_MEASURED | NOT_MEASURED |
| Geometry quantity coverage | NOT_MEASURED | NOT_MEASURED | NOT_MEASURED | NOT_MEASURED |
| Geometry relation coverage | NOT_MEASURED | NOT_MEASURED | NOT_MEASURED | NOT_MEASURED |
| Source grounding | 41/41 | 41/41 | 0 | PAIRED_IP3 |
| Raw SLM accuracy | 1.0 | 1.0 | 0 | PAIRED_IP3 |
| Routed semantic accuracy | 1072/1077 | 1072/1077 | 0 | RETAINED |
| Requested construction witnesses | 8/10 | 9/10 | +1 | IMPROVED_ON_REPLAY |
| Construction-only goals | 5/7 | 6/7 | +1 | IMPROVED_ON_REPLAY |
| Dynamic Construction attachment | 62/63 | 63/66 | +1 | ONE_ADDITIONAL_ATTACHMENT |
| Verified plan equivalence | 62/63 | 63/66 | +1 | ONE_MORE_CHECKED_EQUIVALENCE |
| L6 complete construction | NOT_MEASURED | NOT_MEASURED | NOT_MEASURED | NOT_MEASURED |
| Scene3D correspondence | 63/63 | 66/66 | +3 cảnh | MATCHED_FOR_PAIRED_SERVES |
| Wrong-served | 0/28 | 0/28 | 0 | RETAINED_ON_INTERNAL |
| New internal holdout | 26/28 | 28/28 | +2 | IMPROVED_INTERNAL_ONLY |
| New verified dataset records | 1 | 4 | +3 trong lượt | DEV_ONLY |
| Train-eligible records | 0 | 0 | 0 | NO_READY_ADDENDUM |
| Unique structural families | NOT_MEASURED | 4 mẫu biểu thức / 1 họ vật chủ | NOT_MEASURED | LIMITED |
| Model weights selected | qwen3-0.6b-axo-v10r-q4_k_m | qwen3-0.6b-axo-v10r-q4_k_m | 0 | RETAINED |
| Inference p50/p95 (ms) | 4254.78/4455.62 | 3540.74/4262.02 | Khác workload | PILOT_REFERENCE |
| Output tokens | 92/94 | 77.0/84 | Khác workload | PILOT_REFERENCE |
| Successful SLM throughput (req/min) | 14.26–15.13 | 16.517 | Khác workload | PILOT_REFERENCE |
| Queue waiting p50/p95 (ms) | p95 12225.743 | 10846.32/12014.513 | Khác workload | PILOT_REFERENCE |
| Linux E2E p95 (ms) | 3703.05 | 6286.84 | +2583.79 | PAIRED_PILOT |
| CPU time/request (ms) | 11975.83 | 14335.42 | +2359.59 | PAIRED_PILOT |
| Peak RAM (MiB) | 1264.49 | 1184.77 | -79.72 | PAIRED_PILOT |

Mẫu số, phạm vi pilot và định nghĩa chỉ số có trong so sánh máy đọc được. [So sánh Phase 7](MODEL1_PHASE7_COMPARISON.json)
