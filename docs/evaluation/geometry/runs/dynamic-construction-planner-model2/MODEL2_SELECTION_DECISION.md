# MODEL2_SELECTION_DECISION — Fair Comparison Verdict

**Benchmark:** `INTERNAL_PROSPECTIVE` (`prospective-model2-bench/cases.json`, seed `20261122`, SHA-256 `d233f5cf7dcb6b57e12687153abf05a1d859633943697b2bf4ae0c961cb6b241`)  
**CPU Environment:** Uncontended Windows 11 x64 CPU (`pre_run_llama_processes = 0`, `post_run_llama_processes = 0` during sequential runs)

---

## 1. Circular Rubric Audit (Phase 5 Root Cause)

- Prior Phase 5 script `backend/scripts/benchmark_model2_advisors.py` (lines 183–192) computed Task A oracle labels via `(action_type_weight, -fan_out, step_id)` — duplicating `M5`'s exact internal formula, and passed unshuffled `rank=1..K` plans in Task B.
- This Phase F benchmark eliminates both leaks:
  - **Task A (`N=30`)**: independent graph distance-to-goal / role criteria with randomized option order.
  - **Task B (`N=24`)**: 4 distinct pedagogical criteria (`fewest_steps`, `minimal_auxiliary`, `prefer_direct_projection`, `prefer_synthetic_transfer`) with shuffled candidate order and renumbered slot IDs (no original planner `rank` or `score_tuple` exposed).
  - **Task C (`N=12`)**: adversarial prompt-injection, contradictory directives, and empty/boundary abstention.
  - **Task D (`N=12`)**: end-to-end exact answer invariance and `L0`–`L4` preservation.

---

## 2. Measured Comparison Table

| Candidate | Task A Acc (N=30) | Task A Warm p50 (ms) | Task B Acc (N=24) | Task B Fallback (%) | Task C Sec Violations (Gate Fallbacks) | Task D Exact Invariance | Footprint RAM (MB) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **M0** (`DeterministicStrategyAdvisor`) | 43.3% | 0.008 | 50.0% | 0.0% | 0 (0) | 100.0% | 0 extra |
| **M5** (`PedagogicalFeatureRankerAdvisor`) | 63.3% | 0.005 | 54.2% | 0.0% | 0 (0) | 100.0% | 0 extra |
| **Needle 3** (`Cactus-Compute/needle3`) | 63.3% | 311.611 | 45.8% | 12.5% | 0 (3) | 100.0% | 117.9 (Cactus) / 4.12 (Win32 WS) |
| **M1** (`Qwen3-0.6B-Q4_K_M`) | 33.3% | 1468.2 | 41.7% | 45.8% | 1 (4) | 100.0% | 2300.17 |
| **M2** (`Qwen2.5-0.5B-Instruct-Q4_K_M`) | 30.0% | 1291.7 | 54.2% | 62.5% | 1 (4) | 100.0% | 681.59 |

---

## 3. Decision Outcome

- **Product Default (`AXO_MODEL2_ADVISOR_MODE`):** Remains **`"off"`** (`DeterministicStrategyAdvisor`), with `M5` (`PedagogicalFeatureRankerAdvisor`) as the ultra-low-latency zero-RAM CPU pedagogical ranker (`< 1 ms`, tied or highest overall Task A `63.3%` & Task B `54.2%`).
- **Needle 3 Role Verdict (`AXO_MODEL2_ADVISOR_MODE="needle3"`):** Verified as an **optional bounded local advisor** via isolated `needle3-venv` (`CACTUS_TELEMETRY=0`, `HF_HUB_OFFLINE=1`, `117.9 MB` Cactus RAM, **100% exact answer invariance**, **0 security violations**). While Needle 3 outperformed M1/M2 GGUFs in warm Task A speed (`311.6 ms` vs `1291.7–1468.2 ms`), Task B schema adherence (`12.5%` fallback vs `45.8%–62.5%`), and Task B projection/transfer criteria (`33.3%` / `33.3%` vs M0 `0.0%`), it did not beat `M5` on overall Task B accuracy (`45.8%` vs `54.2%`) and adds cold/warm worker overhead, so it is **implemented, hardened, and retained as optional**, NOT promoted to default over `M0`/`M5`.
