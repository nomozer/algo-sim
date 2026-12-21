# Evaluation Results & Benchmark Reconciliation

> Single living summary of AlgoSim's verified technical qualification results, separated evaluation classes, and frozen historical baselines. Exact candidate checksums and read-only verification commands live in [`reproducibility.md`](reproducibility.md); detailed historical per-round receipts live under `<storage_root>/evidence/` and Git commit history rather than duplicating full prose logs here.

---

## 1. Strict Metric Separation (Never Conflate)

| Verification Class | Network / AI Calls | Scope & Interpretation |
|---|---|---|
| **Offline Deterministic Qualification** | `0` external calls | Pytest, Vitest, Node harness, Orbit Gate v5, Real PG16 Gate C, Pooled Non-Dev `424/370` L4 audit, `170`-case planner latency. Proves symbolic/exact/presentation/UI correctness on deterministic suites. |
| **Local Live End-to-End (`local-only-scoped`)** | `0` cloud calls (local `AxoV9` GGUF) | `129`-prompt corpus, preregistered unseen prompts (`24`–`28` cases), live Chromium `http://localhost:3000` 3D QA (`11/11` samples, `10/10` history refresh, RBAC `403/200/422`). |
| **Frozen Research Baselines (`C168`–`C177`)** | `0` calls (Git-verified) | Verified byte-exact on authentic freeze commits via `run_historical_freeze_verification.py`. Untouched by post-C177 product work. |
| **External Independent `H-1` & Classroom Impact** | **NOT MEASURED** | `94` VMMU samples remain strictly sealed (`opened = 0`); classroom learning effectiveness is `NOT_MEASURED` (`VACL_MODE = "off"`). Never infer from internal offline or live scores. |

---

## 2. Current Verified Product Qualification (`HEAD 51bbc7438`, `CACHE_VERSION = "181"`)

Receipts: `<storage_root>/evidence/root-cause-consolidation-v1/` (plus post-cleanup structural verification on local `main` with `0` diff under `backend/app/` and non-test `frontend/src/`).

| Gate / Benchmark | Scope | Result | Key Metrics / Notes |
|---|---|---|---|
| **Backend Pytest (Full, 0 `PYTHONPATH`)** | Disjoint shards, full repo suite | **0 product failures** | On `51bbc7438`: `16,674` collected = `16,600` PASS + `16` untouched frozen C177 checks + `10` skipped + `13` xfailed + `35` deselected (`22` postgres + `13` external_evidence). Post-cleanup suite re-verified with `0` lost valuable tests and `0` collection errors. |
| **Real PostgreSQL 16 (`Gate C`)** | `pytest -m postgres -v` (isolated PG16, Alembic `d3f8b2a1c6e4`) | **`22/22` PASS** | `0` failed, `0` skipped (`487.77 s`); full migration, `alembic check`, restart durability, `FOR UPDATE` concurrency, sharing/RBAC parity. |
| **Frozen Research Verification** | `run_historical_freeze_verification.py` | **PASS (`100%`)** | `verify_hist = True`, `all_passed = True`; `operator_contract_hash_v2 == "be5d09cbf387319c"`, `VACL_MODE = "off"`. |
| **Docker Linux `4c/4G` (`Gate E`)** | Containerized stack | **`BLOCKED`** | Windows host `com.docker.service` stopped (`dockerDesktopLinuxEngine` unavailable); not simulated. |
| **Frontend Vitest & TypeScript** | `npx tsc -b`, `npx vitest run`, `npm run build` | **`229/229` (`2,617/2,617`) PASS** | `0` TS errors, `0` Vitest failures (`11/11` accepted sample construction digests & SVG thumbnails preserved), clean production build (`SimulationWorkspace 1,004.25 kB`). |
| **Frontend Script Node Tests** | `node --test "scripts/*.node-test.mjs"` | **`120/120` PASS** | All 7 active script test suites green (`0` failures after retiring un-adopted `section-role-oracle.node-test.mjs`). |
| **Scene3D Orbit Gate v5** | `p1 / p6 / p7` production dist | **`3/3 ĐẠT`** | `382°`, `Z[0,0,1] ‖1.000‖`, `snap = 0`, `alloc = 0`, `yên = 0.0°`, `api = 0`. |
| **Pooled Non-Dev L4 & Negative Audit** | `audit_pooled_nondev_l4_and_negatives.py` (`424` dedup) | **`370/370` pos · `53/54` neg/OOS** | **`0` L4 continuity failures**, **`0` premature hijacks**, **`0` empty steps**, `194` multi-plan, `4/4` `FIN_MIX_H3`, `49` LOO (`0` redundant math nodes, `0` aux-plane highlights). Single newly-served legacy negative (`CQ_55_NEG_CYL_CIRCUM`) is validly served by V3 cylinder circumsphere. |
| **Planner & Adapter Latency** | `benchmark_planner_latency.py --phase final` (`170` pos) | **`170/170` · `0` L4** | Uncontended wall `5.5–8.7 s` (`p50 ~12–22 ms` planner, `p50 ~8–16 ms` adapter), local HTTP `200/200/200` `["miss","hit","hit"]`, SQL `13` cold → `9` cached. |
| **Preregistered Unseen Generalization** | `24` brand-new Vietnamese prompts (`20` pos + `4` neg, disjoint from dev/`H-1`) | **`23/24` blind → `24/24` post-fix** | Blind Run 1 (`494716418`): `19/20` pos + `4/4` neg (`0` continuity errors, `0` false serves; sole miss `UNSEEN_RR18` named sphere `(S)`). Run 2 post-fix (`8bbc0c2e7`): `24/24` (`100%`). |
| **Live `http://localhost:3000` 3D QA** | Real Chromium, 3D-only PNGs, `0` external requests, `0` page errors | **PASS** | `11/11` public samples (`toggle2d3d = false`, `0` flagged), `10/10` history refresh scenarios (`S1..S10`), `36/36` reported/curved/Greek `(Σ)`/multi-plan/unseen/negative cases, `4/4` 180° front-vs-back orbit pairs, Teacher RBAC `403/200/422`, direct visual inspection of `33` 3D PNGs. |
| **Publication Safety & Docs IA** | `check_publication_safety.py --head`, `audit_docs_information_architecture.py` | **PASS (`0` violations)** | `0` secret/personal-path leaks, `0` broken canonical links, `0` `.pyc`/empty-dir violations outside Windows ACL allowlists. |

---

## 3. Reconciled Pooled Non-Dev Denominators (`424` Deduplicated Cases)

| Cohort | Total | In-Scope Positives | True Negatives | OOS Boundaries |
|---|---:|---:|---:|---:|
| `Holdout150` | 150 | 120 | 30 | 0 |
| `Fresh64` | 58 | 52 | 6 | 0 |
| `Fresh38_planner` | 31 | 28 | 3 | 0 |
| `Fresh56` | 56 | 50 | 6 | 0 |
| `Prosp75` | 75 | 75 | 0 | 0 |
| `CPPFV_IH` | 20 | 17 | 3 | 0 |
| `SPCSC_IQ` | 16 | 13 | 2 | 1 |
| `GACLQ_EVAL` | 18 | 15 | 3 | 0 |
| **Total (Deduplicated)** | **424** | **370** | **53** | **1** |

- `SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL` is the documented out-of-scope boundary (`(90°, 180°]` directed obtuse dihedral → `UNSUPPORTED_OPERATOR`).
- All `370/370` in-scope positives solve deterministically with `0` L4 continuity errors and `0` redundant/unused mathematical nodes (`LOO = 49`: `13` witness scaffolds + `36` section/face trace decompositions).

---

## 4. Historical Baseline Progression (Compact Reference)

| Milestone | Commit / Tag | `CACHE_VERSION` | Key Outcome (Evidence Pointer) |
|---|---|---:|---|
| **Candidate 168** | `research-candidate-168` (`0d1251598`) | `"168"` | Pre-finalization frozen research reference (`187` measured files, `reproducibility.md`). |
| **Candidate 175** | `6381ef782` | `"175"` | Construction integrity closure, `170/170` latency `6.35 s`, `docs/` link-safe restructuring. |
| **Candidate 176** | `209ae2f35` | `"176"` | Step-gated witness roles (`R1/V1/S1`) and runtime/docs decoupling. |
| **Candidate 177** | `db8a9d873` | `"180"` | Last frozen research candidate (`188` files, T3 PASS `16,886` pytest, PG16 `22/22`, Orbit Gate PASS). |
| **Product Consolidation** | `51bbc7438` | `"181"` | Unified 4-axis 3D rendering, V3 curved-solid composites, Greek `(Σ)`, cross-plan label/prose sync, lazy history refresh (`10/10`), `-38.7%` adapter speedup (`_exact_sqrt_parts`), `0` `PYTHONPATH` workarounds (`<storage_root>/evidence/root-cause-consolidation-v1/`). |
| **Repository Consolidation** | Current local `main` (`0` product diff vs `51bbc7438`) | `"181"` | Eliminated root `tests/`, `backend/experimental/`, 18 campaign `eval_tools/` dirs, dead scripts, redundant thesis PNGs & expired pilot reports; compacted living docs while preserving `100%` of frozen baselines and valuable tests. |
