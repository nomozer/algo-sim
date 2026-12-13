# RULES.md — Luật cứng + AGENT BOOTSTRAP + SCOPE GUARD

**Đây là tài liệu agent đọc ĐẦU TIÊN.** Nó giữ ba vai trò canonical: *agent
bootstrap* (§1–§2), *scope guard* (§3), và *luật cứng* (§4). Tài liệu được Git
quản lý — nó là **nguồn có thẩm quyền**; `CLAUDE.md` (bị gitignore) chỉ là con
trỏ local.

Bản thiết kế gốc v0.3 của hệ Tin học (tầng sandbox chạy code, kịch bản vẽ do AI
sinh — chưa/không xây) đã gỡ khỏi kho ở run `docs-cleanup`; chỉ còn trong git
history, **không dùng cho quyết định implementation**.

## 1. Thứ tự đọc bắt buộc trước mọi thay đổi không tầm thường

0. `AGENTS.md` (entry point) và **File này** (`docs/RULES.md`) — bootstrap + phân loại phạm vi.
1. `docs/AI_CONTEXT_BUNDLE.md` — bản tóm tắt ngữ cảnh bàn giao phiên (handoff).
2. `docs/ARCHITECTURE_MAP.md` — bản đồ kiến trúc, bất biến đánh số, anti-pattern.
3. `docs/CURRENT_STATE.md` — danh tính kho mã, milestone, baseline test, scope freeze.
4. `docs/OPEN_ISSUES.md` — danh mục các vấn đề kỹ thuật đang mở.
5. `docs/ROADMAP.md` — lộ trình ưu tiên khóa luận (P0–P6).
6. `docs/CORRECTNESS.md` — mô hình đúng đắn canonical ↔ learner.
7. `docs/COVERAGE.md` — nguyên tắc sư phạm; §1 trỏ tới độ phủ và câu bị cấm hiện hành
   (`research/GEOMETRY_CURRICULUM_COVERAGE.md`, `research/CLAIM_EVIDENCE_MAP.md` §3).
8. `docs/CODE_INDEX.md` — **cái gì đã tồn tại ở đâu** (chống viết trùng).
9. `docs/EVIDENCE_INDEX.md` — tra cứu báo cáo và artifact kiểm chứng.
10. **Code và test thật.**

> Nếu tài liệu mâu thuẫn với code/test về việc hệ **đang làm gì**: **CODE/TESTS
> THẮNG** — sửa tài liệu, không bẻ code theo tài liệu. Nếu chỗ sai thuộc *update
> policy* của `CODE_INDEX.md`, sửa luôn; nếu không, báo là stale entry. Nhưng
> code/test chỉ là **cơ sở tái hiện**, không phải thẩm quyền về việc hệ **phải làm
> gì**: chúng có thể sai và cần sửa, và không bao giờ là lý do để bỏ qua yêu cầu
> sản phẩm.

**Không được nói "đã đọc" nếu chưa thực sự mở file.**

## 2. PRE-FLIGHT — báo cáo trước khi sửa dòng code đầu tiên

Chạy trước:

```
git branch --show-current
git rev-parse HEAD
git status --short
```

Việc mới chỉ rẽ nhánh từ `main` đã tích hợp và cập nhật, và đánh số wave lại từ W1 trong việc ấy; định danh đầy đủ
`<task-slug>-wNN` (luật: `docs/evaluation/RUN_NAMING.md`).

Rồi báo đủ các mục sau. Chỉ **sau** PRE-FLIGHT mới được sửa code:

```
Active branch:
HEAD:
Working tree:
Current milestone:
Task classification:            (CORE / SUPPORTING / DEEP_HARDENING / OUT_OF_SCOPE)
Thesis relevance:
Existing related modules:
Existing functions/classes that may be reused:
Source of truth:
Files expected to change:
Contract/cache/history impact:
Duplicate implementation risk:
Dependency-cycle risk:
Scope-creep risk:
Smallest sufficient implementation:
Explicitly excluded work:
Stop conditions:
```

### 2b. Checklist chống viết trùng (bắt buộc trước khi thêm function/class/module/schema)

1. Search **đúng tên**: `rg -n "<symbol>" backend frontend`.
2. Search **cùng trách nhiệm nhưng khác tên** (từ khoá nghiệp vụ).
3. Search **callers/dependencies** để biết ai đang dùng abstraction sẵn có.
4. Đối chiếu `docs/CODE_INDEX.md`.
5. Liệt kê ít nhất các ứng viên có thể REUSE.

Có thành phần tương đương → **reuse / extend**, không tạo bản song song, không
đổi tên chỉ để đẻ file mới. Chỉ CREATE khi trách nhiệm **thực sự khác**, không
phá single source of truth, hướng phụ thuộc đúng, và **đã giải thích vì sao
abstraction hiện có không phù hợp**.

Post-flight phải ghi: **reused modules · created modules · duplicate check result**.

## 3. SCOPE GUARD — phân loại phạm vi trước mọi task

Tên đề tài (giữ nguyên chính xác):

> **Nghiên cứu và xây dựng hệ thống mô phỏng 3D hình học không gian**
>
> ⚠️ TÊN CANONICAL, nguồn GVHD, chốt **2026-08-24** —
> `STATUS_LEDGER §0-2026-08-24`. Nội dung: hình học không gian Toán 11–12.
> Mục tiêu sản phẩm là **mô phỏng 3D hình học không gian tương tác**, không phải
> hệ thống tự động giải và chứng minh mọi bài toán.
>
> **Mọi tên trước đó đã hết hiệu lực**, kể cả bản Tin học THPT từng treo ở
> chính mục này kèm chữ *"canonical (chốt 2026-08-18)"*. Đề Tin học, danh mục
> 24 target, `catalog.py` và DSL của nó **đã gỡ khỏi mã nguồn** (ba đợt xoá,
> truy vết ở `CODE_INDEX.md §0j`) — doc nào còn mô tả chúng là đang nói về mã
> không tồn tại.
>
> **Vai trò của LLM trên kiến trúc sản phẩm chính thức hiện hành (`Hybrid /4`):**
> - **Tuyến sản phẩm mặc định của `POST /api/analyze` (`HYBRID_ROUTE_MODE = local-only-scoped`; `staging-replay` cho replay offline dev/test):**
>   `Vietnamese Problem → Model 1 (TypedFactNext /2) → Source Gate → FactGraph → Planner /26 → Registry /33 → Exact Kernel /24 → Adapter /4 → Scene3D + Construction Steps + Results`
>   Model 1 chỉ trích xuất **JSON Typed Facts** theo hợp đồng **`TypedFactNext /2`** (`typed-fact-next/2`, qua `bridge_v2`) kèm trích dẫn nguyên văn câu đề (`0` cloud API call ở mặc định sản phẩm; các chế độ cloud/legacy `live`, `local-first`, `local-shadow`, `off` đã ngừng và fail-closed HTTP `503 INVALID_HYBRID_ROUTE_MODE`) → **Source Gate** (`registry.kiem_nguon`) đối chiếu câu đề → **FactGraph & Planner `/26`** tự chọn và phối hợp tất định các hàm trong **Registry `/33`** → **Exact Kernel `/24`** tính toán hình học chính xác (`Fraction`, `Radical`, metric Gram) → **Adapter `/4`** xuất `Scene3D`, các bước dựng liên tục và kết quả (xem
>   [`architecture/HYBRID_B_TARGET_ARCHITECTURE_DECISION.md`](architecture/HYBRID_B_TARGET_ARCHITECTURE_DECISION.md)
>   và [`architecture/TEXT_TO_GEOMETRY_FUNCTIONS_CONTRACT.md`](architecture/TEXT_TO_GEOMETRY_FUNCTIONS_CONTRACT.md)).
> - **Đã gỡ bỏ khỏi thực thi (`LEGACY_EXECUTION_RETIRED = YES`, `LEGACY_FULLY_RETIRED = NO`):**
>   Orchestrator `LLM_ONLY` cũ (`pipeline.py`, sinh chương trình riêng cho từng đề), `Adapter /3` (`adapter3_simulation.py`), lát cắt `Compiler C` (`geometry_compiler/`) và các cờ cũ (`HYBRID_V2_LOCAL`, `GEOMETRY_COMPILER_MODE`) đã bị xoá; tuyệt đối không khôi phục hay fallback ngầm về legacy. Rollback kiến trúc là rollback phiên bản Git/deployment trước cutover. `RequestContract` và `semantic_program/route.py::verify_and_compile` chỉ còn giữ vai trò kiểm định IR/Scene3D tất định dùng chung (`COMPATIBILITY_REQUIRED`).
>   Giới hạn kiểm chứng (`PRODUCTION_DEPLOYMENT_VERIFIED = NO`, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`) được ghi nhận trung thực tại
>   [`MIGRATION_CHECKLIST.md`](MIGRATION_CHECKLIST.md) và [`CURRENT_STATE.md`](CURRENT_STATE.md).
>
> Ranh giới R0 **không** vì thế mà lỏng đi — nó chặt hơn: LLM tuyệt đối không
> phát toạ độ, mọi toán hạng hình học trong IR là **TÊN** của vật đã dựng, và
> bài không biểu diễn được bằng IR/hàm dựng thì bị **từ chối**, không xấp xỉ.
>
> **Phạm vi KHÔNG suy ra từ tên.** Task được xếp loại theo §3a–3d bên dưới.

### 3a. Phạm vi cốt lõi

1. **Đọc đề tiếng Việt có kiểm chứng nguồn:**
   - Trên tuyến sản phẩm chính thức (**Hybrid `/4`**): Model 1 (`local-only-scoped`) trích xuất JSON Typed Facts theo `TypedFactNext /2` kèm trích dẫn nguyên văn → Source Gate (`registry.kiem_nguon`) → FactGraph & Planner `/26` tự phối hợp hàm trong Registry `/33` → Exact Kernel `/24` → Adapter `/4` (không sinh chương trình riêng theo đề; tuyến `LLM_ONLY`, `Adapter /3` và `Compiler C` đã gỡ bỏ).
2. Cổng tất định kiểm định **fail-closed**: tĩnh · grounding nguồn · phủ · hậu điều kiện · chứng chỉ giả định.
3. Deterministic engine **sở hữu** state, timeline, bố cục khung affine + metric Gram và result; nhân hình học tính
   **chính xác** (hữu tỉ + căn), không `float`.
4. Renderer 3D (`Scene3DExplorer`) trình bày **authoritative state**; tương tác là **chọn, cô lập, xoay quan sát và tua bước dựng**.
5. Hỗ trợ hình học không gian Toán 11–12 và tương tác học tập.
6. Yêu cầu thiếu dữ kiện hoặc ngoài khả năng → **từ chối trung thực**.

### 3b. Bốn loại — mọi task phải được xếp loại

| Loại | Nghĩa | Được làm gì |
|---|---|---|
| **CORE** | tạo/hoàn thiện chức năng trực tiếp của đề tài | **triển khai** |
| **SUPPORTING** | test, refactor, tài liệu, UI tối thiểu để CORE chạy được | **chỉ làm phần nhỏ nhất đủ dùng** |
| **DEEP_HARDENING** | reliability production nâng cao · self-repair nhiều tầng · retry orchestration phức tạp · fingerprint/provenance toàn diện · audit framework quá lớn · vá một prompt hiếm bằng nhiều patch liên tiếp | **DỪNG — xin quyết định** |
| **OUT_OF_SCOPE** | không phục vụ trực tiếp hệ mô phỏng giáo dục | **không triển khai** |

### 3c. Dấu hiệu đã đi quá đề tài

- một capability phụ cần **từ ba patch wave trở lên**;
- thay đổi nhiều tầng chỉ để **một prompt phức tạp** đạt tuyệt đối;
- test/audit/tooling tăng mạnh nhưng **học sinh không có chức năng mới**;
- xây **self-healing LLM orchestration**;
- mở rộng thành interpreter / database / browser engine tổng quát;
- đổi nhiều family chỉ vì **một fixture**;
- thêm observability quy mô production không phục vụ demo/luận văn;
- tiếp tục **sửa model** thay vì giữ *right-or-refuse*;
- thay đổi lớn nhưng **không** tạo chức năng học tập mới và **không** sửa
  correctness blocker.

### 3d. Luật dừng bắt buộc

Task bị xếp **DEEP_HARDENING** hoặc **OUT_OF_SCOPE** → **không sửa code, không mở
patch wave**, và báo đúng bốn mục:

1. phần nào đang đi quá;
2. chức năng cốt lõi **thực sự** cần gì;
3. giải pháp **nhỏ nhất**;
4. limitation **có thể chấp nhận**.

> Tiền lệ: W2B PATCH2/PATCH3 là DEEP_HARDENING đã bị loại khỏi tuyến chính —
> Quyết định W2B thời Tin học đã được chắt lọc thành chính luật này; artifact gốc hết consumer và được gỡ ở
> `docs-cleanup` (manifest độc lập `run-artifact-cleanup.json`; khôi phục được từ Git trước commit cleanup).

## 4. Các luật cứng bền vững (tóm tắt — nơi thực thi ở ARCHITECTURE_MAP §5)

1. **LLM không bao giờ sở hữu runtime**: không sinh timeline / bước / kết quả.
   Trên kiến trúc sản phẩm chính thức (**Hybrid `/4`**), AI chỉ trích xuất JSON
   Typed Facts (`TypedFactNext`) còn Planner tất định tự chọn và phối hợp
   Geometry Functions để biên dịch sang IR — chạy IR ra timeline và `Scene3D`
   luôn là việc của engine tất định (tuyến `LLM_ONLY` tự sinh chương trình đã gỡ bỏ).
2. **Engine tất định sở hữu sự thật** — mọi diễn biến từ `init`/`apply`/`timeline`.
3. **Canonical simulation: đúng hoặc `capability_gap`** — không render xấp xỉ
   gây hiểu lầm.
4. **Học sinh được phép sai** — thao tác/dự đoán sai là cơ hội học.
5. **Chỉ rule tất định mới phán đúng/sai** — không có rule → `unsupported_to_verify`;
   LLM không bao giờ là giám khảo.
6. **Renderer không sở hữu sự thật ngữ nghĩa** — chỉ đọc state, phát action;
   bố cục/camera là của renderer, cấm vào engine state.
7. **2D/3D dùng chung module/config/state/timeline** — 3D là renderer,
   không phải domain; không simulation_id "_3d".
8. **Mọi tương tác của người học phải chạm cơ chế ẩn** và sinh hệ quả tất định —
   tương tác trang trí không được admit (COVERAGE §2.6).
9. **Không mở rộng kiểu một-module-một-bài-học** — ưu tiên specialized có sẵn →
   generic DSL → năng lực tái sử dụng → từ chối trung thực.
10. **Test mặc định = 0 API call thật** — live AI là opt-in có ngân sách.
11. **Kết quả phải có AUTHORITY TẤT ĐỊNH sở hữu** (làm sắc luật 1, không nới).
    `provided` → OK · `rule_derivable` → cần rule authority · `algorithmic` →
    cần program/interpreter authority · không có authority → `capability_gap`.
    `SemanticProgramInterpreter` là **một** authority; LLM thì **không bao giờ**.
    Chi tiết: `docs/legacy/architecture/SEMANTIC_PROGRAM_ROUTE_DESIGN.md` §3.3 (thiết kế gốc đã thực thi).
12. **Cấm cắt câm** — chạm trần ngân sách phải **BÁO**, không được lặng lẽ giao
    một phần. Sinh ra từ sự cố `MAX_REVEAL_STEPS` cắt `steps[:20]` không báo lỗi.
    Ngân sách **thực thi** và ngân sách **trình bày** là hai thứ khác nhau (§4.3).
13. **Tách biệt trích xuất dữ kiện và thực thi tất định** — trên tuyến chính thức
    **Hybrid `/4`**, LLM/Model 1 chỉ trích xuất dữ kiện, quan hệ và mục tiêu theo hợp đồng
    đóng `TypedFactNext /2` để Source Gate xác minh theo nguyên văn câu đề; Planner `/26`,
    Registry `/33`, Exact Kernel `/24` và Adapter `/4` thực thi tất định mà không gọi
    lại LLM để sinh hay sửa chương trình (`RequestContract` chỉ giữ vai trò tương thích
    nội bộ `COMPATIBILITY_REQUIRED` trong `semantic_program/route.py` và truyền
    `solid_topology` tất định).
14. **Ràng buộc thực thi bằng cổng máy (CI & tests):** quy tắc về an toàn xuất bản,
    tách stable/mutable docs, đồng bộ `CODE_INDEX.md`, không lưu đường dẫn cá nhân,
    và chính sách cache/headers được khóa tự động tại `check_publication_safety.py`,
    `test_finalization_hygiene.py`, `test_docs_information_architecture.py` và `.github/workflows/ci.yml`.
15. **Vòng đời tài liệu sống & tái sử dụng kiểm thử (`Reuse First · No Report by Default`):**
    1. Xác định tài liệu sống hiện có liên quan (`docs/architecture/`, `docs/development/`, `docs/reference/`, `docs/evaluation/`, `docs/frontend/`, `docs/deployment/`, `docs/decisions/`).
    2. Chỉ đọc phần cần thiết; không phải mọi nhiệm vụ đều cần sửa tài liệu.
    3. Cập nhật thẳng tài liệu chuẩn tắc nếu thay đổi sự thật lâu dài; không mặc định đẻ `runs/<run>/REPORT.md`, `HANDOFF.md`, `run.json` hay ADR cho thay đổi thường ngày.
    4. Chỉ tạo tài liệu mới khi chưa có chủ sở hữu phù hợp; không tạo file rỗng hoặc chia nhỏ vụn vặt; không tự ý tạo/sửa `LICENSE`.
    5. Hợp nhất hoặc loại bỏ nội dung dư thừa khi đã xác minh không phá vỡ consumer hoặc checksum lịch sử được bảo vệ.
    6. Kiểm tra liên kết, `audit_docs_information_architecture.py`, `code-index-sync.test.ts`, `rules-hygiene.test.ts` và `check_publication_safety.py`.
    7. Báo cáo kết quả thông thường trực tiếp trong hội thoại.
    Tương tự cho kiểm thử (`docs/development/testing.md`): ưu tiên thêm regression case vào suite miền tương ứng, không lập test suite theo tên task/session và không nới lỏng assertion.
