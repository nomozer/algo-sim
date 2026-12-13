# GCRPQ — Generalized Construction Reliability & Pedagogical Qualification

**Run ID:** `generalized-construction-reliability-pedagogical-qualification`  
**Wave ID:** `AXO_SS2_GCRPQ`  
**Branch:** `feat/geometry-model2-development` (`<WT01>`)  
**Base Commit:** `96f940810841467df06950a2bed25a6c2897d6b6`  
**Locked Candidate Product Diff SHA-256:** `4dfbc6fcf0da787e8e147b657bd1cda6e811220a2e15d450ba69a8155a5af9d1` (`locked_before_blind_execution = true`, zero post-blind product edits)  
**Preregistered Blind Set SHA-256:** `798984de25f44894524161c45ce8185de1e0b05ae3518ee636f823f1465449aa` (`16` independent cases: `14` positive, `2` negative)  
**Frozen Rel98 Policy:** Preserved byte-for-byte (`efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`, weights `3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca`)  
**Stop State:** `SESSION2_GENERALIZED_CONSTRUCTION_RELIABILITY_AND_PEDAGOGICAL_QUALIFICATION_REVIEW`

---

## 1. Executive Summary (Honest Qualification Outcome)

GCRPQ shifted SS2 from single-case patching to shared root-cause generalization across bridge unit inference, exact rational geometry witnesses, point-relevance pruning, three-level pedagogical copy generation, exact rational plane-face & visibility lifecycle metadata, an 11-invariant compile-time validator (`validate_student_presentation_output`), and 5-way Teacher edit semantic classification with strict database/export isolation against premise mutations.

On the locked candidate (`4dfbc6fcf0da787e8e147b657bd1cda6e811220a2e15d450ba69a8155a5af9d1`, verified before running any blind case with **zero post-blind tuning**):

- **Regression & Generalization Development Set (`34` specs):** `33/33` renderable cases passed all 11 runtime validator checks, L4 `strict_node_replay=True`, continuity, point provenance, multi-plan switching, zero student answer leaks, zero `"Kết luận mục tiêu"` labels, and `20/20` CRPF rubric; `P10V-tetrahedron-midpoint_construction-6` preserved `MISSING_GOAL`.
- **1-Shot Preregistered Blind Set (`16` cases):**
  - **Mathematical / Safety / Fail-Closed:** `14/14` positive cases planned (`GOAL_VERIFIED`), passed L4 `strict_node_replay=True`, continuity, point provenance, multi-plan switching, student zero-leak, and `20/20` CRPF rubric; `2/2` negative cases failed closed (`DEGENERATE_CONSTRUCTION`).
  - **Strict 11-Invariant Runtime Validator:** **`11/14` positive + `2/2` negative (`13/16`) passed**, while **`3/14` multi-goal positive blind cases** (`GCRPQ_BLIND_04_RTRI_MG_ANGLE_SPHERE`, `GCRPQ_BLIND_08_CUBOID_MG_VOL_DIAG`, `GCRPQ_BLIND_09_CYL_NUM_NO_ORPHAN`) failed check #8 (`REDUNDANT_TRAILING_MEASURE_STEP` / `no_redundant_trailing_measure_step`) because goal #1 (`kq_goal_1`) folded onto `steps[-2]` while goal #2 (`kq_goal_2`) remained an unfolded `OBSERVATION` step (`steps[-1]`). Per the strict no-post-blind-tuning rule, the locked candidate remained frozen and the blind qualification verdict is honestly reported as **`INDEPENDENT_QUALIFICATION_NOT_PASSED`**.
- **Runtime Validator Overhead & Mutation Detection:** `14/14` controlled synthetic mutations detected in `test_gcrpq_generalized_reliability.py`; measured across `47` compiled cases (`33` regression + `14` blind positive), median validator overhead is **`0.911 ms`** (`mean = 1.083 ms`, `p95 = 1.785 ms`, `max = 2.32 ms`, `3.695%` of `29.319 ms` mean compile time).
- **Zero-Port Headless Chromium (`WT-01/frontend/dist`):** **`69/69` cases WebGL healthy** (`33` regression + `14` blind + `22` official samples), non-blank canvas, zero console/page errors, zero DOM `"Kết luận mục tiêu"`, zero student pencil buttons, exact reversible auxiliary hiding (`diff_restored = 0.0` on `P75_47_mg_rtri` and `chop-mat-cau-ngoai-tiep`), and live Teacher Step Editor + Student HTTP `403` RBAC verified.
- **Automated Suites:** Frontend geometry Vitest `101/101` files (`1430/1430` tests), `npm run build` (`tsc -b && vite build`, `8.95s`), `lock_cache_identity.py --verify` (exit `0`, `CACHE_VERSION 166`), and `10` backend pytest suites (`83 passed, 2 deselected` from `@pytest.mark.postgres` per `backend/pytest.ini`).

---

## 2. Final Acceptance Gates (Gate A–L)

| Gate | Status | Evidence Summary |
|---|---|---|
| **Gate A — Generalized Architecture** | `PASS` | 7 root-cause families (`RC-01..RC-07`), capability matrix in [`GENERALIZED_CAPABILITY_AND_ROOT_CAUSE_MATRIX.json`](GENERALIZED_CAPABILITY_AND_ROOT_CAUSE_MATRIX.json), zero case hardcoding |
| **Gate B — Mathematical & Source Fidelity** | `PASS` | Word-boundary unit inference, exact Gram rational witnesses, `14/14` blind positive L4 passed, `2/2` blind negative `DEGENERATE_CONSTRUCTION` |
| **Gate C — Point & Object Provenance** | `PASS` | `classify_point_necessity` omits orphan `D` (`CPSEQ_CURVED_CYL_1`), `Z` (`CRPF_GEN_07`), verified across Chromium DOM label checks |
| **Gate D — Educational Language** | `PASS` | Purpose filler `_downstream_purpose_clause` removed, 3-level copy deduped, zero `5a`/`8a` on numeric solids |
| **Gate E — Learner Step Semantics** | `PARTIAL` | Zero `"Kết luận mục tiêu"` across `69/69` UI renders & `22/22` samples; trailing folding leaves 2nd `MEASURE_GOAL` unfolded in `3/14` multi-goal blind cases |
| **Gate F — Contextual Visibility** | `PASS` | Exact rational `coincides_with_solid_face`, `visual_role`, `visibility_lifecycle`, `retired_ids`; `diff_restored = 0.0` on backward scrubbing |
| **Gate G — Generalization** | `NOT_PASSED` | `33/33` regression pass, `14/14` synthetic mutations caught, `16/16` blind hard math/safety pass, **`13/16` strict blind validator pass** (`INDEPENDENT_QUALIFICATION_NOT_PASSED`) |
| **Gate H — Runtime Reliability** | `PASS` | `validate_student_presentation_output` (`11` checks, `0.911 ms` median overhead), fail-closed negative & `MISSING_GOAL` boundaries preserved |
| **Gate I — Teacher Edit & Learning Safety** | `PASS` | Teacher/Admin-only RBAC preserved, non-primary `pending_premise_map` checked, `PREMISE_MUTATING_EXPLORATORY` persisted as `INELIGIBLE_PREMISE_MUTATED` & blocked from `promote_to_training=True`; frozen frontend `construction-step-edits.ts:110` defensively keeps original premise UI |
| **Gate J — Browser & Visual Evidence** | `PASS` | `69/69` WebGL Chromium healthy, `5` contact sheets, `29` curated PNGs inspected via `read_file` |
| **Gate K — Scientific Integrity** | `PASS` | `M0` & `Model 2` untouched, `Rel98` unchanged, `0` external AI calls, `INDEPENDENT_QUALIFICATION_NOT_PASSED` reported without post-blind tuning |
| **Gate L — Handoff Readiness** | `PASS` | Full receipts, `SHA256SUMS.txt`, `reproduce_gcrpq.py`, canonical docs updated, open multi-goal blocker & §20 boundaries documented |

---

## 3. Complete Evidence-Backed Answers to All 25 Final Questions (§22)

1. **Chuyển từ sửa từng bài sang sửa theo nhóm nguyên nhân:** Mọi lỗi CRPF được quy về 7 nhóm nguyên nhân dùng chung (`RC-01..RC-07` trong `GENERALIZED_CAPABILITY_AND_ROOT_CAUSE_MATRIX.json`: chuẩn hóa đơn vị bằng word-boundary regex thay substring, tỉa điểm nội bộ không tham chiếu, cấp phát nhãn không phụ thuộc chuỗi đơn lẻ, kiểm chứng song song/thiết diện hữu tỷ, hợp đồng phân tầng câu chữ 3 cấp, metadata `coincides_with_solid_face`/`visibility_lifecycle` hữu tỷ thay heuristic float trên frontend, và validator 11 bất biến lúc biên dịch). Không hardcode bất kỳ ID bài hay nhãn đỉnh nào.
2. **Các nhóm phép dựng đã bao phủ:** Hình chóp đáy chữ nhật/vuông/tam giác vuông/cân/tổng quát (khoảng cách, góc đường-mặt, góc nhị diện, chéo nhau đa phương án, mặt cầu ngoại tiếp); lăng trụ tam giác & hình hộp/lập phương (góc nhị diện, đường chéo, thiết diện song song/chia tỉ lệ); khối tròn xoay (nón thiết diện song song đáy + mặt cầu ngoại tiếp, trụ thiết diện song song trục, mặt cầu cắt mặt phẳng); các ca suy biến (`BLIND_15`, `BLIND_16`) và biên `MISSING_GOAL`.
3. **Nhóm chưa hỗ trợ hoặc chưa đạt trọn vẹn:** (a) **Đa mục tiêu có 2+ `MEASURE_GOAL`** mà mục tiêu thứ 2 không tự gộp được bước `OBSERVATION` cuối (`BLIND_04`, `08`, `09` lộ rõ trên validator #8); (b) **Pure construction thiếu mục tiêu** (`MISSING_GOAL` / `highlight_geometry` vẫn từ chối); (c) **Ngôn ngữ tự nhiên + NLU Gemini / `H-1`** ngoài phạm vi SS2 cô lập.
4. **Quy trách nhiệm lỗi CRPF theo tầng:** Rò rỉ đơn vị `'a'` thuộc **Bridge + Presentation** (`bridge.py` + `educational_presentation.py`); điểm dư `D`/`Z` & nhãn máy thuộc **Graph + Presentation** (`graph.py` + `presentation_adapter.py`); heuristic mặt phẳng float & nhãn `'Kết luận mục tiêu'` thuộc **Adapter + Frontend (`scene3d-auxiliary.ts`, `scene3d-semantic-policy.ts`)**; thiếu phân tách mutation DB thuộc **VACL Edit Bridge + Step Edit Router + Feedback Dataset**. Không có lỗi nào thuộc M0 hay Model 2.
5. **Có sửa M0 hoặc Model 2 không? Vì sao?** **Không.** Kết quả CRPF/GCRPQ cho thấy 100% các ca đã có lời giải L4 chính xác từ M0 + Model 2 `Rel98`; mọi khuyết tật phát hiện đều nằm ở tầng biên dịch/trình bày, kiểm chứng runtime và quản trị dữ liệu sửa bước. Sửa M0/Model 2 sẽ phá vỡ `Rel98` đã đóng băng.
6. **Bảo toàn giả thiết đề bài:** `_infer_source_length_unit` (dùng regex token ranh giới từ) và `resolve_effective_display_length_unit` đồng bộ hóa đơn vị đo hiệu dụng theo `frame.problem_text`, ngăn không tự gắn `'a'` vào bài số thuần (`length_unit="1"`) hoặc mất `'cm'`. Trên Step Editor, `_check_source_premises_and_goal_preserved` kiểm tra **mọi phần tử trong `ctx.pending_premise_map`** thay vì chỉ `primary_target_id` (verified bởi `test_gcrpq_h3`).
7. **Phát hiện điểm phụ không cần thiết:** `classify_point_necessity` kiểm tra vai trò topo, tham chiếu mục tiêu, tham chiếu cạnh/mặt và quan hệ chứng minh; điểm nội bộ thuần tính toán không được chứng cứ sư phạm hoặc mục tiêu sử dụng (ví dụ `D` trên `CPSEQ_CURVED_CYL_1`, `Z` trên `CRPF_GEN_07`) bị đánh dấu `internal_computational_orphan`, loại khỏi `objects`/`steps` hiển thị cho học sinh và ghi vào `diagnostics["omitted_unnecessary_points"]`.
8. **Ngăn đối tượng xuất hiện trước cơ sở dựng:** `presentation_adapter.py` sắp xếp và ràng buộc `visible_ids` tăng đơn điệu theo thứ tự phụ thuộc topo (`point_provenance`, các đỉnh mặt cắt chỉ giải phóng tại bước cắt, đỉnh trên đường tròn đáy trụ/nón chỉ xuất hiện sau bước dựng khối), đồng thời `validate_student_presentation_output` kiểm chứng cả `point_provenance_and_visibility` lẫn `step_monotonicity_and_continuity`.
9. **Nguồn dữ liệu sinh câu chính, diễn giải và giải thích:** Toàn bộ sinh từ `proof_graph`, `frame` (chỉ số/tỉ số nguyên văn đề), witnesses hữu tỷ (`detect_cone_circumsphere_bisector_witness`, `detect_dihedral_linear_angle_witness`), và `construction_graph` (loại bỏ `_downstream_purpose_clause` / `_attach_purpose_clause` lặp vô nghĩa và chống trùng lặp qua `learner_text`, `pedagogical_subtitle`, `justification_text`).
10. **Tương đương chất lượng bài mẫu:** Trên `33/33` ca hồi quy và `11/14` ca blind đạt chuẩn, văn phong 3 cấp ngắn gọn tương đương `22/22` bài mẫu chính thức, không cụm boilerplate hay nhãn máy nội bộ; tuy nhiên `3/14` ca blind đa mục tiêu còn dư 1 bước `OBSERVATION` cuối.
11. **Loại bỏ nhãn `'Kết luận mục tiêu'`:** **Đã loại sạch có kiểm chứng.** `PEDAGOGICAL_CATEGORY_LABELS.conclusion` đổi thành `"Quan sát mục tiêu"`, các bước động không còn phát `pedagogical_category="conclusion"`, và quét DOM Chromium trên **`69/69` ca (`33` regression + `14` blind + `22` samples)** cho `0` lần xuất hiện `"Kết luận mục tiêu"`.
12. **Xử lý bước dư thừa:** Bước đo lường cuối `MEASURE_GOAL` được gộp thành `readout_ids` gắn lên bước dựng hỗ trợ trước đó (`step_delta_cases`: giảm `10->8` trên `CPSEQ_CURVED_CYL_1` & `CRPF_GEN_07`, `14->13` trên `CPSEQ_CURVED_CONE_1`, `6->5` trên `S2_17` & `P75_01`, `15->14` trên `P75_47`). Giới hạn còn lại: vòng gộp hiện chỉ thu một mục tiêu cuối nên `3` ca blind đa mục tiêu (`04`, `08`, `09`) vẫn còn `kq_goal_2` tách riêng ở bước cuối.
13. **Quản lý mặt phẳng phụ theo vai trò:** `presentation_adapter.py` tính toán chính xác bằng số hữu tỷ cờ `coincides_with_solid_face`, `visual_role` và `visibility_lifecycle`, xóa bỏ `facePlanes` / `isSolidFacePlane` tính gần đúng bằng float và kiểm tra chuỗi `producer ===` trên frontend (`scene3d-auxiliary.ts`, `scene3d-semantic-policy.ts`).
14. **Bài đa mục tiêu & tích lũy hình phụ:** Multi-goal `visibility_lifecycle.goal_group_ids` và `retired_ids` cho phép ẩn mặt phẳng/đoạn phụ trợ khi mục tiêu hoặc hình cầu ngoại tiếp đã ổn định (`P75_47_mg_rtri`, `Blind_04`, `Blind_11`) trong khi giữ nguyên `visible_ids` tăng đơn điệu.
15. **Tua lùi và chuyển phương án:** Headless Chromium đo `comparePngMeanAbsDiff` khi tua lùi từ bước settled về bước trước đạt **`diff_restored = 0.0`** trên cả `P75_47_mg_rtri` (`diff_forward = 0.0269`) và bài mẫu `chop-mat-cau-ngoai-tiep` (`diff_forward = 0.023256`); chuyển phương án `P75_07_skew_sq_pyr` (`Cách 1/3 -> Cách 2/3`) hoạt động sạch sẽ (`0` console errors).
16. **Lỗi cố ý validator phát hiện được (`14/14` trong `test_gcrpq_h4`):** Lệch `length_unit` (`mut01`), chữ `'a'` ma trong văn xuôi (`mut02`), tiêm điểm mồ côi (`mut03`), thiếu `point_provenance` (`mut04`), `visible_ids` không đơn điệu (`mut05`), `'Kết luận mục tiêu'` (`mut06`), ID máy thô (`mut07`), bước không tạo delta hình học (`mut08`), filler mục đích (`mut09`), trùng câu chính–diễn giải (`mut10`), bước đo lường cuối dư (`mut11`), thiếu `coincides_with_solid_face` (`mut12`), lộ đáp số (`mut13`), và witness đường trung trực sai hữu tỷ (`mut14`). Ngoài ra trên tập blind, validator chủ động bắt đúng `REDUNDANT_TRAILING_MEASURE_STEP` ở `BLIND_04`, `08`, `09`.
17. **Lỗi validator vẫn chưa phát hiện được:** (1) Sắc thái ngữ pháp/diễn đạt tiếng Việt ngoài bộ mẫu cấm nhưng vẫn không trùng lặp 3 cấp; (2) Chồng chéo nhãn 2D trong không gian chiếu WebGL (được Playwright kiểm riêng); (3) Các ca từ chối trước biên dịch `Scene3D` (`MISSING_GOAL`, `DEGENERATE_CONSTRUCTION`, bảo vệ bởi Source Gate + M0); (4) Sai lệch trích xuất NLU/Gemini ở thượng nguồn trước bridge.
18. **Vượt qua qualification chưa dùng để tuning:** **Không đạt trọn vẹn (`INDEPENDENT_QUALIFICATION_NOT_PASSED`).** Trên tập 16 ca blind khóa hash trước thực thi: `16/16` đạt tính đúng toán học/L4/fail-closed (`14/14` dương `GOAL_VERIFIED` `20/20` rubric + `2/2` âm `DEGENERATE_CONSTRUCTION`), **`13/16` đạt toàn bộ 11 bất biến runtime validator**, `3/14` ca dương đa mục tiêu (`BLIND_04`, `08`, `09`) rớt check #8 (`REDUNDANT_TRAILING_MEASURE_STEP`) — giữ nguyên trạng không vá hậu kiểm.
19. **Teacher correction có bảo toàn original premises:** **Có.** Backend cho phép sửa tương đương hình học giữ giả thiết (`SM/SA=1/2` -> `METHOD_EQUIVALENT_VALID`, `premise_preserved=true`, `GEOMETRY_VERIFIED`, UI cập nhật live); khi sửa đổi giả thiết (`SM/SA=1/4`), backend gắn `PREMISE_MUTATING_EXPLORATORY`, `premise_preserved=false`, còn frontend `isVerifiedStepEditCommitResponse` (`construction-step-edits.ts:110`) giữ nguyên cảnh gốc hợp lệ kèm thông báo cho giáo viên.
20. **Feedback mutation có bị ngăn khỏi training:** **Có — khóa đa tầng.** `feedback_dataset.py` phân 5 lớp (`EDIT_SEMANTIC_CLASSES`), tự động lưu `user_acceptance_status="EXPLORATORY_PREMISE_MUTATED"` và `dataset_eligibility="INELIGIBLE_PREMISE_MUTATED"`, `approve_step_feedback` ném `ValueError("CANNOT_PROMOTE_PREMISE_MUTATING_EDIT")` nếu `promote_to_training=True`, `export_step_feedback_dataset` lọc ở tầng export, `step_edit_router.py` dùng fallback replay `"INELIGIBLE"`, và live Chromium worker DB summary xác nhận `INELIGIBLE_PREMISE_MUTATED` được ghi chính xác vào SQLite.
21. **VACL hiệu quả cải thiện thực tế:** **`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`.** Không chạy huấn luyện/nâng cấp trọng số mới; `AXO_VACL_MODE="off"`, `STUDENT_TRAINING_ALLOWED=False`, `Rel98` giữ nguyên.
22. **Test frontend lịch sử còn lỗi không?** **Không trong bộ geometry (`101/101` file / `1430/1430` test PASS).** GCRPQ đã dọn dẹp 2 mục kỹ thuật tồn từ `HEAD` CRPF trên nhánh này (`scene3d-view.tsx:6283` `.distanceToSquared(` và `axo-pedagogical-presentation-policy.test.tsx:463` khẳng định chuỗi cũ), giúp toàn bộ 101 file test geometry & `tsc -b && vite build` xanh 100%. (Các file test Vitest ngoài thư mục `src/simulations/domains/geometry/` không chạy lại.)
23. **Tested source có khớp final candidate không?** **Khớp tuyệt đối 100%.** Mọi checksum file trong `receipts/tested_source_identity.json` và `git diff 96f940810841467df06950a2bed25a6c2897d6b6 -- backend/app frontend/src` (`4dfbc6fcf0da787e8e147b657bd1cda6e811220a2e15d450ba69a8155a5af9d1`) được giữ nguyên hoàn toàn sau khi khóa trước Cycle 4 và xác minh lại qua `tools/reproduce_gcrpq.py --verify --json`.
24. **Quản lý dung lượng:** Junction tạm `<WT01>/frontend/node_modules` đã tháo an toàn bằng `cmd /c rmdir` (`<MAIN>/frontend/node_modules` nguyên vẹn), dọn sạch `__pycache__`/`.pytest_cache`, thư mục làm việc `<GCRPQ_WORK>` chỉ chiếm `24.134 MiB` (`75` file), ổ `D:` còn trống **`34.657 GiB >= 10 GiB`** (`receipts/cleanup_receipt.json`).
25. **Blocker còn lại của SS2 trước khi bàn giao tích hợp:** Ngoài 17 ranh giới liên phiên của §20 (chủ yếu thuộc tích hợp `MAIN + SS1 + SS2`, PostgreSQL/Linux, `H-1`, UI polish), riêng trong SS2 còn **1 defect mở phát hiện từ blind set**: mở rộng vòng gộp bước đo lường cuối cho **mọi mục tiêu đa thành phần (`multi-goal`)** để không sót `OBSERVATION` cuối (`BLIND_04`, `08`, `09`) và kiểm định lại trên tập blind mới tinh ở chiến dịch tích hợp tiếp theo.

---

## 4. Final Verdicts (§23)

- `GENERALIZED_ROOT_CAUSE_FIXES_VERIFIED`
- `SOURCE_SEMANTIC_FIDELITY_VERIFIED`
- `CONSTRUCTION_METHOD_FIDELITY_VERIFIED`
- `POINT_PROVENANCE_AND_RELEVANCE_VERIFIED`
- `SEMANTIC_STEP_GENERATION_VERIFIED`
- `SAMPLE_QUALITY_LANGUAGE_VERIFIED`
- `REDUNDANT_STEP_REDUCTION_PARTIAL_MULTI_GOAL_GAP`
- `GOAL_CONCLUSION_LABEL_REMOVED`
- `GENERALIZED_AUXILIARY_VISIBILITY_VERIFIED`
- `MULTI_GOAL_VISUAL_FOCUS_VERIFIED`
- `GENERALIZED_RUNTIME_VALIDATION_VERIFIED`
- `MUTATION_DETECTION_VERIFIED`
- `INDEPENDENT_QUALIFICATION_NOT_PASSED`
- `TEACHER_PREMISE_PRESERVATION_VERIFIED`
- `TRAINING_ELIGIBILITY_SAFETY_VERIFIED`
- `FROZEN_RESEARCH_BASELINE_PRESERVED`
- `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`
- `UI_REDESIGN_DEFERRED_TO_INTEGRATION`
- `OWNER_VISUAL_REVIEW_PENDING`
- `OWNER_INTEGRATION_APPROVAL_PENDING`

**Stop State:** `SESSION2_GENERALIZED_CONSTRUCTION_RELIABILITY_AND_PEDAGOGICAL_QUALIFICATION_REVIEW`
