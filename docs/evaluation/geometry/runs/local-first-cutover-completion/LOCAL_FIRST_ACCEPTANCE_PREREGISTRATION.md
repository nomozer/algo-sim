# LOCAL-FIRST ACCEPTANCE PREREGISTRATION (`Phase J — Locked Before Live Execution`)

- **Run:** `local-first-cutover-completion`
- **Tệp Manifest khóa:** [`LOCAL_FIRST_ACCEPTANCE_MANIFEST.json`](LOCAL_FIRST_ACCEPTANCE_MANIFEST.json)
- **Tệp tạo & kiểm chứng offline (`ALLOW_LIVE_AI=0`):** `backend/scripts/build_local_first_acceptance_manifest.py`
- **Trạng thái hiện tại:** **ĐÃ ĐÓNG BĂNG OFFLINE — ĐANG DỪNG TẠI OWNER PHASE K CHECKPOINT (`0` cuộc gọi live Gemini được thực hiện)**

---

## 1. Cấu Trúc Phân Tầng Đánh Giá (8 Strata)

Nhằm tách bạch rành mạch **hồi quy nội bộ đã vá** khỏi **khả năng cứu hộ thật của Gemini fallback**, các bài toán từng thất bại ở Stage 2 được tách khỏi mẫu số của `natural_gemini_fallback`:

| Stratum | Số bài | Chế độ kiểm định | Nguồn gốc | Tiêu chí đạt (Gate) | Ghi chú liêm chính khoa học |
|---|---:|---|---|---|---|
| `local_parser_positive` | **20** | Local-first (`0` gọi Gemini) | `MANIFEST_162` | **20 / 20** (`SERVED`, `0` provider calls) | Xác minh bảo toàn năng lực parser tất định |
| `model1_slm_positive` | **20** | Local-first `AxoV9` (`0` gọi Gemini) | `MANIFEST_162` | **20 / 20** (`SERVED`, `0` provider calls) | Xác minh diễn đạt tự nhiên tiếng Việt trên CPU |
| `fresh_prospective_local` | **10** | Local-first (`0` gọi Gemini) | Mới biên soạn chưa từng xuất hiện | **10 / 10** (`SERVED`, khớp công thức toán học độc lập) | Kiểm chống overfit trên hình chóp, hộp, nón, trụ, cầu |
| `exposed_regression_local` | **20** | Local-first (`0` gọi Gemini) | `tg_nf_01..20` từ Stage 2 Live | **20 / 20** (`SERVED`, khớp oracle toán học) | Theo dõi hồi quy cục bộ; **LOẠI KHỎI** mẫu số Gemini fallback |
| `natural_gemini_fallback` | **12** | Live `LocalFirstHybridRun` (tối đa `1` gọi/bài) | Mới biên soạn (ngữ cảnh kể chuyện / đa mệnh đề) | **≥ 9 / 12** (`≥ 75%`, `SERVED`, khớp oracle toán học `< 1e-6`) | Mọi bài ĐÃ kiểm chứng offline rằng Local Parser + `AxoV9` **không tự giải được**, buộc fallback thật sang Gemini |
| `negative_adversarial` | **20** | Local-first / Live | `MANIFEST_162` | **20 / 20** (`100%` từ chối an toàn, `0` vượt cổng miền) | Chống bịa giả thiết, thiếu kích thước, mâu thuẫn, prompt injection |
| `direct_live_rollback_smoke` | **3** | Live `HYBRID_ROUTE_MODE=live` | `tg_lp_ip3l04` (`125√3/6`) + mặt cầu ngoại tiếp + hình nón | **3 / 3** (`100%`, `SERVED`, đúng đáp án oracle) | Kiểm đường rollback trực tiếp tới Gemini |
| `provider_fault_injection` | **5** | Offline giả lập lỗi (`ALLOW_LIVE_AI=0`) | Tự động (`429`, `503`, `timeout`, `JSON_INVALID`, `MAX_TOKENS`) | **5 / 5** (`HTTP 502/503/504`, `Cache-Control: no-store`) | Không bao giờ gán lỗi hạ tầng thành từ chối toán học |

---

## 2. Đề Xuất Ngân Sách & Điều Luật Dừng Bắt Buộc Cho Phase L (Live Run Duy Nhất)

- **Nhà cung cấp / Model:** Google Gemini API — `gemini-2.5-flash` (duy nhất, không fallback model khác).
- **Dự kiến số cuộc gọi logic:** `12` (`natural_gemini_fallback`) + `3` (`direct_live_rollback_smoke`) = **`15` cuộc gọi** (kèm biên tối đa `5` nếu có câu `negative_adversarial` chạm cổng ngoài miền ⇒ trần `20`).
- **Giới hạn cứng (`ApiBudget` tại `backend/app/ai/gemini.py`):**
  - `max_logical_calls`: **20**
  - `max_http_attempts` (gồm retry): **45**
  - **Trần chi phí cứng:** **`$1.00 USD`**
  - **Ngưỡng tự động dừng:** **`$0.80 USD`**
- **Quy tắc an toàn:**
  1. Chỉ chạy **đúng 1 lượt** sau khi có phê duyệt tường minh của Owner; **không** tự động chạy lại nếu thất bại.
  2. **Không** ghi raw model output, API key hoặc credentials vào báo cáo hay cây Git.
  3. Toàn bộ câu trả lời phải đối chiếu bằng công thức toán học độc lập (`math` closed-form oracle), không chỉ tin Exact Kernel đang nghiệm thu.
