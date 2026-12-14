# Changelog

Notable milestones of **AlgoSim** leading to live acceptance readiness and v1.0 release preparation. For current benchmark summaries and candidate verification procedures, see [`docs/evaluation/results.md`](docs/evaluation/results.md) and [`docs/evaluation/reproducibility.md`](docs/evaluation/reproducibility.md).

## Candidate `172` — Final Quality & Documentation Acceptance (`2026-12-14`, `CACHE_VERSION = 172`, Freeze `014616191`)

- **Root-Cause Presentation & Provenance Closure (`1A`–`1F`):** Upgraded `detect_dihedral_linear_angle_witness` to Exact-Kernel 2-tier shared-projection pairing (eliminating `dih_tip_*`), added `4+`-vertex polyhedron face labeling `(ABCD)` and rectangular base-diagonal circumcenters (`graph.py`, `presentation_adapter.py`), added base center `O` provenance & reused-foot `op.project_point_to_plane` subtitles (`educational_presentation.py`, `graph.py`), classified curved-solid cap planes as `CONSTRUCT_BASE`, fixed `slm_res.reason_detail`, preserved `AUXILIARY_PLANE` visibility over solid faces, added step-gated dual `common_perpendicular` witnesses & clamped carrier lines, and gated sphere sweeps to single-forward-step advances (`scene3d-semantic-policy.ts`, `scene3d-view.tsx`).
- **Physical `docs/` Consolidation & Cleanup:** Consolidated superseded `docs/architecture/` specifications into [`docs/architecture/overview.md`](docs/architecture/overview.md), removed `2,555` unreferenced historical run files / superseded reports / `.pyc` artifacts (`342.3 MiB` reclaimed) under NTFS-junction-safe verification, exported `41` `fixtures-hybrid-preview-v172` envelopes (`v168`/`v170`/`v171` preserved), and rebuilt local `graphify-out/` (`gitignored`).
- **Qualification & Live Acceptance:** Passed Gate A (`FULL_PRODUCT_GATE_PASS`: `16,790` backend pytest, `227` files / `2,537` frontend Vitest, build `5.7 s`, demo `5/5 + 1/1`, crash `6/6`, total `2,937.3 s`), Gate B L6 (`211/211` + `14`), Gate C PG16 (`22/22`), pooled non-dev audit (`370/370` solved, `0` L4 failures, `54/54` safe rejections), uncontended latency (`170/170`, `total_wall_ms = 6,386.2`), live C172 acceptance (`20/20` solvable `LA_*` + `LA_21` qualitative + `5/5` neg/OOS, `22/22` samples `emptySub=0`, `6/10 + 2/2` pre-registered `FRESH_C172_*` served/refused with `0` wrong answers, `27/27` live math checks), and direct intermediate/final PNG visual grading. Gate E (`Docker Linux 4c/4G`) remains blocked on stopped `com.docker.service`, and remote CI / production cutover await Owner authorization.

## Candidate `171` — System Quality Closure (`2026-12-14`, `CACHE_VERSION = 171`, Freeze `d3d0ed6d8`)

- **Root-Cause Geometry & NLU Closure:** Added rational Gram insphere construction for non-orthogonal regular bases, preserved `AUXILIARY_PLANE` and `edge_line_ref` visibility lifecycles across downstream steps without background-face overwrites, extended deterministic parser / `v4` normalizer / closed Source Gate handling (`căn` units, compound host stripping, apex-distance sections, `mặt phẳng đáy (<LABEL>)`, in-order right-triangle legs), and exported `41` `fixtures-hybrid-preview-v171` envelopes (`v168`/`v170` preserved).
- **Frontend Visual Grammar & Official Samples:** Tightened Scene3D ↔ 2D presentation (`scene3d-auxiliary.ts`, `scene3d-model.ts`, `scene3d-semantic-policy.ts`, `scene3d-view.tsx`) with restrained sphere reference equators, clamped given segments, `90°` angle-arc suppression + right-angle marks, co-foot deduplication, and `surface_role` cleanup across `22/22` official samples.
- **Docs Consolidation & Guards:** Removed `304` zero-consumer historical run files, established single-file [`docs/CURRENT_STATE.md`](docs/CURRENT_STATE.md), audited `11` Git-blob fallback consumers, and added C171 schema census & `v3`-matrix regression delta receipts (`h07`).
- **Qualification & Live Acceptance:** Passed Gate A (`FULL_PRODUCT_GATE_PASS`: `16,789` backend pytest, `227` files / `2,537` frontend Vitest, build `5.21 s`, demo `5/5 + 1/1`, crash `6/6`), Gate B (`211/211` + `14`), Gate C (`22/22` PG16), pooled non-dev audit (`370/370` solved, `0` L4 failures, `54/54` safe rejections), latency benchmark (`170/170` solved, identical `equivalence_digest_sha256`, `total_wall_ms = 6,735.18`), live acceptance (`20/20` solvable `LA_*` served + `LA_21` qualitative + `5/5` neg/OOS rejected, `22/22` official samples, `7/7 + 1/1` unseen, `28/28` live math checks), and PNG BEFORE/AFTER inspection. Gate E (`Docker Linux 4c/4G`) remains blocked on stopped local `com.docker.service`, and remote CI awaits Owner-approved `git push`.

## Candidate `170` — System Finalization (`2026-12-14`, `CACHE_VERSION = 170`, Freeze `172a35e8a`)

- **Unified Semantic Presentation & Chart Transform:** Completed root-cause alignment of `Scene3D` and `2D Illustration` (`presentation_adapter.py`, `educational_presentation.py`, `scene3d-auxiliary.ts`, `scene3d-view.tsx`, `illustration-renderer.ts`), fixed `scene3d-chart.ts::veKhongGian` to transform `base_right_angles`, `equal_segment_marks`, and `plane_directions` alongside object geometry, removed backward import coupling in `presentation_adapter.py`, and exported `41` `fixtures-hybrid-preview-v170` envelopes.
- **Repository, Documentation & Code Intelligence Consolidation:** Pruned redundant historical run artifacts under `docs/` (`-73.8%` files / `-85.5%` bytes vs `ddf319c79`), added immutable Git-blob fallback support for downstream test consumers, consolidated living documentation under `docs/{architecture,development,reference,evaluation,frontend,deployment,decisions}/`, and integrated Graphify AST/module dependency indexing (`graphify-out/`).
- **Qualification & Live Acceptance:** Passed Full Gate A (`FULL_PRODUCT_GATE_PASS`: `16,782` backend pytest, `227` files / `2,536` frontend Vitest, build, demo `5/5 + 1/1`, crash `6/6`), Gate B (`211/211`), Gate C (`22/22` PG16), pooled non-dev audit (`370/370` solved, `0` L4 failures, `54/54` safe rejections), lossless performance (`-52.36%` planner, `-34.47%` Scene3D), `22/22` official samples, `26`-case + `6`-unseen live flows, and `16/16` live math & visual PNG verification. Gate E (`Docker Linux 4c/4G`) remains blocked solely on stopped local `com.docker.service`, and remote CI awaits Owner-approved `git push`.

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
