# CURRENT_STATE.md — AlgoSim Single Living Handoff Document

> `DOCUMENTATION_COMMIT_ROLE = SELF` — Single authoritative handoff state for developers, coding agents, and external review (updated in place after each completed task; never create `CURRENT_STATE_V2.md` or ad-hoc `REPORT.md` / `HANDOFF.md` summaries). Deep-dive evidence and numbers live in canonical owners linked below rather than duplicating them here.

---

## 1. Version & Identity
- **Candidate 174 under qualification.** The source and cache lock use `174`. Candidate `173` remains the last completed product qualification baseline. See [evaluation results](evaluation/results.md) for the current Candidate 174 checks and [open issues](OPEN_ISSUES.md) for remaining release blockers.
- **Product:** AlgoSim — Interactive 3D Spatial Geometry Simulation System (Vietnamese Grades 11–12).
- **Repository & Branch:** `WT-MAIN`, branch `main` (frontend `package.json`: `"0.1.0"`).
- **Product / Candidate / Freeze Commits:** Product `660bd94582628c5d5538009df2664caa397c0ebe` (building on `95656fa4d7798530236204a3561a46919aa2f1b0`), Candidate / `v173` Fixtures `617fd251282070d36b07fab331018fd248577c28`, Candidate `173` Freeze `4418a28d057c5007160eb214f40c860efc33ea58` (see [`evaluation/reproducibility.md`](evaluation/reproducibility.md) for full hashes and preserved `research-candidate-168`, `169`, `170`, `171`, `172` identities).

## 2. Active Evaluation Candidate & Cache Identity
- **Last qualified evaluation baseline:** `173` (`188` measured files, `tree_hash = 62f92cace494b8b055c9dda3add72098c78c93279d8eee3fd4b4cdf6797cdfcd`).
- **Working cache version:** `"174"` (`semantic_environment_hash = 4aa78172a272ebd7f1a276df821d81eccb8b62b64bfa2fddb913242f98438dff`). [`reproducibility.md`](evaluation/reproducibility.md) records the verification commands and historical identities.
- **Preserved References:** Tag `research-candidate-168` (`0d12515989a7863344449bf13f0c8af72acb1098`), Candidates `169` / `170` / `171` / `172`, and preview fixture bundles `fixtures-hybrid-preview-v168` / `v170` / `v171` / `v172` remain untouched alongside `v173` (`41/41` verified).

## 3. Runtime & Model Configuration
- **Default Route (`HYBRID_ROUTE_MODE`):** `local-only-scoped` (`ALLOW_LIVE_AI = "0"`, zero external cloud AI calls by default).
- **Model 1:** `AxoV9 Q4_K_M` (`Qwen3-0.6B` local GGUF via `llama.cpp`, resolved via `backend/app/runtime_paths.py::resolve_local_slm_cache_dir()`).
- **Planner & Model 2:** Symbolic `M0` (`DEFAULT_SEARCH_ENGINE = "optimized"`, `max_plans = 3`) + `Model 2` (`DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, `Rel98` preserved, `AXO_VACL_MODE = "off"`).
- **Ingestion Scope (`TEXT_ONLY_LOCAL_MODEL1`):** Plain text, `.docx`, and text-layer `.pdf` supported locally; image OCR runs independently outside this scope (fails closed HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED`).

## 4. Architecture Overview (`Hybrid /4`)
`Vietnamese Problem -> Model 1 (TypedFactNext /2) -> Source Gate (registry.kiem_nguon) -> FactGraph & Goal-Directed Planner /26 (M0 + v5_shipped) -> Exact Kernel /24 (Fraction, Radical, Metric Gram) -> Adapter /4 & Continuity (presentation_adapter.py, educational_presentation.py, construction_continuity.py) -> Unified Scene3D + 2D Illustration`
- Legacy `LLM_ONLY`, `Adapter /3`, and `Compiler C` remain retired; `semantic_program/route.py::verify_and_compile` (`RequestContract`) stays internal (`COMPATIBILITY_REQUIRED`).
- Full diagram & dependency boundaries: [`architecture/overview.md`](architecture/overview.md).

## 5. Latest Changes (`construction-presentation-consolidation`, Candidate `173`)
- **Systemic Presentation & Lifecycle Consolidation:**
  - `presentation_adapter.py`: Opposing ±u dihedral hinge markers (`_build_dihedral_ray_perp_cert`, `_is_interior_hinge_foot`), given-only `curved_solid` boundary plane key filtering (`po.origin == "GIVEN_OBJECT"`) so derived sub-solids never stamp cutting planes as solid faces, passive scalar goal retention excluding goals that construct derived `point3` projections, and rectangular/regular prism/pyramid base-radius witness refinements.
  - `educational_presentation.py`: Derived sub-solid exclusion in `collect_solid_boundary_plane_keys` and `csolid_val`, given prerequisite dependency ordering (`prereq_given_deps`) before height/altitude creation, interior center / Case B lateral-face narration fidelity, and `semantic_presentation` lifecycle hardening.
  - `response_projection.py` & frontend (`scene3d-model.ts`, `scene3d-view.tsx`, `scene3d-semantic-policy.ts`, `scene3d-auxiliary.ts`): Student projection parity preserving `visibility_lifecycle`, cutting-plane vs section lifecycle alignment (`phase-b-views.test.tsx`), and unified `Scene3D` ↔ `2D Illustration` authority.
- **Governance Hooks & Physical `docs/` Cleanup:** Updated `.claude/hooks/` guards (`bash-source-write-guard.mjs`, `code-index-guard.mjs`) and removed `2,760` redundant historical files under `docs/` safely with `0` NTFS junctions while preserving all test-referenced fixtures, `research-candidate-168`, `test_inv_18`, `fi13`, and `test_inv_20` integrity.

## 6. Actual Supported Capabilities
- Polyhedral geometry (tetrahedra, regular/right/oblique pyramids, prisms, cubes, cuboids), curved solids (cylinders, cones, spheres, inspheres/circumspheres, frustums/sections), `Oxyz` analytic frames, cross-sections, distances (point-plane, skew lines via `common_perpendicular`), signed/acute dihedrals, and multi-method construction switching (`max_plans = 3`, Student zero-leak Mode A + Teacher Step Editor).
- Authoritative capability module & consolidated overview: `backend/app/simulation/product_capability.py` · [`architecture/overview.md`](architecture/overview.md).

## 7. Current Qualification Gates Summary
- Formal Gate A (`full-gate.mjs`: `FULL_PRODUCT_GATE_PASS`, `16,769` backend pytest passed / `10` skipped / `35` deselected / `13` xfailed, `227` Vitest files / `2,538` tests passed, build `5.8 s`, demo `5/5 + 1/1`, crash `6/6`, total `3,142.3 s`), Gate B (`211/211` `L1=L4=L6`, `14/14` policy tests), Gate C (`22/22` PG16), Pooled Non-Dev Audit (`424` dedup: `370/370` solved, `0` L4 failures, `54/54` safe rejections, `4/4` `FIN_MIX_H3`), and Latency (`170/170` solved, `total_wall_ms = 6,263.61`) all passed on frozen Candidate `173`; Gate E (`Docker Linux 4c/4G`) remains `BLOCKED_DOCKER_DAEMON_STOPPED_REQUIRES_START` (`com.docker.service` stopped) — details in [`evaluation/results.md`](evaluation/results.md).

## 8. Live Verification & Browser Evidence Summary
- Live Playwright E2E acceptance (`20/20` solvable `LA_*` served + `LA_21` qualitative + `5/5` neg/OOS rejected, `22/22` official samples `emptySub=0` `dihTips=0`), pre-registered `12`-case `FRESH_C172_*` (`6/10` pos + `2/2` neg/OOS + `4` fail-closed) & `14`-case `FRESH_C173_*` (`7/12` pos served + `5` fail-closed SLM/parser refusals + `2/2` neg/OOS safely refused, `0` HTTP 500), RBAC/Teacher/Admin/Library/Share/Responsive (`390x844`, `768x1024`, `1440x900`), independent mathematical verification (`34/34` served scenes passed `verify_live_math_c173.py`), and direct BEFORE/AFTER PNG inspection are summarized in [`evaluation/results.md`](evaluation/results.md) (evidence stored under `<storage_root>/evidence/construction-presentation-consolidation-c173/`).

## 9. Open Issues & External Blockers
- External Docker Linux `4c/4G` Gate E (`com.docker.service` status), remote CI (unpushed `main`), backend VPS deployment pending, independent `H-1` holdout, `VACL` offline (`3` C21 templates refreshed under `<storage_root>/evidence/construction-presentation-consolidation-c173/pending_template_refresh_r2/` pending Owner decision), `TEXT_ONLY_LOCAL_MODEL1`, fail-closed `FRESH_C172_*` / `FRESH_C173_*` SLM/parser/metric boundaries, and `3` Windows ACL-locked empty directories (+ `3` ACL-locked historical `.pyc`) — details in [`OPEN_ISSUES.md`](OPEN_ISSUES.md).

## 10. Research Boundaries & Git-Blob Fallback Classification
- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`94` sealed VMMU samples unopened); `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`).
- `ddf319c79` Git-blob fallback audit (`11` backend files): `1` `COMPATIBILITY_REQUIRED` (`scripts/reconcile_and_compare_construction_v2.py`), `4` `SAFE_GIT_FALLBACK`, `6` `HISTORICAL_EVIDENCE_FALLBACK`.

## 11. Release Status (Strict Separation)
- **Local Product Qualification:** Local Gate A/B/C/D passed on Candidate `173` (`4418a28d0`); Gate E (`Docker Linux 4c/4G`) blocked on stopped local `com.docker.service`.
- **Owner Acceptance:** Candidate `174` remains under evaluation. The local workspace is `http://localhost:3000` when the development runtime is running.
- **Software Release / Tagging:** Held pending Owner acceptance (no `git push`, no `v1.0.0` version bump or release tag).
- **Production Deployment:** Frontend Vercel verified at `https://hoclieu.tech`; backend VPS & managed PG16 `PENDING`.
- **Scientific Validation (`H-1`):** `NOT_MEASURED`.

## 12. Canonical Links
- **Navigation Hub:** [`docs/README.md`](README.md) · **Changelog:** [`CHANGELOG.md`](../CHANGELOG.md)
- **Rules & Storage:** [`docs/RULES.md`](RULES.md) · [`development/testing.md`](development/testing.md) · [`development/storage.md`](development/storage.md)
- **Design & Evaluation:** [`frontend/design-system.md`](frontend/design-system.md) · [`evaluation/results.md`](evaluation/results.md) · [`evaluation/reproducibility.md`](evaluation/reproducibility.md) · [`OPEN_ISSUES.md`](OPEN_ISSUES.md)
