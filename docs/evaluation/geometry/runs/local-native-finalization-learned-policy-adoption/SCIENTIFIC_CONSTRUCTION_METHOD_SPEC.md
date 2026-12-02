# Scientific Construction Method Specification (`dynamic-construction-planner/2` + Model 2 `V5`)

- **Document Role:** Deliverable `#16` (`SCIENTIFIC_CONSTRUCTION_METHOD_SPEC.md`)
- **Research Title (VI / EN):**
  - *Phương pháp tự động sinh chuỗi bước dựng hình không gian 3D dựa trên lập kế hoạch hướng mục tiêu và kiến trúc Neuro-Symbolic.*
  - *Automatic Generation of 3D Geometric Construction Sequences Using Goal-Directed Neuro-Symbolic Planning.*
- **Central Research Question (§XLI):** Why, given verified geometric premises and goals from a spatial geometry problem, can the system autonomously identify, select, compose, and formally verify a mathematically sound 3D geometric construction sequence?
- **Algorithmic Classification:** **Bounded Goal-Directed Forward Best-First Search** over exact symbolic geometry states, guided optionally by a learned candidate-ranking policy (`Model 2 V5`) whose scores affect search ordering only and never serve as proof authority.
- **Explicit Non-Claims (§XLII):** AXO does **not** perform backward chaining, does **not** guarantee global optimality (minimum step/cost across unbounded graphs), and does **not** guarantee completeness beyond its deterministic resource budgets and inventory of `29` operators / `20` goal kinds.

---

## Sixteen Formal Method Components (§XLII)

### 1. State Representation (`PlannerSearchState`, `app.simulation.construction.state`)
Each frontier state $s = (O, N, R, K, P, c, d, a, \Lambda, L, M, A)$ is an immutable snapshot built on top of `InitialGeometryFrame`:
- $O$: mapping `object_id -> ConstructionObject` over exact algebraic coordinates (`Fraction`, `Radical`, Gram `Metric`, `Point3`, `Line3`, `Segment3`, `Plane3`, `SectionPolyhedron`, `Sphere3`), seeded strictly from Source-Gate-verified premises (`0` goal leakage into initial geometry).
- $N$: append-only tuple of `ConstructionNode` instances recording exact provenance (`operator_id`, inputs, outputs, `GIVEN` / `DERIVED_OBJECT` / `AUXILIARY_CONSTRUCTION` / `PENDING_REQUIREMENT`).
- $R \subseteq \mathcal{R}$: set of proved witness relations (`14` canonical relation types tracked by policy/planner).
- $K$: canonical geometry index mapping (`canonical_point_key`, `canonical_line_key`, `canonical_plane_key`, `canonical_segment_key`, `canonical_sphere_key`) to existing object IDs.
- $P$: tuple of `PendingConstruction` explicit problem-stated constructions not yet materialized.
- $c \in \mathbb{R}_{\ge 0}$: cumulative search cost; $d \in \mathbb{N}$: search depth; $a \in \mathbb{N}$: auxiliary construction count; $\Lambda$: operator lineage tuple; $L, M$: last-modifying node and witness-relation node maps.

### 2. Goal Representation (`GoalSpec`, `app.simulation.construction.operators`)
Each goal $g \in G$ specifies `(goal_kind, operands)` across **`20` supported `SUPPORTED_GOAL_KINDS`**:
- Distances (`6`): `distance_point_plane`, `distance_point_line`, `distance_line_plane`, `distance_planes`, `distance_skew_lines`, `point_distance` / `segment_length`.
- Angles (`3`): `angle_line_plane`, `angle_lines`, `angle_plane_plane`.
- Polygons, Sections & Volumes (`4`): `polygon_area`, `section_area`, `construct_section`, `solid_volume`.
- Constructive Locus & Spheres (`5`): `construct_intersection_line`, `construct_point`, `circumscribed_sphere_radius`, `circumscribed_sphere_surface_area`, `circumscribed_sphere_volume`.
- Explicit Boundary (`1`): `unsupported_goal` (fails closed prior to expansion).

### 3. Geometry Operators (`OPERATOR_SPECS`, `construction-operator/1`)
The catalog comprises **`29` deterministic construction operators** (`operator_contract_hash = a6dd514b48a50638`) partitioned into categories:
- `point` (projections onto line/plane, midpoints, segment ratio divisions, reflections, vector translations, triangle centroids, line-line / line-plane intersections),
- `line` / `segment` (connecting segments, lines through points, parallel lines, common perpendicular of skew lines, plane-plane intersections),
- `plane` (plane through three points, point parallel to plane, point perpendicular to line, line parallel to line),
- `section` (`op.polyhedron_plane_section` bounded edge-cut plane sections),
- `relation` (deductive two-line perpendicularity, parallel line-plane transfer, planar perpendicularity, dihedral linear angle construction, sphere circumcenter construction).
Every `OperatorSpec` binds explicit `input_types`, `preconditions`, `output_types`, `exact_verifier`, `degeneracy_checks`, `estimated_cost`, and visual role semantics.

### 4. Operator Preconditions & Degeneracy Guards
Before executing or accepting any candidate action, both structural preconditions (`_generate_candidates`, `_goal_invalid_precondition`) and algebraic degeneracy checks (`DEGENERATE_CODES`, e.g., coincident points, collinear plane points, parallel non-intersecting elements, non-skew lines, impossible perpendicularity, non-unique auxiliary) run deterministically. Violations raise `VerificationError` and prune the transition immediately.

### 5. Goal-Dependent Candidate Generation (`_generate_candidates`)
Candidate generation at state $s$ is goal-directed, **not blind all-pairs enumeration**:
- Unresolved `PendingConstruction` entries in $P$ take strict priority until resolved.
- Otherwise, unmet goals $g \in G_{\text{unmet}}(s)$ drive typed operand matching against objects/relations currently in $O, R$ to propose only operators whose outputs produce missing geometric witnesses for $g$ (e.g., perpendicular foot from point $A$ onto plane $(P)$ for `distance_point_plane`, common perpendicular / auxiliary parallel plane for `distance_skew_lines`, dihedral linear angle ray pair for `angle_plane_plane`, section polygon for `section_area`, circumcenter for `circumscribed_sphere_*`).
- Deduplicated via canonical candidate keys `(operator_id, sorted(inputs), pending_id)`, with optional root-projection pruning (`optimized-s2` only; off by default in `optimized`).

### 6. Exact State Transition (`_apply_candidate_step`)
Given state $s$ and candidate $a$, exact symbolic geometry functions (`app.simulation.geometry.{exact, kernel, measure, metric, radical, section}`) execute operator semantics with arbitrary-precision `Fraction` and quadratic `Radical` arithmetic over the Gram metric:
$$\tau(s, a) = \begin{cases} s' & \text{if all algebraic \& degeneracy verifiers pass and new geometry/relations emerge}, \\ \text{pruned} & \text{if } \text{VerificationError} \text{ or } \text{NO\_NEW\_GEOMETRY\_OR\_RELATION}. \end{cases}$$
Deterministic operator memoization (`reuse_operator_results = True` under `optimized`) caches pure exact operator outputs within a single search without altering trajectories.

### 7. Cost Function (`cur.cost`)
Path cost is additive across transitions:
$$g_{\text{cost}}(s') = g_{\text{cost}}(s) + \text{op.estimated\_cost} + \text{auxiliary\_penalty}(a),$$
breaking ties and prioritizing direct/lower-cost verified chains when selecting `best_plan` via tuple `(cost, aux_count, depth, step_count, substantive_sig)`.

### 8. Goal-Dependent Structural Heuristic (`M0`, `_compute_heuristic`)
Deterministic baseline `M0` computes a non-learned structural distance-to-witness score $h(s, G)$ counting remaining unresolved `PendingConstruction` entries, unmet goals in $G$, and missing prerequisite geometric witnesses/relations needed by `evaluate_goal_if_witnessed` for each active $g \in G$. Priority in pure `M0` is simply $f_{M0}(s') = g_{\text{cost}}(s') + h(s', G)$.

### 9. Learned Construction Policy (`Model 2 V5`, `construction-policy/1`, `PolicyGuide`)
Model 2 (`axo-construction-policy-v5.json`, `v5_corr1_mlp16_s3`, SHA-256 `bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb`) scores candidate actions using **`86`-dimensional features** (`construction-policy-features/1`):
$$z = (x - \mu) \oslash \sigma, \qquad s_\theta(x) = w_2^\top \tanh(W_1 z + b_1) + b_2 \qquad (d = 86,\ h = 16,\ \text{params} = 1{,}409).$$
Over sibling candidates $\{a_1, \dots, a_m\}$ at state $s$, listwise log-probabilities yield a negative log-likelihood guidance offset:
$$\text{offset}(a_i) = -\beta \log \frac{\exp(s_\theta(x_i))}{\sum_{j=1}^m \exp(s_\theta(x_j))}, \qquad \beta = 0.5,$$
added cumulatively along the search path (`path_nll[s'] = path_nll[s] + offset(a_i)`). Under **Runtime-Adaptive V5 (`Arm C`)**, guidance applies ONLY on Plan 1 (`first_plan_only=True`) and switches back cleanly to `M0` after `stall_expansions=24` using purely runtime search counters (`0` labels or oracle access).

### 10. Search Frontier & Priority Function (`heapq`)
Best-first min-heap frontier keyed by `(priority, depth, fifo_seq, state_sig, state)`:
$$f(s') = g_{\text{cost}}(s') + h(s', G) + \text{path\_nll}(s'),$$
where $\text{path\_nll}(s') = 0$ under `M0` or once `PolicyGuide` triggers a clean re-key fallback to `M0` (`heapq.heapify`), plus deterministic M0 fallback restart (`plan_with_policy_fallback`) if guided search fails before collecting a valid plan.

### 11. State Deduplication (`canonical_state_signature`)
Every expanded state computes a canonical structural signature hashing canonicalized geometric keys, object sets, proved witness relations, and pending requirements. Re-visiting an equivalent or shallower state (`visited_sigs[sig] <= depth`) prunes redundant expansions cleanly.

### 12. Search Budgets & Multi-Plan Continuation (`SearchBudget`)
Hard per-search bounds prevent combinatorial blowup:
- `max_depth = 8` (+ initial pending count), `max_expanded_states = 250`, `max_graph_nodes = 96`, `max_candidate_operators = 600`, `max_wall_clock_ms = 2000.0`, `max_plans = 3`.
- Structural resource guard (`resource_guard = "structural"` under `optimized`): `max_frontier_states = 600`, `max_state_objects = 256`, `max_coordinate_bits = 4096` (thread-safe across concurrent worker processes, avoiding global `tracemalloc`).
- Multi-plan discovery continues popping the frontier until `len(collected_solutions) >= max_plans` or budgets exhaust, deduplicating substantive construction footprints (`_plan_footprint`) to preserve distinct valid construction strategies.

### 13. Goal Verification (`evaluate_goal_if_witnessed` + `L0–L4` + Authority Equivalence)
A candidate solution state must pass three deterministic verification walls before acceptance:
1. **Constructive Witness Check:** `evaluate_goal_if_witnessed` verifies every goal in $G$ has explicit constructed geometric witnesses in $(O, R)$ and derives exact rational/radical numeric values (`metric != construction`).
2. **5-Level Formal Proof & Scene Verifier (`verify_full_proof_and_scene`, `construction-exact-verifier/2`):**
   - `L0` Schema, DAG acyclicity, valid node/object typing.
   - `L1` Deterministic node replay against exact `Fraction`/`Metric` arithmetic (`strict_node_replay=True`).
   - `L2` Provenance & premise grounding against initial source facts.
   - `L3` Explicit degeneracy absence across all derived elements and witnesses.
   - `L4` Scene3D geometric & continuity invariants (`validate_construction_continuity`, causal visibility ordering, label ownership).
3. **Authority Agreement (`plans_agree_with_authority`):** Exact symbolic comparison (`answer_equivalence.compare_answers`) against Hybrid `/4`'s Registry/Kernel answer (`EQUIVALENT` strictly required on every plan in the bundle).

### 14. Minimal Causal Dependency Closure (`prune_to_goal_closure`, `ConstructionNode`)
`materialize_proof_graph_from_state` walks backward along recorded node dependencies (`input_node_ids`, `extra_dep_nids`) from goal witness nodes to premise `GIVEN` nodes, stripping unrelated exploratory search branches so the emitted proof graph contains **only** the causal chain justifying the solution.

### 15. Construction Graph (`ConstructionProofGraph`)
Immutable DAG storing typed nodes (`GIVEN`, `CONSTRUCTION`, `AUXILIARY_CONSTRUCTION`, `DEDUCTION`, `GOAL_WITNESS`), directed provenance edges, object definitions, goal answers/witnesses, and canonical `graph_sha256`.

### 16. Presentation Step Graph & Scene3D Compilation (`PresentationStepGraph`, `compile_proof_graph_to_scene3d`)
Projects `ConstructionProofGraph` to learner-facing ordered `PresentationStep`s via topological/causal layering while:
- Reserving all initial frame point symbols (`reserved_points=tuple(frame.points)`) so derived auxiliary symbols never alias given vertices.
- Separating internal search nodes from learner-visible step reveals (`visible_object_ids`, `highlighted_object_ids`).
- Compiling cumulative 3D primitives and WebGL coordinates (`Scene3D`) for interactive forward/backward step navigation and multi-plan switching (`max_plans=3`), maintaining strict numeric and symbolic consistency between the mathematical result and the 3D scene.
