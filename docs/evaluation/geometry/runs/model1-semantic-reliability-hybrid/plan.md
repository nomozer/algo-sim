# Kế Hoạch Thực Thi — Model 1 Phase 11: Semantic Reliability and Hybrid Qualification

- **Run ID:** `model1-semantic-reliability-hybrid`
- **Nhánh SS1:** `feat/model1-development-optimization`
- **Commit nền:** `1d2fed64134657784fe10b980df32b023d7f654a`
- **Runtime mặc định (giữ nguyên):** `AxoV10-R + P8-S` (`compact_tuple_v10`, `active_model.json` bất biến)
- **Baseline thử nghiệm (được Owner phê duyệt cho Phase 11):** `P10-M1-r2-full` (`AxoP10R2Full-Q4_K_M.gguf`, `compact_clause_refs_v2`)
- **Snapshot SS2 chuẩn đối chứng:** `fc9a4bf66211437ebc23011ffb1b673ae6703a6b` (chỉ đọc)
- **Ngân sách external AI:** `0` (`ALLOW_LIVE_AI=0`)

## Lộ Trình Thực Thi (Workstreams A → J)

1. **Workstream A (Audit & Same-83 Causal Check):**
   - Kiểm chứng toàn bộ SHA-256 artifact/dataset/model/archive Phase 10, đối chiếu sai khác SHA archive SS2 trong `SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md` vs `SS2_COMPATIBILITY_REPLAY.json` (không sửa file lịch sử Phase 10).
   - Chạy đối chứng nhỏ Same-83 `r1` theo đúng giao thức Phase 10 (`epochs=4, lr=1.5e-4, seed=20261206`, chọn checkpoint theo free-running FP32) để tách rạch ròi tác động của wire `r2` khỏi siêu tham số huấn luyện.
2. **Workstream B (Hybrid Pipeline Reliability — ưu tiên cao nhất):**
   - Tích hợp `compact_clause_refs_v2` theo cơ chế opt-in sạch vào `route_text_input_local_slm` và `run_local_slm_extraction` (giữ nguyên 100% hành vi mặc định `AxoV10-R + P8-S` và cache keys `v9`/`v10`).
   - Bảo toàn Local Parser (`route_text_input`, `try_lower_curved_or_hosted_sphere_locally`, `v4` normalizer) cho các ca xác định, chỉ leo thang sang Model 1 `r2` khi parser không giải được hoặc khi dữ kiện ngoài phạm vi parser; không hợp nhất payload mâu thuẫn, không hạ thấp Source Gate.
   - Chạy paired trace trên 69 ca Phase 10 (tái phân loại `EXPOSED_DIAGNOSTIC_DEVELOPMENT`) so sánh `Local Parser`, `P8-S Hybrid`, `P10 Model 1 Isolated`, `P10 Hybrid (old harness)`, `P11-Hybrid-Prod` và `Oracle Union`.
3. **Workstream C (Phân tích lỗi ngữ nghĩa & siết chặt GBNF `r2` xác định):**
   - Phân tích 28/69 lỗi holdout Phase 10 và các ca sụt giảm FP32→Q4 trên `val40`.
   - Siết chặt `build_grammar(..., wire_version="v2")` trong `local_clause_refs_wire.py` (ràng buộc `solid_id`, arity `seg-arr`/`plane-arr`/`poly-arr`, nhãn `Label` cho `subject_ref`, enum `MISSING_ROLES` / `CANDIDATE_RELATIONS`) và kiểm chứng với live `llama-server` + 100% nhãn vàng `r2`.
4. **Workstream D & E (Mở rộng dữ liệu có mục tiêu & Khóa holdout Phase 11 mới):**
   - Mở rộng tập train `r2` theo failure attribution (paraphrase & đảo thứ tự mệnh đề, khối cong chiều cao trước bán kính, `axial_section` cong đã kiểm chứng kernel, `missing_dimension` & minimal pairs, hard negatives, mục tiêu tổ hợp nhiều câu hỏi).
   - Tạo và kiểm tra chồng lấn (exact, normalized, skeleton, semantic, historical) và khóa `inputs/phase11-internal-holdout.lock.json` + `inputs/phase11-acceptance-criteria.json` TRƯỚC khi huấn luyện.
5. **Workstream F (Controlled Fine-Tuning & Quantization Diagnosis):**
   - Huấn luyện có kiểm soát (tối đa 2 run, chọn theo free-running FP32 validation), đối chứng FP32 vs `Q4_K_M` vs `Q5_K_M` (kèm GBNF). Lưu nháp merge FP16 trên `C:\tmp\p11-scratch` và xóa ngay sau quantize để giữ `D: >= 10 GiB`.
6. **Workstream G, H, I, J (Qualification, SS2 Replay, Linux 4c/4g, Adjudication & Commit):**
   - Đánh giá Isolated + Hybrid trên holdout Phase 11 đã khóa + IP3-41 + regression suites được phép + pytest.
   - Replay chỉ-đọc trên snapshot SS2 `fc9a4bf662` + cập nhật `C1–C5` và fixture `MISSING_GOAL`.
   - Kiểm chuẩn Docker Linux `4 vCPU / 4 GiB / --network none` (`P8-S` vs `P10 r2` vs `P11`).
   - Kết luận ứng viên (dừng tại `OWNER_REVIEW`), hoàn thiện `MODEL1_PHASE11_REPORT.md` (trả lời đủ 20 câu §16), `run.json`, `CODE_INDEX.md`, `EVIDENCE_INDEX.md`, kiểm tra an toàn & commit trên nhánh SS1.
