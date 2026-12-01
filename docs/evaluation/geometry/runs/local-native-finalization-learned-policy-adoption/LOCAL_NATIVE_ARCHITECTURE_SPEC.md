# AlgoSim Local-Native 3D Spatial Geometry Architecture Specification

- **Schema / Architecture Level:** `Hybrid /4` Local-Native (`CACHE_VERSION = "164"`, default `HYBRID_ROUTE_MODE = "local-only-scoped"`)
- **Cloud Dependencies in Active Runtime:** `0` (`GEMINI_API_CALLS = 0`, `ACTIVE_GEMINI_RUNTIME_DEPENDENCIES = 0`)

## 1. End-to-End Execution Pipeline

```text
Vietnamese Text / DOCX / PDF
  -> Input Ingestion & Provenance (`backend/app/ingestion/`)
  -> Domain Scope Gate (`_ngoai_pham_vi` -> `GATE_OUT_OF_SCOPE` before SLM)
  -> Verified Normalizer v4 (`slm_verified_normalizer.py`, layer-1 safety & span mapping)
  -> Deterministic Local Parser + Curved/Hosted-Sphere Lowering (`local_geometry_parser.py`, `local_curved_sphere_lowering.py`)
  -> [Only if LOCAL_PARSE_PARTIAL] Model 1 `AxoV9` Grounded Extractor (`Qwen3-0.6B-AxoV9-Q4_K_M.gguf`, `local_slm_extractor.py`)
  -> `TypedFactNext /2` (`typed_fact_next.py` -> `bridge_v2`)
  -> Deterministic Source Gate (`registry.kiem_nguon` — never weakened or bypassed)
  -> FactGraph & Planner `/26` (`planner.py` + Dynamic Construction policy M0 / Model 2 V5 candidate)
  -> Registry `/33` (`registry.py`) & Exact Kernel `/24` (`engine.py` + `Fraction`/`Radical`/`semantic_program`)
  -> Adapter `/4` (`adapter4_route.py`, `construction_continuity.py`)
  -> `Scene3D` + Cumulative Construction Steps + Exact Closed-Form Answers
```

## 2. Core Components & Separation of Concerns

1. **Understanding & Grounding Layer (Neuro-Symbolic Model 1):**
   - `local_geometry_parser.py` deterministically resolves unambiguous Vietnamese geometric syntax and lowers canonical forms cleanly (`0` SLM calls for complete parses).
   - `slm_verified_normalizer.py` (`slm-verified-normalizer/4`) applies surface-equivalent rewrites guarded against conditional, negated, or ambiguous polarity shifts and maintains exact character span mappings (`char_orig_map`) so downstream Source Gate quotes reference verbatim source text.
   - `local_slm_extractor.py` invokes quantized local CPU inference (`AxoV9` GGUF via `llama-cpp` subprocess worker / local runtime) only when needed, validates strict compact JSON -> `TypedFactNext /2`, and enforces Source Gate verification.
2. **Authoritative Symbolic & Geometric Kernel:**
   - `registry.kiem_nguon` checks every extracted premise, solid role, negation, and numeric value against verbatim problem text.
   - `planner.py` (`/26`), `engine.py` (`/24`), and `backend/app/simulation/geometry/` compute exact coordinates, Gram matrices, and symbolic `Fraction`/`Radical` proofs without floating-point approximation or problem-specific code synthesis.
   - Dynamic Construction (`backend/app/simulation/construction/`) supports baseline heuristic ordering (`M0`) and learned construction guidance (`Model 2`, audited up to `V5`) inside the bounded verified operator library.
3. **Presentation & Continuity Layer (`Adapter /4`):**
   - `adapter4_route.py` and `construction_continuity.py` produce `Scene3D` geometry objects, incremental `formation.steps` with `created_ids`, `reused_ids`, `highlighted_ids`, `retired_ids`, `step_summary`, `verification_refs`, and `coordinate_frame_id`.

## 3. Fail-Closed Taxonomy & Routing Invariants

- **Default Mode:** `local-only-scoped` (`LOCAL_ONLY_HYBRID_MODES = ('local-slm', 'offline-lab', 'local-only-scoped', 'local-only-general')`).
- **Retired Cloud Modes:** `live`, `local-first`, `local-shadow`, `off` return HTTP `503 INVALID_HYBRID_ROUTE_MODE` (`Cache-Control: no-store`).
- **Local Vision Boundary:** `POST /api/image/extract` and unpatched image `/api/input/prepare` return HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED`; structured DOCX/PDF text preparation executes offline with `vlm_calls = 0`.
- **Technical vs Mathematical Separation:**
  - `MODEL_RUNTIME_UNAVAILABLE`, `MODEL_CHECKSUM_MISMATCH`, `LOCAL_SLM_BUSY` -> HTTP `503`; `LOCAL_SLM_TIMEOUT` -> HTTP `504` (with `Cache-Control: no-store`, never cached and never mislabeled as mathematical refusal).
  - Mathematical insufficiency (`MISSING_DIMENSION`, `UNDERDETERMINED_POINT`), contradiction (`INCONSISTENT_FACTS`, `DEGENERATE_SOLID`), source verification gap (`UNGROUNDED_VALUE`, `SOURCE_OBJECT_MISMATCH`), and scope limits (`GATE_OUT_OF_SCOPE`, `UNSUPPORTED_CAPABILITY`) are emitted exclusively as structured `REFUSED`/`unsupported` outcomes with clean Vietnamese learner explanations (`app/learner_messages.py`).
- **Cache Identity:** Computed deterministically in `app/runtime_identity.py` and `app/ai/hybrid_offline.py` over `CACHE_VERSION`, `model1_semantic_fingerprint`, `dynamic_construction_surface`, `hybrid_route_surface`, and per-mode namespaces (`local-only-scoped` isolated from `staging-replay`).
