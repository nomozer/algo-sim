# FINAL INTEGRATION REPORT — AXO COORDINATED INTEGRATION & CANDIDATE 159

**Wave:** `AXO_COORDINATED_INTEGRATION_CANDIDATE159` · **Nhánh:** `feat/axo-coordinated-hybrid-integration` · **Ngày:** `2026-11-27`  
**Candidate:** `CACHE_VERSION = "159"` · `product_commit_sha = eef3e4cba9c30069712b37fb1bcd006602d7df0c` · `freeze_commit_sha = 52c4497d9bf8b7207be29dda8e133c97fa40977e` (`142` file, `tree_hash = 1991bcc08b9b8d99edc071bb573de80e8549c641b2ad5028526e00c814dc15bb`)  
**Giới hạn ngân sách & an toàn:** `ALLOW_LIVE_AI = 0`, `external_ai_calls = 0`; giữ nguyên mặc định `HYBRID_ROUTE_MODE = "live"`, `AXO_DYNAMIC_CONSTRUCTION_MODE = "off"`, `AXO_MODEL2_ADVISOR_MODE = "off"`.

---

## 1. Tổng hợp Phán quyết Chính thức

### 1.1. Phán quyết Readiness (§16)
| Quyết định | Trạng thái | Phân loại |
|---|---|---|
| `MODEL1_ENGINEERING_READINESS` | **`PASS`** | Sẵn sàng về kỹ thuật & tích hợp mã nguồn (`5d72eb968`, P1–P3); chưa nghiệm thu thay Gemini |
| `SESSION2_ENGINEERING_READINESS` | **`PASS`** | Gói dựng hình động `/2` (`R1+O2`) & E2E xác minh đầy đủ |
| `DYNAMIC_CONSTRUCTION_READINESS` | **`EXPERIMENTAL`** | Đạt kiểm định chức năng/an toàn sau cờ `AXO_DYNAMIC_CONSTRUCTION_MODE="off"`; giữ opt-in chưa bật mặc định |
| `MODEL2_ADOPTION_READINESS` | **`EXPERIMENTAL`** | `M0`/`M5` tất định vượt trội; `Needle 3` & `Policy V3` giữ tùy chọn thử nghiệm (`MODEL2_MARGINAL_GAIN_VERIFIED = FAIL`) |
| `COORDINATED_INTEGRATION_READINESS` | **`PASS`** | Đã hợp nhất Session 1 + Session 2 + P1–P4 sạch trên `feat/axo-coordinated-hybrid-integration` |
| `CANDIDATE_FREEZE_READINESS` | **`PASS`** | Đã khóa `CACHE_VERSION = "159"`, freeze `EVALUATION_CANDIDATE.json` sạch, `--verify` & `--verify-historical` PASS, 0 sửa file niêm phong |
| `MAIN_MERGE_READINESS` | **`BLOCKED`** | Mã nguồn & kiểm thử trên nhánh chờ Chủ sở hữu xem xét kết quả Full T3 cuối và phê duyệt lệnh merge tường minh |
| `PRODUCTION_REPLACEMENT_READINESS` | **`FAIL`** / **`BLOCKED`** | **`NO-GO` thay thế Gemini hay đổi mặc định**: thiếu tập mù độc lập (`BLOCKED_MISSING_INDEPENDENT_DATASET`), chưa đối chứng live (`BLOCKED_LIVE_COMPARISON_APPROVAL`), chưa đo phần cứng yếu/Linux |

### 1.2. Phán quyết Session 2 (§5.5)
- `DYNAMIC_PLANNER_VERIFIED`: **`PASS`**
- `NOVEL_CONSTRUCTION_VERIFIED`: **`PASS`**
- `CONSTRUCTION_PROOF_INTEGRITY`: **`PASS`**
- `PEDAGOGICAL_STEP_GENERATION_VERIFIED`: **`PASS`**
- `MODEL2_REAL_INFERENCE_VERIFIED`: **`PASS`**
- `MODEL2_MARGINAL_GAIN_VERIFIED`: **`FAIL`**
- `SCENE3D_CONTINUITY_VERIFIED`: **`PASS`**
- `SESSION2_INTEGRATION_READINESS`: **`PASS`**

**Authoritative Full T3 Gate (`ALLOW_LIVE_AI=0` trên cây sạch Candidate 159 `acfac1b1f`):** **`FULL_PRODUCT_GATE_PASS`** (`1674.7s`: Backend pytest **`15,381 passed, 8 skipped, 9 deselected, 12 xfailed, 0 failed`**; Frontend Vitest **`190/190` files / `2,306/2,306` tests `PASS`**; Build `tsc -b && vite build` `PASS`; Demo replay `5/5 + 1/1` `PASS`; Crash surface `6/6` `PASS`). *(Lưu ý an toàn xuất bản lịch sử: `0` vi phạm trong các commit Session 1 / P1–P4 / Candidate 159; `check_publication_safety --range 08b40cc3c..HEAD` báo `20` dòng `PY_TRACEBACK` nằm trong tệp log lịch sử Session 2 `optimized-engine-production-hardening/receipts/full_t3_176c70cda.log` chờ Chủ sở hữu quyết định trước khi push.)*

---

## 2. Trả lời đầy đủ 20 Câu hỏi Phán quyết (§16)

1. **Sai lệch Model 1 giữa 56/58 và 57/58 đã được giải thích chưa?**  
   Đã giải thích và khép dứt điểm (`MODEL1_EVIDENCE_RECONCILIATION.json`): `56/58` đo trích xuất SLM cô lập `AxoV9`, còn `57/58` là hệ thống kết hợp (`normalizer + parser + AxoV9`); ca `C10` (thể tích lập phương từ đường chéo khối) nay đã được tổng quát hóa bằng P3 (`cbb6c6840`). Lỗi `POST_SHUTDOWN_METADATA_SERIALIZATION_BUG` cũng đã đóng qua `loaded_model_identity()` (`5d72eb968`).
2. **Model 1 hiện có đủ điều kiện tích hợp kỹ thuật chưa?**  
   **Đủ điều kiện tích hợp kỹ thuật (`PASS`)**, không đủ điều kiện thay Gemini (`LOCAL_TEXT_MODEL1_VERIFIED = false`).
3. **Session 2 có thực sự tạo phép dựng động không?**  
   **Có (`DYNAMIC_PLANNER_VERIFIED = PASS`, `NOVEL_CONSTRUCTION_VERIFIED = PASS`).** Best-first planner `/2` (`R1+O2`) tự tổ hợp `23` toán tử theo mục tiêu và kiểm định độc lập `L0–L4`, không phát lại chuỗi tĩnh.
4. **Model 2 có thực hiện inference thật không?**  
   **Có (`MODEL2_REAL_INFERENCE_VERIFIED = PASS`).** Xác minh chạy thật trên `needle3.cact` (`c9d915ec…`) qua Cactus 4.2.6 và `Policy V3` (`e3a7f42a…`) với 0 mock.
5. **Needle 3 mang lại lợi ích nào so với thuật toán tất định?**  
   **Không mang lại lợi ích ròng hiện tại (`MODEL2_MARGINAL_GAIN_VERIFIED = FAIL`).** Trên bộ đối chứng `MODEL2_ABLATION_RESULTS.json`, cả `M0`/`M5`/`Needle 3`/`Policy V3` đều đạt cùng tỷ lệ hợp lệ `10/11` (`0.9091`) và `1.0` chính xác đáp án, nhưng `Needle 3` chậm hơn (`p50 = 870.17 ms` vs `27.734 ms` ở `M5` / `30.924 ms` ở `M0`) và tốn thêm `4.11 MiB` RSS worker.
6. **Model 2 có nên giữ lại trong kiến trúc không?**  
   **Chỉ giữ ở trạng thái `EXPERIMENTAL` (mặc định `"off"`).** Bộ chọn mặc định khuyến nghị khi bật dựng hình động là thuật toán tất định `M0`/`M5`.
7. **Cả hai mô hình có ảnh hưởng đến tính chính xác toán học không?**  
   **Không (`Answer Invariance = True`, `15/15` kiểm định chéo PASS).** Toàn bộ kết quả phải qua `Source Gate`, `Exact Kernel /24`, `L0–L4`, và `answers_agree()`.
8. **Shared contracts nào đã được tích hợp?**  
   Tất cả **`P1`, `P2`, `P3`, và `P4`** đã tích hợp và commit đầy đủ trên `feat/axo-coordinated-hybrid-integration` (`SHARED_CONTRACT_CLOSURE_REPORT.md`). `5` toán tử mở rộng `/33` tiếp tục giữ dạng wrapper an toàn trong `operators.py`.
9. **C10 đã được giải quyết tổng quát chưa?**  
   **Rồi (`cbb6c6840`).** Đã tổng quát hóa dẫn xuất cạnh hình lập phương từ cả đường chéo khối (`d = a√3`) và đường chéo mặt (`df = a√2`) cùng chứng chỉ trong `Planner /26` + `Kernel /24`, vượt qua `9/9` kiểm thử `test_cube_from_diagonal.py`.
10. **Gemini L4/L5 còn blocker nào?**  
    Cơ chế ghi chẩn đoán cấu trúc wire `P2` (`c03c0086d`) đã tích hợp sạch và an toàn bí mật offline, nhưng chụp mẫu wire live từ Gemini vẫn **`BLOCKED_LIVE_CAPTURE_APPROVAL`** vì môi trường hiện tại chạy với `ALLOW_LIVE_AI=0`.
11. **Cache identity và semantic fingerprint có nhất quán không?**  
    **Có.** `P1` (`af9ab7be4`) đưa `compute_model1_semantic_fingerprint(force_recompute=True)` (`9074c5ba…`) và `dynamic_construction_surface` (`c1075aaf…`) vào `runtime_identity.py`; `lock_cache_identity.py --verify` khớp `CACHE_VERSION = "159"` (`5de9df7937cab1f2…`).
12. **Candidate mới đã được freeze hợp lệ chưa?**  
    **Rồi (`CANDIDATE_FREEZE_READINESS = PASS`).** `EVALUATION_CANDIDATE.json` đóng băng ở trạng thái cây sạch (`cay_lam_viec_sach = true`, `142` file, `1991bcc08b9b8d99…`, `freeze_evaluation_candidate.py --verify` & `--verify-historical` đều `PASS`, `3` template C21 đang `PENDING` được cập nhật sạch, `0` file niêm phong bị sửa).
13. **Full T3 đã PASS thực sự chưa?**  
    **ĐÃ PASS THỰC SỰ (`FULL_PRODUCT_GATE_PASS`, `exit 0`, `1674.7s` trên cây sạch Candidate 159 `acfac1b1f`, `ALLOW_LIVE_AI=0`):** `15,381 passed, 0 failed` pytest backend · `190/190` files (`2,306/2,306`) Vitest frontend · `tsc -b && vite build` `PASS` · Demo replay `5/5 + 1/1` · Crash surface `6/6` · `--verify` & `--verify-historical` & `lock_cache_identity --verify` `PASS` (`FULL_T3_REGRESSION_RECEIPTS.json`). *(Ghi nhận thêm `20` dòng `PY_TRACEBACK` trong log lịch sử Session 2 `optimized-engine-production-hardening/receipts/full_t3_176c70cda.log` trên dải `08b40cc3c..HEAD` cần Chủ sở hữu xử lý/miễn trừ trước khi push.)*
14. **Độ trễ và RAM của kiến trúc tích hợp là bao nhiêu?**  
    Dual-resident working set **`1,020.34 MiB`** (`peak = 1,020.79 MiB`: Python `114.66` + `llama-server` `901.59` + `Needle 3` `4.09`). Tích hợp đầy đủ `first_scene p50 = 3,537.598 ms`, E2E `p50 = 5,384.043 ms`; parser tất định thuần `27.96 ms`; burst `c=7` từ chối an toàn `3×503 LOCAL_SLM_BUSY`, `0×504`, `c=4 max = 29,993.043 ms < 30s` (`INTEGRATED_PERFORMANCE_PROFILE.json`).
15. **Có đủ bằng chứng trên thiết bị yếu chưa?**  
    **Chưa (`PHYSICAL_LOW_END_4_8_GIB = PHYSICAL_LOW_END_NOT_MEASURED`, `PHYSICAL_LINUX_CONTAINER = PHYSICAL_LINUX_NOT_MEASURED`).**
16. **Model 1 đã được nghiệm thu độc lập chưa?**  
    **Chưa (`BLOCKED_MISSING_INDEPENDENT_DATASET`, `LOCAL_TEXT_MODEL1_VERIFIED = false`).**
17. **Dynamic Planner và Model 2 có đủ điều kiện kích hoạt không?**  
    Dynamic Planner đạt độ tin cậy kỹ thuật ở mức **`EXPERIMENTAL`** (`AXO_DYNAMIC_CONSTRUCTION_MODE="off"` trên production); Model 2 (`Needle 3` / `Policy V3`) **`EXPERIMENTAL`** (`off` mặc định, chưa có lợi ích ròng so với `M0`/`M5`).
18. **Có đủ điều kiện merge main không?**  
    Về kỹ thuật: sẵn sàng review trên nhánh tích hợp sau khi Full T3 PASS. Về quản trị: **`MAIN_MERGE_READINESS = BLOCKED`** cho tới khi Chủ sở hữu trực tiếp rà soát và phê duyệt merge.
19. **Có đủ điều kiện thay Gemini không?**  
    **Không (`FULL_GEMINI_ROLE_REPLACEMENT_VERIFIED = false`, `PRODUCTION_REPLACEMENT_READINESS = FAIL`).** Còn thiếu bộ đề mù độc lập, đối chứng live Gemini (`BLOCKED_LIVE_COMPARISON_APPROVAL`), kiểm định phần cứng yếu/Linux, và năng lực đa phương thức (ảnh/OCR).
20. **Những thao tác nào cần chủ sở hữu phê duyệt tiếp theo?**  
    (a) Xem xét biên nhận Candidate 159 & Full T3 và phê duyệt merge nhánh vào `main`; (b) Cung cấp tập kiểm định độc lập (`N=120–160`) và chốt ngưỡng Go/No-Go; (c) Phê duyệt ngân sách `ALLOW_LIVE_AI=1` để đo đối chứng Gemini + L4/L5 capture bounded; (d) Cho phép thử nghiệm thiết bị yếu 4–8 GiB / Linux container; (e) Quyết định riêng cho `3` template C21 đang `PENDING_OWNER_DECISION`.
