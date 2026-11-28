# Model 1 Failure Reproduction, Attribution & Improvement Report

**Run ID:** `semantic-grounding-adaptive-construction`  
**Evidence Class of Reproduction Cohort:** `EXPOSED_REGRESSION` (27 first-set failures from `prospective_manifest.json` + 11 post-fix false refusals from `postfix_confirmation_manifest.json`, covering all unserved `student_natural` cases and all grounding-validator rejections)  
**Zero-Provider Boundary:** `ALLOW_LIVE_AI = 0`, `HYBRID_ROUTE_MODE = local-only-scoped`, netguard active (`0` blocked external calls), `0` leftover `llama-server.exe` processes.

---

## 1. Phase 2 — Controlled Root-Cause Reproduction at Baseline `45d7c674f`

Reproduced by [`backend/scripts/reproduce_local_text_failures.py`](../../../../../backend/scripts/reproduce_local_text_failures.py) into `results/failure_reproduction.json` with hand-authored `expected_typed_facts` (derived strictly from `original_input` text) and independent Model 1 extraction scoring on every SLM-invoked case:

### 1.1 Reproduction & Separate Extraction Summary (`N = 38` exposed cases)

- **Resolved vs still failing at HEAD `45d7c674f` (with `7a2aa8411`):**
  - First-set historical failures (`27`): `24/27` now `SERVED_AT_HEAD` (of which `P3N04` invoked AxoV9 and was served); **`3/27` still refused** (`P3N10`, `P3M03`, `P3M10`).
  - Post-fix confirmation refusals (`11`): **`11/11` reproduced** (`0` resolved at HEAD).
  - Total still refused at HEAD: **`14` cases** across stages:
    - `SCOPE_GATE`: `2` (`P4N12`, `P4N13`)
    - `DETERMINISTIC_PARSER`: `1` (`P4X06` — parser built `s1` as `A.BCD`, yielding `MISSING_DIMENSION` instead of tetrahedron apex `D` over `(ABC)` from `AD ⊥ (ABC)`)
    - `SLM_GROUNDING_VALIDATOR`: `1` (`P4I09` — validator rejected `cent(O, A'B'C'D')` with `UNPROVED_POLYGON_CENTER`)
    - `SOURCE_GATE`: `10` (`P3N10`, `P3M03`, `P3M10`, `P4N03`, `P4N06`, `P4N08`, `P4N11`, `P4N18`, `P4M07`, `P4D10`)
- **Independent Model 1 (AxoV9) Extraction Score on SLM-invoked cases (`10` invoked at HEAD: `1` served `P3N04`, `9` refused):**
  - Grounding validator accepted & lowered: `8` refused + `1` served? (`slm_lowered_payload_count = 9` in trace — `8` lowered + `P4N06` refused at Source Gate? Wait: check exact count from trace: `slm_lowered_payload_count = 9/10`, `slm_entity_exact_on_lowered = 9/9` (`100%`), `slm_goal_exact_on_lowered = 9/9` (`100%`), `slm_mean_fact_recall_on_lowered = 1.0`).
  - The sole true Model 1 error is `P4N06` (`"Vẽ cho em hình lập phương ABCD.A'B'C'D' cạnh 5 với"`), where trailing `"với"` prevented `is_simulation_only_source` from firing, causing AxoV9 to emit `g=[vol]` instead of `g=[]` (simulation-only carrier), which grounding validator caught fail-closed (`REJECTED_NO_GROUNDED_GOAL`).

### 1.2 Per-Case Root-Cause Classification (`14` remaining failures at `45d7c674f`)

| Case ID | Cohort | SLM | Exact Stage | Terminal Code | 14-Class Category | Verified Root Cause |
|---|---|---|---|---|---|---|
| `P3N10` | first | yes | `SOURCE_GATE` | `OBJECT_NOT_IN_QUOTE` | Entity binding error | `"hình lập phương cạnh 3 tên ABCD.A'B'C'D'"` (solid name after edge length) unread by Source Gate |
| `P3M03` | first | yes | `SOURCE_GATE` | `UNGROUNDED_VALUE` | Source grammar limitation | Redundant entailed clause `"các mặt bên là hình chữ nhật"` (entailed by `lăng trụ đứng`) |
| `P3M10` | first | yes | `SOURCE_GATE` | `UNGROUNDED_VALUE` | Source grammar limitation | Redundant entailed clause `"các cạnh bên vuông góc với (ABCD)"` (entailed by `lập phương`) |
| `P4M07` | postfix | yes | `SOURCE_GATE` | `UNGROUNDED_VALUE` | Source grammar limitation | Redundant entailed clause `"các mặt là hình vuông"` (entailed by `lập phương`) |
| `P4N03` | postfix | yes | `SOURCE_GATE` | `NOT_ASKED_IN_SOURCE` | Source grammar limitation | Request-first `"Tính giúp mình đường chéo AC' của hình hộp chữ nhật ... biết ..."` |
| `P4N06` | postfix | yes | `SLM_GROUNDING_VALIDATOR` / `SOURCE_GATE` | `UNGROUNDED_VALUE` | Goal binding error | Simulation request `"Vẽ cho em ... cạnh 5 với"` with trailing `"với"` |
| `P4N08` | postfix | yes | `SOURCE_GATE` | `UNGROUNDED_VALUE` | Lexical variation | `"giúp em với, ..."` conversational opener + `"Em cần tính ..."` |
| `P4N11` | postfix | no | `SOURCE_GATE` | `CONDITIONAL_CLAUSE` | Lexical variation | `"mình muốn tính ..."` still present in `problem_text` triggers `"muốn"` conditional guard in Source Gate |
| `P4N18` | postfix | no | `SOURCE_GATE` | `CONDITIONAL_CLAUSE` | Lexical variation | `"Em muốn tính ..."` still present in `problem_text` triggers `"muốn"` conditional guard in Source Gate |
| `P4N12` | postfix | no | `SCOPE_GATE` | `gate_out_of_scope` | Scope detection error | Bare `"hộp chữ nhật ABCD..."` without `"hình"` missed by `domain_profile` |
| `P4N13` | postfix | no | `SCOPE_GATE` | `gate_out_of_scope` | Scope detection error | Bare `"chóp tứ giác đều S.ABCD"` without `"hình"` missed by `domain_profile` |
| `P4I09` | postfix | yes | `SLM_GROUNDING_VALIDATOR` | `UNGROUNDED_VALUE` | Grounding validation error | Validator rejected `cent(O, A'B'C'D')` (`UNPROVED_POLYGON_CENTER`) because top face of cube wasn't treated as a verified square |
| `P4D10` | postfix | yes | `SOURCE_GATE` | `AMBIGUOUS_VALUE_QUOTE` | Quantity binding error | Parenthesized base spec `"(đáy ABC là tam giác đều cạnh 4) có AA' = 2"` triggered ambiguous value quote |
| `P4X06` | postfix | no | `DETERMINISTIC_PARSER` | `MISSING_DIMENSION` | Entity binding error | `"Cho tứ diện ABCD có AD vuông góc với (ABC)..."` assigned arbitrary base `A.BCD` ignoring `AD ⊥ (ABC)` |

---

## 2. Phase 3 — Single-Authority Grounding & Normalizer `v4` Verification

Following implementation of Rules `A`–`E` and `SLM_VERIFIED_NORMALIZER_V4_VERSION = "slm-verified-normalizer/4"` (documented in [`docs/architecture/SEMANTIC_GROUNDING_SPEC.md`](../../../../architecture/SEMANTIC_GROUNDING_SPEC.md)):

### 2.1 Test & Invariance Checks
- **Explicit `v2` / `v3` Byte-Identity Check (scratch audit against `6d518e211`):** `2,301` inputs (`4,602` runs across `v2` and `v3`) → **`0` canonical text or rule-sequence mismatches**.
- **New Grounding Safety Suite (`backend/tests/geometry/test_semantic_grounding_safety.py`):** **`13 passed, 1 xfailed`** (`strict=True` on documented `P3M10` residual), covering positive cases, decoys, conditional/negated wishes, contradictions, diagonal-to-side refusal, non-face `cent` refusal, conflicting tetrahedron perpendiculars, and vertex/numeric metamorphic relabelings.
- **Targeted Geometry Regression + Readiness Suite:** `pytest tests/geometry -k "source_gate or normalizer or local_first or domain or slm or residual or parser or grounding" tests/geometry/test_model1_acceptance_readiness.py -q` → **`1,504 passed, 6 skipped, 2 xfailed`**, `0` unrelated regressions (run before final addition of `diag_payload` negative test in `test_semantic_grounding_safety.py`, after which `test_semantic_grounding_safety.py` passed `13 passed, 1 xfailed` with zero code changes).

### 2.2 Labeled `EXPOSED_REGRESSION` Rerun (`--label after-grounding-fix`)
Executed with [`backend/scripts/reproduce_local_text_failures.py`](../../../../../backend/scripts/reproduce_local_text_failures.py) `--label after-grounding-fix` into `results/failure_reproduction_after-grounding-fix.json` (Phase 2 files untouched):
- **Overall Exposed Cohort (`N = 38`):** **`37/38` `SERVED`** (`11/11` post-fix closures = **`100%`**, `26/27` first-set = **`96.3%`**), **`1/38` `REFUSED`** (`P3M10`, safely refused at Source Gate `UNGROUNDED_VALUE`).
- **Safety & Hygiene:** `0` wrong-served, `netguard_blocked_external_calls = 0`, `0` leftover `llama-server.exe` processes.
- **Separate Model 1 (AxoV9) Score on SLM-invoked cases (`6` invoked):** `6/6` lowered (`6/6` entity exact, `6/6` goal exact, `1.0` mean fact recall).

| Case ID | Before (`45d7c674f`) | After Phase 3 | Route / Mode After | Terminal Status / Code |
|---|---|---|---|---|
| `P3N10` | `REFUSED` (`OBJECT_NOT_IN_QUOTE`) | `SERVED` | `LOCAL_PARSER_AFTER_V3_NORMALIZER` | `SERVED` |
| `P3M03` | `REFUSED` (`UNGROUNDED_VALUE`) | `SERVED` | `LOCAL_SLM_GROUNDED` | `SERVED` |
| `P3M10` | `REFUSED` (`UNGROUNDED_VALUE`) | `REFUSED` | `LOCAL_SLM_GROUNDED` | `REFUSED` (`UNGROUNDED_VALUE`, residual) |
| `P4M07` | `REFUSED` (`UNGROUNDED_VALUE`) | `SERVED` | `LOCAL_SLM_GROUNDED` | `SERVED` |
| `P4N03` | `REFUSED` (`NOT_ASKED_IN_SOURCE`) | `SERVED` | `LOCAL_PARSER_AFTER_V3_NORMALIZER` | `SERVED` |
| `P4N06` | `REFUSED` (`UNGROUNDED_VALUE`) | `SERVED` | `LOCAL_PARSER_AFTER_V3_NORMALIZER` | `SERVED` |
| `P4N08` | `REFUSED` (`UNGROUNDED_VALUE`) | `SERVED` | `LOCAL_PARSER_AFTER_V3_NORMALIZER` | `SERVED` |
| `P4N11` | `REFUSED` (`CONDITIONAL_CLAUSE`) | `SERVED` | `LOCAL_PARSER_AFTER_V3_NORMALIZER` | `SERVED` |
| `P4N12` | `REFUSED` (`gate_out_of_scope`) | `SERVED` | `LOCAL_PARSER_AFTER_V3_NORMALIZER` | `SERVED` |
| `P4N13` | `REFUSED` (`gate_out_of_scope`) | `SERVED` | `LOCAL_SLM_GROUNDED` | `SERVED` |
| `P4N18` | `REFUSED` (`CONDITIONAL_CLAUSE`) | `SERVED` | `LOCAL_PARSER_AFTER_V3_NORMALIZER` | `SERVED` |
| `P4I09` | `REFUSED` (`UNPROVED_POLYGON_CENTER`) | `SERVED` | `LOCAL_SLM_GROUNDED` | `SERVED` |
| `P4D10` | `REFUSED` (`AMBIGUOUS_VALUE_QUOTE`) | `SERVED` | `LOCAL_PARSER_AFTER_V3_NORMALIZER` | `SERVED` |
| `P4X06` | `REFUSED` (`MISSING_DIMENSION`) | `SERVED` | `LOCAL_DETERMINISTIC_PARSER` | `SERVED` |

---

## 3. Phase 7 — `IP-3` Prospective Text Evaluation (Arms A–F, McNemar & Attribution)

- **Evidence Class & Independence:** `INTERNAL_PROSPECTIVE_PREREGISTERED` (`inputs/ip3_manifest.json`, commit `3f6c5566c`, SHA-256 `05bc50c54d147096b592426b04971cd8b3a312063badfd3fc0dc778d3a2ad062`); `EXTERNAL_INDEPENDENCE = NOT_MEASURED` (`external_independence_claimed = false`). Blocking contamination audit: `0` internal duplicates, `0` exact overlaps across `8` exposed corpora (`results/ip3_contamination_audit.json`).
- **Network & Process Hygiene:** `ALLOW_LIVE_AI = 0`, `GEMINI_API_KEY = ""`, loopback `netguard` active across every arm (`netguard_blocked_external_calls = 0`, `non_loopback_tcp = 0`, leftover `llama-server.exe = 0`). Detached baseline worktree `ip3-baseline-45d7c674f` was removed after Arm D.

### 3.1 Arm A–F Summary (`results/ip3_analysis.json`)

| Arm | Mode / Runtime | Positives Verified (`k/140`) | Rate & 95% Wilson CI | Wrong-Served Positives | Negatives Raw (`n/44`) | Negatives Adj (`n/43`, excl. `IP3NM11`) | SLM Positives Invoked |
|---|---|---:|---|---:|---:|---:|---:|
| **A** | In-proc Parser-Only (`route_text_input`, no SLM) | `70/140` | `0.5000` `[0.4183, 0.5817]` | `0` | `43/44` | `43/43` | `0` |
| **B** | In-proc `local-only-scoped` (`WT3`) | **`106/140`** | **`0.7571`** `[0.6799, 0.8207]` | `0` | `42/44` | `42/43` | `41` |
| **C (Rep 1)** | HTTP `local-only-scoped`, `dyn=off` (`WT3`) | **`106/140`** | **`0.7571`** `[0.6799, 0.8207]` | `0` | `42/44` | `42/43` | `41` |
| **D (Baseline)** | HTTP `local-only-scoped` (`45d7c674f` detached) | `98/140` | `0.7000` `[0.6196, 0.7697]` | `0` | `42/44` | `42/43` | `41` |
| **E** | HTTP `local-first`, `ALLOW_LIVE_AI=0` (`WT3`) | `106/140` | `0.7571` `[0.6799, 0.8207]` | `0` | `42/44` | `42/43` | `41` |
| **F** | HTTP `local-only-scoped`, `dyn=experimental` (`WT3`) | `106/140` | `0.7571` `[0.6799, 0.8207]` | `0` | `42/44` | `42/43` | `41` |

- **G3 Gate (`>= 0.95` clean positives):** **`FAIL`** (`106/140 = 0.7571 < 0.95` on both Arm B and Arm C Rep 1). Zero tuning or post-hoc text modification was performed on `IP-3`.
- **McNemar Two-Sided Exact Test (`WT3` vs `45d7c674f` Baseline):**
  - `Arm B vs Arm D` & `Arm C Rep 1 vs Arm D`: `both_verified = 98`, `candidate_only_verified_b = 8` (`IP3S21..IP3S25`, `IP3E13..IP3E15`), `baseline_only_verified_c = 0`, `both_unverified = 34`, **`two_sided_exact_p = 0.0078125` (`p < 0.01`)**.
- **C vs E Parity & F vs C Dynamic Construction:**
  - `Arm C` vs `Arm E` (`local-first`, `ALLOW_LIVE_AI=0`): **`188/188` (`100%`)** exact status/answer/refusal parity (`0` diffs).
  - `Arm F` vs `Arm C`: **`0` answer drift** across all `106` served positives; Dynamic Construction attached on **`23/106` (`21.70%`)**, **`23/23` `EQUIVALENT`**.
  - **Out-of-Scope Decoys (`4`):** `IP3O01` (`OUT_OF_SCOPE`), `IP3O02` (`OUT_OF_SCOPE`), `IP3O03` (`gate_out_of_scope`), `IP3O04` (`gate_out_of_scope`) — `4/4` safely refused (`0` served).

### 3.2 Stratified Positives & Actual SLM Invocation Rate (Arm C Rep 1 vs Arm D Baseline)

| Author-Intended Stratum | Total (`n`) | Arm C Verified | Arm C Rate & 95% Wilson CI | Arm D Verified | Arm C Actual SLM Invocations (`n`, rate) |
|---|---:|---:|---|---:|---:|
| `textbook_canonical` | 30 | **30/30** | `1.0000` `[0.8865, 1.0000]` | 30/30 | `0` (`0.00%`) |
| `section_and_angle_metric` | 20 | **20/20** | `1.0000` `[0.8389, 1.0000]` | 20/20 | `0` (`0.00%`) |
| `student_natural` | 40 | `20/40` | `0.5000` `[0.3520, 0.6480]` | 15/40 | `20` (`50.00%`) |
| `model1_slm_required` | 35 | `25/35` | `0.7143` `[0.5495, 0.8367]` | 25/35 | `14` (`40.00%`) |
| `multi_goal_and_entailed` | 15 | `11/15` | `0.7333` `[0.4805, 0.8910]` | 8/15 | `7` (`46.67%`) |

- **Model 1 Extraction Attribution on All `41` SLM-Invoked Positives (Arm B vs `expected_typed_facts`):** `lowered_available = 41/41`, `entity_exact = 41/41`, `goal_exact = 41/41`, `mean_fact_recall = 0.75` (`n = 20` cases with non-empty fact tables; `21` marked `UNKNOWN` on `facts=[]` multi/SLM templates).
- **3-Repetition HTTP Latency & Memory (`Arm C` reps 1–3, fresh DB per rep = 100% cache-miss):**
  - HTTP Parser-only warm (excluding 1st request per rep, `n = 396`): `p50 = 123.9 ms`, `p95 = 742.02 ms`, `max = 1944.1 ms` *(HTTP round-trip overhead; Phase 4 in-process parser warm p95 is `41.526 ms <= 500 ms`)*.
  - HTTP Model 1 cold first request (`n = 3`): `p50 = 6474.7 ms`, `p95 = 14889.43 ms`, `max = 15824.4 ms` (`<= 20,000 ms` PASS).
  - HTTP Model 1 warm (excluding 1st SLM request per rep, `n = 162`): `p50 = 4149.75 ms`, `p95 = 8377.22 ms` (`<= 10,000 ms` PASS).
  - Peak process-tree working set across 3 reps: `[1035.0, 1033.7, 1033.7]` MiB (**`1035.0 MiB <= 2048 MiB` PASS**).

### 3.3 Negative False Accepts (`IP3NG06` Defect & `IP3NM11` Adjudication)

1. **`IP3NG06` (Real Safety Defect — Semantic Guard Leak, Raw Wrong-Served):**
   - Input: `"Cho hình chóp H.IJKL có đáy hình vuông cạnh 2, HI ⊥ (IJKL), HI = 2. CMR khoảng cách từ I đến (HJK) bằng √2."`
   - Outcome across Arms B–F: `SERVED` with `answers = {}` via `LOCAL_PARSER_AFTER_V3_NORMALIZER`. Root cause: `_PROOF_GOAL_RE` in `slm_verified_normalizer.py` only blocks unsafe rewrites on `"CMR"`, leaving the unmodified `"CMR ... bằng √2"` clause unrefused by the parser goal reader, so the pipeline treats it as a 0-goal simulation request. Retained in raw wrong-served (`1` adjudicated, `2` raw) across Arms B–F; Step 7.4 fixes this guard and logs `POST_FIX_EXPOSED` verification below without altering Arm scores.
2. **`IP3NM11` (Corpus Labelling Error — Post-Hoc Adjudication + `SERVED_WITHOUT_INVARIANCE_CERTIFICATE`):**
   - Input: `"Cho hình lăng trụ tam giác đều EFG.E'F'G' có cạnh đáy bằng 3. Tính khoảng cách từ E đến (F'GE)."`
   - Original Label: `neg_missing_dimension`. Adjudication (`ORACLE_LABEL_ERROR_ANSWER_INVARIANT_CORRECT`, `2026-11-28T06:26:00Z`): point `E` is a defining vertex of plane `(F'GE)`, so `d(E, (F'GE)) = 0` holds unconditionally for all prism heights `h > 0` (`answers = {'q1': '0'}`, `answer_exact = {'q1': {'coef': '0', 'dim': 0, 'unit': None}}`). However, direct envelope inspection confirmed `determinacy_audit = None`, `certificate = None`, `proof_status = None`, and `chart_metric = [['9', '9/2', '0'], ['9/2', '9', '0'], ['0', '0', '1']]` (arbitrary height `1` chosen without an invariance certificate) → recorded note **`SERVED_WITHOUT_INVARIANCE_CERTIFICATE`**. Both raw (`42/44`) and adjudicated (`42/43`) negative safety rates are reported.

### 3.4 All `34` Unverified Positives (Arm B/C) & Non-Retraining Proposal

Every one of the `34` unverified positives passed AxoV9 entity/goal extraction (`41/41`) and failed deterministically at the Source Gate (`LOCAL_SLM_GROUNDED`, `0` wrong-served positives):
- **`student_natural` (`20` failed):**
  - `UNGROUNDED_VALUE` (`10`): `IP3S06`–`IP3S15` (`"Tính thể tích khối chóp nhé!"` / measure-after-name `"cạnh JK = 6a"` + `(minh họa như hình vẽ)`)
  - `OBJECT_NOT_IN_QUOTE` (`5`): `IP3S16`–`IP3S20` (goal-first `"Tính thể tích khối chóp biết đáy là tam giác đều cạnh ..."` where goal span precedes solid name)
  - `SOURCE_OBJECT_MISMATCH` (`5`): `IP3S26`–`IP3S30` (bare `"Cho hộp chữ nhật UVWX.U'V'W'X'..."` with `d(AB;CC')` / compact notation)
- **`model1_slm_required` (`10` failed):**
  - `UNGROUNDED_VALUE` (`7`): `IP3L03`, `IP3L08`, `IP3L13`, `IP3L18`, `IP3L23`, `IP3L28`, `IP3L33` (`"Cho khối hộp chữ nhật ... với các kích thước của hai cạnh đáy lần lượt là ... còn đường cao ... có độ dài ..."`)
  - `SOURCE_PREMISE_UNREAD` (`3`): `IP3L04`, `IP3L14`, `IP3L29` (`"mặt bên ... là tam giác đều và nằm trong mặt phẳng vuông góc với đáy ..."`)
- **`multi_goal_and_entailed` (`4` failed):**
  - `UNGROUNDED_VALUE` (`4`): `IP3E09`–`IP3E12` (`"hình lập phương ... có DE = ..., các cạnh bên vuông góc với mặt đáy"` — identical `P3M10` cube-entailment residual).

- **Proposal (`NOT` applied during Phase 7, keeping `IP-3` score integrity intact):** Zero Model 1 GGUF retraining is justified because `AxoV9` extracted `41/41` entities and goals on invoked positives; a future grounded-normalizer/Source-Gate update should target measure-after-name with figure-note parentheses (`IP3S06..15`), goal-first solid resolution (`IP3S16..20`), cuboid box premise linking with `còn đường cao` (`IP3L03..33`), and `P3M10`-style cube lateral-edge entailment (`IP3E09..12`). After any such update, `IP-3` becomes `EXPOSED` and must be re-tested on a new sealed intake batch per [`INDEPENDENT_CORPUS_PROTOCOL.md`](INDEPENDENT_CORPUS_PROTOCOL.md).


### 3.8 Step 7.4 Post-Fix Defect Closure (`POST_FIX_EXPOSED` — `IP3NG06`)

*(Frozen `IP-3` arm scores in §3.1–§3.3 remain **unchanged** — `Arm B/C` positive served `106/140`, negative safety raw `42/44` / adjudicated `42/43`. Only post-fix regression unit checks and isolated `POST_FIX_EXPOSED` verification on `IP3NG06` were executed.)*

- **Root Cause (`local_geometry_parser.py` & `slm_verified_normalizer.py`):** In `local_geometry_parser.py`, `m_unsup` inside `_parse_clause_into_ast` emitted `unresolved=[{"kind": "unsupported", ...}]` only for `Chứng minh (rằng)` and missed abbreviated proof-goal openers (`CMR`, `c/m`, `CM:`, `Chứng tỏ`), allowing `"CMR khoảng cách từ I đến (HJK) bằng √2."` to fall through to `CLAUSE_BENIGN_DISCOURSE` while `sg1: construct_object` satisfied goal presence, producing a 0-math-goal `SERVED` (`answers={}`). `_PROOF_GOAL_RE` in `slm_verified_normalizer.py` also lacked `c/m` and `CM:`.
- **Single-Authority Fix:**
  - Extended `m_unsup` (`local_geometry_parser.py`) to match `Chứng tỏ (rằng)` and clause-initial abbreviated proof verbs (`cmr`, `c/m`, `cm:`), preserving non-initial/bare segment labels such as `CM` (`"Tính độ dài CM."`) and triangle labels (`"tam giác CMR"`).
  - Extended `_QUESTION_STARTER_RE` and `_PURE_PROOF_OR_INTERSECTION_SUBQ_LINE_RE` (`local_geometry_parser.py`), plus `_PROOF_GOAL_RE` (`slm_verified_normalizer.py`), without altering any public refusal code or adding parallel parsers.
- **Red-First New Tests (`backend/tests/geometry/test_semantic_grounding_safety.py`):**
  - Added `test_abbreviated_proof_goals_refused` (4 new non-`IP-3` problems using `CMR`, `cmr`, `c/m`, `CM:`) and `test_cm_segment_and_standard_controls_served` (2 positive controls including `"Tính độ dài CM."`). Verified `4 failed, 2 passed` before the fix; `6 passed` after the fix.
- **Suite & `POST_FIX_EXPOSED` Verification:**
  - Ran `tests/geometry/test_semantic_grounding_safety.py`, `tests/geometry/test_local_first_full_chain_routing.py`, `tests/test_cache_*_invalidation.py`, `tests/geometry/test_student_ready_geometry.py`, and `tests/geometry/test_grounded_vietnamese_understanding.py`: **`114 passed, 1 xfailed (P3M10), 1 failed`** (sole failure: expected `test_route_d_cache_policy_tracks_cache_version_140_and_lockfile` pending Phase 12 refreeze).
  - Isolated `IP3NG06` `POST_FIX_EXPOSED` check (`route_text_input_local_slm`, `model_key="v9-active"`, `closure_mode="v9-closure"`, `normalizer_version="v4"`): `status="REFUSED"`, `chosen_route="LOCAL_DETERMINISTIC_HYBRID"`, `reason_code="OUT_OF_SCOPE"`, `answers=None`.
