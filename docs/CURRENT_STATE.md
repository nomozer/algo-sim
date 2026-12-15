# CURRENT_STATE.md — AlgoSim Single Living Handoff Document

> `DOCUMENTATION_COMMIT_ROLE = SELF` — Single authoritative handoff state for developers, coding agents, and external review (updated in place after each completed task; never create `CURRENT_STATE_V2.md` or ad-hoc `REPORT.md` / `HANDOFF.md` summaries). Deep-dive evidence and numbers live in canonical owners linked below rather than duplicating them here.

---

## 1. Version & Identity
- **Candidate `174` frozen & locally qualified (Gates A–D PASS; Gate E Docker blocked).** Status: **`OWNER_REVIEW_READY_QUALIFICATION_BLOCKED`** (Docker Desktop Linux engine pipe unavailable on host; pending Owner review before any `git push`, `v1.0.0` tag, or production backend cutover). See [evaluation results](evaluation/results.md) and [open issues](OPEN_ISSUES.md).
- **Product:** AlgoSim — Interactive 3D Spatial Geometry Simulation System (Vietnamese Grades 11–12).
- **Repository & Branch:** `WT-MAIN`, branch `main` (frontend `package.json`: `"0.1.0"`).
- **Product / Freeze Commits:** Product `d3a067465e5d68f6b462c29dc15cd0b6c417f58d`, Candidate `174` Freeze `8922d89a1760362813620fa3a73efe73adae5119` (prior Candidate `173` Product `660bd94582628c5d5538009df2664caa397c0ebe` / Freeze `4418a28d057c5007160eb214f40c860efc33ea58`; see [`evaluation/reproducibility.md`](evaluation/reproducibility.md) for preserved `research-candidate-168` and Candidates `169`–`174` hashes).

## 2. Active Evaluation Candidate & Cache Identity
- **Frozen active candidate (`EVALUATION_CANDIDATE.json`):** **`174`** (`188` measured files, `tree_hash = 1cee5669728dbdec5517ac5e850ee3d024fd6751d66fd098e15218261c5df714`, `SEALED = DA_NIEM_PHONG`).
- **Locked cache version:** `"174"` (`semantic_environment_hash = 587680d17ea9827f4189d8a556a250df5e43c92488e242126500001e3375a2aa`). [`reproducibility.md`](evaluation/reproducibility.md) records the verification commands and historical identities.
- **Preserved References:** Tag `research-candidate-168` (`0d12515989a7863344449bf13f0c8af72acb1098`), Candidates `169`–`173`, and preview fixture bundles `fixtures-hybrid-preview-v168` (`v168`) remain untouched; `v170`–`v173` zero-caller duplicates were pruned from `docs/` under link-safe verification.

## 3. Runtime & Model Configuration
- **Default Route (`HYBRID_ROUTE_MODE`):** `local-only-scoped` (`ALLOW_LIVE_AI = "0"`, zero external cloud AI calls by default).
- **Model 1:** `AxoV9 Q4_K_M` (`Qwen3-0.6B` local GGUF via `llama.cpp`, resolved via `backend/app/runtime_paths.py::resolve_local_slm_cache_dir()`).
- **Planner & Model 2:** Symbolic `M0` (`DEFAULT_SEARCH_ENGINE = "optimized"`, `max_plans = 3`) + `Model 2` (`DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, `Rel98` preserved, `AXO_VACL_MODE = "off"`).
- **Ingestion Scope (`TEXT_ONLY_LOCAL_MODEL1`):** Plain text, `.docx`, and text-layer `.pdf` supported locally; image OCR runs independently outside this scope (fails closed HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED`).

## 4. Architecture Overview (`Hybrid /4`)
`Vietnamese Problem -> Model 1 (TypedFactNext /2) -> Source Gate (registry.kiem_nguon) -> FactGraph & Goal-Directed Planner /26 (M0 + v5_shipped) -> Exact Kernel /24 (Fraction, Radical, Metric Gram) -> Adapter /4 & Continuity (presentation_adapter.py, educational_presentation.py, construction_continuity.py) -> Unified Scene3D + 2D Illustration`
- Legacy `LLM_ONLY`, `Adapter /3`, and `Compiler C` remain retired; `semantic_program/route.py::verify_and_compile` (`RequestContract`) stays internal (`COMPATIBILITY_REQUIRED`).
- Full diagram & dependency boundaries: [`architecture/overview.md`](architecture/overview.md).

## 5. Latest Changes (`construction-quality-closure-c174`, Candidate `174`)
- **2D/3D Presentation Parity, Catalog Sync & Student Projection:**
  - `SimulationWorkspace.tsx`: Restored `geo3d-recovery-center-wrap` recovery fallback styling; `scene3d-semantic-policy.ts`: preserved face traces across closed section narration (`certifiedTraces`) and fixed `MIDPOINT_HOST_REFERENCE` union typing; `illustration-renderer.ts`: rescued active `CUTTING_PLANE` / `CONSTRUCT_CUTTING_OBJECT` polygons before retirement.
  - `response_projection.py` & `construction_continuity.py`: Scrubbed stripped measurement IDs from student `focus_ids` (substituting visible target geometry visuals) and recognized schema-valid redacted student measurements (`_is_student_redacted_measurement`) without weakening explicit-`None` tampering detection.
  - `backend/app/library/catalog.py`: Synced all `11` public `history_id` entries (`goc-nhi-dien-hai-mat-phang` `step_count=8`) 1:1 with `frontend/src/data/sample-catalog-meta.ts`.
- **NLU Phrasing Closure & Exact-Kernel Dihedral Fail-Closed Guard:**
  - `registry.py` & `local_geometry_parser.py`: Generalized equal-edge tetrahedron wording (`mọi cạnh đều bằng` / `tất cả các cạnh [đều] bằng`), optional `của` on circumsphere/insphere phrases (`ngoại tiếp của` / `nội tiếp của`), and standalone/compound `Xác định tâm <P> của đáy <BASE>` center declarations (`FRESH_C173_12` & `C174_PYRAMID_CENTER_HEIGHT` now `SERVED`).
  - `engine.py`: Added Exact-Kernel Gram determinant check `_kiem_nhi_dien_khong_tu` failing closed (`UNSUPPORTED_CAPABILITY`) on obtuse `(90°, 180°]` bracketed dihedrals (`[B, SC, D]`) instead of aliasing acute plane angles.
- **Link-Safe `docs/` Cleanup, Permanent Hygiene Guard & Graphify:** Pruned `264` zero-caller files (`144.27 MiB` freed) and `65` empty dirs in `docs/` (`16,833 -> 16,833` collected tests, `0` lost test IDs), added `audit_docs_hygiene` + fault-injection tests, refreshed `C21` pending templates outside Git (`template-refresh-c174-v2`), and ran `graphify update .` (`33,004` nodes / `104,568` edges / `623` communities in gitignored `graphify-out/`).

## 6. Actual Supported Capabilities
- Polyhedral geometry (tetrahedra, regular/right/oblique pyramids, prisms, cubes, cuboids), curved solids (cylinders, cones, spheres, inspheres/circumspheres, frustums/sections), `Oxyz` analytic frames, cross-sections, distances (point-plane, skew lines via `common_perpendicular`), signed/acute dihedrals, and multi-method construction switching (`max_plans = 3`, Student zero-leak Mode A + Teacher Step Editor).
- Authoritative capability module & consolidated overview: `backend/app/simulation/product_capability.py` · [`architecture/overview.md`](architecture/overview.md).

## 7. Current Qualification Gates Summary
- Formal Gate A (`full-gate.mjs`: `FULL_PRODUCT_GATE_PASS`, `16,811` backend pytest passed / `10` skipped / `35` deselected / `13` xfailed, `227` Vitest files / `2,545` tests passed, `vite build` `4.85 s` / `5.8 s` wrapper, demo `5/5 + 1/1`, crash `6/6`, total `3,401.6 s`), Gate B (`211/211` `L1=L2=L4=L6`, `unused_aux=0`, `29/29` policy tests), Gate C (`22/22` PG16 via local `.superpowers/pgsql16/pgsql/bin`), Pooled Non-Dev Audit (`424` dedup: `370/370` solved, `0` L4 failures, `54/54` safe rejections, `4/4` `FIN_MIX_H3`), and Latency (`170/170` solved, `total_wall_ms = 6,218.68`) all passed on frozen Candidate `174` (`8922d89a1`). Gate E (`Docker Linux 4c/4G`) remains blocked (`npipe:////./pipe/dockerDesktopLinuxEngine` inaccessible) — details in [`evaluation/results.md`](evaluation/results.md).

## 8. Live Verification & Browser Evidence Summary
- Live Playwright E2E acceptance (`127.0.0.1:8000` + `127.0.0.1:3000`, `local-only-scoped`, `0` external requests, `0` leaked answers): `22/22` official samples 3D+2D rendered (`9` legacy `internal_fixture` logged optional resource `404` on client metadata fetch, `0` `pageerror`s), `26 LA_*` (`21` SERVED / `4` REFUSED / `1` `LA_23` domain `unsupported`, `0` errors), `12 FRESH_C172_*` (`6` SERVED / `6` fail-closed `REFUSED`), `14 FRESH_C173_*` (`10` SERVED incl. `FRESH_C173_12_REG_TETRA_CIRCUM_SLM` / `4` `REFUSED`), `9 FRESH_C174_*` (`4` SERVED incl. `C174_PYRAMID_CENTER_HEIGHT` / `3` `REFUSED` / `2` domain `unsupported`), `2/2` unseen paraphrases (`G.HIJ`, `E.FGHK`) SERVED 3D+2D, live Step Editor RBAC (`student 403` / `teacher 200 v1` / invalid edit `422 STEP_TYPE_MISMATCH` keeping `v1`), and direct `read_file` visual inspection of 3D+2D PNGs — evidence under `<storage_root>/evidence/construction-quality-closure-c174/final-visual-qa/`.

## 9. Open Issues & External Blockers
- External Docker Linux `4c/4G` Gate E (`dockerDesktopLinuxEngine` pipe unavailable), remote CI (unpushed `main`), backend VPS deployment pending, independent `H-1` holdout (`94` VMMU unopened), `VACL` offline (`3` C21 templates refreshed under `<storage_root>/evidence/construction-quality-closure-c174/template-refresh-c174-v2/` pending Owner decision), `TEXT_ONLY_LOCAL_MODEL1`, fail-closed NLU/metric boundaries (`FRESH_C172_05`, `C174_CONE_AXIAL`, `C174_SPHERE_SECANT`, `C174_OXYZ_LINE_PLANE`), and `4` Windows ACL-locked historical `.pyc` + `14` ACL-locked empty dirs — details in [`OPEN_ISSUES.md`](OPEN_ISSUES.md).

## 10. Research Boundaries & Git-Blob Fallback Classification
- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`94` sealed VMMU samples unopened); `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`).
- `ddf319c79` Git-blob fallback audit (`11` backend files): `1` `COMPATIBILITY_REQUIRED` (`scripts/reconcile_and_compare_construction_v2.py`), `4` `SAFE_GIT_FALLBACK`, `6` `HISTORICAL_EVIDENCE_FALLBACK`.

## 11. Release Status (Strict Separation)
- **Local Product Qualification:** Local Gates A–D passed on frozen Candidate `174` (`8922d89a1`); Gate E (`Docker Linux 4c/4G`) blocked on host Docker pipe unavailability (`OWNER_REVIEW_READY_QUALIFICATION_BLOCKED`).
- **Owner Acceptance:** Ready for Owner review on `WT-MAIN` (`main`); local workspace runs at `http://localhost:3000`.
- **Software Release / Tagging:** Held pending Gate E & Owner acceptance (no `git push`, no `v1.0.0` version bump or release tag).
- **Production Deployment:** Frontend Vercel verified at `https://hoclieu.tech`; backend VPS & managed PG16 `PENDING`.
- **Scientific Validation (`H-1`):** `NOT_MEASURED`.

## 12. Canonical Links
- **Navigation Hub:** [`docs/README.md`](README.md) · **Changelog:** [`CHANGELOG.md`](../CHANGELOG.md)
- **Rules & Storage:** [`docs/RULES.md`](RULES.md) · [`development/testing.md`](development/testing.md) · [`development/storage.md`](development/storage.md)
- **Design & Evaluation:** [`frontend/design-system.md`](frontend/design-system.md) · [`evaluation/results.md`](evaluation/results.md) · [`evaluation/reproducibility.md`](evaluation/reproducibility.md) · [`OPEN_ISSUES.md`](OPEN_ISSUES.md)
