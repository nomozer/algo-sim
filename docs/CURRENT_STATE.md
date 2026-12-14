# CURRENT_STATE.md — AlgoSim Single Living Handoff Document

> `DOCUMENTATION_COMMIT_ROLE = SELF` — Single authoritative handoff state for developers, coding agents, and external review (updated in place after each completed task; never create `CURRENT_STATE_V2.md` or ad-hoc `REPORT.md` / `HANDOFF.md` summaries). Deep-dive evidence and numbers live in canonical owners linked below rather than duplicating them here.

---

## 1. Version & Identity
- **Product:** AlgoSim — Interactive 3D Spatial Geometry Simulation System (Vietnamese Grades 11–12).
- **Repository & Branch:** `WT-MAIN`, branch `main` (frontend `package.json`: `"0.1.0"`).
- **Product / Freeze Commits:** Product `26d3850ed1542c371dbf0eae00daaa701fdfecaf`, Candidate `171` Freeze `d3d0ed6d83473585ab0c5733d0921332aaea0b60` (see [`evaluation/reproducibility.md`](evaluation/reproducibility.md) for full hashes and preserved `research-candidate-168`, `169`, `170` identities).

## 2. Active Evaluation Candidate & Cache Identity
- **Active Candidate:** `171` (`CACHE_VERSION = "171"`, `188` measured files, `tree_hash = de166cea7c5ea70b6dcf172bbd51a6c9faea4d4a64a72a4633814d1249261da7`; advancing from Candidate `170`, freeze `172a35e8a905d7a34a46a24585cc3c90c96e0459`).
- **Cache Version:** `"171"` (sync-locked across `backend/app/main.py`, `frontend/vite.config.ts`, `backend/scripts/lock_cache_identity.py`, and [`evaluation/reproducibility.md`](evaluation/reproducibility.md)).
- **Preserved References:** Tag `research-candidate-168` (`0d12515989a7863344449bf13f0c8af72acb1098`), Candidate `169`, Candidate `170`, and preview fixture bundles `fixtures-hybrid-preview-v168` / `v170` remain untouched alongside `v171`.

## 3. Runtime & Model Configuration
- **Default Route (`HYBRID_ROUTE_MODE`):** `local-only-scoped` (`ALLOW_LIVE_AI = "0"`, zero external cloud AI calls by default).
- **Model 1:** `AxoV9 Q4_K_M` (`Qwen3-0.6B` local GGUF via `llama.cpp`, resolved via `backend/app/runtime_paths.py::resolve_local_slm_cache_dir()`).
- **Planner & Model 2:** Symbolic `M0` (`DEFAULT_SEARCH_ENGINE = "optimized"`, `max_plans = 3`) + `Model 2` (`DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, `Rel98` preserved, `AXO_VACL_MODE = "off"`).
- **Ingestion Scope (`TEXT_ONLY_LOCAL_MODEL1`):** Plain text, `.docx`, and text-layer `.pdf` supported locally; image OCR runs independently outside this scope (fails closed HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED`).

## 4. Architecture Overview (`Hybrid /4`)
`Vietnamese Problem -> Model 1 (TypedFactNext /2) -> Source Gate (registry.kiem_nguon) -> FactGraph & Goal-Directed Planner /26 (M0 + v5_shipped) -> Exact Kernel /24 (Fraction, Radical, Metric Gram) -> Adapter /4 & Continuity (presentation_adapter.py, educational_presentation.py, construction_continuity.py) -> Unified Scene3D + 2D Illustration`
- Legacy `LLM_ONLY`, `Adapter /3`, and `Compiler C` remain retired; `semantic_program/route.py::verify_and_compile` (`RequestContract`) stays internal (`COMPATIBILITY_REQUIRED`).
- Full diagram & dependency boundaries: [`architecture/overview.md`](architecture/overview.md).

## 5. Latest Changes (`system-quality-closure`, Candidate `171`)
- **Backend Root Causes:** Enabled exact rational Gram insphere solving for non-orthogonal regular bases (e.g., regular tetrahedron); preserved `AUXILIARY_PLANE` and `edge_line_ref` step-visibility lifecycles without background face overwrites; extended deterministic parser + `v4` normalizer + closed Source Gate (`căn` units, compound host strip, explicit apex-distance sections, parenthesized polygons, in-order right-triangle legs).
- **Frontend Visual Grammar (`3D` + `2D Illustration` Parity):** Restrained sphere reference equators, visible `AUXILIARY_PLANE` objects, neutral multi-lateral prism/cuboid edges, clamped `edge_line_ref`/`given` segments, compact solid-face plane bounds, `90°` angle-arc suppression + right-angle squares, co-foot right-angle dedup, and surgical `surface_role` cleanup across the `22` official samples.
- **Docs & Governance Consolidation:** Cleaned zero-consumer run directories, audited all `11` `ddf319c79` Git-blob fallback consumers, established `docs/CURRENT_STATE.md`, aligned `AGENTS.md` / [`RULES.md`](RULES.md) / [`CONTRIBUTING.md`](../CONTRIBUTING.md), and refreshed local `graphify-out/` (`gitignored`).

## 6. Actual Supported Capabilities
- Polyhedral geometry (tetrahedra, regular/right/oblique pyramids, prisms, cubes, cuboids), curved solids (cylinders, cones, spheres, inspheres/circumspheres, frustums/sections), `Oxyz` analytic frames, cross-sections, distances (point-plane, skew lines via `common_perpendicular`), signed/acute dihedrals, and multi-method construction switching (`max_plans = 3`, Student zero-leak Mode A + Teacher Step Editor).
- Authoritative capability module & consolidated overview: `backend/app/simulation/product_capability.py` · [`architecture/overview.md`](architecture/overview.md).

## 7. Current Qualification Gates Summary
- Formal Gate A (`full-gate.mjs`: `FULL_PRODUCT_GATE_PASS`, `16,789` backend pytest passed, `227` Vitest files / `2,537` tests passed, build `PASS`, demo `5/5 + 1/1`, crash `6/6`), Gate B (`211/211` `L1=L4=L6`, `14` policy tests), Gate C (`22/22` PG16), Pooled Non-Dev Audit (`370/370` solved, `0` L4 failures, `54/54` safe rejections), and Latency (`170/170` solved, identical equivalence digest) all passed on frozen Candidate `171`; Gate E (`Docker Linux 4c/4G`) remains `BLOCKED_DOCKER_DAEMON_STOPPED_REQUIRES_START` (`com.docker.service` stopped) — details in [`evaluation/results.md`](evaluation/results.md).

## 8. Live Verification & Browser Evidence Summary
- Live Playwright E2E acceptance (`20/20` solvable `LA_*` served including `4/4` `FIN_MIX_H3`, `LA_21` qualitative zero-leak, `5/5` neg/OOS refused, `22/22` official samples, `7/7` solvable unseen + `1/1` contradictory unseen refused), RBAC/Teacher/Admin/Library/Share/Responsive (`390x844`, `768x1024`, `1440x900`), independent mathematical verification (`28/28` served live scenes passed `verify_live_math_c171.py`), and direct BEFORE/AFTER PNG visual inspection are summarized in [`evaluation/results.md`](evaluation/results.md) (evidence stored under `<storage_root>/evidence/system-quality-closure-c171/`).

## 9. Open Issues & External Blockers
- External Docker Linux `4c/4G` Gate E (`com.docker.service` status), remote CI (unpushed `main`), backend VPS deployment pending, independent `H-1` holdout, `VACL` offline (`3` C21 templates pending Owner decision), `TEXT_ONLY_LOCAL_MODEL1`, and `3` Windows ACL-locked empty directories — details in [`OPEN_ISSUES.md`](OPEN_ISSUES.md).

## 10. Research Boundaries & Git-Blob Fallback Classification
- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`94` sealed VMMU samples unopened); `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`).
- `ddf319c79` Git-blob fallback audit (`11` backend files): `1` `COMPATIBILITY_REQUIRED` (`scripts/reconcile_and_compare_construction_v2.py`), `4` `SAFE_GIT_FALLBACK` (gated tests unpacking immutable baseline blobs when present), `6` `HISTORICAL_EVIDENCE_FALLBACK` (invariant/baseline integrity checks).

## 11. Release Status (Strict Separation)
- **Local Product Qualification:** Local Gate A/B/C/D passed on Candidate `171` (`d3d0ed6d8`); Gate E (`Docker Linux 4c/4G`) blocked on stopped local `com.docker.service`.
- **Owner Acceptance:** Ready for local inspection on `http://localhost:3000` (with Docker Gate E pending `com.docker.service` start).
- **Software Release / Tagging:** Held pending Owner acceptance (no `git push`, no `v1.0.0` version bump or release tag).
- **Production Deployment:** Frontend Vercel verified at `https://hoclieu.tech`; backend VPS & managed PG16 `PENDING`.
- **Scientific Validation (`H-1`):** `NOT_MEASURED`.

## 12. Canonical Links
- **Navigation Hub:** [`docs/README.md`](README.md) · **Changelog:** [`CHANGELOG.md`](../CHANGELOG.md)
- **Rules & Storage:** [`docs/RULES.md`](RULES.md) · [`development/testing.md`](development/testing.md) · [`development/storage.md`](development/storage.md)
- **Design & Evaluation:** [`frontend/design-system.md`](frontend/design-system.md) · [`evaluation/results.md`](evaluation/results.md) · [`evaluation/reproducibility.md`](evaluation/reproducibility.md) · [`OPEN_ISSUES.md`](OPEN_ISSUES.md)
