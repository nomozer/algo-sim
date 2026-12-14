# Changelog

Notable milestones of **AlgoSim** leading to live acceptance readiness and v1.0 release preparation. For current benchmark summaries and candidate verification procedures, see [`docs/evaluation/results.md`](docs/evaluation/results.md) and [`docs/evaluation/reproducibility.md`](docs/evaluation/reproducibility.md).

## Unreleased — `system-finalization` Continuation (`CACHE_VERSION = 169`)

- **Documentation Architecture & Lifecycle:** Consolidated functional living documentation under `docs/{architecture,development,reference,evaluation,frontend,deployment,decisions}/`, added root `CONTRIBUTING.md` and `CHANGELOG.md`, removed unreferenced empty stub directories, and enforced the 7-step Reuse-First / Living Documentation / No-Report-by-Default lifecycle in [`AGENTS.md`](AGENTS.md) and [`docs/RULES.md`](docs/RULES.md).
- **Test & Evaluation Reusability:** Promoted permanent non-dev pooled L4/negative audit (`backend/scripts/audit_pooled_nondev_l4_and_negatives.py`) and planner latency benchmark (`backend/scripts/benchmark_planner_latency.py`) scripts; fixed `Fresh64` unflagged negative classification (`CQ_53_NEG..CQ_58_NEG`).
- **CI Portability & Cross-OS UI Width:** Fixed Ubuntu Chromium toolbar pill width shift (`.tb-compact-status-slot` / `.tb-compact-3d-tag` `min-width: 32px` in `frontend/src/styles/global.css`) and provisioned Python `.venv` in `.github/workflows/ci.yml` for frontend dynamic Scene3D contract tests.
- **Live Acceptance & Reconciliation:** Completed end-to-end live Vietnamese UI verification, independent mathematical verification, runtime attribution, product workspace checks, and reconciled evaluation metrics in [`docs/evaluation/results.md`](docs/evaluation/results.md).

## Candidate `169` — System Finalization (`2026-12-13`, Freeze `47330ae9b`)

- **Construction Quality:** Resolved remaining `4/337` (`FIN_MIX_H3_00..03`) Scene3D L4 continuity ordering issues at source (`presentation_adapter.py`, `educational_presentation.py`) with `0` L4 continuity failures and `0` redundant math nodes across pooled evaluation.
- **Architecture & Portability:** Extracted stdlib-only `backend/app/runtime_paths.py` isolating `construction/` from `app.ai`, restored unified root `backend/conftest.py`, added frontend `build-provenance.json`, `vercel.json` `must-revalidate`, and `.github/workflows/ci.yml`.
- **Lossless Performance Optimization:** Optimized `metric.py`, `objects.py`, and `response_projection.py` (`equivalence_digest_match = true`, planner total latency `-31.76%`, Scene3D `-8.10%`).
- **Preservation & Release Gates:** Preserved Candidate `168` via annotated tag `research-candidate-168` (`0d1251598`); passed Full T3 (`16,775` pytest / `2,530` Vitest), L6 (`211/211`), PG16 (`22/22`), Chromium E2E, and Vercel frontend live verification at `https://hoclieu.tech`.

## Candidate `168` — Final Integration & Security Hardening (`2026-12-13`, Tag `research-candidate-168`)

- Integrated Product Security hardening (`feat/product-security-hardening`) and main landing/branding updates into `main` (`c091f20f6`).
- Completed sphere great-circle formation lifecycle, skew-line method naming alignment, renderer `.dot` boundary hardening, and sharing zero-leak allowlist across 22 curated samples.

## Candidate `167` — Release Gate Closure (`2026-12-09`)

- Completed isomorphic method deduplication, `LINES_NOT_SKEW` classification, `DCP` line-plane angle witness metadata, student zero-leak answer protection, and upgraded `SCENE3D_BRIDGE_VERSION` to `construction-scene3d-bridge/4`.

## Candidate `166` — Local-Native Cutover on `main` (`2026-12-02`)

- Integrated `HYBRID_ROUTE_MODE = "local-only-scoped"` (zero external cloud AI calls by default) with AxoV9 `Q4_K_M`, M0 symbolic planner, Model 2 `v5_shipped`, and offline security compliance (`57/57` publication gate).
