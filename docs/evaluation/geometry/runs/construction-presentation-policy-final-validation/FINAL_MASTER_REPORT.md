# CPPFV — Construction Presentation Policy & Final Validation

**Run ID:** `construction-presentation-policy-final-validation`  
**Wave ID:** `AXO_SS2_CPPFV`  
**Branch:** `feat/geometry-model2-development` (`<WT01>`)  
**Base Commit:** `7ded6e49400a110c969a763781a678a557bc57a5` (GCRPQ baseline)  
**Locked Candidate Product Diff SHA-256 (`git diff 7ded6e4940 -- backend/app frontend/src`):** `724a86b4e0d83eab86d8b33243e0f6b7c5136da8949a02fe9c21155654e85053` (`locked_before_holdout_execution = true`, zero post-holdout product edits)  
**Locked Internal Holdout Set SHA-256:** `90b41bbb060037c00b69b463699fd8425765a87018a11bd850c1e0d2fbf74b2e` (`20` cases: `17` positive, `3` negative)  
**Frozen Research Invariants Preserved:** `Rel98` artifact `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`, weights `3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca`, `operator_contract_hash_v2 = be5d09cbf387319c`, `CACHE_VERSION = "166"`, `DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, `AXO_VACL_MODE = "off"`, `STUDENT_TRAINING_ALLOWED = False`, `AUTHORIZED_TRAINING_ROLES = ["admin", "teacher"]`  
**Stop State:** `SESSION2_CONSTRUCTION_PRESENTATION_POLICY_FINAL_REVIEW`

---

## 1. Executive Summary & Honest Qualification Verdict

CPPFV generalized the presentation, language, multi-goal readout folding, dihedral witness grounding, and auxiliary visibility lifecycle mechanisms from `Scene3D` compilation through frontend step-timeline playback without touching M0, Model 2, `Rel98`, or the Exact Kernel:

1. **Before-vs-After Metric Deltas (`before_baseline_audit.json` -> `PRESENTATION_POLICY_QUALIFICATION.json`):**
   - `regression_33` (`33` renderable out of `34` specs; `P10V-6` `MISSING_GOAL` preserved):
     - Dihedral superseded helpers active at creation: `6 -> 0` (`active_dihedral_helper_sum = 0`)
     - Unretired circumsphere helpers: `6 -> 0` (`unretired_circumsphere_helper_sum = 0`)
     - Superseded focus leaks: `0`
     - `33/33` pass L4 `strict_node_replay=True`, continuity, point provenance, multi-plan switching, zero student leak, editability checks, and all 19 checks of `validate_student_presentation_output`.
   - `diagnostic_old_blind` (`14` positive + `2` negative, `role = DIAGNOSTIC_REGRESSION_ONLY`):
     - Dihedral superseded helpers active at creation: `3 -> 0`
     - Unretired circumsphere helpers: `3 -> 0`
     - GCRPQ's `3/14` multi-goal failures (`GCRPQ_BLIND_04_RTRI_MG_ANGLE_SPHERE`, `GCRPQ_BLIND_08_CUBOID_MG_VOL_DIAG`, `GCRPQ_BLIND_09_CYL_NUM_NO_ORPHAN`) now fold cleanly onto `CONSTRUCTION` steps; genuine standalone lateral-area observation (`GCRPQ_BLIND_10_CYL_LAT_AREA_SYMB`, `CPSEQ_CURVED_CYL_1`, `CPPFV_IH_11_CYL_3GOAL`) is preserved.
     - **`14/14` positive + `2/2` negative passed.**
   - `official_samples_22`: **`22/22` passed `validate_official_sample_scene_presentation`** (note: legacy static sample snapshots lack `coordinate_frame_id` and `point_provenance` dicts, matching GCRPQ `official_22_samples_audit.json` baseline behavior: `legacy_continuity_passed = 0`, `legacy_provenance_passed = 0`).
   - **Locked 20-Case `INTERNAL_HOLDOUT` (1-Shot on Frozen Candidate — Zero Post-Holdout Product Edits):**
     - `17/17` positive cases passed L4 `strict_node_replay=True`, continuity, point provenance, multi-plan switching, editability (`edit_bridge.py` aligned), AND **all 19 checks of `validate_student_presentation_output` (`validator_valid=True`, `validator_issues=[]`)**, with `active_dihedral_helper_sum = 0`, `unretired_circumsphere_helper_sum = 0`, and `superseded_focus_leaks_sum = 0`.
     - `3/3` negative holdout cases failed closed (`CPPFV_IH_18_NEG_COLLINEAR` & `CPPFV_IH_19_NEG_NONCUTTING_SPHERE` -> `DEGENERATE_CONSTRUCTION`; `CPPFV_IH_20_NEG_UNDERDETERMINED` -> `NOT_RUN_FAIL_CLOSED_FRAME`).
     - **`16/17` positive passed overall strict suite (`INTERNAL_HOLDOUT_NOT_PASSED`):** `CPPFV_IH_09_SKEW_MULTIPLAN` failed `student_zero_leak=False` (`validate_projected_student_bundle`) because the problem statement specifies given edge `MQ = 4a` while the target answer is also `q1 = '4a'`, and the pre-existing `ctx_only` regex at `presentation_adapter.py:3786-3787` flagged Step 0 (`INIT`/`given` premise `"Dựng hình chữ nhật MNPQ với MN = 3a, MQ = 4a."`). Non-given steps `1..4` had zero leakage violations, `prohibited_keys_found = []`, and rendered student DOM in Headless Chromium showed zero target leaks. Per §9.3 strict freeze, product code was NOT patched post-holdout, and this failure is reported honestly.
   - **19-Check Validator Latency (`sample_size = 64` compiled cases):** `median = 1.066 ms`, `p95 = 2.103 ms`, `max = 7.149 ms`.
   - **Zero-Port Headless Chromium (`<WT01>/frontend/dist`, SwiftShader WebGL):** **`86/86` cases WebGL healthy** (`22` samples + `33` regression + `14` diagnostic + `17` holdout), non-blank canvas, zero student edit pencils, zero `#dock-goal-summary`, zero DOM `"Kết luận mục tiêu"`, zero answer/machine-ID leaks in DOM, zero console/page errors; **`10/10` behavioral proofs passed** (`pyr_13`, `cyl_11`, `cone_10`, `cone_17` with `diff_backward = 0`, autoplay play/pause/jump determinism, dihedral finite rays `S2_17`/`IH_05`/`IH_16`, multi-plan switch `Cách 1/3 <-> Cách 2/3` `diff = 0`, 3-tier `"Xem giải thích"`/`"Thu gọn"`, Live Teacher Step Editor + `INELIGIBLE_PREMISE_MUTATED` + Student HTTP `403`), producing `19` curated PNGs (`6.308 MiB < 20 MiB`).

---

## 2. Final Qualification Gates (§12 Gate A–N)

| Gate | Requirement | Verdict | Observed Evidence |
|---|---|---|---|
| **Gate A** | M0, Model 2 & frozen research baseline preserved | `PASS` | `Rel98` (`efc30dde...`), weights (`3417fb26...`), `operator_contract_hash_v2` (`be5d09cb...`), `CACHE_VERSION=166`, `DEFAULT_SEARCH_ENGINE="optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE="v5_shipped"` verified identical before & after commit (`lock_cache_identity.py --verify` exit `0`). |
| **Gate B** | Mathematical correctness & strict replay | `PASS` | `33/33` regression, `14/14` diagnostic positive, and `17/17` positive `INTERNAL_HOLDOUT` passed L4 `strict_node_replay=True`, continuity, point provenance, multi-plan parity; `3/3` negative holdout & `2/2` negative diagnostic failed closed; `P10V-6` preserved `MISSING_GOAL`. |
| **Gate C** | Copy faithful to source problem statement | `PASS` | `unit_fidelity`, `point_provenance_and_visibility`, `witness_geometric_soundness`, and `step_copy_semantic_alignment` passed `64/64` compiled cases; subjective full-prose review marked `OWNER_REVIEW_PENDING`. |
| **Gate D** | Concise action-focused Cấp 1 titles | `PASS` (automated) / `OWNER_REVIEW_PENDING` (style) | `normalize_three_tier_step_copy` and `graph.py` tightened Cấp 1 phrasing across init/plane-trace/3-perp/witness steps; `sample_grade_three_level_copy` passed `64/64`. Subjective Vietnamese elegance remains `OWNER_REVIEW_PENDING`. |
| **Gate E** | Non-duplicate Cấp 2 & valuable Cấp 3 | `PASS` (automated) / `OWNER_REVIEW_PENDING` (pedagogy) | `are_texts_paraphrase_or_duplicate` + frontend `isParaphraseOrFillerRationale` / `isSubstantiveJustification` suppressed paraphrase subtitles & filler justifications; `no_paraphrase_or_duplicate_subtitle` and `selective_valuable_justification` passed `64/64`; Chromium confirmed `"Xem giải thích"` absent on simple Step 5 (`IH_04`) and expandable on Step 6 (`IH_04`). |
| **Gate F** | Pedagogically meaningful step partitioning | `PASS` (automated) / `OWNER_REVIEW_PENDING` (pedagogy) | `non_empty_visual_delta_per_step` and `step_monotonicity_and_continuity` passed `64/64`; zero synthetic `"Kết luận mục tiêu"` labels across all cases and DOM. |
| **Gate G** | Multi-goal `MEASURE_GOAL` DAG readout folding | `PASS` | DAG multi-goal folding closed GCRPQ's `3` multi-goal failures (`BLIND_04`, `08`, `09`) while preserving genuine standalone lateral-area observation (`BLIND_10`, `CPSEQ_CURVED_CYL_1`, `IH_11`); `multi_goal_readout_completeness` & `no_redundant_trailing_measure_step` passed `64/64`. |
| **Gate H** | Generalized auxiliary visibility lifecycle | `PASS` | `superseded_math_helper`, `cutting_plane`, `solid_face_plane`, circumsphere axis/bisectors, `hide_after_step`, `reappear_steps`, and cross-goal retirement verified `0` active dihedral helpers, `0` unretired circumsphere helpers, `0` superseded focus leaks across `64/64` cases + `auxiliary_lifecycle_completeness` & `cross_goal_auxiliary_isolation` (`64/64`). |
| **Gate I** | Reversibility & multi-plan determinism | `PASS` | Chromium verified `CPPFV_IH_13` (`diff_back=0`), `CPPFV_IH_11` (`diff_back=0`), `CPPFV_IH_10` (`diff_back=0`), `CPPFV_IH_17` (`diff_back=0`), autoplay/pause/random jump determinism, and `CPPFV_IH_14` `Cách 1/3 -> Cách 2/3 -> Cách 1/3` (`diff=0`). |
| **Gate J** | Official sample & generated contract parity | `PASS` | `22/22` official samples passed `validate_official_sample_scene_presentation`, `64/64` generated cases passed `sample_and_generated_contract_consistency`; visual parity confirmed in sheets `11` & `12`. (Legacy static snapshots lack `coordinate_frame_id`/`point_provenance`.) |
| **Gate K** | Zero answer disclosure to students | `PARTIAL_SCANNER_FALSE_POSITIVE` | `86/86` Chromium Student DOM renders had `0` leaks (`prohibited_keys_found=[]` everywhere). Backend automated `validate_projected_student_bundle` passed `33/33` reg, `14/14` diag, and `16/17` holdout, flagging Step 0 (`INIT`/`given` premise `"MQ = 4a"`) on `CPPFV_IH_09_SKEW_MULTIPLAN` where `target_answers={'q1': '4a'}`. |
| **Gate L** | Teacher Editor & VACL safety no regression | `PASS` | Folded-step editability aligned `64/64`; Chromium Playwright verified Teacher equivalent `SM/SA=1/2` (`GEOMETRY_VERIFIED`), premise-mutating `SM/SA=1/4` isolated (`EXPLORATORY_PREMISE_MUTATED` / `INELIGIBLE_PREMISE_MUTATED` in SQLite), invalid `SZ` HTTP `422`, and Student HTTP `403`. `AXO_VACL_MODE="off"`, `STUDENT_TRAINING_ALLOWED=False`. |
| **Gate M** | Locked `INTERNAL_HOLDOUT` passes all criteria | `INTERNAL_HOLDOUT_NOT_PASSED` | `17/17` math/L4/continuity/provenance/multiplan/19-check validator/editability & `3/3` fail-closed negative passed; **`16/17` strict automated pass** (`CPPFV_IH_09` `student_zero_leak=False`). Kept unpatched per §9.3 (`not_claimed_as_external_validation = true`). |
| **Gate N** | Build, test & source identity integrity | `PASS` (scoped) | Pre-holdout `npm run build` (14.16s), `102/102` geometry Vitest (`1432/1432` tests), **`14` targeted backend pytest suites (`106 passed, 2 deselected` `@pytest.mark.postgres`, `0` failed, `99.99s`)** + separately observed `1` pre-existing `7ded6e4940` baseline failure in `test_session2_learnable_policy_and_closure.py:250` (`cs_rect` raw PSG string missing trailing `.` from `planner.py:615`), `lock_cache_identity.py --verify` (`0`), `reproduce_cppfv.py --verify --json` (`ok=true`), zero host-path leaks in CPPFV bundle. |

**Visual Inspection Observations Recorded Honestly:**  
Inspecting all `19/19` PNGs in `visual/` plus `smoke_CPPFV_IH_13_PYR_3GOAL_FULL.png` via `read_file` confirmed clean 3D rendering, right-angle markers (`M`, `H`) without `(α)/d/d'` label overlap (`S2_17`, `IH_05`), multi-family helper retirement/restoration, and Step Editor RBAC behavior. Three minor visual/copy polish items were observed and logged without mutating frozen code:
1. Frontend `scene3d-semantic-policy.ts` emits fallback badge subtitles (`"Dựng đối tượng từ các điểm và cạnh đã xác định ở các bước trước."` / `"Tiếp tục dựng từ hình đã có ở bước trước."`) on construction steps whose `pedagogical_subtitle` is `None` (`IH_04` step 6/9, `IH_13` step 11/12, `IH_14` steps 4/8 & 7/8).
2. On `IH_17` step 6/6, cutting-plane quad `(P)` retires cleanly while its text badge `(P)` remains near the circular section.
3. On `IH_16` step 5/5 (obtuse rhombus dihedral), the subtitle reads `"SA ⊥ (BAC) nên BA ⊥ SA."` (mathematically equivalent to `(ABCD)`, whereas the displayed face label is `(ABCD)`).

---

## 3. Evidence-Backed Answers to All 15 Mandatory Questions (§14)

1. **Cơ chế ẩn hình phụ đã áp dụng cho toàn hệ thống hay vẫn chỉ tập trung vào mặt cầu ngoại tiếp?**  
   **Observed:** Đã tổng quát hóa toàn hệ thống theo bản chất hình phụ trong `presentation_adapter.py::compile_proof_graph_to_scene3d` và `scene3d-auxiliary.ts::auxiliaryHiddenAt`: bao phủ mặt phẳng phụ & dây cung dựng vuông góc (`H_E`/`seg_E_H`, `H_H`/`seg_H_H`, mặt phẳng `(KEF)`/`(ABC)`), tia/mặt phẳng góc nhị diện thay thế (`superseded_math_helper`: `pl_dihedral`, `ray_p1`, `ray_p2`), mặt phẳng cắt sau khi hoàn thiện thiết diện (`cutting_plane`: `pl_sec`, `pl_P`, `pl_Q`), mặt phẳng trùng mặt khối (`solid_face_plane`), hệ đường sinh/trục/trung trực mặt cầu ngoại tiếp (`ax_circ`, `bis_*`, `cone_bis_mid_*`, `seg_gen_*`), và thu hồi chéo mục tiêu trên bài đa mục tiêu. Chromium kiểm chứng trực tiếp trên cả 4 họ (chóp, trụ, nón ngoại tiếp, nón thiết diện song song).

2. **Những nhóm phép dựng nào đã được kiểm chứng trực tiếp?**  
   **Observed:** Hình chóp đứng/xiên/đáy chữ nhật/thoi/tam giác vuông (khoảng cách điểm–mặt, góc đường–mặt, góc nhị diện nhọn & tù, chéo nhau đa phương án, mặt cầu ngoại tiếp, thiết diện tỉ lệ & dùng chung điểm phụ); lăng trụ tam giác đều/xiên & hình hộp chữ nhật/lập phương (góc nhị diện, đường chéo, thể tích đa mục tiêu, thiết diện song song); khối nón (mặt cầu ngoại tiếp, thiết diện song song đáy, khối nón đồng dạng); khối trụ (thiết diện song song trục, khoảng cách, diện tích xung quanh); mặt cầu (giao tuyến mặt phẳng); `22` bài mẫu chính thức; `3` ca âm `INTERNAL_HOLDOUT` & `2` ca âm chẩn đoán (`DEGENERATE_CONSTRUCTION`, thiếu dữ kiện); và `P10V-6` (`MISSING_GOAL`).

3. **Hình phụ xuất hiện, biến mất và xuất hiện trở lại dựa trên điều kiện nào?**  
   **Observed in code & Chromium:**  
   - *Xuất hiện:* Tại đúng `step_index` nơi phép dựng tạo đối tượng được giới thiệu (đơn điệu theo topo & `point_provenance`, chỉ khi cơ sở hình học đã sẵn sàng).  
   - *Biến mất:* Nếu `visual_role == "superseded_math_helper"` -> ẩn ngay (`hide_after_step = -1`, ví dụ `pl_dihedral`, `ray_p1`, `ray_p2` khi đã có tia hữu hạn `MA', MA`). Ngược lại, `auxiliaryHiddenAt` ẩn tại bước `k` khi: `k > visibility_lifecycle.hide_after_step` và `k` không thuộc `reappear_steps`; hoặc hết nhóm mục tiêu (`isCrossGoalRetired`: `fStepGoals` khác `goal_group_ids`, ngoại trừ đối tượng `"given"`/`"free"`); hoặc `retired_ids` tại bước `<= k` khi không còn là mục tiêu/tiêu điểm của bước hiện tại.  
   - *Xuất hiện trở lại:* Hoàn toàn tất định theo hàm thuần `auxiliaryHiddenAt(scene, stepIndex)` khi tua lùi hoặc chuyển mục tiêu về bước `k <= hide_after_step` hay bước `k ∈ reappear_steps` (`diff_back = 0` trong Chromium trên `IH_13`, `IH_11`, `IH_10`, `IH_17`).

4. **Cách sinh câu văn đã thay đổi tận gốc ở đâu?**  
   **Observed:** Trong `educational_presentation.py` (`are_texts_paraphrase_or_duplicate`, `normalize_three_tier_step_copy`), `graph.py`, `presentation_adapter.py` (`_append_sphere_and_section_radius_witnesses`, `_detect_parallel_section_trace`, `_derive_step_pedagogical_metadata`, `compile_proof_graph_to_scene3d`) và đồng bộ ở `scene3d-semantic-policy.ts` (`isParaphraseOrFillerRationale`, `isSubstantiveJustification`, `buildDynamicPresentationPlan`, `buildPedagogicalStepNarration`): thay vì ghép nhãn máy/câu giải thích lặp từ `learner_text`, mọi bước đi qua bộ chuẩn hóa 3 cấp tách rõ: Cấp 1 nêu đúng thao tác dựng ngắn gọn, Cấp 2 chỉ giữ khi bổ sung tính chất/quan hệ mới (không lặp chữ/paraphrase Cấp 1), và Cấp 3 chỉ giữ lập luận định lý thực chất (loại bỏ câu khuôn mẫu).

5. **Vì sao nội dung mới gần với văn phong bài mẫu hơn?**  
   **Observed:** Cấp 1 ngắn hóa các câu khởi tạo đáy/chiều cao/hoàn thiện khối theo đúng chuẩn `22` bài mẫu chính thức (bỏ `"bằng cạnh..."` / `"độ dài đúng theo dữ kiện..."` dài dòng ở `graph.py`), bỏ tiền tố/hậu tố máy (`"Kết luận mục tiêu"`, ký hiệu `d, d'`, `(α)` chồng chéo ở nhị diện), và kiểm tra tính nhất quán qua `validate_official_sample_scene_presentation` (`22/22`) lẫn `sample_and_generated_contract_consistency` (`64/64`). Đánh giá cảm quan văn phong tiếng Việt tự nhiên của con người vẫn giữ trạng thái `OWNER_REVIEW_PENDING`.

6. **Có còn câu chính và diễn giải lặp ý không?**  
   **Observed:** Trên tất cả `64/64` ca biên dịch (`33` regression, `14` diagnostic, `17` holdout), `validate_student_presentation_output` kiểm tra #12 `no_paraphrase_or_duplicate_subtitle` đạt `64/64` (`0` vi phạm); phía frontend cũng lọc lại qua `isParaphraseOrFillerRationale`. (Lưu ý trung thực ở UI ảnh: bước đơn giản không có `pedagogical_subtitle` từ backend vẫn có thể hiện chuỗi badge mặc định ngắn ở `scene3d-semantic-policy.ts`, không lặp nội dung thao tác Cấp 1 nhưng là hạng mục cần tinh chỉnh ở UI integration.)

7. **Khi nào bước dựng có nút `Xem giải thích`?**  
   **Observed in `scene3d-semantic-policy.ts` & Chromium (`09_3tier_language_collapsed_vs_expanded_sheet.png`):** Nút `Xem giải thích` chỉ xuất hiện khi bước đang chọn (`active`) có `justification_text` đạt `isSubstantiveJustification` (chứa định lý/quan hệ hình học giải thích *vì sao*, ví dụ mặt phẳng trung trực `(α)`, dấu 3 đường vuông góc `EH ⊥ (KFG)`, góc phẳng nhị diện `∠A'MA`, mặt phẳng song song đáy `(α)`); ngược lại bước thao tác đơn thuần như `"Lấy M là trung điểm của đoạn PS"` (`IH_04` Bước 6/9) ẩn hoàn toàn nút này (`simple_step_no_toggle = true`).

8. **Bước cuối có còn nhãn `Kết luận mục tiêu` hoặc bước quan sát dư thừa không?**  
   **Observed:** `0` nhãn `"Kết luận mục tiêu"` trên toàn bộ `64` ca biên dịch, `22` bài mẫu và `86/86` ca DOM Chromium. Bước đo lường cuối chỉ còn xuất hiện ở dạng `OBSERVATION` thực sự cần thiết trên bài có đại lượng quan sát trực tiếp từ mặt/hình đã dựng (ví dụ `GCRPQ_BLIND_10`, `CPSEQ_CURVED_CYL_1` Bước 6, `CPPFV_IH_11_CYL_3GOAL` Bước 6 cho diện tích xung quanh trụ), còn toàn bộ `no_redundant_trailing_measure_step` đạt `64/64`.

9. **Ba lỗi đa mục tiêu của GCRPQ đã được xử lý thế nào?**  
   **Observed:** Đã thay cơ chế gộp tuyến tính cũ trong `compile_proof_graph_to_scene3d` bằng gộp theo đồ thị phụ thuộc DAG (bỏ qua self-loop `GOAL`/`GIVEN`) để mỗi `MEASURE_GOAL` gắn về đúng bước dựng hỗ trợ gần nhất của chính mục tiêu đó mà không xóa `OBSERVATION` độc lập. Kết quả thực nghiệm trên tập chẩn đoán `diagnostic_old_blind` và regression: cả 3 ca từng lỗi ở GCRPQ (`GCRPQ_BLIND_04_RTRI_MG_ANGLE_SPHERE`, `GCRPQ_BLIND_08_CUBOID_MG_VOL_DIAG`, `GCRPQ_BLIND_09_CYL_NUM_NO_ORPHAN`) nay đều gộp `kq_goal_1` và `kq_goal_2` vào các bước `CONSTRUCTION` tương ứng và **đạt `14/14`**.

10. **Có mất phép dựng trung gian quan trọng khi gộp bước không?**  
    **Observed:** Không. Toàn bộ `created_ids` của các phép dựng trung gian vẫn nằm trong `formation.steps` và `events`, `non_empty_visual_delta_per_step` đạt `64/64`, `step_monotonicity_and_continuity` & `point_provenance_and_visibility` đạt `64/64`, và L4 `strict_node_replay=True` đạt `64/64`. Việc gộp chỉ thu hồi các bước chỉ đọc đại lượng (`MEASURE_GOAL`) vào bước hình học đã tạo chứng cứ cho đại lượng đó.

11. **Tập kiểm định mới có kết quả ra sao?**  
    **Observed (`INTERNAL_HOLDOUT`, không chỉnh mã sản phẩm sau khi chạy):**  
    - **`17/17` ca dương** đạt L4 `strict_node_replay=True`, continuity, provenance, multiplan, editability (theo đúng quy tắc `edit_bridge.py`), **và toàn bộ `19/19` kiểm tra của `validate_student_presentation_output` (`validator_issues=[]`)**, với `active_dihedral_helper_sum = 0`, `unretired_circumsphere_helper_sum = 0`, `superseded_focus_leaks_sum = 0`.  
    - **`3/3` ca âm** từ chối an toàn đúng kỳ vọng.  
    - **Phán quyết tự động nghiêm ngặt: `16/17` dương + `3/3` âm -> `INTERNAL_HOLDOUT_NOT_PASSED`** do `CPPFV_IH_09_SKEW_MULTIPLAN` vướng `student_zero_leak=False` ở Bước 0 (`INIT`/`given` `"Dựng hình chữ nhật MNPQ với MN = 3a, MQ = 4a."` trùng token `'4a'` với đáp số `q1='4a'` tại bộ quét `ctx_only` có sẵn ở `presentation_adapter.py:3786-3787`, trong khi các bước `1..4` và `prohibited_keys_found` lẫn giao diện Chromium đều sạch `0` rò rỉ).  
    - Ghi nhận trung thực: vì agent tham gia cả thiết kế lẫn tạo bộ ca mới, tập này chỉ mang vai trò `INTERNAL_HOLDOUT` (không phải xác minh độc lập bên ngoài).

12. **Những vấn đề nào validator chưa phát hiện được?**  
    **Observed / Boundary:** (a) Bộ quét rò rỉ `validate_projected_student_bundle` tạo dương tính giả trên câu giả thiết Bước 0 khi số đo cạnh đề bài trùng giá trị đáp số như `CPPFV_IH_09`; (b) Độ hay/tự nhiên của văn phong tiếng Việt ngoài quy tắc chống trùng 3 cấp và độ dễ nhìn mỹ thuật của bố cục 3D ở góc quay bất kỳ cần con người kiểm trực tiếp (`OWNER_VISUAL_REVIEW_PENDING`); (c) Các ca không biên dịch `Scene3D` (`MISSING_GOAL`, `DEGENERATE_CONSTRUCTION`) được cổng đầu vào/M0 xử lý trước validator trình bày; (d) Chất lượng trích xuất NLU / Gemini thượng nguồn nằm ngoài phạm vi validator `Scene3D`.

13. **M0, Model 2 và Rel98 có giữ nguyên không?**  
    **Observed:** **Có, giữ nguyên tuyệt đối 100%.** `Rel98` (`efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`), weights (`3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca`), `operator_contract_hash_v2` (`be5d09cbf387319c`), `CACHE_VERSION = "166"`, `DEFAULT_SEARCH_ENGINE = "optimized"`, và `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"` không thay đổi bất kỳ byte nào. Không chạy lại benchmark nghiên cứu M0/Model 2 vì danh tính thuật toán tìm kiếm & mô hình không đổi.

14. **Teacher Editor và VACL safety có hồi quy không?**  
    **Observed:** **Không hồi quy.** Alignment của `run_cppfv_eval.py` xác nhận mọi bước dựng hình mới tạo không gian (kể cả bước gộp `readout_ids`) đều có `editable = True` trên `64/64` ca, trong khi bước chỉ tạo quan hệ/đọc đại lượng trả `READOUT_STEP_NOT_EDITABLE` theo đúng thiết kế `edit_bridge.py`. Live Chromium worker xác nhận Giáo viên sửa tương đương (`SM/SA=1/2`) -> `GEOMETRY_VERIFIED`, sửa sai giả thiết (`SM/SA=1/4`) -> lưu `EXPLORATORY_PREMISE_MUTATED` / `INELIGIBLE_PREMISE_MUTATED` trong SQLite và giữ nguyên cảnh hợp lệ trên UI, sửa vô nghĩa (`SZ`) -> HTTP `422`, Học sinh -> HTTP `403`. `AXO_VACL_MODE = "off"`, `STUDENT_TRAINING_ALLOWED = False`, `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`.

15. **SS2 còn blocker nào trước tích hợp với SS1 và MAIN?**  
    **Observed:**  
    - **Blocker mới phát hiện/làm rõ trong CPPFV:** Sửa regex `ctx_only` của `validate_projected_student_bundle` / `validate_student_facing_no_answer_leakage` (`presentation_adapter.py:3578-3606, 3786-3787`) để không báo giả Bước 0 `INIT`/`given` khi giá trị giả thiết trùng đáp số (`CPPFV_IH_09`), rồi nghiệm thu lại ở lượt tích hợp; xử lý 3 điểm tinh chỉnh giao diện nhỏ ghi nhận từ kiểm tra ảnh (fallback badge subtitle khi `pedagogical_subtitle` rỗng, nhãn chữ `(P)` còn sót sau khi ẩn quad ở `IH_17`, chuẩn `(BAC)->(ABCD)` ở `IH_16`); và xử lý dứt điểm assertion dấu chấm cuối ở `planner.py:615` / `graph.py` cho `test_session2_learnable_policy_and_closure.py:250` (phát sinh từ lúc GCRPQ `7ded6e4940` tắt `_downstream_purpose_clause` / `_attach_purpose_clause`, trong khi `Scene3D` đã chuẩn hóa dấu chấm qua `normalize_three_tier_step_copy`).  
    - **Ranh giới liên phiên §20 giữ nguyên:** Nối `/api/analyze` đầy đủ giữa `MAIN + SS1 + SS2` (bao gồm `project_student_facing_construction_bundle` đóng `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` trên `MAIN`), nối `TrustedActorContext` & `build_effective_vacl_cache_identity`, chính sách UI cho sửa bước khám phá, `highlight_geometry`/`MISSING_GOAL`, `@pytest.mark.postgres` / Linux container SLA, kiểm định độc lập `H-1` (`NOT_MEASURED`), thiết kế UI cuối (`UI_REDESIGN_DEFERRED_TO_INTEGRATION`), và phê duyệt của Owner (`OWNER_VISUAL_REVIEW_PENDING`, `OWNER_INTEGRATION_APPROVAL_PENDING`).

---

## 4. Mandatory Stop State & Boundary Flags (§15)

- `SESSION2_CONSTRUCTION_PRESENTATION_POLICY_FINAL_REVIEW`
- `OWNER_VISUAL_REVIEW_PENDING`
- `OWNER_INTEGRATION_APPROVAL_PENDING`
- `UI_REDESIGN_DEFERRED_TO_INTEGRATION`
- `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`
- `CANDIDATE_167_CREATED = NO`
- `PRODUCTION_DEPLOYMENT_VERIFIED = NO`
- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`
