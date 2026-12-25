# Live-acceptance harness (`axo-live-acceptance-harness/1`)

Shared tooling for live acceptance of the local-only Hybrid route on the real app (backend + frontend + GGUF +
llama.cpp + browser). Before this harness existed, each run copied these scripts into its own `tools/` folder. Their default
output was the run folder itself, so re-running an old copy overwrote frozen evidence. Here **no tool has a
default output**. Every tool refuses to write into an existing file or a non-empty directory. Inputs are read-only paths.

| tool | inputs | output |
|---|---|---|
| `live_browser_acceptance.mjs` | `--manifest`, `--base` (default `http://127.0.0.1:4173`), `--filter all\|valid\|negative`, `--batch-size`, `--label` | `--out-dir`: `responses.jsonl`, `browser_checks.json`, `screenshots/` |
| `ui_scenarios.mjs` | `--manifest`, `--browser-checks`, `--base` | `--out-dir`: `ui_scenarios.json`, `screenshots/` |
| `scene_oracle.py` | `<manifest> <responses.jsonl>` (independent exact validator; `--selfcheck`) | `<out.json>` (new file) |
| `aggregate.py` | `--run-dir` | `--out-dir`: `LIVE_ACCEPTANCE_RESULTS`, `SLM_LIVE_CONTRIBUTION_AUDIT`, `VISUAL_AND_INTERACTION_ACCEPTANCE`, `NETWORK_ISOLATION_PROOF` |
| `perf_bench.py` | `--base-url --manifest --browser-checks --freeze --stack-csv` | `--out` (new file) |
| `egress_blackhole_proxy.py`, `tcp_egress_sampler.ps1`, `stack_memory_sampler.ps1` | — | path arguments |

The three browser modules (`*.mjs`) are in `frontend/scripts/live-acceptance/`; run them from `frontend/` (`node scripts/live-acceptance/<tool>.mjs …`).

To replay the /12 run, check out commit `b3173a02e`: it holds the run, its file names and the record that this harness
reproduces it.
