# CURRENT_STATE.md — AlgoSim Single Living Handoff Document

> `DOCUMENTATION_COMMIT_ROLE = SELF` — Single authoritative handoff state for developers, coding agents, and external review (updated in place after each completed task; never create `CURRENT_STATE_V2.md` or ad-hoc `REPORT.md` / `HANDOFF.md` summaries). Deep-dive evidence and numbers live in canonical owners linked below rather than duplicating them here.

---

## 1. Version & Identity
- **Candidate `176` frozen & locally qualified (Gates A–D PASS; Gate E Docker blocked).** Status: **`OWNER_REVIEW_READY_QUALIFICATION_BLOCKED`** (Docker Desktop Linux engine pipe unavailable on host; pending Owner review before any `git push`, `v1.0.0` tag, or production backend cutover). See [evaluation results](evaluation/results.md) and [open issues](OPEN_ISSUES.md).
- **Product:** AlgoSim — Interactive 3D Spatial Geometry Simulation System (Vietnamese Grades 11–12).
- **Repository & Branch:** `WT-MAIN`, branch `main` (frontend `package.json`: `"0.1.0"`), not pushed.
- **Product / Freeze Commits:** Product `15933b8bc6c0a083305c678f1c8aefc8bbebfe2a` (frontend R1/V1/S1 on top of backend product `2b7790b58`, docs decoupling `482e64a06`, L6 input restore `efe5b8e3b`), Candidate `176` Freeze `209ae2f35b6642e73cda249f181022110ecc474b` (first freeze `8f7ef2441`; prior Candidate `175` Freeze `6381ef782`; see [`evaluation/reproducibility.md`](evaluation/reproducibility.md) for `research-candidate-168` and Candidates `169`–`176`).

## 2. Active Evaluation Candidate & Cache Identity
- **Frozen active candidate (`EVALUATION_CANDIDATE.json`):** **`176`** (`188` measured files, `tree_hash = f77d2c6b082af7b05b764815a7f664383632949c4923a210443d3189ecc0dcd5`, `SEALED = DA_NIEM_PHONG`).
- **Locked cache version:** `"180"` (`semantic_environment_hash = 4644c0f144de43315c448fdad40801f16b21d68bd7e9372de693053291f8b1ab`, LF SHA-256 `5247984f222dbf986502310623869741487c585384a0bfb7e38526c155c24fd7`; `179:route-d*` and `178:route-d*` rows MISS, `tests/test_cache_readout_fold_invalidation.py`). 177 changed the served Scene3D (step explanations, construction witnesses, goal groups, base title, step text; `176:route-d*` MISS); 178 stops naming a plane after three collinear points (`177:route-d*` MISS); 179–180 fold a goal readout that rests on a construction onto the step completing the given solid, so an oblique prism volume is served by the dynamic construction while a goal read off the given solid alone keeps its observation step. [`reproducibility.md`](evaluation/reproducibility.md) records the verification commands and historical identities.
- **Preserved References:** Tag `research-candidate-168` (`0d12515989a7863344449bf13f0c8af72acb1098`), Candidates `169`–`175`, preview fixture bundles `fixtures-hybrid-preview-v168` / `v175`, Windows ACL-locked `fixtures-hybrid-preview-v174` (archived at `<storage_root>/archive/docs-restructure-c175/`). Runtime fixtures now live under `tests/fixtures/geometry/`; script outputs go to `<storage_root>/evidence/script-runs/`.

## 3. Runtime & Model Configuration
- **Default Route (`HYBRID_ROUTE_MODE`):** `local-only-scoped` (`ALLOW_LIVE_AI = "0"`, zero external cloud AI calls by default).
- **Model 1:** `AxoV9 Q4_K_M` (`Qwen3-0.6B` local GGUF via `llama.cpp`, resolved via `backend/app/runtime_paths.py::resolve_local_slm_cache_dir()`).
- **Planner & Model 2:** Symbolic `M0` (`DEFAULT_SEARCH_ENGINE = "optimized"`, `max_plans = 3`) + `Model 2` (`DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, `Rel98` preserved, `AXO_VACL_MODE = "off"`).
- **Ingestion Scope (`TEXT_ONLY_LOCAL_MODEL1`):** Plain text, `.docx`, and text-layer `.pdf` supported locally; image OCR runs independently outside this scope (fails closed HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED`).

## 4. Architecture Overview (`Hybrid /4`)
`Vietnamese Problem -> Model 1 (TypedFactNext /2) -> Source Gate (registry.kiem_nguon) -> FactGraph & Goal-Directed Planner /26 (M0 + v5_shipped) -> Exact Kernel /24 (Fraction, Radical, Metric Gram) -> Adapter /4 & Continuity (presentation_adapter.py, educational_presentation.py, construction_continuity.py) -> Unified Scene3D + 2D Illustration`
- Legacy `LLM_ONLY`, `Adapter /3`, and `Compiler C` remain retired; `semantic_program/route.py::verify_and_compile` (`RequestContract`) stays internal (`COMPATIBILITY_REQUIRED`).
- Full diagram & dependency boundaries: [`architecture/overview.md`](architecture/overview.md).

## 5. Latest Changes (`live-construction-integrity-c176`, Candidate `176`)
- **Construction sequence integrity (`quantity_annotations.py`, `scene3d-angle-construction.ts`, `scene3d-semantic-policy.ts`):** witness marker arms rest only on segments built at or before their step; dihedral rays stop at the nearest named point; the step that first draws an angle construction names it; highlights never target a never-drawn `superseded_math_helper`.
- **Every-step live review fixes (`15933b8bc`):** R1 explicit line step shows its own line (`measurementOnlyLinesAt`); V1 reused given edge keeps structural colour until its witness step (`isPerpendicularWitnessRoleGated`); S1 sphere foundation great circle not treated as a section (reference radius visible at its step).
- **Docs dependency decoupling:** `132` runtime fixtures under `tests/fixtures/geometry/`, outputs redirected to storage, pre-registered L6 inputs restored byte-exact (`efe5b8e3b`); structure gate checks living-doc path references.
- **Open (backend served content ⇒ Candidate `177`):** W4 great-circle normal under a non-identity metric (`15/27` great circles miss their radius), D4 scaffold size in a missing-dimension prompt, L1 multi-goal height retirement, D1 undrawn diagonals named in step text, W1–W3 missing `⊥` witnesses, D3 duplicate midpoint — [`OPEN_ISSUES.md`](OPEN_ISSUES.md).

## 6. Actual Supported Capabilities
- Polyhedral geometry (tetrahedra, regular/right/oblique pyramids, prisms, cubes, cuboids), curved solids (cylinders, cones, spheres, inspheres/circumspheres, frustums/sections), `Oxyz` analytic frames, cross-sections, distances (point-plane, skew lines via `common_perpendicular`), signed/acute dihedrals, and multi-method construction switching (`max_plans = 3`, Student zero-leak Mode A + Teacher Step Editor).
- Authoritative capability module & consolidated overview: `backend/app/simulation/product_capability.py` · [`architecture/overview.md`](architecture/overview.md).

## 7. Current Qualification Gates Summary
- On frozen Candidate `176` (`209ae2f35`): Gate A T3 `FULL_PRODUCT_GATE_PASS` (`16,844` pytest passed / `11` skipped / `35` deselected / `13` xfailed, `228` Vitest files / `2,555` tests, build `5.73 s`, demo `5/5 + 1/1`, crash `6/6`, total `2,917.2 s`), Gate B L6 `211/211`, Gate C PG16 `22/22`, pooled non-dev `370/370` + `54/54`, latency `170/170` (`6,386.11 ms`), publication safety, docs IA + audit, clean regeneration, cache lock and candidate verify PASS. Gate E (`Docker Linux 4c/4G`) BLOCKED. Details in [`evaluation/results.md`](evaluation/results.md).

## 8. Live Verification & Browser Evidence Summary
- Live-first every-step 3D in the student UI (`local-only-scoped`, cold DB, `0` external requests, `0` provider calls): `103` Vietnamese prompts (`73` existing + `18` FRESH_C176_DEV + `12` FRESH_C176_HELDOUT opened after the freeze) + `5` samples, every plan tab with forward/back/jump; `68` served / `28` refused / `7` unsupported; outcome by cause `63` pass-served, `4` conditional, `1` qualitative, `20` expected-cause refusals, `13` fail-closed refusals on servable cases, `2` safe refusals with a different cause. Held-out `6/9` servable served, `6/6` answers correct. Cold p50 `1,063–1,422 ms`, warm p50 `51–65 ms` (two runs). RBAC `403/200/422`. Every contact sheet reviewed directly (`visual-review/final_sheet_review.md`, `90` entries) — evidence under `<storage_root>/evidence/live-construction-integrity-c176/`.

## 9. Open Issues & External Blockers
- External Docker Linux `4c/4G` Gate E (`dockerDesktopLinuxEngine` pipe unavailable), remote CI (unpushed `main`), backend VPS deployment pending, independent `H-1` holdout (`94` VMMU unopened), `VACL` offline (`3` C21 templates refreshed under `tests/fixtures/geometry/runs/hybrid-master-backend-replacement/` pending Owner decision), `TEXT_ONLY_LOCAL_MODEL1`, fail-closed NLU/metric boundaries (`FRESH_C172_05`, `C174_CONE_AXIAL`, `C174_OXYZ_LINE_PLANE`, `FRESH_C175_08..12`), `6` pre-existing sample history `404` console entries for newly registered users, and Windows ACL-locked legacy artifacts (`fixtures-hybrid-preview-v174` + `4` `.pyc` + `17` empty dirs archived to storage without `takeown`) — details in [`OPEN_ISSUES.md`](OPEN_ISSUES.md).

## 10. Research Boundaries & Git-Blob Fallback Classification
- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`94` sealed VMMU samples unopened); `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`).
- `ddf319c79` Git-blob fallback audit (`11` backend files): `1` `COMPATIBILITY_REQUIRED` (`scripts/reconcile_and_compare_construction_v2.py`), `4` `SAFE_GIT_FALLBACK`, `6` `HISTORICAL_EVIDENCE_FALLBACK`.

## 11. Release Status (Strict Separation)
- **Local Product Qualification:** Local Gates A–D passed on frozen Candidate `176` (`209ae2f35`); Gate E (`Docker Linux 4c/4G`) blocked on host Docker pipe unavailability (`OWNER_REVIEW_READY_QUALIFICATION_BLOCKED`).
- **Owner Acceptance:** Ready for Owner review on `WT-MAIN` (`main`, not pushed); local workspace runs at `http://localhost:3000`.
- **Software Release / Tagging:** Held pending Gate E & Owner acceptance (no `git push`, no `v1.0.0` version bump or release tag).
- **Production Deployment:** Frontend Vercel verified at `https://hoclieu.tech`; backend VPS & managed PG16 `PENDING`.
- **Scientific Validation (`H-1`):** `NOT_MEASURED`.

## 12. Canonical Links
- **Navigation Hub:** [`docs/README.md`](README.md) · **Changelog:** [`CHANGELOG.md`](../CHANGELOG.md)
- **Rules & Storage:** [`docs/RULES.md`](RULES.md) · [`development/testing.md`](development/testing.md) · [`development/storage.md`](development/storage.md)
- **Design & Evaluation:** [`frontend/design-system.md`](frontend/design-system.md) · [`evaluation/results.md`](evaluation/results.md) · [`evaluation/reproducibility.md`](evaluation/reproducibility.md) · [`OPEN_ISSUES.md`](OPEN_ISSUES.md)
