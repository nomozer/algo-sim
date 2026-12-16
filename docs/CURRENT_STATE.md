# CURRENT_STATE.md — AlgoSim Single Living Handoff Document

> `DOCUMENTATION_COMMIT_ROLE = SELF` — Single authoritative handoff state for developers, coding agents, and external review (updated in place after each completed task; never create `CURRENT_STATE_V2.md` or ad-hoc `REPORT.md` / `HANDOFF.md` summaries). Deep-dive evidence and numbers live in canonical owners linked below rather than duplicating them here.

---

## 1. Version & Identity
- **Candidate `175` frozen & locally qualified (Gates A–D PASS; Gate E Docker blocked).** Status: **`OWNER_REVIEW_READY_QUALIFICATION_BLOCKED`** (Docker Desktop Linux engine pipe unavailable on host; pending Owner review before any `git push`, `v1.0.0` tag, or production backend cutover). See [evaluation results](evaluation/results.md) and [open issues](OPEN_ISSUES.md).
- **Product:** AlgoSim — Interactive 3D Spatial Geometry Simulation System (Vietnamese Grades 11–12).
- **Repository & Branch:** `WT-MAIN`, branch `main` (frontend `package.json`: `"0.1.0"`).
- **Product / Freeze Commits:** Product `a6672a35c9ecc7d16e3bc0ee60c77a7cabc0d3f4` (building on C175 implementation `44a86d2327d716e47879f2e8feba71a93b2bcba4`), Fixtures `ce7a6521f6b7b3018b8a01247c1d4208f0ba88d8`, Candidate `175` Freeze `6381ef782ae9d63e7f1f267488b7ab33a356973d` (prior Candidate `174` Product `d3a067465e5d68f6b462c29dc15cd0b6c417f58d` / Freeze `8922d89a1760362813620fa3a73efe73adae5119`; see [`evaluation/reproducibility.md`](evaluation/reproducibility.md) for preserved `research-candidate-168` and Candidates `169`–`175` hashes).

## 2. Active Evaluation Candidate & Cache Identity
- **Frozen active candidate (`EVALUATION_CANDIDATE.json`):** **`175`** (`188` measured files, `tree_hash = 87c0fca8712d8c4e697365dd57d078c75e551adb80013f3b42c5fefb3bc6f5d6`, `SEALED = DA_NIEM_PHONG`).
- **Locked cache version:** `"176"` (`semantic_environment_hash = 54dd0d413bb4829b5fd92cd004dd03c7f0970e67ddb6414372746937611632b0`, LF SHA-256 `509c844865c65fdd8a377b5f91df47a7860b2a26ea2307d2272876a9f283a4b7`; `175:route-d*` rows MISS). [`reproducibility.md`](evaluation/reproducibility.md) records the verification commands and historical identities.
- **Preserved References:** Tag `research-candidate-168` (`0d12515989a7863344449bf13f0c8af72acb1098`), Candidates `169`–`174`, preview fixture bundle `fixtures-hybrid-preview-v168` (`v168`), refreshed `fixtures-hybrid-preview-v175` (`v175`, `41` envelopes), and Windows ACL-locked `fixtures-hybrid-preview-v174` (archived at `<storage_root>/archive/docs-restructure-c175/`); zero-caller duplicates were pruned from `docs/` under link-safe verification.

## 3. Runtime & Model Configuration
- **Default Route (`HYBRID_ROUTE_MODE`):** `local-only-scoped` (`ALLOW_LIVE_AI = "0"`, zero external cloud AI calls by default).
- **Model 1:** `AxoV9 Q4_K_M` (`Qwen3-0.6B` local GGUF via `llama.cpp`, resolved via `backend/app/runtime_paths.py::resolve_local_slm_cache_dir()`).
- **Planner & Model 2:** Symbolic `M0` (`DEFAULT_SEARCH_ENGINE = "optimized"`, `max_plans = 3`) + `Model 2` (`DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, `Rel98` preserved, `AXO_VACL_MODE = "off"`).
- **Ingestion Scope (`TEXT_ONLY_LOCAL_MODEL1`):** Plain text, `.docx`, and text-layer `.pdf` supported locally; image OCR runs independently outside this scope (fails closed HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED`).

## 4. Architecture Overview (`Hybrid /4`)
`Vietnamese Problem -> Model 1 (TypedFactNext /2) -> Source Gate (registry.kiem_nguon) -> FactGraph & Goal-Directed Planner /26 (M0 + v5_shipped) -> Exact Kernel /24 (Fraction, Radical, Metric Gram) -> Adapter /4 & Continuity (presentation_adapter.py, educational_presentation.py, construction_continuity.py) -> Unified Scene3D + 2D Illustration`
- Legacy `LLM_ONLY`, `Adapter /3`, and `Compiler C` remain retired; `semantic_program/route.py::verify_and_compile` (`RequestContract`) stays internal (`COMPATIBILITY_REQUIRED`).
- Full diagram & dependency boundaries: [`architecture/overview.md`](architecture/overview.md).

## 5. Latest Changes (`construction-integrity-closure-c175`, Candidate `175`)
- **Construction Sequence Integrity & Causal Ordering (`graph.py`, `state.py`, `educational_presentation.py`, `presentation_adapter.py`):**
  - Fixed solid topology classification for hexagonal/higher-order pyramids (`S.ABCDEF`), separated circumsphere boundary vertices from interior centers (`O`), enforced grounded-only GIVEN/INIT lengths (removing ungrounded derived `a√7` altitude or lateral edge leakage), and normalized pyramid base → center → altitude → apex step order while retiring duplicate height lines.
  - Added oblique-prism slant altitude step with grounded length, insphere `perpendicular_witness` targets aligned to actual `base_poly_*`/`plane3`, `_collect_foot_prereqs` causal ordering for interior feet (`O`), selective suppression of redundant `op.project_point_to_plane` only when the altitude is not a primary distance/target witness (`test_student_ready_geometry.py`), and the `MEASURE_GOAL` causal folding guard.
- **Unified 2D/3D Presentation & Selective Pedagogical Explanations (`display_names.py`, `source_entities.py`, `scene3d-semantic-policy.ts`, `illustration-renderer.ts`):**
  - Eliminated mechanical `«...»` guillemets / compound nouns across common geometric nouns (`hình nón`, `hình trụ`, `đường tròn giao tuyến`, `giao tuyến`, `giao tuyến (P) ∩ (β)`), excluded non-plane paren tags (`mặt cầu (S)`, `đường tròn (C)`), synchronized 2D/3D visibility lifecycles & certified right-angle markers, and regenerated `geometry-samples.json` + `advanced-geometry-samples.json`.
  - Tightened `"Xem giải thích"` gating (`13/165` steps across `22` official samples: `given=0`, `constructed=0`, `derived=12`, `auxiliary=1`; `0` hidden-target sync issues; `0/177` right-angle marker issues; `0` mechanical labels) and kept `22/22` strict monotonic step progression (`Bước 1..M`).
- **NLU Generalization & Fail-Closed Boundaries (`local_curved_sphere_lowering.py`, `local_geometry_parser.py`, `registry.py`):**
  - Recovered curved-solid secant/radius/area phrasings (`FRESH_C172_06` `4πa²`, `FRESH_C173_09` `16πa²`, `FRESH_C173_11` `4a`, `C174_SPHERE_SECANT` `8a`) and flagship/paraphrase prompts (`local-only-scoped`, `ALLOW_LIVE_AI=0`) with zero student answer leaks; preserved fail-closed single-solid `AMBIGUOUS_REFERENCE` avoidance (`FRESH_C172_07`) and domain/invalid boundaries (`FRESH_C175_08..12`).
- **Link-Safe `docs/` Restructuring, Hygiene Ceiling & Graphify:** Archived `1,417` obsolete zero-caller files (`41.67 MiB`) to `<storage_root>/archive/docs-restructure-c175/` while restoring all `132` runtime-loaded SHA-256-verified test fixtures (`0` lost pytest IDs `16,857->16,857` & Vitest IDs `2,546->2,546`); reduced `docs/` net footprint from `3,863` files (`150.81 MiB`) to `2,575` files (`111.14 MiB`, net `-1,288` files / `-39.67 MiB`), enforced `_HYGIENE_MAX_DOCS_FILES=2625` & `_HYGIENE_MAX_DOCS_BYTES=121_782_369` with fault-injection tests, refreshed `C21` pending templates & `fixtures-hybrid-preview-v175`, and rebuilt `graphify-out/` (`33,032` nodes / `104,669` edges / `624` communities).


## 6. Actual Supported Capabilities
- Polyhedral geometry (tetrahedra, regular/right/oblique pyramids, prisms, cubes, cuboids), curved solids (cylinders, cones, spheres, inspheres/circumspheres, frustums/sections), `Oxyz` analytic frames, cross-sections, distances (point-plane, skew lines via `common_perpendicular`), signed/acute dihedrals, and multi-method construction switching (`max_plans = 3`, Student zero-leak Mode A + Teacher Step Editor).
- Authoritative capability module & consolidated overview: `backend/app/simulation/product_capability.py` · [`architecture/overview.md`](architecture/overview.md).

## 7. Current Qualification Gates Summary
- Formal Gate A (`full-gate.mjs`: `FULL_PRODUCT_GATE_PASS`, `16,835` backend pytest passed / `10` skipped / `35` deselected / `13` xfailed in `2,941.23 s`, `227` Vitest files / `2,546` tests passed, `tsc -b && vite build` `5.83 s` / `6.8 s` wrapper, demo `5/5 + 1/1`, crash `6/6`, total `3,117.5 s`), Gate B (`211/211` `L1=L4=L6`, `j1=8/8`, `j2_ok=true`, `j4=30/30+6/6+2/2`, `i8_ok=true`), Gate C (`22/22` PG16 via local `.superpowers/pgsql16/pgsql/bin` in `237.03 s`), Pooled Non-Dev Audit (`424` dedup: `370/370` solved, `0` L4 failures, `54/54` safe rejections, `4/4` `FIN_MIX_H3`), Latency (`170/170` solved, `0` L4 failures, `total_wall_ms = 6,351.07`), `check_publication_safety.py --head` (`PASS`, `4258` scanned, `0` violations), and `audit_docs_information_architecture.py` (`PASS`) all passed on frozen Candidate `175` (`6381ef782ae`). Gate E (`Docker Linux 4c/4G`) remains blocked (`open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified`) — details in [`evaluation/results.md`](evaluation/results.md).

## 8. Live Verification & Browser Evidence Summary
- Live Playwright every-step E2E acceptance (`127.0.0.1:8000` + `127.0.0.1:3000`, `axo_c175.db`, `local-only-scoped`, `0` external requests, `0` leaked answers): `22/22` official samples captured across every step `1..M` in both 3D & 2D (`165` steps × 2 = `330` PNGs, `22/22` strict monotonic `Bước 1/M .. M/M`, `6` pre-existing optional library metadata `404` console entries / `0` `pageerror`s), `73` cold live prompts across `LA` (`26`: `21` SERVED / `4` REFUSED / `1` unsupported), `FRESH_C172` (`12`: `7` SERVED / `5` REFUSED), `FRESH_C173` (`14`: `12` SERVED / `2` REFUSED), `FRESH_C174` (`9`: `5` SERVED / `2` REFUSED / `2` unsupported), and pre-registered `FRESH_C175` (`12`: `7/7` positive paraphrases `SERVED` incl. targeted `K.EFGH` `14`-step section check + `5/5` controls refused/unsupported cleanly), Step Editor RBAC (`student 403` / `teacher 200 v1` / invalid edit `422 STEP_TYPE_MISMATCH` keeping `v1`), and direct `read_file` visual inspection of `24` contact sheets + `13` full-res PNGs (`37` artifacts representing `356` underlying screenshots) — evidence under `<storage_root>/evidence/construction-integrity-closure-c175/`.

## 9. Open Issues & External Blockers
- External Docker Linux `4c/4G` Gate E (`dockerDesktopLinuxEngine` pipe unavailable), remote CI (unpushed `main`), backend VPS deployment pending, independent `H-1` holdout (`94` VMMU unopened), `VACL` offline (`3` C21 templates refreshed under `tests/fixtures/geometry/runs/hybrid-master-backend-replacement/` pending Owner decision), `TEXT_ONLY_LOCAL_MODEL1`, fail-closed NLU/metric boundaries (`FRESH_C172_05`, `C174_CONE_AXIAL`, `C174_OXYZ_LINE_PLANE`, `FRESH_C175_08..12`), `6` pre-existing sample history `404` console entries for newly registered users, and Windows ACL-locked legacy artifacts (`fixtures-hybrid-preview-v174` + `4` `.pyc` + `17` empty dirs archived to storage without `takeown`) — details in [`OPEN_ISSUES.md`](OPEN_ISSUES.md).

## 10. Research Boundaries & Git-Blob Fallback Classification
- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`94` sealed VMMU samples unopened); `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`).
- `ddf319c79` Git-blob fallback audit (`11` backend files): `1` `COMPATIBILITY_REQUIRED` (`scripts/reconcile_and_compare_construction_v2.py`), `4` `SAFE_GIT_FALLBACK`, `6` `HISTORICAL_EVIDENCE_FALLBACK`.

## 11. Release Status (Strict Separation)
- **Local Product Qualification:** Local Gates A–D passed on frozen Candidate `175` (`6381ef782ae`); Gate E (`Docker Linux 4c/4G`) blocked on host Docker pipe unavailability (`OWNER_REVIEW_READY_QUALIFICATION_BLOCKED`).
- **Owner Acceptance:** Ready for Owner review on `WT-MAIN` (`main`); local workspace runs at `http://localhost:3000`.
- **Software Release / Tagging:** Held pending Gate E & Owner acceptance (no `git push`, no `v1.0.0` version bump or release tag).
- **Production Deployment:** Frontend Vercel verified at `https://hoclieu.tech`; backend VPS & managed PG16 `PENDING`.
- **Scientific Validation (`H-1`):** `NOT_MEASURED`.

## 12. Canonical Links
- **Navigation Hub:** [`docs/README.md`](README.md) · **Changelog:** [`CHANGELOG.md`](../CHANGELOG.md)
- **Rules & Storage:** [`docs/RULES.md`](RULES.md) · [`development/testing.md`](development/testing.md) · [`development/storage.md`](development/storage.md)
- **Design & Evaluation:** [`frontend/design-system.md`](frontend/design-system.md) · [`evaluation/results.md`](evaluation/results.md) · [`evaluation/reproducibility.md`](evaluation/reproducibility.md) · [`OPEN_ISSUES.md`](OPEN_ISSUES.md)
