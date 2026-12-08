# Final Integration & Release Qualification

## Vòng 1 · Tích hợp và xử lý blocker

1. Dùng worktree `feat/simulation-first-integration` tại SPIQ `16cc48715`. Xác minh ancestry của SS1, GDCFQ, SPIQ và tích hợp CINSL bằng merge ba chiều. Đưa các commit sản phẩm đã công bố trên `main` vào nhánh tích hợp. Chỉ tiếp nhận Product Security khi có commit bàn giao đủ điều kiện.
2. Đối chiếu H6 theo hợp đồng bundle, các trường bị cấm và nội dung lộ đáp số. Giữ cổng kiểm chứng hình học, tính nhất quán của đáp số và cổng chống tiết lộ độc lập trong quyết định VACL. Kiểm tra projection ở từng biên HTTP và persistence bằng fixture cô lập.
3. Chạy kiểm tra tích hợp có trọng tâm cho presentation, Scene3D, tài khoản, thư viện, chia sẻ, step editor và VACL. Tái hiện và phân loại thất bại trước khi sửa. Bảo toàn byte của dữ liệu đo và manifest lịch sử.

## Vòng 2 · Kiểm chuẩn subject

1. Đóng danh tính source và cấu hình thử nghiệm P11 Q5 `p4` `capability_dual_v10_r2`, `optimized-s2-cinsl-symbolic`, `unified_rel98_consolidated`, VACL `off`. Dùng database/cache riêng và receipt từ request thật. Phân biệt parser, SLM, Stage-B, witness verification và presentation. Dùng các tập phát triển đã đăng ký trong yêu cầu chiến dịch. Giữ metric strict 78% trên đúng protocol lịch sử.
2. Chạy hồi quy backend, frontend, PostgreSQL và Linux 4 vCPU/4 GiB. Ghi mẫu số, phạm vi, lý do cho mọi kết quả thiếu và commit hoặc fingerprint của cây nguồn. Kết quả kiểm tra phát triển được ghi riêng với L6, Full T3 và nghiệm thu độc lập.
3. Kiểm tra fingerprint và chuẩn bị hồ sơ Candidate 167 ở trạng thái provisional. Bản đánh giá A–J và các giới hạn phải khớp bằng chứng. Dừng tại `FINAL_INTEGRATION_RELEASE_QUALIFICATION_OWNER_REVIEW`, giữ H-1 chưa mở và giữ quyền promote cho Owner.
