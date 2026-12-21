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

## 2. Current Verified Product Qualification (`HEAD 5fcead580`, `CACHE_VERSION = "182"`)

Receipts: `<storage_root>/evidence/final-system-acceptance/` (uncontested single-HEAD qualification on `5fcead580`, `ROUTE_D_CACHE_POLICY = "182:route-d:dyn:8df63169b5e6"`, `backend/cache_identity.lock.json` `672b6549ed50a3e4…`).

| Gate / Benchmark | Scope | Result | Key Metrics / Notes |
|---|---|---|---|
| **Backend Pytest (Full, 0 `PYTHONPATH`)** | All `504/504` files (`5` disjoint shards) | **`15,574` PASS · `0` failed** | `15,637` collected = `15,574` PASS + `10` skipped + `13` xfailed + `40` deselected (`22` `postgres` + `12` `external_evidence` + `6` `@pytest.mark.candidate_freeze`). Zero product failures and zero C177 freeze pollution in default `pytest`. |
| **Real PostgreSQL 16 (`Gate C`)** | `pytest -m postgres -v` (isolated PG16, Alembic `d3f8b2a1c6e4`) | **`22/22` PASS** | `0` failed, `0` skipped (`288.66 s`); full migration, `alembic check`, restart durability, `FOR UPDATE` concurrency, sharing/RBAC parity. |
| **Frozen Research Verification** | `run_historical_freeze_verification.py` & `--verify-historical` | **PASS (`100%`)** | `verify_hist = True`, `all_passed = True` across both `C166` (`309657d25`) and `C177` (`db8a9d873`, all `6` freeze tests); `operator_contract_hash_v2 == "be5d09cbf387319c"`, `VACL_MODE = "off"`. |
| **Docker Linux `4c/4G` (`Gate E`)** | Containerized stack | **`BLOCKED`** | Windows host `com.docker.service` stopped (`npipe:////./pipe/dockerDesktopLinuxEngine` unavailable, exit `1`); not simulated. |
| **Frontend Vitest & TypeScript** | `npx tsc -b`, `npx vitest run`, `npm run build` | **`229/229` (`2,621/2,621`) PASS** | `0` TS errors, `0` Vitest failures (`11/11` accepted sample construction digests & SVG thumbnails preserved), clean production build (`SimulationWorkspace 1,006.70 kB`). |
| **Frontend Script Node Tests** | `node --test "scripts/*.node-test.mjs"` | **`120/120` PASS** | All `7` active script test suites green (`0` failures, `3.32 s`). |
| **Scene3D Orbit Gate v5** | `p1 / p6 / p7` production dist (`ORBIT_GATE.json`) | **`3/3 ĐẠT`** | `382°`, `Z[0,0,1] ‖1.000‖`, `snap = 0`, `alloc = 0`, `yên = 0.0°`, `api = 0`. |
| **Pooled Non-Dev L4 & Negative Audit** | `audit_pooled_nondev_l4_and_negatives.py` (`424` dedup) | **`370/370` pos · `53/54` neg/OOS** | **`0` L4 continuity failures**, **`0` premature hijacks**, **`0` empty steps**, `194` multi-plan, `4/4` `FIN_MIX_H3`, `21.22 s`, `0` unused `ProofGraph` nodes (`55` step-LOO items: `13` witness + `36` section trace + `6` explicit `op.project_point_to_plane` altitude witnesses replacing opaque `op.project_line_to_plane`). Legacy `CQ_55_NEG_CYL_CIRCUM` validly served by V3 cylinder circumsphere. |
| **Planner & Adapter Latency** | `benchmark_planner_latency.py --phase final` (`170` pos) | **`170/170` · `0` L4** | Uncontended wall **`5.63 s`** (`p50 = 11.67 ms` / `p95 = 75.75 ms` planner, `p50 = 8.46 ms` / `p95 = 25.25 ms` adapter), local HTTP `200/200/200` `["miss","hit","hit"]`, SQL `13` cold → `9` cached, digest `78fbb8d974a1fa31…`. |
| **Preregistered Unseen Generalization** | `24` brand-new Vietnamese prompts (`20` pos + `4` neg, disjoint from dev/`H-1`) + live unseen `(Ω)` & `P.EFGH` | **`24/24` + `2/2` live unseen** | Historical blind Run 1 (`494716418`): `23/24` → post-fix `24/24`; live unseen `(Ω)` sphere-cut & `P.EFGH` altitude projection verified visually in 3D on `localhost:3000`. |
| **Live `http://localhost:3000` 3D QA** | Real Playwright Chromium (SwiftShader WebGL), 3D-only PNGs, `0` page/console errors | **PASS (`36` PNGs inspected)** | `11/11` public samples (`has2DToggle = false`), `11/11` live/unseen failure classes (unified Sphere Teal `#0F766E`, cylinder prose, cone/cylinder insphere, regular & vertical pyramid circumsphere, skew lines, pyramid section, `(Ω)`, `P.EFGH`, cuboid dihedral), `4/4` 180° orbit pairs (`apiCalls = 0`), interactive controls, history reload, and unauthenticated `/s/<share_id>` read-only multi-plan parity (`Cách 1`/`Cách 2`, `0` answer leaks). |
| **Publication Safety & Docs IA** | `check_publication_safety.py --head`, `audit_docs_information_architecture.py`, `lock_cache_identity.py --verify` | **PASS (`0` violations)** | `0` secret/personal-path leaks (`2,018` scanned), `0` broken canonical links, `0/120` orphaned fixture subdirs, cache lock `672b6549ed50a3e4…` matched. |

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
| **Repository Consolidation** | `f8ce1de55` (`0` product diff vs `51bbc7438`) | `"181"` | Eliminated root `tests/`, `backend/experimental/`, 18 campaign `eval_tools/` dirs, dead scripts, redundant thesis PNGs & expired pilot reports; compacted living docs while preserving `100%` of frozen baselines and valuable tests. |
| **Final Root-Cause & Release Readiness** | `5fcead580` | `"182"` | Unified Sphere Teal (`#0F766E`) & 2D Amber `INSCRIBED_CIRCLE`, Single-Stroke Priority (`3.5` radius), symbol/endpoint lifecycle closure, cylinder/cone pedagogy & Greek `(Ω)`/`I_1`, Share/Library multi-plan parity, SQLite `history_hidden_at` compat, `@pytest.mark.candidate_freeze` separation (`15,574` PASS / `0` failed), orphaned fixture cleanup (`0/120`), `SECURITY.md` + `CITATION.cff` (`<storage_root>/evidence/final-system-acceptance/`). |
