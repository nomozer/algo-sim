# DYNAMIC_CONSTRUCTION_GRAPH_SPEC — `app.simulation.construction` Product Contract

**Branch:** `feat/dynamic-construction-planner-model2`  
**Baseline:** `08b40cc3cff9c2a66adec60dfa0b5b3808f82a62`  
**Package Path:** `backend/app/simulation/construction/` (Docker-safe, self-contained, zero `experimental.*` imports, zero `app.ai` imports in core modules)

---

## 1. Module Architecture & Separation of Concerns

| Module | Schema / Contract | Responsibility | Forbidden Imports |
|---|---|---|---|
| `objects.py` | `ConstructionObject` | Exact rational/radical values (`Vec3`, `Segment3`, `Line3`, `Plane3`, `Polyhedron`, `Section`), canonical geometric keys | No `experimental`, no `app.ai` |
| `graph.py` | `verified-construction-graph/1`, `presentation-step-graph/1` | DAG schema, `registry_function_id` provenance, `topological_order`, multi-goal `prune_to_goal_closure`, error detection (`CYCLIC_DEPENDENCY`, `MISSING_PRECONDITION`, `UNVERIFIED_CONSTRUCTION`, `CONTRADICTORY_CONSTRAINTS`, `DUPLICATE_GEOMETRIC_CONSTRUCTION`, `INVALID_REFERENCE`, `UNSUPPORTED_OPERATOR`) | No `experimental`, no `app.ai` |
| `verifier.py` | `construction-exact-verifier/2` | Independent `L0`–`L4` algebraic replay, Gram metric SPD Sylvester check, `solids_by_id` + `label_aliases` support, `engine._hien_thi_ky_hieu`-compatible exact formatting | No `experimental`, no `app.ai` |
| `operators.py` | `construction-operator/1` | 23 exact construction & deductive operators, `registry_function_id` bindings to `/33` `registry.REGISTRY` (`14/23` direct `/33` IDs + `9` kernel/deductive extensions documented in `SHARED_CONTRACT_CHANGE_PROPOSAL.md`), `evaluate_goal_if_witnessed` (pyramid + prism volume) | No `experimental`, no `app.ai` |
| `state.py` | `InitialGeometryFrame`, `PlannerSearchState` | Premise-only extraction via `engine.dung_tu_loi_goi`, `label_aliases` map on search state, single/multi-goal union closure materialization | No `experimental`, no `app.ai` |
| `planner.py` | `dynamic-construction-planner/2` | Bounded dependency-aware best-first search, alias collision tracking (`H17`/`H44`/`HN05`), pre-BFS `UNSUPPORTED_OPERATOR` & post-BFS `MISSING_PRECONDITION` (`HN04`/`HN13`/`HN14`), multi-goal solving, fail-closed `StrategyAdvisor` hook | No `experimental`, no `app.ai` |
| `bridge.py` | `verified-typed-facts-bridge/1` | Enforces `planner.lap_ke_hoach` → `registry.kiem_nguon` Source Gate before constructing `(InitialGeometryFrame, tuple[GoalSpec, ...])` | No `experimental`, no `app.ai` |
| `scene3d_adapter.py` | `construction-scene3d-bridge/1`, `presentation-step-validator/1` | Compiles verified `(ProofGraph, PresentationStepGraph)` into `Scene3D`, runs `enrich_construction_continuity` (`L4`), builds multi-plan bundles without leaking internal tokens | No `experimental`, no `app.ai` |
| `model2_advisor.py` | `model2-action-interface/1`, `model2-strategy-proposal/1` | 5-layer fail-closed security gate (`validate_model2_action`, `validate_strategy_proposal`), `AXO_MODEL2_ADVISOR_MODE` (`"off"` default), `M0` Deterministic, `M5` Feature Ranker, `LocalLlamaModel2Advisor` | No `experimental`, no `app.ai` |
| `integration.py` | `dynamic-construction-integration-adapter/1` | Feature-flagged runtime adapter `AXO_DYNAMIC_CONSTRUCTION_MODE` (`"off"` default, `"shadow"`, `"experimental"`) with verified legacy fallback or fail-closed refusal | Lazy `app.ai` import only |
| `router.py` | FastAPI `/api/simulation/construction/*` | `POST /api/simulation/construction/plan` and `POST /api/simulation/construction/step/select` mounted under `step_edit_router.router`, returning `Cache-Control: no-store` | No `experimental`, no `app.ai` |

---

## 2. Fail-Closed Guarantees & Session 2 Upgrades Over Frozen `/2`

1. **Docker Readiness:** `backend/Dockerfile` copies `app ./app` and excludes `backend/experimental/`. All Session 2 runtime modules live under `backend/app/simulation/construction/` with zero dependency on `experimental/`.
2. **Label Alias Resolution (`H17`, `H44`, `HN05`):** When an operator constructs a point coinciding with an already-existing point, `PlannerSearchState.label_aliases[alias_label] = canonical_object_id` preserves exact geometry without duplicating objects (`DUPLICATE_GEOMETRIC_CONSTRUCTION = 0`), enabling zero-distance queries (`H44`) and degenerate segment rejection (`HN05`), as well as resolving derived centers (`H17`) and preserving `label_aliases` in `GOAL.geometry_context` for `L3` replay.
3. **Pre-BFS & Post-BFS Error Honesty (`HN04`, `HN13`, `HN14`):** Unsupported `goal_kind` fails immediately prior to BFS (`UNSUPPORTED_OPERATOR`, `expanded_states = 0`). Missing operand labels after failed frontier search report `MISSING_PRECONDITION` rather than masking missing premises as budget exhaustion.
4. **Prism Volume Witness:** `evaluate_goal_if_witnessed` supports exact prism volume (`|Σ det3| / 2 * sqrt(volume_det_factor_sq())`) alongside pyramid volume, conditioned on verified planar base + constant non-zero signed height + `perp_point_plane_witness`.
5. **Multi-Goal Closure:** `materialize_proof_graph_from_state` emits independent verified `GOAL` nodes per question fact and prunes via `prune_to_goal_closure` over the union backward dependency closure.
6. **Exact Formatting Parity:** `format_exact_unit_answer` aligns with `engine._hien_thi_ky_hieu` (`2a√5/5`), eliminating string formatting skew against the legacy Route D evaluator.
