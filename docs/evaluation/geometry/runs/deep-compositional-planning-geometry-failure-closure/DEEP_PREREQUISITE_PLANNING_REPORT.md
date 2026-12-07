# Deep Prerequisite Planning & Multi-Fix Closure Report (`Cycle 1`)

- Generated UTC: `2026-12-04T01:53:18.326525+00:00`
- Fail-closed contradictory unused pending check under `optimized-deep-prereq`: `status=SEARCH_RESOURCE_LIMIT` (`code=SEARCH_RESOURCE_LIMIT`)

## Unbiased Paired Results Across Cohorts (`max_plans=3`, All-Plan Replay Enabled)

| Cohort | Engine | Pos Solved | Neg Refused | Plans Valid / Failed | All-Attempt Mean Exp | All-Attempt p95 (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| `AGCI_DEEP_D9P_9` | `optimized` | `9/9` | `0/0` | `18/18 (fail 0)` | `146.0` | `729.636` |
| `AGCI_DEEP_D9P_9` | `optimized-prereq` | `9/9` | `0/0` | `27/27 (fail 0)` | `28.0` | `410.918` |
| `AGCI_DEEP_D9P_9` | `optimized-deep-prereq` | `9/9` | `0/0` | `27/27 (fail 0)` | `27.0` | `375.212` |
| `AGCI_ALL_240` | `optimized` | `206/206` | `34/34` | `357/357 (fail 0)` | `17.218` | `248.63` |
| `AGCI_ALL_240` | `optimized-prereq` | `206/206` | `34/34` | `410/410 (fail 0)` | `13.146` | `255.897` |
| `AGCI_ALL_240` | `optimized-deep-prereq` | `206/206` | `34/34` | `410/410 (fail 0)` | `13.102` | `170.801` |
| `Prospective_75` | `optimized` | `75/75` | `0/0` | `142/142 (fail 0)` | `21.36` | `272.904` |
| `Prospective_75` | `optimized-prereq` | `75/75` | `0/0` | `160/160 (fail 0)` | `25.613` | `462.39` |
| `Prospective_75` | `optimized-deep-prereq` | `75/75` | `0/0` | `160/160 (fail 0)` | `26.013` | `453.438` |
| `S2_48` | `optimized` | `34/34` | `14/14` | `58/58 (fail 0)` | `26.029` | `801.83` |
| `S2_48` | `optimized-prereq` | `34/34` | `14/14` | `64/64 (fail 0)` | `26.088` | `1155.505` |
| `S2_48` | `optimized-deep-prereq` | `34/34` | `14/14` | `64/64 (fail 0)` | `26.088` | `1124.003` |

## Phase Profiling Breakdown (`enable_phase_profiling=True`, Sum ms Across `AGCI_ALL_240`)

| Engine | goal_match_ms | graph_compile_ms | exact_verify_ms | candidate_gen_ms | policy_gate_ms | policy_feature_ms | policy_score_ms | operator_exec_ms | canonical_sig_ms | duplicate_detect_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `optimized` | `2852.463` | `208.867` | `3833.626` | `3016.977` | `0.0` | `0.0` | `0.0` | `2407.017` | `618.205` | `8.051` |
| `optimized-prereq` | `1813.505` | `181.015` | `3928.736` | `1992.682` | `0.0` | `0.0` | `0.0` | `2015.23` | `268.226` | `4.091` |
| `optimized-deep-prereq` | `1483.324` | `224.479` | `3336.849` | `1596.514` | `0.0` | `0.0` | `0.0` | `1498.428` | `201.152` | `3.851` |
