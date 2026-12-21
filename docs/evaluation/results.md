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

## 2. Current Verified Product Qualification (`HEAD 6bed59137`, `CACHE_VERSION = "183"`)

Receipts: `<storage_root>/evidence/system-consolidation-regression-v1/` (qualification on `6bed59137`, `ROUTE_D_CACHE_POLICY = "183:route-d:dyn:f2cd2fd2ce5f"`, `backend/cache_identity.lock.json` `abd0af5faff078b3…`).

| Gate / Benchmark | Scope | Result | Key Metrics / Notes |
|---|---|---|---|
| **Backend Pytest (Full, 0 `PYTHONPATH`)** | All `502/502` files (`3` disjoint default shards + affected suite re-verification) | **`15,547` PASS · `0` failed** | `8,299` (geometry 2/2) + `5,382` (geometry 1/2, post-`6bed59137`) + `1,866` (top-level & `semantic_program`, post-repro sync & uncontested cache opt) + `10` skipped + `13` xfailed + `40` deselected (`22` `postgres` + `12` `external_evidence` + `6` `@pytest.mark.candidate_freeze`). `2` obsolete dead-module tests deleted with their dead modules in `3e0cdedf7`. |
| **Real PostgreSQL 16 (`Gate C`)** | `pytest -m postgres -v` (isolated PG16 via `ALGOSIM_PG16_BIN`, Alembic `d3f8b2a1c6e4`) | **`22/22` PASS** | `0` failed, `0` skipped (`335.60 s`); full migration, `alembic check`, restart durability, `FOR UPDATE` concurrency, sharing/RBAC parity. |
| **Frozen Research Verification** | `run_historical_freeze_verification.py` & `--verify-historical` | **PASS (`100%`)** | `verify_hist = True`, `all_passed = True` across `C166` (`309657d25`) and `C177` (`db8a9d873`, `188/188` files, `mismatches = []`); `operator_contract_hash_v2 == "be5d09cbf387319c"`, `VACL_MODE = "off"`. |
| **Docker Linux `4c/4G` (`Gate E`)** | Containerized stack | **`BLOCKED`** | Windows host `com.docker.service` stopped (`npipe:////./pipe/dockerDesktopLinuxEngine` unavailable, `DOCKER_RC = 1`); not simulated. |
| **Frontend Vitest & TypeScript** | `npx tsc -b`, `npx vitest run`, `npm run build` (`c373d9c67`) | **`228/228` (`2,618/2,618`) PASS** | `0` TS errors, `0` Vitest failures (`11/11` accepted sample construction digests & SVG thumbnails preserved; `1` dead `simulation-export.test.ts` removed with dead PDF export subtree), clean production build (`15.02 s`, `SimulationWorkspace 1,007.25 kB`). |
| **Frontend Script Node Tests** | `node --test "scripts/*.node-test.mjs"` | **`120/120` PASS** | All active script test suites green (`0` failures). |
| **Scene3D Orbit Gate v5** | `p1 / p6 / p7` production dist (`ORBIT_GATE.json`) | **`3/3 ĐẠT`** | `382°`, `Z[0,0,1] ‖1.000‖`, `snap = 0`, `alloc = 0`, `yên = 0.0°`, `api = 0`. |
| **Pooled Non-Dev L4 & Negative Audit** | `audit_pooled_nondev_l4_and_negatives.py` (`424` dedup) | **`370/370` pos · `53/54` neg/OOS** | **`0` L4 continuity failures**, **`0` premature hijacks**, **`0` empty steps**, `194` multi-plan (`139`×3, `55`×2, `176`×1), `4/4` `FIN_MIX_H3`, `31.59 s`. Legacy `CQ_55_NEG_CYL_CIRCUM` validly served by V3 cylinder circumsphere. |
| **Planner & Adapter Latency** | `benchmark_planner_latency.py` (`170` pos, solo uncontested on `6bed59137`) | **`170/170` · `0` L4** | Uncontended wall **`8.35 s`** (`p50 = 16.96 ms` / `p95 = 106.94 ms` planner, `p50 = 13.50 ms` / `p95 = 41.40 ms` adapter), local HTTP `200/200/200` `["miss","hit","hit"]`, SQL `13` cold → `9` cached, digest `91e7f3fe48c754be…`. |
| **Live `http://localhost:3000` 3D QA** | Real Playwright Chromium (SwiftShader WebGL), 3D-only PNGs, `0` console/page errors | **PASS (`27` PNGs visually inspected)** | `5` official samples (`S11`, `S06`, `S02`, `S10`, `S09`) + `11` live prompts (`L01`–`L11` covering polyhedron/tetrahedron/cone/cylinder circumspheres & inspheres, sphere `(Σ)` cut, cylinder parallel section, cube hexagon, skew-line distance) at BOTH transition `N-1` & completion `N`, `Cách 1`/`Cách 2`, backward step scrub (`True`), 180° orbit (`api = 0`), history reload (`ok`), unauthenticated `/s/<share_id>` read-only share, `has2DToggle = false` everywhere. |
| **Publication Safety & Docs IA** | `check_publication_safety.py --head`, `audit_docs_information_architecture.py`, `lock_cache_identity.py --verify` | **PASS (`0` violations)** | `0` secret/personal-path leaks (`2,002` scanned), `0` broken canonical links (`13/13` domains, `4` closed root docs, `42` living path refs), `0/120` orphaned fixture subdirs, cache lock `abd0af5faff078b3…` matched. |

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
| **System Consolidation & Regression Prevention** | `6bed59137` | `"183"` | Restored neutral Porcelain `#7C8B9E` + Slate equator for `STANDALONE_SPHERE` distinct from Teal `#0F766E` `INSCRIBED_SPHERE`/`CIRCUMSCRIBED_SPHERE` across 3D/2D/docs (`PHONG_CACH_SCENE3D` single source), retained essential witnesses (`O`, `Δ`, curved/polyhedron sphere basis segments, curved `(P)`) on transitions `N-1 → N` while retiring true clutter & closed-polygon cutting planes, relocated root docs into `.github/` & `docs/`, removed `pdf-lib`/dead code/expired research scratchpads (`-4,306` lines), codified all 9 governance rules + 13 regression detectors, and verified live 3D `N-1`/`N` on `localhost:3000` (`<storage_root>/evidence/system-consolidation-regression-v1/`). |
