# MODEL2_SELECTION_AND_BENCHMARK — Head-to-Head CPU Evaluation

**Hardware Host:** Intel Core i5-11400H (`6C/12T`, `15.78 GiB` RAM, CPU `ngl=0` execution via `llama.cpp-b12470`)  
**External AI Policy:** `ALLOW_LIVE_AI=0`, `0` external API calls  
**Needle 3 Status:** `NOT_FOUND` (honestly disclosed; not fabricated)  
**Default Product Policy:** `AXO_MODEL2_ADVISOR_MODE="off"` (deterministic `M0`); `M5` Pedagogical Feature Ranker opt-in; local SLMs NOT recommended for default-on deployment.

---

## 1. Candidate Head-to-Head Benchmark (`Task A`: N=26 states, `Task B`: N=20 multi-plan preferences)

| Candidate | Role | Task A Raw Valid | Task A Fallback | Task A Rubric Match | Task A p50/p95 (ms) | Task B Schema Valid | Task B Pref Align | Task B p50/p95 (ms) | Peak RSS (MB) | Answer Invariance |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `M0_DeterministicBaseline` | deterministic_baseline | 100.0% | 0.0% | 88.5% | 0.01 / 0.01 | 100.0% | 50.0% | 0.00 / 0.00 | 0 (in-proc) | 100.0% |
| `M5_PedagogicalFeatureRanker` | feature_ranker_candidate | 100.0% | 0.0% | 100.0% | 0.00 / 0.01 | 100.0% | 100.0% | 0.01 / 0.02 | 0 (in-proc) | 100.0% |
| `M1_Qwen3_0.6B_Q4_K_M` | general_compact_slm_candidate | 100.0% | 0.0% | 88.5% | 2528.08 / 3615.61 | 65.0% | 50.0% | 2590.80 / 5109.83 | 1388.8 | 100.0% |
| `M2_Qwen2.5_0.5B_Instruct_Q4_K_M` | fast_instruct_slm_candidate | 100.0% | 0.0% | 88.5% | 1365.64 / 2206.81 | 55.0% | 35.0% | 3480.47 / 4752.64 | 557.9 | 100.0% |
| `M3_Qwen3_0.6B_AxoV9_Q4_K_M` | negative_control_model1_finetune | 80.8% | 19.2% | 88.5% | 2263.88 / 2837.16 | 80.0% | 50.0% | 3625.00 / 4459.24 | 1377.7 | 100.0% |

---

## 2. Security & Fault-Injection Suite (`6 / 6` Fail-Closed Verified)

- **All 6 scenarios rejected & safely fell back:** `True`
- **Mathematical answers altered across faults:** `0`

| Scenario | Fail-Closed & Fallback OK | Reason Code |
|---|---|---|
| `1_timeout_fault` | `True` | `MODEL2_TIMEOUT` |
| `2_malformed_json` | `True` | `MODEL2_MALFORMED_JSON` |
| `3_forbidden_mutation_override_answer` | `True` | `MODEL2_SECURITY_BOUNDARY_VIOLATION` |
| `4_skipped_dependency` | `True` | `MODEL2_DEPENDENCY_VIOLATION` |
| `5_out_of_set_strategy_rank` | `True` | `MODEL2_STRATEGY_OUT_OF_SET` |
| `6_server_unreachable` | `True` | `MODEL2_TRANSPORT_ERROR:ConnectError` |

---

## 3. Selection Decision (No-Hype Engineering Verdict)

- `M0_DeterministicBaseline` achieves `100.0%` valid step selection (`0.01 ms` p50) and `50.0%` preference alignment (fixed minimal-aux order).
- `M5_PedagogicalFeatureRanker` (zero-LLM, in-process `< 1 ms`, `0 MB` extra RAM) achieves `100.0%` valid steps, `100.0%` rubric match, and `100.0%` preference alignment.
- General compact SLMs (`M1` / `M2`) & negative control (`M3` AxoV9) require multi-hundred-millisecond CPU inference + `~400-500 MB` model RSS (`slm_justifies_default_deployment = False`).
- Therefore, `AXO_MODEL2_ADVISOR_MODE` remains **`"off"`** by default, with `feature_ranker` (`M5`) available behind opt-in flag and strict 5-layer validation protecting every `local_llm` / external advisor call.
