# architecture/ — Domain Contracts & Specifications

> Valid domain amendments, capability specifications, and deployment contracts. System overview lives in [`overview.md`](overview.md); engineering rules and Graphify code navigation live in [`../RULES.md`](../RULES.md).

## Active Domain & Architecture Contracts

| File | Scope |
|---|---|
| [`overview.md`](overview.md) | High-level `Hybrid /4` runtime pipeline, layer ownership, dependency direction, core invariants, occlusion/fixture/freeze/Vercel contracts |
| [`ASSUMPTION_CERTIFICATE_AMENDMENT.md`](ASSUMPTION_CERTIFICATE_AMENDMENT.md) | Assumption certificates, text-bound constructions, and quantity annotations (`backend/app/simulation/semantic_program/`) |
| [`geometry_capability_matrix_v2.json`](geometry_capability_matrix_v2.json) | Immutable capability audit snapshot across 17 geometry groups |

- **Product Capability Authority:** `backend/app/simulation/product_capability.py`.
- **Architecture decisions:** recorded in `overview.md` (the foundational ones: Hybrid `/4`, R0 layer ownership, Scene3D identity & occlusion, unified 2D/3D presentation). Add a separate decision note only for a significant, irreversible, cross-cutting change with real alternatives — never for routine fixes, doc updates or tests.
- **UI & Geometry Visual Language:** [`../frontend/design-system.md`](../frontend/design-system.md) & [`../../DESIGN.md`](../../DESIGN.md).

### Historical sources for the assumption amendment

The original amendment preserves its historical paths. Use `git show 3fd0e8f07^:<path>` for the foundation preregistration and W15 Track B root-cause table. Use `git show` or `git ls-tree -r` on `0e7aa5ce3^` for the W15 gold-row and scope records and the W16/W17 run directories. Construction binding/focus and premerge curation fixtures live under `tests/fixtures/geometry/presentation/construction-binding-focus/` and `tests/fixtures/geometry/integration/docs-curation-premerge/`.
