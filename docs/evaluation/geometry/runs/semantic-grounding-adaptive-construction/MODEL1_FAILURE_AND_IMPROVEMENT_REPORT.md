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
