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

*(Executed directly on Candidate `172` [`0e7aa5ce3` / freeze `014616191`] via `backend/scripts/audit_pooled_nondev_l4_and_negatives.py` in `22.72 s`, receipt `<storage_root>/evidence/final-quality-acceptance-c172/pooled_nondev_l4_and_loo_audit_c172.json`.)*

- **Source Reconciliation Summary:**
  - **Raw deduplicated pooled non-dev cases (`8` cohorts):** `424` (`Holdout150`: `150` [`120` pos / `30` neg], `Prosp75`: `75`, `Fresh64`: `58` [`52` pos / `6` neg], `Fresh56`: `56` [`50` pos / `6` neg], `Fresh38_planner`: `31` [`28` pos / `3` neg], `CPPFV_IH`: `20` [`17` pos / `3` neg], `GACLQ_EVAL`: `18` [`15` pos / `3` neg], `SPCSC_IQ`: `16` [`13` pos / `2` neg / `1` OOS]).
  - **True in-scope positive denominator:** **`370/370` solved (`100%`)**, `0` unsolved, **`0` Scene3D L4 continuity errors**, `0` premature dependency hijacks, `0` degenerate empty steps.
  - **Multi-plan distribution (`370` solved):** `190` multi-plan cases (`137` × 3 plans, `53` × 2 plans, `180` × 1 plan).
  - **`FIN_MIX_H3_00..03` (closed L4 regression):** **`4/4` `solved=true, plan_count=1, l4_ok=true`**.
  - **LOO causal step audit (`134` LOO steps):** `50` `witness_pedagogical_scaffold` + `84` `section_or_face_trace_decomposition` + **`0` `redundant_or_unused_math_node`** + `0` `goal_prerequisite_helper` + `0` `auxiliary_plane_or_highlight_step`.
  - **Safe Rejection (`53` true negatives [`47` flagged + `6` unflagged `Fresh64` `CQ_53_NEG..CQ_58_NEG`] + `1` OOS `SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL`):** **`53/53` + `1/1` = `54/54` (`100%`) safely rejected**, `0` wrong-served (`DEGENERATE_CONSTRUCTION`: `24`, `UNSUPPORTED_OPERATOR`: `15`, `CONTRADICTORY_CONSTRAINTS`: `9`, `MISSING_PRECONDITION`: `4`, `NO_PLAN_FOUND_WITHIN_BUDGET`: `1`, `BRIDGE:REFUSED:NON_POSITIVE_LENGTH`: `1`).
  - **Lossless Latency Benchmark (`perf_c172.json`, `170` non-dev positives, uncontended):** `170/170` solved, `0` L4 failures, `equivalence_digest_sha256` (`56124ecb8695c6888997a2eec539c6204dcbe596bde2f51139c88a90267b079e`, reflecting C172 presentation witness/label refinements), `total_wall_ms = 6,386.2`, planner total `3,407.22 ms` (`mean = 20.042`, `p50 = 12.18`, `p95 = 71.151`), Scene3D adapter `2,823.48 ms` (`mean = 16.609`, `p50 = 7.407`, `p95 = 28.639`), local route SQL queries `13` cold / `9` cached (`pyr_dist` `183.27 ms`, `prism_vol` `141.58 ms`, `pyr_circum` `409.84 ms`), frontend bundle `29` assets (`5,876,341` bytes).

## 3. Qualification Gates & Known Research Boundaries

- **Gate A (Full T3 on Candidate `172` Freeze `014616191` / commit `e83bcf89d`):** **`FULL_PRODUCT_GATE_PASS`** (`16,790` backend pytest passed / `10` skipped / `35` deselected / `13` xfailed in `2,780.30 s`; `227` frontend Vitest files / `2,537` tests passed in `141.4 s`; `tsc -b && vite build` PASS `5.7 s`; thesis demo `5/5 + 1/1` `0.5 s`; crash surface `6/6` `0.3 s`; total `2,937.3 s`, log `<storage_root>/evidence/final-quality-acceptance-c172/full_gate_c172.log`).
- **Gate B (L6 Closed-Loop on Candidate `172`):** `j1 = 8/8`, `j2_ok = true`, `j4 = 30/30 + 6/6` rejected & `2/2` accepted, **`211/211` (`L1 = L4 = L6`)**, `i8_ok = true` (`54.85 s`, `l6_closed_loop_c172.log`); **`14` L6 policy tests passed** (`2.49 s`).
- **Gate C (PostgreSQL 16 on Candidate `172`):** **`22` passed, `16,826` deselected** (`233.37 s`, `pg16_final_c172.log`, `0` lingering processes).
- **Gate D (Chromium Browser E2E on Candidate `172`):** `LIVE_ACCEPTANCE_C172_DONE` (live Playwright UI, intermediate/final 3D & 2D PNG visual inspection, `22/22` official samples, `12`-case `FRESH_C172_*` suite, `27/27` live math verification, RBAC/share/saved/responsive suites).
- **Gate E (Docker Linux `4c/4G` C172):** `BLOCKED_DOCKER_DAEMON_STOPPED_REQUIRES_START` (`com.docker.service` `Stopped` / `Manual` on Windows host, `docker_linux_4c4g_c172.json`; historical C168 passed Docker `4c/4G` `--network=none` at `1,133.58 MiB` & C169 passed non-elevated WSL2 Debian `AxoV9` smoke at `764.43 MiB`, `417.28 ms` — explicitly marked `not_docker_4c4g_gate_e: true`).
- **Independent External Research Holdout (`H-1`):** `NOT_MEASURED` (`94` VMMU sealed samples unopened; `H-1C` pending external teacher/student corpus + Owner approval).
- **Continual Learning (`AXO_VACL_MODE = "off"`):** `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`.

## 4. Live System & Product Acceptance (`26`-Case + `12` Fresh C172 Vietnamese E2E, `local-only-scoped`)

*(Executed live on `http://localhost:3000` + `127.0.0.1:8000` + isolated SQLite DB `axo_acceptance_c172.db` + real `qwen3-0.6b-axo-v9-q4_k_m` + `v5_shipped` + `CACHE_VERSION=172`; receipts `<storage_root>/evidence/final-quality-acceptance-c172/live_acceptance_c172/`.)*

- **26 Pre-Registered Vietnamese Cases (Cold):** `21` `SERVED` (**`20/20` solvable cases `LA_01..20` served** + `1` `LA_21_NEG_MISSING_DIM` served qualitatively in `student-construction-bundle/1` with `length_unit=null` & zero leaked numeric answers), `5` safely refused/rejected (`LA_22..LA_26`, `0` wrong-served, `0` fabricated values); `26/26` `zero_leak_ok = true` (Group A `12/12`, Group B `2/2`, Group C `2/2` [`LA_16` `570.02 ms` cold -> `281.94 ms` warm], Group D `FIN_MIX_H3_00..03` `4/4`, Group E `5/5` refused + `LA_21`).
- **12 Pre-Registered Fresh C172 Cases (`FRESH_C172_01..12`, manifest SHA-256 `825ef0d23a06e7fed5ed480f07f9726067389ca24c6bb8d6c2cac522ce764842`) & `22/22` Official Samples:** `6/10` in-scope fresh problems (`FRESH_C172_02`, `03`, `04`, `08`, `09`, `10`) `SERVED` (all `sphere_progress_after_jump = "1.0000"`) + `2/2` neg/OOS (`FRESH_C172_11` `INCONSISTENT_FACTS`, `FRESH_C172_12` `OUT_OF_SCOPE`) `REFUSED` + `4` genuine fail-closed parser/metric refusals (`FRESH_C172_01` `UNDERDETERMINED_POINT`, `FRESH_C172_05` `METRIC_REQUIRES_EUCLIDEAN_CHART`, `FRESH_C172_06`/`07` `AMBIGUOUS_REFERENCE`, `0` wrong answers); all `22/22` official samples (`public11` + `legacy11`) verified (`emptySub = 0`, `dihTips = 0`).
- **Latency & Caching:** Cold served (`n=21`) HTTP median `280.47 ms` (`p95 = 570.02 ms`, TTI median `1,222.63 ms`); Warm cache (`n=6`) HTTP median `126.81 ms` (`p95 = 253.99 ms`, TTI median `1,075.66 ms`).
- **Independent Math Verifier (`verify_live_math_c172.py`) & Visual Inspection:** **`27/27` served live scenes (`21` `LA_*` + `6` `FRESH_C172_*`) verified with `0` failures**; direct PNG inspection confirmed `LA_01` step-4 `AUXILIARY_PLANE (SAD)`, `LA_03` / `FRESH_C172_02` dual `common_perpendicular` markers + clamped carriers, `LA_06` dihedral witness without `dih_tip_*` + `(ABCD)`, `LA_17` / `FRESH_C172_04` base center `O` provenance + settled spheres (`1.0000`), and `FRESH_C172_03` rhombus auxiliary plane `(KUM)`.
- **Product, RBAC & Responsive Flows:** Zero prohibited student keys across all `26` responses, RBAC `/api/diagnostics/{runtime,semantic}` (`student/teacher 403` vs `admin 200`, `cache_version = "172"`), Library Save/Delete-History/Reopen (`200`) & Share `/s/-rVFifPc9MnbOsY239S_pxHd2zKfCkpV` readonly (`200`) verified, Auth register/reload/logout/wrong-pw (`401`), Teacher Step Editor `200 GEOMETRY_VERIFIED` (`dataset_eligibility = INELIGIBLE`), Admin `/admin` + cross-account `DELETE 404` isolation, and Desktop `1440x900` / Tablet `768x1024` / Mobile `390x844` responsive workspaces with `horizontal_overflow_px = 0`, `page_errors = []`, `external_requests = []` (`1` expected 404 console message during delete/isolation test).
