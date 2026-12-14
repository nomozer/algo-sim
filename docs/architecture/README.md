# architecture/ — Domain Contracts & Specifications

> Valid domain amendments, capability specifications, and deployment contracts. System overview lives in [`overview.md`](overview.md); engineering rules and Graphify code navigation live in [`../RULES.md`](../RULES.md).

## Active Domain & Architecture Contracts

| File | Scope |
|---|---|
| [`overview.md`](overview.md) | High-level `Hybrid /4` runtime pipeline, layer ownership, dependency direction, and core invariants |
| [`ASSUMPTION_CERTIFICATE_AMENDMENT.md`](ASSUMPTION_CERTIFICATE_AMENDMENT.md) | Assumption certificates, text-bound constructions, and quantity annotations (referenced directly by `backend/app/simulation/semantic_program/`) |
| [`OCCLUSION_AND_SCENE_IDENTITY_AMENDMENT.md`](OCCLUSION_AND_SCENE_IDENTITY_AMENDMENT.md) | Canonical `edge_ownership`, `SOLID_FACE` occlusion (`VISIBLE`/`HIDDEN`), and independent camera ray oracle |
| [`HYBRID_BACKEND_TARGET_ARCHITECTURE.md`](HYBRID_BACKEND_TARGET_ARCHITECTURE.md) | `TypedFactNext /2` -> Source Gate -> Planner -> Exact Kernel -> Adapter `/4` target contract |
| [`HYBRID_PREVIEW_FRONTEND_CONTRACT.md`](HYBRID_PREVIEW_FRONTEND_CONTRACT.md) | Deterministic `Scene3DExplorer` frontend fixture & contract boundaries (`export_hybrid_preview_fixtures.py`) |
| [`FREEZE_VERIFICATION_CONTRACT.md`](FREEZE_VERIFICATION_CONTRACT.md) | Evaluation candidate freeze & hash verification rules (`test_hybrid_backend_integration.py`) |
| [`VERCEL_FRONTEND_DEPLOYMENT_RUNBOOK.md`](VERCEL_FRONTEND_DEPLOYMENT_RUNBOOK.md) | Vercel deployment (`frontend/vercel.json`), custom domain, SPA rewrites, security headers & rollback |
| [`CAMERA_FIRST_PHOTO_FAN_STACK_SPEC.md`](CAMERA_FIRST_PHOTO_FAN_STACK_SPEC.md) | Camera-first photo dialog UI/UX frozen design boundary |
| [`GEOMETRY_CAPABILITY_AND_NON_ABSOLUTE_AUDIT.md`](GEOMETRY_CAPABILITY_AND_NON_ABSOLUTE_AUDIT.md) + [`geometry_capability_matrix_v2.json`](geometry_capability_matrix_v2.json) | Immutable capability audit snapshot across 17 geometry groups |
| [`ARCHITECTURE_CAPABILITY_MATRIX.md`](ARCHITECTURE_CAPABILITY_MATRIX.md) + [`architecture_capability_matrix.json`](architecture_capability_matrix.json) | Immutable baseline architecture capability matrix |

- **Product Capability Authority:** `backend/app/simulation/product_capability.py`.
- **UI & Geometry Visual Language:** [`../frontend/design-system.md`](../frontend/design-system.md) & [`../../DESIGN.md`](../../DESIGN.md).
