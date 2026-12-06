# Hợp Đồng Trình Bày & Học Bài Mẫu Chuẩn Axo (`SAMPLE_REFERENCE_AND_PRESENTATION_CONTRACT.md`)

**Nguồn đối chiếu:** Toàn bộ 22 bài mẫu chính thức trong `frontend/src/data/geometry-samples.json` (11 bài) và `frontend/src/data/advanced-geometry-samples.json` (11 bài).
**Nguyên tắc tối thượng:** Tuyệt đối **KHÔNG hardcode** theo `case_id`, nhãn đỉnh hoặc bài mẫu cụ thể; mọi quy tắc dựng tuần tự và lời thoại tiếng Việt phải suy diễn tất định từ cấu trúc hình học chính xác (`InitialGeometryFrame`, `S.Polyhedron`, `CurvedSolidWitness`, `ChartMetric`, `ConstructionProofGraph`).

## 1. Thống Kê Kiểm Toán 22 Bài Mẫu Chính Thức
- Tổng số bài mẫu đã kiểm toán: **22** (`geometry-samples.json`: 11, `advanced-geometry-samples.json`: 11).
- Số bước dựng mỗi bài: tối thiểu **4**, tối đa **26**, trung bình **13.45** bước.
- Bài mẫu lộ toàn bộ khối 3D ngay từ `step_0` (khi nhiều bước): **0/22**.
- Bài mẫu dùng `geometry_progress` để vẽ dần thiết diện: **0**.
- Chuỗi ký hiệu nội bộ (`circ_sec`, `csolid_main`, `S_ax`, …) rò rỉ trong lời bước: **0**.

## 2. Cấu Trúc Dựng Hình Tuần Tự Theo Họ Khối (Tổng Quát Hóa)
| Họ khối / mục tiêu | Bước 0 | Các bước dựng khung tuần tự | Đóng khối & dữ kiện nguồn | Bước thiết diện / dựng phụ | Bước quan sát mục tiêu |
|---|---|---|---|---|---|
| Hình chóp (`PYRAMID`) | Đỉnh đáy + đa giác đáy | Chân/đường cao (CHỈ khi tích vô hướng chuẩn hóa bằng `0` theo `chart_metric`) → cạnh bên còn lại | Đóng khối chóp (`solid_main`) | Giao điểm → đoạn giao tuyến từng mặt (`closed=false`) → khép kín thiết diện (`closed=true`) | Bước `OBSERVATION` nêu rõ đại lượng hình học cần suy luận, không lộ đáp số |
| Tứ diện (`TETRAHEDRON`) | Tam giác đáy | Đỉnh thứ 4 + đường cao (nếu vuông góc đáy) + cạnh bên | Đóng khối tứ diện | Tương tự thiết diện / điểm phụ / hình chiếu | Tách bạch bước dựng và bước quan sát |
| Lăng trụ / Hình hộp / Lập phương (`PRISM`) | Mặt đáy thứ nhất | Các cạnh bên (ghi rõ đứng/vuông góc hay xiên theo đúng metric) → mặt đáy thứ hai | Đóng khối lăng trụ (`solid_main`) | Điểm phụ / mặt cắt / giao tuyến | Nêu rõ mặt đối chiếu & không lộ đáp số |
| Hình nón (`CONE`) | Tâm đáy + đường tròn đáy | Đỉnh + trục chiều cao `SO` | Đóng mặt xung quanh hình nón (`Hình nón`) | Mặt phẳng qua trục `(Q)` hoặc mặt phẳng song song đáy (chỉ khi có trong giả thiết/nguồn) | Chỉ rõ bán kính đáy, chiều cao hoặc thiết diện cần tính |
| Hình trụ (`CYLINDER`) | Tâm & đường tròn đáy dưới | Tâm đáy trên + trục `OO'` + đường tròn đáy trên | Đóng mặt trụ (`Hình trụ`) | Mặt phẳng cắt tạo đường tròn/hình chữ nhật giao tuyến | Chỉ rõ bán kính, trục và miền thiết diện |
| Mặt cầu (`SPHERE`) | Tâm mặt cầu (và điểm vành/bán kính nếu có) | Mặt phẳng cắt theo giả thiết nguồn (nếu có) | Đóng mặt cầu (`Mặt cầu (S)`) | Đường tròn giao tuyến `(C)` | Tách bước quan sát tâm/bán kính |

## 3. Ranh Giới Hợp Đồng Không Được Phá Vỡ
- `objects[*].origin == 'given'` trên đỉnh/khối nguồn vẫn bảo toàn cho `validate_multiplan_switching`, nhưng được **giải phóng tuần tự** qua `formation.steps[0..k].visible_ids`.
- Toàn bộ bước dựng khối ban đầu và bước quan sát/kết luận (`FINAL_RESULT`/`OBSERVATION`) phải bị khóa sửa trong B7b Step Editor (`INITIAL_STEP_NOT_EDITABLE`, `READOUT_STEP_NOT_EDITABLE`).
- Mọi bước dựng suy diễn/phụ đều ánh xạ được về `proof_node_id` trong `ConstructionProofGraph` và tái kiểm định đầy đủ L0–L4 (`strict_node_replay=True`).
- Chế độ học sinh (`student-construction-bundle/1`) tuyệt đối không lộ `value`/`exact`/`answers` và không chứa ID máy trong `label`, `display_label`, `notation`, `learner_text`.

## 4. Danh Sách Tóm Tắt 22 Bài Mẫu Đã Kiểm Toán
| STT | Tệp | ID | Số bước | Lộ khối ở Bước 0 | Có `geometry_progress` |
|---|---|---|---|---|---|
| 1 | `geometry-samples.json` | `thiet-dien-chop` | 16 | False | False |
| 2 | `geometry-samples.json` | `mat-cheo-sac` | 10 | False | False |
| 3 | `geometry-samples.json` | `vuong-goc-chop` | 8 | False | False |
| 4 | `geometry-samples.json` | `mp-vuong-goc-duong` | 9 | False | False |
| 5 | `geometry-samples.json` | `the-tich-chop` | 8 | False | False |
| 6 | `geometry-samples.json` | `cau-the-tich` | 4 | False | False |
| 7 | `geometry-samples.json` | `cau-cat-mat-phang` | 6 | False | False |
| 8 | `geometry-samples.json` | `tru-truc-xien` | 5 | False | False |
| 9 | `geometry-samples.json` | `tru-thiet-dien-tron` | 7 | False | False |
| 10 | `geometry-samples.json` | `non-duong-sinh` | 6 | False | False |
| 11 | `geometry-samples.json` | `non-thiet-dien-truc` | 5 | False | False |
| 12 | `advanced-geometry-samples.json` | `chop-thiet-dien-ba-diem` | 23 | False | False |
| 13 | `advanced-geometry-samples.json` | `lap-phuong-thiet-dien-bat-ky` | 25 | False | False |
| 14 | `advanced-geometry-samples.json` | `khoang-cach-diem-mat-phang-nghieng` | 16 | False | False |
| 15 | `advanced-geometry-samples.json` | `goc-nhi-dien-hai-mat-phang` | 19 | False | False |
| 16 | `advanced-geometry-samples.json` | `khoang-cach-hai-duong-cheo-nhau` | 18 | False | False |
| 17 | `advanced-geometry-samples.json` | `lang-tru-tam-giac-thiet-dien` | 21 | False | False |
| 18 | `advanced-geometry-samples.json` | `mat-cau-cat-mat-phang` | 14 | False | False |
| 19 | `advanced-geometry-samples.json` | `oxyz-giao-diem-duong-mat` | 15 | False | False |
| 20 | `advanced-geometry-samples.json` | `mat-phang-tiep-xuc-mat-cau` | 14 | False | False |
| 21 | `advanced-geometry-samples.json` | `hinh-non-cat-song-song-day` | 21 | False | False |
| 22 | `advanced-geometry-samples.json` | `chop-mat-cau-ngoai-tiep` | 26 | False | False |
