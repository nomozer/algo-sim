# AGENT_HANDOFF_STATE — `production-runtime-default-cutover` (live checkpoint)

Updated: 2026-11-28 18:15 (+07). Read with `AGENT_HANDOFF_RECOVERY.md`. No secrets here.

- WT3 `D:\Documents\projects\algo-sim\.superpowers\worktrees\simulation-intent-slm-recovery`, branch
  `feat/axo-coordinated-hybrid-integration`, HEAD `7a3243510`, working tree clean except this run's handoff docs.
- Python: `D:\Documents\projects\algo-sim\backend\.venv\Scripts\python.exe`; always `ALLOW_LIVE_AI=0`, `GEMINI_API_KEY=""`.
- Source defaults unchanged: `HYBRID_ROUTE_MODE=live`, `AXO_DYNAMIC_CONSTRUCTION_MODE=off`, `AXO_MODEL2_ADVISOR_MODE=off`,
  `CACHE_VERSION=161`.

## Current phase
B (Linux arms running) with H/C offline in parallel (light CPU).

## Active processes (ours)
| what | id | notes |
|---|---|---|
| arm loop (Git bash) | 21744 / 5316 / 14960 | started 17:55:11, 4 arms × `--reps 3`, `timeout 7200` each |
| docker run | 21320 → container `wt3-p13-<label>` | removed by `run_linux_arm.sh` after each arm |

Log: `D:\tmp\p13\linux_arms.log` (prints `ALL_DONE` at the end). Outputs:
`docs/evaluation/geometry/runs/production-runtime-default-cutover/results/linux/{p2-t2,p2-t6,p4-t4,p4-t6}.json`.

## Completed tasks
See the commit table in `AGENT_HANDOFF_RECOVERY.md` (`82aefd6c4` … `7a3243510`).

## Tests
- `tests/geometry/test_construction_policy.py` + `test_construction_search_engine.py`: 56 passed (takeover, 18:14).

## Remaining tasks (prompt §LIII order)
1. Collect the 4 arm JSONs; select thread setting per profile by the preregistered rule; run the extra containers
   (Model 1 unavailable, Model 2 corrupt) on P4; write `LINUX_MODEL1_RUNTIME_ACCEPTANCE.json`.
2. Phase C/D: 34 unserved IP-3 positives root-cause groups, red-first fixes; IP3NM11-class certificate.
3. Phase E: HTTP stage profile; optimizations only where measured.
4. Phase F: `LOCAL_FIRST_FALLBACK_PREREGISTRATION.md` + ONE bounded live-Gemini authorization request.
5. Phase G: Dynamic Construction acceptance with M0 across extraction routes.
6. Phase H–J: controller profiling, feature reuse, true M0 fast path, restart reduction, multi-plan; preregister and run a
   fresh confirmatory holdout (not test3).
7. Owner checkpoint (defaults, CACHE 162 if semantics changed) → freeze → Full T3 → final reports.

## Next exact action
Wait for `results/linux/p2-t2.json`; meanwhile profile the Model 2 product path in-process (no long benchmark while the
arms run).

## Pending owner decisions
Live Gemini budget; source defaults; CACHE_VERSION 162 (only if output semantics change); 12 historical publication
exceptions; merge/push; admin image-extract fix (accounts owner).
