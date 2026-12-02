# SESSION 2 CONTRACT & INTEGRATION HANDOFF

- **Run:** `local-first-cutover-completion`
- **Session 1 Branch / Worktree:** `feat/axo-coordinated-hybrid-integration` · WT3 (`D:\Documents\projects\algo-sim\.superpowers\worktrees\simulation-intent-slm-recovery`, base `HEAD = 0ce3514a3`)
- **Session 2 Sibling Worktree (chưa chạm tới):** `feat/geometry-capability-expansion` · `D:\Documents\projects\algo-sim\.superpowers\worktrees\dynamic-construction-planner-model2` (base `HEAD = acd618e49`)

---

## 1. Xác Nhận Không Chồng Lấn Phạm Vi Tệp (File Ownership Boundary)

Trong toàn bộ phiên `local-first-cutover-completion`, Session 1 **chỉ sửa / thêm** các tệp thuộc quyền sở hữu của Session 1 và tuyệt đối không chỉnh sửa tệp nào thuộc Session 2:

| Phân khu | Tệp Session 1 (đã sửa / thêm mới) | Tệp Session 2 (GIỮ NGUYÊN 100%, 0 sửa đổi) |
|---|---|---|
| **Trích xuất & Hạ bậc** | `backend/app/ai/typed_fact_next_extraction.py` · `backend/app/ai/local_curved_sphere_lowering.py` · `backend/app/ai/adaptive_input_router.py` · `backend/app/ai/hybrid_offline.py` | `backend/app/ai/local_geometry_parser.py` |
| **Đặc tả & Hạt nhân hình học** | *(không sửa `typed_fact_next.py` hay `GOAL_TARGET_ALTERNATIVES`)* | `backend/app/simulation/geometry_functions/registry.py` |
| **Dynamic Construction & Model 2** | *(chỉ đọc để trích trace khoa học & đóng gói vòng đời artifact)* | `backend/app/simulation/construction/{answer_equivalence,bridge,graph,integration,objects,operators,planner,policy,presentation_adapter,state,verifier}.py` |
| **Tài liệu & Chỉ mục** | `docs/evaluation/geometry/runs/local-first-cutover-completion/*` | `docs/CODE_INDEX.md` |
| **Tooling & Kiểm thử** | `backend/cache_identity.lock.json` · `backend/scripts/{manage_model_artifacts,verify_linux_model_provisioning,extract_construction_scientific_traces,build_local_first_acceptance_manifest}.py` · `backend/tests/geometry/{test_local_first_cutover_completion,test_model_artifact_management}.py` | Toàn bộ test thuộc `feat/geometry-capability-expansion` |

---

## 2. Hợp Đồng Giao Tiếp Kỹ Thuật Giữa Hai Phiên

1. **Hợp đồng `TypedFactNext /2` và Bridge `/2` giữ nguyên đóng băng:**
   - `GOAL_TARGET_ALTERNATIVES` tại `typed_fact_next.py` và `CURVED_NAME_PATTERN` / `CIRCUMSCRIBED_NAME_PATTERN` tại `registry.py` **không đổi**.
   - Các hàm đích toàn khối cong (`radius`, `lateral_area`, `area` cho nón/trụ/cầu và mặt cầu ngoại/nội tiếp) sử dụng đích chuẩn `target=["solid=<solid_id>"]`.
2. **Hợp đồng Hạ bậc cục bộ (`local-curved-sphere-lowering/1`):**
   - Chạy như tầng phụ trợ bên trong `adaptive_input_router.route_text_input` khi `local_geometry_parser.py` trả `LOCAL_PARSE_PARTIAL` hoặc `LOCAL_PARSE_UNSUPPORTED` (và không phải `GATE_OUT_OF_SCOPE`), phát ra `LocalParseResult` hợp chuẩn `typed-fact-next/2` đã qua `parse_typed_fact_next_v2`.
   - Khi Session 2 mở rộng `local_geometry_parser.py` hoặc `registry.py`, `route_text_input` sẽ tự động ưu tiên kết quả `LOCAL_PARSE_COMPLETE` của parser trước khi gọi `try_lower_curved_or_hosted_sphere_locally` ⇒ không xung đột merge.
3. **Hợp đồng Vòng Đời Artifact Model 1 & Model 2 (`UNIFIED_MODEL_ARTIFACT_MANIFEST.json`):**
   - `manage_model_artifacts.py` quản lý kiểm kê, SHA-256, backup/restore/rollback thống nhất cho Model 1 (`Qwen3-0.6B-AxoV9-Q4_K_M.gguf` + `AxoV7`) và Model 2 (`axo-construction-policy-v3_s1.json` + V1–V4).
   - Mọi thay đổi trọng số hoặc chính sách mới của Model 2 sau khi merge Session 2 cần cập nhật `operator_contract_hash()` và ghim lại SHA-256 qua `scripts/lock_cache_identity.py`.
4. **Thứ tự tích hợp đề xuất sau khi nghiệm thu Phase K/L/N:**
   1. Hoàn tất cổng live Phase K & `Final Full T3` của Session 1 (`local-first-cutover-completion`) và đóng băng candidate mới.
   2. Merge Session 1 trước hoặc rebase Session 2 lên Session 1; chạy lại `pytest` toàn bộ `tests/geometry/` và `scripts/lock_cache_identity.py --verify`.
