# CURRENT_STATE.md — AlgoSim Single Living Handoff Document

> `DOCUMENTATION_COMMIT_ROLE = SELF` — Single authoritative current-state handoff for developers, coding agents, and reviewers. Always update in place; never stack per-round report recaps or create `CURRENT_STATE_V2.md` / `HANDOFF.md` / `REPORT.md`. Detailed benchmark tables live in [`evaluation/results.md`](evaluation/results.md), candidate checksums in [`evaluation/reproducibility.md`](evaluation/reproducibility.md), historical milestones in [`reference/changelog.md`](reference/changelog.md), and active open items in [`OPEN_ISSUES.md`](OPEN_ISSUES.md).

---

## 1. Revision Identities & Readiness Matrix

### Three Strictly Separated Revisions (Zero Conflation)
1. **Frozen Research Baseline (`EVALUATION_CANDIDATE.json`, untouched):** Candidate **`177`**, `CACHE_VERSION = "180"`, Product `ab71b942d34cdbb05480a51e2ec4289eb94dd974` (on backend `37eb798a8`), Freeze `db8a9d8737e4f60122a416d314464ea1d9e37c9f` (`188` measured files, `tree_hash = f35e00d7ffb23e716d0f5ac71de4ac4f49a3a004c74e88cfa3bd26ea18705dce`, `SEALED = DA_NIEM_PHONG`). Verified `100%` PASS on its authentic frozen commit via `backend/scripts/run_historical_freeze_verification.py`. Preserved references: `research-candidate-168` (`0d12515989a7863344449bf13f0c8af72acb1098`) and Candidates `169`–`177` ([`evaluation/reproducibility.md`](evaluation/reproducibility.md)).
2. **Verified Product Code HEAD (local `main`, unpushed, unfrozen):** **`6bed59137aaadeeb816d11b266b39e0309b2f01d`** (`6bed59137`), `CACHE_VERSION = "183"`, `ROUTE_D_CACHE_POLICY = "183:route-d:dyn:f2cd2fd2ce5f"`, `backend/cache_identity.lock.json` verified PASS (`semantic_environment_hash = abd0af5faff078b3…`).
3. **Documentation HEAD:** `DOCUMENTATION_COMMIT_ROLE = SELF` (living-documentation sync commit on local `main`, preserving `0` product diff vs `6bed59137`).

### Five Strictly Separated Readiness Statuses
| Dimension | Status | Grounded Basis |
|---|---|---|
| **Local Technical Acceptance (`6bed59137`)** | **PASS** | `0` failures across all `502/502` backend test files (`15,547` default PASS + `22` real PG16 = `15,569` PASS, `6` `@pytest.mark.candidate_freeze` cleanly separated, `0` `PYTHONPATH`), Historical Freeze `PASS` (`C166` + `C177`), Frontend Vitest `228/228` (`2,618/2,618`), Node script `120/120`, `tsc -b` + `vite build`, Orbit Gate v5 `3/3 ĐẠT`, Pooled `370/370` (`0` L4), Latency `170/170` (`8.35 s`, `0` L4), Live `http://localhost:3000` 3D QA (`5` samples + `11` live prompts at BOTH transition `N-1` & completion `N`, `Cách 1`/`Cách 2`, backward step scrub, 180° orbit `api=0`, `/s/<share_id>` read-only share, history reload, `27` 3D PNGs visually inspected). |
| **Infrastructure Qualification** | **PARTIAL** | Real PostgreSQL 16 Gate C **`22/22 PASS`** (Alembic head `d3f8b2a1c6e4`); Docker Linux `4c/4G` Gate E **`BLOCKED`** on Windows host (`com.docker.service` stopped / pipe `dockerDesktopLinuxEngine` unavailable; not simulated). |
| **Owner Acceptance** | **PENDING** | Awaiting Owner review on local `main` (`http://localhost:3000`, 3D evidence under `<storage_root>/evidence/system-consolidation-regression-v1/`), plus decisions on `LICENSE`/`pymupdf` (AGPL-3.0) and remaining `3` test-coupled zero-prod-caller modules. |
| **Release Readiness (`v1.0.0`)** | **CONDITIONAL / NOT RELEASED** | Requires Docker Linux `4c/4G` Gate E + Owner `LICENSE`/acceptance decision (+ optional Candidate re-freeze/tag); zero `git push`, `merge`, or `tag`. |
| **Production Deploy & Scientific/Classroom** | **NOT DEPLOYED / NOT MEASURED** | Production backend `NOT DEPLOYED` (`PRODUCTION_DEPLOYMENT_VERIFIED = NO`; frontend Vercel live at `https://hoclieu.tech`); Scientific `H-1` **`NOT_MEASURED`** (`94` sealed VMMU, `opened = 0`); Classroom Learning Effectiveness **`NOT_MEASURED`** (`VACL_MODE = "off"`). |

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
| **Product Code** | `backend/app/`, `frontend/src/` | Strict `Hybrid /4` runtime, zero hardcoded case/vertex logic; verified at `6bed59137` (`CACHE_VERSION = "183"`). |
| **Testing & Active Fixtures** | `backend/tests/` (+ `backend/tests/fixtures/`), `frontend/src/**/*.test.*` (+ `frontend/tests/fixtures/`), `frontend/scripts/*.node-test.mjs` | Root `tests/` and `backend/experimental/` are **completely deleted**; `0/120` orphaned fixture subdirs; `6` pure `C177` freeze checks cleanly separated via `@pytest.mark.candidate_freeze` and executed on authentic freeze snapshots by `run_historical_freeze_verification.py`. |
| **Reusable Eval Tools** | `backend/scripts/`, `backend/scripts/eval_tools/` (`benchmark_workloads.py`, `common_io.py`, `legacy_paths.py`, `output_paths.py`, `presentation/educational_rubric.py`, active domain oracles), `frontend/scripts/` | All campaign `*_common.py` chains, duplicate `scene_oracle.py`, and dead campaign/pilot/SLM-v5–v9 scripts removed. All eval script outputs resolve out of Git to `<storage_root>/evidence/script-runs/`. |
| **Living Docs & Frozen Research** | `docs/` (closed 4-file root + 8 subdirs, `docs/reference/changelog.md`, `docs/frontend/design-system.md`), `AGENTS.md`, `.github/{SECURITY,CONTRIBUTING}.md`, `CITATION.cff` | Root stripped to `README.md`, `AGENTS.md`, `CITATION.cff` & tool configs; single source of truth updated in place; expired research scratchpads, redundant PNGs & capture logs removed. Immutable frozen baselines (`EVALUATION_CANDIDATE.json`, `archive/prior-EVALUATION_CANDIDATE-{168..170}.json`, `sealed/`, `holdout/`, `hybrid-independent-h1/`, `photo-problem-to-scene/` provenance receipts) preserved byte-for-byte. |
| **Code Navigation** | `graphify-out/` (gitignored, rebuilt via `graphify update . --force`) | Sole code index (`docs/CODE_INDEX.md` permanently retired). |

---

## 4. Key Implemented Product Capabilities (`HEAD 6bed59137`)

- **Exact-Rational Construction, Pedagogy & Notation:** Full Dynamic Construction across polyhedra, cross-sections (Strategies A3/B/C with operation-grouped traces, accurate `kéo dài` prose, and zero premature edges), distances/angles/dihedrals (non-circular Gram-verified rationales), polyhedron/cone/cylinder inspheres & circumspheres (`operator_contract_hash_v2 == "be5d09cbf387319c"`, V3 operators via `curved.KHOI_CONG`, accurate cylinder/cone terminology), multi-plan ranking/dedup (`mid_on_axis` → vertical altitude edge, symmetric base dedup, opaque skew-foot penalty), and preserved Greek/subscript symbols (`(Σ)`, `(Ω)`, `(C)`, `I_1`).
- **Official Semantic Color Roles (`PHONG_CACH_SCENE3D` Single Source of Truth) & Unified Step/Completion Retention:** Strict Geometry-Type vs Semantic-Role separation across 3D & 2D (`STANDALONE_SPHERE` neutral Porcelain `#7C8B9E` + Slate `#475569` equator ≠ `INSCRIBED_SPHERE`/`CIRCUMSCRIBED_SPHERE` Sphere Teal `#0F766E`; `INSCRIBED_CIRCLE` Amber `#D97706` ≠ `CIRCUMSCRIBED_CIRCLE` Cobalt `#2563EB` ≠ `RESULT_SECTION` Terracotta `#C85A32`), Single-Stroke Priority (`4` section > `3.5` sphere radius > `3` perpendicular > `2` studied line > `1` aux > `0` ray), unified `visibility_lifecycle` retaining essential geometric witnesses (`O`, `Δ`, `KA`/`OA`/`AB`/`SM`/`MI`/`AI`/`IM`, curved `(P)` on `sec_step`) across transitions `N-1 → N` and deterministic backward restoration `N → 0` while retiring true clutter (mediator planes, mediator-only midpoints, coincident edge-carrier infinite lines, base diagonals, closed polygon cutting planes) identically on live & official samples.
- **Safe History Refresh, SQLite Compat, Clean Root & Share/Library Multi-Plan Parity:** Alembic `d3f8b2a1c6e4` + SQLite `init_db()` auto-compat, zero-quota `/api/history/{history_key}/refresh` & `/api/history/refresh-local`, `visualMode = "3d"` default, dual-`scene3d` + `alternativePlans` parity across live, history, personal library, and `/s/<share_id>` shares, relocated community docs (`.github/{SECURITY,CONTRIBUTING}.md`, `docs/reference/changelog.md`), and verified dead-code removal (`pdf-lib`/`@pdf-lib/fontkit`, dead export/wire/contract modules).

---

## 5. Next Actions (Awaiting Owner)

1. Review local `main` (`6bed59137`) at `http://localhost:3000` and 3D transition/completion evidence under `<storage_root>/evidence/system-consolidation-regression-v1/`.
2. Decide `LICENSE` strategy (`pymupdf` `1.28.2` AGPL-3.0 / Commercial in `document_reader.py` + copyrighted SGK problem texts) and disposition of remaining `3` test-coupled zero-prod-caller modules ([`OPEN_ISSUES.md`](OPEN_ISSUES.md)).
3. Enable Docker Desktop (`Start-Service com.docker.service`) and run Gate E (Docker Linux `4c/4G`) before any `v1.0.0` release tag, `git push`, production backend deploy, or external `H-1` opening.
