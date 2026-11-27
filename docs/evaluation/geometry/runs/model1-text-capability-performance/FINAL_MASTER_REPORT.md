# AXO SESSION 1 — Model 1 Text Capability, Semantic Grounding & Performance Engineering (`FINAL_MASTER_REPORT`)

**Run ID:** `model1-text-capability-performance`  
**Date:** 2026-11-22  
**Branch:** `feat/model1-text-capability-performance` (worktree `.superpowers/worktrees/model1-text-capability-performance`)  
**Baseline `main` / `origin/main` SHA:** `08b40cc3cff9c2a66adec60dfa0b5b3808f82a62` (Candidate 158, `CACHE_VERSION = 158`, `HYBRID_ROUTE_MODE = live` default)  
**Model 1 Weights:** `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (`396,704,736` B, SHA-256 `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35`) — **UNMODIFIED (`RETAIN_AXOV9_NO_FINETUNE_NEEDED`)**  
**Runtime Pins:** `llama.cpp b12470` — Windows x64 (`fc833716...`) & Linux Ubuntu x64 (`84a3de67...`, `23,536,192` B)  
**Session 1 Tree Identity (127 measured files):** `b14b7a1f57ccecdf52a21ea1a256de7287dbc02e513198a0f7eeeaa108c13d4a` (`EVALUATION_CANDIDATE.json` preserved untouched at `7bd85b6e...`)  
**Model 1 Semantic Fingerprint:** `f4b41f69dd324176eca42ed15c065316f08ac436c80af347dfb88b8561fe5bd9`  
**External AI / Network Calls in Session 1:** `0` (`ALLOW_LIVE_AI = 0`)

---

## 1. Executive Verdicts (Honest Separation)

| Gate / Claim | Verdict | Basis |
|---|---|---|
| **Holdout-7 Exposed Diagnostic & Regression** | **IMPROVED (`46/58 -> 57/58`, Isolated SLM `25/58 -> 56/58`, `0` wrong-served, `22/22` neg safe)** | Exposed regression set ONLY — NOT blind acceptance |
| **Fresh 30-Case Internal Generalization (`0/1,499` overlaps)** | **`20/20` E2E (`100%`), `17/20` Isolated SLM (`85%`), `10/10` neg safe, `0` wrong-served** | `INTERNAL_IMPLEMENTER_AUTHORED_GENERALIZATION_ONLY` |
| **`PROSPECTIVE_ACCEPTANCE`** | **`NOT_MEASURED`** | No independent teacher/external prospective set supplied in Session 1 |
| **`EXTERNAL_INDEPENDENCE`** | **`NOT_MEASURED`** | Internal implementer-authored generalization cases only |
| **`LOCAL_TEXT_MODEL1_VERIFIED`** | **`false`** (pending independent blind prospective acceptance) | Do NOT claim blind acceptance PASS from exposed or self-authored sets |
| **`FULL_GEMINI_ROLE_REPLACEMENT_VERIFIED`** | **`false`** | Production default remains `HYBRID_ROUTE_MODE = live` |
| **Mathematical & Grounding Safety** | **`PASS (0 wrong-served, 0 fabricated values, 0 unsupported relations, 100% oracle valid)`** | Verified via independent `scene_oracle.py`; Source Gate untouched |
| **Fine-Tuning Decision** | **`RETAIN_AXOV9_NO_FINETUNE_NEEDED`** | Isolated `AxoV9` jumped `+31` cases (`43.10% -> 96.55%`) on untouched weights |
| **Rust Rewrite Decision** | **`RUST_NOT_JUSTIFIED`** | `~98.8%` of SLM latency is already C++ `llama.cpp`; det E2E is `~23–35 ms` |
| **Shared Contract Boundary Compliance** | **`100% COMPLIANT (0 shared-contract diffs, 0 Session 2 diffs)`** | 3 deferred proposals documented in `SHARED_CONTRACT_CHANGE_PROPOSAL.md` |

---

## 2. Root-Cause Findings & Capability Recovery (`MODEL1_FAILURE_ROOT_CAUSE_REPORT.md`)

Stage-level live tracing of all 33 Holdout-7 baseline failures + 7 discriminating hypothesis tests proved that **32 of 33 failures** were deterministic pre-SLM, GBNF decoding, span-alignment, or lowering bugs inside Session 1's owned files — NOT an `AxoV9` capacity wall and NOT an over-strict `Source Gate`:

1. **`VN09_CAPITALIZE_SPLIT_GOALS` + `split_into_Sentences` orphan `"Tính"` bug (9 cases):** Uppercase goal nouns (`"Tính Khoảng cách..."`) split off orphan clause `(1, "Tính")`. Fixed in `slm_verified_normalizer.py` & `local_geometry_parser.py`.
2. **Dense comma-separated predicate cramming (`14` cases):** `_DENSE_BASE_PERP_RE` only split on `\s+và\s+` and missed `..., SA ⊥ ...` / `..., SA vuông góc ...`. Added `extended_split=True` in `local_slm_extractor.py` (strictly active for real `LocalSlmRuntime` in `v9` mode).
3. **Math-goal GBNF `root_unres` greedy trap (`5` cases):** Aligned `v9` math-goal GBNF with `/11`'s `SIM_ONLY_UNRESOLVED_WITHOUT_FACTS = True` so `u` is only admissible with `r:[], g:[]`, eliminating premature `u: missing/ambig` after valid facts.
4. **Lowering, grounding & soundness bugs (`6` cases):**
   - Fixed **cube-diagonal soundness bug** (`C10` class): `cube_expansion` no longer fabricates cube edge `side = d` when `đường chéo = d` is stated.
   - Fixed regular pyramid `đường cao` lowering (`T16` class: emits `height` instead of lateral edge `SA`).
   - Fixed right-prism `"cạnh bên"` `AA'` anchor (`G09` class), 2-point distance `seg PQ` synthesis (`G11` class), and compound `"xác định và tính góc"` non-splitting (`G13` class).
   - Fixed diacritic-free SLM `norm_text != canonical_payload["problem_text"]` mismatch (`C04` class: `REPLAY_SOURCE_IDENTITY_MISMATCH`) with composable `char_orig_map` span mapping (`canonical_text -> norm_mapped -> norm_raw`).
5. **General Vietnamese NLU & colloquial phrasing (`11` cases):** Added Layer-1 verified, polarity-guarded, unique-solid-guarded `v3` rules for colloquial openers/tails, unique-solid anaphora (`thể tích của nó`, `xem hình 3D của nó`), `"đáy chữ nhật"`, 3-vertex `"đáy ABC vuông tại B"`, `"đáy (ABC)"`, `"vuông góc đôi một"`, `"Cho biết SEG ="`, non-conditional `"thì ... bằng bao nhiêu?"`, modal question-first, embedded simulation requests, and controlled 1-1 diacritic-free projection (`VN00`) + ASCII `_declared_solids`.
6. **Genuine downstream/shared gaps NOT hacked:** `Holdout-7 C10` (Exact Kernel lacks cube-from-space-diagonal derivation) and `/20` live Gemini `L4`/`L5` (`TransportExtractor._normalize_transport_payload`) are documented in `SHARED_CONTRACT_CHANGE_PROPOSAL.md`.

---

## 3. 4-Arm Routing & Capability Ablation (`PARSER_SLM_ROUTING_ABLATION.json`)

### 3.1 Holdout-7 Exposed Diagnostic & Regression (`58 pos + 22 neg`, Real `AxoV9`, `scene_oracle.py`)

| Arm / Metric | Baseline `/19` (C158) | Session 1 After | Delta |
|---|---|---|---|
| **Arm 1: Parser-Only** | — (`43/44` stratum) | `42/58 (72.41%)` · `0` wrong · `22/22` neg | Deterministic raw baseline |
| **Arm 2: Normalizer `v3` + Parser (0 SLM)** | `43/58 (74.14%)` | **`55/58 (94.83%)`** · `0` wrong · `22/22` neg | **`+12` cases (`+20.69 pp`)** |
| **Arm 3: Isolated SLM `AxoV9` (`allow_parser_reconcile=False`)** | `25/58 (43.10%)` | **`56/58 (96.55%)`** · `0` wrong · `22/22` neg (`[0.8827, 0.9905]`) | **`+31` cases (`+53.45 pp`)** |
| **Arm 4: Full Local Pipeline (`Det -> v3 -> Det -> SLM`)** | `46/58 (79.31%)` | **`57/58 (98.28%)`** · `0` wrong · `22/22` neg (`[0.9086, 0.9970]`) | **`+11` cases (`+18.97 pp`)** |
| `learner_colloquial` (E2E) | `1/10 (10.0%)` | **`9/10 (90.0%)`** (only `C10` Kernel gap) | **`+80.0 pp`** |
| `teacher_wording` (E2E) | `12/15 (80.0%)` | **`15/15 (100.0%)`** | **`+20.0 pp`** |
| `exam_wording` / `textbook_canonical` (E2E) | `16/16` / `17/17` | **`16/16` / `17/17`** | `0` regressions |
| Uncompleted E2E / Isolated SLM IDs | 12 E2E / 33 SLM | **`['C10']`** E2E / **`['T11', 'C10']`** SLM | — |

### 3.2 Fresh 30-Case Internal Generalization (`INTERNAL_IMPLEMENTER_AUTHORED_GENERALIZATION_ONLY`)
- **Overlap Check:** `0` exact overlaps across `149` prior manifest files (`1,499` unique normalized texts).
- **Arm 1 (Parser-Only):** `11/20 (55.0%)` pos · `0` wrong · `10/10` neg safe.
- **Arm 2 (Normalizer `v3` + Parser):** **`20/20 (100.0%)`** pos · `0` wrong · `10/10` neg safe.
- **Arm 3 (Isolated SLM `AxoV9`):** **`17/20 (85.0%)`** pos (`S1G03, S1G04, S1G11`) · `0` wrong · `10/10` neg safe.
- **Arm 4 (Full Local Pipeline):** **`20/20 (100.0%)`** pos · `0` wrong · `10/10` neg safe.

---

## 4. Performance, Runtime Reliability & Cache Fingerprint (`MODEL1_PERFORMANCE_PROFILE.json`, `RUNTIME_RELIABILITY_REPORT.md`)

- **Before vs After (Intel i5-11400H `6C/12T`, `ALLOW_LIVE_AI = 0`, uncontended):**
  - Cold start SLM: `7,099.73 -> 6,872.34 ms` (`-3.2%`), combined RSS `964.55 -> 965.66 MiB` (`< 1 GiB`).
  - Deterministic uncached E2E `p50/p95`: `34.52 / 46.70 -> 35.22 / 52.70 ms`; cached `22.98 / 31.05 -> 22.79 / 24.09 ms` (`-22.4%` p95).
  - Warm uncached SLM `p50/p95` (`6T`): `3,038.14 / 4,197.21 -> 2,803.38 / 3,695.84 ms` (`-7.7%` p50, **`-11.9%` p95**, `38.45 -> 41.28 tok/s`).
  - Concurrent 4 SLM probe: `12,193.81 -> 10,651.55 ms`, throughput `19.68 -> 22.53 req/min` (`+14.5%`).
  - Thread sweep (`AxoV9`): `4T = 2,995.81 ms` (`37.89 tok/s`), `6T = 2,867.73 ms` (`41.08 tok/s`), `8T = 2,582.02 ms` (`43.48 tok/s`, opt-in via `LOCAL_SLM_THREADS=8`).
  - Holdout-7 SLM escalations reduced **`15 -> 3`** (`-80%`), serving 12 recovered cases in `~23 ms` instead of `~4,000 ms` (`~140x` faster).
- **Linux & Multi-Worker Reliability:** Pinned official Linux Ubuntu x64 `llama.cpp b12470` (`llama-b12470-bin-ubuntu-x64.tar.gz`, `23,536,192` B, SHA-256 `84a3de67...`), traversal/symlink-safe `.tar.gz` extraction + `chmod +x`, Linux `/proc/<pid>/status` RSS parser, strict checksum verification on `LOCAL_SLM_MODEL_PATH`/`LOCAL_SLM_MODEL_BACKUP_DIR`/`LOCAL_SLM_MODEL_MIRROR_URLS`, `LOCAL_SLM_SERVER_BIN` override, PID+TID atomic temp files & logs, fixed latent `log_path` crash-log `NameError`, `health_check()`, deadline-aware semaphore acquisition (`504 LOCAL_SLM_TIMEOUT`), and end-to-end `LOCAL_ROUTE_DEADLINE_S`.
- **Semantic Cache Fingerprint:** Added `compute_model1_semantic_fingerprint()` (`f4b41f69...`) and bound it into all Model 1 local caches and diagnostics without touching shared `runtime_identity.py` / `cache_identity.lock.json` / `CACHE_VERSION`.

---

## 5. Verification Results & Modified Files

### 5.1 Verification Receipts (`ALLOW_LIVE_AI = 0`, Commit 1 `b12db53968b05d7bbb918dac3f9292cca9ae3f4a`)

| Check / Gate | Result | Details |
|---|---|---|
| **Targeted 15-Suite Bundle** | **`606 passed, 0 failed` (`63.24s`)** | Docs IA (all 24 invariants + 18 fault injections), Publication Safety, Model 1 Replacement Audit, Cache Identity, Session 1 Recovery (`48/48`), 6 Source Gate suites, TypedFactNext Extraction/Repairs, Local-Only & Network Isolation, Hybrid Preview Fixtures |
| **Fresh Full T3 — Backend `pytest`** | **`15,220 passed`, `0` functional regressions, `13` expected freeze/dirty-tree guards (`953.13s`)** | `8 skipped, 9 deselected, 12 xfailed`; **12** failures are expected `EVALUATION_CANDIDATE.json` freeze-lock drift checks (`7bd85b6e... -> b14b7a1f...`, intentionally unfrozen pending Owner coordinated freeze with Session 2); **1** (`test_cat16`) asserted clean `git status` pre-commit and **PASSED (`1 passed in 1.85s`)** immediately after Commit 1 `b12db5396` |
| **Fresh Full T3 — Frontend `vitest`** | **`189 files / 2,302 tests PASSED`, `0` failed (`103.7s`)** | Zero frontend regressions |
| **Fresh Full T3 — Typecheck + Build** | **`PASS` (`18.4s`)** | Production frontend bundle green |
| **Fresh Full T3 — Thesis Demo & Crash Surface** | **`5/5 + 1/1 PASS` (`0.6s`) · `6/6 PASS, 0 unexpected 500s` (`0.3s`)** | Full T3 raw log SHA-256: `94dc0ceb639b74461284c3b5ec3b299d0055ea65a5b137e5440aedcba10a4442` (`1,079.9s` total) |
| **Historical Freeze Integrity (`--verify-historical`)** | **`PASS`** | Commit `4978ac01f`, 127 files `7bd85b6e2c8719e4...`, `git_head_provenance=True` |
| **Publication Safety (`--range 08b40cc3c..b12db5396`)** | **`PASS` (`violations=0, pending_exception=0`)** | Also re-verified across full branch range after Commit 2 |

### 5.2 Branch Commits & Session 1 Owned Files Modified / Added
- **Commit 1 (`b12db53968b05d7bbb918dac3f9292cca9ae3f4a`):** `feat(model1): recover Vietnamese NLU, span grounding, SLM lowering & runtime reliability` (7 owned `backend/app/ai/*.py` modules + `backend/tests/geometry/test_model1_session1_recovery.py`)
- **Commit 2:** `docs(eval): add Session 1 Model 1 deliverables and canonical docs updates` (all 12 run artifacts + 5 canonical docs)
- `backend/app/ai/compositional_clause_analysis.py`
- `backend/app/ai/slm_verified_normalizer.py`
- `backend/app/ai/local_geometry_parser.py`
- `backend/app/ai/local_slm_extractor.py`
- `backend/app/ai/local_slm_runtime.py`
- `backend/app/ai/adaptive_input_router.py`
- `backend/app/ai/hybrid_offline.py`
- `backend/tests/geometry/test_model1_session1_recovery.py` *(new — 48 tests covering NLU recovery, paired adversarial negatives, grounding soundness, Linux runtime, checksum backup, deadlines & semantic fingerprint)*
- `docs/evaluation/geometry/runs/model1-text-capability-performance/*` *(all 10 deliverables + `inputs/generalization_internal_manifest.json` + `run.json`)*
- Canonical docs: `docs/CURRENT_STATE.md`, `docs/AI_CONTEXT_BUNDLE.md`, `docs/OPEN_ISSUES.md`, `docs/CODE_INDEX.md`, `docs/EVIDENCE_INDEX.md`

---

## 6. Remaining Limitations & Owner Decisions Required

1. **Independent External Prospective Acceptance (`PROSPECTIVE_ACCEPTANCE = NOT_MEASURED`, `EXTERNAL_INDEPENDENCE = NOT_MEASURED`):** Owner must supply an unexposed teacher/student Vietnamese text dataset before any decision to set `LOCAL_TEXT_MODEL1_VERIFIED = true` or change `HYBRID_ROUTE_MODE` away from `"live"`.
2. **Physical Linux Container & Low-End Hardware Validation (`NOT_MEASURED`):** Run Linux `python:3.12-slim` smoke test with pinned `llama-b12470-bin-ubuntu-x64.tar.gz` and host `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` on internal backup/mirror storage (`LOCAL_SLM_MODEL_BACKUP_DIR` / `LOCAL_SLM_MODEL_MIRROR_URLS`).
3. **Coordinated Shared Contract Wave (`SHARED_CONTRACT_CHANGE_PROPOSAL.md`):**
   - **P1:** Wire `compute_model1_semantic_fingerprint()` into `backend/app/runtime_identity.py`, bump `CACHE_VERSION`, refresh `backend/cache_identity.lock.json`, and re-freeze `EVALUATION_CANDIDATE.json` once Session 1 + Session 2 coordinate merge order.
   - **P2:** Approve Stage A pre-normalize wire hook + 2-call live Gemini capture to diagnose & fix shared `L4`/`L5` `INVALID_TYPED_FACT_NEXT`.
   - **P3:** Schedule cube-from-diagonal (`C10`) Exact Kernel/Planner derivation with Session 2.
4. **No merge, no push, no PR** performed by Session 1 per governance rules.
