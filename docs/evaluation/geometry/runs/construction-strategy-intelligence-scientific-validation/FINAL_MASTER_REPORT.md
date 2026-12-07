# Báo Cáo Tổng Hợp Chiến Dịch CSISV (`construction-strategy-intelligence-scientific-validation`)

- **Trạng thái dừng:** `SESSION2_CONSTRUCTION_STRATEGY_INTELLIGENCE_AND_SCIENTIFIC_VALIDATION_REVIEW`
- **Ứng viên nghiên cứu được đề xuất:** M0 `optimized-s2-strategy-aware-stage-b-progress` + Model 2 `unified_rel98_consolidated` (`FROZEN_REL98_REMAINS_PREFERRED`, `work_units=4096`)
- **Bảo toàn hợp đồng public & Pre-flight:** `DEFAULT_SEARCH_ENGINE='optimized'`, `DEFAULT_MODEL2_POLICY_PROFILE='v5_shipped'`, `CACHE_VERSION='166'`, `operator_contract_hash_v2='be5d09cbf387319c'` giữ nguyên 100%; `0` lượt gọi LLM ngoài.

## Tóm Tắt Kết Quả Thực Nghiệm & Kiểm Chứng
1. **Năng lực M0 & Tương đương phương pháp (Cycle 1):** `B1` (`35` toán tử / `40` loại mục tiêu; `32/32` toán tử và `33/33` mục tiêu đã kiểm chứng đều render sạch cho học sinh); `B6` chuẩn hóa vị trí giao hoán đưa độ chính xác nhận diện tương đương phương pháp từ `19/28` (`0.6786`) lên **`28/28` (`1.0`)** với `0` false split / `0` false merge.
2. **Nghiên cứu Model 2 & Đặc trưng 98D (Cycle 2):** Kho dữ liệu kiểm chứng trùng lặp `0` qua 13+ nguồn (`3069` IDs). Kiểm toán phản thực tế trên `32` trạng thái đa hành động (`20` đa diện + `12` mặt tròn xoay) đạt độ chính xác xếp hạng `0.9783` (`1.0` trên mặt tròn xoay), `46/98` chiều biến thiên trong trạng thái (`52` chiều bất biến trong nhóm), sai số chuẩn hóa tỉ lệ `k=3` bằng `0.0` -> giữ nguyên `FROZEN_REL98_REMAINS_PREFERRED`.
3. **Chất lượng giáo dục & So sánh 9 cấu hình (Cycle 3):** Pool giáo dục CICESQ 147 ca (`251` lời giải, `514` phụ hình -> lọc `65` trùng lặp -> `449` trên Scene3D, `0` rò rỉ đáp án, `0` lỗi liên tục) được bảo toàn nguyên vẹn. `B5_StrategyAware_Rel98` đạt Stage-A thấp nhất trên cả 4 pool (`dev185`: `3.117`, `Holdout150`: `5.6417` vs `B4` `7.55` với `p_holm=0.00153`, `Fresh64`: `3.75`, `Fresh38`: `4.0357`).
4. **Bộ mới độc lập 48 ca `C1`–`C9` (Cycle 4):** Khóa trước eval qua `manifests/CSISV_CANDIDATE_LOCK.json`. `CSISV_SELECTED` giải đúng **`42/42`**, khớp nghiệm giải tích độc lập **`42/42`**, từ chối an toàn `6/6` (`0` false positive), L0–L4 không cache `64/64`, student bundle sạch `42/42`.
5. **Hiệu năng tất định & Wall-Clock (Cycle 4):** Công việc tất định & bộ nhớ `tracemalloc` đạt `PASSED`; đánh giá wall-clock ghi nhận trung thực **`RUNTIME_NON_INFERIORITY_INCONCLUSIVE`** do CPU Windows `13.0%` và `docker_daemon_available=False` (không can thiệp SS1 Phase 9).
6. **Kiểm định toàn hệ thống (Cycle 5):** Historical freeze `11/11` (`rc=0`), Cache Identity `166` (`rc=0`), Docs IA (`rc=0`), CSISV Gates (`rc=0`), Full Geometry Suite `14049 passed, 6 skipped, 14 deselected, 13 xfailed, 2 warnings in 1320.15s (0:22:00)` (`0 failed, 0 errors`, `11` Candidate-166 deselections).

Chi tiết bảng công bố khoa học và 9 ví dụ định tính xem tại [`PUBLICATION_EVIDENCE_PACKAGE.md`](PUBLICATION_EVIDENCE_PACKAGE.md).
