# ARCHITECTURE CAPABILITY MATRIX

## Candidate 169 System Finalization Freeze (2026-12-13)

- **Freeze baseline (`FINAL_CODE_HEAD` / Formal Freeze / Product):** `515b0d5eac48dc4ce52cadddc551f08070e2e524` · freeze `47330ae9b09139a05f4180a63d60e69e32eb55a9` · product `d89b57b67619e64489ce996eeefddc2e59731318` · `CACHE_VERSION = "169"` · `188` files (`df9ca542393b96458e556d0f2f2bfd178dd0cfbd9af493a7f3ccef3c05d64c1b`) · `cache_identity.lock.json` (`3637b39431fe80c531891a61b0ac14ea194d8262d4393fd005b82d8e1d389fbb`) · `research-candidate-168 -> 0d12515989a7863344449bf13f0c8af72acb1098` & `archive/prior-EVALUATION_CANDIDATE-168.json` bảo toàn nguyên vẹn.
- **Kiến trúc & Ranh giới tầng:** Tách phân giải đường dẫn runtime SLM di động vào module thuần stdlib [`backend/app/runtime_paths.py`](../../backend/app/runtime_paths.py) giữ sạch cô lập tầng dựng hình (`construction/` 0 import `app.ai.*`); khôi phục thẩm quyền root [`backend/conftest.py`](../../backend/conftest.py); sửa tận gốc phụ thuộc tô-pô & nhân chứng tiếp xúc cầu (`FIN_MIX_H3_00..03` Scene3D L4 `0` lỗi trên `424` `Pooled_NonDev`, `211/211` L6, `170/170` perf `-31.76%` planner); phát thải `dist/build-provenance.json` + header `must-revalidate`; giữ `RequestContract` (`COMPATIBILITY_REQUIRED`, `LEGACY_FULLY_RETIRED = NO`), `TEXT_ONLY_LOCAL_MODEL1`, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `AXO_VACL_MODE = "off"`, `FRONTEND_PRODUCTION_VERIFIED = YES`, `BACKEND_DEPLOYMENT_PENDING = true`.

## Candidate 168 Final Integration & Construction Quality Freeze (2026-12-13)

Candidate **`168`** (`0d12515989a7863344449bf13f0c8af72acb1098`, freeze `52179f15dcb571603cd94bf22852f7ed64cd0d94`, product `fae8aa4c3b32989733ca5d3c3f7526d06390725c`, `CACHE_VERSION = "168"`, `187` files `61b39143959eb8f8...`, `57ad012388ff078c...`) đã tích hợp đầy đủ **Product Security** (`b49cfc8b9`/`d1fc601af` + `266efa91f`, gồm F-11 tách `/api/diagnostics/runtime` khỏi `/api/health`, bounded ingestion `admission.py`, `branding.py`, `D2` replay/role-demotion/must-change-password/step-edit RBAC), UI `main` (`3f049e758`/`64cd61b9c`), cơ chế phân rã đường tròn lớn mặt cầu nội mặt phẳng & thu hồi tại bước đóng vỏ cầu (cả độc lập lẫn ngoại tiếp/nội tiếp dẫn xuất), tên gọi `"Thể tích khối cầu"`, nhãn phương án hai đường chéo nhau phân biệt, Scope Override **`TEXT_ONLY_LOCAL_MODEL1`** (`.docx`/`.pdf` `vlm_calls = 0`, `.png` `503 LOCAL_ONLY_CLOUD_VISION_DISABLED`), và đạt **5/5** cổng kiểm chuẩn chính thức (`Full T3`, `L6`, `PG16`, `Chromium E2E`, `Docker Linux 4c/4G P11`). Xem [báo cáo đóng cổng và ma trận độ phủ Candidate 168](../evaluation/geometry/runs/final-integration-construction-quality-qualification/REPORT.md).

## Candidate 167 Freeze (2026-12-09)

Ma trận hỗ trợ theo họ mục tiêu, đường đi P11 → Source Gate → M0/Rel98 → Witness-Only → Scene3D (`construction-scene3d-bridge/4`), khử trùng phương án đồng cấu và 5 cổng kiểm định đã đóng trên commit đóng băng Candidate `167` (`27c6bfad7ff474237c5a882a885b6194b8b370d6`, `CACHE_VERSION = "167"`) được ghi trong [báo cáo đóng cổng Candidate 167](../evaluation/geometry/runs/release-gate-closure-candidate-167/REPORT.md).

## Subject tích hợp 2026-12-08

Ma trận hỗ trợ theo họ mục tiêu, đường đi P11 → Source Gate → M0/Rel98 → Witness-Only → Scene3D và giới hạn đo trên subject tích hợp (`a4051043f` + review fix `d9dd37900`) nằm trong [kiểm chuẩn tích hợp cuối](../evaluation/geometry/runs/final-integration-release-qualification/REPORT.md#độ-phủ-và-chất-lượng). Phần bên dưới giữ kết quả kiểm kê của mốc rectangular-pyramid.

> **Kiểm kê năng lực kiến trúc toàn diện hậu merge `rectangular-pyramid`**  
> *Thời điểm kiểm kê:* 2026-09-25T16:25:00+07:00  
> *Quy tắc:* Khai thác trực tiếp từ mã nguồn thực tế, không suy luận từ báo cáo cũ, ngôn ngữ bằng chứng có giới hạn.

---

## 1. Baseline & Post-Merge Tree Parity

| Tiêu chí | Giá trị thực tế | Đánh giá |
| :--- | :--- | :--- |
| **Commit `main` (Local)** | `d3651a73902ccfac6779043ba41e4f5009cd2ff1` | PASS (Khớp remote) |
| **Commit `origin/main`** | `d3651a73902ccfac6779043ba41e4f5009cd2ff1` | PASS |
| **Merged Feature Head** | `26c1787aa75bce019a4f37f920844c63282eb9b6` | PASS (Ancestor của `main`) |
| **Merge Base** | `bb3d5dbb7a91b71c3005dbfbd0282f06c5b8b75a` | PASS |
| **Tree SHA Feature Head** | `5baea3a4f9c6a219657f88bcbb75cfe5218ac92e` | PASS |
| **Tree SHA Main Head** | `5baea3a4f9c6a219657f88bcbb75cfe5218ac92e` | PASS (Trùng khớp từng byte) |
| **`git diff --exit-code 26c1787a d3651a73`** | Rỗng (Mã thoát 0) | **TREE_BYTE_PARITY = PASS** |
| **Candidate Verification** | `freeze_evaluation_candidate.py --verify` | **PASS** (103 tệp, hash `9b4678410455b570…`) |
| **Cache Verification** | `lock_cache_identity.py --verify` | **PASS** (`CACHE_VERSION 101`) |
| **Working Tree Hygiene** | ` D frontend/public/favicon.svg` (Unstaged) | **PASS** (Bảo toàn thay đổi của người dùng) |

---

## 2. Phân Định Rõ Ràng Các Khái Niệm Kiến Trúc

Để tránh nhầm lẫn giữa các tầng trừu tượng, hệ thống định nghĩa rõ 4 cấp độ:

1. **Kernel Primitive (`app/simulation/geometry/kernel.py`):**
   - Các phép toán hình học thuần túy trên số học hữu tỉ $\mathbb{Q}^3$: `midpoint`, `translate`, `divide_segment`, `intersect_line_plane`, `intersect_plane_plane`, `intersect_line_line`, `project_point_onto_plane`, `project_point_onto_line`, `cross_section`, `the_tich_da_dien`.
   - Không chứa khái niệm tên biến, không phụ thuộc IR, không xử lý giao diện.
2. **Compiler Primitive (`app/simulation/geometry_compiler/primitives.py`):**
   - Các hàm sinh câu lệnh IR chuẩn của `SemanticProgramSpec`: `declare_point`, `construct_triangle`, `construct_polygon`, `construct_line`, `construct_segment`, `construct_segments_group`, `construct_pyramid`, `construct_prism`, `measure_quantity`, `assign_final_memory`, `memory_declaration`.
   - Đầu ra là AST chuẩn của chương trình ngữ nghĩa, được kiểm định qua `validator.py`.
3. **Compiler Rule (`app/simulation/geometry_compiler/compiler.py`):**
   - Logic suy diễn và ràng buộc hình học theo họ bài: phân xử vai các đỉnh, kiểm tra tính hợp lệ dữ kiện (`RangBuocHo`, `RangBuocPrism`, `RangBuocRectPyramid`), quyết định hệ toạ độ bố cục `LAYOUT_DERIVED`.
4. **Convenience Macro:**
   - Các hàm tiện ích cấp cao bọc nhiều primitive (ví dụ nếu có hàm gộp vừa đặt điểm vừa dựng khối). Hiện tại kiến trúc **ưu tiên dùng compiler primitive chuẩn** kết hợp compiler rule, không đưa convenience macro vào làm primitive lõi.

---

## 3. Kiểm kê Kiến trúc Thực tế (Architecture Inventory)

### A. Input và Contract
1. **Đầu vào văn bản (Text Input):**
   - Điểm vào: `POST /api/analyze`. Chuẩn hoá khoảng trắng, ký hiệu toán học, tách các span dữ kiện đề bài.
2. **Đầu vào ảnh (Image Input):**
   - Điểm vào: `POST /api/image/extract` (`app/ingestion/image_extraction.py`, `app/ingestion/image.py`).
   - Ranh giới an toàn: Provider multimodal trích xuất đề thành bản ghi cấu trúc `ImageProblemExtraction`. Server phán quyết tất định (`assess_extraction`). Khi ảnh thiếu đề chữ (`MISSING_PROBLEM_TEXT`), `apply_diagram_only_provenance_guard` cách ly dữ kiện khỏi bản công khai, buộc người học nhập lại văn bản đề bài.
3. **Analyze Schema:**
   - Lược đồ Pydantic: `input_facts`, `obligations`, `prescribed_procedure`, `geometric_relations`, `solid_topology`.
4. **RequestContract (`app/simulation/semantic_program/request_contract.py`):**
   - Bất biến sau khi server đóng băng:
     - `obligations`: danh sách nghĩa vụ sư phạm (`Obligation`).
     - `input_facts`: dữ kiện đề cho (`InputFact`).
     - `scale_binding`: chuẩn hoá thang đo tỉ lệ.
     - `source_invariants`: ràng buộc nguồn từ câu chữ đề bài do server phát (`SourceInvariant`).
     - `geometric_relations`: quan hệ hình học có cấu trúc (`GeometricRelation`).
     - `solid_topology`: cấu trúc tô-pô khối (`PrismTopologySpec | PyramidTopologySpec | None`).
     - `problem_text`: văn bản đề bài nguyên văn phục vụ kiểm tra nguồn.
5. **Topology Specifications:**
   - `PrismTopologySpec`: `solid_kind="prism"`, `base_cycle`, `top_cycle`, `correspondence`.
   - `PyramidTopologySpec`: `solid_kind="pyramid"`, `apex`, `base_cycle`, `base_shape` (`rectangle` | `square`).
6. **Structured Relations (`app/simulation/semantic_program/structured_relations.py`):**
   - `RELATION_KINDS = ("perpendicular_lines", "perpendicular_line_plane")`.
   - Chuẩn hoá đỉnh chính tắc (canonical sorted vertices), chống trùng lặp, xác thực tham chiếu về `source_invariants`.
7. **Cổng kiểm tra Grounding & Fail-closed:**
   - `NormalizedSourceInvariantGate`: kiểm tra dữ kiện nguồn trên trạng thái cuối của bộ nhớ.
   - `GroundingGate`: buộc mọi biến hình học phải truy về `source_fact_id` hoặc khai `model_assumption` hợp lệ cho toạ độ bố cục.
   - `VisualObligationCoverageGate`: đảm bảo mỗi obligation đều có đối tượng trực quan hiện diện trong Scene3D.
   - `SectionProvenanceNormalizer`: chuẩn hoá `polygon3` thành `section` khi thoả mãn quan hệ toán học với khối và mặt phẳng cắt.

---

### B. FactGraph (`app/simulation/geometry_compiler/fact_graph.py`)
1. **Loại nút (`LOAI_NUT`):** Bảng đóng:
   - `point`, `segment`, `plane`, `triangle`, `pyramid`, `prism`, `measurement_request`.
2. **Loại sự kiện (`LOAI_FACT`):** Bảng đóng:
   - `incidence`, `length`, `perpendicular_lines`, `perpendicular_line_plane`, `base_of`, `apex_of`, `lies_in_plane`, `requested_operation`.
3. **Trạng thái xuất xứ (Provenance States):**
   - `TRANG_THAI_FACT`: `GIVEN` (đề bài cho) hoặc `DERIVED` (suy ra có chứng minh).
   - `XUAT_XU_NUT`: `GIVEN`, `DERIVED`, hoặc `LAYOUT_DERIVED` (toạ độ bố cục compiler tự chọn).
4. **Bao đóng phụ thuộc (Dependency Closure):**
   - Mọi `Fact` dạng `DERIVED` bắt buộc phải có `derived_from` trỏ tới `fact_id` của các sự kiện cha.
5. **Xử lý mâu thuẫn (Contradiction Handling):**
   - Phát hiện xung đột tất định qua `kiem_mau_thuan`:
     - `INVALID_CONFLICT`: cùng một đoạn có hai độ dài khác nhau, hoặc quan hệ vừa khẳng định vừa phủ định.
     - `STRUCTURED_RELATION_CONTRADICTION`: tam giác có nhiều hơn 1 góc vuông (`MULTIPLE_RIGHT_ANGLE_VERTICES_IN_TRIANGLE`).
   - Xử lý: Ném lỗi `MauThuanFact`, kích hoạt từ chối an toàn fail-closed, tuyệt đối không lùi về LLM.

---

### C. Exact Geometry Kernel (`app/simulation/geometry/`)
1. **Biểu diễn số học:**
   - Hoàn toàn trên số hữu tỉ $\mathbb{Q}$ thông qua `Fraction`. Không sử dụng số dấu phẩy động `float` để so sánh hoặc tính toán trung gian. Không sử dụng ngưỡng $\varepsilon$.
2. **Các lớp thực thể hình học:**
   - `Point3` / `Vec3`: Vector/điểm bất biến trong $\mathbb{Q}^3$, hỗ trợ `add`, `sub`, `scale`, `dot`, `cross`, `norm_sq`.
   - `Segment3`: Đoạn thẳng hữu hạn giữa hai điểm phân biệt, có `length_sq`, `midpoint`, `vector`.
   - `Line3`: Đường thẳng vô hạn qua một điểm với vectơ chỉ phương khác không.
   - `Ray3`: Chưa có lớp riêng; hiện biểu diễn qua `Line3` hoặc `Segment3`.
   - `Plane3`: Mặt phẳng xác định qua `(point, normal)` hoặc từ phương trình hữu tỉ $ax + by + cz + d = 0$.
   - `Polygon3`: Chu trình các đỉnh `Vec3` đồng phẳng, kiểm tra không lặp đỉnh.
   - `Polyhedron`: Khối đa diện lồi xác định qua bảng đỉnh và danh sách mặt (`faces`).
   - `CurvedSolid`: Khối cong (hình cầu, trụ, nón) xác định qua tâm, trục, bán kính/chiều cao.
3. **Đại lượng vô tỉ bị cô lập (`app/simulation/geometry/radical.py`):**
   - `ExactNumber = Fraction | Radical` (căn thức dạng $a\sqrt{b}$ với $a, b \in \mathbb{Q}$).
   - Phép đo góc và khoảng cách thực hiện trên bình phương ($d^2, \cos^2 \theta$) trong $\mathbb{Q}$; chỉ lấy căn thức ở biên hiển thị hoặc biểu thức chính xác.
4. **Các phép dựng hạt nhân (`kernel.py` & `measure.py`):**
   - `midpoint`, `translate`, `divide_segment`, `intersect_line_plane`, `intersect_plane_plane`, `intersect_line_line`.
   - `project_point_onto_plane`, `project_point_onto_line`, `plane_through_point_perpendicular_to`.
   - `cross_section`: Dựng thiết diện bằng thuật toán duyệt mặt đa diện lồi, sinh bước dựng tuần tự.
   - `the_tich_da_dien`: Phân rã quạt có dấu, tính đúng thể tích cho cả đa diện lõm và lồi.

---

### D. Primitive Compiler (`app/simulation/geometry_compiler/`)
1. **Phiên bản:** `geometry-primitive-compiler/1`.
2. **Danh mục Compiler Primitives (`primitives.py`):**
   - `declare_point`: Gán toạ độ bố cục cho đỉnh (`LAYOUT_DERIVED`).
   - `construct_triangle`, `construct_polygon`: Dựng đa giác từ các đỉnh.
   - `construct_line`: Dựng đường thẳng vô hạn qua 2 điểm.
   - `construct_segment`: Dựng đoạn thẳng hữu hạn giữa 2 điểm.
   - `construct_segments_group`: Dựng nhóm đoạn thẳng hữu hạn đồng thời trong một bước.
   - `construct_pyramid`: Dựng khối chóp từ đỉnh và đáy đa giác.
   - `construct_prism`: Dựng khối lăng trụ từ 2 đáy và quan hệ tương ứng ($n \ge 3$).
   - `measure_quantity`: Biểu thức đo đại lượng hình học (`volume`, `area`, `distance`, `angle_cos_sq`, `radius`).
   - `assign_final_memory`: Gán kết quả vào biến mục tiêu (`witness`).
   - `memory_declaration`: Khai báo bộ nhớ kèm xuất xứ và giả định bố cục.
3. **Hành vi khi không hỗ trợ:**
   - Compiler trả về mã chẩn đoán đóng: `UNSUPPORTED_MISSING_FACT`, `UNSUPPORTED_EXTRA_OBLIGATION`, `UNSUPPORTED_STRUCTURED_RELATION_MISSING`, `INVALID_CONFLICT`, `INVALID_NON_POSITIVE_LENGTH`.
   - Tầng định tuyến (`routing.py`) quyết định chuyển sang `FALLBACK_TO_LLM` hoặc `REFUSE`.

---

### E. Ma Trận Đánh Giá Từng Họ Bài Toán (Problem Families Evaluation)

| Family ID | Contract | Analyze Schema | FactGraph | Compiler | Prod Route (`main`) | Scene3D | Pedagogical Trace | Browser Verified | Live Analyze | Fail-Closed |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`right_triangle_base_pyramid_volume`** | YES | YES | YES | YES | NO (`LLM_ONLY`) | YES | YES | YES | YES | YES |
| **`right_triangle_base_right_prism_volume`** | YES | YES | YES | YES | NO (`LLM_ONLY`) | YES | YES | YES | NO | YES |
| **`rectangular_base_pyramid_volume`** | YES | YES | YES | YES | NO (`LLM_ONLY`) | YES | YES | YES | NO | YES |
| **`rectangular_cuboid_and_cube_volume`** | **PARTIAL** | **YES** | NO | NO | NO | YES | NO | NO | NO | NO |
| **`regular_tetrahedron_volume`** | NO | NO | NO | NO | NO | YES | NO | NO | NO | NO |
| **`regular_pyramid_volume`** | NO | NO | NO | NO | NO | YES | NO | NO | NO | NO |
| **`oblique_prism_volume`** | NO | NO | NO | NO | NO | YES | NO | NO | NO | NO |
| **`cross_section_plane_polyhedron`** | YES | YES | NO | NO | YES (LLM) | YES | YES | PARTIAL | YES | YES |

#### Phân tích chi tiết trường hợp `rectangular_cuboid_and_cube_volume`:
- **Analyze Schema = YES:** Lược đồ `_luoc_do_solid_topology()` cho phép khai `solid_kind: "prism"` với `base_cycle` và `top_cycle` nhận mảng chuỗi độ dài bất kỳ $\ge 3$ (bao gồm chu trình 4 đỉnh).
- **RequestContract = PARTIAL:** Lớp `PrismTopologySpec` trong `request_contract.py` lưu trữ được chu trình 4 đỉnh và 4 cặp cạnh tương ứng, nhưng hiện **thiếu trường phân loại ngữ nghĩa `base_shape`** (`rectangle` | `square`) và thiếu các ràng buộc hình hộp trực giao riêng; nó chỉ đại diện cho một lăng trụ tứ giác tổng quát mà chưa định danh được đây là hình hộp chữ nhật hay hình lập phương.
- **FactGraph & Compiler = NO:** FactGraph chưa có cơ chế kiểm tra và suy luận 4 đỉnh đáy tạo thành hình chữ nhật trong lăng trụ; compiler chưa có quy tắc `RangBuocCuboid`.

---

### F. Độ Bao Phủ Ngữ Nghĩa Của Renderer (Renderer Semantic Coverage)

| Đối tượng ngữ nghĩa | Trạng thái hiển thị | Chi tiết triển khai phía Frontend |
| :--- | :--- | :--- |
| **Point (Điểm)** | SUPPORTED | `point_marker`: Sphere mesh và nhãn chữ 3D bằng HTML billboard. |
| **Finite Segment (Đoạn thẳng)** | SUPPORTED | `segment`: Đoạn thẳng nối 2 đầu mút hữu hạn, không kéo dài vô tận. |
| **Infinite Line (Đường thẳng)** | SUPPORTED | `line`: Cắt theo bán kính bounding sphere của cảnh. |
| **Ray (Tia)** | PARTIAL | Chưa có render hint `ray` riêng; hiện mô phỏng qua `line` hoặc `segment`. |
| **Polygon / Base Region (Đáy)** | SUPPORTED | `polygon` / `mesh`: Tô mờ đa giác đáy với opacity 0.16 (nổi bật 0.35 khi chọn). |
| **Plane (Mặt phẳng)** | SUPPORTED | `surface`: Mặt phẳng bán trong suốt có viền khung giới hạn. |
| **Solid (Khối đa diện)** | SUPPORTED | `mesh`: Bề mặt đa diện mờ kết hợp khung dây wireframe. |
| **Visible / Hidden Edge (Khuất)** | SUPPORTED | `duongHaiLuot`: Tự động phân tách nét liền (thấy) và nét đứt (khuất). |
| **Perpendicular Marker (Góc vuông)** | SUPPORTED | Khung vuông góc tại chân đường cao nếu là chiều cao (`laChieuCao`). |
| **Provenance Highlight (Nhân quả)**| SUPPORTED | Chọn readout/vật thể -> Highlight toàn bộ chuỗi nhân quả màu `--accent-orange`. |
| **Step Scrubbing (Tua bước dựng)** | SUPPORTED | Slider timeline cho phép xem lại từng bước từ ban đầu tới hoàn tất. |

*Đánh giá hiện trạng kiểm chứng trình duyệt cho Cuboid:*
- Renderer đã có sẵn các primitive cần thiết (`mesh`, `segment`, `point_marker`, `polygon`).
- **`cuboid browser evidence` chưa được thiết lập** (chưa có kịch bản Playwright replay và contact sheet kiểm chứng hiển thị cho hình hộp chữ nhật/lập phương).

---

## 4. Kiểm kê Năng lực Hình học Tổ hợp (Composite Geometry Readiness)

### A. Đánh giá RequestContract
- **Hỗ trợ nhiều khối:** `RequestContract` hiện tại chỉ có duy nhất **MỘT trường đơn**:
  ```python
  solid_topology: PrismTopologySpec | PyramidTopologySpec | None = None
  ```
  Hệ thống **chưa hỗ trợ danh sách `solid_topologies: list[...]`** hoặc cấu trúc cây/đồ thị khối (SceneGraph).
- **Hỗ trợ phối hợp Solid + Sphere + Plane:** Chưa có `SphereTopologySpec`. Mặt phẳng (`plane`) hiện chỉ xuất hiện qua danh sách `input_facts` hoặc `geometric_relations`, chưa có định danh topology chuẩn hoá cho bài toán tổ hợp khối đa diện và mặt cầu.
- **ID thực thể & Chia sẻ điểm/mặt:** Hệ thống hỗ trợ ID ổn định (`node_id`) cho điểm và mặt. Điểm chung (shared points) giữa hai khối có thể khai báo qua cùng nhãn chữ (ví dụ $A, B, C$ vừa là đỉnh chóp vừa nằm trên mặt cầu).
- **Quan hệ xuyên đối tượng (Cross-object relations):** Hiện chỉ có `perpendicular_lines` và `perpendicular_line_plane`. Chưa có các quan hệ khối-khối hay khối-mặt cầu.

### B. Đánh giá FactGraph
- **Nút:** `LOAI_NUT` chỉ bao gồm 7 loại đơn lẻ, hoàn toàn vắng mặt các hình cong như `sphere`, `cylinder`, `cone`.
- **Quan hệ tổ hợp:** `LOAI_FACT` hoàn toàn chưa có các vị từ tổ hợp:
  - `solid_inside_solid`
  - `point_on_sphere`
  - `inscribed_in` (nội tiếp)
  - `circumscribed_about` (ngoại tiếp)
  - `tangent` (tiếp xúc)
  - `intersects` (cắt nhau)
  - `concentric` (đồng tâm)
  - `plane_section_of`
- **Dependency Closure:** Chưa thể truy vết xuất xứ xuyên qua ranh giới giữa hai khối đa diện hoặc giữa đa diện và mặt cầu.

### C. Đánh giá Compiler & Scene3D
- **Compiler:** `compiler.py` chỉ thiết kế để sinh ra đúng một khối `khoi_chop` hoặc `khoi_lang_tru`. Chưa có logic giải hệ toạ độ đồng thời cho hai khối (ví dụ tính tâm và bán kính mặt cầu ngoại tiếp từ các đỉnh của chóp).
- **Scene3D Renderer:** 
  - Tầng hiển thị Scene3D (`scene3d.py` và `scene3d-view.tsx`) nhận danh sách `objects` phẳng. Nó **đã có khả năng hiển thị đồng thời** nhiều loại đối tượng khác nhau (minh chứng qua fixture `scene3d-circumsphere-fixture.json` chứa cả `solid` và `curved_solid`).
  - Tuy nhiên, độ trong suốt (opacity) và thứ tự hiển thị (render order / depth write) giữa hai khối lồng nhau chưa được kiểm thử toàn diện, dễ dẫn đến hiện tượng z-fighting hoặc che khuất hoàn toàn khối bên trong.

### D. Kết Luận Phân Loại Năng Lực Tổ Hợp

```
COMPOSITE_GEOMETRY_STATUS = SINGLE_SOLID_ONLY
```

*(Lý do: Tầng RequestContract và GeometryCompiler bị đóng cứng ở mô hình 1 khối duy nhất `solid_topology`. Mặc dù renderer Scene3D có tiềm năng hiển thị đa đối tượng, hệ thống vẫn ở mức `SINGLE_SOLID_ONLY` cho tới khi cấu trúc hợp đồng được mở rộng).*

**Lộ trình chuyển đổi (Migration Path):**
1. Mở rộng `RequestContract` từ `solid_topology: SingleSpec | None` thành danh sách `solid_topologies: list[TopologySpec]`.
2. Bổ sung `SphereTopologySpec` vào lược đồ Analyze và Contract.
3. Bổ sung quan hệ `inscribed_in` / `circumscribed_about` vào `RELATION_KINDS`.
4. Mở rộng FactGraph hỗ trợ nút `sphere` và các fact liên kết khối.

---

## 5. Phân Loại Khoảng Trống (Gap Classification)

1. `MISSING_CONTRACT`: 
   - Thiếu quan hệ song song (`parallel_*`) và tâm đa giác đáy (`center_of_polygon`) trong `RequestContract`.
   - Cấu trúc multi-object topology collection cho hình học tổ hợp (chóp nội tiếp mặt cầu).
2. `MISSING_RELATION`: 
   - `structured_relations` chưa có quan hệ tỉ lệ độ dài (trung điểm, trọng tâm, tỉ số) và góc giữa đường-mặt.
   - Chưa có quan hệ đa đối tượng (`inscribed_in`, `circumscribed_about`, `tangent`, `concentric`).
3. `MISSING_EXACT_GEOMETRY`: 
   - Thiếu lớp `Ray3` độc lập; kernel `Vec3` chưa có toạ độ chứa căn thức (`RadicalVec3`) cho chóp tam giác đều.
4. `MISSING_PRIMITIVE`: 
   - Thiếu `construct_regular_pyramid` dựng chóp đều từ tâm đáy và chiều cao.
5. `MISSING_COMPILER_RULE`: 
   - Compiler chưa có quy tắc phân xử hình hộp chữ nhật / hình lập phương (specialization của `construct_prism`).
   - Compiler chưa có quy tắc phân xử chóp đều (tính toạ độ tâm đáy từ các đỉnh đáy).
6. `MISSING_PRODUCTION_ROUTING`: 
   - `DEFAULT_MODE` trên nhánh chính vẫn là `LLM_ONLY` (compiler chưa bật mặc định).
7. `MISSING_TRACE`: 
   - Chưa có trace sư phạm cho các bài toán dựng thiết diện tự động và tính khoảng cách từ compiler.
8. `MISSING_RENDERER_SEMANTICS`: 
   - Thiếu ký hiệu góc nhị diện 3D và render hint riêng cho tia.
9. `MISSING_BROWSER_EVIDENCE`: 
   - Chưa có bộ visual contact sheet tự động Playwright cho họ lăng trụ đứng tam giác vuông.
   - Chưa có bộ visual contact sheet cho họ hình hộp chữ nhật.
10. `MISSING_LIVE_EXTRACTION_EVIDENCE`: 
    - Chưa đo lường live provider với các hợp đồng mở rộng gần đây (`PrismTopologySpec`, `PyramidTopologySpec`).
