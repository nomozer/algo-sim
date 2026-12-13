# System Architecture Overview

> This living document summarizes AlgoSim's active production architecture (`Hybrid /4`). For the canonical invariant table (`#1–#36`) and detailed per-wave amendments, see [`../ARCHITECTURE_MAP.md`](../ARCHITECTURE_MAP.md).

## 1. Core Thesis Principle (`R0`)

**Model extracts; the deterministic engine simulates and verifies.**
AI is strictly restricted to extracting structured facts, geometric relations, and goals from Vietnamese text with verbatim source quotes. All construction selection, exact coordinate/metric computation, mathematical certification, step timeline, and Scene3D generation are executed deterministically.

## 2. Official End-to-End Pipeline (`POST /api/analyze`)

```text
Vietnamese Problem (text or verified text from /api/image/extract)
  └─▶ Pre-Route & Domain Gate (`backend/app/main.py`)
        Default: `HYBRID_ROUTE_MODE = "local-only-scoped"` (0 cloud calls)
        Unsupported / non-geometry -> `GATE_OUT_OF_SCOPE`
  └─▶ Model 1 Semantic Extraction (`local_geometry_parser.py`, `local_slm_extractor.py`)
        Output: JSON `TypedFactNext /2` (`typed-fact-next/2`) via `bridge_v2`
        Unclear semantics -> `AMBIGUOUS_FACT` (`route-d-clarification/1`)
  └─▶ Source Gate (`registry.py::kiem_nguon`)
        Verifies verbatim source grounding, negation, predicates, numeric units
  └─▶ FactGraph & Goal-Directed Planner (`planner.py` `/26`, `registry.py` `/33`, optional Model 2 `v5_shipped`)
        Deterministic selection & composition of registered geometry operators
  └─▶ Exact Geometric Kernel (`engine.py` `/24` + `semantic_program/interpreter.py`)
        Rational `Fraction`, `Radical`, Gram metric tensor (0 floating-point math)
  └─▶ Adapter & Continuity Verification (`adapter4_route.py` `/4`, `construction_continuity.py`, `route.py::verify_and_compile`)
        Produces `ProofGraph`, `PresentationStepGraph`, `Scene3D`, exact results
  └─▶ Interactive Workspace (`Scene3DExplorer`, `scene3d-view.tsx`)
        Mode A (Simulation: hides final numeric answer) / Mode B (Analysis, Teacher/Solution)
```

## 3. Role Separation & Ownership

| Layer | Canonical Owners | Contract Highlights |
|---|---|---|
| Extraction & Route Config | `backend/app/main.py`, `app/ai/local_*.py`, `app/runtime_paths.py` | Only extracts `TypedFactNext /2`; cloud/legacy routes return HTTP `503 INVALID_HYBRID_ROUTE_MODE` |
| Planning & Operators | `app/simulation/construction/planner.py`, `registry.py`, `policy.py` | Goal-directed search (`optimized`, `max_plans=3`); default policy `v5_shipped` (`AXO_VACL_MODE="off"`) |
| Exact Math & Continuity | `app/simulation/geometry_functions/engine.py`, `construction_continuity.py`, `presentation_adapter.py`, `educational_presentation.py` | Exact `Fraction`/`Radical`; pedagogical 3-tier step sentences; witness-only & visibility lifecycles |
| Projection & Security | `app/ai/response_projection.py`, `app/accounts/`, `app/sharing/` | Strips numeric answer leaks for Student view; RBAC (`student`/`teacher`/`admin`), CSRF, rate limiting |
| Interactive Renderer | `frontend/src/simulations/domains/geometry/scene3d-view.tsx`, `scene3d-semantic-policy.ts`, `scene3d-auxiliary.ts` | Reads authoritative `Scene3D`; owns only camera, selection, occlusion classification & step playback UI |

## 4. Deep Contracts & Historical Boundaries

- Valid architecture contracts and preregistered specifications live in [`README.md`](README.md) (within `docs/architecture/`).
- Retired execution paths (`LLM_ONLY`, `Adapter /3`, `Compiler C`) are removed from runtime execution (`LEGACY_EXECUTION_RETIRED = YES`). `RequestContract` (`semantic_program/route.py::verify_and_compile`) remains `COMPATIBILITY_REQUIRED` internally behind `adapter4_route.py`.
- Open research/verification boundaries (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `TEXT_ONLY_LOCAL_MODEL1`, `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`) are tracked in [`../CURRENT_STATE.md`](../CURRENT_STATE.md) and [`../OPEN_ISSUES.md`](../OPEN_ISSUES.md).
