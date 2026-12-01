# Session 2 Official Baseline & Geometry Development Handoff

- **Generated (UTC):** `2026-12-01T12:01:22Z`
- **Status:** **`SESSION2_BASELINE_READY = PREPARED_PENDING_MAIN_INTEGRATION`**
- **Current Preserved Baseline:** Candidate `165` on WT3 `feat/axo-coordinated-hybrid-integration` (`a52dbc20c`, freeze `584548dc0`/`5f6ffdfa7`, `153` files `f8423d2a749ff48c`, `CACHE_VERSION = "165"`, `ROUTE_D_CACHE_POLICY = "165:route-d:dyn:3e9d4e050e75"`).
- **Target Starting Rule for Next Geometry Wave:** Once Owner unblocks security, cleans/resolves `main` worktree ownership conflict, authorizes `--no-ff` merge into `main`, completes Section XXIV Post-Merge Full T3, and authorizes push (`origin/main` currently at `eb46ce649`), Session 2 **MUST** branch from the **published merged `main` commit**, never from unmerged historical branch tips.

---

## 1. Safe Migration Plan for Existing Session 2 Worktree (`dynamic-construction-planner-model2`)

- **Observed State (Read-Only):** Worktree `.superpowers/worktrees/dynamic-construction-planner-model2` is on `feat/geometry-capability-expansion` at commit **`e9edbd969`** (`clean`, untouched during this campaign).
- **Git Lineage Check:** `git merge-base HEAD e9edbd969` = **`e9edbd969`** (`commits_in_s2_not_in_wt3 = 0`, WT3 is `34` commits ahead). That means `100%` of `e9edbd969` is already integrated inside Candidate 165.
- **Migration Steps After `main` Is Merged & Verified:**
  1. Verify `git -C .superpowers/worktrees/dynamic-construction-planner-model2 status --short` is still empty and `git log <published_main>..feat/geometry-capability-expansion` is empty.
  2. Do **NOT** reset or overwrite in-place before verifying. Create a new Session 2 development branch directly from `<published_main>` (e.g., `git worktree add -b feat/s2-geometry-expansion-c165plus ... main`), then retire the old stale branch only after confirming empty diff vs `main`.

---

## 2. Architecture, Contracts & Inventories (Section XXIX — Verified from Source)

| Layer | Verified Contract / Version / Inventory | Source Location |
|---|---|---|
| **AI Extraction & Normalization** | Gemini removed (`0` calls); `local-only-scoped` default; `AxoV9-Q4_K_M` (`73f1484b...`, `396,704,736 B`) + `AxoV7` rollback (`36e784d1...`) | `backend/app/ai/local_geometry_parser.py`, `slm_verified_normalizer.py`, `local_slm_extractor.py` |
| **Typed Facts & Source Gate** | `typed-fact-next/2` via `typed-fact-next-bridge/2`; `kiem_nguon` (`geometry-functions/33`, `REGISTRY` `64` entries, `AUXILIARY_RULES` `7`) | `backend/app/simulation/geometry_functions/registry.py` |
| **Symbolic Planner & Exact Kernel** | `geometry-fact-planner/26` · `geometry-function-engine/24` · Exact `Fraction`/`Radical`/Gram (`11` IR ops, `9` commands, `7` measures) | `backend/app/simulation/geometry_functions/planner.py`, `engine.py` |
| **Dynamic Construction Operators (29)** | Schema `construction-operator/1`: `point` (`11`), `line` (`6`), `plane` (`5`), `relation` (`3`), `segment` (`2`), `section` (`1`), `sphere` (`1`) | `backend/app/simulation/construction/operators.py` |
| **Supported Goal Kinds (20)** | `angle_line_plane`, `angle_lines`, `angle_plane_plane`, `circumscribed_sphere_radius`, `circumscribed_sphere_surface_area`, `circumscribed_sphere_volume`, `construct_intersection_line`, `construct_point`, `construct_section`, `distance_line_plane`, `distance_planes`, `distance_point_line`, `distance_point_plane`, `distance_skew_lines`, `point_distance`, `polygon_area`, `section_area`, `segment_length`, `solid_volume`, `unsupported_goal` | `backend/app/simulation/construction/operators.py` |
| **Witness Relations (14)** | `circumscribed_sphere_witness`, `common_perpendicular_witness`, `dihedral_linear_angle_witness`, `distance_transfer_line_to_point`, `line_plane_intersection_witness`, `line_plane_projection_witness`, `parallel_line_plane`, `perp_line_plane`, `perp_point_line_witness`, `perp_point_plane_witness`, `planes_intersection_line`, `section_of_solid_plane`, `triangle_circumcenter_witness`, `triangle_orthocenter_witness` | `backend/app/simulation/construction/policy.py` |
| **Model 2 Adaptive V5 Default** | `construction-policy-features/1` (`86` dims), `operator_contract = a6dd514b48a50638`, `axo-construction-policy-v5.json` (`bd190eae...`), `first_plan_only=1`, `stall_expansions=24`, `share_operator_results=1`, M0 fallback + `off` instant rollback | `backend/app/simulation/construction/policy.py` |
| **Corrective Learning Lifecycle** | Isolated verified corrective trainer + 86-dim schema check + M0 fail-closed (`18/18` pytest pass, never mutates live V5 in-place) | `backend/scripts/verified_corrective_lifecycle.py` |
| **Cache & Route Policy** | `CACHE_VERSION = "165"`, `ROUTE_D_CACHE_POLICY = "165:route-d:dyn:3e9d4e050e75"`, `AXO_DYNAMIC_CONSTRUCTION_MODE="experimental"`, `AXO_CONSTRUCTION_SEARCH_ENGINE="optimized"`, `AXO_CONSTRUCTION_EXECUTION="process"`, `AXO_CONSTRUCTION_ROUTES="off"` | `backend/app/main.py` |

<details><summary>Complete 29 Dynamic Construction Operator IDs (`operators.py`)</summary>

- **`line` (6):** `op.construct_dihedral_linear_angle`, `op.intersect_planes`, `op.line_parallel_through_point`, `op.line_perp_plane_through_point`, `op.line_through_points`, `op.project_line_to_plane`
- **`plane` (5):** `op.plane_through_line_parallel_line`, `op.plane_through_point_parallel_plane`, `op.plane_through_point_parallel_two_lines`, `op.plane_through_point_perp_line`, `op.plane_through_three_points`
- **`point` (11):** `op.divide_segment_ratio`, `op.intersect_coplanar_lines`, `op.intersect_line_plane`, `op.midpoint_segment`, `op.point_reflection`, `op.project_point_to_line`, `op.project_point_to_plane`, `op.translate_point_by_vector`, `op.triangle_centroid`, `op.triangle_circumcenter`, `op.triangle_orthocenter`
- **`relation` (3):** `op.deduce_line_perp_plane_two_lines`, `op.deduce_parallel_line_plane_transfer`, `op.deduce_planar_perp_from_perp_plane`
- **`section` (1):** `op.polyhedron_plane_section`
- **`segment` (2):** `op.common_perpendicular_skew_lines`, `op.connect_segment`
- **`sphere` (1):** `op.circumscribed_sphere_polyhedron`

</details>

---

## 3. Geometry Development Backlog & Actual Product Reclassification (Section XXX)

### A. Bridge Closure — Actual Product Reclassification of All 26 Reported Skips

Thực thi trực tiếp trên tuyến sản phẩm thật (`prepare_local_slm_v9_hybrid`, `HYBRID_ROUTE_MODE="local-only-scoped"`, `AXO_DYNAMIC_CONSTRUCTION_MODE="experimental"`, `AXO_MODEL2_ADVISOR_MODE="trained_policy"`, `0` gọi AI ngoài, giữ nguyên Source Gate không nới lỏng) trên đúng **`26` ca** từng bị skip trong harness `evaluate_phase_f_model2_adoption.py` (`MODEL2_DEFAULT_ADOPTION_EVALUATION.json`) cho thấy:

- **`26/26` đạt `route_d = SERVED` trên sản phẩm thật.**
- **`24/26` ĐÃ GẮN `dynamic_construction` (`dc_attached = True`, `1..3` phương án hợp lệ, có gọi Model 2 V5):** các ca này bị skip trong `evaluate_phase_f_model2_adoption.py:497-514` là **lỗi shim của script benchmark (`HARNESS_SHIM_ARTIFACT`)** (chỉ đọc `local_parse_result.payload` / `rd['verified_facts']` rồi fallback về parser đơn lẻ mà bỏ qua payload đã được `AxoV9` / `normalizer v4` trích xuất đúng khi gọi `adapter4_route.run_typed_fact_next_v2_route`).
- Chỉ **`2/26`** thực sự chưa gắn được `dynamic_construction` trên sản phẩm thật (**`ln_064`** và **`lfa_nf_10`**): cả hai đều `route_d = SERVED`, nhưng `_hook_work` -> `bridge_verified_facts_to_construction_input` từ chối fail-closed với `QUOTE_NOT_IN_SOURCE` do `raw_facts_payload` mang quote đối chiếu theo văn bản sau chuẩn hoá không khớp chuỗi nguyên bản truyền vào bridge. **Không làm yếu Source Gate**; Session 2 cần sửa alignment nguồn/provenance hoặc sửa harness benchmark để gọi đúng payload tuyến sản phẩm.

| Case ID | Suite | Harness Reported Skip | Actual `route_d` | Actual `dc_attached` | DC Plans | Actual Product Classification |
|---|---|---|---:|---:|---:|---|
| `ln_010` | `D144_DC` | `BRIDGE_UNGROUNDED_VALUE` | `SERVED` | `True` | `2` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_051` | `D144_DC` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `True` | `1` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_056` | `D144_DC` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `True` | `1` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_064` | `D144_DC` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `False` | `0` | `GENUINE_BRIDGE_QUOTE_MISMATCH (route_d SERVED; hook QUOTE_NOT_IN_SOURCE)` |
| `ln_075` | `D144_DC` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `True` | `1` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_076` | `D144_DC` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `True` | `1` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_077` | `D144_DC` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `True` | `1` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_078` | `D144_DC` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `True` | `2` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_081` | `D144_DC` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `True` | `3` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_082` | `D144_DC` | `BRIDGE_UNGROUNDED_VALUE` | `SERVED` | `True` | `2` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_089` | `D144_DC` | `BRIDGE_UNGROUNDED_VALUE` | `SERVED` | `True` | `1` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_090` | `D144_DC` | `BRIDGE_SOURCE_PREMISE_UNREAD` | `SERVED` | `True` | `1` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_091` | `D144_DC` | `BRIDGE_SOURCE_PREMISE_UNREAD` | `SERVED` | `True` | `1` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_093` | `D144_DC` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `True` | `3` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_094` | `D144_DC` | `BRIDGE_UNGROUNDED_VALUE` | `SERVED` | `True` | `1` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_095` | `D144_DC` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `True` | `1` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_096` | `D144_DC` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `True` | `1` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_097` | `D144_DC` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `True` | `3` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_098` | `D144_DC` | `NO_LOCAL_PAYLOAD` | `SERVED` | `True` | `1` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `ln_099` | `D144_DC` | `BRIDGE_CONDITIONAL_CLAUSE` | `SERVED` | `True` | `1` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `lfa_nf_01` | `LFA12` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `True` | `3` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `lfa_nf_02` | `LFA12` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `True` | `3` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `lfa_nf_03` | `LFA12` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `True` | `3` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `lfa_nf_10` | `LFA12` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `False` | `0` | `GENUINE_BRIDGE_QUOTE_MISMATCH (route_d SERVED; hook QUOTE_NOT_IN_SOURCE)` |
| `lfa_nf_11` | `LFA12` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `True` | `3` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |
| `lfa_nf_12` | `LFA12` | `BRIDGE_QUOTE_NOT_IN_SOURCE` | `SERVED` | `True` | `1` | `HARNESS_SHIM_ARTIFACT (ALREADY_ATTACHED_IN_PRODUCT)` |

### B. Orthogonal Projections (`ln_057..ln_063` — `7` cases)
- **Actual Execution:** Toàn bộ `7/7` đạt `route_d = SERVED` trên sản phẩm thật, nhưng `dynamic_construction` đều không gắn (`MISSING_PRECONDITION` trong `_hook_work` -> `DynamicConstructionPlanner`).
- **Backlog Objective:** Bổ sung / mở khóa toán tử dựng hình chiếu trực giao & tiền đề liên quan trong thư viện `construction/` để sinh chuỗi bước dựng động + `perp_point_plane_witness` / `perp_point_line_witness` hợp lệ L0–L4.

### C. Curved Geometry (`lfa_nf_04..lfa_nf_09` — `6` cases)
- **Actual Execution:** Toàn bộ `6/6` (nón/trụ/mặt cầu) đạt `route_d = SERVED` qua exact `curved.py` + Adapter `/4`, nhưng chưa được `DynamicConstructionPlanner` đa diện bao phủ (`MISSING_PRECONDITION` trên đa diện).
- **Backlog Objective:** Nghiên cứu và phát triển chuỗi bước dựng động cho khối cong (nón, trụ, mặt cầu) có `mathematical witness` và kiểm chứng chính xác.

### D. Prospective-75 Remaining Unsolved Cases (`3/75`)
> **Rule:** Toàn bộ `P75_23_int_mid_sq`, `P75_34_proj_cuboid_foot`, `P75_47_mg_rtri` và mọi ca đã quan sát phải dùng làm **regression evidence**, tuyệt đối **không** gọi là blind holdout mới.

- **`P75_23_int_mid_sq`** (`category=intersection_line`, `family=P75_sq_pyr`, goals=`['construct_intersection_line']`):
  - M0 / Adaptive V5 đều trả `NO_PLAN_FOUND_WITHIN_BUDGET` (`failure_code=UNVERIFIED_CONSTRUCTION`, `expanded=3`). Lỗi nằm ở kiểm chứng / tổ hợp dựng giao tuyến trung điểm trên hình chóp đáy vuông, không phải giới hạn timeout tìm kiếm.
- **`P75_34_proj_cuboid_foot`** (`category=projection`, `family=P75_cuboid`, goals=`['segment_length']`):
  - M0 / Adaptive V5 trả `NO_PLAN_FOUND_WITHIN_BUDGET` (`expanded=1`, `policy_calls=0`). Planner thiếu tiền đề/toán tử nối đoạn hình chiếu chân đường vuông góc tới đỉnh đáy trên hình hộp chữ nhật (`segment_length` `M-I`).
- **`P75_47_mg_rtri`** (`category=multi_goal`, `family=P75_rtri_pyr`, goals=`['distance_point_plane', 'angle_plane_plane', 'circumscribed_sphere_radius']`):
  - Khi không đặt stall cap (`Arm_B_V5_Full` trước Step 22, `AXO_MODEL2_POLICY_STALL_EXPANSIONS=None` / `"0"`), V5 Full từng giải được; nhưng dưới cấu hình mặc định `Arm_C_Runtime_Adaptive_V5` (`stall_expansions=24`), policy gọi `24` lần rồi chuyển `SWITCH_TO_M0_ON_STALL` -> M0 chạy tiếp và cạn ngân sách ở `expanded=171` (`SEARCH_RESOURCE_LIMIT`). **Không tự ý suy ra phải train Model 2 V6 để giải bài này**; kiểm tra tối ưu operator / heuristic M0 hoặc multi-goal decomposition trước.

### E. Future Geometry Expansion Priorities (Out of Scope for Current Release Campaign)
- Dựng hình phụ, giao tuyến, thiết diện, hình chiếu, bài nhiều mục tiêu, nhiều phương án dựng, khối cong, quan hệ nhân quả của bước dựng, chất lượng mô phỏng Scene3D, và khả năng tổng quát hóa.

---

## 4. Future Model Development Rules (Section XXXI)
- Không mặc định mỗi lần mở rộng toán tử hình học đều phải fine-tune lại Model 1 (`AxoV9`) hay Model 2 (`V5`).
- Quy trình bắt buộc sau mỗi đợt mở rộng hình học của Session 2:
  1. Kiểm tra Model 1 có thực sự thiếu ngữ nghĩa trích xuất mới hay chỉ thiếu quy tắc tất định / alignment Bridge.
  2. Kiểm tra `operator_contract_hash()` và tính tương thích feature schema `construction-policy-features/1` (`86` chiều) của Model 2 (nếu thêm operator mới, hợp đồng 86 chiều thay đổi và V5 sẽ fail-closed nếu không tái kiểm).
  3. Thu thập verified experiences, phân loại lỗi chính xác (`MODEL2_TRAINING_PREREGISTRATION` style), chỉ train khi có căn cứ rõ ràng và phải nghiệm thu đầy đủ trước khi thay thế artifact đang chạy.

---

## 5. Scientific Evidence & Production Deployment Boundaries (Sections XXXII–XXXIII)
- **Scientific Evidence:** Giữ nguyên đặc tả `SCIENTIFIC_CONSTRUCTION_METHOD_SPEC.md`, `12` scientific execution traces (`CONSTRUCTION_EXECUTION_TRACES.json`), và dữ liệu nghiên cứu Candidate 160–165 / Model 1 V7–V9 / Model 2 V1–V5.
- **Boundary Claims:** **`EXTERNAL_INDEPENDENT_VALIDATION = NOT_MEASURED`** (`H-1` chưa thực hiện). Không mở thêm Gemini benchmark, không tuyên bố Model 2 tối ưu toàn cục, không tuyên bố hiệu quả sư phạm khi chưa có đánh giá độc lập.
- **Production Deployment Requirements (Separate Dedicated Wave — NOT Executed Here):**
  - **Linux Runtime & Docker Image:** `backend/Dockerfile` cài `libgomp1` cho `llama-server` CPU Linux (`ubuntu-x64` `b12470`), `0` Gemini SDK; Docker host profile tối thiểu `4 vCPU / 4 GiB` (`--network none` verified ở `6,872.83 ms` p95, cgroup `1,323.8 MiB`).
  - **Persistent Model Storage & Off-Host Backup:** Nạp `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (`73f1484b...`) và `AxoV7` ngoài Git qua volume bền vững; cấu hình đích off-host backup cho gói `8.036 GiB` (`EXTERNAL_BACKUP_NOT_CONFIGURED`).
  - **Database Migrations:** `main` bổ sung `backend/alembic/versions/c7e3a1f9d2b4_admin_notifications_and_activation_meta.py` (và `main` worktree dirty có nháp `e1b4c9d7a2f8_add_shared_simulations_table.py`); cần kiểm tra `migration_preflight.py` + `alembic upgrade head` sau khi merge `main`.
  - **Environment Variables:** Sử dụng bộ mặc định Candidate 165 (`HYBRID_ROUTE_MODE=local-only-scoped`, `AXO_DYNAMIC_CONSTRUCTION_MODE=experimental`, `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized`, `AXO_CONSTRUCTION_EXECUTION=process`, `AXO_MODEL2_ADVISOR_MODE=trained_policy`, `CACHE_VERSION=165`, `AXO_CONSTRUCTION_ROUTES=off`).
  - **Vercel Frontend CI/CD Caution (`VERCEL_FRONTEND_DEPLOYMENT_RUNBOOK.md`):** Dự án Vercel `hoclieu.tech` tự động build/deploy mỗi khi `origin/main` được push; phải có quyết định riêng của Owner trước bất kỳ thao tác `git push origin main` nào.
