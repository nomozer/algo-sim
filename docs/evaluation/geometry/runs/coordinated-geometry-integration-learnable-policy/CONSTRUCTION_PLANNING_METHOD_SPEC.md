# Construction Planning Method Specification — Bounded Goal-Directed Forward Best-First Search

- **Campaign:** `COORDINATED GEOMETRY INTEGRATION & LEARNABLE CONSTRUCTION POLICY DEVELOPMENT`
- **Phase:** `E`
- **Planner Identity:** `dynamic-construction-planner/2` (`backend/app/simulation/construction/planner.py`)
- **State / Verifier / Graph Modules:** `state.py`, `operators.py`, `verifier.py` (`L0`–`L4`), `graph.py`, `presentation_adapter.py` (`SCENE3D_BRIDGE_VERSION`)
- **External AI Calls:** `0` (`ALLOW_LIVE_AI = 0`, purely symbolic rational/Gram kernel search)

---

## 1. Algorithmic Classification & Explicit Scope Disclaimers

The dynamic construction engine in `DynamicConstructionPlanner(mode="v2")` executes **bounded goal-directed forward best-first search** (`algorithm = "bounded_best_first_dependency_aware_search"`):

- **What it IS:** Forward state-space expansion from an immutable, verified premise-only initial frame $S_0$ toward goal witnesses satisfying $G$, ordered by cumulative operator cost plus structural goal-progress heuristic $f(S) = g(S) + h(S, G)$ (optionally perturbed by a frozen search-time policy priority offset `path_nll`), collecting up to `max_plans` distinct verified proof graphs (`_plan_footprint`) within explicit resource bounds `SearchBudget`.
- **What it is NOT (Explicit Disclaimers):**
  1. It is **NOT backward chaining / subgoal regression** in proof space: although candidate action generation `_generate_candidates(S, frame, ag)` is conditioned on active unmet goals `ag ∈ active_goals` (and backward goal closure `prune_to_goal_closure` trims unreferenced ancestors when materializing `ConstructionProofGraph`), search transitions always expand forward $S \xrightarrow{a} T(S, a)$.
  2. It makes **NO completeness claim** (explicitly finite-budget bounded search with `max_depth = 8`, `max_expanded_states = 250`, `max_graph_nodes = 96`, `max_candidate_operators = 600`, `max_wall_clock_ms = 2000.0`, and edge/branch caps in `_generate_candidates`). Failure to find a plan within budget returns fail-closed status (`NO_PLAN_FOUND_WITHIN_BUDGET`, `SEARCH_RESOURCE_LIMIT`, or `SEARCH_TIMEOUT`) without fabricating assumptions or relaxing exact verification.

---

## 2. Mathematical Formulation $(S, G, A(S, G), T(S, a), C(S, a, G), V(S, a))$

### 2.1 State Space $S$ (`PlannerSearchState`)

Initialized by `make_initial_search_state(frame)` from a premise-only `InitialGeometryFrame` (`state.py`; zero goal leak into coordinates or Gram metric $G_{\text{chart}}$):

$$S = \langle O, N, R, K, P_{\text{pend}}, g, d, u, L, \lambda, \rho, \alpha \rangle$$

- $O$ (`objects: MappingProxyType[str, ConstructionObject]`): typed exact values (`point3`, `line3`, `segment3`, `plane3`, `solid`, `section`, `sphere3`) with provenance (`GIVEN_OBJECT`, `AUXILIARY_CONSTRUCTION`, `DERIVED_OBJECT`).
- $N$ (`nodes: tuple[ConstructionNode, ...]`): append-only verified proof/relation nodes.
- $R$ (`relations: frozenset[tuple[str, tuple[str, ...]]]`): canonically keyed derived & verified relations (14 tracked `WITNESS_RELATIONS` + auxiliary containment/collinearity predicates).
- $K$ (`key_to_ids`): canonical geometric key deduplication index (`canonical_point_key`, `canonical_line_key`, `canonical_plane_key`, `canonical_sphere_key`).
- $P_{\text{pend}}$ (`pending: tuple[PendingConstruction, ...]`): explicit given constructions/named derived entities still to be realized before any terminal goal evaluation is accepted (`not cur.pending`).
- $g \in \mathbb{R}_{\ge 0}$ (`cost`), $d \in \mathbb{N}$ (`depth`), $u \in \mathbb{N}$ (`aux_count`), $L$ (`lineage`), $\lambda$ (`last_node_by_object`), $\rho$ (`relation_node_ids`), $\alpha$ (`label_aliases`).
- **Canonical State Signature** $\sigma(S)$ (`canonical_state_signature()`): cached SHA/structural digest over objects, relations, pending constructions, aliases, and node lineage used for visited-state dominance pruning (`visited_sigs[σ(S)] <= S.depth`).

### 2.2 Goal Set $G$ (`tuple[GoalSpec, ...]`)

- Each $g_i \in G$ has a closed `goal_kind` in the `20` `SUPPORTED_GOAL_KINDS` (`unsupported_goal` fails closed before BFS), normalized operands, and exact unit (`length_unit`).
- Pre-search precondition gate `_goal_missing_operand_reason` + `_goal_invalid_precondition` checks missing points/planes, collinear plane triples, non-coplanar tuples, and invalid plane-distance pairs before expanding any search state.
- Multi-goal queries require $P_{\text{pend}} = \emptyset$ and every $g_i \in G$ to have a witnessed evaluation `evaluate_goal_if_witnessed(...) is not None` simultaneously.

### 2.3 Goal-Directed Action Generator $A(S, G)$

- Active goals `active_goals = unmet_goals if unmet_goals else goals[:1]`.
- `_generate_candidates(S, frame, ag)` enumerates grounded, typed actions `(operator_id, inputs, params, overrides, pending_id, origin)` over the `29` operators in `OPERATOR_SPECS` strictly relevant to:
  1. Resolving remaining `state.pending` dependencies first (depth-prioritized), and
  2. Advancing each unmet `ag ∈ active_goals` (e.g., orthogonal projection to plane/line, dihedral intersection line & linear angle rays, common perpendicular of skew lines, circumcenter -> perpendicular axis -> lateral edge midpoint -> perpendicular bisector plane -> axis-bisector intersection -> circumscribed sphere witness, section plane construction).
- Deduplicated per state via canonical action key `(operator_id, sorted(inputs), pending_id)`, plus `prune_redundant_root_actions` (when enabled) suppressing redundant root-level projections after an auxiliary construction step on single-goal states without pending items.

### 2.4 Transition Function $T(S, a)$ (`_apply_candidate_step`)

Given $a \in A(S, G)$:
1. Resolves object aliases and looks up exact values (`Fraction`, `Vec3`, `Line3`, `Segment3`, `Plane3`, `Polyhedron`, `SphereWitness`) in `O`.
2. Executes atomic operator `execute_operator(a.operator_id, inputs_exact, params, frame.chart_metric)` inside `with M.using(frame.chart_metric):` (optionally memoized per search via `op_cache`). Raises `VerificationError` on any degeneracy/precondition violation -> action pruned immediately.
3. Reuses identical existing geometric objects via canonical key `K` (adding label aliases without duplicate geometry), allocates new typed `ConstructionObject`s, updates causal dependency IDs (`last_node_by_object` + `extra_dep_nids`), and emits `ConstructionNode`.
4. Returns `None` (no-op pruned) if neither new objects nor new relations nor a resolved pending item were added.
5. Under `structural_guard` (`optimized` / `optimized-s2`), enforces coordinate bit-width (`<= 4096` bits), state object count (`<= 256`), and frontier size (`<= 600`) bounds.

### 2.5 Cost, Heuristic & Ranking Function $C(S, a, G)$

- **Path cost increment:** $g(T(S, a)) = g(S) + \text{OPERATOR\_SPECS}[a.\text{operator\_id}].\text{estimated\_cost}$ (ranging from `0.35` for planar perpendicular deduction and `0.4`–`0.5` for relation transfers, `0.6`–`1.4` for standard line/point/plane builders, up to `1.8`–`2.2` for projection / common perpendicular / circumscribed sphere).
- **Structural heuristic $h(S, G)$ (`_compute_heuristic`):** Admissible-style distance-to-witness penalty counting unresolved `pending` items plus goal-specific unmet witness stages (e.g., `3.0 -> 2.4 -> 1.8 -> 1.2 -> 0.6 -> 0.2 -> 0` for circumscribed sphere sub-stages; `1.5 -> 0.9 -> 0` for orthogonal distance witness; `1.5 -> 0.7 -> 0` for dihedral linear angle). Zero numeric oracles appear in $h(S, G)$.
- **Best-first priority (`M0`):** $f(S) = g(S) + h(S, G)$ with deterministic tie-breakers `(depth, seq_id, σ(S))`.
- **Optional frozen policy guidance (`PolicyGuide`):** Adds cumulative score offset `path_nll` weighted cleanly at expansion time without mutating $T(S, a)$ or bypassing verification; disabling/falling back re-keys the heap back to pure $M0$ priority.
- **Final multi-plan ranking tuple (`score_tuple`):**
  $$( \text{round}(g, 4), \; \#\text{AUX\_OBJECTS\_IN\_PRUNED\_GRAPH}, \; d, \; |\text{presentation\_steps}|, \; \text{\_plan\_footprint}(G_{\text{proof}}) )$$

### 2.6 Exact Geometric Verification $V(S, a)$ (`L0`–`L4` + Comparator `/4`)

Every atomic step $a$ executes inside exact rational/Gram arithmetic ($L1$/$L2$ operator preconditions), and every candidate solution state materializes a pruned `ConstructionProofGraph` (`prune_to_goal_closure`) + `PresentationStepGraph` checked end-to-end by `verify_full_proof_and_scene(..., strict_node_replay=True)`:

- **$L0$:** Typed DAG schema, acyclic topological order, strict causal input closure (every input object comes from a strictly preceding node in the transitive dependency closure), and zero duplicate canonical geometry.
- **$L1$:** Symmetric positive-definite (SPD) Gram matrix certification (`validate_gram_metric_spd`) and exact chart-metric alignment between `proof_graph.chart_metric` and `frame.chart_metric`.
- **$L2$:** Full topological algebraic replay of every `CONSTRUCTION` and `DERIVED_RELATION` node via `execute_operator(...)` asserting bit-exact match of outputs, canonical keys, and verification evidence (e.g., Sylvester SPD, Gram dot product `= 0`, `sin² = 1`).
- **$L3$:** Independent backward-closure replay of every `GOAL` node (`evaluate_goal_if_witnessed` over closure objects/relations only) asserting exact match with claimed answer.
- **$L4$:** Scene3D compilation (`construction-scene3d-bridge/3`) + cumulative construction continuity check (`validate_construction_continuity(scene3d)` returning `0` issues) + perpendicular witness verification (`verify_perpendicular_witness`).
- **Route Parity Gate (`answer_equivalence.py`):** Dynamic plans attach to `/api/analyze` ONLY when every plan's exact answers match Hybrid `/4` (`answer_agreement = "EQUIVALENT"`).

---

## 3. Automated Goal-Sensitivity & Quality Evaluation (`phase_e_planner_quality_eval.py`)

Evaluated deterministically (`ALLOW_LIVE_AI = 0`, `0` external calls) across `12` problems: **`9` distinct goals on the exact same square pyramid `S.ABCD` (`AB = 2a`, `SA ⊥ (ABCD)`, `SA = 2a`)**, `1` section goal on the same pyramid with midpoint $M$ (`S.ABCD_sq_2a_midM`), and `2` circumsphere controls on triangular prism & orthocentric tetrahedron.

### Summary Aggregates (Observed)

| Metric Category | Measured Indicator | Result |
|---|---|---:|
| **Mathematical Correctness** | Hybrid `/4` parity (`EXACT` comparator `/4` `EQUIVALENT`) | **`12 / 12` (`100%`)** |
| **Mathematical Correctness** | Strict `L0`–`L4` verification pass rate | **`12 / 12` (`100%`)** |
| **Goal Sensitivity (`S.ABCD_sq_2a`)** | Distinct `ProofGraph` SHA-256 across `9` goals on same base solid | **`9 / 9`** |
| **Goal Sensitivity (`S.ABCD_sq_2a`)** | Distinct construction operator lineages across `9` goals | **`7`** *(pairs sharing construction lineage differ in terminal goal witness)* |
| **Construction Quality** | Maximum unused auxiliary ratio after backward closure | **`0.0` (`0` wasted aux across all `12` cases)** |
| **Presentation Quality** | `validate_construction_continuity(scene3d)` issues | **`0` issues across all `12` cases** |
| **Presentation Quality** | Multi-plan Scene3D bundle validity | **`12 / 12` valid** |
| **Presentation Quality** | Internal token leaks (`VERIFIED`, `op.`, `n_step_`, etc.) in learner text | **`0`** |

### Per-Case Breakdown (Mathematical vs Construction vs Presentation Quality)

| Case ID | Goal Kind(s) | Exact Answer (Hybrid = Planner) | Equivalence & `L0`–`L4` | Plans | Depth / Pruned Nodes / Aux | Expanded / Cands | `unused_aux` | Pres. Steps / Scene Objs / Continuity |
|---|---|---|---:|---:|---:|---:|---:|---|
| `PE_01_PYR_VOL` | `solid_volume` | `8a³/3` | `EQUIVALENT`, `L0–L4 PASS` | 1 | `0` / `8` / `0` | `1` / `0` | `0.0` | `2` / `8` / `0` issues |
| `PE_02_PYR_DIST_PT_PL` | `distance_point_plane` | `a√2` | `EQUIVALENT`, `L0–L4 PASS` | 2 | `1` / `9` / `3` | `10` / `9` | `0.0` | `3` / `11` / `0` issues |
| `PE_03_PYR_DIST_SKEW` | `distance_skew_lines` | `2a` | `EQUIVALENT`, `L0–L4 PASS` | 3 | `1` / `12` / `0` | `9` / `12` | `0.0` | `5` / `11` / `0` issues |
| `PE_04_PYR_ANG_LN_PL` | `angle_line_plane` | `cos²=2/3` | `EQUIVALENT`, `L0–L4 PASS` | 1 | `1`*(op lineage)* / `11` / `0` | `7` / `7` | `0.0` | `2` / `11` / `0` issues |
| `PE_05_PYR_DIHEDRAL` | `angle_plane_plane` | `cos²=1/2` / `45°` | `EQUIVALENT`, `L0–L4 PASS` | 2 | `2`*(op lineage)* / `14` / `0` | `6` / `5` | `0.0` | `3` / `13` / `0` issues |
| `PE_06_PYR_CIRCUM_R` | `circumscribed_sphere_radius` | `a√3` | `EQUIVALENT`, `L0–L4 PASS` | 3 | `5` / `14` / `4` | `14` / `13` | `0.0` | `8` / `14` / `0` issues |
| `PE_07_PYR_CIRCUM_S` | `circumscribed_sphere_surface_area` | `12πa²` | `EQUIVALENT`, `L0–L4 PASS` | 3 | `5` / `14` / `4` | `14` / `13` | `0.0` | `8` / `14` / `0` issues |
| `PE_08_PYR_INTERSECT` | `construct_intersection_line` | `intersection_line:ln(p=0,0,1\|d=1,0,0)` | `EQUIVALENT`, `L0–L4 PASS` | 1 | `1` / `10` / `0` | `2` / `1` | `0.0` | `3` / `10` / `0` issues |
| `PE_09_PYR_SECTION` | `section_area` | `3a²√2/2` | `EQUIVALENT`, `L0–L4 PASS` | 1 | `3` / `10` / `0` | `4` / `3` | `0.0` | `7` / `15` / `0` issues |
| `PE_10_PYR_MULTIGOAL` | `solid_volume`, `distance_point_plane` | `8a³/3`, `a√2` | `EQUIVALENT`, `L0–L4 PASS` | 2 | `1` / `11` / `3` | `10` / `9` | `0.0` | `4` / `13` / `0` issues |
| `PE_11_PRISM_CIRCUM` | `circumscribed_sphere_radius` | `a√21/3` | `EQUIVALENT`, `L0–L4 PASS` | 3 | `6` / `16` / `5` | `15` / `14` | `0.0` | `9` / `16` / `0` issues |
| `PE_12_TETRA_CIRCUM_S` | `circumscribed_sphere_surface_area` | `9πa²` | `EQUIVALENT`, `L0–L4 PASS` | 3 | `6` / `14` / `5` | `15` / `14` | `0.0` | `9` / `14` / `0` issues |

*Observation note:* Across `PE_01`–`PE_10` on the same pyramid `S.ABCD`, search behavior adapts cleanly per goal: `0` aux nodes when root geometry suffices (`PE_01`), single orthogonal projection or common-perpendicular construction (`PE_02`, `PE_03`), dihedral intersection + linear angle (`PE_05`), or multi-step 5-operator circumcenter/axis/midpoint/bisector/sphere chain (`PE_06`, `PE_07`), while `prune_to_goal_closure` removes unreferenced candidate ancestors so `unused_aux_ratio == 0.0` across all `12` cases.
