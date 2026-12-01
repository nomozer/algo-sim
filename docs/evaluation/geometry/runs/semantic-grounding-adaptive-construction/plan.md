# AXO — Semantic Grounding, Local-First Cutover & Adaptive Neuro-Symbolic Construction (Execution Plan)

- **Worktree (WT3):** `D:/Documents/projects/algo-sim/.superpowers/worktrees/simulation-intent-slm-recovery`
- **Branch:** `feat/axo-coordinated-hybrid-integration`
- **Starting HEAD:** `45d7c674f64bd12aa8c38471c3db52d25f47881e` (`CACHE_VERSION = 160`, `148` frozen files, `a1c91b584fbedcbf...`)
- **Run Directory:** `docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction/`
- **Design Contracts (`docs/architecture/`):** `SEMANTIC_GROUNDING_SPEC.md`, `MODEL2_ADAPTIVE_POLICY_SPEC.md`
- **External AI Policy:** `ALLOW_LIVE_AI = 0`, `0` external provider calls; `TIER_G = NOT_MEASURED` (no live Gemini authorization).

## Phase Summary

1. **Phase 1 — Ownership, Baseline & Environment (`BASELINE_AND_OWNERSHIP_AUDIT.md`):**
   - Re-verify WT3 git state, other worktrees, active non-WT3 servers (`vite :3000`, Docker `closure-backend`/`closure-pg`), `lock_cache_identity --verify` (`160`), `freeze_evaluation_candidate --verify` / `--verify-historical` (`148` files), `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` SHA-256 (`73f1484b...`), `13/13` Model 2 artifact SHA-256s.
   - Clean up the 9 orphaned `llama-server.exe` processes (`parent_dead` / non-python parent `wsl.exe` PID reuse) while leaving unrelated servers untouched.
   - Cross-check all baseline numbers from §II–§III against canonical artifacts (`VERIFIED_FROM_ARTIFACT` / `MISMATCH`).
2. **Phase 2 — Model 1 Failure Reproduction (`MODEL1_FAILURE_AND_IMPROVEMENT_REPORT.md` §1, `results/failure_reproduction.json`):**
   - Run `backend/scripts/reproduce_local_text_failures.py` in-process with real AxoV9 under `local-only-scoped`, netguard, `ALLOW_LIVE_AI=0` on the 27 first-set failures, 11 post-fix false refusals, all unserved student-natural cases, and all 4 grounding-validator rejections.
   - Author independent `expected_typed_facts` from problem text only and score Model 1 entity/fact P/R/goal extraction separately on invoked cases.
3. **Phase 3 — Semantic Grounding & Grammar Generalization (`docs/architecture/SEMANTIC_GROUNDING_SPEC.md`, commit `feat(grounding): ...`):**
   - Extend single-authority components (`slm_verified_normalizer.py` v3->v4, `registry.py::kiem_nguon` Source Gate, `domain_profile.py` scope gate, parser only where attributed) — zero parallel parser frameworks.
   - Address redundant entailed clauses (derived-consistent rules, contradictions -> `INCONSISTENT_FACTS`), student openers/leads with polarity guards, name-after-measure order, bare solid declarations at scope gate, value-quote binding gaps, and `MISSING_DIMENSION` audit.
   - Optional internal 3-state enum (`VERIFIED`/`CONTRADICTED`/`UNKNOWN`) mapped onto unchanged public refusal codes. Positive + negative + mutation + metamorphic suites (red before fix).
4. **Phase 4 — Model 1 Inference Profiling & Optimization (`MODEL1_INFERENCE_OPTIMIZATION.json`, commit `perf(model1): ...`):**
   - Freeze selection rule for `>= 40` distinct Model-1-required inputs (`EXPOSED` latency set) before timing.
   - Profile existing runtime telemetry and optimize strictly in order `O1 -> O5` (O6 out of scope without hand-back): remove redundant calls, compact structured output, single-pass vs `compact_clause` candidate (adopt only with 0 accuracy loss), threads `{4, 6}` / ctx / batch, KV `cache_prompt` cold/warm reuse.
   - Evaluate against locked gates (parser warm p95 <= 500 ms, Model 1 warm p95 <= 10 s, cold boot Model 1 <= 20 s, peak tree RAM <= 2 GiB; stretch <= 5 s) over 3 quiet repetitions.
5. **Phase 5 — Real Local-First Routing (`LOCAL_FIRST_ROUTING_ACCEPTANCE.json`, commit `fix(routing): ...`):**
   - Fix `LocalFirstHybridRun.run` to run the full local chain (`parser -> normalizer -> parser -> AxoV9 -> grounding -> Source Gate`) before considering Gemini fallback, allowing provider fallback only when `allow_live_ai` and `api_key` are present AND the refusal is capability/verification-gap or `LOCAL_SLM_*` (never `MISSING_DATA`/`INVALID_DATA`/`GATE_OUT_OF_SCOPE`).
   - Include model/normalizer/extractor/validator/runtime identity in `prepare_local_first_hybrid` cache key. Keep `HYBRID_LOCAL_FIRST=1`, preserve `live` default & vision routes, test matrix + fake-transport fallback.
6. **Phase 6 — Scientific Preregistration (`SCIENTIFIC_EXPERIMENT_PREREGISTRATION.md`, committed before new corpora/training):**
   - Text: `internal-prospective-3` (`IP-3`, `>= 140` pos, `>= 40` neg/mutations, `expected_typed_facts`, contamination audit), arms A–F (A/B/C/E/F + baseline D on detached `45d7c674f`), G3 >= 0.95 clean pos + Wilson CI + McNemar + Phase 4 latency gates.
   - Model 2: new frozen split `test3` (`>= 2` unseen held-out families) + oracle-fed product set (reported separately from E2E). Primary endpoint: first-plan wall-clock p95 ratio `candidate / optimized M0 <= 0.85` on `test3` (10,000-resample family-cluster bootstrap CI upper < 1.0) plus strict non-inferiority & resource bounds. Bounded candidates A (`V3-opt`), B (`MLP hidden=16 tanh`, 3 seeds), C (`Policy+Value` iff `>= 2000` labeled states from `>= 8` train families), G (`Adaptive C*` with M0-first escalation `k in {2,4,8}`), <= 2 corrective iterations, single-factor ablations.
7. **Phase 7 — Text Acceptance Runs & Independent Protocol (`MODEL1_FAILURE_AND_IMPROVEMENT_REPORT.md`, `INDEPENDENT_CORPUS_PROTOCOL.md`, commit `eval(local-text): ...`):**
   - Generate `IP-3`, run arms A–F (HTTP `/api/analyze` for C/E/F under netguard), run 3-rep latency benchmark, write external independent intake protocol (`EXTERNAL_INDEPENDENCE = NOT_MEASURED`), and corrective-training proposal if true AxoV9 gaps remain.
8. **Phase 8 — Dynamic Construction Coverage (`DYNAMIC_CONSTRUCTION_COVERAGE_REPORT.json`, commit `feat(construction): ...`):**
   - Freeze eligibility rule before replay, replay all served cases (exposed `117` + `IP-3` served) via `_hook_work`, attribute every `SKIPPED` reason, fix only evidence-backed construction gaps without weakening R1/O2/Kernel/Registry/L0–L4/Comparator/Workers, re-run `/1`, `/1-v2`, `/2`, `s2`, and worker suites.
9. **Phase 9 — Model 2 Research, Corrective Learning & Experiments (`MODEL2_TRAINING_AND_ARTIFACT_REGISTRY.json`, `VERIFIED_CORRECTIVE_LEARNING_REPORT.md`, `MODEL2_COMPARATIVE_EVALUATION.json`, `ABLATION_STUDY_RESULTS.json`, `docs/architecture/MODEL2_ADAPTIVE_POLICY_SPEC.md`, commits `feat(model2): ...`, `eval(model2): ...`):**
   - Profile V3 & build V3-opt (**A**), generate family-split clone-free corrective & value labels, train **B** & **C** (3 seeds each, pure Python stdlib JSON artifacts + numeric equivalence test), implement **G** extending `plan_with_policy_fallback` (`C*`), select on `dev2`, evaluate once on `test3` + product set, run single-factor ablations. Keep `AXO_MODEL2_ADVISOR_MODE=off`.
10. **Phase 10 — Integrated Runtime, Mixed Workload, Linux Docker & Browser E2E (`INTEGRATED_RUNTIME_ACCEPTANCE.json`, commit `eval(integration): ...`):**
    - Run candidate flags via env on free ports (`18765`, `4180`, Docker `18800` `wt3-accept-*`), verify zero double-invocation, answer identity, transient skip non-caching, M0 fallback; mixed workload; `--cpus=2` & `--cpus=4` Linux Docker benchmarks (parser+construction+Model 2; Model 1 `NOT_MEASURED`); full Chromium UI E2E covering all 16 user/failure flows. Clean up our containers/image afterwards.
11. **Phase 11 — Owner Decision Checkpoint:** Hand back via `enter_plan_mode` for explicit owner decisions on local text default, Gemini fallback / `local-first` semantics, Dynamic Construction default, Model 2 default policy, and `CACHE_VERSION` bump.
12. **Phase 12 — Post-Approval Freeze, Full T3 & Final Deliverables:** Apply owner-approved defaults & cache bump cleanly, re-freeze in clean detached worktree, run Full T3 in clean detached worktree, publication safety range check, reproducibility report, `FINAL_MASTER_REPORT.md` (§XLIII decision matrix), `run.json`, and canonical docs updates + docs IA test.
