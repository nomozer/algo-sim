# CURRENT_STATE.md — AlgoSim Single Living Handoff Document

> `DOCUMENTATION_COMMIT_ROLE = SELF` — Single authoritative current-state handoff for developers, coding agents, and reviewers. Always update in place; never stack per-round report recaps or create `CURRENT_STATE_V2.md` / `HANDOFF.md` / `REPORT.md`. Detailed benchmark tables live in [`evaluation/results.md`](evaluation/results.md), candidate checksums in [`evaluation/reproducibility.md`](evaluation/reproducibility.md), historical milestones in [`reference/changelog.md`](reference/changelog.md), and active open items in [`OPEN_ISSUES.md`](OPEN_ISSUES.md).

---

## 1. Revision Identities & Readiness Matrix

### Three Strictly Separated Revisions (Zero Conflation)
1. **Frozen Research Baseline (`EVALUATION_CANDIDATE.json`, untouched):** Candidate **`177`**, `CACHE_VERSION = "180"`, Product `ab71b942d34cdbb05480a51e2ec4289eb94dd974` (on backend `37eb798a8`), Freeze `db8a9d8737e4f60122a416d314464ea1d9e37c9f` (`188` measured files, `tree_hash = f35e00d7ffb23e716d0f5ac71de4ac4f49a3a004c74e88cfa3bd26ea18705dce`, `SEALED = DA_NIEM_PHONG`). Verified `100%` PASS on its authentic frozen commit via `backend/scripts/run_historical_freeze_verification.py`. Preserved references: `research-candidate-168` (`0d12515989a7863344449bf13f0c8af72acb1098`) and Candidates `169`–`177` ([`evaluation/reproducibility.md`](evaluation/reproducibility.md)).
2. **Verified Product Code HEAD (local `main`, unpushed, unfrozen):** **`fc893614bd4b33a6b238b6407a37849c3492512d`** (`fc893614b`; `0` diff in `backend/app/` vs `3dea17c21`, repo research separation `bd87ce7eb`), `CACHE_VERSION = "183"`, `ROUTE_D_CACHE_POLICY = "183:route-d:dyn:f2cd2fd2ce5f"`, `backend/cache_identity.lock.json` verified PASS (`semantic_environment_hash = abd0af5faff078b3…`).
3. **Documentation HEAD:** `DOCUMENTATION_COMMIT_ROLE = SELF` (living-documentation sync commit on local `main`, preserving `0` product diff vs `fc893614b`).

### Six Strictly Separated Readiness Statuses
| Dimension | Status | Grounded Basis |
|---|---|---|
| **Local Technical Acceptance (`fc893614b`)** | **PASS** | `0` failures across `502/502` backend test files (`15,545` default PASS + `22` real PG16 = `15,567` PASS, `0` diff in `backend/app/` vs `3dea17c21` + `89/89` post-separation doc/hygiene/structure/telemetry guards), Historical Freeze `PASS` (`C166` + `C177`), Frontend `tsc -b` + Vitest `228/228` (`2,623/2,623` on `d06affc98` + `76/76` targeted on `fc893614b`), Node script `120/120`, clean `vite build` (`5.09 s`), Orbit Gate v5 `3/3 ĐẠT` (`cấp phát = 0`), Pooled `370/370` (`0` L4), Solo Latency `170/170` (`8.81 s`, `0` L4), uncontested 3D drag perf (`59.5 FPS @1x` / `32.2 FPS @4x CPU throttling` simulation — NOT real low-end device or universal 60 FPS claim — `0` long tasks, `0` fullRebuilds, `0` API calls, `0` GPU/heap leak), and live `http://localhost:3000` 3D-only QA (`10` 3D PNGs visually verified incl. drag/restore `AB = 4` honesty & WebGL RGB proof for `INSCRIBED_CIRCLE` `#D97706` / `CIRCUMSCRIBED_CIRCLE` `#2563EB`, `0` console/page errors). |
| **Infrastructure Qualification** | **PARTIAL** | Real PostgreSQL 16 Gate C **`22/22 PASS`** (`301.73 s`, Alembic head `d3f8b2a1c6e4`, `0` backend diff); Docker Linux `4c/4G` Gate E **`BLOCKED`** on Windows host (`com.docker.service` `Stopped`/`Manual`, pipe `dockerDesktopLinuxEngine` unavailable; not simulated). |
| **Owner Acceptance** | **PENDING** | Awaiting Owner review on local `main` (`http://localhost:3000`, 3D & perf evidence under `<storage_root>/evidence/final-acceptance-v1/`), plus decisions on `LICENSE`/`pymupdf` (AGPL-3.0) + SGK copyright, `3` test-coupled zero-prod-caller modules, and Administrator cleanup of `18` OS-ACL-locked legacy run dirs ([`OPEN_ISSUES.md`](OPEN_ISSUES.md)). |
| **Release Readiness (`v1.0.0`)** | **CONDITIONAL / NOT RELEASED** | Requires Docker Linux `4c/4G` Gate E + Owner `LICENSE`/acceptance decisions (+ optional Candidate re-freeze/tag & elevated ACL cleanup); zero `git push`, `merge`, or `tag`. |
| **Production Deployment** | **NOT DEPLOYED** | Production backend `NOT DEPLOYED` (`PRODUCTION_DEPLOYMENT_VERIFIED = NO`, `BACKEND_DEPLOYMENT_PENDING = true`; frontend Vercel live at `https://hoclieu.tech`). |
| **Scientific & Classroom Evaluation** | **NOT MEASURED** | External Independent `H-1` **`NOT_MEASURED`** (`94` sealed VMMU, `opened = 0`); Classroom Learning Effectiveness **`NOT_MEASURED`** (`VACL_MODE = "off"`). |

---

## 2. Runtime Architecture & Effective Configuration (`Hybrid /4`)

- **Pipeline (`POST /api/analyze`):**
  `Vietnamese Problem → Model 1 (TypedFactNext /2) → Source Gate (registry.kiem_nguon) → FactGraph & Goal-Directed Planner /26 (M0 + Model 2) → Exact Kernel /24 (Fraction, Radical, Metric Gram) → Adapter /4 & Continuity (presentation_adapter.py, educational_presentation.py, construction_continuity.py) → Primary 3D Scene3D (+ Read-Only 2D Library Illustrations)`
- **Default Route (`HYBRID_ROUTE_MODE`):** `local-only-scoped` (`ALLOW_LIVE_AI = "0"`, `0` cloud AI calls). Discontinued cloud/legacy modes (`live`, `local-first`, `local-shadow`, `off`) fail closed HTTP `503 INVALID_HYBRID_ROUTE_MODE`.
- **Models & Policies:**
  - **Model 1:** `AxoV9 Q4_K_M` (`Qwen3-0.6B` local GGUF via `llama.cpp`, resolved via `backend/app/runtime_paths.py::resolve_local_slm_cache_dir()`).
  - **Planner & Model 2:** Symbolic `M0` (`DEFAULT_SEARCH_ENGINE = "optimized"`, `max_plans = 3`, ranked by `(unlocated_spatial_feet, score_tuple)`) + `Model 2` (`DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, `Rel98` preserved, `VACL_MODE = "off"`).
  - **Ingestion (`TEXT_ONLY_LOCAL_MODEL1`):** Plain text, `.docx`, and text-layer `.pdf` locally; image OCR runs independently outside v1.0.0 scope (HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED`).
  - **Compatibility:** `LLM_ONLY`, `Adapter /3`, and `Compiler C` are deleted (`LEGACY_EXECUTION_RETIRED = YES`); `semantic_program/route.py::verify_and_compile` (`RequestContract`) remains internal (`COMPATIBILITY_REQUIRED`).
- **3D vs 2D Role Boundary:** **3D (`Scene3D`)** is the sole spatial construction simulator in `SimulationWorkspace.tsx` (no 2D/3D workspace toggle); **2D (`IllustrationRenderer`)** serves static library card thumbnails only (`LibraryView` / `SamplePreview`). Live problems, `11/11` accepted public library samples, saved history, and `/s/<share_id>` shares all run on one unified semantic/visual contract ([`frontend/design-system.md`](frontend/design-system.md)).

---

## 3. Single-Owner Repository Layout (Consolidated)

| Scope | Canonical Owner | Policy |
|---|---|---|
| **Product Code** | `backend/app/`, `frontend/src/` | Strict `Hybrid /4` runtime, zero hardcoded case/vertex logic; verified at `fc893614b` (`0` diff in `backend/app/` vs `3dea17c21`, `CACHE_VERSION = "183"`). |
| **Testing & Active Fixtures** | `backend/tests/` (+ `backend/tests/fixtures/`), `frontend/src/**/*.test.*` (+ `frontend/tests/fixtures/`), `frontend/scripts/*.node-test.mjs` | Root `tests/` and `backend/experimental/` are **completely deleted**; `0/120` orphaned fixture subdirs; `6` pure `C177` freeze checks cleanly separated via `@pytest.mark.candidate_freeze` and executed on authentic freeze snapshots by `run_historical_freeze_verification.py`. |
| **Reusable Eval Tools** | `backend/scripts/`, `backend/scripts/eval_tools/` (`benchmark_workloads.py`, `common_io.py`, `legacy_paths.py`, `output_paths.py`, `presentation/educational_rubric.py`, active domain oracles), `frontend/scripts/` | All campaign `*_common.py` chains, duplicate `scene_oracle.py`, and dead campaign/pilot/collector scripts (`collect_docs_provenance_evidence.py`, SLM-v5–v9) removed. All eval script outputs resolve out of Git to `<storage_root>/evidence/script-runs/`. |
| **Living Docs & Frozen Research** | `docs/` (`97` tracked files: closed 4-file root + 7 subdirs, `docs/reference/changelog.md`, `docs/frontend/design-system.md`), `AGENTS.md`, `.github/{SECURITY,CONTRIBUTING}.md`, `CITATION.cff` | 3-root separation enforced (`algo-sim/` product repo vs `research-paper/` 3-chapter thesis & paper vs `<storage_root>/` models/datasets/evidence). `0e6424a80:docs/research/` completely removed (`8` unique provenance files SHA-256-migrated, `16` obsolete 5-chapter thesis & `7` pre-Hybrid files permanently deleted) and blocked from reappearing. `audit_docs_hygiene` honestly reports `filesystem_clean = False` for `18` OS-ACL-locked non-H1 run dirs (`0` tracked). Immutable frozen baselines (`EVALUATION_CANDIDATE.json`, `archive/prior-EVALUATION_CANDIDATE-{168..170}.json`, `sealed/`, `holdout/`, `hybrid-independent-h1/`, `model-variance-evidence-provenance-repair/`) preserved byte-for-byte. |
| **Code Navigation** | `graphify-out/` (gitignored, rebuilt via `graphify update . --force`) | Sole code index (`docs/CODE_INDEX.md` permanently retired; `28,350` nodes, `89,328` edges, `515` communities). |

---

## 4. Key Implemented Product Capabilities (`HEAD fc893614b`)

- **Exact-Rational Construction, Pedagogy & Notation:** Full Dynamic Construction across polyhedra, cross-sections (Strategies A3/B/C with operation-grouped traces, accurate `kéo dài` prose, and zero premature edges), distances/angles/dihedrals (non-circular Gram-verified rationales), polyhedron/cone/cylinder inspheres & circumspheres (`operator_contract_hash_v2 == "be5d09cbf387319c"`, V3 operators via `curved.KHOI_CONG`, accurate cylinder/cone terminology), multi-plan ranking/dedup (`mid_on_axis` → vertical altitude edge, symmetric base dedup, opaque skew-foot penalty), and preserved Greek/subscript symbols (`(Σ)`, `(Ω)`, `(C)`, `I_1`).
- **Official Semantic Color Roles (`PHONG_CACH_SCENE3D` Single Source of Truth) & Unified Step/Completion Retention:** Strict Geometry-Type vs Semantic-Role separation across 3D & 2D (`STANDALONE_SPHERE` neutral Porcelain `#7C8B9E` + Slate `#475569`/`#64748B` equator ≠ `CIRCUMSCRIBED_SPHERE` Sphere Teal `#0F766E` + Teal equator ≠ `INSCRIBED_SPHERE` & `INSCRIBED_CIRCLE` official Amber `#D97706` + Amber equator & inscribed sphere radii; `CIRCUMSCRIBED_CIRCLE` Cobalt `#2563EB` — directly verified in Three.js unit & WebGL 3D renders; `RESULT_SECTION` Terracotta `#C85A32`), Single-Stroke Priority (`4` section > `3.5` sphere radius > `3` perpendicular > `2` studied line > `1` aux > `0` ray), unified `visibility_lifecycle` retaining essential geometric witnesses across transitions `N-1 → N` and deterministic backward restoration `N → 0` while retiring true clutter identically on live & official samples.
- **High-FPS Interactive 3D Manipulation & Constraint Fidelity (`433a8a705`, `9a6af4137`, `3dea17c21`, `d06affc98`, `fc893614b`):** Zero-API local interactive drag with GPU-warmed split solid/dashed `LineMaterial` pools (`poolsByDash` → `0` WebGL shader recompiles & `0` orbit GPU allocations), in-place patching for polyhedra/right cones/cylinders/overlays/contract refs, `WeakMap`-memoized axial rational orthogonality, `ExplorationScene3DHost` isolating preview state from the workspace shell, exact dynamic refresh of `base_right_angles`, `base_given_angles`, `equal_segment_marks`, right-angle scale cache, and fail-closed exploration canvas given-dimension honesty (`explorationOriginSceneOf` suppresses modified edge labels like `AB = 4` during drag and fails closed on non-finite/negative `chart_metric`, while keeping unchanged labels like `SA = 4`, Study Dock `#dock-given-params`, and instant reset restoration intact; `59.5–60.0 FPS @1x`, `32.2 FPS @4x CPU throttling`, `0` leak).
- **Safe History Refresh, SQLite Compat, Clean Root & Share/Library Multi-Plan Parity:** Alembic `d3f8b2a1c6e4` + SQLite `init_db()` auto-compat, zero-quota `/api/history/{history_key}/refresh` & `/api/history/refresh-local`, `visualMode = "3d"` default, dual-`scene3d` + `alternativePlans` parity across live, history, personal library, and `/s/<share_id>` shares, relocated community docs (`.github/{SECURITY,CONTRIBUTING}.md`, `docs/reference/changelog.md`), and verified 3-root research/product separation.

---

## 5. Next Actions (Awaiting Owner)

1. Review local `main` (`fc893614b` / `bd87ce7eb`) at `http://localhost:3000` plus 3D screenshots & uncontested perf benchmarks under `<storage_root>/evidence/final-acceptance-v1/`.
2. Decide `LICENSE` strategy (`pymupdf` `1.28.2` AGPL-3.0 / Commercial vs Artifex license vs `pypdf`+`pypdfium2` migration + copyrighted SGK exclusion) and confirm disposition of the `3` test-coupled zero-prod-caller modules ([`OPEN_ISSUES.md`](OPEN_ISSUES.md)).
3. Enable Docker Desktop (`Start-Service com.docker.service`) to run Gate E (Docker Linux `4c/4G`), and optionally remove the `18` OS-ACL-locked legacy run dirs (+ `backend/.tmp/pytest-05045731f8a046b9ba317bc970ecca11/`) from an elevated Administrator PowerShell before any `v1.0.0` release tag, `git push`, production backend deploy, or external `H-1` opening.
