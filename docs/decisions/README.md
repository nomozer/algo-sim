# Architecture Decision Records (ADRs)

## Policy (Reuse First)

**Do not create an ADR for routine bug fixes, doc updates, or test additions.** Only add a short ADR file in `docs/decisions/` when introducing a significant, irreversible, or cross-cutting architectural decision requiring future rationale and considered alternatives.

## Active Foundational Decisions

Existing binding architecture decisions live in `docs/architecture/` and are preserved at their canonical paths to protect existing tests and code references:

| Decision | Summary | Location |
|---|---|---|
| **Hybrid `/4` Target Architecture** | AI extracts `TypedFactNext /2` only; deterministic planner + exact kernel + Adapter `/4` own geometry and simulation | [`../architecture/HYBRID_B_TARGET_ARCHITECTURE_DECISION.md`](../architecture/HYBRID_B_TARGET_ARCHITECTURE_DECISION.md) |
| **Text-to-Geometry Functions** | Separation of reading from deterministic geometric operators (`Registry /33`, `Engine /24`) | [`../architecture/TEXT_TO_GEOMETRY_FUNCTIONS_DECISION.md`](../architecture/TEXT_TO_GEOMETRY_FUNCTIONS_DECISION.md) |
| **Cuboid & Regular Prism Topology** | Closed solid topology rules and `AMBIGUOUS_TOPOLOGY` fail-closed boundary | [`../architecture/CUBOID_CUBE_CONTRACT_DECISION.md`](../architecture/CUBOID_CUBE_CONTRACT_DECISION.md) |
| **Composite & Residual Volume** | Wave 2C multi-solid affine framing & Wave 3A exact volume ratios / containment certificates | [`../architecture/WAVE3A_CONTRACT_DECISION.md`](../architecture/WAVE3A_CONTRACT_DECISION.md) |
