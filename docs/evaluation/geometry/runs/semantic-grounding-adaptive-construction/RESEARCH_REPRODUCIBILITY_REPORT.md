# Research Reproducibility Report (`semantic-grounding-adaptive-construction`, Phases 1–12)

What a second person needs to re-run every number in this run, and what they cannot.

## 1. Environment of record

| item | value |
|---|---|
| host | Intel Core i5-11400H @ 2.70 GHz, 15.78 GiB RAM, Windows 11 Pro 10.0.26100 |
| Python | 3.12.10 (`backend/.venv` of the main checkout for scripts; `D:\tmp\claude-rc-venv` for Full T3) |
| Node | v26.13.0 |
| llama.cpp | `llama.cpp-b12470-win-cpu-x64` under `%LOCALAPPDATA%/axo-slm/runtime/` (**Windows only**) |
| external AI | none: `ALLOW_LIVE_AI=0`, no `GEMINI_API_KEY`, netguard (`tools/netguard/sitecustomize.py`, log `AXO_NETGUARD_LOG`) |

## 2. Pinned inputs

| artifact | identity | location |
|---|---|---|
| Model 1 | `Qwen3-0.6B-AxoV9-Q4_K_M.gguf`, 396,704,736 B, SHA-256 `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35` | `%LOCALAPPDATA%/axo-slm/` (provisioned by `local_slm_runtime.py`, `allow_download=False` in the routes) |
| Model 2 selected checkpoint | v3_s1, file SHA-256 `e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa`, weights SHA-256 `345b3894…` | **in the repo**: `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json` |
| Model 2 V1–V4 checkpoints, datasets, problems | 52 model files, 13 datasets; registry `MODEL2_TRAINING_AND_ARTIFACT_REGISTRY.json` | `%LOCALAPPDATA%/axo-slm/model2-policy/` (not in the repo) |
| IP-3 corpus | `inputs/ip3_manifest.json`, raw SHA-256 `05bc50c54d147096b592426b04971cd8b3a312063badfd3fc0dc778d3a2ad062` | repo |
| test3 split | seed `20261128`, manifest SHA-256 `07eb911b4ace7aa8…` (as recorded in `problems/MANIFEST.json`; the raw `test3.json` file hashes to `f8c7dcd6…`) | `%LOCALAPPDATA%/axo-slm/model2-policy/problems/` |
| candidate configuration | `CANDIDATE_CONFIGURATION.env` | repo |
| evaluated code | product `8a54d2d64`, freeze `afcaed146`, 149 files, tree `a7f21dbe…` | repo |

## 3. Commands (from `backend/`, `PYTHONIOENCODING=utf-8`)

| result | command | output |
|---|---|---|
| Model 2 research (Phase 9, locked) | `python scripts/phase9_model2_research.py` | `MODEL2_*.json`, `ABLATION_STUDY_RESULTS.json` — re-running retrains V4 models and overwrites them under `%LOCALAPPDATA%`; keep a copy first |
| Model 2 post-hoc diagnostic (Phase 12) | `python scripts/model2_controller_diagnostics.py` (seeds 20261212 / 20261213) | `results/model2_controller_diagnostics.json` |
| Final candidate acceptance | `python ../docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction/tools/final_candidate_http_acceptance.py --manifest <run>/inputs/ip3_manifest.json --out <run>/results/final_candidate_ip3_http.json --env-file <run>/CANDIDATE_CONFIGURATION.env --mode local-first --dyn experimental --include-oos --passes 2` | `results/final_candidate_ip3_http.json(.rows.jsonl)` |
| Model 1 unavailable | same tool, `--passes 1 --only IP3L09,IP3L19,IP3L24,IP3T01,IP3T02,IP3NM01,IP3NM02 --extra-env LOCAL_SLM_SERVER_BIN=D:/nonexistent/llama-server.exe` | `results/final_candidate_model1_unavailable.json` |
| route probes | `python <run>/tools/candidate_route_probes.py --env-file <run>/CANDIDATE_CONFIGURATION.env --out <run>/results/final_candidate_route_probes.json` | idem |
| cache identity | `python scripts/lock_cache_identity.py --verify` | PASS at 161 |
| candidate freeze | `python scripts/freeze_evaluation_candidate.py --verify` (freeze itself only in a clean detached worktree — the script has no `--help`; it freezes) | PASS, 149 files |
| Full T3 | PowerShell, `D:\…\frontend`: `npm run build`, then `node scripts/full-gate.mjs` with `ALGO_SIM_PYTHON` set | `FULL_T3_REPORT.json` |

## 4. Known non-reproducible or variable parts

- **Timing:** identical O0 repetitions vary by about ±10 % in-process and much more over HTTP (Arm C Model 1 p95 5.8–11.2 s across 3 reps). Treat single-rep HTTP latencies as indicative.
- **Platform:** the Model 1 runtime is Windows-only on this host; Linux numbers for Model 1 are NOT_MEASURED.
- **Model 2 data** lives outside the repo; the selected checkpoint is the only Model 2 artifact a fresh checkout has.
- **Protocol deviation:** the G controller evaluated on test3 (k=0, first-plan-only, stall 24) was not the preregistered one (k ∈ {2,4,8}); see `FINAL_MASTER_REPORT.md` §5. A confirmatory replication needs a fresh, untouched split.
- **Corpus authorship:** IP-3 and test3 are agent-authored; `EXTERNAL_INDEPENDENCE = NOT_MEASURED`.
