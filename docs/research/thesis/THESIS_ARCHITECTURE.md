# THESIS_ARCHITECTURE — kiến trúc hệ thống đã đóng băng

> **Phạm vi tài liệu này.** Mô tả **hệ đang chạy** tại trạng thái
> `IMPLEMENTATION_FROZEN_FOR_THESIS` (2026-09-02). Viết từ mã nguồn đã đóng
> băng, không từ tài liệu cũ. Diễn giải bằng chứng (tuyên bố ↔ evidence ↔ giới
> hạn) thuộc **`docs/research/CLAIM_EVIDENCE_MAP.md`** — ở đây **không chép số benchmark**.
>
> Mọi đường dẫn dưới đây tồn tại trong repo tại bản đóng băng. Kiến trúc **cũ**
> (miền Tin học: catalog, DSL, 24 target) đã gỡ; nó chỉ được nhắc khi cần giải
> thích *vì sao* một ranh giới có hình dạng hiện tại.

---

## A. Ranh giới hệ thống

**Đầu vào:** một đề toán hình học không gian bằng tiếng Việt (Toán 11–12).

**Đầu ra:** một *mô phỏng 3D chạy được* — chuỗi bước dựng hình tất định, đại
lượng tính **chính xác** (hữu tỉ + căn thức), và một cảnh 3D tua được theo bước.

**Ngoài phạm vi, có chủ đích:**

- mọi miền không phải hình học không gian → `unsupported` + `out_of_scope`,
  **0 lượt gọi model**;
- khối **không lồi**;
- **hình thành khối bằng phép quay / quét / chuyển động liên tục** —
  `OUTSIDE_CURRENT_MODEL`. `construct_curved_solid` là một bước **nguyên tử**:
  1 câu lệnh → 1 bước trace → 1 khung. Không có dãy quét nào để xem;
- kéo–thả liên tục kiểu GeoGebra: nó phá song ánh `frame k ⇔ trace[k]`
  (bất biến #31), nên tương tác là **chọn và tua**, không phải kéo tự do;
- đánh giá tác động lên người học — chưa đo.

⚠️ **"Không mặt cong" ĐÃ HẾT ĐÚNG** (2026-09-03, `169b8ef`). Mặt cầu · trụ ·
nón có nền tất định ở `geometry/curved.py`, khai bằng **ba điểm hữu tỉ** nên
toạ độ ở lại ℚ³ kể cả khi bán kính vô tỉ. Phân biệt hai câu khác nhau,
`product_capability.py` là thẩm quyền:

| | trạng thái |
|---|---|
| **năng lực HỆ** (IR + kernel + vẽ) cho cầu/trụ/nón | `CLOSED` |
| **năng lực SẢN PHẨM** `ball` · `cylinder` · `cone` | **`foundation_only`** — hệ đóng, offline 2 bài mẫu mỗi loại, **mô hình chưa đo** |
| `solid_of_revolution` · `composite_subtractive` · `curved_oblique_section` | `unsupported`, có lý do ghi kèm |

`foundation_only` nghĩa là **nút chưa được bật cho người học**: chưa lượt tổng
hợp cong nào của mô hình đạt `servable` trên bất kỳ artifact nào.

---

## B. Kiến trúc runtime

```mermaid
graph TD
  U["Người học · Frontend<br/>SimulationWorkspace"] --> G1
  G1["Cổng miền + đường thực thi<br/>domain_profile.co_duong_thuc_thi"] --> A
  A["Geometry Analyze<br/>stage_semantic_analyze"] --> RC
  RC["RequestContract<br/>nghĩa vụ ĐÓNG BĂNG"] --> S
  S["Tổng hợp Semantic Program<br/>stage_semantic_program"] --> N
  N["Chuẩn hoá + thẩm định tĩnh<br/>contract · hoisting · ir_static_check"] --> GG
  GG["Grounding + trung thực năng lực<br/>grounding_gate · coverage_gate"] --> I
  I["Interpreter tất định<br/>interpreter → geometry kernel"] --> CK
  CK["Checker chính xác<br/>GEOMETRY_CHECKERS · postconditions"] --> T
  T["Trace · envelope · transport<br/>pipeline_adapter · scene3d"] --> R
  R["Scene3D + tương tác<br/>Scene3DExplorer"]

  G1 -.->|"không phải hình học<br/>hoặc không có checker"| X["Từ chối có cấu trúc"]
  GG -.->|"dữ kiện không truy được về đề"| X
  CK -.->|"hậu điều kiện sai"| X

  classDef llm fill:#fde8d7,stroke:#c2703d,color:#000
  classDef det fill:#dbe9f5,stroke:#3d6ea3,color:#000
  classDef stop fill:#f3d7d7,stroke:#a33d3d,color:#000
  class A,S llm
  class G1,RC,N,GG,I,CK,T,R det
  class X stop
```

**Vùng cam = LLM. Vùng xanh = tất định. Vùng đỏ = fail-closed.**
Chỉ **hai** nút màu cam, và cả hai nằm trước khi có bất kỳ toạ độ nào.

Cổng vào HTTP: `backend/app/main.py` — `/api/analyze`, `/api/explain`,
`/api/health`, `/api/diagnostics/runtime`, `/api/diagnostics/semantic`.
Điều phối: `backend/app/ai/pipeline.py::run_pipeline` →
`_chay_duong_hinh_hoc`. Phán quyết tất định gom về **một cửa**:
`backend/app/simulation/semantic_program/route.py::verify_and_compile`.

---

## C. Ranh giới LLM ↔ tất định (R0)

Đây là **luận điểm** của đề tài, không phải một chi tiết kỹ thuật.

| | LLM sở hữu | Hệ tất định sở hữu |
|---|---|---|
| Ngôn ngữ | đọc đề, trích dữ kiện thành `RequestContract` | — |
| Chương trình | **tổng hợp** `SemanticProgramSpec` ứng viên | lược đồ, thẩm định tĩnh, chuẩn hoá |
| Dữ liệu | — | grounding: dữ kiện phải truy được về đề |
| Thực thi | — | interpreter + nhân hình học |
| Con số | — | toạ độ, khoảng cách, góc, thể tích — **chính xác** |
| Đúng/sai | — | 10 checker + hậu điều kiện |
| Hình ảnh | — | trace → khung hình → cảnh 3D |

Cách nói đúng: **LLM tổng hợp một chương trình ngữ nghĩa có cấu trúc; các tầng
tất định kiểm chứng, thực thi và dẫn xuất trace/cảnh 3D.**

Cách nói **sai** (và vì sao): *"LLM tạo hoạt hình"* — LLM không phát ra một
khung hình nào; *"LLM tính đáp án"* — mọi đại lượng do `simulation/geometry/`
tính bằng số học chính xác. Sau bước tổng hợp **không còn lượt gọi nào**;
`MAX_SEMANTIC_PROGRAM_ATTEMPTS = 3` chặn ngay ở call graph.

---

## D. Semantic Program — IR chạy được

`backend/app/simulation/semantic_program/contract.py` · `SPEC_VERSION = 1.0`.
Mô hình Pydantic là **nguồn**; JSON Schema sinh ra bằng
`scripts/export_semantic_program_schema.py` (ghi **hai bản**: `docs/schemas/`
và `frontend/src/simulations/domains/semantic/`, khoá byte-đối-byte bởi
`tests/semantic_program/test_schema_sync.py`).

Thẩm quyền kiểu nằm ở **một chỗ** — `ir_static_check.py`: `_CHU_KY` (chữ ký
biểu thức) · `_KIEU_DUNG` (phép dựng sinh ra gì) · `_TOAN_HANG_LENH` (ô toán
hạng nhận gì); phép đo ở `measure_contract.BANG_PHEP_DO`. Prompt, validator và
thẻ văn phạm (`grammar_card.py`) đều **dẫn xuất** từ đó — không bảng nào gõ tay.

Năng lực hiện tại (dẫn từ `runtime_identity()`, không chép tay — kiểm bằng
`GET /api/diagnostics/runtime`; đo lại 2026-09-04):

- **10 biểu thức** — `divide_segment`, `intersect_line_line`,
  `intersect_line_plane`, `intersect_plane_curved`, `intersect_plane_plane`,
  `midpoint`, `plane_perpendicular_to_line`, `project_onto`, `translate`,
  `vector_from_points`;
- **7 câu lệnh dựng** — `construct_point`, `construct_line`, `construct_plane`,
  `construct_polygon`, `construct_section`, `construct_solid`,
  **`construct_curved_solid`**;
- **7 phép đo** — `distance`, `angle_cos`, `angle_cos_sq`, `volume`, `area`,
  **`radius`**, **`lateral_area`**;
- **10 nghĩa vụ có checker** — xem §F.

⚠️ **Đo được ≠ hỏi được.** `area` và `lateral_area` **không** có mặt trong
`OBLIGATION_KINDS`, nên `analyze_contract` loại im lặng một nghĩa vụ mang hai
kind ấy (l.489). Chương trình tính được diện tích, nhưng **đề không hỏi được
nó theo cách kiểm chứng được**. Đây là khoảng trống hợp đồng đã biết, chưa đóng.

**Mọi toán hạng hình học là một TÊN.** Không có toạ độ thô trong IR: mô hình
viết `midpoint(of="AB")`, không viết `midpoint([1,2,3])`. Đây là chỗ ranh giới
R0 được thi hành bằng lược đồ chứ không bằng lời dặn. Hai cơ chế công thái
(`hoisting.py` nâng biểu thức lồng thành binding tạm;
`contract.canonical_geometry_name` bóc `{"kind":"var"}`) làm ô TÊN dễ viết
đúng mà **không** nới ranh giới — chúng cố ý không gộp làm một.

### Bài mới ≠ mã mới

Một bài toán mới **không đòi hỏi thay đổi mã nguồn** nếu nó biểu diễn được
bằng IR hiện có: LLM **kết hợp** các primitive tổng quát ở trên thành một
chương trình mới. Runtime đứng yên qua bốn wave đề mới, và
`PROBLEM_FAMILY_SPECIAL_CASES = 0` (quét AST mã sản phẩm) là bằng chứng không
có nhánh nào rẽ theo *dạng bài*.

Ba điều **không** được suy ra từ đó: hệ **không** hỗ trợ mọi bài hình học THPT;
hệ **không** tự mở rộng IR; mô hình **không** viết module mới cho dạng bài lạ.
Bài nằm ngoài IR bị **từ chối**, không được xấp xỉ.

---

## E. Nhân hình học chính xác

`backend/app/simulation/geometry/` — **bốn tầng một chiều**, không có cạnh ngược:

```
exact.py  ─→  predicates.py  ─→  kernel.py  ─→  measure.py
(Fraction,      (thuộc, song song,   (giao tuyến,    (khoảng cách,
 radical.py)     vuông góc, đồng      thiết diện       góc, thể tích)
                 phẳng)               section.py)
```

**Không có `float` trong miền hình học.** Số hữu tỉ dùng `Fraction`; căn thức
dùng `Radical` (`radical.py`). Đáp số ra đúng dạng `√3`, `3√89/5` — không phải
`1.7320508`. Đó là điều kiện để checker phán đúng/sai được, thay vì so sánh
trong một dung sai tự đặt.

Cầu nối IR ↔ nhân: `semantic_program/geometry_exec.py`.

**Oracle kiểm định cài ĐỘC LẬP** ở
`docs/evaluation/geometry/custodian/geometry_oracle.py` — cố ý dùng thuật toán
**khác** kernel. Một oracle chia chung mã với thứ nó kiểm thì nó chỉ xác nhận
mã đó nhất quán với chính nó.

---

## F. Thẩm định, grounding và trung thực năng lực

`route.verify_and_compile` chạy các cổng theo **thứ tự có ý nghĩa**:

1. **Grounding** (`grounding_gate.py`) — chương trình lấy dữ liệu ở đâu ra. Sai
   ở đây thì mọi kiểm định sau đều đang kiểm một bài *khác* với đề. Hỏng ⇒
   `INPUT_NOT_GROUNDED`.
2. **C₁a — phủ cấu trúc** (`coverage_gate.check_structural_coverage`) trước khi
   chạy: chương trình có *đường* tạo ra thứ đề hỏi không.
3. **Thẩm định tĩnh** (`ir_static_check.kiem_tinh`) ngay trước kernel — toán
   hạng chưa dựng, sai kiểu, tỉ lệ hỏng đều đọc được từ chính chương trình.
   Bắt ở đây thay vì chết ở runtime.
4. **Thực thi** (`interpreter.py`), có ngân sách.
5. **C₁b — phủ đã hiện thực** — witness có **thật sự** xuất hiện trong lượt
   chạy này không.
6. **Bất biến nguồn + C₂ hậu điều kiện** (`postconditions.py`) — server sở hữu.
7. **Transport** (`transport.py`) rồi **bề mặt học sinh**
   (`learner_surface.py`).

### Trung thực năng lực

C₁a phân biệt **hai** mức hỏng, và việc không gộp chúng là có chủ đích:

| mã | nghĩa | xử lý |
|---|---|---|
| `REQUESTED_OPERATION_UNCOVERED` | không có đường tạo witness | **chặn** |
| `SEMANTIC_VERIFICATION_UNAVAILABLE` | có đường, nhưng thiếu checker | **đi tiếp**, `servable = False` |

Gộp hai mức lại sẽ bóp hai tỉ lệ khác nhau của khoá luận thành một, và bóp một
cách câm: bài *chạy được nhưng chưa kiểm định được* sẽ bị khai là *không làm
được*. `servable` — chứ không phải `executable` — là thứ duy nhất quyết định có
phát canonical hay không.

**Mười checker tất định** (`geometry_obligations.GEOMETRY_CHECKERS`, đo lại
2026-09-04): `point_on_line`, `point_on_plane`, `parallel`, `perpendicular`,
`coplanar`, `distance`, `angle`, `volume`, `section_matches`, **`radius`**.

---

## G. Trace → Scene3D

Interpreter sinh **trace**: mỗi bước mang `memory_snapshot` ngữ nghĩa thuần.
`visual_adapter.py` dẫn xuất **khung hình** với song ánh **`frame k ⇔ trace[k]`**
(bất biến #31) — điều kiện để "tua tới bước 5" có nghĩa xác định. `pacer.py` sở
hữu ngân sách **trình bày**, tách hẳn ngân sách **thực thi**; gộp hai ngân sách
là bỏ mất một trong hai.

`scene3d.py` phát cảnh; bảng `RENDER_HINT` của nó khoá đồng bộ với
`frontend/src/simulations/domains/geometry/scene3d-model.ts::RENDER_KINDS`
(`tests/geometry/test_scene3d_ts_sync.py`). Thiếu một nhánh ở phía TS thì
renderer **im lặng bỏ qua** đối tượng — chế độ hỏng đã xảy ra thật, nên nó có
test khoá hai chiều.

Mọi vật dựng mang `producer`/`depends`: cảnh nói được *bước nào tạo ra nó* và
*nó phụ thuộc cái gì*. Không có đường ngược từ renderer về state.

---

## H. Tương tác phía frontend

`store.loadEnvelope` → `module.validateConfig` → `module.init` → state.
`SimulationWorkspace.tsx` gắn `Scene3DExplorer` khi envelope mang một `scene3d`
hợp lệ (`hopLeScene3D`) — mặt 3D **không** đi qua registry; registry chỉ giữ
`generic.semantic_program`, `simulation_id` duy nhất sản phẩm phát ra.

Renderer **chỉ đọc** state. Bố cục và camera thuộc renderer; ngữ nghĩa thuộc
engine — không bao giờ đảo. Mở lại một bài từ lịch sử đi thẳng vào engine tất
định với **0 lượt gọi AI** (bất biến #17).

Bề mặt học sinh nói tiếng Việt; định danh kỹ thuật (`simulation_id`,
reason_code, tên trường) **không được** lọt lên UI — khoá bởi
`components/ui-hygiene.test.ts`.

---

## I. Hành vi fail-closed

Hệ **không đoán**. Mỗi chỗ dừng đều trả một từ chối *có cấu trúc*: giai đoạn
dừng + `failure_category` + `ErrorCode` + thông điệp tiếng Việt cho người học.

```mermaid
sequenceDiagram
  participant U as Người học
  participant API as main.py
  participant P as pipeline
  participant L as LLM
  participant R as route.verify_and_compile
  U->>API: POST /api/analyze (đề hình học)
  API->>P: run_pipeline
  P->>P: dò miền + co_duong_thuc_thi (tất định, 0 lượt gọi)
  P->>L: stage_semantic_analyze
  L-->>P: RequestContract (đóng băng)
  P->>L: stage_semantic_program (≤3 lượt)
  L-->>P: SemanticProgramSpec ứng viên
  P->>R: contract + spec
  R->>R: grounding → C₁a → tĩnh → chạy → C₁b → C₂ → transport
  R-->>P: outcome (servable)
  P-->>API: ValidatedSimulationEnvelope + scene3d
  API-->>U: cảnh 3D tua được theo bước
```

**Đường từ chối** — ví dụ ca demo `n4`: chương trình trích dẫn một dữ kiện
**không có** trong `RequestContract`. Cổng grounding chặn *trước khi* thực thi,
trả `INPUT_NOT_GROUNDED` kèm danh sách trích dẫn không truy được. Người học
thấy một lời từ chối đọc được; hệ **không** dựng một cảnh minh hoạ cho đáp án
mà nó không chứng minh được. Ba biến thể fail-closed khác: sai miền
(`out_of_scope`, 0 lượt gọi) · đề không ánh xạ tới nghĩa vụ có checker
(`not_simulation_suitable`, 0 lượt gọi) · hậu điều kiện sai sau khi chạy.

`audit_demo_crash_surface.py` kiểm sáu biên và đo **0 đường ném ra ngoài**: mỗi
biên từ chối *đúng kiểu của nó*, không có biên nào thành lỗi 500.

---

## J. Phạm vi và giới hạn

Giới hạn đã chốt (chi tiết + bằng chứng: `3fd0e8f07^:docs/legacy/research/THESIS_READINESS.md` §4):

| giới hạn | trạng thái |
|---|---|
| `CONTROL_FLOW_DEFINITE_ASSIGNMENT` | **PARTIAL** |
| `ANALYZE_SOURCE_FACT_COMPLETENESS` | **PARTIAL** |
| ~~`SECTION_COPLANAR_EDGE_GAP`~~ — mặt phẳng cắt chứa trọn ≥1 cạnh của khối (*từng xếp nhầm là `SECTION_VERTEX_INTERSECTION_GAP`*) | **CLOSED 2026-09-02** |
| chỉ khối **lồi** | giới hạn phạm vi hiện tại |
| mặt cong: hệ CLOSED, sản phẩm `foundation_only` | xem §A — mô hình chưa đo |
| hình thành khối bằng quay/quét liên tục | `OUTSIDE_CURRENT_MODEL`, xem §A |
| `CURRICULUM_SUPPORT` | **PARTIAL** — phủ một phần, có chủ đích |
| `LEARNER_IMPACT_NOT_EVALUATED` | **OPEN / ngoài phạm vi** |

Về `ANALYZE_SOURCE_FACT_COMPLETENESS`: quan sát được là **`n1` có 3 dữ kiện toạ
độ, `n2` có 4, `n3`/`n4` không có dữ kiện toạ độ nào** trong các lượt đã ghi.
Không kết luận *ngẫu nhiên*, *hệ thống*, *ổn định* hay *không ổn định* — độ ổn
định **không được đo**, và không được đo **vì quyết định phạm vi**
(`ANALYZE_STABILITY = NOT_MEASURED_BY_SCOPE_DECISION`).

Về `translate`: nó là **`CANONICAL_ERGONOMIC_PRIMITIVE`**, với
`PRE_EXTENSION_SEMANTIC_EXPRESSIBLE = YES` — nghĩa là mọi thứ nó viết được đã
biểu diễn được trước khi có nó. Nó giảm ma sát tổng hợp và ma sát lược đồ,
**không** mở thêm năng lực toán học nào. Đừng gọi nó là "năng lực hình học mới".

Về ca `n3`: **không dùng làm bằng chứng tính đúng ngữ nghĩa**, vì oracle số học
của nó không phân biệt được hai cách dựng khác nhau. Điểm số lịch sử giữ
nguyên, không hồi tố (`3fd0e8f07^:docs/legacy/research/THESIS_READINESS.md` §3).

---

## Tài liệu liên quan

| cần gì | đọc file nào |
|---|---|
| tuyên bố ↔ bằng chứng ↔ giới hạn | `docs/research/CLAIM_EVIDENCE_MAP.md` |
| kịch bản trình bày demo | `docs/research/thesis/THESIS_DEMO.md` |
| trạng thái vận hành cuối | [trạng thái hiện hành](../../CURRENT_STATE.md) |
| module nào ở đâu, ai sở hữu gì | `graphify query` hoặc `graphify explain`, cùng [trách nhiệm từng tầng](../../architecture/overview.md#3-layer-ownership--dependency-direction-do-not-invert) |
| bất biến đánh số + anti-pattern | [bất biến kiến trúc](../../architecture/overview.md#4-enforced-core-invariants) và [chuẩn kỹ thuật](../../RULES.md#5-chuẩn-kỹ-thuật-bền-vững-permanent-engineering-contract) |
| bằng chứng của các wave đã qua | `docs/evaluation/**` (đông cứng, không sửa) |
