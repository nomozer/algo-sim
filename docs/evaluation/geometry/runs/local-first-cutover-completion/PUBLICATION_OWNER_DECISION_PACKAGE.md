# PUBLICATION OWNER DECISION PACKAGE (`Phase M — check_publication_safety.py`)

- **Run:** `local-first-cutover-completion`
- **Công cụ kiểm chứng:** [`backend/scripts/check_publication_safety.py`](file:///D:/Documents/projects/algo-sim/.superpowers/worktrees/simulation-intent-slm-recovery/backend/scripts/check_publication_safety.py) (`0` lượt gọi model)
- **Kho ngoại lệ hiện hành:** [`docs/evaluation/geometry/runs/publication-safety-remediation/publication_exceptions.json`](file:///D:/Documents/projects/algo-sim/.superpowers/worktrees/simulation-intent-slm-recovery/docs/evaluation/geometry/runs/publication-safety-remediation/publication_exceptions.json) (**53** mục đã đăng ký)
- **Nguyên tắc:** Tài liệu này KHÔNG ghi thay quyết định phê duyệt của Owner vào `publication_exceptions.json`, KHÔNG rewrite lịch sử Git, và KHÔNG in nội dung dòng/credential thô.

---

## 1. Kết Quả Quét Cổng Xuất Bản (`check_publication_safety.py`)

| Phạm vi quét | Số đối tượng / commit | Vi phạm | Đã có pending exception | Chưa miễn trừ | Phán quyết |
|---|---:|---:|---:|---:|---|
| `--head` (`HEAD = 0ce3514a3`) | `35,214` blobs | **336** | `336` | **0** | `BLOCKED` |
| `--range origin/main..HEAD` | `1,394` blobs, `132` commit messages | **241** | `240` | **1** (`run_linux_arm.sh` blob `32ee88c2...`) | `BLOCKED` |
| `--range 4154fbff1..HEAD` | `124` blobs, `22` commit messages | **0** | `0` | **0** | `PASS` |
| **Thay đổi mới của `local-first-cutover-completion` (Session 1)** | Mọi file sửa & file mới trên WT3 | **0** | `0` | **0** | **CLEAN** |

**Kết luận phạm vi:** Toàn bộ công việc từ commit `4154fbff1` đến `HEAD` cũng như toàn bộ thay đổi mới của Candidate `local-first-cutover-completion` có **0 vi phạm**. Trạng thái `BLOCKED` trên `--head` và `--range origin/main..HEAD` hoàn toàn xuất phát từ các blob lịch sử / legacy từ trước.

---

## 2. Phân Loại Toàn Bộ `53` Mục Trong `publication_exceptions.json` + Blob Chưa Miễn Trừ

### A. Đã Được Owner Phê Duyệt Trước (`14 / 53`)
- `RAW_PYTHON_TRACEBACK_IN_LOG` (`PY_TRACEBACK`, `already_public_on_origin_main = false`): **2** mục
- `SYNTHETIC_TEST_VECTOR_OR_PLACEHOLDER` (`GOOGLE_API_KEY`, `already_public_on_origin_main = false`): **1** mục
- `SYNTHETIC_TEST_VECTOR_OR_PLACEHOLDER` (`HARDCODED_PASSWORD`, `already_public_on_origin_main = false`): **11** mục

### B. Cần Quyết Định Của Owner (`39 / 53` `PENDING_OWNER_DECISION` + `1` Blob Lịch Sử Chưa Miễn Trừ)

| Nhóm phân loại | Luật kích hoạt | Số lượng | Đã công khai trên `origin/main`? | Phạm vi & Đường dẫn tiêu biểu | Khuyến nghị an toàn cho Owner |
|---|---|---:|---|---|---|
| **B1. `SYNTHETIC_TEST_CREDENTIAL` / `SAFE_PLACEHOLDER`** | `SECRET_ASSIGNMENT` (1), `HARDCODED_PASSWORD` (2), `GOOGLE_API_KEY` (5), `BEARER_TOKEN` (2) | **10** | **Có (`true`, 10/10)** | `LEGACY_TIP_AND_HISTORY`: `backend/.env.example`, `backend/tests/conftest_classroom.py`, `backend/tests/test_auth_api.py`, `backend/tests/test_dev_backend_launcher.py`, `backend/tests/test_curved_acceptance_manifest.py`, `backend/tests/geometry/test_{docs_information_architecture,multicase_benchmark,structured_relation_analyze_live_runner,structured_relation_revalidation}.py`, `docs/evaluation/geometry/photo-problem-to-scene/docker-backend-dev-auto-refresh/SECRET_SCAN.json` | Đều là vector test giả lập / placeholder đã nằm trên `origin/main`; Owner có thể duyệt ngoại lệ theo đúng `(path, blob, sha256)` hoặc thay dần mẫu chuỗi ở tip sau merge |
| **B2. `RAW_PYTHON_TRACEBACK_IN_LOG` (đã công khai trên `origin/main`)** | `PY_TRACEBACK` | **16** | **Có (`true`, 16/16)** | `LEGACY_TIP_AND_HISTORY`: log chạy kiểm thử cũ (`classroom-band-fit`, `cuboid-final-review`, `exact-dimensions`, `regular-square-pyramid-w01/w03`, `regular-triangular-pyramid-w01`, `shared-ask-grammar-safety`, `w15`–`w20`) | Đã công khai trên `origin/main`; Owner xem xét duyệt ngoại lệ lịch sử cho đúng 16 blob này |
| **B3. `RAW_PYTHON_TRACEBACK_IN_LOG` (chỉ có trong nhánh / `already_public=false`)** | `PY_TRACEBACK` | **13** | **Không (`false`, 13/13)** | `HISTORY_ONLY`: `backend-hybrid-contract-unification/.../geometry-dir-first-run-before-fixes.log` (1), `optimized-engine-final-runtime-closure/e2e/candidate-98072b993/.../stderr.log` (9), `full_t3_7f2291fc7*.log` (2), `optimized-engine-production-hardening/receipts/full_t3_176c70cda.log` (1) | Chỉ chứa stack trace Python trong lịch sử nhánh; Owner có thể duyệt ngoại lệ lịch sử **HOẶC** chọn squash/prune lịch sử trước push |
| **B4. Blob lịch sử chưa có entry trong `publication_exceptions.json`** | `HARDCODED_PASSWORD` (line 16) | **1** | **Không (`false`)** | `HISTORY_ONLY` trong `origin/main..HEAD`: `docs/evaluation/geometry/runs/production-runtime-default-cutover/tools/run_linux_arm.sh` (`blob=32ee88c2b545aeaba570c755d04ff690fa432d96`, phân loại bộ lọc: `has_placeholder=True`, không còn trên `HEAD`) | Vì tệp này **không còn trong cây `HEAD`**, `check_publication_safety.py --head` không bị vướng; chỉ `--range origin/main..HEAD` báo vi phạm lịch sử. Owner quyết định: (1) thêm mục miễn trừ cho `blob=32ee88c2b545aeaba570c755d04ff690fa432d96` nếu chỉ là placeholder dev, hoặc (2) tách sạch lịch sử trước khi push nhánh |

---

## 3. Hành Động Tiếp Theo Cho Owner Trước Khi Push / Phát Hành

1. **Không có việc chặn mới từ Candidate 162 -> `local-first-cutover-completion`:** mọi file mới/sửa đều sạch (`0` vi phạm).
2. **Nếu muốn push nguyên lịch sử nhánh `feat/axo-coordinated-hybrid-integration`:** Owner trực tiếp kiểm tra 39 mục `PENDING_OWNER_DECISION` và blob `32ee88c2b545aeaba570c755d04ff690fa432d96` trong `publication_exceptions.json`, rồi tự tay cập nhật trường `owner_decision` đối với các mục hợp lệ (không agent nào được phép ghi thay).
3. **Nếu muốn lịch sử gọn hơn trước phát hành public:** Dùng squash merge / lọc lịch sử theo phê duyệt tường minh của Owner (sau khi hoàn tất mọi kiểm chứng) thay cho push các commit `HISTORY_ONLY` chứa traceback.
