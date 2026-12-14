# CURRENT_STATE.md — AlgoSim Single Living Handoff Document

> `DOCUMENTATION_COMMIT_ROLE = SELF` — Single authoritative handoff state for developers, coding agents, and external review (updated in place after each completed task; never create `CURRENT_STATE_V2.md` or ad-hoc `REPORT.md` / `HANDOFF.md` summaries). Deep-dive evidence and numbers live in canonical owners linked below rather than duplicating them here.

---

## 1. Version & Identity
- **Product:** AlgoSim — Interactive 3D Spatial Geometry Simulation System (Vietnamese Grades 11–12).
- **Repository & Branch:** `WT-MAIN`, branch `main` (frontend `package.json`: `"0.1.0"`).
- **Product / Candidate / Freeze Commits:** Product `0e7aa5ce31bed922da863111c5cfbf3239277316`, Candidate `fef087cabb716572c2dfb080b04b870e9fc7c32a`, Candidate `172` Freeze `0146161916971395f4da4d39a453c5ef56c53fe6` (plus test/run asset restore `6720b49d3` / `e83bcf89d`; see [`evaluation/reproducibility.md`](evaluation/reproducibility.md) for full hashes and preserved `research-candidate-168`, `169`, `170`, `171` identities).

## 2. Active Evaluation Candidate & Cache Identity
- **Active Candidate:** `172` (`CACHE_VERSION = "172"`, `188` measured files, `tree_hash = f0adbffb40f4d58fbf0500f861d15aabbb5528fe6ec79e5a1a360ae79fbb56d2`; advancing from Candidate `171`, freeze `d3d0ed6d83473585ab0c5733d0921332aaea0b60`).
- **Cache Version:** `"172"` (`semantic_environment_hash = e95ade7dbc97d8739a6afc3f7386edb34fe4cd8d107f2b8e9de2e155802b11a3`, sync-locked across `backend/app/main.py`, `frontend/vite.config.ts`, `backend/scripts/lock_cache_identity.py`, and [`evaluation/reproducibility.md`](evaluation/reproducibility.md)).
- **Preserved References:** Tag `research-candidate-168` (`0d12515989a7863344449bf13f0c8af72acb1098`), Candidates `169` / `170` / `171`, and preview fixture bundles `fixtures-hybrid-preview-v168` / `v170` / `v171` remain untouched alongside `v172` (`41/41` verified).

## 3. Runtime & Model Configuration
- **Default Route (`HYBRID_ROUTE_MODE`):** `local-only-scoped` (`ALLOW_LIVE_AI = "0"`, zero external cloud AI calls by default).
- **Model 1:** `AxoV9 Q4_K_M` (`Qwen3-0.6B` local GGUF via `llama.cpp`, resolved via `backend/app/runtime_paths.py::resolve_local_slm_cache_dir()`).
- **Planner & Model 2:** Symbolic `M0` (`DEFAULT_SEARCH_ENGINE = "optimized"`, `max_plans = 3`) + `Model 2` (`DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, `Rel98` preserved, `AXO_VACL_MODE = "off"`).
- **Ingestion Scope (`TEXT_ONLY_LOCAL_MODEL1`):** Plain text, `.docx`, and text-layer `.pdf` supported locally; image OCR runs independently outside this scope (fails closed HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED`).

## 4. Architecture Overview (`Hybrid /4`)
`Vietnamese Problem -> Model 1 (TypedFactNext /2) -> Source Gate (registry.kiem_nguon) -> FactGraph & Goal-Directed Planner /26 (M0 + v5_shipped) -> Exact Kernel /24 (Fraction, Radical, Metric Gram) -> Adapter /4 & Continuity (presentation_adapter.py, educational_presentation.py, construction_continuity.py) -> Unified Scene3D + 2D Illustration`
- Legacy `LLM_ONLY`, `Adapter /3`, and `Compiler C` remain retired; `semantic_program/route.py::verify_and_compile` (`RequestContract`) stays internal (`COMPATIBILITY_REQUIRED`).
- Full diagram & dependency boundaries: [`architecture/overview.md`](architecture/overview.md).

## 5. Latest Changes (`final-quality-acceptance`, Candidate `172`)
- **Systemic Presentation & Provenance Fixes (`1A`–`1F`):**
  - `educational_presentation.py`: Exact-Kernel 2-tier shared-projection linear-angle witness selection (`detect_dihedral_linear_angle_witness`, eliminating synthetic `dih_tip_*`), exact base center `O` / triangle-center provenance (`append_missing_source_planes_and_collect_init_steps`), and curved-solid cap classification as `CONSTRUCT_BASE` rather than `CONSTRUCT_CUTTING_OBJECT`.
  - `graph.py` & `presentation_adapter.py`: Exact 4+-vertex polyhedron face labeling (`day_ABCD -> "(ABCD)"`), base-diagonal circumcenter phrasing on rectangular bases, reused-foot `op.project_point_to_plane` wording (`FIN_MIX_H3`), and step-gated dual `common_perpendicular` witnesses (`min_step >= 4`, supporting reused solid edges such as `seg_A_B`).
  - `integration.py`: Fixed `slm_res.reason_detail` attribute reference.
  - `scene3d-semantic-policy.ts` & `scene3d-view.tsx`: Preserved `AUXILIARY_PLANE` visibility over solid faces, gated given-edge perpendicular promotion on `min_step`, clamped derived carrier lines, and gated animated sphere sweeping to single-forward-step advances (`singleForwardPedStep`, settling direct final jumps cleanly).
- **Physical `docs/` Consolidation:** Folded superseded `docs/architecture/` contracts into [`architecture/overview.md`](architecture/overview.md), removed `2,555` unreferenced historical run files / superseded reports / `.pyc` artifacts (`342.3 MiB` freed) safely with `0` NTFS junctions while preserving all test-referenced helpers, `test_inv_18`, `fi13`, and `test_inv_20` integrity.

## 6. Actual Supported Capabilities
- Polyhedral geometry (tetrahedra, regular/right/oblique pyramids, prisms, cubes, cuboids), curved solids (cylinders, cones, spheres, inspheres/circumspheres, frustums/sections), `Oxyz` analytic frames, cross-sections, distances (point-plane, skew lines via `common_perpendicular`), signed/acute dihedrals, and multi-method construction switching (`max_plans = 3`, Student zero-leak Mode A + Teacher Step Editor).
- Authoritative capability module & consolidated overview: `backend/app/simulation/product_capability.py` · [`architecture/overview.md`](architecture/overview.md).

## 7. Current Qualification Gates Summary
- Formal Gate A (`full-gate.mjs`: `FULL_PRODUCT_GATE_PASS`, `16,790` backend pytest passed / `10` skipped / `35` deselected / `13` xfailed, `227` Vitest files / `2,537` tests passed, build `5.7 s`, demo `5/5 + 1/1`, crash `6/6`, total `2,937.3 s`), Gate B (`211/211` `L1=L4=L6`, `14/14` policy tests), Gate C (`22/22` PG16), Pooled Non-Dev Audit (`424` dedup: `370/370` solved, `0` L4 failures, `54/54` safe rejections, `4/4` `FIN_MIX_H3`), and Latency (`170/170` solved, `total_wall_ms = 6,386.2`) all passed on frozen Candidate `172`; Gate E (`Docker Linux 4c/4G`) remains `BLOCKED_DOCKER_DAEMON_STOPPED_REQUIRES_START` (`com.docker.service` stopped) — details in [`evaluation/results.md`](evaluation/results.md).

## 8. Live Verification & Browser Evidence Summary
- Live Playwright E2E acceptance (`20/20` solvable `LA_*` served + `LA_21` qualitative + `5/5` neg/OOS refused, `22/22` official samples `emptySub=0` `dihTips=0`), pre-registered `12`-case `FRESH_C172_*` suite (`6/10` positive served + `2/2` negative/OOS refused + `4` fail-closed parser/metric refusals with `0` wrong answers), RBAC/Teacher/Admin/Library/Share/Responsive (`390x844`, `768x1024`, `1440x900`), independent mathematical verification (`27/27` served scenes passed `verify_live_math_c172.py`), and direct PNG visual inspection are summarized in [`evaluation/results.md`](evaluation/results.md) (evidence stored under `<storage_root>/evidence/final-quality-acceptance-c172/`).

## 9. Open Issues & External Blockers
- External Docker Linux `4c/4G` Gate E (`com.docker.service` status), remote CI (unpushed `main`), backend VPS deployment pending, independent `H-1` holdout, `VACL` offline (`3` C21 templates in `refresh_c172/` pending Owner decision), `TEXT_ONLY_LOCAL_MODEL1`, `4` fail-closed `FRESH_C172_*` parser/metric boundaries, and `3` Windows ACL-locked empty directories (+ `3` ACL-locked historical `.pyc`) — details in [`OPEN_ISSUES.md`](OPEN_ISSUES.md).

## 10. Research Boundaries & Git-Blob Fallback Classification
- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`94` sealed VMMU samples unopened); `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`).
- `ddf319c79` Git-blob fallback audit (`11` backend files): `1` `COMPATIBILITY_REQUIRED` (`scripts/reconcile_and_compare_construction_v2.py`), `4` `SAFE_GIT_FALLBACK`, `6` `HISTORICAL_EVIDENCE_FALLBACK`.

## 11. Release Status (Strict Separation)
- **Local Product Qualification:** Local Gate A/B/C/D passed on Candidate `172` (`014616191`); Gate E (`Docker Linux 4c/4G`) blocked on stopped local `com.docker.service`.
- **Owner Acceptance:** Ready for live local inspection on `http://localhost:3000` (with Docker Gate E pending `com.docker.service` start).
- **Software Release / Tagging:** Held pending Owner acceptance (no `git push`, no `v1.0.0` version bump or release tag).
- **Production Deployment:** Frontend Vercel verified at `https://hoclieu.tech`; backend VPS & managed PG16 `PENDING`.
- **Scientific Validation (`H-1`):** `NOT_MEASURED`.

## 12. Canonical Links
- **Navigation Hub:** [`docs/README.md`](README.md) · **Changelog:** [`CHANGELOG.md`](../CHANGELOG.md)
- **Rules & Storage:** [`docs/RULES.md`](RULES.md) · [`development/testing.md`](development/testing.md) · [`development/storage.md`](development/storage.md)
- **Design & Evaluation:** [`frontend/design-system.md`](frontend/design-system.md) · [`evaluation/results.md`](evaluation/results.md) · [`evaluation/reproducibility.md`](evaluation/reproducibility.md) · [`OPEN_ISSUES.md`](OPEN_ISSUES.md)
