# Owner Security Decision Package — Candidate 165 Publication Closure

- **Generated (UTC):** `2026-12-01T11:54:53Z`
- **WT3 HEAD (`feat/axo-coordinated-hybrid-integration`):** `a52dbc20c2d980ae4e91206166cb301bf1c765c3`
- **Verdict:** **`PUBLICATION_READY = BLOCKED`** (zero raw credentials printed; zero agent auto-approvals).

---

## 1. Mục đã có approval hợp lệ và đã được đồng bộ từ `origin/main` (`07c7a705c`)

- Đã đối chiếu và đồng bộ chính xác **`17` mục** khớp `100%` `(path, blob, sha256, bytes, rules, scope)` từ `origin/main` commit `07c7a705c` (`operational-activation-execution Decision 3`, 2026-12-01):
  - `1` synthetic scan artifact: `PUB-025` (`SECRET_SCAN.json`, blob `d2a4702cf8`, `BEARER_TOKEN`).
  - `16` log `PY_TRACEBACK` lịch sử (`PUB-026`..`PUB-041`), đều `already_public_on_origin_main = true`.
- Cộng với `14` mục đã duyệt sẵn trên WT3 (`PUB-001`..`PUB-014`), registry WT3 hiện có **`31 APPROVED_BY_USER`** và **`22 PENDING_OWNER_DECISION`** (`pytest backend/tests/test_publication_safety_gate.py -q`: `13 passed`).
- Đồng thời ghi nhận `3` approval chỉ tồn tại trên `origin/main` (`OM-ONLY-01..03`: `test_d2_db_session_and_cache_opt.py` `e54d592fab`, `test_d2_single_flight.py` `326ec938d8`, `navigation-account-and-history.test.tsx` `f06775ef68`) — không thêm vào WT3 trước khi merge, nhưng phải bảo toàn khi hợp nhất.
- **Tác động đo được sau đồng bộ 17 mục:** `--head` giảm từ **`336` -> `240` dòng** `pending_exception` (giờ chỉ còn `12` file log nhánh WT3).

## 2. Mục đã được sửa trực tiếp trên `HEAD` (nay chỉ còn trong lịch sử Git)

- Toàn bộ `9` phát hiện non-traceback trước đây trên cây cũ (`PUB-016` `backend/.env.example` + `8` synthetic test fixtures `PUB-017`..`PUB-024`) và `PUB-HIST-32ee88c2` (`run_linux_arm.sh`) hiện có **`0` vi phạm trên WT3 `HEAD`**:
  - `backend/.env.example` (`HEAD` `18c13ccb1`), `conftest_classroom.py`, `test_docs_information_architecture.py`, `test_auth_api.py`, `test_dev_backend_launcher.py`, `run_linux_arm.sh` (`30a8a7eb2`): đã sửa sạch trên `HEAD`.
  - `test_multicase_benchmark.py`, `test_structured_relation_analyze_live_runner.py`, `test_structured_relation_revalidation.py`, `test_curved_acceptance_manifest.py` (`a8143fce1a`): đã xóa khỏi `HEAD`.

## 3. Mục đề xuất cấp `APPROVED_BY_USER` theo phạm vi chính xác (`PROPOSE_EXACT_SCOPED_EXCEPTION`)

Nhóm A — `8` Synthetic Test Fixtures trong `backend/tests/` (`HISTORY_ONLY` trên thực tế, đã public trên `origin/main`, `0` khớp `.env` thật, đã sạch trên `HEAD` — KHÔNG blanket exclude `backend/tests/`):

| Finding ID | Path | Blob | Rule | `origin/main` | Trạng thái `HEAD` |
|---|---|---|---|---|---|
| `PUB-003` | `backend/tests/conftest_classroom.py` | `1a16c593f1` | `HARDCODED_PASSWORD` | `PENDING_ON_ORIGIN_MAIN` (`already_public=true`) | `HISTORY_ONLY (HEAD_REMEDIATED)` |
| `PUB-004` | `backend/tests/geometry/test_docs_information_architecture.py` | `0fe9b1fd88` | `GOOGLE_API_KEY` | `PENDING_ON_ORIGIN_MAIN` (`already_public=true`) | `HISTORY_ONLY (HEAD_REMEDIATED)` |
| `PUB-005` | `backend/tests/geometry/test_multicase_benchmark.py` | `454e1f9ae1` | `GOOGLE_API_KEY` | `PENDING_ON_ORIGIN_MAIN` (`already_public=true`) | `HISTORY_ONLY (REMOVED_ON_HEAD)` |
| `PUB-006` | `backend/tests/geometry/test_structured_relation_analyze_live_runner.py` | `59a92e47b7` | `GOOGLE_API_KEY` | `PENDING_ON_ORIGIN_MAIN` (`already_public=true`) | `HISTORY_ONLY (REMOVED_ON_HEAD)` |
| `PUB-007` | `backend/tests/geometry/test_structured_relation_revalidation.py` | `a46e4d510d` | `GOOGLE_API_KEY` | `PENDING_ON_ORIGIN_MAIN` (`already_public=true`) | `HISTORY_ONLY (REMOVED_ON_HEAD)` |
| `PUB-008` | `backend/tests/test_auth_api.py` | `60bbfa275b` | `HARDCODED_PASSWORD` | `PENDING_ON_ORIGIN_MAIN` (`already_public=true`) | `HISTORY_ONLY (HEAD_REMEDIATED)` |
| `PUB-009` | `backend/tests/test_curved_acceptance_manifest.py` | `a8143fce1a` | `GOOGLE_API_KEY` | `PENDING_ON_ORIGIN_MAIN` (`already_public=true`) | `HISTORY_ONLY (REMOVED_ON_HEAD)` |
| `PUB-010` | `backend/tests/test_dev_backend_launcher.py` | `5aa9000c86` | `BEARER_TOKEN` | `PENDING_ON_ORIGIN_MAIN` (`already_public=true`) | `HISTORY_ONLY (HEAD_REMEDIATED)` |

Nhóm B — `1` Historical Test Script Blob ngoài registry (`HISTORY_ONLY`, đã sửa trên `HEAD` ở `30a8a7eb2`):
- **`PUB-HIST-32ee88c2`**: `docs/evaluation/geometry/runs/production-runtime-default-cutover/tools/run_linux_arm.sh`, blob `32ee88c2b545aeaba570c755d04ff690fa432d96`, `sha256=4fba52bd37c0f7789008aea23f1a6cbfb0bfbf304f736e3440ce6858fdcf08c8`, `bytes=1889`, `rule=HARDCODED_PASSWORD` (`line 16`), commit gốc `11f3e633`, container test `--network none` với `/tmp/axo.db`, `matches_host_dotenv=false`. Đề xuất: thêm đúng 1 entry `scope="HISTORY_ONLY"` sau khi Owner phê duyệt.

Nhóm C — `13` Historical Execution Logs (`NON_SECRET_FALSE_POSITIVE`, `PY_TRACEBACK` only, `0` secret rules, `0` PII):
- `1` log nhánh cũ `already_public_on_origin_main=false` ở history-only: `PUB-015` (`geometry-dir-first-run-before-fixes.log`, `8a515fef0e`).
- `12` log nhánh tích hợp hiện vẫn nằm trên WT3 `HEAD` và `origin/main..HEAD` (`240` dòng `PY_TRACEBACK`, gồm `9` đường dẫn dùng chung blob `6d0f7e1eb6` + `7695d497e9` + `adc1a36e1f` + `4f7e019096`):
  `PUB-042`..`PUB-053` (chi tiết đầy đủ ID/blob/SHA-256 tại `PUBLICATION_EXCEPTION_RECONCILIATION.json`).

## 4. Mục cần Owner xác minh (`REQUIRES_OWNER_VERIFICATION` — giữ `UNKNOWN_REQUIRES_OWNER`)

- **`PUB-016` — `backend/.env.example` (`blob fa87951a8d6b5c443af9c40bd0c064f0e85d9638`, `sha256=c9a3508e38cf49fb13aa8e975b607b8b4854a391663624b7c372cce0b6f830a8`):**
  - Khởi tạo từ commit đầu tiên `062191008` (2026-07-13); **`already_public_on_origin_main = true`**.
  - Luật khớp: `SECRET_ASSIGNMENT` tại dòng `3` (`key=GEMINI_API_KEY`, độ dài giá trị `23` ký tự, có dấu `_`, không có dấu hiệu `placeholder` chuẩn). Không trùng bất kỳ biến nào trong `.env` hiện tại (`matches_host_dotenv=false`). Không gọi thử nghiệm xác thực; không hiển thị giá trị thô.
  - Đã được làm sạch hoàn toàn trên WT3 `HEAD` (`18c13ccb1`, `0` finding).
  - **Quyết định yêu cầu từ Owner:** Xác nhận giá trị lịch sử này là placeholder mẫu không có hiệu lực hay từng là key có hiệu lực.

## 5. Mục có thể cần `REVOKE_OR_ROTATE_CREDENTIAL`

- Nếu Owner xác nhận giá trị tại `PUB-016` (`backend/.env.example` blob `fa87951a8d` đã public từ `062191008`) **từng là credential hoạt động**, bắt buộc thu hồi / xoay vòng khóa ngay trên Google Cloud / dịch vụ liên quan (dù lưu ý AXO runtime hiện đã loại bỏ Gemini và chỉ dùng key nếu có lịch sử trước đây). Việc thu hồi không tự động miễn trừ scanner — vẫn cần quyết định mục 6 hoặc scoped exception sau khi xác nhận không còn rủi ro.

## 6. Phương án `PROPOSE_HISTORY_REMEDIATION` (nếu không chọn exception)

- Không khuyến nghị rewrite toàn bộ lịch sử Git cho `32ee88c2` hay `8` synthetic test fixtures vốn đã public trên `origin/main`.
- Chỉ áp dụng history rewrite có kiểm soát riêng (khi Owner ra lệnh) đối với `PUB-016` nếu Owner xác định đây từng là secret thật còn nhạy cảm khi public, hoặc đối với `12` file log `PY_TRACEBACK` nhánh WT3 nếu Owner muốn xóa thay vì duyệt exception.

## 7. Phạm vi scanner hiện vẫn `BLOCKED` (kết quả thực sau khi đồng bộ 17 mục)

| Scanner Command | Files/Objects | Messages | Violations | Pending Exception Lines | Verdict |
|---|---:|---:|---:|---:|---|
| `--range 6da4aeb10..HEAD` | 194 | 15 | 0 | 0 | **PASS** |
| `--head` | 35499 | 0 | 240 | 240 | **BLOCKED** |
| `--range main..HEAD` | 1969 | 179 | 241 | 240 | **BLOCKED** |
| `--range origin/main..HEAD` | 1969 | 179 | 241 | 240 | **BLOCKED** |

> Vì `--head`, `--range main..HEAD` và `--range origin/main..HEAD` đều `BLOCKED`, trạng thái chính thức là **`PUBLICATION_READY = BLOCKED`** — cấm merge/push cho tới khi Owner phê duyệt rõ ràng.
