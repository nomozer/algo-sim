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

## 2. Current Verified Product Qualification (`HEAD fc893614b`, `CACHE_VERSION = "183"`)

Receipts: `<storage_root>/evidence/final-acceptance-v1/` (Product HEAD `fc893614b` / `d06affc98` with `0` diff in `backend/app/` vs `3dea17c21`; repo research separation `bd87ce7eb`; backend full-suite & PG16 receipts inherited cleanly from `<storage_root>/evidence/system-finalization-regression-perf-cleanup-v1/`, `ROUTE_D_CACHE_POLICY = "183:route-d:dyn:f2cd2fd2ce5f"`, `backend/cache_identity.lock.json` `abd0af5faff078b3…`).

| Gate / Benchmark | Scope | Result | Key Metrics / Notes |
|---|---|---|---|
| **Backend Pytest (Full, 0 `PYTHONPATH`)** | All `502/502` files (`0` diff in `backend/app/` vs `3dea17c21`, plus post-`bd87ce7eb` doc/hygiene/structure/telemetry guards `89/89 PASS`) | **`15,545` PASS · `0` failed** | `1,864` (non-geometry `121` files) + `5,352` (geometry `190` files) + `8,329` (geometry `191` files) + `10` skipped + `13` xfailed + `40` deselected (`22` `postgres` + `12` `external_evidence` + `6` `@pytest.mark.candidate_freeze`) = **`15,608` exact total**. |
| **Real PostgreSQL 16 (`Gate C`)** | `pytest -m postgres -v` (`0` diff in `backend/app/`, isolated PG16 via `ALGOSIM_PG16_BIN`, Alembic `d3f8b2a1c6e4`) | **`22/22` PASS** | `0` failed, `0` skipped (`301.73 s`); full migration, `alembic check`, restart durability, `FOR UPDATE` concurrency, sharing/RBAC parity. |
| **Frozen Research Verification** | `run_historical_freeze_verification.py` & `--verify-historical` (`d06affc98`) | **PASS (`100%`)** | `verify_hist = True`, `all_passed = True` across `C166` (`309657d25`) and `C177` (`db8a9d873`, `188/188` files, `mismatches = []`); `research-candidate-168` (`0d1251598`), `operator_contract_hash_v2 == "be5d09cbf387319c"`, `VACL_MODE = "off"`. |
| **Docker Linux `4c/4G` (`Gate E`)** | Containerized stack (`docker-compose.yml` checked statically) | **`BLOCKED`** | Windows host `com.docker.service` `Stopped` (`StartType: Manual`, `npipe:////./pipe/dockerDesktopLinuxEngine` unavailable); not simulated. |
| **Frontend Vitest & TypeScript** | `npx tsc -b`, `npx vitest run`, `npm run build` (`d06affc98` + `fc893614b`) | **`228/228` (`2,623/2,623`) PASS** | `0` TS errors, `0` Vitest failures (`11/11` accepted sample construction digests & SVG thumbnails preserved; added TDD exploration drag stale-dimension suppression + non-finite `chart_metric` fail-closed tests `38/38`, direct Three.js `buildObject3D` 3D circle palette verification for `INSCRIBED_CIRCLE` `#D97706` / `CIRCUMSCRIBED_CIRCLE` `#2563EB` `16/16`, and `76/76` targeted geometry suites on `fc893614b`), clean production build (`5.09 s`). |
| **Frontend Script Node Tests** | `node --test "scripts/*.node-test.mjs"` (`d06affc98`) | **`120/120` PASS** | All active script test suites green (`0` failures). |
| **Scene3D Orbit Gate v5** | `p1 / p6 / p7` production dist (`final-acceptance-v1/orbit/ORBIT_GATE.json`) | **`3/3 ĐẠT`** | `382°`, `Z[0,0,1] ‖1.000‖`, `snap = 0`, **`cấp phát = 0`** (GPU-warmed `poolsByDash`), `yên = 0.0°`, `api = 0`. |
| **3D Interactive Drag Perf (Re-verified `d06affc98`)** | Playwright + CDP uncontested (`5` drag scenarios @1x + `@4x CPU throttling` + orbit/step + endurance, `perf-final-verify.json`) | **PASS (`0` rebuild, `0` leak)** | `chop-mat-cau-ngoai-tiep::B@1x`: **`59.5 FPS`**, `frameP95 = 16.8 ms`, `longTasks = 0`, `fullRebuilds = 0`, `alloc = 82 == disp`, `script = 876.7 ms`, `api = 0`; `@4x CPU throttling`: **`32.2 FPS`**, `frameP95 = 83.4 ms`, `fullRebuilds = 0` *(CDP 4x CPU throttle simulation only — NOT a real low-end device measurement and NOT a universal 60 FPS claim)*. `S@1x`, `chop-thiet-dien::B/M@1x`, `lap-phuong::C'@1x`, `orbit_and_step`: **`60.0 FPS`**, `frameP95 = 16.7 ms`, `longTasks = 0`. Endurance: `geometries 126 → 126`, `textures 4 → 4`, `heapMB 91.77 → 88.99`. |
| **Pooled Non-Dev L4 & Negative Audit** | `audit_pooled_nondev_l4_and_negatives.py` (`424` dedup, `0` backend diff) | **`370/370` pos · `53/54` neg/OOS** | **`0` L4 continuity failures**, **`0` premature hijacks**, **`0` empty steps**, `194` multi-plan (`139`×3, `55`×2, `176`×1), `4/4` `FIN_MIX_H3`, `30.54 s`. Legacy `CQ_55_NEG_CYL_CIRCUM` validly served by V3 cylinder circumsphere. |
| **Planner & Adapter Latency** | `benchmark_planner_latency.py` (`170` pos, solo uncontested, `0` backend diff) | **`170/170` · `0` L4** | Uncontended wall **`8.81 s`** (`p50 = 17.95 ms` / `p95 = 107.92 ms` planner, `p50 = 11.37 ms` / `p95 = 41.43 ms` adapter), local HTTP `200/200/200` `["miss","hit","hit"]`, SQL `13` cold → `9` cached, digest `91e7f3fe48c754be…`. |
| **Live `http://localhost:3000` 3D QA (`d06affc98`)** | Real Playwright Chromium (SwiftShader WebGL), 3D-only PNGs (`0` 2D captures, `0` console/page errors) | **PASS (`10` 3D PNGs visually inspected)** | `chop-mat-cau-ngoai-tiep` before/after dragging `B` + `#btn-reset-pos`: verified `AB = 4` suppressed on canvas during drag while `SA = 4` stays, Study Dock `#dock-given-params` keeps original `AB = 4, SA = 4` + `"Các bước theo đề bài gốc"`, reset restores `AB = 4` (`scrubExact = true`, `apiDuringDrag = 0`, `orbitPerf alloc = 0`); live `K.EFGH` & cylinder inspheres (Amber `#D97706`), standalone sphere section (Porcelain `#7C8B9E` + Terracotta `(C)`), pyramid section (cutting plane retired cleanly at Step 8/8), and direct WebGL 3D proof for `INSCRIBED_CIRCLE` (`#D97706`, `1,089` Amber px) & `CIRCUMSCRIBED_CIRCLE` (`#2563EB`, `1,645` Cobalt px); `has2DToggle = false`. |
| **Publication Safety & Docs IA** | `check_publication_safety.py --head`, `audit_docs_information_architecture.py`, `lock_cache_identity.py --verify` | **PASS (`0` tracked violations; `filesystem_clean = False`)** | `0` secret/personal-path leaks (`1,932` scanned), `10/10` Docs IA checks PASS (`13/13` domains, **`97` tracked `docs/` files**, `0e6424a80:docs/research/` removed & blocked, `filesystem_clean = False` transparently reports `18` OS-ACL-locked non-H1 legacy run dirs), `0/120` orphaned fixture subdirs, cache lock `abd0af5faff078b3…` matched. |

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
| **System Consolidation & Regression Prevention** | `6bed59137` | `"183"` | Restored neutral Porcelain `#7C8B9E` + Slate equator for `STANDALONE_SPHERE`, retained essential witnesses across `N-1 → N` while retiring true clutter, relocated root docs into `.github/` & `docs/`, removed `pdf-lib`/dead code/expired research scratchpads (`-4,306` lines), and verified live 3D `N-1`/`N` (`<storage_root>/evidence/system-consolidation-regression-v1/`). |
| **Regression Correction, 3D Perf & Repo Cleanup** | `3dea17c21` (tooling `848f2bd7a`) | `"183"` | Restored official Amber `#D97706` for `INSCRIBED_SPHERE` (shell, equator, radii) across 3D/2D/docs (`8122320f5`), eliminated 3D interactive drag lag (`25.0 → 59.1 FPS` @1x, `8.6 → 25.3 FPS` @4x, `0` shader recompiles, `0` orbit GPU allocs, dynamic `base_right_angles`/`equal_segment_marks` drag sync), retired `39` expired docs-IA wave reports & dead collector (`docs/` `166 → 128` tracked, 36-file SHA-256 verified via immutable Git `433a8a705`), and qualified `15,567` backend + `2,622` Vitest + `3/3` Orbit Gate v5 + live 3D QA (`<storage_root>/evidence/system-finalization-regression-perf-cleanup-v1/`). |
| **Final Acceptance & Release Readiness** | `fc893614b` (`d06affc98`, repo separation `bd87ce7eb`) | `"183"` | Completely removed `0e6424a80:docs/research/` from product repo (`31` tracked files: `8` unique provenance files migrated SHA-256-verified to `research-paper/evidence/provenance/` & `<storage_root>/research/literature-survey-provenance/`, `16` obsolete 5-chapter thesis files & `7` pre-Hybrid docs permanently deleted; tracked `docs/` `128 → 97`, `-68.1%` Git blob bytes), added honest `filesystem_clean = False` ACL reporting, fixed stale canvas given-dimension labels (`AB = 4`) on modified edges during exploration drag with fail-closed `chart_metric` handling (`explorationOriginSceneOf`, `0` backend diff vs `3dea17c21`), added direct 3D WebGL & unit verification for `INSCRIBED_CIRCLE` `#D97706` / `CIRCUMSCRIBED_CIRCLE` `#2563EB`, completed `pymupdf` AGPL-3.0 / SGK license & 3 zero-prod-caller module audits, and re-verified `2,623/2,623` Vitest + `120/120` Node + `3/3` Orbit Gate v5 + uncontested 3D perf + `10` live 3D-only PNGs (`<storage_root>/evidence/final-acceptance-v1/`). |
