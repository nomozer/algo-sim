# Agent handoff recovery — `production-runtime-default-cutover`

Recovered 2026-11-28 18:11–18:15 (+07) by the takeover agent after the Claude Code session
`c21ba565-6769-40ac-915a-703d9aea0c82` stopped on a subscription error at 18:00:40 (+07). Sources: that session's JSONL
(`%USERPROFILE%\.claude\projects\d--Documents-projects-algo-sim\`, read-only, secrets not copied), its memory note
`project_phase12_semantic_grounding_adaptive_construction.md`, Git, process table, Docker and `D:\tmp\p13\linux_arms.log`.
Nothing in the session history was edited.

## Recovered objective

Owner prompt of 2026-11-28 17:26 (+07): **PRODUCTION RUNTIME ACCEPTANCE, ADAPTIVE CONTROLLER OPTIMIZATION & DEFAULT
CUTOVER** — one task on WT3 continuing Candidate 161: Linux Model 1 runtime (Phase B), Source Gate generalization (C),
determinacy certificates (D), HTTP performance (E), transitional local-first (F), Dynamic Construction default (G),
Model 2 product-path controller optimization (H–I), confirmatory Model 2 study (J), independent data (K), admin
defect + publication (L), separate default decisions (M), final runtime acceptance (N), cache/freeze/Full T3 (O).
Execution order = prompt §LIII (38 steps). The prompt is the plan; no separate `plan.md` was written by the session.

## Repository state at takeover

| item | value |
|---|---|
| branch | `feat/axo-coordinated-hybrid-integration` (WT3) |
| HEAD at takeover | `4154fbff1` (ancestors `05afc3d5d` Candidate 161 docs, `6301273d8` T3 subject: yes) |
| MERGE/REBASE/CHERRY-PICK | none |
| uncommitted | `planner.py`, `policy.py`, `test_construction_policy.py` (shared operator memo) → verified and committed as `7a3243510` |
| other worktrees | main `d482ae988`, 3 feature worktrees — untouched |
| foreign processes left alone | `vite :3000`, `polish-backend`, `polish-pg`, Docker Desktop, MCP node processes |

## Campaign commits (verified in `git log`)

| commit | content | status |
|---|---|---|
| `82aefd6c4` | Linux prereg (`LINUX_RUNTIME_PREREGISTRATION.md`), `backend/Dockerfile.model1`, JSON syntax corrections | VERIFIED_COMPLETE |
| `92f02feca` | Model 1 llama-server stopped in app lifespan shutdown (uvicorn re-raised SIGTERM skipped `atexit`) + test | VERIFIED_COMPLETE (session: 19 passed) |
| `11f3e6339` | in-container harness `tools/linux_runtime_acceptance.py`, `run_linux_arm.sh`, leak probes | VERIFIED_COMPLETE |
| `3f180f731` | LF pins for container shell tools | VERIFIED_COMPLETE |
| `4154fbff1` | admin `/api/image/extract` 500 reproducer (strict xfail) + `ADMIN_IMAGE_EXTRACTION_PROPOSAL.md` | VERIFIED_COMPLETE (fix BLOCKED: accounts owned by another session) |
| `7a3243510` | opt-in shared operator memo for the M0 re-run (takeover commit) | VERIFIED_COMPLETE (56 passed, takeover run) |

## Phase status

| phase | status | evidence / gap |
|---|---|---|
| A baseline & evidence integrity | PARTIAL | Model 2 research tree backed up (132 files, `D:\tmp\axo-model2-policy-backup-20261128`, SHA-256 manifest verified by the session); 2 invalid JSON reports corrected as copies under `corrections/`; cache-hit-not-inference check done (harness counts it). Dedicated positive controls (netguard block, corrupt-artifact branch) not yet recorded for this run. |
| B Linux Model 1 | IN_PROGRESS | image `wt3-p13-backend:model1` (built 17:55:00, product tree = `3f180f731`), llama.cpp b12470 ubuntu-x64 (archive `84a3de67…0261`, server `a984a251…`), smoke IP3L09 served on `ubuntu-x64`. Arms running (below). Extra containers (Model 1 unavailable, Model 2 corrupt) NOT_STARTED. |
| C Source Gate generalization | NOT_STARTED | — |
| D determinacy / invariance | NOT_STARTED | — |
| E HTTP performance | NOT_STARTED (beyond Linux arm latencies) | — |
| F local-first / live request | NOT_STARTED | live Gemini NOT authorized |
| G Dynamic Construction default | NOT_STARTED | — |
| H–I Model 2 controller | PARTIAL | shared operator memo committed (`7a3243510`); feature reuse, true M0 fast path, continuation, multi-plan NOT_STARTED |
| J confirmatory Model 2 | NOT_STARTED | test3 must not be reused as holdout |
| K independent data | NOT_STARTED | `EXTERNAL_INDEPENDENCE=NOT_MEASURED` |
| L admin defect / publication | PARTIAL | reproducer + proposal done; publication range check for this run not yet done |
| M–O defaults, final acceptance, cache/freeze/T3 | NOT_STARTED | owner checkpoint required before defaults/CACHE |

## Running benchmark (owned by this campaign — NOT killed, NOT restarted)

- Launched by the session at 17:55:11 from Git-bash (PIDs 21744→5316→14960, `docker run` PID 21320), detached from the
  dead Claude process: `for arm in "p2-t2 2 2" "p2-t6 2 6" "p4-t4 4 4" "p4-t6 4 6"; do timeout 7200 bash
  $R/tools/run_linux_arm.sh … -- --reps 3; done; echo ALL_DONE` → `D:\tmp\p13\linux_arms.log`.
- Container `wt3-p13-p2-t2` (`--network none --cpus=2 --memory=4g`), output written only at the end of each arm to
  `results/linux/<label>.json`.
- Observed at takeover: p2-t2 rep 1 (106 positives verified, 1 wrong-served, Model 1 warm p95 13 700.8 ms, parser p95
  685.4 ms, cold 17 181.9 ms) and rep 2 (107, 1, 8 801.1 ms, 847.6 ms, cold 17 653.4 ms). INCOMPLETE until the JSON exists.

## Owner authorizations verified

- From the campaign prompt: Linux runtime provisioning/benchmarks, offline work, candidate-config acceptance, adopting a
  WT3 source default only after its gates pass **and** via one owner checkpoint (§XLVI); detached worktrees only for
  acceptance.
- NOT authorized: live Gemini / paid AI, CACHE_VERSION 162, production defaults, merge, push, deploy, the 12 historical
  publication exceptions, edits to accounts/admin on `main`.

## Exact resume point

Step 5–6 of §LIII (Linux arms) is running; independent offline work continues meanwhile with light CPU only (the arms are
latency measurements). Next executable action: wait for `p2-t2.json`, then continue Phase H (Model 2 controller profiling)
and Phase C analysis without heavy benchmarks until `ALL_DONE`. Live state is kept in `AGENT_HANDOFF_STATE.md`.
