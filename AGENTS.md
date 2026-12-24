# AGENTS.md — AlgoSim Agent Entry Point & Safety Rules

> Entry point ngắn gọn cho Coding Agents & AI Sessions. Quy tắc chi tiết, scope guard, Graphify workflow và các quy tắc kỹ thuật bền vững (§5) nằm tại [`docs/RULES.md`](docs/RULES.md).
> Nếu tài liệu mâu thuẫn với code hoặc test thật: **CODE/TESTS THẮNG** ([`docs/RULES.md`](docs/RULES.md) §1).

---

## 1. Thứ Tự Đọc Bắt Buộc

1. `AGENTS.md` và [`docs/RULES.md`](docs/RULES.md)
2. [`docs/CURRENT_STATE.md`](docs/CURRENT_STATE.md) (trạng thái hiện hành & bàn giao ngữ cảnh duy nhất)
3. [`docs/README.md`](docs/README.md) · [`docs/architecture/overview.md`](docs/architecture/overview.md)
4. [`docs/OPEN_ISSUES.md`](docs/OPEN_ISSUES.md) · [`docs/evaluation/results.md`](docs/evaluation/results.md) · [`docs/evaluation/reproducibility.md`](docs/evaluation/reproducibility.md)
5. Dùng **Graphify** (`graphify query` / `graphify path` / `graphify explain` trên `graphify-out/graph.json`, kèm kiểm tra chéo registry động bằng `git grep`) để định vị module, phụ thuộc và sở hữu trách nhiệm trước khi sửa mã.
6. Code và test thực tế liên quan trực tiếp (bắt buộc mở file trước khi sửa).

---

## 2. Git & Working Tree Safety

- **Bảo toàn thay đổi của user:** Không sửa, restore, stage hay commit thay đổi ngoài phạm vi nhiệm vụ.
- **Làm việc đồng thời.** Kiểm tra working tree và diff trước khi sửa. Với file đang có người phụ trách, chờ bàn giao trước khi sửa hoặc đổi tên, đồng thời tiếp tục phần độc lập.
- **Staging Allowlist:** Luôn dùng `git add <file>` cụ thể (cấm `git add .` / `-A`); kiểm `git diff --cached --name-only` trước khi commit.
- **Nhánh & Lịch sử:** Làm việc trên nhánh được chỉ định; không merge `main`, không push và không sửa lịch sử (`commit --amend`, `rebase`, force-push) khi chưa được Owner cho phép rõ ràng.
- **Run & Branch Naming:** Đặt tên run/branch theo chức năng/vấn đề, không tạo nhánh/báo cáo hay cây thư mục mã/fixture hoạt động theo chiến dịch (`W1`/`W2`, `runs/`, `cycleN`, `candidate_NNN`); danh tính bằng chứng nghiên cứu đóng băng được bảo toàn qua commit bất biến và [`docs/evaluation/RUN_NAMING.md`](docs/evaluation/RUN_NAMING.md).

---

## 3. Architecture & Fail-Closed Contract (`Hybrid /4`)

- **Pipeline chính thức trên `POST /api/analyze` (`backend/app/main.py`):**
  `Vietnamese Problem → Model 1 (TypedFactNext /2) → Source Gate → FactGraph & Planner /26 → Registry /33 → Exact Kernel /24 → Adapter /4 → Scene3D + Construction Steps + Results`
  - **Model 1 (`local-only-scoped`, mặc định phát hành):** chỉ trích xuất JSON dữ kiện, quan hệ và mục tiêu theo `TypedFactNext /2` (`typed-fact-next/2` qua `bridge_v2`), kèm trích dẫn nguyên văn; tuyệt đối không sinh hay sửa chương trình giải theo từng đề.
  - **Chế độ route (`hybrid_route_mode()`):** chỉ cho phép `local-only-scoped` (mặc định, 0 cloud call), `local-slm`, `offline-lab`, `local-only-general`, `staging-replay`. Các chế độ cloud/legacy đã ngừng (`live`, `local-first`, `local-shadow`, `off` hoặc giá trị lạ) fail-closed HTTP `503 INVALID_HYBRID_ROUTE_MODE`.
  - **Tất định sau trích xuất:** `registry.kiem_nguon` (Source Gate) → `planner.py` → `engine.py` (`Fraction`, `Radical`, metric Gram) → `adapter4_route.py` (`hybrid-simulation-adapter/4`, `CACHE_VERSION` hiện hành trong `backend/app/main.py`) + `construction_continuity.py`.
  - **Sở hữu trách nhiệm theo tầng (Single Owner Matrix):**
    - *Logic hình học & chứng cứ toán học:* `backend/app/simulation/geometry/` và Exact Kernel (`engine.py /24`, `registry.py /33`) sở hữu toàn bộ tọa độ, quan hệ vuông góc/song song/tiếp xúc/nội-ngoại tiếp và tính hợp lệ thiết diện.
    - *Kế hoạch dựng hình & vòng đời bước:* `backend/app/simulation/construction/planner.py /26` (`M0 + Model 2`) chọn phương án/trình tự dựng; `presentation_adapter.py` sở hữu hợp đồng vòng đời hiển thị duy nhất (`visibility_lifecycle`) qua từng bước và tại bước hoàn thiện; `backend/app/simulation/construction/vacl/` vận hành chế độ học liên tục có kiểm soát `VACL_MODE = "isolated_test"` (mặc định; `"off"` là kill-switch không ghi đĩa, giá trị lạ fail-closed về `"off"`), bảo vệ nguyên vẹn champion đang phục vụ `v5_shipped`, baseline `Rel98` và tập `H-1` niêm phong.
    - *Quy chuẩn trình bày & render:* `presentation_adapter.py` + `educational_presentation.py` sở hữu văn phong/ngữ nghĩa sư phạm; `frontend/src/simulations/domains/geometry/` (`scene3d-roles.ts`, `scene3d-semantic-policy.ts`, `scene3d-auxiliary.ts`, `scene3d-view.tsx`) sở hữu toàn bộ hiển thị 3D. Model và planner tuyệt đối không tự quyết định mã màu HEX trình bày.
  - **Nguồn bảng màu chính thức duy nhất & tách kiểu khỏi vai trò:** `PHONG_CACH_SCENE3D` (`frontend/src/simulations/domains/geometry/scene3d-roles.ts`) đồng bộ với [`docs/frontend/design-system.md`](docs/frontend/design-system.md) là nguồn màu duy nhất cho 3D và 2D. Phân biệt độc lập *kiểu hình học* với *vai trò ngữ nghĩa*: `STANDALONE_SPHERE` dùng Porcelain trung tính (`#7C8B9E`, xích đạo Slate `#475569`/`#64748B`), `CIRCUMSCRIBED_SPHERE` dùng Sphere Teal (`#0F766E`, xích đạo Teal), `INSCRIBED_SPHERE` và `INSCRIBED_CIRCLE` dùng vàng cam hổ phách (`#D97706`, xích đạo & bán kính nội tiếp `#D97706`), tách biệt với `CIRCUMSCRIBED_CIRCLE` (Cobalt `#2563EB`) và `RESULT_SECTION` (Terracotta `#C85A32`).
  - **Vòng đời hiển thị giữa các bước & bước hoàn thiện:** Mọi đối tượng chỉ xuất hiện khi đủ điều kiện phụ thuộc (`first_step`), giữ trạng thái khôi phục tất định khi tua tiến/lùi bước (`0 → N → 0`), và không bị legacy override ở frontend ẩn sai khi đang mang vai trò `goal_witness` còn hiệu lực. Tại bước hoàn thiện, giữ lại khối chính, kết quả mục tiêu, tâm, bán kính và nhân chứng cơ sở cần thiết (như tâm đáy `O`, trục `Δ`, đường cao/đường sinh/bán kính chứng minh, mặt phẳng cắt `(P)` của khối tròn xoay/mặt cầu tại bước giao tuyến); thu hồi sạch hình phụ hết vai trò (mặt phẳng trung trực, đường thẳng vô hạn trùng cạnh, trung điểm chỉ phục vụ mặt phẳng trung trực, đường chéo phụ trợ đáy, mặt phẳng cắt đa diện sau khi khép đa giác thiết diện).
  - **Phân định vai trò 3D & 2D (`Scene3D` chính · `2D Illustration` minh họa):** **3D (`Scene3D`)** là chức năng mô phỏng quá trình dựng hình không gian chính thức duy nhất trên không gian mô phỏng (không còn nút chuyển đổi 2D/3D trên thanh công cụ mô phỏng và không có nhánh mô phỏng 2D song song trong `SimulationWorkspace.tsx`); **2D (`IllustrationRenderer` / `IllustrationSurface`)** chỉ phục vụ minh họa/thumbnail tĩnh cho thẻ thư viện (`LibraryView` / `CatalogSamplePreview`), dùng chung bảng màu và ký hiệu (`docs/frontend/design-system.md`). Đề mẫu (11 bài chuẩn), đề live, mô phỏng đã lưu và chia sẻ dùng chung một hợp đồng hình học ngữ nghĩa (`certifiedHybridGivenDimensions`, `base_right_angles`, `equal_segment_marks`, `visibility_lifecycle`); mọi ký hiệu phải có chứng cứ toán học từ Exact Kernel và ẩn/hiện đúng bước dựng. Ảnh kiểm chứng nghiệm thu chỉ chụp chế độ 3D.
  - **Hiệu năng tương tác 3D & bảo toàn ràng buộc hình học:** Kéo/thay đổi tham số trên Scene3D chạy hoàn toàn cục bộ (không gọi `/api/`, planner hay model khi kéo), cập nhật in-place đối tượng/khối tròn xoay/lớp tham chiếu thay vì hủy-tạo lại toàn scene, tách pool `LineMaterial` nét liền và nét đứt (`poolsByDash`) để tránh biên dịch lại shader WebGL, cô lập trạng thái xem trước khỏi vỏ workspace chính (`ExplorationScene3DHost`), ẩn nhãn kích thước đề cho trên canvas cho các đoạn bị thay đổi độ dài khi biến dạng (`explorationOriginSceneOf`, vẫn giữ nhãn cạnh không đổi, giữ nguyên dữ kiện gốc trong Study Dock và khôi phục tức thì khi đặt lại), bảo toàn tuyệt đối ràng buộc hình học và fail-closed trên giá trị không hữu hạn/suy biến.
  - **`RequestContract` (`semantic_program/route.py::verify_and_compile`):** giữ vai trò tương thích nội bộ (`COMPATIBILITY_REQUIRED`, `LEGACY_FULLY_RETIRED = NO`), không phải đầu ra LLM. `LLM_ONLY`, `Adapter /3` và `Compiler C` đã xóa (`LEGACY_EXECUTION_RETIRED = YES`).
  - **Không hardcode:** Cấm hardcode case ID, tên đỉnh, mặt phẳng, tọa độ hay đáp số kỳ vọng vào mã sản phẩm.
- **Fail-closed theo enum/schema thực tế.** Tầng định tuyến giữ nghĩa của `MISSING_DATA`, `INVALID_DATA`, `CAPABILITY` và `INFRASTRUCTURE_FAILURE` khi phản hồi qua HTTP. Bảng ánh xạ và khoá tích hợp do [hợp đồng dữ liệu](docs/reference/data-contracts.md#analysis-failures-and-client-compatibility) quản lý.
- **Giới hạn kiểm chứng:** Xem trạng thái cập nhật tại [`docs/evaluation/results.md`](docs/evaluation/results.md) và [`docs/OPEN_ISSUES.md`](docs/OPEN_ISSUES.md). Không suy diễn kết quả nội bộ thành kiểm định độc lập `H-1`.

---

## 4. Evidence, Living Documentation & Test Reusability

- **Quy trình tài liệu Reuse-First / No-Report-by-Default (7 bước bắt buộc):**
  1. Xác định tài liệu sống hiện có liên quan đến nhiệm vụ ([`docs/README.md`](docs/README.md)).
  2. Chỉ đọc phần nội dung cần thiết cho thay đổi.
  3. Cập nhật trực tiếp tại chỗ (**Update in Place · Single Source of Truth**) vào tài liệu chuẩn tắc đang quản lý chủ đề (`docs/CURRENT_STATE.md`, `architecture/`, `development/`, `reference/` kể cả `reference/changelog.md`, `evaluation/`, `deployment/`, `frontend/`, `OPEN_ISSUES.md`).
  4. Chỉ tạo tài liệu mới khi chưa có chủ sở hữu phù hợp; tuyệt đối không tạo báo cáo `runs/`, `REPORT.md`, `HANDOFF.md`, `CURRENT_STATE_V2.md`, `run.json` hay ADR cho công việc thường ngày.
  5. Hợp nhất hoặc xóa bỏ nội dung/tài liệu bị thay thế khi không cần bảo toàn lịch sử. Không khôi phục mục đã gỡ hợp lệ hoặc tạo thêm bản lưu trùng lặp.
  6. Kiểm tra liên kết, `check_publication_safety.py`, `audit_docs_information_architecture.py` (kể cả `audit_docs_hygiene` cấm `.pyc` lạc, thư mục rỗng, thư mục mới dưới `runs/`, blob > 1 MiB hoặc `REPORT*`/`HANDOFF*`/`run.json`/`BROWSER_EVIDENCE.json`, không có danh sách miễn trừ) và các guard liên quan.
  7. Báo cáo kết quả nhiệm vụ thông thường trực tiếp trong hội thoại.
- **Tái sử dụng kiểm thử & harness:** Bổ sung regression test vào suite miền sẵn có (không tạo suite theo tên task/session); không làm yếu assertion hay gộp test làm mất ranh giới nghiên cứu `H-1` và ứng viên đóng băng (`@pytest.mark.candidate_freeze` kiểm qua `run_historical_freeze_verification.py`). Quy ước tổ chức fixture, công cụ đánh giá dùng chung và đường dẫn đầu ra theo miền chức năng xem tại nguồn chuẩn duy nhất [`docs/evaluation/RUN_NAMING.md`](docs/evaluation/RUN_NAMING.md) và [`docs/development/testing.md`](docs/development/testing.md).
- **Đặt tên, tổ chức thư mục, phân tách nghiên cứu, xóa mã bị thay thế & guard cấu trúc kho** (`backend/tests/test_repository_structure_guards.py`, `backend/tests/test_finalization_hygiene.py`): đặt tên tiếng Anh theo chức năng, không mã chiến dịch/phiên bản trong tệp hoạt động (`0` ngoại lệ). Phân tách 3 gốc lưu trữ chính thức: `algo-sim/` chỉ giữ mã sản phẩm, kiểm thử, công cụ đánh giá tái sử dụng, tài liệu kỹ thuật sống và mốc tái lập đóng băng; bài báo và khóa luận 3 chương thuộc `research-paper/`; trọng số model, bộ dữ liệu và gói bằng chứng thuộc `<storage_root>/` (`storage/`). Thư mục gốc chỉ giữ tài liệu định hướng chuẩn (`README.md`, `AGENTS.md`, `CITATION.cff` và cấu hình công cụ); tài liệu cộng đồng đặt tại `.github/{SECURITY,CONTRIBUTING}.md`, nhật ký tại `docs/reference/changelog.md`, đặc tả giao diện tại `docs/frontend/design-system.md`. Mọi cơ chế, tài liệu hoặc module đã bị thay thế và xác minh zero-caller phải được xóa thực sự — cấm giữ song song hoặc tái tạo `tests/`, `backend/experimental/`, `docs/research`, `runs/`, `archive/`/`old/`/`legacy/`/`deprecated/`/`backup/`/`scratch/`. Mọi tàn dư khóa ACL hệ điều hành trên đĩa phải báo cáo trung thực qua `filesystem_clean` tách biệt với vệ sinh Git (không chạy `takeown` hay mở rộng quyền sở hữu trên diện rộng; chỉ xác nhận `filesystem_clean = True` khi đã xóa thực sự trên đĩa). Chi tiết quy chuẩn tên, tiền tố `Axo` và phạm vi ngoại lệ xem [`docs/evaluation/RUN_NAMING.md`](docs/evaluation/RUN_NAMING.md).
- **Ghim `CACHE_VERSION` trong test:** dùng `tests/cache_policy.py` (`assert_cache_policy_at_least`, `assert_route_d_row_misses`) hoặc so với khoá; chỉ test invalidation của lượt bump mới gọi tên policy cũ (`"<cũ>:route-d"`). Không chép giá trị hiện hành vào test khác.
- **Đối soát coverage khi dọn tài liệu:** Kiểm tra cả test phát hiện fixture qua glob hoặc manifest. So sánh test ID được thu thập trước và sau khi dọn, giữ corpus còn hiệu lực qua tham chiếu bất biến khi phù hợp.
- **Bảo toàn bằng chứng đang dùng:** Không sửa byte artifact/manifest lịch sử còn làm căn cứ kiểm chứng (`test_inv_18`, `test_inv_20`, `test_inv_02`, `research-candidate-168`, `holdout/`, `hybrid-independent-h1/`).
- **Trung thực & bảo mật:** Thiếu/lỗi đo ghi `UNKNOWN` hoặc `NOT_RECOVERABLE` (không gán `0`); khẳng định `PROVED` cần bằng chứng chạy thực tế; cấm lưu API key, token, traceback thô hay đường dẫn cá nhân vào Git (kiểm tự động qua `check_publication_safety.py`, CI và hygiene tests).

---

## 5. Storage Governance & Link-Safe Cleanup

- Tài sản dùng chung tham chiếu qua `<storage_root>` ([`docs/development/storage.md`](docs/development/storage.md)); giải quyết đường dẫn runtime SLM qua `resolve_local_slm_cache_dir()`, không phụ thuộc junction/user path cứng.
- **Vệ sinh tài nguyên là một phần của mọi nhiệm vụ** ([`docs/development/storage.md`](docs/development/storage.md) §4): *trước* — đo dung lượng trống, kiểm worktree/nhánh/tiến trình/container và tái sử dụng cái đã có; *trong* — theo dõi mức tăng, không nhân bản model/môi trường, không ghi đầu ra kiểm thử vào kho, dừng an toàn khi ổ sắp đầy; *sau* — dừng tiến trình do mình tạo, gỡ thư mục tạm/worktree/volume thử nghiệm, đo lại và báo cáo trước/sau, chỉ giữ bằng chứng được tài liệu sống trích dẫn. Mục cần quyền quản trị phải ghi là bị chặn, không đưa vào allowlist hay `.gitignore`.
- **Quy trình an toàn liên kết (11 bước):** Không `rm -rf`, `Remove-Item -Recurse`, `shutil.rmtree` hay `git worktree remove` trên cây chưa kiểm tra/tháo NTFS junction (`os.scandir`/`lstat`, tháo link trước khi xóa cây rỗng, xác minh protected targets còn nguyên vẹn trước và sau khi dọn).

---

## 6. Tự Chủ Có Giới Hạn & Kiểm Chứng

- Trước khi tạo hoặc đổi một thành phần, trả lời bảy câu hỏi ở [`docs/RULES.md`](docs/RULES.md) §5.1.
- Áp dụng đầy đủ các nguyên tắc kỹ thuật bền vững trong [`docs/RULES.md`](docs/RULES.md) §5.2: **Root Cause First**, **Example Generalization**, **No Case-Specific Patching**, **Quality Before Completion**, **System-wide Impact Analysis**, **Minimal Sufficient Representation**, **Unified Geometry Presentation**, **Step-aware Rendering**, **Preserve Semantic Context**, **Regression Prevention**, **Reuse First**, **Active Cleanup**, **Live Verification** — và cập nhật [`docs/CURRENT_STATE.md`](docs/CURRENT_STATE.md) tại chỗ sau mỗi nhiệm vụ.
- **Quyền tự chủ thực thi kỹ thuật trong phạm vi đã thống nhất:** Chủ động điều tra nguyên nhân gốc trên runtime/code thật (không mặc định báo cáo cũ phản ánh đúng runtime), chọn giải pháp tổng quát, sửa lỗi liên quan trong phạm vi, loại bỏ cơ chế trùng lặp/đã bị thay thế, dọn dẹp tệp lỗi thời đã xác minh zero-caller, cập nhật tài liệu/kiểm thử đồng bộ và commit cục bộ theo từng nhóm kỹ thuật nhất quán sau khi kiểm thử đạt (khi được phép commit cục bộ). Không đẩy vấn đề sửa được ngay sang `OPEN_ISSUES.md`; nếu một hạng mục gặp blocker thật sự, tiếp tục các hạng mục độc lập khác thay vì dừng toàn bộ.
- **Chỉ làm điều được yêu cầu; bảo toàn nội dung đã nghiệm thu** ([`docs/RULES.md`](docs/RULES.md) §5.2 mục 11): bảo toàn nội dung toán học, phương pháp đúng và phần đã nghiệm thu của bài mẫu, thumbnail và giao diện — không thay bằng đầu ra live; được sửa lỗi thật trong văn phong, chuỗi bước, ký hiệu, mặt phẳng, đường phụ và trình bày. Phát hiện ngoài phạm vi chỉ ghi nhận ([`docs/OPEN_ISSUES.md`](docs/OPEN_ISSUES.md)).
- **Chỉ mục mã = Graphify** (`graphify-out/`, gitignore); `docs/CODE_INDEX.md` đã gỡ có chủ đích và bị `test_docs_information_architecture.py` cấm tạo lại.
- **Bắt buộc chờ Owner** khi quyết định ảnh hưởng đáng kể tới: định hướng sản phẩm, kiến trúc cốt lõi, dữ liệu người dùng quan trọng không thể phục hồi, artifact/baseline nghiên cứu đã đóng băng (`C168`, `C177`, `SS1`/`SS2`, `RQ1`/`RQ2`, `H-1`), hạ tiêu chí nghiệm thu, hoặc phát hành chính thức (`push`, `merge`, `tag`, deploy production).
- Phân biệt rõ `đã triển khai` / `đã kiểm thử` / `đã xác minh độc lập` / `đã phát hành` và phân biệt nghiệm thu kỹ thuật với đánh giá hiệu quả học tập trên lớp.
- **Kiểm thử & nghiệm thu bắt buộc trước phát hành:** Triển khai đầy đủ các thay đổi trong phạm vi, chạy trọn bộ kiểm thử hồi quy backend (tính đúng đắn hình học, vai trò ngữ nghĩa, vòng đời bước dựng, continuity, cache identity, hygiene, PostgreSQL, xác minh historical freeze) và frontend (`tsc -b`, Vitest, build, Scene3D orbit gate), kèm xác minh 3D thực tế trên `http://localhost:3000` (chỉ chụp 3D, đối chiếu cả bước chuyển tiếp `N-1`, bước hoàn thiện `N` và tua lùi bước) trên đúng phiên bản mã nguồn đang nghiệm thu; ghi kết quả tại nguồn tài liệu hiện hành và nêu rõ phần còn vướng nếu cần bàn giao hoặc xác minh thêm.
