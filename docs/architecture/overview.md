# System Architecture Overview (`Hybrid /4`)

> Single authoritative architecture overview combining AlgoSim's `Hybrid /4` runtime pipeline, strict layer ownership, dependency direction, and active enforced invariants. Binding domain amendments and snapshot capability matrices remain indexed in [`README.md`](README.md).

---

## 1. Core Principle (`R0`)

**AI extracts verified semantics; the deterministic engine simulates and certifies.**
Model 1 strictly extracts structured geometric facts, relations, and goals into `TypedFactNext /2` JSON with verbatim source quotes. All construction search, exact rational/Gram computation, mathematical verification, construction continuity, primary 3D Scene3D simulation, and secondary 2D illustration derive deterministically from verified state.

---

## 2. Official End-to-End Pipeline (`POST /api/analyze`)

```text
Vietnamese Problem (text or learner-verified extracted text from .docx/.pdf)
  └─▶ Pre-Route & Domain Gate (`backend/app/main.py`)
        Default: `HYBRID_ROUTE_MODE = "local-only-scoped"` (0 cloud calls)
        Cloud/legacy modes (`live`, `off`, etc.) -> HTTP 503 `INVALID_HYBRID_ROUTE_MODE`
        Unsupported / non-geometry -> `GATE_OUT_OF_SCOPE`
  └─▶ Model 1 Semantic Extraction (`local_geometry_parser.py`, `local_slm_extractor.py`)
        Output: JSON `TypedFactNext /2` (`typed-fact-next/2`) via `bridge_v2`
        Unclear semantics -> `AMBIGUOUS_FACT` (`route-d-clarification/1`)
  └─▶ Source Gate (`registry.py::kiem_nguon`)
        Verifies verbatim source quotes, negation, predicates, numeric units
  └─▶ FactGraph & Goal-Directed Planner (`planner.py` `/26`, `registry.py` `/33`, optional Model 2 `v5_shipped`)
        Deterministic composition of registered geometric construction operators
  └─▶ Exact Geometric Kernel (`engine.py` `/24` + `semantic_program/interpreter.py`)
        Exact `Fraction`, `Radical`, and Gram metric tensor (0 floating-point math)
  └─▶ Presentation Adapter & Continuity (`adapter4_route.py` `/4`, `presentation_adapter.py`, `educational_presentation.py`, `construction_continuity.py`, `route.py::verify_and_compile`)
        Emits `ProofGraph`, `PresentationStepGraph`, `Scene3D`, verified symbols, lifecycles & exact results
  └─▶ Interactive Workspace (`SimulationWorkspace.tsx`, `scene3d-view.tsx`) & Library Illustration (`LibraryView.tsx`, `illustration-renderer.ts`)
        3D-only spatial construction simulation (`Scene3D`) across Samples, Live, Saved, and Shared (`/s/<share_id>`); 2D serves static library illustrations/thumbnails only
```

---

## 3. Layer Ownership & Dependency Direction (Do Not Invert)

1. **Extraction & Config (`main.py`, `app/ai/local_*.py`, `app/runtime_paths.py`):** Owns route admission and `TypedFactNext /2` extraction only. Cannot invent coordinates or construction steps.
2. **Planning & Operators (`construction/planner.py`, `registry.py`, `policy.py`, `operators.py`, `vacl/`):** Goal-directed search (`optimized`, `max_plans=3`, `v5_shipped` serving champion, controlled `VACL_MODE="isolated_test"` isolated continual-learning pipeline with `"off"` zero-I/O kill-switch and immutable `v5_shipped`/`Rel98`/`H-1` boundaries).
3. **Exact Kernel & Presentation Backend (`geometry_functions/engine.py`, `construction/presentation_adapter.py`, `educational_presentation.py`, `construction_continuity.py`):** Owns exact coordinates, `solid_main` topology (`edge_ownership`/`surfaces`), step-gated witnesses, bounded auxiliary planes, midpoint/base marks, and causal step visibility lifecycles (`hide_after_step`, `reappear_steps`, `active_goal_groups`).
4. **Security & Student Projection (`app/ai/response_projection.py`, `accounts/`, `sharing/`):** Strips certified numeric answers from Student Mode A & `/s/<share_id>` shares; enforces RBAC (`student`/`teacher`/`admin`), CSRF, and `0` live AI in default tests.
5. **Renderer Frontend (`scene3d-semantic-policy.ts`, `scene3d-auxiliary.ts`, `scene3d-view.tsx`, `illustration-renderer.ts`):** Pure consumer of backend `Scene3D`; `Scene3D` is the exclusive interactive 3D spatial construction simulator in `SimulationWorkspace.tsx` (no 2D/3D simulation toggle on the workspace toolbar; camera framing, interactive selection/isolation, Single-Stroke Priority deduplication, `SOLID_FACE` visibility classification, step playback), while `illustration-renderer.ts` / `IllustrationSurface` serves read-only 2D illustrations/thumbnails in the library (`LibraryView` / `CatalogSamplePreview`).

```text
# Strict One-Way Dependency Flow:
typed_fact_next -> typed_fact_next_bridge -> registry -> planner / engine -> presentation_adapter / construction_continuity -> adapter4_route -> main
Frontend: types -> registry -> store -> components / AxoWorkspaceV62 / IllustrationSurface (read-only state projection)
```

---

## 4. Enforced Core Invariants

- **`R0` Zero LLM Runtime Authority:** AI never generates executable programs or coordinates; legacy `LLM_ONLY`, `Adapter /3`, and `Compiler C` are deleted (`LEGACY_EXECUTION_RETIRED = YES`), while `semantic_program/route.py::verify_and_compile` stays internal `COMPATIBILITY_REQUIRED`.
- **Fail-Closed Validation & Grounding:** Missing facts (`insufficient_specification`), contradictory/degenerate solids (`geometry_generation_failed`), and missing operators (`capability_gap`) never degrade silently or substitute ungrounded defaults (`product_capability.py`).
- **Plane Normals Are Covectors in Every Chart:** a plane-like `normal` in Scene3D (cutting plane, great circle of a sphere) is the plane covector (`metric.plane_covector`), never a G-orthogonal vector; the frontend maps it with T⁻ᵀ once at the display boundary. Since C177 the great circle is built this way, so its radius stays in its plane under any Gram metric (`circle3_membership_issues` checks it exactly).
- **Alembic Owns PostgreSQL Schema:** Production Postgres runs strictly via `migration_preflight.py --startup && alembic upgrade head`; `create_all()` applies only to ephemeral local SQLite.
- **Step-Causal & Unified 3D Geometry Presentation:** Every construction step aligns causally with the active Scene3D objects, symbols, labels, and plane/auxiliary lifecycles; samples and live responses use the exact same styling and semantic visibility rules (with 2D serving read-only illustration without duplicating 3D simulation logic).
- **Server-Owned RBAC & Reopen = Zero-AI:** Saved simulations and shared views revalidate envelopes deterministically without calling AI; role checks and diagnostics (`/api/diagnostics/*`) are enforced server-side.

---

## 5. Consolidated Domain & Verification Contracts

- **Occlusion & Scene Identity:** Backend owns canonical `edge_ownership` (`EDGE` vs `OCCLUDER`), `SOLID_FACE` occlusion (`VISIBLE`/`HIDDEN`), and exact camera-ray oracle; `Scene3D` owns only camera framing, interactive isolation, and Single-Stroke Priority deduplication (`scene3d-semantic-policy.ts`).
- **Deterministic Preview Fixtures:** Offline fixtures (`fixtures-hybrid-preview-v<CACHE_VERSION>`, exported via `backend/scripts/export_hybrid_preview_fixtures.py`) preserve `length_unit`/`display_scale` and enforce explicit learner messaging that geometric visual inspection is not general mathematical proof.
- **Evaluation Freeze & Cache Verification:** Active candidate integrity is checked via `freeze_evaluation_candidate.py --verify` against `EVALUATION_CANDIDATE.json`, while historical preserved subjects (`research-candidate-168` and prior candidates) remain verified via `--verify-historical`; synchronized `CACHE_VERSION` pins across backend, frontend, and reproducibility docs are enforced by `lock_cache_identity.py --verify`.
- **Frontend Hosting & Ingestion Boundary:** `frontend/vercel.json` builds `dist` with SPA rewrites excluding `/api/*` and `/assets/*`, `must-revalidate` on `/index.html` and `build-provenance.json`, immutable hashed chunks, and strict security headers; camera multi-capture UI remains fail-closed under `TEXT_ONLY_LOCAL_MODEL1` until independent OCR integration.
- **Product Capability Authority:** Exact supported solid families, predicates, and obligations are governed by `backend/app/simulation/product_capability.py`, anchored to the immutable W15 baseline snapshot in [`ASSUMPTION_CERTIFICATE_AMENDMENT.md`](ASSUMPTION_CERTIFICATE_AMENDMENT.md) and [`geometry_capability_matrix_v2.json`](geometry_capability_matrix_v2.json).
