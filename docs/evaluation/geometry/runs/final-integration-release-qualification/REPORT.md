# Kiểm chuẩn tích hợp cuối Axo

Ngày 2026-12-08. Phạm vi là nhánh `feat/simulation-first-integration` (`HEAD` `a4051043f` kèm bản vá review `d9dd37900` đã đồng bộ byte-exact vào working tree `WT-SFI`, chưa commit/merge chờ Owner Review). Các bộ đề dùng ở đây thuộc regression hoặc đã tiếp xúc trong phát triển. Kết quả H-1 giữ trạng thái `NOT_MEASURED`.

## Nguồn và kiến trúc

| Thành phần | Commit | Kết quả tích hợp |
|---|---|---|
| SS1 Final Stabilization | `3471b29f9` | Đã nằm trong ancestry của SPIQ. Giữ wire r2, các đường rollback và đối chứng V9/V10-R. |
| GDCFQ và SPIQ | `c71febe42`, `16cc48715` | Giữ luồng Simulation-first, Witness-Only, trình bày ba cấp và `active-windows/2`. |
| CINSL | `cf969a9ee` qua merge `32ceaa2b9` | Hợp nhất bằng Git ba chiều để giữ các tệp SPIQ dùng chung. Bổ sung Stage-B direct-witness cut, kiểm phụ thuộc khi thu hồi hình phụ, sửa projection certificate và giữ ResMLP16 làm đối chứng. |
| Sản phẩm trên `main` | `126af3a21` qua merge `c8005e79c` | Tiếp nhận Product Functional Completion và Interactive Geometry Exploration. Giữ switcher, trạng thái khám phá và cổng hiệu lực theo bước cho cung góc, hình phụ. |
| Product Security | `126af3a21` | HEAD trùng `main`. Phần việc của phiên khác còn ở working tree, chưa có commit bàn giao đủ điều kiện. |
| Khắc phục tích hợp và review | `a4051043f`, `d9dd37900` (đồng bộ vào working tree `WT-SFI`) | Chiếu quyền theo từng response (`resolve_analysis_replay_access` kiểm lại trạng thái `suspended`, `pending_activation`, `must_change_password`, `maintenanceMode`, phiên hết hạn mà không ghi thêm lượt). Bộ chấm H6 đối chiếu nhãn cạnh và vai trò chính xác (`bound_edges`), đồng thời kiểm checksum blob lịch sử an toàn CRLF cho `CPSEQ`/`SVAF`. |

```mermaid
flowchart LR
    A[Đề tiếng Việt] --> B[Parser, normalizer và P11 Q5]
    B --> C[TypedFactNext và Source Gate]
    C --> D[FactGraph và GoalSpec]
    D --> E[M0, prerequisite DAG và toán tử ứng viên]
    E <--> F[Rel98 xếp hạng và Exact Kernel xác minh]
    F --> G[Witness-Only và replay L0–L4]
    G --> H[Bước toán học, trình bày và Scene3D]
    H --> I[Envelope chuẩn và cache]
    I --> J[Projection theo quyền hiện hành]
    J --> K[Workspace, History, Library, Sharing]
    H --> L[Teacher Step Editor]
    L --> M[Kiểm chứng, phiên bản sửa và feedback]
```

Ứng viên chạy `local-only-scoped`, P11 Q5 `p4`, grammar GBNF, wire `capability_dual_v10_r2`, recovery `same_model_bounded`, engine `optimized-s2-cinsl-symbolic`, policy `unified_rel98_consolidated`, advisor `trained_policy` và `AXO_VACL_MODE=off`. Chromium ghi nhận một lượt suy luận P11 và một lượt chấm điểm Rel98 ở bài dựng mặt cầu ngoại tiếp. Ở bài có witness trực tiếp, receipt cho thấy Rel98 được nạp, bỏ qua phép chấm và trả điều khiển về M0. Xem [manifest provisional](candidate_167_manifest.json) và [receipts](qualification_receipts.json).

## Độ phủ và chất lượng

| Năng lực | Bằng chứng trên nguồn tích hợp | Giới hạn |
|---|---|---|
| Mục tiêu dựng hình từ dữ kiện đủ, thiếu toàn bộ hoặc một phần số đo | Engine CINSL và Rel98 đạt Witness-Only 48/48 trên 29 họ, cùng quỹ đạo và strict replay L0–L4. Bộ Chromium bao phủ trung điểm, lăng trụ xiên, thiết diện, góc và mặt cầu. | Một cấu hình minh họa chỉ được dùng cho quan hệ đã có căn cứ. Độ phủ đầy đủ của từng họ ngoài tập kiểm tra chưa đo. |
| Nhiều phương án và nhiều mục tiêu | Cả hai cấu hình của Stage-B giải 171/171 ca dương và giữ 80/80 ca có nhiều phương án trên cùng engine. Mean expansions 21,743 → 21,719 và P95 giữ 130. So sánh chữ ký DAG phương pháp v2 ghi nhận 0 ca mất phương pháp. | Kiểm tra chữ ký chưa lượng hóa giá trị sư phạm của mọi phương án. |
| Scene3D và chuyển bước | Các ca Chromium có xác nhận trạng thái dựng, DOM và định danh plan trước/sau. Mặt cầu đạt `progress=1`, `uShell=1` ở bước 9/9. Ảnh chụp sớm ở tiến trình 0,107 chỉ ghi lại giai đoạn hoạt ảnh trước khi hiện mặt cầu. | Bằng chứng visual đại diện. |
| Góc và mục tiêu ngoài thư viện | Các ca góc thuộc miền đã hỗ trợ và được kiểm trên browser. Test DCP chiếu đường lên mặt phẳng tạo ba plan có dữ kiện hình học. Hai plan có witness góc hiện đủ để được phục vụ. | Plan chiếu cả đường thiếu điểm chân trong proof graph nên cổng presentation loại với `MISSING_TARGET_ANGLE_WITNESS`. Góc nhị diện có hướng tù fail-closed `UNSUPPORTED_OPERATOR` theo ca biên SPCSC. |
| Diễn giải tiếng Việt | Live-24 đạt 18/20 ca dương theo bộ chấm lịch sử Phase 12 và 4/4 ca âm. 10/20 ca dương có trích dẫn xuất hiện và khớp nguyên văn theo phép kiểm bổ sung. | Bộ chấm lịch sử dùng một số proxy cho độ phủ giả thiết. Kiểm chứng từng giả thiết độc lập trên cả 162 đề chưa có oracle đầy đủ. |

| Bộ đã tiếp xúc | Kết quả thô của harness GDCFQ | Sau phân loại Simulation-first | Có gọi SLM | Ca dương gọi SLM đạt |
|---|---:|---:|---:|---:|
| Live-24 | 22/24 | 22/24 | 2 | 0/2 |
| PERT-ABC | 18/18 | 18/18 | 0 | — |
| Compositional-12 | 12/12 | 12/12 | 3 | — |
| PostPub-54 | 51/54 | 51/54 | 9 | 1/3 |
| Prospective-75_text | 28/54 | 28/54 | 28 | 2/28 |

Harness GDCFQ đo khớp trạng thái cùng các điều kiện của từng bộ. Có 13 kết quả dương được đối chiếu với oracle đáp số, khớp 13/13. Giữ ngưỡng 78% trên mẫu số 20 ca dương cho phép chấm Phase 12 đã khóa. Chromium kiểm 16/16 ca qua browser thật và thêm bốn ca learner/editor, với các kiểm tra cấu trúc và hành vi được liệt kê trong receipts.

## H6, phân quyền và Teacher Step Editor

- **H6 lịch sử.** Champion và challenger lưu trữ đều tái hiện 17/20 trên 20 ca hồi quy dương đầu của Fresh56. Ba ca gắn cờ nhắc lại kích thước của hình hộp chữ nhật đã được cho dưới dạng bộ ba. Bộ chấm VACL nay chỉ bổ sung dữ kiện khi tên khối, cấu trúc fixture, thứ tự kích thước và metric chính xác cùng khớp. Khi trùng giá trị mục tiêu, lời dựng phải nêu cạnh đã xác minh với vai trò phù hợp. Kiểm lại trên `d9dd37900` đạt 20/20 ở cả hai artifact và 20/20 L0–L4. Ca sai cạnh, thiếu nhãn, sai vai trò và phát biểu mục tiêu vẫn bị đánh dấu. Challenger được đọc theo hash đã ghi.
- **Projection.** Merge CINSL giữ lọc đáp số certificate. `POST /api/analyze` chiếu quyền sau cache theo lượt gửi, giữ các header lặp. Replay đọc phiên, vai trò và trạng thái tài khoản từ cùng truy vấn, kiểm lại quyền truy cập và giữ số lượt đã ghi cho attempt ban đầu. Regression kiểm luồng teacher → student → teacher, tài khoản tạm khóa và phiên đã đăng xuất. Chromium xác nhận quyền guest, student, pending teacher, teacher và admin trên các luồng đã đăng ký, gồm History, Library và snapshot chia sẻ.
- **Chỉnh sửa.** Student bị chặn HTTP 403. Teacher sửa sai điểm nhận 422. Sửa tương đương trả `GEOMETRY_VERIFIED` và `PARTIAL_TOPOLOGICAL_REBUILD`, lưu và mở lại từ SQLite. Sửa đổi giả thiết `SM/SC=1/4` lưu bản ghi `PREMISE_MUTATING_EXPLORATORY` và `INELIGIBLE_PREMISE_MUTATED`. Tiêu đề dựng trung điểm và cảnh chính thức được giữ khi reload.
- **Đính chính visual CINSL.** Runner lịch sử chụp ảnh có tên P1 sau khi bấm sang P2, rồi mới ghi ảnh cuối của ca. Lượt đo mới chụp P1 trước thao tác. DOM và response cùng xác nhận `Cách 1/2` với `pg_analyze_plan_1` và `Cách 2/2` với `pg_analyze_plan_2`. Caption HTTP 200 của thao tác đổi giả thiết mô tả bản ghi thử nghiệm, vốn được phân loại trong DB theo trạng thái nêu trên.
- **VACL.** Giữ pipeline kiểm chứng, snapshot, champion–challenger và rollback của CINSL. Giữ `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`.

## Hồ sơ kiểm chuẩn và giới hạn phát hành

Các kết quả chạy theo commit và phạm vi nằm trong [receipts](qualification_receipts.json). Browser và PostgreSQL dùng tài khoản thử nghiệm cùng database cô lập. Linux dùng container 4 vCPU, RAM 4 GiB và `--network none`. Candidate 167 giữ trạng thái provisional với fingerprint độc lập. Cache chính thức và bản đóng băng Candidate 166 vẫn ở phiên bản 166.

- **Linux trên `a4051043f` và `d9dd37900`.** Trên `a4051043f`: 8/8 ca dương, 2/2 từ chối đúng, ca SLM mất 8.808 ms, đỉnh cgroup 908,65 MiB, không OOM, 1 worker đã dừng, 3 request đồng thời đủ 4 nhãn đáy không lộ đáp số. Lượt kiểm lại trên `d9dd37900` (`backend_app_tree_sha256` `324f8781...`, `linux-d9dd37900-4c4g.json`): 8/8 dương + 2/2 âm + 3/3 song song đạt, đỉnh cgroup 960,66 MiB, `oom=0`, `worker_process_leaked=false`. Phân bố SLM warm và tải cấp lớp học chưa đo.
- **Browser và Editor trên `a4051043f` và `d9dd37900`.** Lượt kiểm lại `d9dd37900` (`browser-d9dd37900-metrics.json`, `editor-d9dd37900-metrics.json`): Chromium 16/16, `share_passed=true`, RBAC diagnostics đúng (`403`/`403`/`401`/`200`), 0 lỗi console/page/external; Step Editor 4/4 student, student 403, teacher `422`/`GEOMETRY_VERIFIED`/`INELIGIBLE_PREMISE_MUTATED` bền vững sau reload, 0 llama-server sót.
- **Cache.** Tách suffix khi đổi wire, grammar, profile Model 1, engine, policy Model 2 và Simulation-first. Định danh provisional băm thêm blob Source Gate, planner, verifier, trình bày, projection và VACL. Cổng khóa chính thức Candidate 166 vẫn phát hiện drift ở `model1_semantic_fingerprint` và `hybrid_route_surface`. `verify-historical` đạt trên Candidate 166 tại `fa4a8f6dc`, gồm provenance bản gốc.
- **SVAF, CPSEQ và CINSL.** Guard SVAF giữ kiểm byte và allowlist tại commit bàn giao SS2. Guard SVAF và CPSEQ khóa manifest checksum với đúng blob ở commit xuất bản; bản vá CRLF trong `d9dd37900` đóng lỗi mismatch Windows trên `CPSEQ` (`5/5` pass khi kiểm lại). CINSL có 17 checksum khớp byte trên đĩa và 18 checksum khớp blob sau đối chiếu CRLF, toàn bộ 35 blob khớp nguồn.
- **PostgreSQL.** Trên `a4051043f`, 21/21 test PG16 đạt (33 test không mang dấu PostgreSQL bị lọc). Trên sparse-checkout `WT-FIRV` (`d9dd37900`), 19/21 đạt và 2 test trượt `FileNotFoundError` do thiếu `frontend/src/data/advanced-geometry-samples.json`; sau khi đồng bộ `d9dd37900` sang full tree `WT-SFI`, lượt chạy trực tiếp trên PostgreSQL 16 (`postgresql-d9dd37900-junit.xml`) đạt **21/21 pass** trong 242,38 s (`0` tiến trình `postgres.exe` sót).
- **Full T3 trên `a4051043f` và kiểm chứng tương đương `d9dd37900`.** Lượt Full T3 bền vững qua `full-gate.mjs` (3.744,3 s) kết thúc `FULL_PRODUCT_GATE_FAIL` (exit 1): `vitest` **224/224** tệp (**2.503/2.503** test, 168,3 s), `replay_demo_cases.py` **5/5 + 1/1** (0,6 s), `audit_demo_crash_surface.py` **6/6** (`0` 500s, 0,4 s); `tsc -b` đạt nhưng `vite build` gặp `EPERM` tạm thời khi xoá `frontend/dist/assets` (chạy lại cô lập `tsc -b && vite build` sang thư mục tạm ngoài kho đạt **0/0** trong 5,32 s). Backend `pytest` đạt **16.639** pass, **23** skip/xfail (`10` skip + `13` xfail), **24** error + **53** fail (= **77** mục trong 16.739 test): (i) **33** mục do môi trường runner lồng `PYTEST_ADDOPTS`/`--basetemp` sâu & `frontend/debug.log` tạm (kiểm lại trên `d9dd37900` với `--basetemp` ngắn ngoài `.superpowers` và bỏ `PYTEST_ADDOPTS` env đạt `26/26` `I2/HistoricalFreeze` + `16/16` cleanup hygiene runnable, `1` skip quyền symlink Windows); (ii) **1** lỗi CRLF `CPSEQ` đã đóng bởi `d9dd37900`; (iii) **24** guard `C166`/lịch sử `fa4a8f6dc` đúng dự kiến trước freeze `C167`; (iv) **19** test cũ/hợp đồng chờ căn chỉnh sau tích hợp (`12` test `/api/analyze` & `/api/history` khách kỳ vọng chưa chiếu ẩn đáp số, `D2` cache-hit SQL `13` -> giảm còn `11` trên `d9dd37900` so với ngưỡng `<= 10`, `1` gate DCP `MISSING_TARGET_ANGLE_WITNESS`, `5` test contract/counterfactual/portability). Ngoài ra, bộ **7/7** ca tương đương ngoài kho cho `d9dd37900` (`equivalent-cases-d9dd37900.json`) và `53/55` test targeted (`1` skip, `1` D2 SQL=11) đều xác nhận logic truy cập replay và bound-edge H6 đúng đắn.
- **Tài nguyên.** Docker Desktop được sử dụng cho Linux 4c/4G, còn PostgreSQL 16 chạy bản cài cục bộ cô lập trong phiên tiếp quản. Tài sản model, worktree và junction được giữ nguyên; không chỉnh ACL, không sửa `WT-MAIN`/`WT-01`/`WT-SS1`. Thư mục tạm WinError 5 từ lượt T3 đầu (`backend/Documentsprojects...`) vẫn được bỏ qua trong `--ignore` khi chạy pytest; thư mục tạm tiếp quản ngoài kho đã dọn an toàn link.
- **Bằng chứng.** Các chỉ số thô, checksum (`31/31` SHA-256 trong `SHA256SUMS.txt`), JUnit chọn lọc, tóm tắt Full T3 (`full-t3-a4051043f-summary.json`), kết quả ca tương đương (`equivalent-cases-d9dd37900.json`) và các biên nhận `d9dd37900` nằm trong `<storage_root>/evidence/final-integration-release-qualification/`. Kết quả sau đối chiếu được ghi riêng trong receipts.

| Gate | Trạng thái và căn cứ |
|---|---|
| A · Integration | Các nguồn đã commit (`a4051043f`) + bản vá review `d9dd37900` đã đồng bộ byte-exact vào working tree `WT-SFI` (chưa commit). Chờ handoff Product Security. |
| B · Semantics | Đạt tiêu chí lịch sử trên Live-24. Chất lượng nhóm dương thực sự gọi SLM còn thấp. |
| C · Construction | Đạt trong phạm vi 48 ca witness và 171 cặp Stage-B đã kiểm. |
| D · Presentation | Các ca Chromium đã đăng ký có DOM và ID đúng khi chuyển phương án (`16/16` cả `a4051043f` và `d9dd37900`). Gate DCP còn đỏ do một plan chiếu đường không đủ witness góc. |
| E · Security | H6 được giải thích, sửa bộ chấm với `bound_edges` và kiểm 7/7 ca tương đương. Replay chiếu lại quyền cho đủ trạng thái truy cập (`403`/`503`/`401`/`student-bundle`). Kiểm chuẩn Product Security toàn diện còn mở. |
| F · Product | Đã xác nhận dựng hình, phân quyền, History, Library, Sharing và Teacher Step Editor trên cả `a4051043f` và `d9dd37900`. OCR và nhập tài liệu chưa có receipt browser đầy đủ cho subject này. |
| G · Regression | Vitest 224/224 tệp, 2.503/2.503 test, isolated `tsc -b && vite build` và demo 5/5+1/1+6/6 đạt; PostgreSQL 16 đạt 21/21 trên full `WT-SFI` (`d9dd37900`). Full T3 `a4051043f` chưa cấp `FULL_PRODUCT_GATE_PASS` (còn 24 guard `C166`/lịch sử + 19 test projection/contract cũ). |
| H · Runtime | Đạt workload Linux 4c/4 GiB cả trên `a4051043f` (`908,65 MiB`) lẫn `d9dd37900` (`960,66 MiB`), gồm P11 thật và worker pool. |
| I · Candidate | Candidate 167 provisional (`d9dd37900` hashes khớp `37f97e58...` / `324f8781...`). Khoá release chính thức, commit đồng bộ và formal freeze chờ quyết định Owner. |
| J · Science | Artifact và bằng chứng lịch sử đã đối soát. Logic VACL mặc định off và giữ kết luận hiệu quả học chưa được xác lập. |

**Formal readiness.** Qualification phát triển dừng tại **`FINAL_INTEGRATION_RELEASE_QUALIFICATION_OWNER_REVIEW`**, tách riêng với L6, Full T3 xanh toàn phần, formal freeze và nghiệm thu độc lập. L6 và H-1 chưa đo. H-1 chỉ được mở sau khi subject đã khóa, quy trình custodian được xác định và Owner phê duyệt; promotion là quyết định riêng sau nghiệm thu.

Khôi phục cấu hình kiểm thử bằng cách dừng runtime cô lập và đặt lại `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized`, `AXO_MODEL2_POLICY_PROFILE=v5_shipped`, `AXO_VACL_MODE=off` cùng cấu hình Model 1 incumbent. Khôi phục mã bằng commit hoàn nguyên trên nhánh tích hợp nếu cần, dựa trên hai merge checkpoint đã ghi. Mỗi lần đổi cấu hình dùng database/cache theo namespace của cấu hình đó.

Giữ nguyên bằng chứng M0, V5, Rel98 tuyến tính, ResMLP16 và các ablation. Rel98 là chính sách xếp hạng đã học tuyến tính. ResMLP16 là đối chứng neural chưa vượt Rel98 trên workload CINSL. Các cổng phát hành sản phẩm và việc xác lập tính mới học thuật được đánh giá theo bằng chứng tương ứng.
