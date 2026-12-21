# Naming policy — files, folders, runs

> Tài liệu sống duy nhất cho quy ước tên. Chỉ giữ luật **hiện hành**. Các bảng đổi tên lịch sử (run `exact-dimensions`,
> `repo-cleanup`, `docs-cleanup`, C177) đã gỡ ở C178; tra bằng `git log -p -- docs/evaluation/RUN_NAMING.md`
> (bản đầy đủ cuối cùng: commit `8bc71df99`). Báo cáo lịch sử trỏ tên cũ thì tra Git, không khôi phục bảng.

## Tên file và thư mục

- **Tiếng Anh, từ quen thuộc, đúng chức năng.** Folder là danh từ (`fixtures/formation_parity/`); script là động từ
  + đối tượng (`check-panels.mjs`, `check_publication_safety.py`); test nói hành vi (`test_<hành vi>.py`).
- **Không mã chiến dịch trong tên chính**: không `w10`, `m18`, `phase7`, `wave1`, `session2`, `cycle1`, `candidate_NNN`.
  Mã lượt, ngày, commit nằm trong metadata (`run.json`, header file). Khoá bởi
  `backend/tests/test_repository_structure_guards.py::test_active_files_are_named_by_function_not_campaign`; danh sách
  giữ tên trong test chỉ được thu hẹp.
- Không lặp điều đường dẫn đã nói (`domains/geometry/scene3d-chart.ts`, không `geometry-scene3d-chart.ts`); không tên mơ hồ
  (`misc`, `temp1`, `geo2`).
- Theo chuẩn ngôn ngữ: Python `snake_case`; TS/MJS `kebab-case`; component React `PascalCase`.
- **Không đổi**: tên framework (`AGENTS.md`, `CLAUDE.md`, `package.json`, `conftest.py`), giao diện công khai, **run ID và
  schema ID đã phát hành** (`"w04-panels-probe/1"`), revision Alembic — đó là danh tính bằng chứng/lịch sử schema.
- **Giữ tên có chủ đích**: phiên bản của dữ liệu/chính sách/chỉ số (`reliability_v2.py`,
  `policies/curved_v3_*.json`), tên khái niệm trong mã (`test_coverage_gate_c1a.py`, `run_stability_k3.py`), mã một đề
  (`test_gm10_*`). Kiểm tra vô hiệu hóa `CACHE_VERSION` gom tập trung tại `backend/tests/test_cache_policy_invalidation.py`.
- Đổi tên phần đang hoạt động bằng thay đổi riêng không đổi logic: cập nhật import, script, CI, tài liệu sống, mọi nơi gọi;
  `git grep` tham chiếu cũ còn sót; không chụp lại ảnh vì đổi tên.

## Định danh trong mã và cấu hình

- Đặt tên biến, hàm, lớp, log và mã trạng thái theo trách nhiệm thực tế. Dùng tiền tố Axo cho tên thương hiệu hoặc định danh cần namespace để chống xung đột.
- Ưu tiên tên ngắn như `VACL_MODE` cho biến nội bộ. Giữ tên đã công bố qua cấu hình triển khai, schema, migration và khóa lưu trữ cần tương thích.
- Kiểm tra nơi đọc và ghi trước khi đổi tên cấu hình. Đồng bộ mã gọi, CI, harness và hướng dẫn vận hành trong cùng thay đổi.

AlgoSim giữ `Axo` trong tên hiển thị, logo và tên model đã phát hành. Các biến `AXO_CONSTRUCTION_*`, `AXO_MODEL2_*`, `AXO_NEEDLE3_*`, `AXO_STORAGE_ROOT` và cờ nghiên cứu đã ghi trong biên nhận cần giữ để cấu hình triển khai và lệnh tái lập tiếp tục chạy. Giữ tên bảng, revision Alembic, giá trị khóa trình duyệt, header API, thành phần nhận dạng cache, ID schema và artifact để dữ liệu hoặc client đã phát hành tiếp tục tương thích. [Cấu hình đang dùng](../reference/configuration.md) · [Hợp đồng tích hợp](../reference/data-contracts.md)

## Run và gói bằng chứng

- Định danh ngắn, `lower-kebab-case`, theo **chức năng/vấn đề**, không ngày, ≤ 40 ký tự
  (`system-closure-c178` được phép vì mã chiến dịch là danh tính gói bằng chứng ngoài kho, không phải tên file mã).
- Ngày, nhánh, commit đo, candidate, môi trường ghi trong `run.json`, không ghi vào tên.
- Chạy lại cùng một run: thư mục mới có hậu tố ngày giờ; **không ghi đè** artifact cũ (bộ đo từ chối ghi đè — đó là tính năng).
- Bằng chứng mới lưu ở `<storage_root>/evidence/<run-id>/` ([`../development/storage.md`](../development/storage.md)), không tạo thư mục báo cáo mới trong `docs/`.
- **Bảo toàn nghiên cứu vs. cấu trúc hoạt động:** Danh tính và byte của bằng chứng nghiên cứu đã đóng băng được bảo toàn qua commit lịch sử bất biến (`backend/scripts/eval_tools/legacy_paths.py::git_show_at` / `current_path`) hoặc kho bằng chứng `<storage_root>/evidence/`; không bảo toàn vô điều kiện cấu trúc thư mục mã nguồn/fixture/công cụ hoạt động theo tên chiến dịch (`runs/`, `wNN-…`, `cycleN`, `candidate_NNN`) trên nhánh `main` hiện hành.
- **Tổ chức theo chức năng (bắt buộc):** Toàn bộ fixture kiểm thử hoạt động nằm trực tiếp cạnh bộ kiểm thử sở hữu tại `backend/tests/fixtures/` (`solids/`, `parsing/`, `planning/`, `presentation/`, `rendering/`, `integration/`, `research/`, `probes/`) và `frontend/tests/fixtures/` (`preview/`, `solids/`, `planning/`, `presentation/`, `rendering/`, `integration/`, `probes/`), còn công cụ đánh giá dùng chung nằm hợp nhất tại `backend/scripts/eval_tools/` (`benchmark_workloads.py`, `presentation/educational_rubric.py`, `common_io.py`, `output_paths.py`, `legacy_paths.py`, cùng các miền đang dùng `geometry/`, `parsing/`, `planning/`, `presentation/`, `integration/`, `research/`). Thư mục gốc `tests/` (`1e73a6d12:tests/`), `backend/experimental/` (`1e73a6d12:backend/experimental/`) và hai cây `runs/` lịch sử (`7eae776c8:tests/fixtures/geometry/runs/`, `7eae776c8:backend/scripts/eval_tools/runs/`) đã bị giải thể hoàn toàn và bị cấm tái xuất hiện bởi `backend/tests/test_repository_structure_guards.py`.
- **Chống phình & chống sao chép lâu dài (bị khóa bởi `test_repository_structure_guards.py` & `test_finalization_hygiene.py`):** Cấm tạo thư mục lưu trữ đối phó (`archive/`, `old/`, `legacy/`, `deprecated/`, `backup/`, `scratch/`) trong cây mã nguồn/kiểm thử/fixture đang hoạt động (`0` ngoại lệ); cấm sao chép bản trùng byte-identical của gói `frontend/tests/fixtures/preview/` sang thư mục khác; mọi file mã nguồn hoạt động phải đặt tên theo chức năng (`0` ngoại lệ `_GRANDFATHERED`) và cấm đặt tên fixture mới theo mã chiến dịch (`test_fixtures_do_not_introduce_new_campaign_coded_filenames`); và cấm hardcode đường dẫn máy cá nhân hay `.superpowers/worktrees/` trong script đánh giá.
