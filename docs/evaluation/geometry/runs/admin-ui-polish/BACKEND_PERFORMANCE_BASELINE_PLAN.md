# Backend Performance Baseline Plan — AlgoSim (`Hybrid /4`)

> **Tài liệu chuẩn bị chuyển pha từ `admin-ui-polish` sang Backend Performance Optimization.**
> **Phạm vi:** Lập kế hoạch đo lường baseline, phân rã 15 công đoạn pipeline, thiết kế bộ đo và tiêu chí tối ưu có kiểm chứng.
> **Trạng thái:** `BASELINE_PLAN_ONLY — NO_OPTIMIZATION_APPLIED — ZERO_PAID_AI_CALLS`.
> **Ngày lập:** 2026-11-28 (Phase C — `admin-ui-polish`).

---

## 1. Mục tiêu & Nguyên tắc Kỷ luật (Non-Negotiable Guardrails)

1. **Đo trước, tối ưu sau (Measure First):** Mọi tối ưu trong pha tiếp theo phải căn cứ vào hồ sơ đo định lượng (`cProfile`, stage timer nội bộ, SQL query count, p50/p95/p99, RSS/CPU) trên phần cứng và môi trường tái lập được. **Tuyệt đối không tối ưu sớm** theo cảm tính.
2. **Không viết lại bằng Rust (No Rust Rewrite):** Giữ nguyên kiến trúc Python/FastAPI + Exact Kernel (`Fraction`, `Radical`) đã được kiểm chứng bởi bộ hồi quy toán học và chuỗi governance (`EVALUATION_CANDIDATE.json`, `CACHE_VERSION = 158`). Mọi cải tiến hiệu năng ưu tiên theo thứ tự: (a) loại bỏ N+1 / tranh chấp DB / overhead middleware, (b) tối ưu thuật toán & memoization thuần Python an toàn, (c) tối ưu cấu trúc dữ liệu/tuần tự hóa nội bộ — không đưa FFI/Rust vào phạm vi khi chưa có bằng chứng nút cổ chai vượt ngưỡng tối ưu Python.
3. **Bảo toàn tuyệt đối độ chính xác toán học (Exactness Preservation):**
   - Không bao giờ thay thế số học chính xác (`Fraction`, `Radical`, Gram metric) bằng số thực dấu phẩy động (`float`) để đổi lấy tốc độ.
   - Không hạ ngưỡng kiểm định của `Source Gate` (`registry.kiem_nguon`), `TypedFactNext /2`, `Planner /26`, `Registry /33`, `Exact Kernel /24`, hay `Adapter /4`.
   - Mọi thay đổi chạm `MEASURED_SYSTEM_PATHS` phải tuân thủ đầy đủ hợp đồng `FREEZE_VERIFICATION_CONTRACT.md` và chính sách `CACHE_VERSION`.
4. **0 lượt gọi Gemini trả phí trong Baseline:** Toàn bộ benchmark baseline nội bộ chạy ngoại tuyến (`HYBRID_ROUTE_MODE=local-first` với `ALLOW_LIVE_AI=0` hoặc `HYBRID_ROUTE_MODE=staging-replay` có kho ghi sẵn và network guard chặn tuyệt đối kết nối ngoài). Tách biệt rạch ròi **độ trễ xử lý nội bộ (Internal Deterministic Latency)** khỏi **độ trễ provider bên ngoài (External AI Latency)**.

---

## 2. Bản đồ 15 Công đoạn Pipeline Cần Gắn Đồng Hồ & Phân Tích

Luồng xử lý một yêu cầu `POST /api/analyze` (và các endpoint nền tảng `/api/admin/overview`, `/api/history`) được phân rã thành **15 công đoạn rạch ròi**:

| # | Mã công đoạn | Tên công đoạn | Module chính | Thành phần chi phí chủ yếu |
|---|---|---|---|---|
| **S01** | `http_ingress_middleware` | HTTP Ingress, CORS, CSRF Guard & Telemetry Wrapper | `backend/app/main.py` (`_analyze_operational_telemetry_middleware`, CSRF) | Parsing request, buffering response body để ghi telemetry nền |
| **S02** | `idempotency_and_session` | Idempotency Check & Session/Auth Lookup | `backend/app/idempotency.py`, `backend/app/accounts/router.py` | Truy vấn `auth_sessions`, `users`, `user_account_meta` |
| **S03** | `usage_ledger_reserve` | Gate & Atomic Quota Reservation (`reserve_analysis_usage`) | `backend/app/accounts/router.py` | 1–2 transaction DB (conditional UPDATE + insert `analysis_usage_ledger`) |
| **S04** | `input_ingestion_norm` | Input Validation, Text Ingestion & Normalization | `backend/app/ingestion/input.py`, `document_reader.py` | Giải mã, chuẩn hóa NFC, kiểm độ dài, provenance SHA-256 |
| **S05** | `route_plan_cache_lookup` | Route Policy Snapshot & Version-Aware Cache Lookup | `backend/app/ai/route_policy.py`, `backend/app/main.py` (`_cache_lookup`) | Tính khóa SHA-256 + truy vấn `simulation_cache` theo `ROUTE_D_CACHE_POLICY` |
| **S06** | `domain_out_of_scope_gate` | Cổng miền trước Provider (`_ngoai_pham_vi`) | `backend/app/main.py`, `domain_profile.py` | Regex/classifier phát hiện đề ngoài miền hình học không gian |
| **S07** | `local_parser_stage` | Local Deterministic Vietnamese Geometry Parser | `backend/app/ai/local_geometry_parser.py` (`local-geometry-parser/3`) | 8 bước: normalization, tokenizer, clause split, AST, lowering, coverage check |
| **S08** | `extraction_boundary` | Extraction Boundary (`TypedFactNext /2`: Replay / Local SLM / Gemini) | `backend/app/ai/hybrid_offline.py`, `typed_fact_next_extraction.py`, `local_slm_runtime.py` | *Tách biệt trong đo đạc:* `0 ms` mạng khi local-parser/replay; riêng biệt với độ trễ Gemini/SLM |
| **S09** | `contract_and_bridge_v2` | Schema Validation (`typed-fact-next/2`) & `bridge_v2` | `backend/app/simulation/geometry_functions/typed_fact_next.py`, `typed_fact_next_bridge.py` | Kiểm hợp đồng JSON, kiểm thứ nguyên biểu thức (`LENGTH`/`AREA`/`VOLUME`), hạ tầng trung gian |
| **S10** | `source_gate_verify` | Source Gate (`registry.kiem_nguon`) | `backend/app/simulation/geometry_functions/registry.py` | Đối chiếu nguyên văn quote, phủ định, vai trò mệnh đề, kiểm giá trị có căn cứ |
| **S11** | `factgraph_and_planner` | FactGraph Construction & Deterministic Planner `/26` | `backend/app/simulation/geometry_functions/planner.py` | Xây đồ thị dữ kiện, suy diễn phụ thuộc, lập kế hoạch chuỗi hàm từ `Registry /33` |
| **S12** | `exact_kernel_and_ir` | Exact Kernel `/24`, Gram/Radical Solver & IR Interpreter | `backend/app/simulation/geometry_functions/engine.py`, `simulation/geometry/`, `semantic_program/interpreter.py` | Khung tọa độ chính xác (`Fraction`, `Radical`), đại số biểu thức, tự kiểm chứng chỉ hình học |
| **S13** | `adapter4_and_continuity` | Adapter `/4` & Construction Continuity | `backend/app/ai/adapter4_route.py`, `construction_continuity.py` | Dựng chuỗi bước dựng tích lũy liên tục, nhãn lời giải, kiểm định tính toàn vẹn hình |
| **S14** | `scene3d_serialization` | Scene3D Assembly & JSON Response Serialization | `backend/app/ai/adapter4_route.py`, Starlette `JSONResponse` | Tạo `scene3d` (`objects`, `events`, `formation`, `chart_metric`), encode UTF-8 JSON (~20–70 KB) |
| **S15** | `cache_store_ledger_telemetry` | Cache Write, Usage Ledger Finalize & Async Telemetry | `backend/app/main.py`, `backend/app/accounts/router.py` | Ghi `simulation_cache` (miss), `finalize_analysis_usage`, background `record_analyze_telemetry` |

> **Ghi chú mở rộng cho tầng tài khoản/quản trị & các nhánh Model 1 / Model 2 / Dynamic Construction:**
> - **Tầng tài khoản/quản trị:** Song song với 15 công đoạn `/api/analyze`, baseline cũng ghi nhận 3 endpoint vận hành nhạy cảm về SQL/concurrency: `GET /api/admin/overview` (bảo đảm O(1) query, không N+1), `POST /api/admin/users/bulk` (khóa hàng `FOR UPDATE` trên PostgreSQL), và `GET/POST /api/history`.
> - **Model 1 inference (`local_slm_runtime.py`):** Đo tách biệt thời gian suy luận Local SLM (`qwen3-0.6b-axo-v9-q4_k_m`, thời gian nạp model cold vs inference warm, token/s) khỏi `local_geometry_parser` (`S07`) và khỏi độ trễ mạng Gemini (`S08`).
> - **Dynamic Construction Planner (`backend/experimental/construction_planner`, mặc định `AXO_DYNAMIC_CONSTRUCTION_MODE=off`):** Chỉ đo trong harness thử nghiệm tách biệt khi bật cờ cục bộ; không bật mặc định trên production và không gộp số đo vào đường `Hybrid /4` chính thức.
> - **Model 2 / Construction Step Editor (`step_edit_router.py`, `step_editor.py`):** Đo tách biệt (a) độ trễ đường xác định hiện tại (RBAC lookup + Vietnamese step parser + dependency DAG + Exact Kernel partial topological rebuild + 7-invariant continuity check + PostgreSQL commit) và (b) dự trù điểm đo suy luận Model 2 khi có artifact đã huấn luyện (hiện đang ở `MODEL_STATUS = MODEL_NOT_TRAINED`).
> - **Phân rã thời gian Frontend Render vs Backend Compute:** Trong kịch bản end-to-end Playwright/Telemetry, ghi riêng **Backend TTFB / Total Compute (ms)**, **JSON Transfer/Parse (ms)**, và **Frontend Three.js Scene Build + First-Frame Paint (ms)** để tránh nhầm nghẽn WebGL client thành nghẽn Backend.
> - **Tỷ lệ kết quả (`Outcome Rates`):** Ghi nhận đầy đủ phân bổ `SERVED` / `REFUSED` (theo nhóm `MISSING_DATA`, `CONTRADICTORY_DATA`, `OUT_OF_SCOPE`, `CLARIFICATION`) / `ERROR` (`INFRASTRUCTURE_FAILURE` 5xx) cùng độ trễ riêng của từng nhóm.

---

## 3. Khung Đo Lường (Measurement Dimensions & Methodology)

### 3.1. Ma trận Chế độ Chạy (Test Matrix)

| Chiều đo | Giá trị kiểm thử | Mục đích |
|---|---|---|
| **Process Warmth** | **Cold start** (tiến trình mới khởi động, request đầu tiên chưa nóng import/regex/cache) vs **Warm** (sau 5 lượt làm nóng) | Tách chi phí lazy import & biên dịch regex khỏi chi phí steady-state |
| **Cache State** | **Uncached (`X-Algosim-Cache: miss`)** vs **Cached (`X-Algosim-Cache: hit`)** | Đo chi phí thực của toàn pipeline toán học vs chi phí tầng HTTP+DB+cache |
| **Extraction Isolation** | (A) `local-first` (`ALLOW_LIVE_AI=0`, `LOCAL_DETERMINISTIC_PARSER`) · (B) `staging-replay` (corpus cố định, `0 ms` provider) · (C) *External AI Latency* tách riêng (không chạy trả phí ở baseline) | Không bao giờ trộn độ trễ mạng Gemini vào độ trễ nội bộ backend |
| **Database Backend** | **SQLite** (unit/dev baseline) vs **PostgreSQL 16** (container cô lập `polish-pg` / throwaway PG, mô phỏng production) | Phát hiện khác biệt connection pool, lock contention, `SELECT ... FOR UPDATE` và WAL |
| **Concurrency** | `c ∈ {1, 4, 8, 16}` luồng đồng thời (`asyncio` / `httpx.AsyncClient` vào `uvicorn` 1 worker và 2 workers) | Đo suy giảm p95/p99 dưới tải, kiểm tra khóa SQLite vs PostgreSQL pool |

### 3.2. Chỉ số Thu thập Bắt buộc (Required Metrics)

1. **Latency Distribution:** `min`, `mean`, `p50`, `p95`, `p99`, `max` (ms) cho **tổng yêu cầu** và cho **từng công đoạn S01–S15**.
2. **Throughput:** Requests/second (`RPS`) ở mức đồng thời `c = 1, 4, 8, 16` cho cả tập cache-miss và cache-hit.
3. **CPU & Memory Footprint:**
   - Peak RSS (MB) và delta RSS sau 100 yêu cầu liên tiếp (phát hiện rò rỉ bộ nhớ / cache không giới hạn trong tiến trình).
   - CPU time (`process_time`) vs wall time (`perf_counter`) để phân biệt CPU-bound (S07/S11/S12) với I/O-bound (S02/S03/S05/S15).
4. **Database Query Budget:**
   - Số câu lệnh `SELECT` / `INSERT` / `UPDATE` mỗi request (gắn SQLAlchemy `before_cursor_execute` listener).
   - Xác minh không có N+1 trên `GET /api/admin/overview`, `/api/analyze`, `/api/history`.
   - Thời gian giữ lock transaction (đặc biệt trên `analysis_usage_ledger`, `user_account_meta`, `simulation_cache`).
5. **Exact Correctness Invariant (Bắt buộc 100%):**
   - Mỗi mẫu trong bộ benchmark phải so khớp **từng trường** `route_d.status`, `route_d.answer_exact` (exact symbolic/rational), và schema `scene3d` (`objects`, `events`, `formation`) trước và sau mọi tối ưu. Sai lệch 1 bài ⇒ **FAIL ngay lập tức**.

---

## 4. Tập Mẫu Benchmark Cố Định & Mốc Tham Chiếu Sơ Khởi

### 4.1. Bộ Mẫu Đo Ngoại Tuyến Đề Xuất (Offline Benchmark Corpus — 0 Gemini Calls)

1. **Tier A — Local Deterministic Parser (`HYBRID_ROUTE_MODE=local-first`, `ALLOW_LIVE_AI=0`):**
   - 15–25 bài hình học không gian đa dạng độ phức tạp: hình chóp cạnh bên vuông góc đáy, hình chóp đều (biểu tượng `a` và số cụ thể), lăng trụ đứng/xiên, khoảng cách điểm–mặt phẳng, góc đường–mặt, góc nhị diện, thiết diện song song/vuông góc, mặt cầu ngoại tiếp.
2. **Tier B — Staging Replay Complex Cases (`HYBRID_ROUTE_MODE=staging-replay`):**
   - 10–15 bài có cấu trúc `TypedFactNext /2` phức tạp (nhiều điểm phụ, trung điểm, hình chiếu, khoảng cách hai đường chéo nhau, bài từ chối `INCONSISTENT_FACTS` và `AMBIGUOUS_FACT`) nhằm đo riêng S09–S14 mà không bị phụ thuộc S07.
3. **Tier C — Admin & Auth Operational Queries (PostgreSQL 16 cô lập):**
   - `GET /api/admin/overview` với 50 / 200 / 500 tài khoản.
   - `POST /api/admin/users/bulk` (batch 10 và 50 tài khoản).

### 4.2. Mốc Kiểm Thử Sơ Khởi Phase C (`INITIAL_SANITY_PROBE_NOT_FULL_BENCHMARK`)

Trong Phase C P13 (`phase_c_geometry_smoke.py`, `TestClient` + SQLite tạm, `HYBRID_ROUTE_MODE=local-first`, `ALLOW_LIVE_AI=0`, `0` lời gọi AI ngoài), hai bài toán chóp đã ghi nhận các con số khởi điểm sau:

| Bài toán (Sanity Probe) | Cold/Warm Miss (ms) | Cache Hit (ms) | `extraction_mode` | `answer_exact` | `scene3d` (`objects` / `events`) |
|---|---:|---:|---|---|---|
| Chóp `S.ABCD` đáy vuông cạnh `a`, `SA ⊥ (ABCD)`, `SA = a√3` (tính $V$) — *lượt 1 (cold)* | `984.71` | `61.38` | `LOCAL_DETERMINISTIC_PARSER` | `√3/3 · a^3` (`dim=3`) | `12` objects / `5` events |
| Chóp tứ giác đều `S.ABCD` cạnh đáy `4`, cạnh bên `6` (tính $V$) — *lượt 2 (warm)* | `184.73` | `55.31` | `LOCAL_DETERMINISTIC_PARSER` | `32√7/3` (`dim=0`) | `13` objects / `6` events |

> **Nhận xét sơ bộ cần kiểm chứng ở Pha Đo Baseline:**
> - Độ chênh lệch giữa lượt cold (`984.71 ms`) và lượt warm (`184.73 ms`) cho thấy chi phí khởi tạo lần đầu (lazy import `planner`/`registry`/`engine`/`local_geometry_parser` + biên dịch regex) chiếm tỷ trọng lớn trong cold start (~`750–800 ms`).
> - Lượt cache hit (~`55–61 ms` trên `TestClient`/SQLite) vẫn đi qua middleware buffering, session/usage ledger reservation (`reserve_analysis_usage` + `finalize_analysis_usage`) và JSON re-serialization — đây là ứng viên hàng đầu để đo chi tiết S01–S05 và S15 trên PostgreSQL thật!

---

## 5. Lộ Trình Triển Khai Pha Backend Performance Optimization (4 Bước An Toàn)

1. **Bước 1 — Instrumentation Read-Only & Baseline Capture (Không đổi hành vi sản phẩm):**
   - Tạo harness benchmark ngoại tuyến cô lập (`backend/scripts/benchmark_backend_baseline.py`) đo S01–S15 bằng `perf_counter` + SQLAlchemy event counter + `tracemalloc`/RSS trên cả SQLite và PostgreSQL 16 cô lập.
   - Xuất báo cáo baseline gốc (JSON + bảng Markdown p50/p95/p99, top 10 hàm `cProfile`, SQL count, RSS) vào run mới.
2. **Bước 2 — Phân loại Nút Cổ Chai theo Tác Động / Rủi Ro:**
   - **Nhóm 1 (Rủi ro thấp, không chạm lõi toán học):** Warm-up/pre-import ở startup, giảm số vòng DB round-trip trên cache hit & `reserve_analysis_usage`, tối ưu pool kết nối PostgreSQL, tối ưu middleware body copy và JSON serialization (`orjson` nếu phù hợp, không đổi byte/schema hợp đồng).
   - **Nhóm 2 (Rủi ro trung bình, cần giữ nguyên chứng chỉ):** Tối ưu regex/scanning ở `local_geometry_parser.py`, memoization trong phạm vi request cho các phép kiểm tra hình học lặp ở `FactGraph`/`Planner`/`Exact Kernel` (chỉ nếu hồ sơ `cProfile` chứng minh chiếm >15% tổng thời gian warm miss).
   - **Nhóm 3 (Ngoài phạm vi mặc định):** Viết lại lõi bằng Rust/Cython — **KHÔNG triển khai** trừ khi sau Nhóm 1–2 vẫn không đạt mục tiêu SLA và có quyết định riêng của Owner.
3. **Bước 3 — Kiểm Chứng Trước/Sau & Chống Hồi Quy:**
   - Chạy lại chính xác cùng harness benchmark trên cùng phần cứng/DB để so sánh A/B (`delta p50`, `delta p95`, `delta p99`, `delta SQL queries`, `delta RSS`).
   - Chạy toàn bộ bộ kiểm thử backend (`tests/geometry/`, `tests/ --ignore=tests/geometry`, `-m postgres`) và kiểm tra 100% bất biến `answer_exact` + `scene3d`.
4. **Bước 4 — Governance & Freeze Closure:**
   - Nếu chạm `MEASURED_SYSTEM_PATHS`, cập nhật `EVALUATION_CANDIDATE.json`, `candidate_lineage.json`, `refresh_pending_templates.py`, và kiểm tra `lock_cache_identity.py --verify` + `freeze_evaluation_candidate.py --verify`.

---

## 6. Tiêu Chí Nghiệm Thu Pha Tối Ưu Tiếp Theo (Exit Criteria)

- Có đủ số liệu đo **trước và sau** cho toàn bộ 15 công đoạn S01–S15 (cold/warm, miss/hit, SQLite/PostgreSQL, concurrency 1–16).
- **0** sai lệch trên `answer_exact`, `route_d.status`, `scene3d` và **0** hồi quy trên toàn bộ test suite.
- **0** lời gọi Gemini trả phí trong quá trình đo baseline.
- Mọi mục tiêu độ trễ cụ thể (ví dụ: giảm p95 cache hit, giảm cold-start spike, giảm p95 warm miss trên PostgreSQL) được đặt ra **sau khi có số đo Bước 1**, không ước đoán trước.
