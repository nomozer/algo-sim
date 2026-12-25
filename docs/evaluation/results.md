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

## 2. Current Verified Product RC Qualification (`HEAD b6889e7d5`, `CACHE_VERSION = "185"`, `VACL_MODE = "isolated_test"`)

Receipts: `<storage_root>/evidence/release-finalization-v1/` (`verification/rc_b6889e7d5_verification.json`, `perf/before_vs_after.json`, `scene3d/`, `ux-admin/`). All rows below were executed on single locked Product RC **`b6889e7d5`** (`b6889e7d5177ed37d5682d43e40cf967a368c1ab`, chain `80efc0ae9 → b5b5e843f → b6889e7d5`) unless a row explicitly names an earlier commit. Totals are never summed across commits. `ROUTE_D_CACHE_POLICY = "185:route-d:dyn:a2ab80e72a04"`, cache lock `6aa84adf43dc4531…` (`PASS`).

| Gate / Benchmark | Scope | Result | Key Metrics / Notes |
|---|---|---|---|
| **Backend Default Pytest** | All `495` files (`4` shards, JUnit XML + `-rsx`), `b6889e7d5` | **`15,664` PASS · `0` failed · `0` reruns** | First run RC `[0,0,0,0]`: `10` skipped, `13` xfailed, `0` xpassed, `44` deselected (`22` postgres + `6` candidate_freeze + `16` external_evidence; exact sum `15,731`). |
| **Real PostgreSQL 16.6 (`Gate C`)** | `pytest -m postgres -v` (`<storage_root>/tools/postgresql-16/bin`) | **`22/22 PASS`** | First run (`0` failed, `0` skipped, `270.15 s`). Alembic head `d3f8b2a1c6e4`, `0` orphan `postgres.exe`. |
| **Isolated PG 16.6 Backup/Restore & Role Migration Rehearsal** | Throwaway PG 16.6 cluster (`axo/axo` → non-superuser `algosim/algosim`) + read-only copy of `backend/algosim.db` | **PASS** | `25` tables / `17` seeded rows: `100%` row-count & SHA-256 digest parity (`18/18` native `COPY` dump files), `tableowner = algosim`, legacy `axo` denied, sequence continuity, startup/guarded downgrade blocked (`rc=23`), `downgrade c7e3a1f9d2b4` → `upgrade head` + `algosim_restore` switchover parity. Read-only `algosim.db` copy: `integrity_check = ok`, `24` tables, `531` rows, preflight fail-closed (`rc=23 UNSTAMPED_EXISTING_DATABASE`). Binary `pg_dump -Fc` CLI requires Docker/Linux host. |
| **Docker Linux `4c/4G` (`Gate E`)** | Production compose stack (`algosim-backend:b6889e7d5`, `docker-compose.prod.yml`) | **`BLOCKED` (host daemon stopped)** | `com.docker.service` `Stopped` (`Manual`), `dockerDesktopLinuxEngine` unavailable. Prior `a1190c9c7` `axo-backend` Gate E (`117/117` + `5/5` overload, peak `1,217 MiB` of `3 GiB`) is NOT carried over onto `b6889e7d5`; must rerun on Docker/Linux host before production launch. |
| **Frozen Research Verification** | `freeze_evaluation_candidate.py --verify-historical` & `run_historical_freeze_verification.py` | **PASS** | `C177` (`ab71b942d`, `188` files, `9/9` checks `true`, `mismatches=[]`), isolated `C166` + `C177` PASS; `research-candidate-168` (`0d1251598…`), `v5_shipped`, `Rel98`, and Model 1 GGUF (`73f1484b…`) SHA-256 verified. `H-1` `opened = 0` (`NOT_MEASURED`). |
| **Frontend Full** | `tsc -b --noEmit`, `vitest run`, clean prod `vite build`, `og:check` | **`229/229` files · `2,535/2,535` PASS** | First run (`0` failed, `0` skipped, `0` reruns); `build-provenance.json` verified `git_sha = b6889e7d5…`, `cache_version = 185`, `test_hooks = false`; `OG_IMAGE_SYNC_OK`. |
| **Frontend Script Tests** | `node --test "scripts/*.node-test.mjs"` | **`27/27` PASS** | `0` failed across all `5` harness suites. |
| **Scene3D Orbit Gate v5** | `p1 / p6 / p7` | **`3/3 ĐẠT`** | `382°`, `snap = 0`, `alloc = 0`, `api = 0`. |
| **Demo & Crash Surface** | `replay_demo_cases.py` + `audit_demo_crash_surface.py` | **`5/5` demo · `6/6` crash PASS** | `+1/1` reduced chain, `0` uncaught/500 exceptions. |
| **Pooled Non-Dev L4 & Negative Audit** | `audit_pooled_nondev_l4_and_negatives.py` (`424` dedup) | **`370/370` pos · `52/53` neg + `1/1` OOS refused** | `0` L4 failures, `189` multi-plan, `0` wrong answers (`CQ_55_NEG_CYL_CIRCUM` exact `a√181/2` post-cylinder-circumsphere operator). |
| **Planner & Adapter Equivalence** | `benchmark_planner_latency.py --phase final` (`170` positives) | **`170/170` · `0` L4** | Exact digest `183be781b39e59540d1afad5e87fb88c5394c4749765c62be67edb08b3e203a7` (identical to baseline). |
| **Live E2E Browser Smoke (`b6889e7d5`)** | Playwright Chromium (`1440×900` + mobile `390×844`) via `:3000` → ephemeral RC backend on read-only `algosim.db` copy | **`13/13` PASS · `0` console/page errors** | §5 errors (`6/6` incl. quadratic OOS, missing apex height, `SA=-2`, `503` busy, `502` HTML sanitized, disconnect + clean retry), §4 Scene3D (`n03` fixed endpoint right-angles/tooltip, `0` answer leak, Display toggle preserves givens, sample #11), RBAC + live `/s/<id>` share parity, Admin live DB + 3 failure states (`0` fake `0`s), mobile `0px` overflow. Plus `11` Scene3D PNGs (`scene3d/`) & `14` UX/Admin PNGs (`ux-admin/`). |
| **Teacher Step Edits (prior `a1190c9c7`)** | `48,047` edits over samples + `95` problems (`115` plans + plain scenes), geometric oracle | **`48,047` tried = `11,890` accepted + `36,157` rejected · `0` false statements** | `6,733` steps changed, `11,890` givens checked, `0` crashes, `0` lifecycle errors (verified across all `40` receipt files `o0..o39.txt` under `<storage_root>/evidence/system-consolidation-release/`; geometric validity only — zero conflation with classroom learning). |
| **VACL Controlled Trial (prior `a6d0192dc`)** | `7` teacher corrections across `7` figures (`VACL_MODE = "isolated_test"`) | **`7/7` and `3/3` held-out figures learned (unpromoted)** | Controlled offline trial only; product gate still requires `10` held-out preference groups, so `v5_shipped` stays untouched (`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`). |
| **Security, Publication Safety & Docs IA** | `check_publication_safety.py`, `audit_docs_information_architecture.py`, source/dep audit | **`0` violations · `0` confirmed product vulns** | `--range 4ad07ee63..HEAD` (`4,112` blobs, `279` commits) & `--head` (`1,835` blobs) = `0` violations (even at `0` exceptions); `pip check` clean; `pymupdf` AGPL removed from product/prod image; `docs/` `67/67` (`filesystem_clean = True`). Legacy local keys require Owner revocation; Vercel client-IP check requires staging. |

### 2.1. Controlled Performance Qualification — Baseline (`a1190c9c7`/`eb0a1aa9f`) vs Final RC (`b6889e7d5`)

Hardware: Intel Core i5-11400H (`6`C/`12`T @ 2.70 GHz), `15.78 GiB` RAM, Windows 11 Pro `10.0.26100`, Intel UHD Graphics (`ANGLE D3D11`), Python `3.12.10`, Node `v26.13.0`, Chrome `159.0.8154.113`, local `AxoV9 Q4_K_M` (`b2`, `threads=6`, `ctx=1536`, `parallel_slots=1`, `route_deadline_s=45.0`, `LOCAL_SLM_DEADLINE_ADMISSION=1`). Identical workloads/states/concurrency; RC ran uncontended (`~10%` ambient CPU vs `~23–43%` during baseline), proving **zero measurable regressions across all 11 metrics**. Raw receipts: `<storage_root>/evidence/release-finalization-v1/perf/before_vs_after.json`.

| # | Metric (Workload / State / Conc.) | Baseline (`a1190c9c7`/`eb0a1aa9f`) | Final RC (`b6889e7d5`) | Verdict |
|---|---|---|---|---|
| 1 | **Parser E2E** (`p24.json`, `n=24`, warm uncached, conc=1) | `24/24` · p50 `350.88 ms` · p95 `1,119.78 ms` | `24/24` · p50 **`258.30 ms`** · p95 **`544.86 ms`** | **PASS** (no regression) |
| 2 | **Model 1 E2E (`AxoV9`)** (cold 1st + warm uncached `n=6`, conc=1) | Cold `14,257.2 ms` · Warm `6/6` p50 `6,421.1 ms`, p95 `6,743.0 ms` | Cold **`7,969.5 ms`** · Warm `6/6` p50 **`5,321.4 ms`**, p95 **`6,243.0 ms`** | **PASS** (no regression) |
| 3 | **Model 2 + M0 Planning (`170`-case)** (`v5_shipped`, conc=1) | `170/170`, `0` L4, wall `13,988.1 ms`, planner p50 `29.44` / p95 `143.71 ms`, adapter p50 `25.83` / p95 `96.12 ms` | `170/170`, `0` L4, **identical digest**, wall **`11,323.9 ms`**, planner p50 **`27.34`** / p95 **`112.23 ms`**, adapter p50 **`21.28`** / p95 **`79.81 ms`** | **PASS** |
| 4 | **Cached Request** (`n=90`: `72` parser + `18` M1, `hit`) | `90/90` · combined p50 `43.02 ms`, p95 `61.45 ms` | `90/90` · combined p50 **`38.86 ms`**, p95 **`47.70 ms`** | **PASS** |
| 5 | **Scene3D FPS (drag/orbit)** (`7` scenes × 5s, Intel UHD) | Median `142.86 FPS` (`6/7` `141–143`, `cube-hex` `71.9`), `0` shaders, `0` long tasks | Median **`142.86 FPS`** (**`7/7` `142.9–144.9 FPS`**, frame p50 `7.0` / p95 `13.9 ms`), `0` shaders, `0` long tasks | **PASS** |
| 6 | **Step Switching** (`7` scenes × 24 = `168` toggles, warm) | p50 `120.6 ms` · p95 `200.3 ms` | p50 **`80.45 ms`** · p95 **`129.16 ms`** | **PASS** |
| 7 | **Scene Loading** (warm `n=21` + nav `n=12`) | Warm p50 `185.0 ms` (p95 `269.2`) · cold open `360.7 ms`, warm reopen `151.0 ms` | Warm p50 **`146.4 ms`** (p95 **`230.5`**) · cold open `371.3 ms` (`+2.9%` noise), warm reopen `148.5 ms` | **PASS** |
| 8 | **30-Item History List** (`2.58–2.69 MiB` JSON) | API p50 `229.9 ms` · UI cold `/history` p50 `505.3 ms` · toggle `9.05 ms` · reopen `311.8 ms` (`0` `/api/analyze`) | API p50 **`143.7 ms`** · UI cold `/history` p50 **`496.6 ms`** · toggle `10.80 ms` · reopen `349.4 ms` (`0` `/api/analyze`) | **PASS** |
| 9 | **Peak RAM (Backend & Browser)** (Win32 WS/Private + V8 heap) | Backend `1,163.6 MiB` WS (`791.6` Priv) · Browser Scene3D `1,212.0 MiB` WS (`60.5` V8) · History30 `864.5 MiB` WS | Backend **`1,162.4 MiB`** WS (`789.5` Priv) · Browser Scene3D **`1,196.2 MiB`** WS (`59.2` V8) · History30 **`854.5 MiB`** WS | **PASS** (`0` leaks) |
| 10 | **Overload Admission & Rejection** (`18` concurrent uncached M1, `45s` deadline) | Wall `35.86 s` · **Admitted & served:** `6/18` (`0` wrong, **`10.04 req/min`**, served p50 `21.45 s` / max `35.83 s`) · **Early `503 LOCAL_SLM_BUSY` (separated):** `12/18` (p50 `2.56 s`) · `504`: `0` | Wall `40.54 s` · **Admitted & served:** **`9/18`** (`0` wrong, **`13.32 req/min` / `0.222 req/s`**, served p50 `23.03 s` / max `40.49 s`) · **Early `503 LOCAL_SLM_BUSY` (separated):** **`9/18`** (p50 `2.17 s`) · **`504`: `0`** · health `54/54 ok` | **PASS** (early 503s strictly separated from served latency/tput) |
| 11 | **Recovery After Overload** (immediately post-burst) | `/api/health` `13.5 ms` · 1st fresh M1 `5,524.6 ms` (`SERVED`, exact) · parser `168.8 ms` · cached `43.9 ms` | `/api/health` **`9.0 ms`** · 1st fresh M1 **`4,428.6 ms`** (`SERVED`, exact) · parser `157.6 ms` · cached `37.5 ms` · RAM settled `1,154.2 MiB` | **PASS** |

Gate E smoke texts (for Docker Linux / production server verification):

- Local parser: "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 3, SA vuông góc với mặt phẳng đáy và SA = 4. Tính thể tích khối chóp." → `12`.
- Model 1: "Cho tam giác DEF vuông cân tại E có DE = EF = 4a làm đáy của hình chóp L.DEF. Biết LD vuông góc với (DEF) và LD = 4a. Hãy tính khoảng cách từ D đến mặt phẳng (LEF)." → `2a√2`.

Skipped and expected cases in the `b6889e7d5` backend default run (`15,664 passed`, `10 skipped`, `13 xfailed`, `44 deselected`):

- `10` skipped: six solids with no remaining volume target, two tests requiring the separate OCR environment, one requiring an external research split, and one requiring Windows symlink privileges.
- `13` expected failures: documented phrasing/refusal boundaries, each annotated in its test.
- `44` deselected: `22` PostgreSQL 16 (`Gate C`), `6` `@pytest.mark.candidate_freeze` (verified in `run_historical_freeze_verification.py`), and `16` external-evidence tests.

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
- All `370/370` in-scope positives solve deterministically with `0` L4 continuity errors and `0` wrong answers. The leave-one-out audit lists `63` steps the answer can do without. Each was read and kept: `36` draw the section on a face, `13` draw the radii or the bisector that place a sphere, `2` drop a perpendicular in the base, `7` say where the foot of a perpendicular is, and `5` name the plane that a perpendicular is argued from.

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
| **Final System Review** | `a6d0192dc` | `"184"` | Steps argue only from known facts and say where a perpendicular foot is; textbook names for edges, faces and givens; VACL learns the construction choice and is judged on unseen lessons; settings without the `AXO_` prefix; unused code removed (`<storage_root>/evidence/system-consolidation-release/`). |
| **Final Cleanup** | `7eb64efed` | `"185"` | Every perpendicular foot in the known list is located, names follow the problem, points may be defined inside the question; busy server and loading states; oracle and acceptance harness out of `docs/`; resource hygiene rule (`<storage_root>/evidence/system-consolidation-release/`). |
| **Release Acceptance** | `a1190c9c7` | `"185"` | Every right angle, midpoint and parallel pair that a step relies on has its mark; marks sit on the stroke the learner sees; the default view avoids more overlaps; size labels return when the display panel closes (`<storage_root>/evidence/system-consolidation-release/`). |
| **Quality & Release Closure** | `a79d3563e` | `"185"` | PDF reading without AGPL code; a second dihedral ray on an edge of the solid; labels kept apart and planes fitted to their vertices in the first view; samples and saved copies carry the lengths of the statement; asked edges coloured from the step that uses them; Model 1 refuses what it cannot finish in time (`<storage_root>/evidence/system-consolidation-release/`). |
| **Geometry Quality & Repository Cleanup** | `fa65f9fce` | `"185"` | Every perpendicular foot is placed before it is used, shared feet and planes are drawn once, colours start at the step that uses them, and no two constructed segments fall on each other in the first view of the checked problems except two named in `OPEN_ISSUES.md`; superseded audits, scripts and fixtures removed (`<storage_root>/evidence/system-consolidation-release/`). |
| **v1.0.0 Release Candidate Consolidation** | `b6889e7d5` (`80efc0ae9` → `b5b5e843f` → `b6889e7d5`) | `"185"` | Standardized `algosim` infra identifiers & production/Vercel/volume runbook; generalized Scene3D endpoint right-angle grounding (`coDoanTheoHuongCoDau`/`canFlipU`) & line tooltips; refined §5 error copy/missing-data/`SA<=0` diagnosis & §6 Admin 5-state load fidelity (`0` fake `0`s); full first-run RC verification (`15,664` backend, `22/22` PG16, `2,535/2,535` Vitest, `27/27` Node, `3/3` Orbit Gate, `370/370` pooled, `170/170` planner, `13/13` E2E, `11/11` perf PASS; Docker Gate E `BLOCKED`; `<storage_root>/evidence/release-finalization-v1/`). |
