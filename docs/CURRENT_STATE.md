# CURRENT_STATE.md — AlgoSim Single Living Handoff Document

> `DOCUMENTATION_COMMIT_ROLE = SELF` — Single authoritative handoff state for developers, coding agents, and external review (updated in place after each completed task; never create `CURRENT_STATE_V2.md` or ad-hoc `REPORT.md` / `HANDOFF.md` summaries). Deep-dive evidence and numbers live in canonical owners linked below rather than duplicating them here.

---

## 1. Version & Identity
- **Candidate `177` frozen & locally qualified (Gates A–D PASS; Gate E Docker blocked).** Status: **`OWNER_REVIEW_READY_QUALIFICATION_BLOCKED`** (Docker daemon not running on host; pending Owner review before any `git push`, `v1.0.0` tag, or production backend cutover). See [evaluation results](evaluation/results.md) and [open issues](OPEN_ISSUES.md).
- **Product:** AlgoSim — Interactive 3D Spatial Geometry Simulation System (Vietnamese Grades 11–12).
- **Repository & Branch:** `WT-MAIN`, branch `main` (frontend `package.json`: `"0.1.0"`), not pushed.
- **Product / Freeze Commits:** Product `ab71b942d34cdbb05480a51e2ec4289eb94dd974` (frontend `⊥` selector on top of backend product `37eb798a8` `CACHE_VERSION = 180`), Candidate `177` Freeze `db8a9d8737e4f60122a416d314464ea1d9e37c9f` (earlier 177 freezes `ddc2a35ff` … `cf85674b4`; prior Candidate `176` Freeze `209ae2f35`; see [`evaluation/reproducibility.md`](evaluation/reproducibility.md) for `research-candidate-168` and Candidates `169`–`177`).

## 2. Active Evaluation Candidate & Cache Identity
- **Frozen active candidate (`EVALUATION_CANDIDATE.json`):** **`177`** (`188` measured files, `tree_hash = f35e00d7ffb23e716d0f5ac71de4ac4f49a3a004c74e88cfa3bd26ea18705dce`, `SEALED = DA_NIEM_PHONG`).
- **Locked cache version:** `"180"` (`semantic_environment_hash = 4644c0f144de43315c448fdad40801f16b21d68bd7e9372de693053291f8b1ab`, LF SHA-256 `5247984f222dbf986502310623869741487c585384a0bfb7e38526c155c24fd7`; `179:route-d*` and `178:route-d*` rows MISS, `tests/test_cache_readout_fold_invalidation.py`). 177 changed the served Scene3D (step explanations, construction witnesses, goal groups, base title, step text; `176:route-d*` MISS); 178 stops naming a plane after three collinear points (`177:route-d*` MISS); 179–180 fold a goal readout that rests on a construction onto the step completing the given solid, so an oblique prism volume is served by the dynamic construction while a goal read off the given solid alone keeps its observation step. [`reproducibility.md`](evaluation/reproducibility.md) records the verification commands and historical identities.
- **Preserved References:** Tag `research-candidate-168` (`0d12515989a7863344449bf13f0c8af72acb1098`), Candidates `169`–`176`, preview fixture bundles `fixtures-hybrid-preview-v168` / `v175`, Windows ACL-locked `fixtures-hybrid-preview-v174` (archived at `<storage_root>/archive/docs-restructure-c175/`). Runtime fixtures now live under `tests/fixtures/geometry/`; script outputs go to `<storage_root>/evidence/script-runs/`.

## 3. Runtime & Model Configuration
- **Default Route (`HYBRID_ROUTE_MODE`):** `local-only-scoped` (`ALLOW_LIVE_AI = "0"`, zero external cloud AI calls by default).
- **Model 1:** `AxoV9 Q4_K_M` (`Qwen3-0.6B` local GGUF via `llama.cpp`, resolved via `backend/app/runtime_paths.py::resolve_local_slm_cache_dir()`).
- **Planner & Model 2:** Symbolic `M0` (`DEFAULT_SEARCH_ENGINE = "optimized"`, `max_plans = 3`) + `Model 2` (`DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, `Rel98` preserved, `AXO_VACL_MODE = "off"`).
- **Ingestion Scope (`TEXT_ONLY_LOCAL_MODEL1`):** Plain text, `.docx`, and text-layer `.pdf` supported locally; image OCR runs independently outside this scope (fails closed HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED`).

## 4. Architecture Overview (`Hybrid /4`)
`Vietnamese Problem -> Model 1 (TypedFactNext /2) -> Source Gate (registry.kiem_nguon) -> FactGraph & Goal-Directed Planner /26 (M0 + v5_shipped) -> Exact Kernel /24 (Fraction, Radical, Metric Gram) -> Adapter /4 & Continuity (presentation_adapter.py, educational_presentation.py, construction_continuity.py) -> Unified Scene3D + 2D Illustration`
- Legacy `LLM_ONLY`, `Adapter /3`, and `Compiler C` remain retired; `semantic_program/route.py::verify_and_compile` (`RequestContract`) stays internal (`COMPATIBILITY_REQUIRED`).
- Full diagram & dependency boundaries: [`architecture/overview.md`](architecture/overview.md).

## 5. Latest Changes (`system-integrity-consolidation-c177`, Candidate `177`)
- **Math & served content (backend, `CACHE_VERSION 177 → 180`):** W4 great circles use plane covectors (+ fatal runtime check `circle3_membership_issues`); D4 base titles state only given data; L1 solid structure never retired by a later goal; D1/named-before-drawn step text names only drawn objects; W1–W3 every perpendicular foot carries an exact witness; D3 existing points/segments reused; incidence-axiom steps carry no explanation; axis Δ and mediator plane get their `⊥`; planes never named after three collinear points; oblique prism volume served by the dynamic construction (readout fold onto the given-solid completion step).
- **Scene3D (frontend):** studied-line cobalt step-gated; one stage notice, camera fit avoids it; coplanar guides for off-triangle section points and projection feet; one `⊥` per (foot, relation) through one selector `chonDauChungNhan`, free arm turned by view (`xoayCanhTuDo`, no server call).
- **Consolidation & guards:** `21` code-named tests renamed to functional names; script inputs resolved from frozen fixtures (`resolve_script_input`), run names restored, two shadowed tests removed, `test_repository_structure_guards.py`; CACHE pins compare with `CACHE_VERSION`; orbit gate revived (`VITE_ENABLE_TEST_HOOKS`, loud `DIST_KHONG_CO_MOC_DO`, `/api/` count during rotation) and stale oracle pins re-pinned.
- **Open:** false refusals `DEV_03`, `DEV_08`/`HO_07`/`C176_DEV_13`, `FRESH_C173_03` static; samples on the legacy builder; `12` store-driven browser scripts need test hooks; latency regression; Docker — [`OPEN_ISSUES.md`](OPEN_ISSUES.md).

## 6. Actual Supported Capabilities
- Polyhedral geometry (tetrahedra, regular/right/oblique pyramids, prisms, cubes, cuboids), curved solids (cylinders, cones, spheres, inspheres/circumspheres, frustums/sections), `Oxyz` analytic frames, cross-sections, distances (point-plane, skew lines via `common_perpendicular`), signed/acute dihedrals, and multi-method construction switching (`max_plans = 3`, Student zero-leak Mode A + Teacher Step Editor).
- Authoritative capability module & consolidated overview: `backend/app/simulation/product_capability.py` · [`architecture/overview.md`](architecture/overview.md).

## 7. Current Qualification Gates Summary
- On Candidate `177` (measured tree `f35e00d7`): Gate A T3 `FULL_PRODUCT_GATE_PASS` (`5f68601eb`: `16,886` pytest passed / `11` skipped / `35` deselected / `13` xfailed, `228` Vitest files / `2,590` tests, total `3,125.3 s`), Gate B L6 `211/211`, Gate C PG16 `22/22`, pooled non-dev `370/370` + `54/54`, latency `170/170` (`7,900.91 ms`, up from `6,386.11`), orbit gate v5 PASS, node harness `156/156`, publication safety, docs IA + audit, clean regeneration, cache lock and candidate verify PASS. Gate E (`Docker Linux 4c/4G`) BLOCKED. Details in [`evaluation/results.md`](evaluation/results.md).

## 8. Live Verification & Browser Evidence Summary
- Live-first every-step 3D in the student UI (`local-only-scoped`, fresh DB, `0` external requests, `0` provider calls): `129` Vietnamese prompts (the `103` C176 prompts + `16` FRESH_C177_DEV + `10` FRESH_C177_HELDOUT) + `5` samples; `88` served / `33` refused / `8` unsupported; by cause `83` pass-served, `4` conditional, `1` qualitative, `23` expected refusals, `16` fail-closed on servable, `2` safe different cause; the `103`-prompt regression is identical to C176. Held-out `8/9` servable served, `8/8` answers correct (agent-authored set). Served cold p50 `1,408 ms`, warm `68 ms`. RBAC `403/200/422`. Rechecks after the `⊥` fixes on the affected cases served clean with one `⊥` per relation — evidence under `<storage_root>/evidence/system-integrity-consolidation-c177/`.

## 9. Open Issues & External Blockers
- External Docker Linux `4c/4G` Gate E (Docker daemon not running), remote CI (unpushed `main`), backend VPS deployment pending, independent `H-1` holdout (`94` VMMU unopened), `VACL` offline (`3` C21 templates refreshed under `tests/fixtures/geometry/runs/hybrid-master-backend-replacement/` pending Owner decision), `TEXT_ONLY_LOCAL_MODEL1`, fail-closed NLU/metric boundaries (`FRESH_C172_05`, `C174_CONE_AXIAL`, `C174_OXYZ_LINE_PLANE`, `FRESH_C175_08..12`), `6` pre-existing sample history `404` console entries for newly registered users, and Windows ACL-locked legacy artifacts (`fixtures-hybrid-preview-v174` + `4` `.pyc` + `17` empty dirs archived to storage without `takeown`) — details in [`OPEN_ISSUES.md`](OPEN_ISSUES.md).

## 10. Research Boundaries & Git-Blob Fallback Classification
- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`94` sealed VMMU samples unopened); `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`).
- `ddf319c79` Git-blob fallback audit (`11` backend files): `1` `COMPATIBILITY_REQUIRED` (`scripts/reconcile_and_compare_construction_v2.py`), `4` `SAFE_GIT_FALLBACK`, `6` `HISTORICAL_EVIDENCE_FALLBACK`.

## 11. Release Status (Strict Separation)
- **Local Product Qualification:** Local Gates A–D passed on frozen Candidate `177` (`db8a9d873`, measured tree `f35e00d7`); Gate E (`Docker Linux 4c/4G`) blocked, Docker daemon not running (`OWNER_REVIEW_READY_QUALIFICATION_BLOCKED`).
- **Owner Acceptance:** Ready for Owner review on `WT-MAIN` (`main`, not pushed); local workspace runs at `http://localhost:3000`.
- **Software Release / Tagging:** Held pending Gate E & Owner acceptance (no `git push`, no `v1.0.0` version bump or release tag).
- **Production Deployment:** Frontend Vercel verified at `https://hoclieu.tech`; backend VPS & managed PG16 `PENDING`.
- **Scientific Validation (`H-1`):** `NOT_MEASURED`.

## 12. Canonical Links
- **Navigation Hub:** [`docs/README.md`](README.md) · **Changelog:** [`CHANGELOG.md`](../CHANGELOG.md)
- **Rules & Storage:** [`docs/RULES.md`](RULES.md) · [`development/testing.md`](development/testing.md) · [`development/storage.md`](development/storage.md)
- **Design & Evaluation:** [`frontend/design-system.md`](frontend/design-system.md) · [`evaluation/results.md`](evaluation/results.md) · [`evaluation/reproducibility.md`](evaluation/reproducibility.md) · [`OPEN_ISSUES.md`](OPEN_ISSUES.md)
