# evaluation/ — Evaluation Results, Reproducibility & Artifact Policy

> Living summary of AlgoSim's evaluation methodology, separated metrics, candidate reproducibility, and preserved benchmark/oracle artifacts. Unreferenced historical debug dumps, redundant `.png`/`.log` screenshots, and obsolete wave reports have been cleaned from Git (`docs_cleanup_inventory.json`); remaining referenced JSON fixtures, manifests, and immutable provenance records under `geometry/` and `semantic-benchmark/` are protected byte-for-byte.

## 1. Layout & Active Owners

| Path | Ownership |
|---|---|
| [`results.md`](results.md) | Reconciled non-dev benchmarks (`424/370`), L6, PQ/Docker, live E2E acceptance, and selective research methodology summary |
| [`reproducibility.md`](reproducibility.md) | Frozen candidate identities (`research-candidate-168`, Candidate `169`/`170`), `cache_identity.lock.json`, and read-only verify commands |
| [`RUN_NAMING.md`](RUN_NAMING.md) | Naming conventions for evaluation scripts and external evidence packages |
| `semantic-benchmark/` | Live [`EVALUATION_CANDIDATE.json`](semantic-benchmark/EVALUATION_CANDIDATE.json), `archive/`, dev benchmark cases & `P1_LIMITATION.md` |
| `geometry/` | Active oracle (`custodian/geometry_oracle.py`), live harness (`harness/live-acceptance/`), and referenced fixture manifests preserved for regression tests |
| `integration/` | Curved-solid regression fixtures referenced by `frontend/scripts/certify-*.mjs` |

## 2. Two Strict Verification Classes (Do Not Mix)

- **Offline Deterministic Qualification:** `0` external AI calls (`audit_pooled_nondev_l4_and_negatives.py`, `full-gate.mjs`, L6 closed-loop, unit/integration suites). Measures symbolic planner, Exact Kernel, Adapter `/4`, Scene3D continuity, and safe fail-closed rejections.
- **Live End-to-End & Independent `H-1`:** Uses live `AxoV9` local SLM extraction (`HYBRID_ROUTE_MODE=local-only-scoped`) or external holdout data (`H-1`, currently `NOT_MEASURED` with `94` VMMU rows kept sealed). Internal offline scores never substitute for external `H-1`.
