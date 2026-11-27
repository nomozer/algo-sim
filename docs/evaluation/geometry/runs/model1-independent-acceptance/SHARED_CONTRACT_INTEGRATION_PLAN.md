# SHARED_CONTRACT_INTEGRATION_PLAN — Model 1 Proposals & Session 2 Coordination

**Run ID:** `model1-independent-acceptance`  
**HEAD:** `a4fd6fb026539c973b150c2b7fb7437593074493` (`working_tree_clean: false`)  
**Base (`main` / `origin/main`):** `08b40cc3cff9c2a66adec60dfa0b5b3808f82a62`  
**Shared Contracts Modified in This Run:** `NONE` (`0` edits to `registry.py`, `planner.py`, `engine.py`, `adapter4_route.py`, `typed_fact_next*.py`, `main.py`, `runtime_identity.py`, `cache_identity.lock.json`)

---

## 1. Proposal P1 — `model1_semantic_fingerprint` inside `CACHE_IDENTITY_KEY`

- **Problem:** Prior edits inside `local_slm_extractor.py`, `local_slm_runtime.py`, `local_geometry_parser.py`, `slm_verified_normalizer.py`, or `adaptive_input_router.py` only rotated `CACHE_IDENTITY_KEY` if manual string versions were bumped.
- **Readiness Evidence (Measured in `test_p3_proposal1_semantic_fingerprint_detects_module_edit_without_version_bump`):** `compute_model1_semantic_fingerprint()` computes a deterministic 64-hex SHA-256 over the 6 Model-1 semantic files (`b3d993b90cb0479ddd183701bf9e38d9e890cc8137a8665432f7cddb695ebf70`). Mutating one byte in `local_geometry_parser.py` without changing version strings immediately changes the fingerprint and invalidates stale composite keys.
- **Target Integration Window:** Wire `model1_semantic_fingerprint` into `hybrid_surface()` inside `backend/app/runtime_identity.py`, bump `CACHE_VERSION = 158 -> 159`, and re-lock `backend/cache_identity.lock.json` ONLY during the approved integration commit alongside Session 2.
- **Blast Radius:** Deterministic 1-line addition in `runtime_identity.py`; cache keys miss safely on semantic updates with zero refusal/cache corruption risk.

---

## 2. Proposal P2 — Gemini `L4`/`L5` `TransportExtractor._normalize_transport_payload` Hardening

- **Live Capture Status:** `BLOCKED_LIVE_CAPTURE_APPROVAL` (`ALLOW_LIVE_AI=0`, no paid/live Gemini API calls permitted without explicit owner budget & capture approval).
- **Problem:** Live `/20` Gemini paired diagnosis (`L4`/`L5`) observed malformed/empty transport payloads bypassing normalized wire failure semantics or needing consistent normalization parity with local SLM output.
- **Readiness Evidence (Measured in `test_p3_proposal2_transport_extractor_stays_fail_closed_on_malformed_and_unquoted_wire`):** Verified offline with `TransportExtractor`: missing `schema_version` fails closed with `SCHEMA_VERSION_MISMATCH`; invalid field types (`premises: "NOT_A_LIST"`) fail closed with `INVALID_TYPED_FACT_NEXT`; incomplete payloads raise `TypedFactNextValidationError` under `parse_typed_fact_next_v2`. Schema and Source Gate remain completely unrelaxed.
- **Target Integration Window:** Clean single-function update inside `backend/app/ai/typed_fact_next_extraction.py` when shared contracts unlock and live capture is approved, followed by live Gemini paired smoke check (`L1–L5`).
- **Blast Radius:** Isolated to Gemini transport normalization; never touches Source Gate or Exact Kernel invariants.

---

## 3. Proposal P3 — `Holdout-7 C10` Exact Kernel Cube-from-Diagonal Deduction Rule

- **Problem:** `Holdout-7 C10` (`Cho hình lập phương ABCD.A'B'C'D' có đường chéo AC' = 3√3. Tính thể tích...`) is faithfully emitted by Model 1 as unitless cube + `segment_length(AC', 3√3)` (after `BUG-A2` guarantees zero side fabrication), then refuses cleanly with `MISSING_DIMENSION` because Exact Kernel `engine.py` / `registry.py` only derives edge `a` from explicit edge length, face perimeter/area, or total area — not space diagonal `d = a√3` or face diagonal `df = a√2`.
- **Readiness Evidence (Measured in `test_p3_proposal3_cube_diagonal_exact_deduction_and_contradiction_prototype`):** Exact squared-rational prototype proves:
  - Space diagonal `AC'^2 = 27 => a^2 = 27/3 = 9 => a = 3, V = 27`.
  - Face diagonal `df^2 = 32 => a^2 = 32/2 = 16 => a = 4, V = 64`.
  - Symbolic `d = a√3` (`coeff^2 = 3`) `=> a_coeff^2 = 1`.
  - Contradiction (`side = 3` and `AC' = 5`) rejects deterministically with `INCONSISTENT_FACTS`.
  - Forged `side = "3"` quoting `"đường chéo AC' = 3√3"` continues to fail Source Gate (`REFUSED`).
- **Target Integration Window:** Add exact `a^2 = d_space^2 / 3` & `a^2 = d_face^2 / 2` consistency rule into Exact Kernel cube builder (`engine.py`), bump `CACHE_VERSION`, and perform a single coordinated re-freeze of `EVALUATION_CANDIDATE.json` (`PENDING_COORDINATED_FREEZE`) after both Model 1 and Session 2 land.

---

## 4. Session 2 Cross-Check & Conflict-Free Merge Plan

- **Session 2 Branch Checked:** `feat/dynamic-construction-planner-model2` at `bf48cbe8a` (`git diff --name-only 08b40cc3c..HEAD`).
- **File Overlap Matrix:** **`0` shared-contract edits and `0` Model-1 file overlaps** (`Session 2` modifies only `backend/app/simulation/construction/**`, `backend/app/simulation/step_edit_router.py`, `frontend/**`, Session 2 tests/scripts, and canonical docs).
- **Candidate Freeze Coordination:** Existing historical `docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json` is intentionally kept untouched (`PENDING_COORDINATED_FREEZE`) rather than mutated prematurely on one branch.
- **Recommended Merge Sequence:**
  1. Keep `main` at `08b40cc3c` untouched until owner signs off both branches.
  2. Integrate Model 1 (`feat/model1-text-capability-performance`) and Session 2 (`feat/dynamic-construction-planner-model2`), resolving canonical docs top blocks cleanly in one documentation reconciliation step.
  3. Apply Proposals P1 + P2 + P3 + Session 2's `adapter4_route.py` / `registry.py` operator promotion in **one coordinated shared-contract bump**: increment `CACHE_VERSION` once, regenerate `cache_identity.lock.json`, and run `--freeze` once on `EVALUATION_CANDIDATE.json` (`PENDING_COORDINATED_FREEZE`) followed by full T3 + live independent blind acceptance.
