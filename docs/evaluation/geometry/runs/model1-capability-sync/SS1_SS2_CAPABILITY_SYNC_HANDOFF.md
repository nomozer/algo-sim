# Bàn giao đồng bộ năng lực SS1 và SS2

SS1 `22373cca07a12adc8bbf810683e556de0d5ff37c` được đối chiếu với SS2 `8a31f8b37de1233fee235f04e5524ac64139b9d0`. Phép đo dùng AxoV10-R với preset hiệu dụng P4-C và Adaptive V5 trên snapshot SS2, với search mặc định `optimized` và năm biến thể kiểm tra. Bản Git archive SS2 có SHA-256 `ed6f46f8888115ff84c2a0bda14386b94107015b5a8d23cff9c393d01f08d53a`.

| Năng lực SS2 | Snapshot | SS1 trước | SS1 sau | Grounding | Kernel | DC | Verdict |
|---|---|---|---|---|---|---|---|
| Hai phép đo trên mặt cầu ngoại tiếp một khối | `8a31f8b37` | `PH4_27` bị từ chối | Gắn cả hai phép đo vào một thực thể, giữ nguyên văn chiều cao | VERIFIED | `2a√2`, `32πa²` | ATTACHED / EQUIVALENT ở cả sáu engine | Mở rộng SS1 trên contract hiện có |
| Giao tuyến của hai mặt | `8a31f8b37` | Ba ca đã dựng đúng | Kiểm tra đường thẳng, hai mặt yêu cầu và quan hệ liên thuộc bằng số hữu tỉ | VERIFIED | 3/3 có chứng cứ | ATTACHED / EQUIVALENT | Đính chính cách chấm |
| Dựng thiết diện | `8a31f8b37` | Ca lập phương đã dựng đúng | So mặt phẳng yêu cầu, chứng chỉ khép kín và đa giác Scene3D | VERIFIED | 1/1 có chứng cứ | ATTACHED / EQUIVALENT | Đính chính cách chấm |
| Thể tích chóp đều với hai loại cạnh | `8a31f8b37` | `V(W.EFG)` bị từ chối | Cách viết đầy đủ trả `18a³√2`. Dạng ký hiệu còn bị từ chối | Source Gate hiện chỉ chấp nhận cụm thể tích đầy đủ hoặc `V` trần có ngữ cảnh đủ | SS2 xác minh được khi goal đã được cấu trúc | Chưa gắn từ đầu vào ký hiệu | Cần phối hợp C5 |
| Đo thể tích lăng trụ xiên và khoảng cách tới đường cạnh đáy thang | `8a31f8b37` | Các dạng hình tương ứng đã có | Hai ví dụ dev đã xác minh cùng dữ kiện, nguồn và đáp số | VERIFIED | `√3/8`, `3√2/2` | ATTACHED / EQUIVALENT | Tư liệu dev |
| Diện tích qua trung điểm mô tả sau phép chia đoạn | `8a31f8b37` | SS2 đã có ví dụ dev kiểm chứng | `dev-ratio-midpoint-area` còn `NOT_ASKED_IN_SOURCE` trên tuyến Typed Facts | Chưa qua cổng đích | Đáp số tham chiếu `√2/4` | Chưa gắn từ raw text | Phối hợp SS1 và chủ contract đích |

Matrix có 73 đầu vào văn bản. 53 mục được phục vụ trên cả hai Kernel và có đáp số giống nhau, bao gồm các mục tiêu dựng hình dùng witness riêng. 36/53 mục có DC gắn và kết quả tương đương. 53/53 scene đạt kiểm tra cấu trúc đối tượng và tham chiếu. Tính đầy đủ mọi bước dựng cần phép kiểm riêng. Hai mẫu phủ định mới về định danh mặt cầu và điều kiện đều bị từ chối.

## Các hợp đồng đang chờ

Các trường dưới đây là nội dung đề xuất cho bàn giao. Chủ shared contract và SS2 cần thống nhất schema, điều kiện toán học và tập tương thích trước khi SS1 mở extraction.

| Contract | Dữ kiện và ngữ nghĩa cần thêm | Probe dương | Probe âm |
|---|---|---|---|
| C1 `UNNAMED_CURVED_SOLIDS` | Định danh nội bộ riêng với ký hiệu văn bản, đoạn nguồn định danh qua loại hình, tham chiếu đồng nhất xuyên mệnh đề và lỗi khi có nhiều ứng viên cùng loại. | “Cho một hình trụ có bán kính 4a và chiều cao 6a. Tính thể tích hình trụ đó.” | Cùng lúc hai hình trụ vô danh và yêu cầu thể tích “hình trụ đó” thiếu ràng buộc chọn. |
| C2 `STANDALONE_FRUSTUMS` | Loại frustum độc lập, hai đáy có thứ tự và nguồn, chiều cao, đường sinh; liên kết khối cha chỉ khi đề khai phép cắt. Phân biệt quan hệ đồng dạng và tỷ lệ thể tích. | Nón cụt độc lập có hai bán kính 2a và 5a, chiều cao 4a. | Thiếu một bán kính hoặc độc lập nhưng extraction thêm đỉnh hay nón cha. |
| C3 `CURVED_QUANTITIES` | Ô đại lượng gắn đúng solid và vai trò `GIVEN`, `DERIVED`, `TARGET`, `UNKNOWN`. Tách góc đỉnh, nửa góc đỉnh, góc đường sinh–đáy và diện tích quạt. | Nón có góc đỉnh 60°, bán kính đáy 3a và yêu cầu diện tích xung quanh. | Cùng góc 60° nhưng thuộc đường sinh với mặt đáy; extraction gán thành góc đỉnh. |
| C4 `TANGENCY_AND_COMPOSITE_RELATIONS` | Hai đầu mút thực thể có nguồn, tiếp xúc trong/ngoài hoặc với mặt phẳng, các điều kiện bán kính/khoảng cách chính xác, và quy tắc thể tích hợp hoặc hiệu có miền xác định. | Hai cầu có tâm và bán kính đã cho, khai tiếp xúc ngoài; hoặc trụ nội tiếp nón có hai thực thể rõ ràng. | Dữ kiện trái với tiếp xúc, trùng định danh hoặc đề chỉ cho tiếp xúc mà yêu cầu thể tích phần giao không xác định. |
| C5 `SOURCE_GATE_PHRASINGS` | Vai trò mệnh đề `khi biết` và `với điều kiện`, ràng buộc phạm vi giả thiết, phân biệt đẳng thức/bất đẳng thức, phản thực, nhiều trường hợp; đối sánh toán hạng trong mục tiêu `V(<solid>)` và diện tích điểm mô tả. | `FH_56` xem lại binding, thể tích `V(W.EFG)`, hoặc “Tính thể tích của T.ABCD khi biết chiều cao bằng 4a” chỉ khi điều kiện là dữ kiện của chính bài toán. | “Nếu góc đó bằng 60° thì …”, thay một đẳng thức bằng bất đẳng thức, hoặc yêu cầu `V(X.MNP)` khi chỉ khai `W.EFG`. |

Mỗi contract cần test hai chiều trên raw text, đối sánh đoạn nguồn, bridge, chứng chỉ Kernel và trường hợp thiếu thông tin. Đổi schema hay phạm vi Source Gate cần phiên bản và migration cache phối hợp. Giữ các ca trên trong dev hoặc hồi quy. Các tập SS2 structural holdout và Rel98 confirmatory giữ chức năng đánh giá.

## Điều kiện tích hợp

SS2 giữ Adaptive V5 shipped và search `optimized`. Các thử nghiệm Rel98, V6, adaptive selector và certified early rejection cung cấp bằng chứng nghiên cứu tại snapshot đã ghim. Tích hợp cần một subject chung để chạy guard Candidate, khóa cache, Full T3 và đo Linux theo cấu hình mục tiêu. H-1 giữ `NOT_MEASURED`. Owner Review có thể xem xét mô hình hiện có và mã SS1 mới qua các báo cáo trong run.

H-1 dùng protocol đã khóa. Sau khi có subject tích hợp, người đánh giá độc lập cần giao đề và oracle do họ kiểm chứng. Ghim hash bộ đề, subject, model pair, điều kiện đo và tiêu chí chấm trước lượt đánh giá. [H-1 preregistration](../hybrid-independent-h1/H1_PREREGISTRATION.md) · [Bàn giao người ra đề](../hybrid-independent-h1/H1_AUTHORING_HANDOFF.md)
