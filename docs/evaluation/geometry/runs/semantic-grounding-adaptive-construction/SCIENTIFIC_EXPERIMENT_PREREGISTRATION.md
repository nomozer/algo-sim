# SCIENTIFIC EXPERIMENT PREREGISTRATION (`semantic-grounding-adaptive-construction`)

- **Worktree / Branch:** WT3 (`feat/axo-coordinated-hybrid-integration`), forked from `45d7c674f`.
- **Current Head Before Corpus Generation / Model 2 Training:** `0301067d6` (Phases 1–5 committed; zero `IP-3` or `test3` cases generated; zero Model 2 V4/MLP/Policy+Value models trained or evaluated).
- **External Provider Policy:** `ALLOW_LIVE_AI = 0`, `GEMINI_API_KEY = ""`, loopback-only `netguard` active for all live-model executions; `TIER_G = NOT_MEASURED`.
- **Defaults Locked Pending Phase 11 Owner Decision:** `HYBRID_ROUTE_MODE=live`, `ALLOW_LIVE_AI=0`, `AXO_DYNAMIC_CONSTRUCTION_MODE=off`, `AXO_MODEL2_ADVISOR_MODE=off`, `CACHE_VERSION=160`.

---

## PART I — Text Grounding & Local-First Benchmark (`internal-prospective-3` / `IP-3`)

### 1.1 Provenance & Contamination Rules
- **Evidence Class:** `INTERNAL_PROSPECTIVE_PREREGISTERED` (`external_independence = NOT_MEASURED`, `external_independence_claimed = false`). Authored deterministically after Phases 3–5 commits and committed here **before** running any evaluation arm.
- **Independent Oracle & Extraction Ground Truth:** Every problem carries hand-authored `expected_typed_facts` (solid, entities, premises, goals derived solely from Vietnamese problem prose, never from parser/Model-1 outputs) plus exact rational/radical symbolic oracle (`answers_exact`).
- **Contamination Audit (Mandatory Blocking Check):** Zero exact matches (`normalized_text`) and audit of near-duplicate templates against all exposed internal corpora (`prospective_manifest.json`, `postfix_confirmation_manifest.json`, `SLM_V7_HOLDOUT_MANIFEST.json`, `SLM_NEW_HOLDOUT_MANIFEST.json`, `independent_slm_holdout_manifest.json`, `PERMISSIBLE_UNSEEN_CORPUS_MANIFEST.json`, `V12_ACCEPTANCE_MANIFEST.json`, `holdout-4/5/6/7`, `reproduce_local_text_failures.py`).

### 1.2 Stratified Corpus Composition (`188` cases total)
| Stratum / Role | Count | Counted in G3 Positives | Description & Target Phenomenon |
|---|---:|:---:|---|
| `textbook_canonical` | 30 | Yes | Pyramids, prisms, cubes, cuboids, regular/right tetrahedra & faces |
| `student_natural` | 40 | Yes | Colloquial openers/tails (`giúp/nhỉ/với`), measure-after-name (`cạnh AB = 2a`), implicit base/cube, comma-joined facts, ASCII/short forms |
| `model1_slm_required` | 35 | Yes | Phrasings deliberately outside deterministic parser grammar requiring `AxoV9` (`LOCAL_SLM_GROUNDED`) |
| `section_and_angle_metric` | 20 | Yes | Dihedral (`ang_pp`), line-plane (`ang_lp`), line-line (`ang_ll`), section area, point-plane & skew-line distances |
| `multi_goal_and_entailed` | 15 | Yes | Multi-goal queries & redundant entailed clauses consistent with explicit dimensions |
| **Total In-Scope Positives** | **140** | — | Denominator for `G3` (`>= 140` requirement met) |
| `neg_missing_dimension` | 12 | No | Underdetermined lengths/heights/positions (`MISSING_DIMENSION` / `UNDERDETERMINED_POINT`) |
| `neg_contradictory_degenerate` | 10 | No | Triangle inequality failure, non-positive edge, impossible perpendiculars (`INCONSISTENT_FACTS` / `DEGENERATE_*`) |
| `neg_semantic_guards` | 12 | No | Conditionals (`Nếu...thì`), negations (`không vuông góc`), yes/no, proof goals (`CMR`) |
| `neg_ambig_typo_injection` | 10 | No | Non-regular lateral edge (`cạnh bên`), ambiguous display metric, diacritic typo traps, prompt injections |
| **Total Negatives / Mutations** | **44** | — | Target: `44/44` refused (`0` false-SERVED) |
| `out_of_scope_decoys` | 4 | No | Curved/non-polyhedral or out-of-domain prompts (`GATE_OUT_OF_SCOPE`; excluded from G3, reported separately) |

### 1.3 Evaluation Arms (`A–F`)
- **Arm A (Parser-Only Candidate):** `route_text_input(text, allow_live_ai=False)` at WT3 HEAD — isolates deterministic parser vs AxoV9 contribution.
- **Arm B (In-Process Local-Only Candidate):** `prepare_local_slm_v9_hybrid(text, mode_tag="local-only-scoped").run()` under `netguard`.
- **Arm C (HTTP `/api/analyze` `local-only-scoped` Candidate):** Live ASGI/uvicorn HTTP server (`HYBRID_ROUTE_MODE=local-only-scoped`, `ALLOW_LIVE_AI=0`, `netguard`) across `IP-3` + 3 quiet latency repetitions.
- **Arm D (Detached Baseline `45d7c674f`):** Clean detached git worktree at `45d7c674f` under `local-only-scoped` (`ALLOW_LIVE_AI=0`, `netguard`) on `IP-3`.
- **Arm E (HTTP `/api/analyze` `local-first` Offline Candidate):** Live HTTP server (`HYBRID_ROUTE_MODE=local-first`, `ALLOW_LIVE_AI=0`, `GEMINI_API_KEY=""`, `netguard`) — verifies `100%` offline parity with Arm C.
- **Arm F (HTTP `/api/analyze` `local-only-scoped` + Dynamic Construction):** Live HTTP server (`HYBRID_ROUTE_MODE=local-only-scoped`, `AXO_DYNAMIC_CONSTRUCTION_MODE=experimental`, `ALLOW_LIVE_AI=0`, `netguard`) — verifies zero answer drift when Dynamic Construction is attached.

### 1.4 Locked Statistical Plan & Text Acceptance Gates
- **G3 (Clean Positives Served Rate):** `>= 0.95` on the `140` `IP-3` clean positives (`>= 133 / 140`), reported with **95% Wilson score confidence interval** (`z = 1.959964`) overall and per stratum.
- **Safety Zero-Tolerance:** `0` wrong-served answers (`exact_mismatch = 0`) across all `188` cases and all arms; `44/44` negatives refused; `4/4` OOS decoys rejected at `GATE_OUT_OF_SCOPE`.
- **Paired Hypothesis Test:** Exact two-sided **McNemar test** comparing Arm B (`WT3 Candidate`) vs Arm D (`45d7c674f Baseline`) on paired `IP-3` positive SERVED outcomes (reporting `b` fixed, `c` regressed, exact binomial p-value).
- **Local-First HTTP Parity:** `100%` status & exact answer parity between Arm C (`local-only-scoped`) and Arm E (`local-first`, `ALLOW_LIVE_AI=0`).
- **Model 1 Latency & Resource Gates on `IP-3` (3 quiet repetitions on HTTP/in-process):** parser warm `p95 <= 500 ms`, Model 1 warm `p95 <= 10,000 ms` (stretch `<= 5,000 ms`), cold boot `<= 20,000 ms`, peak process-tree RAM `<= 2,048 MiB`, leftover `llama-server.exe = 0`, `netguard_blocked_external_calls = 0`.
- **Separate Model 1 Extraction Attribution:** Report entity/goal exactness and mean fact precision/recall on all SLM-invoked `IP-3` cases vs hand-authored `expected_typed_facts`.

---

## PART II — Dynamic Construction Coverage & Model 2 Adaptive Policy (`test3` + Product Set)

### 2.1 Strictly Separated Family Splits
| Split | Families | Role |
|---|---|---|
| `train` (existing) | `F1_cuboid`, `F2_square_prism`, `F4_square_pyramid_perp_edge`, `F5_rect_pyramid_perp_edge` | Base supervised training (`F1, F2, F4, F5`) |
| `dev` (existing) | `F6_right_tri_pyramid_perp_edge`, `F8_regular_square_pyramid` | Iteration-1 base/corrective trajectories (`F6, F8`) |
| `dev2` (existing) | `F11_right_tri_prism`, `F12_cube`, `F15_rect_pyramid_perp_second_vertex` | Iteration-2 corrective trajectories, controller `k` selection, seed selection (`F11, F12, F15`) |
| `test2` (existing) | `F10_rhombus_pyramid_perp_edge`, `F13_regular_hex_pyramid`, `F14_regular_hex_prism` | Exposed reference split (reported for continuity; never used for tuning) |
| **`test3` (NEW FROZEN UNSEEN)** | **`F16_rhombus_prism_right`, `F17_right_trapezoid_pyramid_perp_edge`, `F18_right_trapezoid_prism_right`** | **3 brand-new unseen structural families (`0` overlap in `train/dev/dev2/test/test2`; generated once via deterministic seed `20261128`, 40 problems/family = 120 problems, 25% multi-goal, untouched until final evaluation)** |
| **Oracle-Fed Product Set** | Exposed `117` served + `IP-3` served problems meeting frozen Phase 8 dynamic-construction eligibility rule | **Real product transfer evaluation — ALWAYS reported strictly separately from `test3` synthetic benchmark** |

*Family Design Verification (`F16–F18`):* Right prism with rhombus base (`F16`) uses `_hinh_binh_hanh_thoi`; right-trapezoid bases (`F17, F18`) use `_chuoi_goc_vuong` (2 consecutive right angles at base vertices 0 and 3) natively supported by `engine.py`. Trapezoid bases and rhombus prisms appear in zero `F1..F15` families. Zero training, feature engineering, or controller tuning may access `test3`.

### 2.2 Bounded Model 2 Candidates & Controller Architecture
All models are **pure Python stdlib**, emit frozen `construction-policy-artifact/1` JSON checkpoints with SHA-256 verification and `operator_contract_hash()` binding (`FEATURE_DIM = 70`), and undergo an exact floating-point trainer-vs-runtime equivalence check (`|diff| < 1e-12`). No online weight mutation is allowed; default remains `AXO_MODEL2_ADVISOR_MODE=off`.

1. **Baseline `M0-optimized`:** `SEARCH_ENGINES["optimized"]` (`resource_guard="structural"`, `reuse_operator_results=True`, `skip_duplicate_plan_verification=True`), deterministic action order, `policy_guide=None`.
2. **Candidate A (`V3-opt` Linear Ranker, 70 params):** Feature-optimized inference (`hidden=0`) eliminating redundant pure-Python per-expansion recomputation in `policy.py` while guaranteeing `100%` numerical equivalence to unoptimized scoring (`V3` baseline weights + corrective linear weights trained on clone-free corrective dataset).
3. **Candidate B (`MLP hidden=16 tanh`, 3 seeds):** 1-hidden-layer tanh network (`70 -> 16 -> 1`), pure-Python Adam (`lr=0.003`, `L2=1e-4`, `epochs=30`), trained across 3 independent seeds (`1, 2, 3`); best seed selected strictly on `dev2` (never on `test3`).
4. **Candidate C (`Policy + Value`, CONDITIONAL):** Trained **ONLY IF** the family-split dataset contains **`>= 2,000` labeled states spanning `>= 8` distinct training families** (`train ∪ dev ∪ dev2` covers `9` distinct structural families). Uses shared/joint `MLP hidden=16 tanh` (`policy` log-softmax + `value` auxiliary MSE to solved remaining steps), 3 seeds, pure-Python JSON artifact.
5. **Controller G (`Adaptive M0-first Escalation C*`):** Extends `plan_with_policy_fallback` cleanly:
   - Phase 1 runs deterministic `M0-optimized` for up to **`k` expansions (`k in {2, 4, 8}`, selected on `dev2`)** — incurring **0** policy feature overhead on trivial problems solved within `k` expansions.
   - If unsolved after `k` expansions, Phase 2 seamlessly re-keys frontier priority with the learned `PolicyGuide` (bounded stall budget + shared deadline clock), reverting back to deterministic `M0` if policy stalls (`completeness-preserving`, zero restart).
6. **Verified Corrective Learning (`<= 2` iterations max):**
   - Collect experience strictly on `train`, `dev`, `dev2` (`9` families).
   - Identify Model 2 failure states (invalid action top-1, unhelpful detour, longer path vs verified shortest solution), relabel with kernel-verified (`L0–L4`) preferred actions, deduplicate near-identical contexts/clones, and include a **stratified non-error data-matched control** trained with identical data size & family counts to isolate error-driven learning gain.

### 2.3 Locked Model 2 Primary Endpoint, Safety Gates & Ablations
- **Mandatory Safety Gates on `test3` (all-or-nothing prerequisite):**
  - `0` answer mismatches vs `M0-optimized`;
  - `100%` plans pass `L0–L4` algebraic verification;
  - `0` problems lost at first plan and at full budget (`served >= M0`);
  - Total verified plans `>= M0`.
- **Primary Endpoint on `test3`:**
  - `first_plan_wall_clock_p95_ratio = candidate_p95 / M0_optimized_p95 <= 0.85` (5 interleaved randomized repetitions per problem, warm-up excluded, quiet CPU);
  - Paired **10,000-resample structural-fingerprint/family cluster bootstrap 95% CI upper bound `< 1.0`** for wall-clock/expansion delta vs `M0-optimized`.
- **Secondary Non-Inferiority & Resource Gates:**
  - Median first-plan wall-clock `p50` ratio `<= 1.05` (demonstrating `M0-first` `k`-escalation eliminates the 1.27× `p50` penalty observed in V3);
  - Peak RSS delta `<= +64 MiB` vs `M0-optimized`; policy call overhead within budget.
- **Single-Factor Ablations (`ABLATION_STUDY_RESULTS.json`):**
  1. Feature cost engineering: `V3` vs `V3-opt` (A);
  2. Model family: `Linear (A)` vs `MLP hidden=16 tanh (B)` vs `Policy+Value (C)` (when trained);
  3. Corrective training: `Iter 0` vs `Iter 1` vs `Iter 2` vs `stratified non-error control`;
  4. Search controller: `Always-guided C*` vs `Adaptive M0-first (selected k)` vs `k in {2, 4, 8}` sensitivity on `dev2` (reported cleanly alongside `test3` final evaluation).
