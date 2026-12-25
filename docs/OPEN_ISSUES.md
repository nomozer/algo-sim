# OPEN_ISSUES.md — Danh Mục Vấn Đề Kỹ Thuật & Giới Hạn Đang Mở

> Chỉ chứa **các vấn đề thực sự đang mở, giới hạn năng lực đã xác nhận và điều kiện phát hành ngoài phạm vi kỹ thuật cục bộ** của AlgoSim (`main`). Lịch sử các hạng mục đã đóng nằm trong Git, [`reference/changelog.md`](reference/changelog.md), [`CURRENT_STATE.md`](CURRENT_STATE.md) và [`evaluation/results.md`](evaluation/results.md).

---

## 1. Vấn Đề Kỹ Thuật Đang Mở (Nhỏ / Không Chặn Nghiệm Thu Sản Phẩm Cục Bộ)

### ISSUE-EVAL-FROZEN-CANDIDATE-IDENTITY — Kiểm thử danh tính Candidate `177` đóng băng
- `6` kiểm thử thuần so sánh `HEAD == C177` (`tree_hash` / `product_commit_sha` / `CACHE_VERSION = 180` / `test_schema_khong_troi`) đã được tách sạch khỏi `pytest` mặc định qua marker `@pytest.mark.candidate_freeze` (`backend/pytest.ini`) và tích hợp chạy trực tiếp trên commit đóng băng thật `db8a9d873` trong `backend/scripts/run_historical_freeze_verification.py` (`100%` PASS). Toàn bộ kiểm thử chống giả mạo và kiểm thử sản phẩm sống vẫn chạy trong `pytest` mặc định (số liệu ở [`evaluation/results.md`](evaluation/results.md)). Chỉ cập nhật manifest `EVALUATION_CANDIDATE.json` khi Owner phê duyệt đợt đóng băng Candidate mới.

### ISSUE-EVAL-VACL-STEP-EDITOR — VACL chạy có kiểm soát (`isolated_test`); hiệu quả học liên tục chưa được xác nhận
- Năm trạng thái, không gộp: **đã kích hoạt** — có (`isolated_test` mặc định, `off` là kill-switch không đọc/ghi đĩa) · **tiếp nhận phản hồi** — có · **cải thiện được kiểm chứng** — mới ở phép đo có kiểm soát: ứng viên học từ các hình khác chọn đúng bước của giáo viên trên `7/7` hình chưa gặp; cổng của sản phẩm chưa chấp nhận vì chưa đủ bài học để chấm, nên champion được giữ nguyên · **promote vào kho cách ly / vào production** — chưa / chưa · **hiệu quả nghiên cứu** — `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`. Không có đường promote tự động; `v5_shipped`, `Rel98` và `H-1` không bị chạm.
- Giới hạn đã biết của việc sửa bước dựng:
  - Sửa một bước nằm **trước** thiết diện của bài dựng trực tiếp (hoặc trước nhân chứng của mặt cầu nội tiếp, nón, trụ), hay chính điểm nhân chứng không thuộc một mặt hoặc đường đã đặt tên, bị từ chối có kiểm soát bằng `UNSUPPORTED_DOWNSTREAM_RECOMPUTE`: trình sửa chưa dựng lại được các vết mặt phía sau.
  - Bản sửa tạo ra một quan hệ vuông góc **mới** thì hình không tự thêm ký hiệu góc vuông; ký hiệu cũ không còn đúng thì được gỡ.
  - Chưa hiểu bằng chữ: đổi thứ tự bước, xóa thẳng một bước (chỉ có "Báo bước dư"), nối nhiều đoạn trong một câu ("nối AM và BM"), vừa bỏ điểm cũ vừa đặt điểm mới, và "trực tâm". Các câu này bị từ chối với lý do, không đoán.
- Giới hạn đã biết của việc học:
  - Model 2 chỉ xếp hạng các phép dựng tại một trạng thái tìm kiếm. Thứ tự các phương án đưa cho học sinh do khóa tất định của Planner quyết định, nên một ứng viên tốt hơn chưa làm đổi thứ tự ấy.
  - Bài học là cặp vector đặc trưng; đề đổi tên hoặc đổi tỉ lệ cho cùng một bài học. Muốn đủ `10` bài học giữ lại để chấm (`min_pref_groups`) cần nhiều lượt sửa khác nhau thật sự, nên hiện chưa thể kết luận về cải thiện.
  - Bước giáo viên thêm nằm ngoài các phép Planner tự đề xuất thì được lưu mà không huấn luyện (`PLANNER_ADMISSION_GAP`, `NO_NEW_CONSTRUCTION`).
  - Duyệt phản hồi, xem trạng thái và chạy chu kỳ chỉ có qua API, chưa có màn hình.
- Giới hạn đã biết của kho phản hồi: rút lại phản hồi là vĩnh viễn; bản sửa đã bị thay thế vẫn tính vào hạn mức ngày của giáo viên cho tới chu kỳ sau; đổi `ALGOSIM_VACL_SECRET` làm một phần phản hồi không còn đối chiếu được người gửi và bị rút.

### ISSUE-EVAL-CONSTRUCTION-STEP-LIMITS — Giới hạn đã biết của chuỗi bước dựng
Đáp số và hình của các dạng dưới đây đúng; phần còn thiếu là lời dựng hoặc năng lực đọc đề.
- Tên mặt phẳng phụ do phép dựng tạo ra có thể theo thứ tự điểm dựng, như (DAK), (BCO), (ABO). Mặt có trong đề và mặt của khối được gọi như trong đề.
- Góc cho sẵn hiện ở bảng thông số, không ghi trên hình.
- Bước dựng tia phân giác nói hai góc bằng nhau bằng lời, chưa có cung góc bằng nhau trên hình.
- Góc nhìn đầu tiên của `115` phương án trong bộ kiểm tra (tính cả cạnh của khối): `35` phương án có hai đoạn cách nhau dưới 12°, gần hết là hai cạnh bên của khối; gần nhất là `SB` và `SF` của hình chóp lục giác, `4,7°`. `3` phương án có khối nhỏ hơn 42% khung hình (góc giữa `SC` và `BD`, `SB` và `AC`), vì khung chừa chỗ cho đường song song dựng ở bước sau để góc nhìn không nhảy giữa các bước. Góc vuông giữa `AB` và `CD` của tứ diện đều bị nhìn gần như nghiêng cạnh. Xoay hình là thấy rõ; hình không bị đổi tọa độ.
- Ở vài hình nhỏ, nhãn độ dài che một vạch bằng nhau hoặc nằm sát dấu song song, và hai ô góc vuông ở cùng một đỉnh chạm nhau.
- Khoảng cách từ một điểm đến một cạnh của khối: cạnh ấy không được tô màu "đang xét" (chỉ khoảng cách giữa hai đường mới tô).
- Lịch sử của một tài khoản đủ `30` bài nặng khoảng `3,5 MB`; máy chủ mất `0,5`–`0,9 s` để lọc đáp án cho học sinh mỗi lần mở trang, và nhiều người mở cùng lúc thì xếp hàng. Muốn nhanh hẳn thì danh sách không nên gửi kèm cả bài.
- "Khoảng cách từ tâm của đáy đến …" mà không đặt tên cho tâm thì bị từ chối; "tâm O của đáy" trong câu hỏi đã đọc được.
- Hai cách viết bị từ chối dù đề đủ dữ kiện: "chiều cao SO = 3, với O là tâm của đáy" và "Một hình chóp tứ giác đều có tên S.MNPQ, …" (`UNGROUNDED_VALUE`). Viết "Cho hình chóp tứ giác đều S.MNPQ …" thì giải được.
- `11` dạng đề trong bộ kiểm tra bị từ chối có kiểm soát: hình nón và hình trụ gọi tên đỉnh, tâm đáy (`2`); hình nón hỏi hai đại lượng trong một câu; mặt phẳng song song đáy cắt hình nón; mặt cầu cho bằng tâm và một điểm; mặt cầu tiếp xúc (ABC) tại A (`2`); mặt cầu bị cắt bởi mặt phẳng cách tâm một khoảng cho trước; và ba đề tọa độ `Oxyz`.

### ISSUE-EVAL-READER-CAPABILITY-BOUNDARY — Biên năng lực đọc đề, toán tử & tập nghiệm chính xác (`7` ca còn lại)
- Kiểm toán nguyên nhân gốc xác nhận `0/7` ca `FAIL_CLOSED_ON_SERVABLE` còn lại là lỗi trong năng lực đã hỗ trợ:
  - Từ chối đúng (thiếu dữ kiện / vô tỉ / ngoài metric): `FRESH_C172_01` (không định nghĩa `O` trong `[M, GH, O]`), `FRESH_C176_HO_03` (`arctan 3` vô tỉ theo độ), `FRESH_C172_05` (ngoài metric).
  - Ngoài phạm vi bộ toán tử / cầu nối hiện hành (fail-closed có kiểm soát): `FRESH_C176_DEV_14` (chu vi thiết diện `ask_section_perimeter`), `FRESH_C176_DEV_13` (điểm `K` chưa xác định vị trí kết hợp tiếp diện mặt cầu trừu tượng), `FRESH_C177_HO_07` (bài toán ngược `section_radius → distance`), mặt phẳng `Oxyz` chỉ cho bằng phương trình không qua 3 điểm (`C174_OXYZ_LINE_PLANE`), mặt phẳng cắt trụ vuông góc trục không nêu vị trí, tiếp diện mặt cầu độc lập với mặt phẳng 1 ký tự `(P)`, yêu cầu chỉ `"Dựng mặt cầu ngoại tiếp..."` thiếu tỉ lệ kích thước, thiết diện trụ có nửa dây vô tỉ (`√(R² − d²) ∉ ℚ`), mặt cầu nội tiếp có `SM/OM ∉ ℚ`, góc nhị diện có hướng tù `(90°, 180°]`, mệnh đề điều kiện `"Nếu … thì …"`, hình nón gọi tên đỉnh và tâm đáy riêng trong câu quan hệ (`CURVED_RELATION_UNSUPPORTED`), nón cho đường sinh kèm diện tích (`BRIDGE_UNSUPPORTED_CURVED`), giao tuyến `(SAC) ∩ (SBD)` không cho kích thước (`MISSING_DIMENSION`), `SD ∩ (MNP)` khi `M, N, P` khai bằng một câu trung điểm gộp (`AMBIGUOUS_FACT`), và OCR ảnh (tách ngoài v1.0.0; `.docx`/`.pdf` lớp văn bản hoạt động bình thường).

---

## 2. Điều Kiện Nghiên Cứu, Pháp Lý, Hạ Tầng & Phát Hành (Chờ Điều Kiện Bên Ngoài / Quyết Định Owner)

### ISSUE-OPS-THIRD-PARTY-LICENSE-AUDIT — Giấy phép của dự án & bản quyền ngữ liệu SGK
- **Thư viện AGPL đã ra khỏi sản phẩm.** PDF được đọc bằng `pypdfium2` (Apache-2.0/BSD-3-Clause) từ commit `1049db214`. `pymupdf` chỉ còn trong `backend/requirements-dev.txt` để tạo PDF mẫu cho kiểm thử; image production không có nó.
- Còn hai quyết định của Owner; kho không tự tạo tệp `LICENSE`:
  1. **Giấy phép của dự án.** Không thư viện nào còn buộc phải chọn AGPL: `psycopg2-binary` (LGPL có ngoại lệ) và `certifi` (MPL-2.0) dùng nguyên trạng; `pdfjs-dist` là Apache-2.0; `react`, `three`, `zustand` là MIT.
  2. **Ngữ liệu đề bài SGK Toán 11–12** trong `docs/evaluation/` thuộc bản quyền NXB Giáo dục Việt Nam: phải tách khỏi mọi giấy phép mã nguồn mở, và cần quyền công bố nếu kho được mở công khai.

  Đây là phân tích kỹ thuật, không phải ý kiến pháp lý.
- **Module không có nơi gọi trong sản phẩm** đã được phân loại xong; chỉ còn một module giữ lại: `backend/app/simulation/product_capability.py` là sổ khai báo năng lực đã đo bằng chứng (đổi trạng thái một họ hình phải kèm phép đo), do kiểm thử khóa. Oracle nằm trong `__tests__/`, công cụ dựng bài mẫu nằm trong `backend/scripts/`; giao diện 3D cũ, `#view-history` cũ, bộ điều phối VACL thứ hai và các cổng không còn chạy đã gỡ (xem [`reference/changelog.md`](reference/changelog.md)).

### ISSUE-RESEARCH-H1-SEALED — Kiểm định độc lập `H-1` (`NOT_MEASURED`)
- Tập `94` mẫu VMMU giữ niêm phong tuyệt đối (`opened = 0`); bảo toàn nguyên vẹn `research-candidate-168`, `C168`–`C177`, `SS1`/`SS2`, `RQ1`/`RQ2`.

### ISSUE-RESEARCH-LEARNING-EFFECTIVENESS — Đánh giá hiệu quả học tập trên lớp & nghiên cứu học liên tục
- Nghiệm thu kỹ thuật không đồng nghĩa xác nhận hiệu quả học tập trên lớp hay hiệu quả nghiên cứu của học liên tục (`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` ngay cả khi `VACL_MODE = "isolated_test"` đã được kích hoạt có kiểm soát); `3` template C21 trong `backend/tests/fixtures/integration/hybrid-backend-replacement/` giữ `PENDING_OWNER_DECISION`.

### ISSUE-OPS-OLD-STORAGE-COPIES — Bản sao lưu cần một nơi giữ độc lập
- Dữ liệu nằm hết trong một `<storage_root>`; ứng dụng, script và kiểm thử không đọc nơi nào khác. Các thư mục run cũ, worktree đã nghỉ, tệp tạm và gốc lưu trữ cũ đã xóa ngày 2026-12-24.
- Còn chờ Owner: tám git bundle lớn trong `.superpowers/archives/` (`24 GB`, đã kiểm toàn vẹn ngày 2026-12-25). Chúng được giữ cho tới khi có một bản sao trên thiết bị khác đã khôi phục thử thành công: `C:` và `D:` là cùng một ổ vật lý. Các bản sao lưu, `sdd/`, `reviews/` và `evidence/` trong `.superpowers/` cũng được giữ.
- Docker: volume `0b7ce6185fc0…` giữ một cơ sở dữ liệu `algosim` cũ có tài khoản người dùng thật; giữ nguyên.

### ISSUE-OPS-PRODUCTION-DEPLOY — Triển khai backend production và phát hành `v1.0.0`
- `PRODUCTION_DEPLOYMENT_VERIFIED = NO` (`BACKEND_DEPLOYMENT_PENDING = true`). Stack Linux đã đạt Gate E trên Docker cục bộ (4 CPU / 4 GB), nhưng chưa có máy chủ, DNS, chứng chỉ hay nơi giữ bản sao lưu. Trình tự nằm ở [`deployment/production.md`](deployment/production.md).
- Cần kiểm tra trên hạ tầng thật: địa chỉ IP của khách sau lớp rewrite của Vercel (giới hạn theo địa chỉ có thể gộp cả trang). Các lệnh sao lưu, khôi phục và quản trị trong runbook đã chạy nguyên văn trên image cuối với dữ liệu thử.
- Trên 4 CPU, Model 1 trả lời kịp khoảng sáu đến tám đề gửi cùng lúc. Đề không thể xong trong 45 giây bị từ chối ngay (`503 LOCAL_SLM_BUSY`, khoảng `1,4 s`, kèm lời mời thử lại, không trừ lượt dùng). Muốn phục vụ nhiều hơn cần thêm CPU; tăng thời gian chờ không giúp gì. Đề mà bộ đọc trên máy tự hiểu được không bị ảnh hưởng.
- `docker-compose.prod.yml` đặt `VACL_MODE = off`: máy chủ không ghi phản hồi của giáo viên cho tới khi Owner bật.
- Sản phẩm không còn dùng dịch vụ AI trên mạng: Owner nên thu hồi mọi khóa nhà cung cấp cũ trước khi phát hành.
- Cơ sở dữ liệu phát triển trên máy này (`backend/algosim.db`) có `46` tài khoản kiểm thử `@algosim.test`. `13` tài khoản có hạn mức và các lớp học, bài giao, buổi luyện tập liên kết. Đã sao lưu; chờ Owner cho phép xóa. Kiểm thử hiện nay dùng cơ sở dữ liệu riêng nên không tạo thêm.
- Chưa `push`, `merge`, `tag` hay phát hành. Số phiên bản trong `frontend/package.json` vẫn là `0.1.0`; nâng lên `1.0.0` khi phát hành.
