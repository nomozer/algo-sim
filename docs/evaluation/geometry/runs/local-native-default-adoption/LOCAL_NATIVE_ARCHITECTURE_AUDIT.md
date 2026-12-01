# LOCAL-NATIVE ARCHITECTURE AUDIT (`Phase B`)

- **Run ID:** `local-native-default-adoption`
- **Audited Codebase:** WT3 (`feat/axo-coordinated-hybrid-integration`) — Session-1 runtime & routing surfaces (`backend/app/main.py`, `backend/app/ai/hybrid_offline.py`, `backend/app/ai/adaptive_input_router.py`, `backend/app/ai/local_geometry_parser.py`, `backend/app/ai/local_curved_sphere_lowering.py`, `backend/app/ai/slm_verified_normalizer.py`, `backend/app/ai/local_slm_extractor.py`, `backend/app/ai/local_slm_runtime.py`, `backend/app/ai/adapter4_route.py`, `backend/app/simulation/geometry_functions/*`, `backend/app/simulation/construction/integration.py`).

---

## 1. End-to-End Local-Only Execution Graph (`HYBRID_ROUTE_MODE=local-only-scoped`)

```text
POST /api/analyze (AnalyzeBody: text | document | code; image -> 400 IMAGE_DIRECT_UNSUPPORTED)
  ├─ idempotency.run_once(X-Attempt-Id)
  ├─ usage ledger reserve (reserve_analysis_usage) -> 401/402/503 on auth/quota/maintenance
  ├─ hybrid_route_mode() check -> if not in HYBRID_ROUTE_MODES: 503 INVALID_HYBRID_ROUTE_MODE
  ├─ api_key = None  (FORCED for mode in LOCAL_ONLY_HYBRID_MODES regardless of GEMINI_API_KEY env)
  ├─ ingest_to_text(...) -> DOCX/PDF-text/plain-text read deterministically (0 AI calls; <10 chars -> 400)
  └─ _analyze_hybrid_route(text, mode="local-only-scoped", api_key=None, ...)
       ├─ prepare_local_slm_v9_hybrid(text, mode_tag="local-only-scoped")
       │    └─ computes exact Route D cache key (LOCAL_SLM_CACHE_V9_NAMESPACE + router/parser/
       │       normalizer/extractor/runtime/model1_semantic_fingerprint/spec.sha256/surface/source)
       ├─ DB Cache Lookup (_cache_lookup + _served_route_d under policy _effective_route_d_cache_policy())
       │    └─ HIT only if SERVED row matches CACHE_VERSION & dynamic suffix (:dyn:<12-hex>)
       ├─ Pre-execution Domain Gate (_ngoai_pham_vi(text))
       │    └─ non-geometry (e.g. Tin học, Giải tích, Tổ hợp, Hình học phẳng 2D) -> 200 status="unsupported", GATE_OUT_OF_SCOPE (0 AI, uncached)
       └─ MISS -> run_in_threadpool(plan.run) -> route_text_input_local_slm(...)
            ├─ [Stage 1] Prompt Injection guard (detect_prompt_injection) -> REFUSED UNGROUNDED_VALUE (0 AI, 0 SLM)
            ├─ [Stage 2] Ambiguous Diacritic Typo guard (normalize_for_slm_grounding / typo check) -> REFUSED AMBIGUOUS_FACT (TYPO_REQUIRES_CONFIRMATION)
            ├─ [Stage 3] Deterministic Local Path: route_text_input(text, allow_live_ai=False)
            │    ├─ parse_geometry_problem_locally(norm_text)  (local-geometry-parser/3)
            │    ├─ if PARTIAL/UNSUPPORTED & != GATE_OUT_OF_SCOPE:
            │    │     try_lower_curved_or_hosted_sphere_locally(norm_text, local_res)  (local-curved-sphere-lowering/1 -> /2)
            │    └─ if status in (LOCAL_PARSE_COMPLETE, LOCAL_PARSE_AMBIGUOUS):
            │          run_hybrid_offline(..., ReplayExtractor) -> Source Gate (kiem_nguon) -> bridge_v2
            │            -> Planner /26 -> Registry /33 -> IR -> Exact Kernel /24 -> Adapter /4 (Scene3D)
            │            -> [if SERVED & AXO_DYNAMIC_CONSTRUCTION_MODE=="experimental"] verified_construction_for_served_result (Worker Pool, M0)
            │          TERMINAL? -> If YES, return immediately (0 SLM calls, 0 Gemini calls)!
            ├─ [Stage 4] Conservative Normalizer Retry (_should_escalate_to_compact_slm or CONDITIONAL_CLAUSE)
            │    ├─ Check Layer-1 + Original-Source Safety (_verify_canonical_against_original_source) -> fail-closed on unsafe rewrite
            │    └─ Re-run route_text_input(v4.canonical_text, allow_live_ai=False)
            │         -> If solved deterministically + post-verify passes -> return LOCAL_PARSER_AFTER_V3_NORMALIZER (0 SLM calls!)
            ├─ [Stage 5] Local Sub-1B SLM (AxoV9: qwen3-0.6b-axo-v9-q4_k_m via llama.cpp b12470)
            │    ├─ run_local_slm_extraction(norm_text, closure_mode="v9", normalizer_version="v4")
            │    │    ├─ Ensure binary + GGUF SHA-256 verified lazily (errors -> 503 MODEL_RUNTIME_UNAVAILABLE / MODEL_CHECKSUM_MISMATCH)
            │    │    ├─ Single persistent loopback llama-server process (queue bounded by LOCAL_SLM_MAX_QUEUE=4, timeout -> 504 LOCAL_SLM_TIMEOUT)
            │    │    └─ GBNF constrained decoding (`compact_clause` JSON) + deterministic grounding validator (`slm-grounding-validator/6`) -> TypedFactNextV2
            │    └─ If grounding valid -> run_hybrid_offline(slm_res.norm_text, ReplayExtractor) -> Source Gate -> Planner -> Exact Kernel -> Adapter /4 -> DC M0
            └─ [Stage 6] Response Serialization + local_ai_ux (10 Vietnamese UX states) + Cache Store (ONLY when route_d.status == "SERVED" and DC not DEFERRED)
```

---

## 2. Exact Decision & Authority Table

| Question | Actual Behavior in Code | Governing Symbols |
|---|---|---|
| **When is Local Parser used?** | First on every in-domain text input before any Normalizer/SLM/Provider call. | `adaptive_input_router.route_text_input` -> `local_geometry_parser.parse_geometry_problem_locally` |
| **When is Curved/Sphere Lowering used?** | Whenever `parse_geometry_problem_locally` returns `PARTIAL` or `UNSUPPORTED` (not `GATE_OUT_OF_SCOPE`) on standalone cones/cylinders/spheres or hosted inscribed/circumscribed spheres. | `local_curved_sphere_lowering.try_lower_curved_or_hosted_sphere_locally` |
| **When is Verified Normalizer (`v4`) used?** | Inside `route_text_input_local_slm` for typo detection, retrying deterministic parsing when Parser is incomplete/blocked on `CONDITIONAL_CLAUSE`, and canonicalizing input prior to `AxoV9`. | `slm_verified_normalizer.normalize_for_slm_grounding`, `_verify_canonical_against_original_source` |
| **When is `AxoV9` called?** | **ONLY** when deterministic Parser + Lowering + `v4`-normalized Parser still yield `FAIL_CLOSED_LIVE_AI_DISABLED` (incomplete/unparsed) OR fail `_should_escalate_to_compact_slm` (e.g., spurious `CONDITIONAL_CLAUSE` on contrastive `"thì"`, or `LOCAL_PARSE_AMBIGUOUS` leaving unconsumed scalar numbers in source). **Never** called when deterministic route already solves or definitively refuses math/OOS cleanly. | `adaptive_input_router._should_escalate_to_compact_slm`, `local_slm_extractor.run_local_slm_extraction` |
| **When is `Source Gate` executed?** | **ALWAYS.** Neither Parser, Lowering, Normalizer, nor `AxoV9` can bypass `registry.kiem_nguon`. | `adapter4_route.run_typed_fact_next_v2_route` -> `function_route` -> `registry.kiem_nguon` |
| **Can `AxoV9` invent answers, coordinates, or premises?** | **No.** `AxoV9` only emits clause-indexed compact slots validated against verbatim source substrings (`slm-grounding-validator/6`) and converted to `TypedFactNextV2` (`extra="forbid"`). Exact coordinates & answers come exclusively from Planner `/26` + Registry `/33` + Exact Kernel `/24`. | `local_slm_extractor`, `typed_fact_next_bridge.bridge_v2`, `engine.py` |
| **When are missing facts requested (`insufficient_specification`)?** | When Parser/SLM leaves missing dimensions (`MISSING_DIMENSION`), underdetermined points/planes (`UNDERDETERMINED_POINT`, `PLANE_NOT_UNIQUE`, `FOOT_NOT_DETERMINED`), or ambiguous facts (`AMBIGUOUS_FACT`); `_enrich_hybrid_refusal` runs `audit_determinacy_from_typed_facts` and attaches `route-d-clarification/1`. | `adaptive_input_router._enrich_hybrid_refusal`, `determinacy_audit.py` |
| **When is goal/input refused as unsupported or contradictory?** | Domain gate -> `GATE_OUT_OF_SCOPE` (`out_of_scope`); proof goal or unsupported operation/curved wording -> `capability_gap`; Gram non-SPD / collinear / non-coplanar / non-cutting / impossible sphere -> `geometry_generation_failed`. | `domain_profile.py`, `hybrid_preview.classify_refusal`, `local_failure_diagnostics.py` |
| **When does runtime fail (`502`/`503`/`504`)?** | Invalid mode (`INVALID_HYBRID_ROUTE_MODE`, `503`), missing/corrupt GGUF or binary **when SLM is required** (`MODEL_RUNTIME_UNAVAILABLE`/`MODEL_CHECKSUM_MISMATCH`, `503`), saturated queue (`LOCAL_SLM_BUSY`, `503`), timeout (`LOCAL_SLM_TIMEOUT`, `504`), malformed SLM output (`LOCAL_SLM_RESPONSE_INVALID`, `502`). Parser-solvable requests **do not** touch SLM runtime and succeed (`200`) even when Model 1 artifact is missing! | `main._hybrid_infra_error`, `local_slm_runtime.py` |
| **When can external AI (`Gemini`) be called?** | **NEVER** in `local-only-scoped`, `offline-lab`, `local-slm`, `local-only-general`, or `staging-replay` (`main.py:1810` sets `api_key = None` and `_analyze_hybrid_route` never constructs `TransportExtractor`). Only explicit `live`, `local-shadow`, or `local-first` with `ALLOW_LIVE_AI=1` and `GEMINI_API_KEY` can call Gemini; `/api/image/extract` returns `503 LOCAL_ONLY_CLOUD_VISION_DISABLED` in `LOCAL_ONLY_HYBRID_MODES`. | `main._analyze_once`, `main._analyze_hybrid_route`, `main.image_extract`, `main.input_prepare` |
