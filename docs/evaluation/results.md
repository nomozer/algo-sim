# Evaluation Results (Candidate 169)

> Living summary of separated evaluation metrics, reconciled denominators, and runtime boundaries. Raw machine receipts and checksums live under [`geometry/runs/system-finalization/`](geometry/runs/system-finalization/) and [`../EVIDENCE_INDEX.md`](../EVIDENCE_INDEX.md).

## 1. Metric Separation Principles

Axo strictly separates metrics across distinct denominators — never combining them into one inflated pass rate:

1. **Planner Success Rate:** Fraction of structurally valid in-scope problems solved by `DynamicConstructionPlanner` (`max_plans=3`, `v5_shipped`, `optimized`).
2. **Semantic Extraction Accuracy:** Fraction of natural Vietnamese inputs correctly mapped to verified `TypedFactNext /2` facts (distinguishing deterministic parser vs live Model 1 SLM invocation).
3. **Mathematical Validity:** Exact symbolic verification (`Fraction`/`Radical`/metric Gram, L1–L3, zero wrong answers).
4. **Scene3D Continuity Validity (L4):** Strict step-creation ordering, causality, and label hygiene (`construction_continuity.py` + `validate_student_presentation_output`).
5. **Safe Rejection Rate:** Fraction of incomplete, contradictory, degenerate, or out-of-scope cases refused fail-closed with zero false positives.
6. **Full End-to-End (E2E) Success Rate:** Full UI → Model 1 → Planner → Kernel → Scene3D flow in live browser.

## 2. Reconciled Non-Dev Corpus Denominators (`424` vs `377` vs `337`)

*(Executed directly on Candidate `169` via `backend/scripts/audit_pooled_nondev_l4_and_negatives.py` in `31.88 s`, receipt `<storage_root>/evidence/system-finalization/evaluation_reconciliation_c169.json`.)*

- **Source Reconciliation Summary:**
  - **Raw deduplicated pooled non-dev cases (`8` cohorts):** `424` (`Holdout150`: `150` [`120` pos / `30` neg], `Prosp75`: `75`, `Fresh64`: `58` [`52` pos / `6` neg], `Fresh56`: `56` [`50` pos / `6` neg], `Fresh38_planner`: `31` [`28` pos / `3` neg], `CPPFV_IH`: `20` [`17` pos / `3` neg], `GACLQ_EVAL`: `18` [`15` pos / `3` neg], `SPCSC_IQ`: `16` [`13` pos / `2` neg / `1` OOS]).
  - **True in-scope positive denominator:** **`370/370` solved (`100%`)**, `0` unsolved, **`0` Scene3D L4 continuity errors**, `0` premature dependency hijacks, `0` degenerate empty steps.
  - **Multi-plan distribution (`370` solved):** `190` multi-plan cases (`137` × 3 plans, `53` × 2 plans, `180` × 1 plan).
  - **`FIN_MIX_H3_00..03` (closed L4 regression):** **`4/4` `solved=true, plan_count=1, l4_ok=true`**.
  - **LOO causal step audit (`155` LOO steps):** `71` `witness_pedagogical_scaffold` + `84` `section_or_face_trace_decomposition` + **`0` `redundant_or_unused_math_node`** + `0` `goal_prerequisite_helper` + `0` `auxiliary_plane_or_highlight_step`.
  - **Safe Rejection (`53` true negatives [`47` flagged + `6` unflagged `Fresh64` `CQ_53_NEG..CQ_58_NEG`] + `1` OOS `SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL`):** **`53/53` + `1/1` = `54/54` (`100%`) safely rejected**, `0` wrong-served (`DEGENERATE_CONSTRUCTION`: `24`, `UNSUPPORTED_OPERATOR`: `15`, `CONTRADICTORY_CONSTRAINTS`: `9`, `MISSING_PRECONDITION`: `4`, `NO_PLAN_FOUND_WITHIN_BUDGET`: `1`, `BRIDGE:REFUSED:NON_POSITIVE_LENGTH`: `1`).
  - **Historical `337` audit reference:** `338` non-dev eligible in `CONSTRUCTION_QUALITY_DEEP_AUDIT.json` -> `337` solved (`1` `SPCSC_IQ_05`), `49/337` operational LOO steps (`30` implicit reconstruction + `19` given-frame witness, `0` unreferenced detours), `4/337` `FIN_MIX_H3_00..03` L4 failures fixed at source in C169.

## 3. Qualification Gates & Known Research Boundaries

- **Gate A (Full T3 on `515b0d5ea`):** `FULL_PRODUCT_GATE_PASS` (`16,775` pytest, `227` files / `2,530` Vitest, `5/5 + 1/1` demo, `6/6` crash).
- **Gate B (L6 Closed-Loop):** `211/211` (`L1 = L4 = L6`), `14/14` pytest.
- **Gate C (PostgreSQL 16):** `22/22 PASS`.
- **Gate D (Chromium Browser E2E):** `BROWSER_E2E_ALL_PASS`.
- **Gate E (Docker Linux `4c/4G` C169):** `BLOCKED_DOCKER_DAEMON_STOPPED_REQUIRES_START` (`com.docker.service` stopped; non-elevated supplementary `wsl -d Debian` `AxoV9` `llama-b12470-bin-ubuntu-x64` smoke PASS at `764.43 MiB`, `417.28 ms` completion — explicitly marked `not_docker_4c4g_gate_e: true`).
- **Independent External Research Holdout (`H-1`):** `NOT_MEASURED` (`94` VMMU sealed samples unopened; `H-1C` pending external teacher/student corpus + Owner approval).
- **Continual Learning (`AXO_VACL_MODE = "off"`):** `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`.

## 4. Live System & Product Acceptance (`26`-Case Vietnamese E2E, `local-only-scoped`)

*(Executed live on `http://localhost:3000` + `127.0.0.1:8000` + isolated SQLite DB + real `qwen3-0.6b-axo-v9-q4_k_m` + `v5_shipped` + `CACHE_VERSION=169`; receipts `<storage_root>/evidence/system-finalization/live_acceptance/`.)*

- **26 Pre-Registered Vietnamese Cases (Cold):** `11` `SERVED` (`10` in-scope + `1` `LA_21_NEG_MISSING_DIM` served qualitatively in `student-construction-bundle/1` with `length_unit=null` & zero leaked numeric answers), `15` refused (`0` wrong-served, `0` fabricated values):
  - **By extractor:** Deterministic / V3 Normalizer `9/11` in-scope (`LA_01..05, 07, 11..13`) + `LA_21` qualitative; live Model 1 `AxoV9` SLM `1/9` SLM-escalated served (`LA_16_SLM_NATURAL_2` `SERVED` via `LOCAL_SLM_GROUNDED`, `slm=1`, `8,926.41 ms` cold -> `271.11 ms` warm cache).
  - **By group:** Group A `8/12`, Group B paraphrase `1/2` (`LA_13` served, `LA_14` refused), Group C genuine SLM `1/2` (`LA_16` served), Group D free-text `FIN_MIX_H3_00..03` `0/4` (`LOCAL_SLM_GROUNDING_REJECTED` vs `4/4` on structured frames), Group E hard negative/OOS **`5/5` safely rejected** (`LA_22..LA_26`) + `LA_21` qualitative unit-scale.
- **Latency & Caching:** Cold served (`n=11`) HTTP median `331.06 ms` (`p95 = 4,797.57 ms`, `max = 8,926.41 ms`), TTI median `1,557.82 ms` (`p95 = 6,003.83 ms`); Warm cache (`n=6`) HTTP median `123.31 ms` (`p95 = 559.02 ms`, `32.9x` speedup on `LA_16`), TTI median `1,080.59 ms` (`p95 = 1,728.75 ms`).
- **Independent Math Verifier (`live-math-verification/2`):** **`11/11` `all_verified=true`** (`0` L4 errors, `0` DAG order violations, `circumsphere_equidistant_sq` on `LA_07`, `section_coplanar_on_plane_and_bounded` on `LA_05`, `alternative_plans_l4_continuity` on multi-plan cases).
- **Product, RBAC & Responsive Flows:** Zero prohibited student keys across all `26` responses, RBAC `/api/diagnostics/{runtime,semantic}` (`student/teacher 403` vs `admin 200`), Library Save/Delete-History/Reopen & Share `/s/<id>` readonly verified, Auth register/reload/logout/wrong-pw (`401`), Teacher Step Editor `200 GEOMETRY_VERIFIED` on midpoint phrasing edit (`dataset_eligibility = INELIGIBLE`, `0` Model 2 training pairs), Admin `/admin` + cross-account `DELETE 404` isolation (explaining `1` intentional Chromium console `404` resource log), and Desktop `1440x900` / Tablet `768x1024` / Mobile `390x844` responsive workspaces with `horizontal_overflow_px = 0`, `page_errors = 0`, `external_requests = 0`.
