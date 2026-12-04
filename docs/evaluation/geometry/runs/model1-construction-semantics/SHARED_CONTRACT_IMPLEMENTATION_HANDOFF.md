# Bàn giao triển khai hợp đồng hình học SS1 và SS2

Mốc đối chiếu SS1 là `205c607323bb030a0e85c2e286c8dfd9ebcdf9a8`. Mốc SS2 dành cho việc tái hiện là `5c6143114f8e8896dfccb41787f8147128d61fda`. Các đề xuất mở hợp đồng dưới đây chờ người sở hữu shared core xác nhận. Commit triển khai hợp đồng tiếp theo chưa được cấp. [Bàn giao Phase 5](../model1-capability-sync/SS1_SS2_CAPABILITY_SYNC_HANDOFF.md)

| Hợp đồng | SS1 tại mốc đo | SS2 tại mốc đo | Chủ thay đổi tiếp theo | Chặn tích hợp |
|---|---|---|---|---|
| C1, khối cong vô danh | Nhận diện và phân loại từ chối khi đã nhận ra giới hạn | Có biểu diễn và kiểm tra nội bộ. Khối có định danh đã gắn DC trong mẫu chung | Chủ TypedFactNext và Source Gate mở contract. SS2 mở bridge. SS1 hạ raw text sau đó | Định danh nội bộ và đồng tham chiếu nhiều khối |
| C2, khối cụt | Phân loại từ chối khối cụt độc lập và nhận nhánh khối dẫn xuất hiện có | Cắt nón từ khối cha có witness và plan. Nón cụt và chóp cụt độc lập ở mức nghiên cứu | Chủ shared core định nghĩa thực thể/tiền đề. SS2 triển khai operator và Scene3D | Schema hình cụt độc lập |
| C3, đại lượng khối cong | Giữ khối có tên, kích thước và khai báo mặt cắt qua trục. Phép dựng không kèm phép đo đã qua Kernel | Các mục tiêu đo mặt cắt và vành–trục đã gắn DC trong mẫu chung. Mặt cắt chỉ dựng còn `MISSING_GOAL` | SS2 sửa bridge và planner trước. Chủ Source Gate xử lý goal trong câu hỏi gộp | Cầu nối mục tiêu dựng khối cong và vai trò góc |
| C4, tiếp xúc và nhiều khối | Giữ các tham chiếu đã có của đa diện, mặt cầu ngoại/nội tiếp hợp lệ | Bridge nhiều khối và operator mặt cầu ngoại tiếp nón. Tiếp xúc tổng quát ở mức nghiên cứu | Chủ shared core biểu diễn quan hệ, SS2 chứng nhận dựng và dựng scene | Ràng buộc tiếp xúc và tính xác định vị trí tương đối |
| C5, toán hạng mô tả và phạm vi nguồn | Đã giữ đúng midpoint trong mục tiêu diện tích và làm rõ mặt phẳng chưa khai | Bridge nhận mục tiêu `polygon_area`. Comparator cần gắn đúng điểm mô tả. Các luật Source Gate công khai cần phối hợp | SS1 chịu trách nhiệm extraction. Chủ Source Gate duyệt vai trò mệnh đề. SS2 chịu trách nhiệm phụ thuộc và plan | Cú pháp `V(W.EFG)`, SYNC_H04, kiểu dựng thiết diện inline thiếu định danh mặt phẳng |

## Yêu cầu triển khai và kiểm nhận

### C1 · Định danh và tham chiếu khối

Biểu diễn đề xuất dùng một ID riêng với ký hiệu nguồn, cộng trích đoạn khai báo loại khối, các trích đoạn đồng tham chiếu và quan hệ gắn lượng đo với đúng thực thể. Tự chọn gốc và trục là quy ước dựng có provenance. Ràng buộc (R>0), (h>0) cho trụ/nón và đơn vị đồng nhất. Bản dựng cần witness của khối, tâm/trục thích hợp và primitive Scene3D gắn cùng ID. SS2 có thể tái dùng witness khối tròn xoay và mặt cầu. Probe dương là “Cho một hình trụ có bán kính 4a và chiều cao 6a. Mô phỏng hình trụ đó.” Probe âm là CS15 với hai hình trụ và một tham chiếu thiếu xác định, cùng trường hợp thiếu chiều cao. Sau khi mở miền, kiểm tra các định danh có tên hiện hữu và việc phân loại mơ hồ riêng với thiếu số đo.

### C2 · Hai đáy của khối cụt

Khai hai mặt đáy có thứ tự, quan hệ song song, đồng dạng khi cần, độ cao dương và đường sinh nếu xuất hiện trong đề. Lưu quan hệ với khối cha chỉ khi nguồn khai phép cắt. Nhánh dẫn xuất tái dùng `op.divide_segment_ratio`, `op.plane_through_point_parallel_plane`, `op.curved_solid_plane_section` và `op.derive_cone_subsolid_from_section`. Nhánh độc lập cần primitive hoặc chứng chỉ riêng cho hai đáy và mặt bên, kiểm đồng dạng và vị trí hợp lệ. Probe dương dùng nón cụt độc lập có bán kính 2a, 5a và cao 4a, cùng nhánh đối chứng `P4_C2_AXIS_RATIO_FRUSTUM`. Probe âm dùng đáy bằng nhau, tỉ lệ cắt ngoài khoảng (0<k<1) hoặc chóp cụt thiếu chứng minh song song. Scene phải thể hiện đúng hai đáy và khối còn lại.

### C3 · Đại lượng và mặt cắt

Gắn bán kính, đường kính, chiều cao, trục, đường sinh và các vai trò góc vào ID khối xác định. Giữ nguồn khi đo, khi giả thiết và khi dẫn xuất. Dùng quan hệ (l^2=r^2+h^2) trên nón vuông, witness mặt cắt, miền biểu diễn radical và phép kiểm vị trí mặt phẳng. Ưu tiên bridge từ simulation goal `construct_plane_section` và `derived_sections.plane_kind=axial_section` sang mục tiêu dựng đã xác minh, có binding của đúng khối và mặt phẳng. `P6_AXIAL_1`, `P6_AXIAL_2` là raw fixtures với đáp số rỗng hợp lệ và đa giác có ba/bốn đỉnh. Kiểm hình chữ nhật sai cho nón, điều kiện giả định và câu lệnh bổ sung chưa được đọc qua `P6_AXIAL_NEG_*`. SYNC_H04 đặt định nghĩa thiết diện bên trong mục tiêu đo, cần Source Gate kiểm đồng thời vai trò và host từ đúng trích đoạn. Góc 40° ở CS19 và hai cách diễn đạt góc đỉnh với góc đường sinh–đáy cần test phân biệt miền exact.

### C4 · Tiếp xúc và quan hệ nhiều khối

Đề xuất quan hệ có hai thực thể được ràng buộc độc lập, loại tiếp xúc, điểm hoặc mặt tiếp xúc nếu đề cung cấp, nguồn và vai trò ở từng đầu mút. Với hai cầu, kiểm chính xác (d=r_1+r_2) hoặc (d=|r_1-r_2|) đúng loại tiếp xúc. Với hình trụ nội tiếp nón, chứng minh trục/vị trí nếu cần từ giả thiết. Scene dùng hai primitive và ghi đối tượng chứng kiến tiếp xúc. Probe dương C4 hiện hữu là `P4_C4_CONE_CIRCUM_EXPLICIT_CENTER` và `ENT_MULTI_SOLID`. Probe mở miền là CS21 với hai mặt cầu bán kính 5a, 12a và điểm tiếp xúc. Probe âm thay khoảng cách tâm thành 16a hoặc bỏ điều kiện định vị rồi yêu cầu cấu hình duy nhất.

### C5 · Binding của mục tiêu và phạm vi mệnh đề

`V(W.EFG)` cần đối sánh loại goal thể tích và đúng notation của host ở vị trí toán hạng. Với `FH_56`, giữ điều kiện bất đẳng thức và ngữ cảnh phản thực. Câu “Tính thể tích của T.ABCD khi biết chiều cao bằng 4a” chỉ được cấp dữ kiện nếu chứng minh được cụm đó có vai trò giả thiết của câu hỏi. Mỗi nhánh cần kiểm cặp cùng đề thay điều kiện bằng giả sử, phủ định hoặc đổi host. Không hạ marker điều kiện bằng chuẩn hóa từ vựng.

`dev-ratio-midpoint-area` hạ midpoint qua tham chiếu nội bộ `@m1` trong polygon target, qua Source Gate và trả `√2/4`. Scene dựng midpoint từ M và C rồi dùng điểm đó cùng A và B. SS2 tạo `polygon_area` với điểm dựng nội bộ nhưng comparator trả `ANSWER_UNKNOWN / PLANNER_GOAL_NOT_MATCHED`. Tái hiện bằng `dev-ratio-midpoint-area`, `P6_DESC_1` và `P6_DESC_2`. Đối sánh phải giữ ID điểm mô tả xuyên từ witness đến toán hạng của comparator. Dạng qua ba điểm có điểm mô tả nhưng không đặt tên mặt phẳng còn cần binding mục tiêu mặt cắt trong shared contract. Tái hiện ở `P6_INLINE_SECTION` và dùng `P6_FORWARD_PLANE` làm đối chứng có tên. Kiểm nested midpoint–projection bằng CS05 và chuẩn bị nhóm tương đương có toán hạng nằm giữa danh sách đỉnh. [Đầu vào đối chiếu](inputs/compatibility.json)

## Trình tự tích hợp đề xuất

1. Chủ shared core duyệt khác biệt semantics và bộ raw fixtures, triển khai Source Gate/schema với test định danh và từ chối cũ. SS2 triển khai bridge/operator rồi xác minh L0–L4, replay từng plan và Scene3D. Khi wire shape đổi, công bố phiên bản và khả năng đọc payload /2 đã lưu. Khi cách hiểu hoặc kết quả thay đổi, tạo cache namespace hoặc bump chính sách đã phối hợp và phát hành lock mới trên subject tích hợp.
2. SS1 ghim đúng commit hợp đồng sau khi chủ sở hữu ghi nhận, dùng fixture dương/âm và đối chiếu parser, SLM, Kernel và DC trên cùng đầu vào. C3 với mục tiêu chỉ dựng và C5 với toán hạng inline là hai lượt đầu. C1 tiến hành trước C2/C4 vì các chủ thể cần cơ chế định danh nhất quán.
3. Điều kiện mở gồm guard trích đoạn nguyên văn, bảo toàn provenance, không có sai lệch case-level, kiểm continuity, đối chiếu kết quả DC và kiểm che đáp số trên bề mặt học viên. Handoff không cấp quyền sửa shared files. Owner xem xét chọn commit tích hợp sau khi có bằng chứng.

Nghiên cứu SS2 dùng báo cáo GCE ở snapshot đã ghim. Bộ blind 122 ca, Rel98 và các holdout SS2 chỉ phục vụ đánh giá. Dữ liệu SS1 dùng để sửa parser có nhãn development regression và giữ ngoài huấn luyện. [Thay đổi năng lực SS2](SS2_CAPABILITY_DELTA.json) · [Tư liệu học đã xác minh](learning-assets.json)
