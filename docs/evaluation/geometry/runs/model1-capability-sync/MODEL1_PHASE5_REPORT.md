# Session 1 Phase 5 — Đồng bộ năng lực hình học và độ tin cậy Model 1

Nhánh `feat/model1-development-optimization` đưa mã SS1 `22373cca07a12adc8bbf810683e556de0d5ff37c` tới Owner Review. P5-C là cấu hình được đề xuất cho **phát triển SS1**, ghép mã mới với mô hình và thiết lập inference P4-C. Preset `p4_c_selected` tiếp tục cung cấp AxoV10-R, `compact_tuple_v10`, profile `p4`, context khởi đầu 1536 và `same_model_bounded`. Bản chạy thuộc phạm vi phát triển, còn các cổng tích hợp Candidate và H-1 có trạng thái riêng. [So sánh](MODEL1_PHASE5_COMPARISON.json) · [Run manifest](run.json)

## Năng lực và độ tin cậy

- **PH4_27** từng từ chối với `SOURCE_OBJECT_MISMATCH`. Cú pháp chiều cao có nhãn được giữ nguyên khi đường chéo của chính đáy chóp đều xác định chân đường cao. Cụm đo thứ hai được gắn vào cùng mặt cầu khi chỉ lại nó hoặc lặp đúng ký hiệu đã khai. Cả Source Gate và Exact Kernel kiểm tra payload. Kết quả là `2a√2` và `32πa²`. Phase4-60 tăng từ **59/60 lên 60/60**.
- **Prospective-75_text** có 24/54 ca với đáp số theo chỉ số cũ ở cả hai phiên bản. Bốn cờ `EMPTY_ANSWERS` đều là mục tiêu dựng hình có witness đúng. Ba giao tuyến lần lượt đi qua đỉnh chung và giao hai đường chéo đáy, qua `M′N`, và qua đỉnh chung và giao hai đường chéo đáy. Thiết diện lập phương là tam giác `M′NQ` có chứng chỉ khép kín và bình phương diện tích `192a⁴`. Kết luận cho bốn cờ lịch sử là **0/4 sai thực sự**. Cả hai phiên bản có 24 ca trả đáp số và 4 ca dựng được xác minh. Nhãn gốc không chứa oracle số cho mọi ca, nên chưa xác lập tổng số ca sai số học trên toàn bộ tập từ phép đo này.
- **62 probe chung** giữ 45/50 probe dương được phục vụ và 46 lượt Kernel phục vụ tổng cộng. Lượt còn lại là `CONT_SA_DAY_PARENS_SOURCE_GATE`, một thể tích đúng từng bị gán nhãn từ chối. Trong 11 probe bổ sung, 7/9 probe dương được phục vụ và cả hai probe âm bị từ chối.
- **Không phát hiện hồi quy theo case ID** trên các bộ routed đã chạy. IP3-41 cô lập đạt **41/41 exact**, strict F1 **0,9756**, entailed F1 **1,0000**. Fresh-72 giữ **70/72 raw** và **71/72 adjudicated**. `FH_62` vẫn được ghi riêng là lỗi annotation và `FH_56` đang chờ C5. Phase3-88 đạt **88/88**, M1GI-64 đạt **64/64** routed. [Kết quả và case ID](MODEL1_PHASE5_EXPERIMENT_RESULTS.json) · [Ma trận sáu tầng](GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json)

## Đồng bộ và học

Snapshot SS2 `8a31f8b37de1233fee235f04e5524ac64139b9d0` có tiến bộ về xác minh lại, loại nhánh bất khả thi có chứng chỉ, và chọn phương thức tìm kiếm. Diff từ hai snapshot Phase 4 chỉ chạm bốn module construction. Các hợp đồng Typed Facts, Source Gate và Exact Kernel dùng ở ranh giới không đổi. Trên 73 đầu vào raw text, hai Kernel cùng phục vụ và thống nhất 53 ca. 36/53 ca gắn được Dynamic Construction tương đương. `PH4_27` qua cả sáu cấu hình tìm kiếm. C1–C5 còn các phần chờ phối hợp. [Delta SS2](SS2_CAPABILITY_DELTA.json) · [Bàn giao hợp đồng](SS1_SS2_CAPABILITY_SYNC_HANDOFF.md)

Ba đề từ tập dev có nguồn SS2 được đưa vào kiểm tra lại. Hai đề có Typed Facts, nguồn và đáp số đã xác minh. Ca diện tích dùng điểm mô tả còn bị Source Gate từ chối. Các đề được lưu cho dev, với bộ kiểm trùng theo văn bản và skeleton đối chiếu V9–V11 và các benchmark SS1 đã nạp. Chưa xác lập tách họ bài đầy đủ. Không có mẫu nào được thêm vào tập train. Dữ liệu hiện tại ủng hộ sửa extraction và phối hợp hợp đồng hơn là huấn luyện lại AxoV10-R. [Tư liệu và nguồn đo](learning-assets.json)

Holdout nội bộ khóa trước phép đo đạt **7/8 đúng trạng thái, 4/8 đúng toàn bộ tiêu chí**. Một thiết diện qua trục nón bị từ chối với `SOURCE_OBJECT_MISMATCH`. Hai ca chờ contract trả từ chối thiếu trường phân loại kỳ vọng. Ca mặt phẳng chưa định nghĩa bị chặn ở grounding. Ba trong tám ca có họ cấu trúc gần benchmark đã biết theo ngưỡng đã ghim. Không dùng holdout này để chỉnh mã. **INDEPENDENT_H1_VALIDATION = NOT_MEASURED**. [Bộ đề](inputs/internal-holdout.json) · [Khóa](inputs/internal-holdout.lock.json)

## Inference và tài nguyên

Trên Windows, cùng văn bản `PH4_27` lặp năm lần sau khi warm runtime cho kết quả từ chối 5/5 ở P4-C với p50 **3.966,20 ms**, và phục vụ 5/5 ở P5-C với p50 **56,28 ms**. Đây là cải thiện do đi qua parser tất định. Với tải hỗn hợp bốn prompt, số ca được phục vụ tăng từ 3/4 lên 4/4 trong một lượt.

Hai batch c4 cho mỗi subject, bốn prompt thật mỗi batch, cho **15,46 → 15,72** lượt trích xuất thành công/phút. Thời gian chờ p95 theo nearest rank là **11.852 → 11.451 ms**. Cả hai nằm ngoài các mục tiêu stretch 30 lượt/phút và 5.000 ms trên mẫu thử này. Mẫu đơn luồng cho p50 inference **3.754,49 → 3.849,57 ms**. Tốc độ sinh token và chi phí CPU dao động theo host. Các kết quả này chưa thiết lập mức tăng tốc hoặc non-inferiority của SLM riêng.

Nhánh hồi phục được so với chế độ tắt trên cùng bốn prompt thật. Không có lần kích hoạt trong mẫu cuối. Giữ `same_model_bounded` và giữ AxoV9 ở chế độ thử nghiệm. Mẫu dài nhất của workload Windows dùng 929 prompt tokens, chạy ở context 1536 và không restart sau warmup. Các kịch bản qua nhiều nấc context, tải kéo dài và TTFT ở mức token chưa được đo. [Biên nhận runtime](runtime-receipt.json)

Trên Linux Docker **4 vCPU, 4 GiB, network none**, cùng ảnh và workload cho **24/24 phục vụ, 24/24 có SLM và DC** ở mỗi arm trong cả hai lượt. Model1+DC p95 lần đầu là **5.163,80 → 3.075,06 ms**. Lượt đảo thứ tự đo **3.294,65 → 3.381,81 ms**. P5-C đạt mục tiêu 5.000 ms ở hai lượt, song thay đổi p95 đảo chiều giữa hai lượt. CPU/request giảm ở cả hai lượt (**12.422,50 → 9.442,92 ms** và **10.640,00 → 9.594,58 ms**), mức sử dụng RAM đỉnh cũng giảm. Bộ đếm `oom_kill` trực tiếp ở lượt lặp là 0 trong cả hai arm. Lượt đầu trùng một test readiness ngắn trên host. Kết quả p95 không đủ để quy chênh lệch cho mã SS1. [Biên nhận runtime](runtime-receipt.json)

Bốn đầu vào IP3 thuộc bốn họ diễn đạt được chạy nối tiếp và cùng lúc trên Windows. Cả bốn giữ cùng fingerprint Typed Facts theo từng đầu vào, đều qua Source Gate, và không có fingerprint trùng với một yêu cầu khác trong mẫu này. [Biên nhận runtime](runtime-receipt.json)

## Cổng nghiệm thu

Các bộ kiểm chức năng mục tiêu đạt **282 passed, 1 xfailed**, gồm guard mặt phẳng sai G4 và các biến thể gắn thực thể mặt cầu. Lượt guard tích hợp ghi **220 passed, 14 failed**. Các lỗi liên quan snapshot Candidate, khóa danh tính cache và approval templates. Candidate 166 lịch sử vượt kiểm tra tại commit đã đóng băng. Các khóa cache thực nghiệm tách P4-C với P5-C cũng như model, wire format, cờ semantic, profile và recovery. Khóa tích hợp vẫn phản ánh subject trước Phase 5.

Full T3 và H-1 cần lượt riêng trên subject phối hợp. Chủ sở hữu có thể rollback mã SS1 về `e3ff15d1` qua một commit revert tiến tới, với cùng preset và artifact AxoV10-R đã ghim. [Bằng chứng kiểm chứng](MODEL1_PHASE5_EXPERIMENT_RESULTS.json) · [Điều kiện tích hợp](SS1_SS2_CAPABILITY_SYNC_HANDOFF.md)
