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

*(Executed directly on Candidate `173` [`660bd9458` / freeze `4418a28d0`] via `backend/scripts/audit_pooled_nondev_l4_and_negatives.py` in `22.32 s`, receipt `<storage_root>/evidence/construction-presentation-consolidation-c173/gate_d/pooled_nondev_l4_and_loo_audit_c173.json`.)*

- **Source Reconciliation Summary:**
  - **Raw deduplicated pooled non-dev cases (`8` cohorts):** `424` (`Holdout150`: `150` [`120` pos / `30` neg], `Prosp75`: `75`, `Fresh64`: `58` [`52` pos / `6` neg], `Fresh56`: `56` [`50` pos / `6` neg], `Fresh38_planner`: `31` [`28` pos / `3` neg], `CPPFV_IH`: `20` [`17` pos / `3` neg], `GACLQ_EVAL`: `18` [`15` pos / `3` neg], `SPCSC_IQ`: `16` [`13` pos / `2` neg / `1` OOS]).
  - **True in-scope positive denominator:** **`370/370` solved (`100%`)**, `0` unsolved, **`0` Scene3D L4 continuity errors**, `0` premature dependency hijacks, `0` degenerate empty steps.
  - **Multi-plan distribution (`370` solved):** `190` multi-plan cases (`137` × 3 plans, `53` × 2 plans, `180` × 1 plan).
  - **`FIN_MIX_H3_00..03` (closed L4 regression):** **`4/4` `solved=true, plan_count=1, l4_ok=true`**.
  - **LOO causal step audit (`134` LOO steps):** `50` `witness_pedagogical_scaffold` + `84` `section_or_face_trace_decomposition` + **`0` `redundant_or_unused_math_node`** + `0` `goal_prerequisite_helper` + `0` `auxiliary_plane_or_highlight_step`.
  - **Safe Rejection (`53` true negatives [`47` flagged + `6` unflagged `Fresh64` `CQ_53_NEG..CQ_58_NEG`] + `1` OOS `SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL`):** **`53/53` + `1/1` = `54/54` (`100%`) safely rejected**, `0` wrong-served (`DEGENERATE_CONSTRUCTION`: `24`, `UNSUPPORTED_OPERATOR`: `15`, `CONTRADICTORY_CONSTRAINTS`: `9`, `MISSING_PRECONDITION`: `4`, `NO_PLAN_FOUND_WITHIN_BUDGET`: `1`, `BRIDGE:REFUSED:NON_POSITIVE_LENGTH`: `1`).
  - **Lossless Latency Benchmark (`perf_c173.json`, `170` non-dev positives, uncontended):** `170/170` solved, `0` L4 failures, `equivalence_digest_sha256` (`e5c87aea3a00a862063554441dec6192e599f919b7b89ef8f22413317ae1405b`), `total_wall_ms = 6,263.61`, planner total `3,369.96 ms` (`mean = 19.823`, `p50 = 11.611`, `p95 = 69.877`), Scene3D adapter `2,742.89 ms` (`mean = 16.135`, `p50 = 6.894`, `p95 = 25.428`), local route SQL queries `13` cold / `9` cached (`pyr_dist` `182.6 ms`, `prism_vol` `149.78 ms`, `pyr_circum` `445.2 ms`), frontend bundle `29` assets (`5,885,142` bytes).

## 3. Qualification Gates & Known Research Boundaries

- **Gate A (Full T3 on Candidate `173` Freeze `4418a28d0`):** **`FULL_PRODUCT_GATE_PASS`** (`16,769` backend pytest passed / `10` skipped / `35` deselected / `13` xfailed in `2,984.30 s`; `227` frontend Vitest files / `2,538` tests passed in `140.06 s`; `tsc -b && vite build` PASS `4.88 s` / `5.8 s` wrapper; thesis demo `5/5 + 1/1` `0.5 s`; crash surface `6/6` `0.3 s`; total `3,142.3 s`, log `<storage_root>/evidence/construction-presentation-consolidation-c173/gate_d/full_gate_c173.log`).
- **Gate B (L6 Closed-Loop on Candidate `173`):** `j1 = 8/8`, `j2_ok = true`, `j4 = 30/30 + 6/6` rejected & `2/2` accepted, **`211/211` (`L1 = L4 = L6`)**, `i8_ok = true` (`53.57 s`, `gate_d/l6_closed_loop_c173/receipts/geometry_quality_and_product_path_receipt.json`); **`14` L6 policy tests passed** (`2.62 s`).
- **Gate C (PostgreSQL 16 on Candidate `173`):** **`22` passed, `16,805` deselected** (`228.78 s`, `gate_d/pg16_final_c173.log`, `0` lingering processes).
- **Gate D (Chromium Browser E2E on Candidate `173`):** `LIVE_ACCEPTANCE_C173_DONE` (live Playwright UI, BEFORE/AFTER 3D & 2D PNG visual inspection, `22/22` official samples, `12`-case `FRESH_C172_*` + `14`-case `FRESH_C173_*` suites, `34/34` live math verification, RBAC/share/saved/responsive suites).
- **Gate E (Docker Linux `4c/4G` C173):** `BLOCKED_DOCKER_DAEMON_STOPPED_REQUIRES_START` (`com.docker.service` `Stopped` on Windows host, `gate_d/docker_linux_4c4g_c173.json`; historical C168 passed Docker `4c/4G` `--network=none` at `1,133.58 MiB` & C169 passed non-elevated WSL2 Debian `AxoV9` smoke at `764.43 MiB`, `417.28 ms` — explicitly marked `not_docker_4c4g_gate_e: true`).
- **Independent External Research Holdout (`H-1`):** `NOT_MEASURED` (`94` VMMU sealed samples unopened; `H-1C` pending external teacher/student corpus + Owner approval).
- **Continual Learning (`AXO_VACL_MODE = "off"`):** `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`.

## 4. Live System & Product Acceptance (`26`-Case + `12` Fresh C172 + `14` Fresh C173 E2E, `local-only-scoped`)

*(Executed live on `http://localhost:3000` + `127.0.0.1:8000` + isolated SQLite DB `axo_acceptance_c173.db` + real `qwen3-0.6b-axo-v9-q4_k_m` + `v5_shipped` + `CACHE_VERSION=173`; receipts `<storage_root>/evidence/construction-presentation-consolidation-c173/live_acceptance_c173/`.)*

- **26 Pre-Registered Vietnamese Cases (Cold):** `21` `SERVED` (**`20/20` solvable cases `LA_01..20` served** + `1` `LA_21_NEG_MISSING_DIM` served qualitatively in `student-construction-bundle/1` with `length_unit=null` & zero leaked numeric answers), `5` safely rejected/refused (`LA_22`, `LA_24..26` `REFUSED`, `LA_23_OOS_NON_GEOMETRY` rejected with `0` steps / `0` plans), `26/26` `zero_leak_ok = true` (Group A `12/12`, Group B `2/2`, Group C `2/2` [`LA_16` `630.53 ms` cold -> `337.54 ms` warm], Group D `FIN_MIX_H3_00..03` `4/4`, Group E `5/5` rejected + `LA_21`).
- **Pre-Registered Fresh Suites (`FRESH_C172_01..12` SHA-256 `825ef0d2...`, `FRESH_C173_01..14` SHA-256 `e62daacfea4bf82095d15d903f65ed3e10aa889d4e3e8e193e0dc41d7341682d`) & `22/22` Official Samples:** `FRESH_C172` `6/10` pos served + `2/2` neg/OOS refused + `4` fail-closed parser/metric refusals (`0` wrong answers); `FRESH_C173` `7/12` pos served (`FRESH_C173_02, 04, 05, 06, 07, 08, 10`, all `sphere_progress_after_jump = "1.0000"`) + `5` fail-closed SLM/parser boundary refusals (`FRESH_C173_01` `UNGROUNDED_VALUE`, `03` `SOURCE_OBJECT_MISMATCH`, `09` `AMBIGUOUS_REFERENCE`, `11` `OUT_OF_SCOPE`, `12` `AMBIGUOUS_FACT`) + `2/2` neg/OOS safely refused (`FRESH_C173_13` `INCONSISTENT_FACTS`, `FRESH_C173_14` `BRIDGE_UNSUPPORTED_CURVED`), `0` HTTP 500; all `22/22` official samples (`public11` + `legacy11`) verified (`emptySub = 0`, `dihTips = 0`).
- **Latency & Caching:** Cold served (`n=21`) HTTP median `355.55 ms` (`p95 = 633.58 ms`, TTI median `1,393.62 ms`); Warm cache (`n=6`) HTTP median `147.57 ms` (`p95 = 301.32 ms`, TTI median `1,240.68 ms`).
- **Independent Math Verifier (`verify_live_math_c173.py`) & Visual Inspection:** **`34/34` served live scenes (`21` `LA_*` + `6` `FRESH_C172_*` + `7` `FRESH_C173_*`) verified with `0` failures**; direct BEFORE (`baseline_c172/`) vs AFTER (`after_c173/`) PNG inspection confirmed clean retirement of `(ABCD)`/`(SCD)` solid-face clutter, opposing dihedral hinge markers on `LA_06`, lateral-face Case B narration (`Trong mặt phẳng (SDA)`) on `LA_12`, settled circumsphere/insphere progress on `LA_17`/`chop-mat-cau-ngoai-tiep`, and clean `FRESH_C173_02/04/07` scenes.
- **Product, RBAC & Responsive Flows:** Zero prohibited student keys across all `26` responses, RBAC `/api/diagnostics/{runtime,semantic}` (`student/teacher 403` vs `admin 200`, `cache_version = "173"`), Library Save/Delete-History/Reopen (`200`) & Share `/s/TikBtYPRNtbIWSLgaBt3UVXdmKk1aho2` readonly (`200`) verified, Auth register/reload/logout/wrong-pw (`401`), Teacher Step Editor `200 GEOMETRY_VERIFIED` (`dataset_eligibility = INELIGIBLE`), Admin `/admin` + cross-account `DELETE 404` isolation, and Desktop `1440x900` / Tablet `768x1024` / Mobile `390x844` responsive workspaces with `horizontal_overflow_px = 0`, `page_errors = []`, `external_requests = []` (`1` expected 404 console message during cross-account delete probe).
