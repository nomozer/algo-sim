# Model 1 · Hình học hướng dựng hình · Phase 6

**Owner Review** · Mã SS1 `205c607323bb030a0e85c2e286c8dfd9ebcdf9a8` · SS2 `5c6143114f8e8896dfccb41787f8147128d61fda` · 2026-12-04.

P6-S mở rộng cách Model 1 hiểu mục tiêu dựng và toán hạng được mô tả bằng lời. Holdout nội bộ đạt **16/22 strict**, so với **10/22** của P5-C. Số ca có witness xác minh đúng đối tượng được yêu cầu tăng từ **4/10 lên 8/10**, trong đó các yêu cầu chỉ dựng tăng từ **3/7 lên 5/7**. Trên cùng snapshot SS2 và cùng 91 đề, số Kernel cùng phục vụ tăng **57 → 62** và số Dynamic Construction gắn plan tương đương giữ **57**. Các chỉ số này có phạm vi riêng và bằng chứng cấp từng ca. [So sánh](MODEL1_PHASE6_COMPARISON.json) · [Kết quả thực nghiệm](MODEL1_PHASE6_EXPERIMENT_RESULTS.json)

## Thay đổi sản phẩm

- Parser giữ toán hạng trung điểm không tên trong mục tiêu diện tích, qua các cách viết “tạo bởi … và hai điểm …” và “có ba đỉnh là …”. `dev-ratio-midpoint-area` và biến thể đổi ký hiệu cùng qua Source Gate, giữ đúng đoạn nguồn, dựng điểm phụ và trả đúng `√2/4` và `2a²√13`. Holdout bổ sung chuỗi midpoint → hình chiếu vuông góc → tam giác. SS1 biểu diễn đích và quan hệ có nguồn. Kernel thực thi tọa độ chính xác, SS2 sở hữu việc chọn thứ tự các phép dựng.
- Hình nón và hình trụ có tên nhận một mệnh đề khai báo thiết diện qua trục làm mục tiêu dựng. Kernel sinh đa giác ba hoặc bốn đỉnh với mặt phẳng và khối đúng nguồn. Holdout kiểm hai đường kính hoặc đỉnh nón, quan hệ đồng phẳng và sự khớp giữa các điểm Scene3D và đa giác đích. `answers={}` là đúng với hai ca này.
- Mục tiêu thiết diện dùng mặt phẳng được nhắc tên nhưng chưa định nghĩa có thể trả yêu cầu làm rõ `AMBIGUOUS_FACT / missing_operand`. Mặt phẳng khai ở câu sau vẫn được giải quyết theo cơ chế hiện có. Các refusal C1/C2 đã nhận diện được bổ sung phân loại `capability_gap` và ID hợp đồng hiện có. [Ma trận năng lực](GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json) · [Ca đối chiếu](inputs/compatibility.json)

## Đánh giá khả dựng và khả đo

Phân lớp mục tiêu theo đo đại lượng, chỉ dựng, quan hệ, dựng phụ, giao và thiết diện, mô phỏng tham số, hỗn hợp và chứng minh/ngoài phạm vi. L1 nhận diện hình học, L2 trích xuất, L3 đối chiếu nguồn, L4 thực thi exact, L5 gắn plan có kiểm chứng, L6 xác nhận đủ bước cho mọi mục tiêu và khớp scene. Kiểm object references được báo riêng là `STRUCTURAL_VALIDITY_ONLY`. Chứng chỉ hoặc kiểm tọa độ của đối tượng mục tiêu và continuity của Kernel cung cấp bằng chứng bổ sung. **L6 toàn bộ chuỗi là `NOT_MEASURED`**.

Holdout dùng 22 đề nội bộ có nhãn và lập luận hình học, gồm 14 ca dương và 8 ca âm. Có 10 ca với witness yêu cầu và 7 ca với oracle đo, trong đó có ca thuộc cả hai nhóm. Bộ 22 dùng để chẩn đoán có một số họ hình học đã gặp, do đó vẫn dưới mốc ưu tiên khoảng 60 và chưa đáp ứng thiết kế H‑1. Cả hai subject và gold được khóa. Sau lượt kiểm đầu, hai quy tắc scorer được sửa đối xứng cho cơ sở ba điểm của mặt phẳng cắt hình trụ và trường scale ở Route D. Giữ lượt P6 trước đính chính **14/22** trong kết quả, cùng lock cũ. Mã sản phẩm và nhãn gold giữ cùng commit. [Đề và gold](inputs/internal-holdout.json) · [Khóa đối chiếu](inputs/internal-holdout.lock.json)

CS09 có chứng chỉ cấu hình khối lập phương chỉ xác định đến phép đồng dạng và Scene3D ghi `UNIT_SIMILARITY_REPRESENTATIVE`. CS14 yêu cầu thể tích của một khối chưa có cạnh và được từ chối do thiếu dữ kiện. CS16 có hình học mâu thuẫn nhưng trả từ chối giới hạn hiểu câu hỏi. CS15 làm rõ tham chiếu hai trụ trong khi gold ban đầu kỳ vọng mã giới hạn hợp đồng. Cả hai vẫn tính theo tiêu chí strict đã ghim. [Chứng cứ theo ca](MODEL1_PHASE6_EXPERIMENT_RESULTS.json)

### Đối chiếu với ứng viên P6-C

Ứng viên kết hợp dùng mã P6-S và preset P5-C ở mức Owner Review. Cột cuối ghi phạm vi của từng phép đối chiếu.

| Chỉ số | P5-C | P6-C (P6-S) | Chênh lệch | Phạm vi kết luận |
|---|---:|---:|---:|---|
| Mục tiêu dựng qua witness | 4/10 | 8/10 | +4 | Raw text đến đối tượng đích |
| Đối tượng phụ mô tả | 0/2 | 2/2 | +2 | CS05 và CS06 |
| Độ chính xác tổ hợp toàn miền | — | — | — | NOT_MEASURED |
| Độ phủ thực thể | — | — | — | NOT_MEASURED |
| Độ phủ đại lượng | — | — | — | NOT_MEASURED |
| Độ phủ quan hệ qua entailed F1 | 1,000 | 1,000 | 0 | IP3-41 |
| Payload qua Source Gate | 8/22 | 12/22 | +4 | Holdout nội bộ |
| Mục tiêu chỉ dựng có witness | 3/7 | 5/7 | +2 | Holdout nội bộ |
| Mô phỏng tham số có chứng chỉ | 1/1 | 1/1 | 0 | CS09 |
| Kernel khớp oracle exact | 41/41 | 41/41 | 0 | IP3-41 |
| DC gắn plan | 57/91 | 57/91 | 0 | Cùng SS2. Joint Kernel lần lượt 57 và 62 |
| DC gắn plan với đối sánh tương đương | 57/91 | 57/91 | 0 | Kiểm L0–L4 và comparator của hook |
| Chuỗi dựng hoàn chỉnh | — | — | — | NOT_MEASURED ở L6 |
| Scene3D khớp witness yêu cầu | 4/10 | 8/10 | +4 | Đối tượng mục tiêu trong holdout |
| Đáp số khớp oracle | 5/7 | 7/7 | +2 | Chỉ ca đủ điều kiện đo trong holdout |
| Wrong-served | 0/22 | 0/22 | 0 | Nhãn trạng thái hoặc oracle exact |
| Holdout strict | 10/22 | 16/22 | +6 | 22 ca nội bộ |
| Tài sản học dev mục tiêu được xác minh | 0/1 | 1/1 | +1 | Tư liệu hồi quy, 0 mẫu mới đủ điều kiện huấn luyện |
| Inference p50/p95 | 3.927/4.045 ms | 4.255/4.456 ms | +328/+411 ms | Windows warm, bốn đề một arm |
| Queue p95 | 12.080 ms | 12.226 ms | +146 ms | Hai burst c4 |
| Throughput thành công | 14,86–14,93/phút | 14,26–15,13/phút | −0,60 ở cận dưới, +0,20 ở cận trên | Hai burst c4 |
| CPU time/request | 30.812,5 ms | 31.887,5 ms | +1.075 ms | Windows warm, cộng CPU của các luồng |
| RSS tổng cao nhất | 928,48 MiB | 924,47 MiB | −4,01 MiB | Quan sát trong burst c4 |

## Đồng bộ SS2 và các điểm chặn

SS2 tiến sáu commit kể từ mốc P5. Báo cáo GCE ghi kiểm chứng planner và operator cho khối cong, khối dẫn xuất, khối ghép và chứng chỉ replay L0–L4. Chúng tôi dùng Git archive của commit đã ghim. Hợp đồng operator V2 `be5d09cbf387319c` và các phiên bản TypedFactNext, Source Gate, Registry, Exact Kernel, Adapter công khai vẫn giữ. Các nhánh validator C1–C5 nội bộ, hồ sơ SLM và khóa blind Cycle 4 có phạm vi riêng. [Delta SS2](SS2_CAPABILITY_DELTA.json)

Trên 73 ca chung, kết quả lịch sử với SS2 cũ là **53 Kernel, 36 DC**. Giữ nguyên P5-C và thay sang SS2 mới thu được **53 Kernel, 53 DC**, khép lại 17 ca thiếu plan lịch sử. Bảng cấp từng ca ghi nguyên nhóm đích bridge cũ và đích mới. Với cùng SS2 mới, đổi sang P6-S cho **54 Kernel, 53 DC** trên 73 ca chung và **8 Kernel, 4 DC** trên 18 probe bổ sung, so với **4 Kernel, 4 DC** của P5-C. Toàn bộ 62 ca cùng phục vụ ở P6 có Scene3D Kernel trùng hash đối tượng, qua kiểm cấu trúc và continuity. 57 ca gắn plan có đối sánh tương đương của hook. Bộ đối chiếu có 90 văn bản khác nhau vì `P6_DESC_1` lặp lại ca dev dưới nhãn hồi quy. [Ma trận từng ca](GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json)

| Contract | Evidence tại snapshot đã ghim | Trạng thái |
|---|---|---|
| C1 | Khối cong có tên hoạt động. Định danh vô danh và đa thực thể cần wire contract. SYNC_H05 có metadata capability | WAITING_CONTRACT |
| C2 | Khối cụt dẫn xuất theo lát cắt đã có plan. Khối cụt độc lập có validator nghiên cứu. SYNC_H06 có metadata capability | PARTIAL |
| C3 | Khai mặt cắt qua trục chạy Kernel. Hai mục tiêu chỉ dựng tương ứng dừng ở bridge `MISSING_GOAL` | PARTIAL |
| C4 | Đa diện ghép và mặt cầu ngoại tiếp trong tập chung có plan. Tiếp xúc tổng quát cần shared predicates | PARTIAL |
| C5 | Điểm mô tả đã qua Gate và Kernel. Ba ca đo diện tích còn `ANSWER_UNKNOWN / PLANNER_GOAL_NOT_MATCHED` ở comparator SS2. `V(W.EFG)`, điều kiện FH_56 và mục tiêu inline cần phối hợp | PARTIAL |

Gói bàn giao quy định ngữ nghĩa, nguồn, operator, witness, Scene3D, fixture dương/âm, chủ file và điều kiện đổi schema/cache theo từng contract. Target tiếp theo chờ chủ hợp đồng xác nhận commit. [Bàn giao triển khai](SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md)

## Hồi quy và học từ ca đã xác minh

- Kết quả từng ca giữ ổn định ở 13 bộ hồi quy đã ghim. Phase4‑60 đạt 60/60 và `PH4_27` vẫn qua oracle, Phase3‑88 đạt 88/88, M1GI‑64 đạt 64/64, Fresh‑72 đạt 70/72 raw và 71/72 sau adjudication cũ. IP3 có 41/41 qua Gate và oracle exact, entailed F1 1,000 và strict F1 0,9756.
- Tám ca nội bộ Phase 5 vẫn có **7/8 đúng trạng thái**. Strict tăng **4/8 → 7/8** nhờ H05/H06 có metadata capability và H08 dẫn đúng hướng làm rõ. H04 giữ `SOURCE_OBJECT_MISMATCH` ở binding thiết diện qua trục trong câu hỏi gộp. Các thay đổi metadata không được đếm thành số ca dựng thêm.
- Prospective‑75_text vẫn có **24/54** ca sinh đáp số và **4/54** ca chỉ dựng có witness. Bốn ca là các adjudication có từ Phase 5. 26 ca còn lại có mã gắn từng mục tiêu và nguyên nhân quan sát được, gồm binding ở Gate, tham chiếu chưa rõ và ngữ cảnh câu hỏi chưa hỗ trợ. Tính đúng của 24 đáp số chưa có oracle độc lập trong lượt này. SS2 đã có witness cho P75_70 structured, trong khi raw qua SS1 còn vướng Source Gate.
- Tái xác minh một tài sản dev nhập từ SS2 bằng corrective lifecycle, kèm 8 span, Typed Facts, đáp số exact và continuity. Ca đó đã dùng để sửa parser nên chỉ làm hồi quy. Sáu split V9/V10/V11 được rà normal hóa văn bản và skeleton token, không thấy trùng theo hai phép so đã mô tả. Các phép so có phạm vi hẹp hơn kiểm độc lập trên toàn họ cấu trúc. Không có mẫu mới đủ điều kiện huấn luyện, không tạo checkpoint hoặc dataset version mới. Giữ AxoV10-R, các trọng số cũ, con trỏ active và checkpoint đã xác minh hash. [Tài sản học](learning-assets.json) · [Số liệu và audit](MODEL1_PHASE6_EXPERIMENT_RESULTS.json)

## Hiệu năng và hiệu quả tài nguyên

Preset `p4_c_selected`, compact tuple v10, context mặc định 1536 và recovery `same_model_bounded` tiếp tục dùng AxoV10-R. Cả hai arm hiệu năng dùng cùng trọng số SHA-256 `3b32eaeefdc80c32b85fd8b93fb8fa28c1a04a14b6cd7c7a8559fbcb0303e844`. Phép đo tách thời gian inference trực tiếp trên Windows khỏi Model 1 + Dynamic Construction qua HTTP trên Linux.

Windows warm inference, bốn đề mỗi arm, có p50/p95 lần lượt **3.927/4.045 ms** ở P5-C và **4.255/4.456 ms** ở P6-S. Hai burst c4 của P6-S đạt **14,26–15,13 lượt/phút**, queue p95 **12.226 ms** và RSS tổng quan sát cao nhất **924,47 MiB**. Mẫu này chưa đạt đích c4 hoặc queue, và chưa xuất hiện failure kích hoạt recovery. Đo có hai arm nối tiếp theo cùng thứ tự nên không xác lập tác động nhân quả của thay đổi parser đối với raw inference. Chính sách runtime giữ nguyên. [Số đo runtime](runtime-receipt.json)

Lượt hỗn hợp xử lý 2 request parser và 2 request SLM. Bốn ca IP3 đạt Source Gate và entailed F1 1,000 ở mỗi context 1536, 2048 và 3072. Cả 12 lượt kết thúc bình thường. Tại 1536, bốn request chạy đồng thời khớp cấu trúc với kết quả tuần tự của chính ca tương ứng. Mẫu này chưa bao phủ tải kéo dài hoặc tải nhiều khối. [Đối chiếu context và cách ly](runtime-receipt.json)

Linux 4 vCPU, 4 GiB, network none phục vụ **24/24** request SLM và gắn DC **24/24** ở mỗi arm. p50/p95 end-to-end của P5-C là **3.995/4.398 ms**, P6-S là **3.775/5.282 ms**. P6-S vượt đích p95 5.000 ms trong lượt này. Bộ đếm `oom_kill` của cgroup ghi 0 cho cả hai arm. Peak memory lần lượt **1.264,37 MiB** và **1.187,14 MiB**. Một lượt theo thứ tự P5 rồi P6 cung cấp số đo tài nguyên và coverage. Cần lặp đảo thứ tự để kết luận thay đổi latency. [Đối chiếu 4 vCPU, 4 GiB](runtime-receipt.json)

## Điều kiện Owner Review

307 test chức năng đạt. Bộ guard tích hợp trả **220 đạt, 14 thất bại**, đúng danh sách P5-C. Phân loại từ thông báo giữ bốn lỗi drift so với subject đóng băng, một lỗi cache lock, chín lỗi ràng buộc identity của approval. Candidate 166 lịch sử vẫn khớp Git commit ghi trong manifest. Khóa cache tích hợp hiện lệch ở `model1_semantic_fingerprint` và `hybrid_route_surface`, trong khi khóa route của preset development đã tách theo fingerprint. Full backend, Full T3, H‑1 và L6 còn `NOT_MEASURED`.

P6-S được bàn giao trên nhánh SS1 để Owner Review. Rollback dùng mốc P5-C `73707f435dad6bc04044c787e9389f2b51d9993d` hoặc tham chiếu P4-C `e3ff15d1a3e0a75e9a428b9e689d45eabcda70ee`. Shared contracts và khóa cache cần subject đã phối hợp trước khi đánh giá tích hợp. [Trạng thái và hash](run.json)

## Tái lập

Chạy `evaluate_model1_capability_sync.py` cho hồi quy, IP3 và Prospective trên cả hai app snapshot. Holdout dùng `tools/evaluate_construction_holdout.py` và lock kèm run. Đối chiếu SS2 dùng `verify_ss1_ss2_cross_compatibility.py --optimized-only --ss2-commit 5c6143114f8e8896dfccb41787f8147128d61fda`, với danh sách 73 đề P5 nối 18 đề bổ sung theo thứ tự. Baseline lấy `backend/app` và `backend/config` từ Git archive `73707f435`. Tất cả lượt sinh dùng model local đã kiểm hash, thư mục runtime riêng và file output mới. [Đầu vào P5](../model1-capability-sync/inputs/compatibility.json) · [Đầu vào bổ sung](inputs/compatibility.json)
