# SHARED_CONTRACT_CHANGE_PROPOSAL — Session 1 (Model 1 Text Capability & Performance Engineering)

**Run ID:** `model1-text-capability-performance`  
**Branch:** `feat/model1-text-capability-performance` (based on `main` `08b40cc3cff9c2a66adec60dfa0b5b3808f82a62`)  
**Scope Rule Honored:** Zero shared contracts (`TypedFactNext`, `Source Gate`, `Registry`, `Planner`, `Exact Kernel`, `Scene3D Adapter`, `backend/app/main.py`, `backend/app/runtime_identity.py`, `backend/cache_identity.lock.json`, `backend/app/ai/typed_fact_next_extraction.py`, shared live-acceptance harness, Construction Planner `/2`, Model 2, frozen `EVALUATION_CANDIDATE.json`) were modified in Session 1.

This document specifies **three minimal, evidence-proven shared-contract proposals** discovered during Session 1 that require Owner approval and coordinated exclusive ownership before applying across Session 1 and Session 2.

---

## Proposal 1 — Shared Semantic Cache Fingerprint Binding (`ISSUE-ARCH-PARSER-NOT-IN-SEMANTIC-FINGERPRINT`)

### 1.1 Root Cause Proven
- `backend/app/runtime_identity.py::semantic_environment_fingerprint()` (lines 263–284) currently hashes only coarse version strings (`LOCAL_GEOMETRY_PARSER_VERSION = "local-geometry-parser/3"`, `ADAPTIVE_INPUT_ROUTER_VERSION = "adaptive-input-router/1"`).
- As logged in `/17` (`ISSUE-ARCH-PARSER-NOT-IN-SEMANTIC-FINGERPRINT`), any semantic change inside `local_geometry_parser.py`, `slm_verified_normalizer.py`, `local_slm_extractor.py`, `compositional_clause_analysis.py`, or `adaptive_input_router.py` that keeps the coarse label unchanged does **not** alter `semantic_environment_hash()`, allowing stale `backend/cache_identity.lock.json` and SQLite `route-d` cache entries to survive silently if `CACHE_VERSION` is not bumped.
- **What Session 1 already fixed within Session 1 ownership:** Added `model1_semantic_fingerprint_components()` and `compute_model1_semantic_fingerprint()` (CRLF-normalized, checkout-path-independent SHA-256 across the 5 Model 1 semantic modules) in `backend/app/ai/local_slm_runtime.py`, and bound it into every Model 1 local cache identity (`build_local_slm_cache_identity`, `build_local_first_cache_identity`, `prepare_local_first_hybrid`, `prepare_local_slm_hybrid`, `prepare_local_slm_v9_hybrid`) and runtime diagnostic payload (`LocalSlmRuntime.status()`, `local_slm_ready_status`, `hybrid_route_identity`).

### 1.2 Minimal Shared API/Schema Diff
1. **`backend/app/runtime_identity.py`** (`semantic_environment_fingerprint`, lines 246–284):
   ```diff
    from app.ai.adapter4_route import ADAPTER_V4_VERSION, ROUTE_D_SIMULATION_V4_SCHEMA_VERSION
    from app.ai.adaptive_input_router import ADAPTIVE_INPUT_ROUTER_VERSION
    from app.ai.local_geometry_parser import LOCAL_GEOMETRY_PARSER_VERSION
   +from app.ai.local_slm_runtime import compute_model1_semantic_fingerprint
    ...
    hybrid_surface = {
        ...
        "local_parser_version": LOCAL_GEOMETRY_PARSER_VERSION,
        "adaptive_router_version": ADAPTIVE_INPUT_ROUTER_VERSION,
   +    "model1_semantic_fingerprint": compute_model1_semantic_fingerprint(),
        "trig_construction_certificate_version": TRIG_CONSTRUCTION_CERTIFICATE_VERSION,
    }
   ```
2. **`backend/app/main.py`:** Bump `CACHE_VERSION = "158"` → `"159"` (or next coordinated version after Session 1 + Session 2 integration).
3. **`backend/cache_identity.lock.json`:** Regenerate via `python backend/scripts/lock_cache_identity.py --write`.

### 1.3 Impact on Session 2 (`feat/dynamic-construction-planner-model2`)
- **High coordination sensitivity:** Session 2 shares `backend/cache_identity.lock.json`, `backend/app/runtime_identity.py`, and `CACHE_VERSION`. Applying this change before Session 1 + Session 2 merge coordination would create lockfile conflicts and break `test_cache_identity.py` across branches.
- **Zero runtime API break:** `semantic_environment_fingerprint()` keys are additive inside `hybrid_route_surface` hash; no HTTP response schema breaks.
- **Merge Order:** Apply once at the coordinated post-Session-1 / post-Session-2 integration commit, alongside one single `CACHE_VERSION` bump and lock refresh.

### 1.4 Required Contract Regression Tests
- `backend/tests/test_cache_identity.py` must pass (`lock_cache_identity.py --verify` = MATCH).
- New unit test verifying that mutating `compute_model1_semantic_fingerprint` (via monkeypatch) changes `semantic_environment_hash()` even when `LOCAL_GEOMETRY_PARSER_VERSION` is unchanged.

---

## Proposal 2 — Live Gemini `L4`/`L5` Transport Normalization & Pre-Normalize Diagnostics Capture

### 2.1 Root Cause Proven (`/20` Paired Live Diagnosis + Code Inspection)
- During `/20` (`docs/evaluation/geometry/runs/final-direct-merge-two-session-bootstrap/LIVE_PAIR_DIAGNOSIS_RESULT.json`), both `main` (`dde2dcfd9`) and the Model 1 branch (`46f87eaec`) returned `REFUSED: INVALID_TYPED_FACT_NEXT` on live `gemini-2.5-flash` cases `L4` and `L5` (`2/2` on both checkouts).
- Offline AST verification in `/20` proved `build_typed_fact_next_v2_request`, `TransportExtractor.extract`, `parse_response`, and `_normalize_transport_payload` are **identical** across `main` and branch — this is a **pre-existing shared contract gap**, not a Model 1 regression.
- **Observability Blind Spot (`backend/app/ai/typed_fact_next_extraction.py:979-990`):**
  ```python
  class TransportExtractor:
      def extract(self, source_text: str) -> dict[str, Any]:
          ...
          return _normalize_transport_payload(parse_response(body, {}))
  ```
  Because `_normalize_transport_payload(...)` raises `TypedFactNextValidationError("INVALID_TYPED_FACT_NEXT")` *inside* `TransportExtractor.extract()` before returning a dict, `/20`'s observer recorded `payload_captured = false` (`0/4` payloads captured) and could not inspect which wire field Gemini emitted differently from `_normalize_transport_payload`'s strict unpacker (e.g., `params`/`args` key formatting, `target` shape, or `described_points` / multi-goal `L5` wire keys).

### 2.2 Minimal Shared API/Schema Diff
1. **Stage A (Non-breaking Observability Hook — 0 schema change, 0 loosening of validation):**
   Add an optional read-only callback `on_parsed_wire: Callable[[dict[str, Any]], None] | None = None` to `TransportExtractor.__init__` in `backend/app/ai/typed_fact_next_extraction.py` invoked immediately after `parse_response(body, {})` and *before* `_normalize_transport_payload(...)`, strictly for diagnostic harnesses (never persisted in git or API responses, never altering fail-closed validation).
2. **Stage B (Targeted Wire Unpack Repair — ONLY after 1 bounded 2-call live capture of `L4`/`L5`):**
   - Run a single owner-approved 2-call live capture on `L4` and `L5` (using the Stage A hook into a local scratch artifact outside git).
   - Inspect the exact failing key/type in `_normalize_transport_payload` (likely `_unpack_kv_strings` / `_merge_unpacked_params` / `math_goals[*].target` normalization).
   - Add a **lossless, fail-closed** canonicalization rule in `_normalize_transport_payload` (never relaxing `parse_typed_fact_next_v2`, `_check_quotes`, `_check_premise_roles`, or `Source Gate`).

### 2.3 Impact on Session 2
- **Low:** Session 2 consumes canonical `TypedFactNext /2` after `Source Gate` (`VerifiedInputBridge`). Stage A is purely an optional constructor kwarg with default `None`; Stage B preserves the canonical `TypedFactNextPayloadV2` schema verbatim.
- **Note:** `typed_fact_next_surface_fingerprint()` stays unchanged unless Gemini's `responseSchema` / `TYPED_FACT_NEXT_SYSTEM_INSTRUCTION` is modified (avoid changing prompt/schema unless Stage B proves wire schema itself rejects valid `L4`/`L5` structures).

### 2.4 Required Contract Regression Tests
- Replay unit test in `backend/tests/geometry/test_typed_fact_next_extraction.py` feeding anonymized wire fixtures matching the exact captured `L4`/`L5` shapes through `_normalize_transport_payload` -> `extract_typed_fact_next_v2` -> `run_typed_fact_next_v2_route`, asserting exact answers (`L4 = 12`, `L5 = 1/8, 7a³/24`) AND asserting malformed/unquoted wire shapes still fail closed with `INVALID_TYPED_FACT_NEXT` / `QUOTE_NOT_IN_SOURCE`.

---

## Proposal 3 — Downstream Cube-From-Space-Diagonal Deduction (`Holdout-7 C10` Capability Gap)

### 3.1 Root Cause Proven (Soundness Fix in Session 1 + Downstream Kernel Trace)
- **Case Class (`Holdout-7 C10`):** `"Tính thể tích hình lập phương ABCD.A'B'C'D' khi biết đường chéo AC' = 3√3."` (General mathematical class: cube `V_base.V_top` given space diagonal $d = a\sqrt{3}$ or face diagonal $d_f = a\sqrt{2}$ without explicitly stating side length $a$.)
- **Soundness Bug Fixed in Session 1 (`local_slm_extractor.py`):** Previously, `cube_expansion` blindly bound *any* single numeric quantity in clause 0 as the cube edge length (`side = 3√3`), which would have fabricated a wrong cube ($V = 81\sqrt{3}$ instead of $27$) if not caught by Source Gate. Session 1 hardened `cube_expansion` to require `"cạnh"` and reject `"đường chéo|diện tích|thể tích|khoảng cách|bán kính"`, so Model 1 now emits a **mathematically faithful** unitless cube plus explicit `segment_length(AC', 3√3)`.
- **Downstream Gap Verified:** Passing the faithful `TypedFactNext /2` payload directly through `Source Gate -> FactGraph -> Planner /26 -> Exact Kernel /24` passes `Source Gate` cleanly, but the Exact Kernel returns `REFUSED: MISSING_DIMENSION` (`determinacy_audit.status = UNPROVED_DUE_TO_CAPABILITY_GAP`, `unconsumed_coupling_constraint_ids = ['p3', 'p4']`) because `Planner /26` + `Registry /33` lack a verified algebraic solver/rule deriving cube edge $a = d / \sqrt{3}$ (for space diagonal) or $a = d_f / \sqrt{2}$ (for face diagonal) from a unitless cube frame + `segment_length` constraint.

### 3.2 Minimal Shared API/Schema Diff
- **No `TypedFactNext /2` schema change required.** The existing canonical premises (`solid(cube)` + `segment_length(AC', value)`) already express the problem cleanly and verifiably.
- **Target Modules (Shared Geometry Kernel / Planner — NOT edited in Session 1):**
  1. `backend/app/simulation/geometry_functions/planner.py` (or `registry.py` / `engine.py` unit-scale coupling resolver): When a `cube` solid is constructed with unknown scale $a$ (`regular_polygon` / `cube` without explicit `side`) and a verified `segment_length(X, Y, v)` premise connects:
     - an opposite-vertex space diagonal of the cube (e.g. `AC'`, `BD'`, `CA'`, `DB'`): deterministically derive certified edge $a = v / \sqrt{3}$ (exact `Radical` arithmetic) and record a verified derivation step in the certificate/plan;
     - a face diagonal of the cube (e.g. `AC`, `BD`, `AB'`, `AD'`, etc.): deterministically derive certified edge $a = v / \sqrt{2}$;
     - reject with `INCONSISTENT_FACTS` if an explicit side length AND diagonal length contradict each other ($d \neq a\sqrt{3}$ or $d_f \neq a\sqrt{2}$).
  2. Keep `Source Gate` (`registry.kiem_nguon`) **100% strict** — Model 1 must NEVER compute $3\sqrt{3}/\sqrt{3} = 3$ itself or fabricate `"cạnh = 3"` into a quote! The deduction belongs strictly in the verified deterministic geometric kernel.

### 3.3 Impact on Session 2
- **Direct Synergy with Session 2:** Session 2 is integrating Construction Planner `/2` (`backend/experimental/construction_planner/`). Adding diagonal-to-edge scale derivation in `Exact Kernel /24` / `Planner /26` should be coordinated with Session 2 so both the current exact kernel and Construction Planner `/2` emit consistent verified derivation certificates and obey `check_relation` Gram-metric checks.

### 3.4 Required Contract Regression Tests
- Positive exact tests: cube space diagonal `3√3 -> a=3, V=27`; cube face diagonal `4√2 -> a=4, V=64`; symbolic diagonal `a√3 -> V=a³`.
- Negative contradiction test: cube with `cạnh = 3` AND `đường chéo AC' = 5` must refuse with `INCONSISTENT_FACTS` (`0` wrong-served).
- Zero-bypass test: verifying `Source Gate` still refuses any payload claiming `side=3` with quote `"đường chéo AC' = 3√3"`.

---

## Owner Decision Summary Required Before Shared Contract Execution

| Proposal | Shared Files Touched (Deferred) | Blocks Session 1 Completion? | Recommended Action |
|---|---|---|---|
| **P1: Shared Semantic Cache Fingerprint** | `runtime_identity.py`, `main.py` (`CACHE_VERSION`), `cache_identity.lock.json` | **No** (Model 1 local caches already protected in Session 1) | Approve & apply at coordinated Session 1 + Session 2 merge |
| **P2: Live Gemini `L4`/`L5` Wire Capture & Unpack** | `typed_fact_next_extraction.py` | **No** (`ALLOW_LIVE_AI=0` in Session 1) | Approve Stage A hook + 2-call live budget to capture & fix `L4`/`L5` |
| **P3: Cube-From-Diagonal Kernel Derivation (`C10`)** | `planner.py` / `engine.py` / `registry.py` | **No** (Model 1 now faithfully refuses `C10` without fabrication) | Schedule in shared Geometry Kernel / Session 2 coordination wave |
