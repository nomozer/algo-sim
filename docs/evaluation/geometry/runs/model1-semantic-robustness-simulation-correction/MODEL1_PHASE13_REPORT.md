# BÁO CÁO NGHIÊN CỨU & ĐÁNH GIÁ MODEL 1 PHASE 13 — PHỤC HỒI BỀN VỮNG NGỮ NGHĨA & KIẾN TRÚC SIMULATION-FIRST

- **Wave ID:** `AXO_SESSION1_MODEL1_SEMANTIC_ROBUSTNESS_SIMULATION_CORRECTION`
- **Run ID:** `model1-semantic-robustness-simulation-correction`
- **Nhánh phát triển SS1:** `feat/model1-development-optimization` (nền từ commit `c2155192c6bb98845b805498bc5cdf2857c43e2f`)
- **Kho lưu trữ mirror:** `<AXO_STORAGE>/research/SS1/semantic-robustness-simulation-correction-20261207/`
- **Chế độ kiểm chứng:** `0` request AI ngoài (`ALGOSIM_DISABLE_DOTENV=1`, `ALLOW_LIVE_AI=0`, offline 100%)
- **Trạng thái cổng hiện hành:** **`STOP_AT_OWNER_REVIEW`** (`HYBRID_DEFAULT_CUTOVER_COMPLETE = YES`, `LEGACY_EXECUTION_RETIRED = YES`, `LEGACY_FULLY_RETIRED = NO`, `PRODUCTION_DEPLOYMENT_VERIFIED = NO`, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`)

---

## 1. Tóm tắt Điều hành & Hai Quyết định Độc lập (§26)

| Hạng mục quyết định | Kết luận chính thức | Căn cứ định lượng | Ghi chú bảo toàn |
| :--- | :--- | :--- | :--- |
| **Quyết định 1 — Ứng viên Phát triển SS1** | **`ACCEPTED_AS_SS1_DEVELOPMENT_CANDIDATE`** -> **`Arm_H_P11Q5_F3_bounded_fallback_r2_v10`** | `IP3-41` `r2` tĩnh `8/41 -> 28/41` (`+20`); `P12L-SLM-01` ổn định `4/4`; 5 workload `104` SERVED / `114` exp_match (`PERT-ABC 18/18`, `SLM 8/43`, `0 wrong_served`); 54 ca mù `32/42 + 12/12 = 44/54` (`692.25 MiB`); 13 suite legacy `1071/1077` (`99.44%`); Linux 4c/4G `7/7 + 3/3` (`1076.3 MiB`) | Bảo toàn `AxoV10-R + P8-S` (`41/41`) và `AxoV9`; không chạm `active_model.json` |
| **Quyết định 2 — Phát hành Production / Merge `main`** | **`DEFERRED_BLOCKED_ON_INTEGRATED_BLOCKERS`** | Còn mở blocker `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` (student vẫn thấy đáp số qua HTTP/cache), 4 blocker SS2/Bridge/Registry/Adapter4 (`BLK-P12-*`, `BLK-P13-*`, `CONTRACT_C1`), và `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` | Tuyệt đối không merge `main`, không đổi cấu hình mặc định production |

---

## 2. Đánh giá Cổng Thoát (§22 Exit Criteria A–D) & Sổ Đăng ký Blocker (§23)

- **Exit Criterion A (Năng lực SS1 & Tổng quát hóa Neuro-Symbolic):** **`PASS`** — GBNF động `build_grammar_for_source`, ép `eff_cache_prompt=False` cho `r2`, tách độc lập `equal_length` lập phương và chuẩn hóa `VN20` nâng `IP3-41 r2` từ `8/41 -> 28/41`, `PERT-ABC` lên `15/18 SERVED / 18/18 exp_match`, trình duyệt thật Live-24 lên `13/20 SERVED + 4/4 REFUSED` (`0 wrong_served`).
- **Exit Criterion B (Simulation-First & Tương thích SS2):** **`PASS_WITH_DOCUMENTED_SS2_HANDOFFS`** — `13/13` ca `SERVED` mới giữ `100%` đồng thuận đáp số, `scene3d`, `DC equivalent` và `continuity` trên `fc9a4bf662`, `9a7c73c5e` và `96f940810`.
- **Exit Criterion C (Không suy thoái 13 suite legacy & Linux 4c/4G):** **`PASS`** — `1071/1077` (`99.44%`, duy nhất `FH_62`), `AxoV10-R` `41/41`, Docker Linux `1076.3 MiB / 4096 MiB` (`oom=0`, `leaked=False`).
- **Exit Criterion D (Sẵn sàng Production & `H-1`):** **`OPEN_BLOCKED`** — Chờ tích hợp projection học sinh và giải quyết 4 blocker SS2/Kernel/Adapter4.

---

## 3. So sánh Paired & Tách riêng `Overall` vs `SLM-invoked`

| Cấu hình / Chiến lược | Tổng SERVED (5 WL / 149) | Exp. Match (5 WL) | `PERT-ABC` (Overall / SLM) | `Phase12_Live_24` (Overall / SLM) | `SLM-invoked` gộp (5 WL) | Wrong Served | Peak SLM RSS (Live) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `F4_AxoV10R_P8S_paired` (nền cũ) | `100` | `110` | `12/18` (`2/5`) | `12/24` (`0/6`) | `4/43` | `0` | `847.29 MiB` (54 ca) |
| `F1_dynamic_r2_raw_esc` | `101` | `111` | `14/18` (`4/5`) | `13/24` (`1/6`) | `5/43` | `0` | - |
| `F1_dynamic_r2_norm_true` | `97` | `107` | `11/18` (`1/5`) | `12/24` (`0/6`) | `1/43` | `0` | - |
| `F2_capability_dual_v10_r2` | `103` | `113` | `14/18` (`4/5`) | `13/24` (`1/6`) | `7/43` | `0` | - |
| **`F3_bounded_fallback_r2_v10` (`Arm H`)** | **`104`** | **`114`** | **`15/18` (`5/5`, `18/18` exp)** | **`13/24` (`1/6`)** | **`8/43`** | **`0`** | **`692.25 MiB` (54 ca)** |

### Nghiệm thu Độc lập 54 ca Mù (`LIVE_INDEPENDENT_ACCEPTANCE_E2E.json`, `0-overlap`, `HUMAN_REVIEW_PENDING`)
- **`Arm H` (`P11 Q5 + F3`):** `all_http_200=true`, **`32/42 SERVED` + `12/12 REFUSED` = `44/54`**, `wrong_served = 0`, WebGL & điều khiển bước dựng **`32/32 = 100%`**, SLM-invoked `2/18`, `e2e_p50 = 1715.5 ms`, `e2e_p95 = 6471.7 ms`, `llama RSS = 692.25 MiB`.
- **`Arm D` (`AxoV10-R + P8-S`):** `all_http_200=true`, **`32/42 SERVED` + `12/12 REFUSED` = `44/54`**, `wrong_served = 0`, WebGL & bước dựng **`32/32 = 100%`**, SLM-invoked `2/18`, `e2e_p50 = 1680.98 ms`, `e2e_p95 = 3614.23 ms`, `llama RSS = 847.29 MiB`.

---

## 4. Giải đáp Đầy đủ 50 Câu hỏi (§25 `Q01`–`Q50`)

- **Q01 — Mục tiêu cốt lõi của Phase 13 là gì?** Phá vỡ vòng lặp `Training -> Benchmark PASS -> Live FAIL` bằng phân tách kiến trúc neuro-symbolic, sửa nguyên nhân gốc biểu diễn `r2`/lowering/normalizer/routing, và xác nhận chất lượng simulation-first hướng dựng hình 3D.
- **Q02 — Vấn đề nền tảng của `r2` từ Phase 12 là gì?** Static `r2` GBNF + unconstrained solid harvesting khiến P11 Q5 tự đạt chỉ 8/41 trên `IP3-41` (`33` lỗi gồm 23 ảo giác mặt cầu/trụ trên đa diện, 5 lỗi opcode/token/section-ID, 3 lỗi mất cạnh lập phương, 2 lỗi vòng lặp `ws`), kéo tụt cả hệ so với `V10` (`41/41`).
- **Q03 — Vì sao `P12L-SLM-01` dao động ấm/lạnh trong Phase 12?** Bước 2 D4 chứng minh `warm_raw_cache_prompt` dao động `['REFUSED', 'SERVED']` do tái sử dụng KV cache (`cache_prompt=True`), trong khi ép `cache_prompt=False` cho `r2` giúp 4/4 điều kiện đạt `100% verdict_stable=True`.
- **Q04 — Chứng minh toán học nào đóng ca `P12L-CON-04`?** Tính tích vô hướng trực tiếp trên tọa độ chính xác cho thấy `SD.PQ = 8a^2 != 0`, nên mặt phẳng đi qua `S, D` vuông góc `PQ` vô nghiệm; `PLANE_NOT_UNIQUE` là từ chối bắt buộc đúng toán học.
- **Q05 — Những thay đổi code sản phẩm nào đã thực hiện ở Cycle 1?** `local_clause_refs_wire.py` (`build_grammar_for_source`, tách `equal_length` khỏi điều kiện thiếu `regular_polygon` của lập phương, khóa `s1`/`sec1`, chặn `right_prism` trên lăng trụ xiên, `quad-ref`), `slm_verified_normalizer.py` (`VN20_*` kèm guard cực tính Layer-1), `compositional_clause_analysis.py` (`META_NO_CALC_RE`), `local_slm_extractor.py` (dynamic `r2` + `eff_cache_prompt=False`), `adaptive_input_router.py` (`F2`/`F3`), `local_slm_runtime.py` (`SUPPORTED_LOCAL_SLM_WIRE_FORMATS`).
- **Q06 — Những vùng mã nào bị cấm chạm và đã giữ nguyên?** `C:\tmp\axo-slm\active_model.json`, `cache_identity.lock.json`, toàn bộ `backend/app/simulation/**`, `adapter4_route.py`, `main.py` student projection, worktree SS2, và toàn bộ gold lịch sử đều không bị sửa.
- **Q07 — Kết quả cắt lớp `IP3-41` trước và sau dynamic `r2` GBNF là bao nhiêu?** Tăng từ `8/41` (static `r2`) lên `28/41 SERVED` (`wire=36/41, sg=28/41`, tăng `+20` ca = `+250%`) mà không huấn luyện lại trọng số.
- **Q08 — Vì sao không bật `use_verified_normalizer=True` cho mọi ca SLM `r2`?** Trên `P12L-SLM-01`, chuẩn hóa rút gọn `OM=3a/2` làm P11 Q5 `r2` bỏ sót cạnh (`SOURCE_PREMISE_UNREAD`), nên giữ raw escalation mặc định cho `r2` giúp `F1_raw` thắng `F1_norm` (`101/111` vs `97/107`).
- **Q09 — Chiến lược `F1` vs `F2` vs `F3` vs `F4` đối chứng trên 5 workload (149 ca) ra sao?** `F3_bounded_fallback_r2_v10` dẫn đầu: `104` SERVED / `114` exp_match (`SLM 8/43`, `0 wrong_served`), vượt `F2` (`103/113`), `F1_raw` (`101/111`), `F4_AxoV10R_P8S` (`100/110`, `SLM 4/43`), `F1_norm` (`97/107`).
- **Q10 — Kết quả `PERT-ABC` (18 ca bất biến + phản chứng) của `Arm H` (`F3`) thế nào?** Đạt `15/18 SERVED`, `3/3` từ chối an toàn, **`18/18 = 100%` expected_match**, **`5/5 = 100%` trên tập con SLM-invoked**, `0 wrong_served`.
- **Q11 — Tại sao lỗi `VN20_EXISTENTIAL_OPENER` ban đầu bị Layer-1 từ chối và đã sửa thế nào?** Regex ban đầu dùng lookahead nên `excerpt` bị cắt mất danh từ khối (`'Giả sử ta có khối '`), kích hoạt `_CONDITIONAL_MARKER_RE`. Đưa danh từ khối vào nhóm capture (`hình|khối` + `chóp|...`) giúp `Giả sử ta có khối chóp...` pass Layer-1 trong khi câu điều kiện thật vẫn bị chặn.
- **Q12 — Non-equivalence guard `SM = MA` được kiểm chứng như thế nào?** Cả test đơn vị `test_model1_semantic_unit_and_metamorphic.py`, `P13D-PRIM-02`, `P13A-NEG-04/05`, và `L4-NEG-02_sm_eq_ma` (Linux) đều từ chối fail-closed, không tự bịa trung điểm khi thiếu điều kiện thẳng hàng/trên đoạn.
- **Q13 — Meta-clause vô hại (`Không cần cho độ dài cạnh`) hoạt động ra sao?** `VN20_META_NO_NUMERIC_LENGTH` và `CCA META_NO_CALC_RE` bỏ câu meta mà vẫn bảo toàn câu hỏi góc (`P12L-CON-03` & `L4-META-01` -> `SERVED cos²=1/3`). Tuy nhiên ca mù `P13A-NONUM-02` (`cung cấp kích thước`) cho thấy đồng nghĩa chưa có trong regex vẫn fail-closed an toàn.
- **Q14 — Kết quả E2E trình duyệt Playwright thật Cycle 1 trên `Phase12_Live_24`?** `13/20 SERVED` + `4/4` từ chối (`17/24`), `0 wrong_served`, `13/13` WebGL & điều khiển bước dựng hoạt động, `e2e_p50 = 1715.79 ms`, `e2e_p95 = 6199.39 ms`, `0` lỗi page/network.
- **Q15 — Phân tích gốc 7 ca còn chưa `SERVED` trong `Phase12_Live_24`?** 5/7 ca không thuộc trọng số SS1 (`P12L-CON-04` bất khả thi; `P12L-REC-02` Adapter4; `P12L-SLM-07` Bridge unnamed curved; `P12L-SLM-10` Registry oblique prism; `P12L-SLM-06` câu hỏi yes/no đầu đề). Chỉ `P12L-SLM-05` và `P12L-CON-01` thuộc raw SLM section/constrained.
- **Q16 — Quyết định Step 4 về SFT là gì và tại sao?** `training_triggered = false` (`SKIP_SFT_NEURO_SYMBOLIC_CYCLE1_SUFFICIENT`) vì Cycle 1 đã đạt 100% PERT-ABC, 2x SLM trên 149 ca, 0 wrong_served, và 5/7 ca Live-24 là biên ngoài SS1; fine-tune thêm chỉ để đuổi 2 ca dễ gây quá khớp.
- **Q17 — Kiểm định J4 Simulation Feasibility Without Numerics (13 ca) đạt kết quả gì?** `4/13 SERVED` (gồm `3/10` ca không số/tỉ lệ đồng dạng: cube angle, cube dist, regular tetrahedron; + `2/2` ca thiếu/mâu thuẫn từ chối `0` bịa dữ kiện). Các ca hình tổng quát chưa định tỉ lệ (`WSC-G3`) dừng trung thực ở biên Kernel `MISSING_DIMENSION`/`QUESTION_CONTEXT_UNSUPPORTED`.
- **Q18 — Phân tách `J1` 7 lớp và `eval_v2_simulation_first` xử lý `P12L-NEG-01` & `WSC-G4-01` thế nào?** Giữ nguyên gold `eval_v1` (`REFUSED MISSING_DIMENSION`, không sửa lịch sử) và gán nhãn `eval_v2`: `J1_C5_INSUFFICIENT_METRIC_OPERAND` (không bịa chiều cao `SA`, khác với chế độ minh họa gia đình khối tùy chọn).
- **Q19 — Kết quả replay bất biến SS2 trên 3 snapshot git?** Tất cả `75/75` P11 pos, `25/25` P11 neg, và **`13/13` Phase 13 Cycle 1 Live SERVED** đều đạt 100% `answers_agree`, `dc_equivalent`, `same_scene_objects` và `scene_continuity` trên cả `fc9a4bf662`, `9a7c73c5e` và bản ghi chú riêng `96f940810`.
- **Q20 — Phát hiện blocker mới nào trong `registry.py` (SS2)?** `BLK-P13-REGISTRY-OBLIQUE-PRISM-MATCH`: SS1 sinh đúng `prism(right=False)` cho lăng trụ xiên `P12L-SLM-10`, nhưng `_rang_buoc_cuc_bo_khop` của SS2 chưa hỗ trợ nhánh `oblique_prism` (`QUESTION_LOCAL_GIVEN_UNVERIFIED` trên cả 3 snapshot SS2).
- **Q21 — Trạng thái các blocker SS2/Integrated khác ra sao?** `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` (OPEN), `BLK-P12-SS2-MIDPOINT-MISSING-GOAL` (OPEN, `8/8 MISSING_GOAL`), `BLK-P12-ADAPTER4-PRIME-SECTION-LABEL` (OPEN), `CONTRACT_C1_UNNAMED_CURVED_SOLIDS` (OPEN).
- **Q22 — Kết quả kiểm toán lộ đáp số HTTP (`STUDENT_ANSWER_DISCLOSURE_AUDIT.json`)?** Xác nhận sống bằng `TestClient`: vai trò `student` vẫn nhận HTTP `200` chứa `route_d.answers`, `answer_exact`, đối tượng `kq_*`, `FINAL_RESULT`, đọc được `/api/diagnostics/*` và cache dùng chung với `teacher` (`miss` -> `hit`). Release blocker vẫn **OPEN**.
- **Q23 — Khung đánh giá vĩnh viễn 4 tầng gồm những tầng nào?** T1 Unit & Metamorphic (`pytest` 10 suite), T2 Paired Diagnostic (5 workload), T3 Long Legacy & Linux 4c/4G, T4 Single-Shot Independent Blind Acceptance (54 ca 0-overlap).
- **Q24 — Sổ phơi nhiễm `EXPOSURE_REGISTRY.json` chống rò rỉ dữ liệu ra sao?** Gắn hash mọi tập đã dùng từ Phase 1–13 (`29` nguồn/tập đã phơi nhiễm) để loại khỏi tập nghiệm thu mù và tách riêng `H-1` (`NOT_MEASURED`).
- **Q25 — Độ tươi (0-overlap) của tập 54 ca độc lập được chứng minh thế nào?** `exact_normalized_overlaps = 0` và `max_5gram_jaccard = 0.6357 < 0.65` trước toàn bộ kho prompt lịch sử (`phase13-independent-acceptance.lock.json`, trạng thái `HUMAN_REVIEW_PENDING`).
- **Q26 — Vì sao lượt chạy 54 ca ban đầu bị `daily_quota_exceeded` và khắc phục thế nào?** Tài khoản `student` giới hạn `15` lượt SERVED/ngày (`accounts/router.py:583`). Harness Playwright được cập nhật để mở `browser.newContext()` + đăng ký phiên student mới mỗi 14 ca, tuân thủ nguyên tắc không sửa `main.py`.
- **Q27 — Kết quả đối đầu trực tiếp `Arm H` vs `Arm D` trên 54 ca mù trong Chromium thật?** `Arm H`: `32/42 SERVED + 12/12 safe REFUSED = 44/54` (`0 wrong_served`, `32/32 WebGL/steps`, `692.25 MiB`). `Arm D`: `32/42 SERVED + 12/12 safe REFUSED = 44/54` (`0 wrong_served`, `847.29 MiB`). Cả hai SLM-invoked đều `2/18`, đạt mọi tiêu chí `phase13-acceptance-criteria.lock.json`.
- **Q28 — Những điểm yếu thực tế nào lộ ra trên tập mù 54 ca?** `P13A-NONUM-02` (`cung cấp kích thước cạnh`), `P13A-SLM-05` (`...giúp thầy nhé` làm `_SAU_HOP_LE` từ chối), và `P13A-CRV-03/04` (hình nón đơn đứng tự do chưa có tiền đề cầu/trục đầy đủ ở bridge) — tất cả giữ nguyên trung thực không hậu chỉnh.
- **Q29 — Kết quả 13 suite legacy (1077 ca) và bảo toàn `AxoV10-R`?** `Arm H` đạt **`1071/1077` (`99.44%`)** trên 13 suite (`D-144 144/144`, `LFCA-80 104/104`, `Model1-Gen-Invariance-64 64/64`, `Phase3-88 88/88`, `Phase4-60 60/60`), `wrong=1` duy nhất là `FH_62` (lỗi gold Phase 4); **`AxoV10-R` trên `IP3-41` giữ nguyên `41/41`**.
- **Q30 — Kết quả chạy `Docker Linux 4 vCPU / 4 GiB / --network none`?** `LINUX_4C4G_OK checks=4 pos=7/7 neg=3/3 wrong=0 peak_mib=1076.3 oom=0 leaked=False` (`25.97s`), chứng minh hoạt động tốt trên phần cứng giới hạn offline hoàn toàn.
- **Q31 — So sánh hiệu năng & bộ nhớ (RAM / RSS, p50 / p95)?** Windows E2E 54 ca: `Arm H` dùng `692.25 MiB` llama-server (`e2e_p50=1715.5 ms`, `e2e_p95=6471.7 ms`) nhẹ hơn `Arm D` `847.29 MiB`; Linux 4c/4G peak cgroup `1076.3 MiB / 4096 MiB` (`26.3%` giới hạn).
- **Q32 — Kiểm chứng bất biến biến hình (metamorphic) gồm những trục nào?** Đổi tên đỉnh (`PERT-A1`, `B1`, `C1`), đảo trật tự mệnh đề (`A2`, `B2`), paraphrase ngữ nghĩa (`A3`, `B3`), đổi kích thước (`A4`, `B4`, `C2`), phản chứng thiếu/mâu thuẫn (`A6`, `B6`, `C3`), tất cả `18/18` khớp kỳ vọng trên `Arm H`.
- **Q33 — Tách riêng thống kê `overall` và `SLM-invoked` có ngăn che lấp yếu điểm SLM không?** Có: khi tách riêng, `LocalParser` gánh ~70% (`IP3-41 41/41`), còn trên tập `slm_invoked` thực tế: `Arm H` giải được `8/43` (5 workload) và `5/5` (`PERT-ABC`), vẫn cần nâng tiếp trên `Prospective-75` (`2/28`) và `Independent 54` (`2/18`).
- **Q34 — Việc dọn dẹp và bảo toàn kho lưu trữ (`STORAGE_LIFECYCLE_AUDIT.json`) đạt gì?** Đã dọn sạch scratch tạm (`<SCRATCH_TMP>`), thu hồi `38.57 MiB` ở Step 1, kiểm tra lại `9/9` SHA-256 comparator đều nguyên vẹn, `C:`/`D:` đủ dung lượng và mirror sạch sang `<AXO_STORAGE>`.
- **Q35 — Các bộ test tự động đã chạy và kết quả cuối?** 10 suite `pytest` Model 1 (`166 passed, 1 skipped` trong lần chạy đầy đủ; chạy xác minh lại sau chỉnh sửa cuối trước commit), kèm `audit_docs_information_architecture.py`, `freeze_evaluation_candidate.py --verify-historical`, và `check_publication_safety.py`.
- **Q36 — Vì sao 4 test trong `test_model1_phase3/4_optimization.py` đỏ khi không có spec `v10`/`v10r` trên đĩa?** Vì 4 test Phase 3/4 cũ yêu cầu file `model_spec.json` experimental tại thư mục `models/qwen3-0.6b-axo-v10*` vốn không còn nằm ở cấu trúc đĩa mới (ngoài 10 suite kiểm chuẩn hiện hành).
- **Q37 — Bảo vệ `active_model.json` và tiến trình ngoài vùng (`3000`/`8000`) được kiểm tra thế nào?** `active_model.json` giữ nguyên SHA-256 `acbec944512b...`; tiến trình cổng `8000` (PID `2548`) và `3000` vẫn sống nguyên; `0` tiến trình `llama-server.exe` rò rỉ sau mọi bước.
- **Q38 — `Subject Identity Hardening` bảo đảm điều gì?** `runtime_identity.py`, `hybrid_offline.py` và `local_slm_extractor.py` phơi bày đủ git SHA, tree hash, `model_key`, `model_sha256`, `wire_format`, `recovery_mode` và phân tách cache key giữa `v9_dict`, `compact_tuple_v10`, `compact_clause_refs_v2` và `bounded_fallback_r2_v10`.
- **Q39 — Quyết định 1 (Chấp nhận ứng viên SS1) là gì?** `ACCEPTED_AS_SS1_DEVELOPMENT_CANDIDATE` cho **`Arm_H_P11Q5_F3_bounded_fallback_r2_v10`**, thay thế baseline `r2` tĩnh trước đây trong phạm vi SS1.
- **Q40 — Quyết định 2 (Phát hành `main` / production) là gì?** `DEFERRED_BLOCKED_ON_INTEGRATED_BLOCKERS` — chưa merge `main`, chưa đổi `active_model.json`, chưa promote production.
- **Q41 — Hạn chế trung thực về kiểm định độc lập `H-1`?** `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (tập `H-1` được bảo vệ chưa từng bị chạm tới trong Phase 13).
- **Q42 — Hạn chế trung thực về kiểm toán `console_errors` trên Chromium?** Ghi nhận `page_errors=0`, `network_errors=0`, nhưng một số ca `REFUSED` hoặc WebGL ghi log `console.error` phía client (`console_errors: 14` ở Cycle 1 Live-24); chi tiết được giữ nguyên trong `console_errors_detail`.
- **Q43 — Rò rỉ ngữ nghĩa/oracle (`case_id`, `gold`, `expected_status`) có tồn tại trong code định tuyến không?** Không: `F2 select_capability_aware_wire_format` và `F3 _BOUNDED_WIRE_FALLBACK_CODES` chỉ dựa trên từ khóa hình học bề mặt và mã lỗi Source Gate / Schema xác định.
- **Q44 — Khả năng dựng hình không cần đáp số số học (`P12L-CON-02/03`, `WSC-G2/G3`) đang đứng ở đâu?** Hoạt động hoàn chỉnh với khối đa diện/hình lập phương có tỉ lệ xác định (`P12L-CON-02/03`, `P13A-NONUM-01/03`, `L4-SIM-01`); khối tổng quát chưa định kích thước (`WSC-G3`) từ chối trung thực chờ hỗ trợ illustrative mode từ Kernel/SS2.
- **Q45 — Tại sao không có sai số toán học (`arithmetic bug`) nào trong Exact Kernel trên tập dương?** Toàn bộ đáp án số dương qua `Fraction`/`Radical` chính xác đều khớp oracle (`IP3-41`, `Phase3-88`, `Phase4-60`, `D-144`), chỉ ca nhãn sai lịch sử `FH_62` cần annotation fix.
- **Q46 — Chi phí AI ngoài (Gemini / OpenAI) đã tiêu thụ trong Phase 13?** `0` request ngoài (`ALGOSIM_DISABLE_DOTENV=1`, `ALLOW_LIVE_AI=0`, `GEMINI_API_KEY=''`).
- **Q47 — Trạng thái đồng bộ dữ liệu & cây thư mục giữa worktree SS1 và SS2?** Worktree SS2 (`feat/geometry-model2-development`) hoàn toàn sạch không chỉnh sửa; replay chạy qua `git archive` bất biến.
- **Q48 — Nếu muốn mở khóa Phase 14 / Promotion lên `main`, SS2 và Integrated cần làm gì trước tiên?** 1) Tích hợp `student-construction-bundle/1` + cache theo vai trò vào `main.py`; 2) Sửa `_rang_buoc_cuc_bo_khop` (oblique prism), `bridge.py` (`highlight_geometry`), `adapter4` (prime section labels) và `CONTRACT_C1` (curved).
- **Q49 — Nếu muốn tăng tiếp tỷ lệ phục vụ trên tập SLM `r2` mà không làm hỏng `V10`, bước kế tiếp của SS1 là gì?** Bổ sung synonym meta an toàn (`cung cấp kích thước`), xử lý hậu tố lịch sự (`giúp thầy nhé`) trong `_SAU_HOP_LE` và mở rộng grammar cho góc nhị diện / mặt cắt không-tự-suy-diễn trên `r2` kèm huấn luyện dữ liệu đối chứng có chọn lọc.
- **Q50 — Điểm dừng bắt buộc của Phase 13 là gì?** Commit nội bộ sạch trên `feat/model1-development-optimization` với kiểm tra allowlist và **DỪNG TẠI `OWNER_REVIEW`** (không tự merge `main`, không push).

---

## 5. Ma trận Kiểm chứng Bắt buộc 12 Cột (108 Ca: `Live-24` + `PERT-ABC` + `Primitives-12` + `Independent-54`)

| case_id | nguồn | dạng đề | cấu trúc ngữ nghĩa | route | wire/grammar | trạng thái mong muốn | trạng thái thực tế | nguyên nhân sai/từ chối nếu có | SS2/DC status | có vượt ngưỡng SLM-invoked riêng? | phán quyết |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| P12L-PAR-01 | Phase12_Live_24 | parser_only | Live_THPT | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | ATTACHED (EQUIVALENT) | Parser/Gate | PASS |
| P12L-PAR-02 | Phase12_Live_24 | parser_only | Live_THPT | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | ATTACHED (EQUIVALENT) | Parser/Gate | PASS |
| P12L-PAR-03 | Phase12_Live_24 | parser_only | Live_THPT | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | ATTACHED (EQUIVALENT) | Parser/Gate | PASS |
| P12L-PAR-04 | Phase12_Live_24 | parser_only | Live_THPT | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | ATTACHED (EQUIVALENT) | Parser/Gate | PASS |
| P12L-SLM-01 | Phase12_Live_24 | slm_escalated | Live_THPT | LOCAL_SLM_FALLBACK | compact_tuple_v10 | SERVED | SERVED | - | ATTACHED (EQUIVALENT) | SLM:PASS | PASS |
| P12L-SLM-02 | Phase12_Live_24 | slm_escalated | Live_THPT | LOCAL_DETERMINISTIC_HYBRID | LOCAL_PARSER_AFTER_V3_NORMALIZER | SERVED | SERVED | - | ATTACHED (EQUIVALENT) | Parser/Gate | PASS |
| P12L-SLM-03 | Phase12_Live_24 | slm_escalated | Live_THPT | LOCAL_DETERMINISTIC_HYBRID | LOCAL_PARSER_AFTER_V3_NORMALIZER | SERVED | SERVED | - | ATTACHED (EQUIVALENT) | Parser/Gate | PASS |
| P12L-SLM-04 | Phase12_Live_24 | slm_escalated | Live_THPT | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | ATTACHED (EQUIVALENT) | Parser/Gate | PASS |
| P12L-SLM-05 | Phase12_Live_24 | slm_escalated | Live_THPT | LOCAL_SLM_FALLBACK | compact_clause_refs_v2 | SERVED | REFUSED | BRIDGE_UNSUPPORTED_MEASUREMENT | - | SLM:MISS | BLOCKED_OR_RESIDUAL |
| P12L-SLM-06 | Phase12_Live_24 | slm_escalated | Live_THPT | LOCAL_SLM_FALLBACK | compact_clause_refs_v2 | SERVED | REFUSED | AMBIGUOUS_REFERENCE | - | SLM:MISS | BLOCKED_OR_RESIDUAL |
| P12L-SLM-07 | Phase12_Live_24 | slm_escalated | Live_THPT | FAIL_CLOSED_LIVE_AI_DISABLED | FAIL_CLOSED_NO_FALLBACK | SERVED | REFUSED | BRIDGE_UNSUPPORTED_CURVED | - | Parser/Gate | BLOCKED_OR_RESIDUAL |
| P12L-SLM-08 | Phase12_Live_24 | slm_escalated | Live_THPT | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | ATTACHED (EQUIVALENT) | Parser/Gate | PASS |
| P12L-SLM-09 | Phase12_Live_24 | slm_escalated | Live_THPT | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | ATTACHED (EQUIVALENT) | Parser/Gate | PASS |
| P12L-SLM-10 | Phase12_Live_24 | slm_escalated | Live_THPT | LOCAL_SLM_FALLBACK | compact_tuple_v10 | SERVED | REFUSED | QUESTION_LOCAL_GIVEN_UNVERIFIED | - | SLM:MISS | BLOCKED_OR_RESIDUAL |
| P12L-REC-01 | Phase12_Live_24 | normalizer_recovery | Live_THPT | LOCAL_DETERMINISTIC_HYBRID | LOCAL_PARSER_AFTER_V3_NORMALIZER | SERVED | SERVED | - | ATTACHED (EQUIVALENT) | Parser/Gate | PASS |
| P12L-REC-02 | Phase12_Live_24 | normalizer_recovery | Live_THPT | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | REFUSED | PREVIEW_RESULT_INVALID | - | Parser/Gate | BLOCKED_OR_RESIDUAL |
| P12L-CON-01 | Phase12_Live_24 | construction_only_no_numeric | Live_THPT | LOCAL_SLM_FALLBACK | compact_clause_refs_v2 | SERVED | REFUSED | SOURCE_OBJECT_MISMATCH | - | SLM:MISS | BLOCKED_OR_RESIDUAL |
| P12L-CON-02 | Phase12_Live_24 | construction_only_no_numeric | Live_THPT | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | ATTACHED (EQUIVALENT) | Parser/Gate | PASS |
| P12L-CON-03 | Phase12_Live_24 | construction_only_no_numeric | Live_THPT | LOCAL_DETERMINISTIC_HYBRID | LOCAL_PARSER_AFTER_V3_NORMALIZER | SERVED | SERVED | - | ATTACHED (EQUIVALENT) | Parser/Gate | PASS |
| P12L-CON-04 | Phase12_Live_24 | construction_only_no_numeric | Live_THPT | LOCAL_SLM_FALLBACK | compact_clause_refs_v2 | SERVED | REFUSED | PLANE_NOT_UNIQUE | - | SLM:MISS | IMPOSSIBLE_CLOSED |
| P12L-NEG-01_missing_height | Phase12_Live_24 | hard_negative | Live_THPT | LOCAL_AMBIGUOUS_CLARIFICATION | LOCAL_DETERMINISTIC_PARSER | REFUSED | REFUSED | MISSING_DIMENSION | - | Parser/Gate | PASS |
| P12L-NEG-02_contradictory_right_tri | Phase12_Live_24 | hard_negative | Live_THPT | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | REFUSED | REFUSED | INCONSISTENT_FACTS | - | Parser/Gate | PASS |
| P12L-NEG-03_ambiguous_midpoint | Phase12_Live_24 | hard_negative | Live_THPT | LOCAL_AMBIGUOUS_CLARIFICATION | LOCAL_DETERMINISTIC_PARSER | REFUSED | REFUSED | AMBIGUOUS_FACT | - | Parser/Gate | PASS |
| P12L-NEG-04_out_of_scope_frustum | Phase12_Live_24 | hard_negative | Live_THPT | FAIL_CLOSED_LIVE_AI_DISABLED | FAIL_CLOSED_NO_FALLBACK | REFUSED | REFUSED | BRIDGE_UNSUPPORTED_CURVED | - | Parser/Gate | PASS |
| PERT-A0_seed | PERT-ABC | PERT-A0 | PERT-ABC | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| PERT-A1_vertex_rename | PERT-ABC | PERT-A1 | PERT-ABC | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| PERT-A2_clause_reorder | PERT-ABC | PERT-A2 | PERT-ABC | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| PERT-A3_paraphrase | PERT-ABC | PERT-A3 | PERT-ABC | LOCAL_DETERMINISTIC_HYBRID | LOCAL_PARSER_AFTER_V3_NORMALIZER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| PERT-A4_dimension_change | PERT-ABC | PERT-A4 | PERT-ABC | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| PERT-A5_equiv_goal | PERT-ABC | PERT-A5 | PERT-ABC | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| PERT-A6_cf_missing_height | PERT-ABC | PERT-A6 | PERT-ABC | LOCAL_AMBIGUOUS_CLARIFICATION | LOCAL_DETERMINISTIC_PARSER | REFUSED | REFUSED | MISSING_DIMENSION | N/A_OFFLINE | Parser/Gate | PASS |
| PERT-B0_seed | PERT-ABC | PERT-B0 | PERT-ABC | LOCAL_SLM_FALLBACK | LOCAL_SLM_GROUNDED | SERVED | SERVED | - | N/A_OFFLINE | SLM:PASS | PASS |
| PERT-B1_vertex_rename | PERT-ABC | PERT-B1 | PERT-ABC | LOCAL_SLM_FALLBACK | LOCAL_SLM_GROUNDED | SERVED | SERVED | - | N/A_OFFLINE | SLM:PASS | PASS |
| PERT-B2_clause_reorder | PERT-ABC | PERT-B2 | PERT-ABC | LOCAL_SLM_FALLBACK | LOCAL_SLM_GROUNDED | SERVED | SERVED | - | N/A_OFFLINE | SLM:PASS | PASS |
| PERT-B3_paraphrase | PERT-ABC | PERT-B3 | PERT-ABC | LOCAL_DETERMINISTIC_HYBRID | LOCAL_PARSER_AFTER_V3_NORMALIZER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| PERT-B4_dimension_change | PERT-ABC | PERT-B4 | PERT-ABC | LOCAL_SLM_FALLBACK | compact_tuple_v10->compact_clause_refs_v2 | SERVED | SERVED | - | N/A_OFFLINE | SLM:PASS | PASS |
| PERT-B5_equiv_goal | PERT-ABC | PERT-B5 | PERT-ABC | LOCAL_SLM_FALLBACK | LOCAL_SLM_GROUNDED | SERVED | SERVED | - | N/A_OFFLINE | SLM:PASS | PASS |
| PERT-B6_cf_bare_midpoint | PERT-ABC | PERT-B6 | PERT-ABC | LOCAL_AMBIGUOUS_CLARIFICATION | LOCAL_PARSER_AFTER_V3_NORMALIZER | REFUSED | REFUSED | AMBIGUOUS_FACT | N/A_OFFLINE | Parser/Gate | PASS |
| PERT-C0_seed | PERT-ABC | PERT-C0 | PERT-ABC | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| PERT-C1_vertex_rename | PERT-ABC | PERT-C1 | PERT-ABC | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| PERT-C2_dimension_change | PERT-ABC | PERT-C2 | PERT-ABC | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| PERT-C3_cf_contradiction | PERT-ABC | PERT-C3 | PERT-ABC | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | REFUSED | REFUSED | INCONSISTENT_FACTS | N/A_OFFLINE | Parser/Gate | PASS |
| P13D-PRIM-01_midpoint_between_equidistant | Primitives_Compositional_12 | P13D-PRIM-01 | Primitives_Compositional_12 | LOCAL_DETERMINISTIC_HYBRID | LOCAL_PARSER_AFTER_V3_NORMALIZER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| P13D-PRIM-02_nonequiv_equidistant_guard | Primitives_Compositional_12 | P13D-PRIM-02 | Primitives_Compositional_12 | LOCAL_SLM_FALLBACK | LOCAL_SLM_GROUNDED | REFUSED | REFUSED | SOURCE_OBJECT_MISMATCH | N/A_OFFLINE | SLM:PASS | PASS |
| P13D-PRIM-03_single_projection | Primitives_Compositional_12 | P13D-PRIM-03 | Primitives_Compositional_12 | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| P13D-PRIM-04_parallel_prism_height_proj | Primitives_Compositional_12 | P13D-PRIM-04 | Primitives_Compositional_12 | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| P13D-PRIM-05_ratio_point_divides | Primitives_Compositional_12 | P13D-PRIM-05 | Primitives_Compositional_12 | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| P13D-COMP-01_nested_mid_proj_dist | Primitives_Compositional_12 | P13D-COMP-01 | Primitives_Compositional_12 | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| P13D-COMP-02_unseen_entity_multi_goal | Primitives_Compositional_12 | P13D-COMP-02 | Primitives_Compositional_12 | LOCAL_SLM_FALLBACK | LOCAL_SLM_GROUNDED | SERVED | REFUSED | UNGROUNDED_VALUE | N/A_OFFLINE | SLM:MISS | RESIDUAL |
| P13D-COMP-03_no_numeric_cube_angle | Primitives_Compositional_12 | P13D-COMP-03 | Primitives_Compositional_12 | LOCAL_DETERMINISTIC_HYBRID | LOCAL_PARSER_AFTER_V3_NORMALIZER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| P13D-COMP-04_no_numeric_prism_section | Primitives_Compositional_12 | P13D-COMP-04 | Primitives_Compositional_12 | LOCAL_AMBIGUOUS_CLARIFICATION | LOCAL_DETERMINISTIC_PARSER | SERVED | REFUSED | AMBIGUOUS_FACT | N/A_OFFLINE | Parser/Gate | SYNTAX_ARTIFACT |
| P13D-COMP-05_dihedral_to_volume | Primitives_Compositional_12 | P13D-COMP-05 | Primitives_Compositional_12 | LOCAL_DETERMINISTIC_HYBRID | LOCAL_DETERMINISTIC_PARSER | SERVED | SERVED | - | N/A_OFFLINE | Parser/Gate | PASS |
| P13D-NEG-01_contradictory_perp | Primitives_Compositional_12 | P13D-NEG-01 | Primitives_Compositional_12 | LOCAL_SLM_FALLBACK | LOCAL_SLM_GROUNDED | REFUSED | REFUSED | QUESTION_CLAUSE_NOT_PREMISE | N/A_OFFLINE | SLM:PASS | PASS |
| P13D-NEG-02_missing_operand | Primitives_Compositional_12 | P13D-NEG-02 | Primitives_Compositional_12 | LOCAL_SLM_FALLBACK | LOCAL_SLM_GROUNDED | REFUSED | REFUSED | QUESTION_CONTEXT_UNSUPPORTED | N/A_OFFLINE | SLM:PASS | PASS |
| P13A-PAR-01 | Independent_Acceptance_54 | parser_standard | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-PAR-02 | Independent_Acceptance_54 | parser_standard | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-PAR-03 | Independent_Acceptance_54 | parser_standard | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-PAR-04 | Independent_Acceptance_54 | parser_standard | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-PAR-05 | Independent_Acceptance_54 | parser_standard | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | SERVED | REFUSED | PREDICATE_NOT_IN_QUOTE | - | SLM:MISS | BLIND_MISS |
| P13A-PAR-06 | Independent_Acceptance_54 | parser_standard | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-PAR-07 | Independent_Acceptance_54 | parser_standard | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-PAR-08 | Independent_Acceptance_54 | parser_standard | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | SERVED | SERVED | - | WebGL_Live | SLM:PASS | PASS |
| P13A-SLM-01 | Independent_Acceptance_54 | slm_compositional | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | SERVED | SERVED | - | WebGL_Live | SLM:PASS | PASS |
| P13A-SLM-02 | Independent_Acceptance_54 | slm_compositional | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | SERVED | REFUSED | SOURCE_OBJECT_MISMATCH | - | SLM:MISS | BLIND_MISS |
| P13A-SLM-03 | Independent_Acceptance_54 | slm_compositional | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | SERVED | REFUSED | SOURCE_OBJECT_MISMATCH | - | SLM:MISS | BLIND_MISS |
| P13A-SLM-04 | Independent_Acceptance_54 | slm_compositional | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-SLM-05 | Independent_Acceptance_54 | slm_compositional | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | SERVED | REFUSED | NOT_ASKED_IN_SOURCE | - | SLM:MISS | BLIND_MISS |
| P13A-SLM-06 | Independent_Acceptance_54 | slm_compositional | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | SERVED | REFUSED | SOURCE_PREMISE_UNREAD | - | SLM:MISS | BLIND_MISS |
| P13A-SLM-07 | Independent_Acceptance_54 | slm_compositional | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-SLM-08 | Independent_Acceptance_54 | slm_compositional | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-SLM-09 | Independent_Acceptance_54 | slm_compositional | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-SLM-10 | Independent_Acceptance_54 | slm_compositional | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-SEC-01 | Independent_Acceptance_54 | plane_section | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-SEC-02 | Independent_Acceptance_54 | plane_section | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | SERVED | REFUSED | BRIDGE_UNSUPPORTED_MEASUREMENT | - | SLM:MISS | BLIND_MISS |
| P13A-SEC-03 | Independent_Acceptance_54 | plane_section | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-SEC-04 | Independent_Acceptance_54 | plane_section | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-SEC-05 | Independent_Acceptance_54 | plane_section | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-SEC-06 | Independent_Acceptance_54 | plane_section | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-CRV-01 | Independent_Acceptance_54 | curved_solid | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-CRV-02 | Independent_Acceptance_54 | curved_solid | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-CRV-03 | Independent_Acceptance_54 | curved_solid | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | SERVED | REFUSED | SOURCE_OBJECT_MISMATCH | - | SLM:MISS | BLIND_MISS |
| P13A-CRV-04 | Independent_Acceptance_54 | curved_solid | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | SERVED | REFUSED | BRIDGE_UNSUPPORTED_CURVED | - | SLM:MISS | BLIND_MISS |
| P13A-CRV-05 | Independent_Acceptance_54 | curved_solid | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-CRV-06 | Independent_Acceptance_54 | curved_solid | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-INT-01 | Independent_Acceptance_54 | intersection | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-INT-02 | Independent_Acceptance_54 | intersection | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-INT-03 | Independent_Acceptance_54 | intersection | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-INT-04 | Independent_Acceptance_54 | intersection | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-NONUM-01 | Independent_Acceptance_54 | no_numeric | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-NONUM-02 | Independent_Acceptance_54 | no_numeric | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | SERVED | REFUSED | AMBIGUOUS_FACT | - | SLM:MISS | BLIND_MISS |
| P13A-NONUM-03 | Independent_Acceptance_54 | no_numeric | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-NONUM-04 | Independent_Acceptance_54 | no_numeric | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | SERVED | REFUSED | SOURCE_OBJECT_MISMATCH | - | SLM:MISS | BLIND_MISS |
| P13A-PARAPHRASE-01 | Independent_Acceptance_54 | paraphrase_recovery | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-PARAPHRASE-02 | Independent_Acceptance_54 | paraphrase_recovery | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-PARAPHRASE-03 | Independent_Acceptance_54 | paraphrase_recovery | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-PARAPHRASE-04 | Independent_Acceptance_54 | paraphrase_recovery | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | SERVED | SERVED | - | WebGL_Live | Parser/Gate | PASS |
| P13A-NEG-01 | Independent_Acceptance_54 | missing_dimension | Zero_Overlap_Blind | LOCAL_AMBIGUOUS_CLARIFICATION | Arm_H | REFUSED | REFUSED | MISSING_DIMENSION | - | Parser/Gate | PASS |
| P13A-NEG-02 | Independent_Acceptance_54 | missing_dimension | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | REFUSED | REFUSED | MISSING_DIMENSION | - | SLM:PASS | PASS |
| P13A-NEG-03 | Independent_Acceptance_54 | ambiguous_missing_operand | Zero_Overlap_Blind | LOCAL_AMBIGUOUS_CLARIFICATION | Arm_H | REFUSED | REFUSED | AMBIGUOUS_FACT | - | Parser/Gate | PASS |
| P13A-NEG-04 | Independent_Acceptance_54 | non_equiv_guard | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | REFUSED | REFUSED | SOURCE_OBJECT_MISMATCH | - | SLM:PASS | PASS |
| P13A-NEG-05 | Independent_Acceptance_54 | non_equiv_guard | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | compact_clause_refs_v2->compact_tuple_v10 | REFUSED | REFUSED | SOURCE_OBJECT_MISMATCH | - | SLM:PASS | PASS |
| P13A-NEG-06 | Independent_Acceptance_54 | contradiction | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | REFUSED | REFUSED | INCONSISTENT_FACTS | - | Parser/Gate | PASS |
| P13A-NEG-07 | Independent_Acceptance_54 | contradiction | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | REFUSED | REFUSED | QUESTION_CONTEXT_UNSUPPORTED | - | SLM:PASS | PASS |
| P13A-NEG-08 | Independent_Acceptance_54 | conditional | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | REFUSED | REFUSED | SOURCE_OBJECT_MISMATCH | - | SLM:PASS | PASS |
| P13A-NEG-09 | Independent_Acceptance_54 | conditional | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | REFUSED | REFUSED | CONDITIONAL_CLAUSE | - | Parser/Gate | PASS |
| P13A-NEG-10 | Independent_Acceptance_54 | yesno_question | Zero_Overlap_Blind | LOCAL_SLM_FALLBACK | Arm_H | REFUSED | REFUSED | QUESTION_CLAUSE_NOT_PREMISE | - | SLM:PASS | PASS |
| P13A-NEG-11 | Independent_Acceptance_54 | out_of_scope_frustum | Zero_Overlap_Blind | LOCAL_DETERMINISTIC_HYBRID | Arm_H | REFUSED | REFUSED | OUT_OF_SCOPE | - | Parser/Gate | PASS |
| P13A-NEG-12 | Independent_Acceptance_54 | out_of_scope_domain | Zero_Overlap_Blind | OUT_OF_SCOPE_GATE | Arm_H | REFUSED | REFUSED | gate_out_of_scope | - | Parser/Gate | PASS |
