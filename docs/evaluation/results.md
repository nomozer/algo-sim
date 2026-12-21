# Evaluation Results & Benchmark Reconciliation

> Single living summary of AlgoSim's verified technical qualification results, separated evaluation classes, and frozen historical baselines. Exact candidate checksums and read-only verification commands live in [`reproducibility.md`](reproducibility.md); detailed historical per-round receipts live under `<storage_root>/evidence/` and Git commit history rather than duplicating full prose logs here.

---

## 1. Strict Metric Separation (Never Conflate)

| Verification Class | Network / AI Calls | Scope & Interpretation |
|---|---|---|
| **Offline Deterministic Qualification** | `0` external calls | Pytest, Vitest, Node harness, Orbit Gate v5, Real PG16 Gate C, Pooled Non-Dev `424/370` L4 audit, `170`-case planner latency. Proves symbolic/exact/presentation/UI correctness on deterministic suites. |
| **Local Live End-to-End (`local-only-scoped`)** | `0` cloud calls (local `AxoV9` GGUF) | `129`-prompt corpus, preregistered unseen prompts (`24`–`28` cases), live Chromium `http://localhost:3000` 3D QA (`11/11` samples, `10/10` history refresh, RBAC `403/200/422`). |
| **Frozen Research Baselines (`C168`–`C177`)** | `0` calls (Git-verified) | Verified byte-exact on authentic freeze commits via `run_historical_freeze_verification.py`. Untouched by post-C177 product work. |
| **External Independent `H-1` & Classroom Impact** | **NOT MEASURED** | `94` VMMU samples remain strictly sealed (`opened = 0`); classroom learning effectiveness and continual-learning research effectiveness remain `NOT_MEASURED` (`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`, even with controlled `VACL_MODE = "isolated_test"` active). Never infer from internal offline or live scores. |

---

## 2. Current Verified Product Qualification (`HEAD b74a81eaf`, `CACHE_VERSION = "183"`, `VACL_MODE = "isolated_test"`)

Receipts: `<storage_root>/evidence/final-release-closure-vacl-v1/` (Product HEAD `b74a81eaf` after `68c880bd4` controlled VACL activation + `f9fe2cd12`/`b74a81eaf` security/trust-boundary hardening + `1587d4555` root `README.md` guide; `ROUTE_D_CACHE_POLICY = "183:route-d:dyn:f2cd2fd2ce5f"`, `backend/cache_identity.lock.json` `abd0af5faff078b3…`, all active-VACL regressions re-executed under default `VACL_MODE = "isolated_test"` without reusing `VACL=off` passes).

| Gate / Benchmark | Scope | Result | Key Metrics / Notes |
|---|---|---|---|
| **Backend Active-VACL Regression (`0` `PYTHONPATH`)** | Affected & core suites under default `VACL_MODE = "isolated_test"` (`68c880bd4` + hardened `f9fe2cd12` / `b74a81eaf`) | **`502` fresh PASS · `0` failed** | `345` core suites (`28` files: all `4` VACL suites incl. upgraded 8-scenario Group F, all `7` step-editor suites, Model 2, cache, structure/hygiene/docs IA/telemetry) + `135` auth/history/account/geometry suites + `22` real PG16 = `502` PASS on `68c880bd4`; re-verified `162/162` VACL/step-editor/RBAC/cache/hygiene + `2/2` PG16 step-editor on `f9fe2cd12` and `18/18` Group F + cache identity on `b74a81eaf` (`15,609` total collected items; full `502`-file non-VACL surface baseline `15,545` PASS on `3dea17c21`). |
| **Real PostgreSQL 16 (`Gate C`)** | `pytest -m postgres -v` under default `VACL_MODE = "isolated_test"` (Alembic `d3f8b2a1c6e4`) | **`22/22` PASS** | `0` failed, `0` skipped (`293.93 s` on `68c880bd4`; step-editor PG16 integration re-verified `2/2 PASS` in `24.52 s` on `f9fe2cd12`). |
| **Frozen Research Verification** | `run_historical_freeze_verification.py` & `--verify-historical` (`68c880bd4`) | **PASS (`100%`)** | `verify_hist = True`, `all_passed = True` across `C166` (`309657d25`) and `C177` (`db8a9d873`, `188/188` files, `mismatches = []`); `research-candidate-168` (`0d1251598`), `operator_contract_hash_v2 == "be5d09cbf387319c"`, shipped `v5_shipped` & frozen `Rel98` byte-for-byte untouched. |
| **Docker Linux `4c/4G` (`Gate E`)** | Containerized stack (`docker-compose.yml` updated with `VACL_MODE=${VACL_MODE:-isolated_test}` + `vacl_state` volume) | **`BLOCKED`** | Windows host `com.docker.service` `Stopped` (`StartType: Manual`, `npipe:////./pipe/dockerDesktopLinuxEngine` unavailable); not simulated. |
| **Frontend Vitest & TypeScript** | `npm run test:wave` (`vitest run && tsc -b && vite build`) | **`228/228` (`2,624/2,624`) PASS** | `0` TS errors, `0` Vitest failures (`68c880bd4`; re-verified `34/34` step-edit/RBAC Vitest + `tsc -b` + clean `vite build` `5.19 s` on `f9fe2cd12`). |
| **Frontend Script Node Tests** | `node --test "scripts/*.node-test.mjs"` (`68c880bd4`) | **`120/120` PASS** | All active script test suites green (`0` failures). |
| **Scene3D Orbit Gate v5** | `p1 / p6 / p7` production dist (`final-release-closure-vacl-v1/orbit/ORBIT_GATE.json`) | **`3/3 ĐẠT`** | `382°`, `Z[0,0,1] ‖1.000‖`, `snap = 0`, **`cấp phát = 0`**, `yên = 0.0°`, `api = 0`; clean production `dist/` rebuilt (`6.55 s`). |
| **Pooled Non-Dev L4 & Negative Audit** | `audit_pooled_nondev_l4_and_negatives.py` under default `VACL_MODE = "isolated_test"` | **`370/370` pos · `53/54` neg/OOS** | **`0` L4 continuity failures**, **`0` premature hijacks**, **`0` empty steps**, `194` multi-plan (`139`×3, `55`×2, `176`×1), `4/4` `FIN_MIX_H3`, `45.85 s`. Legacy `CQ_55_NEG_CYL_CIRCUM` validly served by V3 cylinder circumsphere. |
| **Planner & Adapter Latency** | `benchmark_planner_latency.py` (`170` pos) under default `VACL_MODE = "isolated_test"` | **`170/170` · `0` L4** | Bit-for-bit identical equivalence digest `91e7f3fe48c754be…` (proving `0` serving-runtime drift), HTTP `200/200/200` `["miss","hit","hit"]`, SQL `13` cold → `9` cached (`12.42 s` contended with parallel suites; solo baseline `8.81 s`). |
| **Live `http://localhost:3000` 3D VACL QA (`f9fe2cd12`)** | Real Playwright Chromium (SwiftShader WebGL), isolated QA DB & VACL dir, default `VACL_MODE=isolated_test`, 3D-only PNGs | **PASS (`3` 3D PNGs visually inspected)** | Proved Teacher valid step edit on `chop-mat-cau-ngoai-tiep` (`HTTP 200`, `ingested=true`, `eligible_receipts=1`, honest VACL toast), Teacher deleting dependent step `(α)` (`HTTP 422 MISSING_DEPENDENCY`, `blocked_dependents=["I"]`, inline error banner, `negative_fixtures_count=1`), Live pyramid insphere `S.ABCD` preserving official Amber `#D97706` (`HTTP 200`, `7/7` steps), Student RBAC (`HTTP 403`, `0` pencil buttons), `has2DToggle=false`, `pageErrors=[]`. |
| **Publication Safety & Docs IA** | `check_publication_safety.py --head`, `audit_docs_information_architecture.py`, `lock_cache_identity.py --verify` | **PASS (`0` tracked violations; `filesystem_clean = False`)** | `0` secret/personal-path leaks (`1,933` scanned), `10/10` Docs IA checks PASS (`13/13` domains, `97` tracked `docs/` files, `filesystem_clean = False` honestly reports `18` Windows ACL-locked non-H1 legacy run dirs owned by `<host>\CodexSandboxOffline`), cache lock `abd0af5faff078b3…` matched. |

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
| **Final Acceptance & Release Readiness** | `fc893614b` (`d06affc98`, repo separation `bd87ce7eb`) | `"183"` | Completely removed `0e6424a80:docs/research/` from product repo (`31` tracked files; tracked `docs/` `128 → 97`, `-68.1%` Git blob bytes), added honest `filesystem_clean = False` ACL reporting, fixed stale canvas given-dimension labels (`AB = 4`) on modified edges during exploration drag (`explorationOriginSceneOf`), added direct 3D WebGL & unit verification for `INSCRIBED_CIRCLE` `#D97706` / `CIRCUMSCRIBED_CIRCLE` `#2563EB`, completed `pymupdf` AGPL-3.0 / SGK license & 3 zero-prod-caller module audits (`<storage_root>/evidence/final-acceptance-v1/`). |
| **Final Release Closure & Controlled VACL Activation** | `b74a81eaf` (`1587d4555` README, `68c880bd4` VACL, `f9fe2cd12`/`b74a81eaf` hardening) | `"183"` | Standardized root `README.md` (`81` lines, `# Axo`, verified Windows PowerShell startup); activated controlled `VACL_MODE = "isolated_test"` (zero invented modes, `"off"` zero-I/O kill-switch, fail-closed unknown → `"off"`) with end-to-end `VACLRuntimeService`, server-side Stage 0 dependent-step deletion guard (`MISSING_DEPENDENCY`), geometric-divergence conflict quarantine (`CONFLICT_QUARANTINED`), server-authoritative B7b 98D preference extraction (phrasing-only excluded), multi-family structural-group-disjoint Champion-vs-Challenger evaluation, atomic Admin rollback, domain-separated CSPRNG/HMAC receipts & zero-PII actor digests, preserving shipped `v5_shipped`, frozen `Rel98`/`C177`, and sealed `H-1` byte-for-byte; verified `502` fresh active-VACL backend tests (`22/22` real PG16), `370/370` L4, `170/170` identical digest `91e7f3fe48c754be…`, `2,624/2,624` Vitest, `120/120` Node, `3/3 ĐẠT` Orbit Gate v5, and live `http://localhost:3000` 3D QA (`<storage_root>/evidence/final-release-closure-vacl-v1/`). |
