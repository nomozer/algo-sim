# Architecture Decision Records (ADRs)

## Policy (Reuse First)

**Do not create an ADR for routine bug fixes, doc updates, or test additions.** Only add a short ADR file in `docs/decisions/` when introducing a significant, irreversible, or cross-cutting architectural decision requiring future rationale and considered alternatives.

## Active Foundational Decisions

| Decision | Summary | Canonical Reference |
|---|---|---|
| **Hybrid `/4` Target Architecture** | AI extracts verified `TypedFactNext /2` facts only; deterministic Source Gate + Planner + Exact Kernel + Adapter `/4` own geometry and simulation | [`../architecture/HYBRID_BACKEND_TARGET_ARCHITECTURE.md`](../architecture/HYBRID_BACKEND_TARGET_ARCHITECTURE.md) |
| **Layer Ownership & `R0` Invariants** | One-way dependency flow (`typed_fact_next -> planner -> engine -> adapter4_route -> Scene3D / 2D Illustration`), fail-closed validation, Alembic Postgres schema ownership | [`../architecture/overview.md`](../architecture/overview.md) |
| **Scene3D Identity & Occlusion** | Backend owns `edge_ownership`, `SOLID_FACE` occlusion, and exact Gram verification; renderer owns only camera and UI playback | [`../architecture/OCCLUSION_AND_SCENE_IDENTITY_AMENDMENT.md`](../architecture/OCCLUSION_AND_SCENE_IDENTITY_AMENDMENT.md) |
| **Unified 2D & 3D Presentation** | Shared visual semantics across Library Samples, Live, Saved, Shared, and 2D Illustration (`Scene3D` ↔ `illustration-renderer.ts`) | [`../frontend/design-system.md`](../frontend/design-system.md) |
