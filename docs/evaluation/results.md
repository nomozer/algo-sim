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

## 2. Current Verified Product Qualification (`HEAD 11a2d562b`, `CACHE_VERSION = "183"`, `VACL_MODE = "isolated_test"`)

Receipts: `<storage_root>/evidence/system-consolidation-release/`. All rows were measured on `11a2d562b` unless a row names another commit; totals are not added up across commits. `ROUTE_D_CACHE_POLICY = "183:route-d:dyn:f2cd2fd2ce5f"`, cache lock `abd0af5faff078b3…`.

| Gate / Benchmark | Scope | Result | Key Metrics / Notes |
|---|---|---|---|
| **Backend** | Full default `pytest` in four parallel shards | **`15,628` PASS · `0` failed** | `15,651` tests, `23` skipped/expected failures, `14 min 51 s`. Baseline `4b746b547`: `15,569` tests with `4` failures. |
| **Real PostgreSQL 16 (`Gate C`)** | `pytest -m postgres` on `postgres:16-alpine` | **`22/22 PASS`** | `315.87 s`, Alembic head `d3f8b2a1c6e4`. |
| **Docker Linux `4c/4G` (`Gate E`)** | Production compose stack on local Docker, image built from the final backend | **PASS** | `97/97` checks in five stages: public edge `31`, accounts `18`, answers `11`, VACL `16`, recovery `21`. Parser: 24 problems at 8 at once all right, median `0.65 s`. Model 1: 4 at once all right within `38 s`; 8 at once gave 6 right and 2 controlled `504`, none wrong. Backend peak `1,208 MiB` of `3 GiB`, no OOM, no restart; whole stack `904 MiB`. A VACL cycle took `1.6 s` and left answers as fast as before (`0.149 s` vs `0.155 s`). A missing or altered model file is refused with `503`. Backup and restore passed on an earlier image and were not repeated on this one. |
| **Frozen Research Verification** | `run_historical_freeze_verification.py` | **PASS** | `C166` and `C177` on their own commits; `v5_shipped`, `Rel98` and `research-candidate-168` unchanged. |
| **Frontend** | `vitest run`, `tsc -b`, `vite build` | **`228` files, `2,629/2,629` PASS** | `0` type errors with a forced full check; production build succeeds. |
| **Frontend script tests** | `node --test "scripts/*.node-test.mjs"` | **`120/120` PASS** | Not part of any other tier. |
| **Scene3D Orbit Gate v5** | `p1 / p6 / p7`, own production build | **`3/3 ĐẠT`** | `382°`, `snap = 0`, `cấp phát = 0`, `api = 0`. |
| **Interactive performance** | Eight alternating runs, `4b746b547` vs `679c7ed9c`, seven scenes, Intel UHD | **No measurable regression** | `143–145` FPS on both; step change median `66 → 65 ms`, p95 `109 → 101 ms`; `0` errors. |
| **Pooled Non-Dev L4 & Negative Audit** | `audit_pooled_nondev_l4_and_negatives.py` | **`370/370` positives · `52/53` negatives + `1/1` OOS refused** | `0` L4 failures, `0` wrong answers. The remaining negative, `CQ_55_NEG_CYL_CIRCUM`, predates the cylinder circumsphere operator: it is now solved, and `a√181/2` equals the closed form. Its label was left unchanged. |
| **Planner & Adapter Equivalence** | `benchmark_planner_latency.py` (`170` positives) | **`170/170` · `0` L4** | Digest `91e7f3fe48c754be…`, the same as on `4b746b547`, so the planner and adapter return exactly what they did before this work. Solo wall time `7.1 s`. |
| **Teacher step edits** | `14,528` edits over the served constructions and samples, checked by an independent oracle | **`0` false statements, `0` wrong step windows** | Same `1,272` accepted edits on both versions; before the fix `365` of them kept a sign or relation that was no longer true and `334` showed or hid something at the wrong step. The names and values stated beside a measured quantity were checked on `330` accepted sample edits: `0` stale. |
| **Browser checks** | Real Chromium on the production build | **PASS** | Camera `10/10`, scene consistency `41/41`, two tabs `8/8`, session required `2/2`, dynamic construction `8/8`; reload by address `8/8` on `2023f4e62` (same `frontend/src`). |
| **Live 3D problems and roles** | 18 problems typed into the app; guest, student, teacher, admin | **PASS** | `15` solved correctly, `3` refused safely (the same `3` as on the baseline: `CURVED_RELATION_UNSUPPORTED`, `MISSING_DIMENSION`, `AMBIGUOUS_FACT`). Role checks `47/47`; no page error and no request left the computer. |
| **Security** | Focused review of the branch, `npm audit`, OSV | **No confirmed finding** | `0` production npm advisories; `pillow` GHSA-rr9w-vmjp-9cg9 concerns `ImageMath`, which the product does not use. |
| **Publication Safety & Docs IA** | `check_publication_safety.py --head`, `audit_docs_information_architecture.py`, `lock_cache_identity.py --verify` | **PASS (`filesystem_clean = False`)** | `0` violations in `1,937` scanned files; docs audit passes with `98` tracked files, `0` broken links and `0` scripts writing into the checkout. `filesystem_clean` stays `False` until the Owner runs the cleanup of the ACL-locked folders. |

Gate E smoke texts:

- Local parser: "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 3, SA vuông góc với mặt phẳng đáy và SA = 4. Tính thể tích khối chóp." → `12`.
- Model 1: "Cho tam giác DEF vuông cân tại E có DE = EF = 4a làm đáy của hình chóp L.DEF. Biết LD vuông góc với (DEF) và LD = 4a. Hãy tính khoảng cách từ D đến mặt phẳng (LEF)." → `2a√2`.

Not covered by a browser check since `verify-hybrid-product-e2e.mjs` was retired (it drove a removed interface): the clarification card, the `503` banner and its recovery. Vitest still covers their components. In the deployment runbook, the backup, restore and admin commands have not been run exactly as written; backup and restore were exercised by the Gate E recovery stage on an earlier image.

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
| **System Consolidation & Deployment Readiness** | `11a2d562b` | `"183"` | One storage root with checksum-verified models and data; production compose stack, health/readiness and runbook proven by Gate E; VACL feedback durable, withdrawable and tamper-resistant; step edits keep signs, relations and step windows true; reload stays on the problem in the address (`<storage_root>/evidence/system-consolidation-release/`). |
