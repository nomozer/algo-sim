# Bàn giao hợp đồng ngữ nghĩa và dựng hình Phase 9

SS1 mở `compact_refs_v1` cho thử nghiệm. Mỗi bản ghi mang loại, ID cục bộ và trích đoạn nguồn. Điểm dẫn xuất tham chiếu nhau bằng `@id` theo giới hạn của TypedFactNext `/2`. Model 1 giữ ngữ nghĩa và toán hạng, SS2 giữ quyền lập kế hoạch, xác minh hình học, replay và Scene3D. Ghép đọc-only với SS2 `fc9a4bf66211437ebc23011ffb1b673ae6703a6b`, Operator Contract V2, `optimized` và advisor `trained_policy`. [Ma trận theo ca](GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json)

## Giao diện cần điều phối

| Contract | Hiện đã đi qua SS1 và kernel | Điều kiện mở rộng và chủ trì |
|---|---|---|
| C1 · Identity khối vô danh | Wire có ID độc lập ký hiệu, và các khối cong có tên hoặc trục/tâm đã định danh hạ được qua `/2` | Chủ shared schema và Source Gate mở ký hiệu nguồn tùy chọn và kiểm đồng tham chiếu khi có hai khối cùng loại. SS2 chứng nhận scale đại diện. |
| C2 · Khối cụt | Thiết diện song song đáy và khối dẫn xuất có khối mẹ đã khai | Chủ shared schema chốt hai đáy có thứ tự, chiều cao, đồng dạng và quan hệ khối mẹ tùy theo đề. SS2 kiểm chứng các ràng buộc và mặt dựng. |
| C3 · Thiết diện cong | Tám ca supplement phối hợp thiết diện trục với mục tiêu thể tích qua Source Gate, exact oracle và witness. | Chủ Source Gate ràng buộc `Dựng thiết diện.` vào thiết diện đã khai, hỗ trợ chữ nối đã xác minh và giữ độc lập mệnh đề kích thước với yêu cầu dựng. SS2 kiểm trục, mặt cắt và replay. |
| C4 · Tiếp xúc và vị trí tương đối | Wire giữ `tangent_to`, `inscribed_in` và `circumscribes` trong phạm vi `/2` | Chủ shared schema và SS2 phối hợp ngữ nghĩa tiếp xúc, điểm tiếp xúc và phân biệt hai vật chủ trước khi mở thêm miền. |
| C5 · Mục tiêu và toán hạng tổ hợp | Giữ danh sách điểm theo thứ tự. Mục tiêu giao tuyến và thiết diện có rows riêng, dấu prime trong nguồn được giữ nguyên. | Chủ Source Gate mở mệnh đề inline và conditional với fixture đối chứng. SS2 cân nhắc cách map yêu cầu chỉ dựng điểm nêu trong `highlight_geometry`. Sáu ca có witness trung điểm và Scene3D đúng hiện trả DC `MISSING_GOAL`. |

## Fixture đi cùng

- C3 · `LEARN_E04` dùng kích thước thiếu từ nối. Payload cùng số đo chỉ qua với nguồn nêu rõ quan hệ kích thước. `LEARN_E06` có distance từ tâm và mục tiêu diện tích mặt cắt mã hóa được trong `/2`, nhưng Source Gate trả `NOT_ASKED_IN_SOURCE`. `LEARN_E13` và `LEARN_E14` cần nối yêu cầu chỉ dựng với mặt cắt đã khai. `LEARN_E40` cần provenance cho bước suy bán kính từ đường kính.
- C5 · `LEARN_E11` và control có chữ “cắt bởi” giữ cùng ba trung điểm và cùng mặt cắt. Control qua kernel. Nguyên văn cũ trả `SOURCE_OBJECT_MISMATCH`. Dùng cặp này để kiểm thay đổi Source Gate. Giữ riêng `SYNC_H04`, `P6_INLINE_SECTION`, `FH_56`, `V(W.EFG)` và `CS10` theo mã chặn Phase 8 cho đến khi có fixture đối chứng thuộc đúng lớp. [Bàn giao Phase 8](../model1-learned-semantics/SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md)
- Nhóm midpoint construction có lệnh dựng, điểm mục tiêu và witness chính xác. SS2 cần Bridge tạo goal có thể lập kế hoạch hoặc trả lý do chính xác mà vẫn giữ scene verified. Case nghiệm thu đi theo một fixture độc lập cho mỗi họ host, mã `P8L-*-midpoint_construction-1` trong replay. [Kết quả SS2](GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json)

## Cổng tích hợp

1. Ghim code SS1, SS2, bộ trọng số, wire, grammar, execution config và cache policy. Route D trả lại cache cho phản hồi `SERVED`. Diagnostic của các lượt từ chối được tính mới. Lỗi khóa tích hợp lịch sử và migration của construction outputs cần subject điều phối.
2. Chủ SS2 chạy replay toàn bộ trình tự, kiểm tiên quyết, vị trí đối tượng phụ, ràng buộc nguồn và mức tương ứng Scene3D. SS1 cung cấp typed goals đã grounded và oracle/certificate hình học đã đo. L6 được ghi riêng khỏi DC attachment.
3. CIRC ghi `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` còn mở. Chủ tích hợp xác minh `student-construction-bundle/1` trên HTTP, cache, lịch sử, thư viện và chia sẻ với đúng bề mặt trình xem. Full T3 và H‑1 độc lập cần subject tích hợp đã khóa.
