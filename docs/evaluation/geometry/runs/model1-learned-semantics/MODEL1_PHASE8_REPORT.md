# Model 1 Phase 8 · Owner Review

Giữ **P6-C** làm baseline phát triển, giữ **AxoV10-R** và preset **`p4_c_selected`** với một slot. Đưa **P8-S `170251f706`** vào Owner Review cho phần ngữ nghĩa. P8-S giữ nguyên parser Phase 7 và sửa chẩn đoán khi đề tham chiếu mặt phẳng chưa định nghĩa. Trạng thái từ chối fail-closed được giữ. Kiểm thử đã tái hiện lỗi trước sửa và 116 kiểm thử liên quan đạt sau sửa. [Kết quả theo ca](MODEL1_PHASE8_EXPERIMENT_RESULTS.json) · [Manifest](run.json)

## Ngữ nghĩa, học và dữ liệu

AxoV10-R sinh JSON hợp lệ trên cả 12 ca cho mỗi prompt. Mỗi arm có 9 payload qua schema canonical. Với 7 ca có gold ngữ nghĩa so sánh được, prompt hiện tại khớp chính xác 3 ca và prompt rút gọn khớp 2 ca. Source Gate nhận lần lượt 4 và 3 payload. Tứ diện có tên qua Gate ở hai arm, nhưng thiếu gold ngữ nghĩa hoàn chỉnh trong ablation. Cả hai arm đều bỏ sót đối tượng không tên trên năm probe Phase 7 và không có probe nào qua Gate. Tắt parser reconciliation, result cache và prompt cache trên cả hai arm.

Prompt rút gọn giảm 60 prompt tokens mỗi ca. Completion p95 tăng từ 114 lên 133 tokens, inference p95 từ 5853 lên 5981 ms, làm mất premise đã xác minh ở chóp vuông có tên. Giữ prompt và GBNF hiện tại. Compact tuple V10 round-trip được các truy vấn đo có điểm phụ định danh đã chọn. V10 thiếu biểu diễn ổn định cho toán hạng vô danh lồng nhau, section dẫn xuất và hai mục tiêu chỉ dựng đã kiểm. Dữ liệu huấn luyện giữ trong phạm vi wire đã kiểm chứng. [Ablation và kiểm thử biểu diễn](MODEL1_PHASE8_EXPERIMENT_RESULTS.json)

Tạo **224 mẫu tổng hợp**, xác minh **195 mẫu trên chín họ khối** bằng nguyên văn tiếng Việt, Source Gate, oracle exact độc lập và witness khi câu yêu cầu dựng. Các trường hợp đòi suy ra ngoài miền exact hoặc sai witness được cách ly. Có 52 train-eligible, 20 validation-eligible, 59 development, 45 quarantine và 48 reserve. Loại thêm 20 bản ghi của năm nhóm giao với holdout mới trước lượt học. Protocol dùng **32 train và 20 validation**, chia theo nhóm vật chủ và cấu trúc mục tiêu, trên năm họ khối đa diện. Không dùng replay V9–V11 làm nhãn trong trial. Overlap cấu trúc với các tập được bảo vệ chưa đo. [Phân bố dữ liệu, manifest và lượt học](MODEL1_DATASET_AND_LEARNING_REPORT.json)

Hoàn tất một epoch LoRA cục bộ từ parent AxoV10-R FP16 và xuất GGUF thử nghiệm Q4_K_M 5195b52c24e2. Hai arm chạy cùng prompt, GBNF, wire và 20 ca validation, với reconciliation và recovery tắt.

Scorer chuỗi hiển thị ban đầu ghi AxoV10-R 15/20 và kích hoạt lượt LoRA. Các mẫu dùng đơn vị ký hiệu làm lộ lỗi phương pháp đo. Bảng dưới chấm lại theo hệ số, bậc và đơn vị exact. Receipt điểm ban đầu được giữ nguyên.

| Validation | AxoV10-R | LoRA thử nghiệm |
|---|---:|---:|
| Qua Source Gate | 20/20 | 20/20 |
| Khớp tập atom ngữ nghĩa | 20/20 | 20/20 |
| Qua oracle exact | 20/20 | 20/20 |
| Đồng thời đạt cả ba tiêu chí | 20/20 | 20/20 |

Validation loss khi huấn luyện giảm từ 0.11935 xuống 0.03369. Huấn luyện và xuất model mất 172.79 giây với VRAM peak 2960.7 MiB.

Hai bộ trọng số có cùng kết quả qua Gate, atom ngữ nghĩa và oracle exact trên 20 ca. Giữ AxoV10-R. Checkpoint thử nghiệm, model spec và các receipt validation được lưu trong kho nghiên cứu đã đăng ký.

| Cải tiến | Parser | Biểu diễn | Prompt/grammar | Trọng số | Bằng chứng |
|---|---|---|---|---|---|
| Giữ thứ tự điểm phụ và nhận vật chủ thiết diện | Giữ Phase 7 | TypedFactNext /2 | Giữ hiện hành | AxoV10-R | 28/28 trên bộ Phase 7 |
| Phân loại mặt phẳng chưa định nghĩa | Giữ parser, sửa diagnostics | Đọc witness typed có sẵn | Giữ hiện hành | AxoV10-R | Red/green, 116 test |
| Quan hệ điểm phụ có tên | Tắt reconciliation | Ba ca round-trip | Prompt rút gọn mất một kết quả đúng | AxoV10-R | 24 lượt paired |
| Quan hệ vô danh lồng nhau | Parser Phase 7 xử lý trong miền hiện có | Thiếu chỗ trong tuple V10 | 0/5 qua Gate trên cả hai arm | Chưa đo tác động riêng | Probe D01–D05 |
| Học premise và mục tiêu đo đa diện | Tắt reconciliation | Label được gate trước khi chọn | Giữ prompt và GBNF | LoRA thử nghiệm trên parent V10-R | Xem receipt validation |

## Giữ hồi quy và holdout mới

Holdout 40 đề khóa trước replay gồm 28 ca dương và 12 ca âm. Strict giữ nguyên theo scorer khóa. Lượt kiểm bổ sung xác minh hai cách biểu diễn góc tương đương, chứng chỉ khép kín của thiết diện và ký hiệu prime của đỉnh hình lập phương. Bản ghi raw giữ nguyên. Không có ca âm nào được phục vụ. Sáu ca dương còn từ chối ở P8-S gồm dạng đo và dựng vượt miền đang hỗ trợ hoặc thiếu grounding. Bộ đề có nhiều cách diễn đạt mới và giao cấu trúc với các họ đã biết. [Đề, oracle và witness](inputs/internal-holdout.json) · [Lock](inputs/internal-holdout.lock.json) · [So sánh](MODEL1_PHASE8_COMPARISON.json)

| Chỉ số | P6-C | P7-S | P8-S | Phạm vi |
|---|---:|---:|---:|---|
| Holdout mới, strict | 28/40 | 31/40 | 31/40 | Cùng đề và scorer |
| Holdout mới, sau exact adjudication | 30/40 | 34/40 | 34/40 | Công bố cạnh số raw |
| Ca âm bị phục vụ | 0/12 | 0/12 | 0/12 | Holdout mới |
| Ca phục vụ trượt strict | 2 | 3 | 3 | Representation của oracle/witness, đã kiểm riêng |
| Có witness yêu cầu dựng theo scorer raw | 3 | 4 | 4 | Subset có witness holdout mới |
| Đề phục vụ và qua nguồn | 18 | 22 | 22 | Holdout mới |
| Raw SLM khớp gold, tập dev mới | NOT_MEASURED | NOT_MEASURED | 3/7 | Ablation prompt hiện tại |
| Raw SLM đọc đúng toán hạng vô danh | NOT_MEASURED | 0/5 | 0/5 | Cùng họ dev Phase 7 |
| Train-eligible mới | 0 | 0 | 52 | Trial dùng 32 sau loại giao nhóm |
| Họ vật chủ có mẫu mới xác minh | NOT_MEASURED | 1 | 9 | Train/validation chỉ gồm năm họ |
| Trọng số giữ lại | AxoV10-R | AxoV10-R | AxoV10-R | GGUF cùng SHA-256 |
| L6 replay, Full T3, H-1 độc lập | NOT_MEASURED | NOT_MEASURED | NOT_MEASURED | Cần điều phối |

Trên **13 suite**, P8-S giữ đúng trạng thái và verdict của từng ca so với P7-S (**1.072/1.077** lượt đúng). Phase3 đạt 88/88, Phase4 60/60, M1GI 64/64. IP3 isolated đạt 41/41 oracle exact và 41/41 qua Source Gate. Fresh-72 giữ raw 70/72 và một ca wrong-served theo gold cũ; receipt hiệu chỉnh có 71/72 và 0 wrong-served. Các suite có thể dùng lại cùng nguồn. P75 raw-text có 24/54 đầu ra số và 4 ca chỉ dựng xác minh đúng mục tiêu. Replay các scorer cũ đạt P5 7/8, P6 18/22. Mã thay đổi từng ca nằm trong receipt. [Bảng hồi quy theo ca](MODEL1_PHASE8_EXPERIMENT_RESULTS.json)

## Dựng hình qua hợp đồng SS2

Ở snapshot SS2 `fc9a4bf662`, 66/104 đầu vào qua Kernel, 66 lượt có DC tương đương exact authority và 66 lượt có nội dung đối tượng Scene3D trùng hash. 66 lượt qua kiểm continuity. Cycle 2 dùng cùng 104 đầu vào và ghi 63 DC tương đương; bộ Phase 7 trước đó có 99 đầu vào. Bảo toàn năm ca gắn dựng lịch sử. Đo riêng khả năng tái dựng L6 khi tích hợp.

| Probe | SS2 Cycle 2 | Snapshot xác minh |
|---|---|---|
| P7_D02 | NO_PLAN_FOUND_WITHIN_BUDGET | ATTACHED · EQUIVALENT |
| P7_D03 | UNSUPPORTED_OPERATOR | ATTACHED · EQUIVALENT |
| P7_D04 | ANSWER_UNKNOWN | ATTACHED · EQUIVALENT |

So với Cycle 4, snapshot CIRC cuối giữ nguyên 104/104 bản ghi SS1 và 104/104 bản ghi đối chiếu SS2 có planner copy-on-write.

| Capability | SS1 đã xác minh | Contract đang mở | Witness hoặc blocker |
|---|---|---|---|
| C1 · vật chủ vô danh | Khối có tên hoặc trục/tâm định danh | Internal ID độc lập ký hiệu nguồn, nhiều vật chủ cùng loại | CS15 từ chối mơ hồ |
| C2 · khối cụt | Thiết diện song song đáy của nón mẹ | Hai đáy có thứ tự, chiều cao và đẳng dạng của khối độc lập | Chờ geometry contract |
| C3 · thiết diện cong | Hai ca axial có target và DC tương đương | Ràng buộc yêu cầu chỉ dựng với section đã khai, góc và đường sinh | SYNC_H04 và câu thêm “Dựng thiết diện.” còn vướng Gate |
| C4 · tiếp xúc nhiều vật chủ | Mẫu nội/ngoại tiếp được kiểm exact | Hai vật chủ, tiếp xúc và vị trí tương đối | Chờ geometry contract |
| C5 · toán hạng tổ hợp | D01 và các ca diện tích Phase 6 có witness | Inline section, ký hiệu của operand, giả thiết có điều kiện | `P6_INLINE_SECTION`, `V(W.EFG)`, `FH_56` còn từ chối |

CS10 thiếu grounding cho quan hệ và mục tiêu dựng. CS16 là mâu thuẫn hình học vì cạnh bên nhỏ hơn bán kính ngoại tiếp đáy. Raw-text hiện dừng ở Source Gate. CS22 nằm ngoài miền hình không gian. Quyền sửa bridge, planner, Kernel và Scene3D giữ ở SS2; chủ shared core điều phối Source Gate, schema và cache. [Ma trận có mã từng lớp](GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json) · [Cách tái tạo và checklist tích hợp](SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md)

## Runtime

Parser đo riêng theo thứ tự ABBA trên 11 đề với cache tắt. Ca 60 toán hạng nối sai tiếp tục dừng ở parser partial. Phần parse tam giác trên hai lượt P7-S không vượt 0,14 ms trong probe này. Đây là phép đo span cục bộ, cùng hệ điều hành và máy, với chi phí nhỏ hơn nhiều so với native inference.

| Phép đo | Giả thuyết | Correctness | Latency | Throughput | CPU/RAM | Quyết định |
|---|---|---|---|---|---|---|
| Prompt rút gọn | Ít token đầu vào | 3 qua Gate so với 4 | Inference p95 5.981 so với 5.853 ms | NOT_MEASURED | NOT_MEASURED | Giữ prompt hiện tại |
| HTTP lượt 1 P6-C | So với pilot Phase 7 | 24/24 phục vụ, 24 gắn DC | p95 4,786.05 ms | 17.75 phục vụ/phút | 12,419 ms/request · 1,227.72 MiB | Xem stage riêng |
| HTTP lượt 2 P7-S | So với pilot Phase 7 | 24/24 phục vụ, 24 gắn DC | p95 3,713.84 ms | 17.89 phục vụ/phút | 12,315 ms/request · 1,210.88 MiB | Xem stage riêng |
| HTTP lượt 3 P7-S | So với pilot Phase 7 | 24/24 phục vụ, 24 gắn DC | p95 3,677.28 ms | 18.50 phục vụ/phút | 11,926 ms/request · 1,209.65 MiB | Xem stage riêng |
| HTTP lượt 4 P6-C | So với pilot Phase 7 | 24/24 phục vụ, 24 gắn DC | p95 2,979.58 ms | 23.04 phục vụ/phút | 9,431 ms/request · 1,209.08 MiB | Xem stage riêng |
| Linux 1 slot, c4 mixed | Cân tải | 54/54 qua Gate | E2E p95 12,432 ms, queue p95 8,408 ms | 14.79 grounded/phút | 12.06 s/request · 865.42 MiB RSS model | Giữ mặc định |
| Linux 2 slot, c4 mixed | Cân tải | 54/54 qua Gate | E2E p95 12,638 ms, queue p95 7,910 ms | 14.85 grounded/phút | 12.03 s/request · 1,471.98 MiB RSS model | Profile thử nghiệm |
| Thread lượt 1, 4 threads | Giảm tranh CPU | 12/12 qua Gate | E2E p95 16,064 ms | 15.02 grounded/phút | 15.88 s/request · 979.95 MiB | Cửa sổ ngắn thử nghiệm |
| Thread lượt 2, 3 threads | Giảm tranh CPU | 12/12 qua Gate | E2E p95 19,984 ms | 12.14 grounded/phút | 14.85 s/request · 979.59 MiB | Cửa sổ ngắn thử nghiệm |
| Thread lượt 3, 3 threads | Giảm tranh CPU | 12/12 qua Gate | E2E p95 19,873 ms | 12.22 grounded/phút | 14.75 s/request · 979.03 MiB | Cửa sổ ngắn thử nghiệm |
| Thread lượt 4, 4 threads | Giảm tranh CPU | 12/12 qua Gate | E2E p95 18,214 ms | 13.90 grounded/phút | 17.16 s/request · 979.75 MiB | Cửa sổ ngắn thử nghiệm |

Cả hai slot hoàn thành cửa sổ tối thiểu 180 giây và 72 lượt. Receipt ghi capacity, cold/warm, c8, timeout và yêu cầu sau timeout, số lần khởi động process, RAM và điều kiện thu hồi.

Hai slot hạ queue p95 gần 0,5 giây ở tải mixed. Throughput qua nguồn xấp xỉ 14,8 lượt/phút ở cả hai cấu hình. Hai slot dùng thêm khoảng 607 MiB RSS model và E2E p95 cao hơn khoảng 0,2 giây. Giữ một slot cho preset phát triển. Các cửa sổ burst, sustained và backpressure dùng receipt riêng khi phải tiếp tục từ một cold start. Phép ngắt kết nối HTTP và ca cố ý vượt context chưa được đo.

| Arm và lượt | Output tokens p50/p95 | Inference p50/p95 ms | Queue p50/p95 ms | DC p95 ms |
|---|---:|---:|---:|---:|
| P6-C · 1 | 88/93 | 3,005/4,479 | 0/0 | 456.29 |
| P7-S · 2 | 88/93 | 3,127/3,416 | 0/0 | 451.94 |
| P7-S · 3 | 88/93 | 2,992/3,441 | 0/0 | 429.26 |
| P6-C · 4 | 88/93 | 2,442/2,660 | 0/0 | 429.12 |

Xem mẫu parser, binding, Source Gate, queue và Scene3D trong JSON runtime.

Trong hai cặp ABBA, p95 của P7-S so với P6-C lần lượt đổi -22.4% và +23.4%. Cả bốn lượt phục vụ 24/24 ca SLM và gắn 24 DC. p95 native inference dao động nhiều nhất giữa hai lượt P6-C, trong khi lượng token và policy giữ nguyên. Phép đo chưa tái hiện ổn định mức tăng 69,8% trong pilot Phase 7. Chưa đủ bằng chứng quy nguyên nhân của pilot cũ cho parser.

Phép đo HTTP Linux gồm cả Dynamic Construction và ghi CPU của cây tiến trình. Phép đo tải isolated extraction dùng CPU của cgroup và đếm throughput qua Source Gate. Các cột RAM ghi rõ cgroup peak hay RSS model. [Protocol, chi tiết từng lượt và dấu vết](MODEL1_PHASE8_RUNTIME_QUALIFICATION.json)

## Quyết định tích hợp

Candidate 166 khớp tại commit đóng băng lịch sử. Khóa cache tích hợp hiện lệch `model1_semantic_fingerprint` và `hybrid_route_surface`. Grammar, wire, context và experiment namespace có key riêng trong probe. Chuyển slots đơn thuần và bản sửa diagnostics chưa có facet riêng trong key. L6 và nghiệm thu Full T3/H-1 độc lập chưa được đo. Mốc rollback là P6-C `cfd1b19bd41dce3f21cef7b534b0f5889118a2c4`. [Receipt cache và guard](MODEL1_PHASE8_EXPERIMENT_RESULTS.json) · [28 điều kiện hoàn thành](run.json)
