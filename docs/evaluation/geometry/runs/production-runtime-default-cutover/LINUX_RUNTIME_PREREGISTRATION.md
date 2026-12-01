# Linux Model 1 runtime & HTTP performance — preregistration (written before the first measured run)

Run `production-runtime-default-cutover`. Gates are the existing ones (`semantic-grounding-adaptive-construction`
Phase 4/6); nothing here is relaxed after seeing data. Smoke check done before this file: one IP3L09 request served
through `LOCAL_SLM_GROUNDED` on `ubuntu-x64` (feasibility only, not a measurement).

## Images and runtime
- `backend/Dockerfile` unchanged → `wt3-p13-backend:base`; `backend/Dockerfile.model1` adds llama.cpp b12470 ubuntu-x64
  (archive SHA-256 `84a3de67…0261`, server binary SHA-256 `a984a251af767cb5ac401717f28db5110a5d11857d77110c666cac355007f37c`,
  build 12470 commit `dde9de82c`, MIT) → `wt3-p13-backend:model1`. GGUF mounted read-only, verified by size + SHA-256.
- Containers run with `--network none` (no route out at all) **and** the netguard on `PYTHONPATH` (`AXO_NETGUARD_LOG`).
- Env = `semantic-grounding-adaptive-construction/CANDIDATE_CONFIGURATION.env` (Candidate 161 controller) unless stated.

## Profiles and arms
| profile | docker limits | threads arms |
|---|---|---|
| P2 | `--cpus=2 --memory=4g` | `LOCAL_SLM_THREADS=2` (= vCPU) and `6` (O0 Windows default) |
| P4 | `--cpus=4 --memory=4g` | `LOCAL_SLM_THREADS=4` and `6` |

Thread selection rule per profile (fixed now): among arms whose served set and answers are identical, take the lower
pooled warm Model 1 p95; tie (< 5 %) ⇒ the vCPU-matched arm. Both arms are reported.

## Workload per arm
1. Boot → `/api/health` 200; then one cold Model-1-required request (IP3L09) = **cold** sample.
2. 3 reps of the full IP-3 manifest (188), `simulation_cache` emptied before each rep (warm cache-miss), case order
   shuffled with `random.Random(13000 + rep)`.
3. One cache-hit pass (no clearing): hits are never counted as Model 1 / Model 2 inference.
4. Concurrency: 4 clients, fixed list of 8 Model-1-required + 12 parser cases, cache emptied first.
5. Fault: kill llama-server (SIGKILL), next Model-1 request and the one after it recorded (recovery).
Extra containers (P4, threads arm selected): Model 1 runtime unavailable (no GGUF mount); Model 2 artifact corrupt
(`AXO_MODEL2_POLICY_SHA256=0…0`).

## Gates (unchanged)
- parser HTTP warm cache-miss p95 ≤ 500 ms · Model 1 HTTP warm cache-miss p95 ≤ 10 s · Model 1 cold ≤ 20 s
- container memory peak (cgroup `memory.peak`) ≤ 2 GiB
- 0 wrong-served, 0 netguard entries; Model 1 actually invoked (non-hit rows) and Model 2 actually called (non-hit rows)
- Quantile: linear interpolation between closest ranks; report pooled p95, each rep's p95, n and max.
- "Warm" excludes the cold sample. Each profile is reported separately; Windows and Linux are never pooled.
