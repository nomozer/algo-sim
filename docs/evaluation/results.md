# Evaluation Results & Benchmark Reconciliation

> Living summary of separated evaluation metrics, reconciled denominators, selective construction-quality methodology, and live acceptance results. Exact candidate checksums and verification commands live in [`reproducibility.md`](reproducibility.md).

## 1. Metric Separation Principles

Axo strictly separates metrics across distinct denominators — never combining them into one inflated pass rate:

1. **Planner Success Rate:** Fraction of structurally valid in-scope problems solved by `DynamicConstructionPlanner` (`max_plans=3`, `v5_shipped`, `optimized`).
2. **Semantic Extraction Accuracy:** Fraction of natural Vietnamese inputs correctly mapped to verified `TypedFactNext /2` facts (distinguishing deterministic parser vs live Model 1 SLM invocation).
3. **Mathematical Validity:** Exact symbolic verification (`Fraction`/`Radical`/metric Gram, L1–L3, zero wrong answers).
4. **Scene3D Continuity Validity (L4):** Strict step-creation ordering, causality, and label hygiene (`construction_continuity.py` + `validate_student_presentation_output`).
5. **Safe Rejection Rate:** Fraction of incomplete, contradictory, degenerate, or out-of-scope cases refused fail-closed with zero false positives.
6. **Full End-to-End (E2E) Success Rate:** Full UI → Model 1 → Planner → Kernel → Scene3D flow in live browser.

## 2. Reconciled Non-Dev Corpus Denominators (`424` vs `377` vs `337`)

*(Executed directly on Candidate `171` [`26d3850ed` / freeze `d3d0ed6d8`] via `backend/scripts/audit_pooled_nondev_l4_and_negatives.py` in `23.03 s`, receipt `<storage_root>/evidence/system-quality-closure-c171/pooled_nondev_l4_and_loo_audit_c171.json`.)*

- **Source Reconciliation Summary:**
  - **Raw deduplicated pooled non-dev cases (`8` cohorts):** `424` (`Holdout150`: `150` [`120` pos / `30` neg], `Prosp75`: `75`, `Fresh64`: `58` [`52` pos / `6` neg], `Fresh56`: `56` [`50` pos / `6` neg], `Fresh38_planner`: `31` [`28` pos / `3` neg], `CPPFV_IH`: `20` [`17` pos / `3` neg], `GACLQ_EVAL`: `18` [`15` pos / `3` neg], `SPCSC_IQ`: `16` [`13` pos / `2` neg / `1` OOS]).
  - **True in-scope positive denominator:** **`370/370` solved (`100%`)**, `0` unsolved, **`0` Scene3D L4 continuity errors**, `0` premature dependency hijacks, `0` degenerate empty steps.
  - **Multi-plan distribution (`370` solved):** `190` multi-plan cases (`137` × 3 plans, `53` × 2 plans, `180` × 1 plan).
  - **`FIN_MIX_H3_00..03` (closed L4 regression):** **`4/4` `solved=true, plan_count=1, l4_ok=true`**.
  - **LOO causal step audit (`134` LOO steps):** `50` `witness_pedagogical_scaffold` + `84` `section_or_face_trace_decomposition` + **`0` `redundant_or_unused_math_node`** + `0` `goal_prerequisite_helper` + `0` `auxiliary_plane_or_highlight_step`.
  - **Safe Rejection (`53` true negatives [`47` flagged + `6` unflagged `Fresh64` `CQ_53_NEG..CQ_58_NEG`] + `1` OOS `SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL`):** **`53/53` + `1/1` = `54/54` (`100%`) safely rejected**, `0` wrong-served (`DEGENERATE_CONSTRUCTION`: `24`, `UNSUPPORTED_OPERATOR`: `15`, `CONTRADICTORY_CONSTRAINTS`: `9`, `MISSING_PRECONDITION`: `4`, `NO_PLAN_FOUND_WITHIN_BUDGET`: `1`, `BRIDGE:REFUSED:NON_POSITIVE_LENGTH`: `1`).
  - **Lossless Latency Benchmark (`perf_c171.json`, `170` non-dev positives):** `170/170` solved, `0` L4 failures, identical `equivalence_digest_sha256` (`99c7461449a52508300c1d0653eac300fd77a5891116dc850f3c18481a5dcc4a`), `total_wall_ms = 6,735.18`, planner total `3,649.08 ms` (`mean = 21.465`, `p50 = 12.155`, `p95 = 73.346`), Scene3D adapter `2,918.32 ms` (`mean = 17.167`, `p50 = 8.264`, `p95 = 28.045`), local route SQL queries `13` cold / `9` cached, frontend bundle `29` assets (`5,875,204` bytes).

## 3. Qualification Gates & Known Research Boundaries

- **Gate A (Full T3 on Candidate `171` Freeze `d3d0ed6d8`):** **`FULL_PRODUCT_GATE_PASS`** (`16,789` backend pytest passed / `10` skipped / `35` deselected / `13` xfailed in `2,831.21 s`; `227` frontend Vitest files / `2,537` tests passed in `143.99 s`; `tsc -b && vite build` PASS `5.21 s`; thesis demo `5/5 + 1/1`; crash surface `6/6`; total `2,993.7 s`, log `<storage_root>/evidence/system-quality-closure-c171/full_gate_c171.log`).
- **Gate B (L6 Closed-Loop on Candidate `171`):** `j1 = 8/8`, `j2_ok = true`, `j4 = 30/30 + 6/6` rejected & `2/2` accepted, **`211/211` (`L1 = L4 = L6`)**, `i8_ok = true` (`56.35 s`, `l6_closed_loop_c171.log`); **`14` L6 policy tests passed** (`2.66 s`).
- **Gate C (PostgreSQL 16 on Candidate `171`):** **`22` passed, `16,825` deselected** (`231.26 s`, `pg16_final_c171.log`, `0` lingering processes).
- **Gate D (Chromium Browser E2E on Candidate `171`):** `BROWSER_E2E_ALL_PASS` (`LIVE_ACCEPTANCE_C171_DONE`: live Playwright UI, BEFORE/AFTER + `8` unseen visual inspection, `22/22` official samples, `28/28` live math verification, RBAC/share/saved/responsive suites).
- **Gate E (Docker Linux `4c/4G` C171):** `BLOCKED_DOCKER_DAEMON_STOPPED_REQUIRES_START` (`com.docker.service` `Stopped` / `Manual` on Windows host, `docker_linux_4c4g_c171.json`; historical C168 passed Docker `4c/4G` `--network=none` at `1,133.58 MiB` & C169 passed non-elevated WSL2 Debian `AxoV9` smoke at `764.43 MiB`, `417.28 ms` — explicitly marked `not_docker_4c4g_gate_e: true`).
- **Independent External Research Holdout (`H-1`):** `NOT_MEASURED` (`94` VMMU sealed samples unopened; `H-1C` pending external teacher/student corpus + Owner approval).
- **Continual Learning (`AXO_VACL_MODE = "off"`):** `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`.

## 4. Live System & Product Acceptance (`26`-Case + `8` Unseen Vietnamese E2E, `local-only-scoped`)

*(Executed live on `http://localhost:3000` + `127.0.0.1:8000` + isolated SQLite DB `axo_acceptance_c171.db` + real `qwen3-0.6b-axo-v9-q4_k_m` + `v5_shipped` + `CACHE_VERSION=171`; receipts `<storage_root>/evidence/system-quality-closure-c171/live_acceptance_c171/`.)*

- **26 Pre-Registered Vietnamese Cases (Cold):** `21` `SERVED` (**`20/20` solvable cases `LA_01..20` served** [`19` `LOCAL_DETERMINISTIC_PARSER` + `1` `LA_16` `LOCAL_PARSER_AFTER_V3_NORMALIZER`] + `1` `LA_21_NEG_MISSING_DIM` served qualitatively in `student-construction-bundle/1` with `length_unit=null` & zero leaked numeric answers), `5` safely refused/rejected (`LA_22..LA_26`, `0` wrong-served, `0` fabricated values):
  - **By group:** Group A `12/12`, Group B paraphrase `2/2` (`LA_13`, `LA_14`), Group C genuine SLM phrasing `2/2` (`LA_15`, `LA_16` `650.23 ms` cold -> `329.33 ms` warm cache), Group D free-text **`FIN_MIX_H3_00..03` `4/4` served** (rational Gram insphere on regular square pyramid + compound host stripping), Group E hard negative/OOS `5/5` safely rejected (`LA_22..LA_26`) + `LA_21` qualitative.
- **8 Fresh Unseen Cases (`UNSEEN_01..08`) & `22/22` Official Samples:** `7/7` in-scope unseen problems (`K.UVW` ortho tetrahedron, `EFG.E'F'G'` prism angle, `S.MNPQ` dihedral, `ABCD.A'B'C'D'` skew distance, `S.ABCD` rectangular circumsphere, regular tetrahedron insphere `UNSEEN_07`, spoken `a căn 3` cuboid dihedral `UNSEEN_08`) `SERVED` + `1/1` contradictory base `UNSEEN_06` `REFUSED` (`INCONSISTENT_FACTS`); all `22/22` official samples (`public11` + `legacy11`) loaded cleanly (`emptySub = 0`).
- **Latency & Caching:** Cold served (`n=21`) HTTP median `344.76 ms` (`p95 = 650.23 ms`, TTI median `1,385.13 ms`); Warm cache (`n=6`) HTTP median `124.78 ms` (`p95 = 286.57 ms`, TTI median `1,174.47 ms`).
- **Independent Math Verifier (`verify_live_math_c171.py`) & Visual Inspection:** **`28/28` served live scenes (`21` `LA_*` + `7` `UNSEEN_*`) verified with `0` failures**; direct PNG BEFORE/AFTER inspection confirmed `AUXILIARY_PLANE` (`(A'AM)` / `AM` / `A'M`) visibility in `LA_16`, rational Gram regular-base insphere (`LA_17`), restrained sphere equators (`LA_07` / `LA_08`), hexagonal cube section (`LA_05`), and cone circular section (`LA_10`).
- **Product, RBAC & Responsive Flows:** Zero prohibited student keys across all `26` responses, RBAC `/api/diagnostics/{runtime,semantic}` (`student/teacher 403` vs `admin 200`), Library Save/Delete-History/Reopen & Share `/s/z1ELAgVE5KbSLC1ZxiARLJ7jWcQ8rvFL` readonly (`200`) verified, Auth register/reload/logout/wrong-pw (`401`), Teacher Step Editor `200 GEOMETRY_VERIFIED` (`dataset_eligibility = INELIGIBLE`), Admin `/admin` + cross-account `DELETE 404` isolation, and Desktop `1440x900` / Tablet `768x1024` / Mobile `390x844` responsive workspaces with `horizontal_overflow_px = 0`, `page_errors = 0`, `external_requests = 0` (`1` expected 404 console message during delete/isolation test).
