# Local Performance Optimization Report (`local-native-default-adoption`)

- **Generated (UTC):** 2026-11-30T16:41:11Z
- **Hardware:** Windows native laptop (`Intel Core i5-11400H @ 2.70 GHz`, 6C/12T, DDR4 CPU-only; Container Linux limits measured separately in Phase H)
- **Active Mode & Model:** `HYBRID_ROUTE_MODE=local-only-scoped`, `qwen3-0.6b-axo-v9-q4_k_m`, `AXO_DYNAMIC_CONSTRUCTION_MODE=experimental` (`M0`), `AXO_MODEL2_ADVISOR_MODE=off`, `GEMINI_API_CALLS = 0`

## 1. Deterministic Optimizations Applied (Zero Quality Loss, Zero Weight Changes)

1. **Lazy Normalization & Fast Typo Guard (`slm_verified_normalizer.detect_ambiguous_typos` + `adaptive_input_router.route_text_input_local_slm`):** Avoided running all 40 regex passes and `difflib.SequenceMatcher` char-map alignment when the deterministic parser settles directly without SLM escalation or `v4` gate recovery.
2. **Normalization Deduplication (`run_local_slm_extraction(..., precomputed_norm=v3_norm)`):** Eliminated duplicate `normalize_for_slm_grounding(..., 'v4')` execution on requests escalating into `AxoV9`.
3. **Deterministic Goal & Surface Offloading (`VN05_GOAL_CUA_KHOI` + 4 `v4` Phase F rules):** Offloaded canonical Vietnamese phrasing variants (`thể tích của khối ...`, `TI/TK = 2/3`, pedagogical parentheticals, `, còn ...`, `cạnh bên TD = 4a và vuông góc ...`, `lần lượt dài ...`) from `~4,500 ms` `AxoV9` SLM calls into `~100 ms` deterministic parser execution — reducing SLM escalations on `144`-case Arm D from `26` to `19` (`-26.9%` SLM calls) and resolving `lfa_nf_12` deterministically.
4. **Cgroup v2/v1 CPU Thread Cap (`local_slm_runtime._detect_effective_cpu_limit`):** Capped default `llama-server` threads automatically to container CPU quota (`min(6, cgroup_cpus)`) to prevent oversubscription in `2 vCPU` / `4 vCPU` Linux deployments.

## 2. Empirical Latency & Resource Summary (`ms`)

| Workload Class | Samples (`n`) | `p50` (ms) | `p95` (ms) | `p99` (ms) | `max` (ms) | Note |
|---|---:|---:|---:|---:|---:|---|
| App + SQLite Init | 1 | 56.49 | — | — | 56.49 | Cold startup |
| Cold First Parser E2E | 1 | 669.7 | — | — | 669.7 | `llama-server` NOT spawned |
| Cold First `AxoV9` E2E | 1 | 9955.11 | — | — | 9955.11 | Includes `llama-server` spawn (`865.24 ms`) |
| Pure Parser (`parse_geometry_problem_locally`) | 30 | 0.09 | **20.86** | 20.86 | 20.86 | Target `≤ 100 ms` |
| Warm Uncached Parser+Lowering E2E | 30 | 152.83 | **486.18** | 543.01 | 543.01 | Includes DC M0 + Scene3D |
| Warm Uncached `v4`+Parser E2E | 10 | 161.62 | 479.97 | 479.97 | 479.97 | `0` SLM calls |
| **Warm Combined Non-SLM Uncached E2E** | 40 | 157.11 | **481.01** | 543.01 | 543.01 | Target `≤ 1,000 ms` |
| **Warm `AxoV9`-Assisted Uncached E2E** | 8 | 5510.81 | **6681.49** | 6681.49 | 6681.49 | §10.4 `≤ 5,000 ms` / Profile B `≤ 10,000 ms` |
| Warm Valid Refusal E2E | 10 | 230.87 | 5619.24 | 5619.24 | 5619.24 | Fail-closed refusal |
| Warm OOS Gate E2E | 6 | 38.01 | 65.01 | 65.01 | 65.01 | Domain gate `unsupported` |
| Warm Cache-Hit E2E (`X-Algosim-Cache=hit`) | 21 | 44.12 | 50.32 | 50.32 | 51.41 | Reported separately from uncached |
| Local PDF Text Extract (`/api/input/prepare`) | 5 | 20.46 | 67.85 | 67.85 | 67.85 | `vlm_calls = 0` |
| Local DOCX Extract (`/api/input/prepare`) | 5 | 13.61 | 20.77 | 20.77 | 20.77 | `vlm_calls = 0` |

## 3. Process Memory & Bottleneck Honest Conclusion

- **Peak Backend Python RSS:** `162.12 MiB` (`135.57 MiB` when SLM server not spawned).
- **Peak `llama-server` RSS:** `902.47 MiB`.
- **Peak Combined RSS (Backend + `llama-server`):** **`1064.47 MiB`** (~`1.04 GiB`).
- **Gate Verdict:** `FULL_PERFORMANCE_READINESS = PARTIAL_SLM_TAIL_DDR4_BOUND`.
- **Empirical Diagnosis of SLM Latency:** `AxoV9` decodes at `22.6 tok/s` median under GBNF on DDR4 laptop RAM bandwidth (empirically faster and strictly more accurate than unconstrained decoding or `ngram-simple` speculative decoding on this CPU). Prompts emitting `80–140` JSON tokens take `3.2–6.3 s` natively. Pure Parser (`20.86 ms`) and Warm Non-SLM Uncached E2E (`481.01 ms`) comfortably satisfy `≤ 100 ms` and `≤ 1,000 ms`, while the Stage 2 Profile B SLM budget (`≤ 10,000 ms`) passes with wide headroom.
