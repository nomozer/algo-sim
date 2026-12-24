# evaluation/ — Evaluation Results, Reproducibility & Artifact Policy

> Living summary of AlgoSim's evaluation methodology, separated metrics, candidate reproducibility, and preserved benchmark/oracle artifacts. Runtime test fixtures live directly with their suites under `backend/tests/fixtures/` and `frontend/tests/fixtures/` (root `tests/` eliminated), shared Python evaluation helpers live under `backend/scripts/eval_tools/`, and evaluation script outputs resolve out of Git to `<storage_root>/evidence/script-runs/`. Remaining immutable provenance records, holdout specs, and `hybrid-independent-h1/` under `geometry/` and `semantic-benchmark/` are protected byte-for-byte.

## 1. Layout & Active Owners

| Path | Ownership |
|---|---|
| [`results.md`](results.md) | Reconciled non-dev benchmarks (`424/370`), L6, PQ/Docker, live E2E acceptance, and selective research methodology summary |
| [`reproducibility.md`](reproducibility.md) | Frozen candidate identities (`research-candidate-168` … Candidate `177`), `cache_identity.lock.json`, and read-only verify commands |
| [`RUN_NAMING.md`](RUN_NAMING.md) | Naming conventions for evaluation scripts and external evidence packages |
| `semantic-benchmark/` | Live [`EVALUATION_CANDIDATE.json`](semantic-benchmark/EVALUATION_CANDIDATE.json), `archive/`, dev benchmark cases & `P1_LIMITATION.md` |
| `geometry/` | Sealed `holdout/`, `HOLDOUT_PROTOCOL.md`, `runs/hybrid-independent-h1/`, and immutable wave-13/14/provenance-repair byte-integrity records |
| `backend/scripts/eval_tools/oracles/geometry_oracle.py` | Independent geometry oracle (imports only `fractions`). `HOLDOUT_PROTOCOL.md` and the frozen holdout files still call it by its earlier folder name, `custodian/` |
| `backend/scripts/eval_tools/live_acceptance/`, `frontend/scripts/live-acceptance/` | Live-acceptance harness: scoring and sampling in Python, browser drivers in Node |

## 2. Two Strict Verification Classes (Do Not Mix)

- **Offline Deterministic Qualification:** `0` external AI calls (`audit_pooled_nondev_l4_and_negatives.py`, `full-gate.mjs`, L6 closed-loop, unit/integration suites). Measures symbolic planner, Exact Kernel, Adapter `/4`, Scene3D continuity, and safe fail-closed rejections.
- **Live End-to-End & Independent `H-1`:** Uses live `AxoV9` local SLM extraction (`HYBRID_ROUTE_MODE=local-only-scoped`) or external holdout data (`H-1`, currently `NOT_MEASURED` with `94` VMMU rows kept sealed). Internal offline scores never substitute for external `H-1`.
