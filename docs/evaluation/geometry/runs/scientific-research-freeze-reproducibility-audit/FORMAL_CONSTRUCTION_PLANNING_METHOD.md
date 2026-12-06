# Formal Construction Planning Method & Mathematical Specification (`CPSEQ / SRFRA`)

- **Exact Frozen Source Subject:** `28b0d933a92c3d0a899826cdff7d6ab0ae5faf54` (`backend/app` tree == `38432de48f5cc07d807b57775e4b65928a67c39e`)

- **Selected Configuration:** `B7b_CPSEQ_Rel98` (`optimized-s2-cpseq-stage-b-progress` + `unified_rel98_consolidated`, Rel98 SHA-256 `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`)


## C1. Formal Problem Definition (3D Verified Educational Construction Planning)

Given verified initial geometric premises and goal specifications `(s_0, G)`, the objective of **Learning-Guided Symbolic Construction Planning (`SS2`)** is to synthesize and formally verify up to `K_max = 3` structurally distinct construction trajectories `P_1, ..., P_k` that reach mathematically verified states satisfying all goals `G` and map deterministically to interactive 3D student-safe exploration bundles (`student-construction-bundle/1`), **without exposing final numerical answers or solution formulas to students**.

Formally, a problem instance is a tuple $\mathcal{I} = (\mathcal{U}_0, \Sigma_g, s_0, G, \mathcal{O}, \mathcal{B})$:
- **Gram Metric Tensor** $\Sigma_g \in \mathbb{Q}^{3\times 3}$ (`Fraction` exact inner product allowing arbitrary non-orthogonal charts).
- **Exact Geometric Universe** $\mathcal{U}(s)$: finite typed dictionary of exact points $\mathbb{E}^3$, lines, segments, planes, circles, spheres, polyhedra, and curved solids with coordinates in the exact closed scalar domain `Fraction` / `Radical` (`MAX_RADICAND = 1000000000000`, bounded exponents).
- **Geometric State** $s = (\text{V}, \text{Obj}, \text{Key}, \text{Rel}, \text{Pend}, \text{Nodes}, \text{Cost}, \text{Depth})$ stored with Copy-on-Write (`MappingProxyType` across `objects`, `key_to_ids`, `last_node_by_object`, `relation_node_ids`, `label_aliases`).
- **Goal Set** $G = (g_1, \dots, g_m)$, with $g_i = (\text{kind}_i, \text{operands}_i, \text{unit}_i)$ over `30` V2 goal kinds (+ `10` V3 research kinds; total `40` distinct kinds excluding unsupported sentinels).
- **Operator Set** $\mathcal{O}$ (`33` V2 public + `2` V3 research operators): each $o \in \mathcal{O}$ maps a state and bound object tuples to applicable candidate action $a = (o, \text{args}, \text{params}, \Delta c)$ when exact symbolic preconditions `Pre(s, a)` hold.
- **Transition** $T(s, a) \to s' \cup \{\bot\}$ executes exact geometry in `Exact Kernel`, appends verified `ConstructionNode`(s) with causal dependencies, clears any resolved `PendingConstruction` items, increments `cost` and `depth`, and rejects degenerate or exact-domain-exceeding states ($\bot$).
- **Construction Sequence & Verification** $P = (a_1, \dots, a_L)$ reaches goal state $s_L$ where `pending(s_L) == empty`, deferred pending checks pass, and every $g_i \in G$ evaluates identically under exact kernel inspection; uncached strict verification `V(P, G) = L0..L4` replays every node in $P$ with `replay_cache=None`.
- **Presentation Mapping** $\Pi: \text{ProofGraph} \to (\text{PresentationGraph}, \text{Scene3D}) \to \text{student-construction-bundle/1}$ strips answer tokens, proof formulas, and hidden internal witnesses.


## C2. Target-Resolved Strategy-Aware Prerequisite Planning (`prerequisites.py`)

Distinguishing implementation from abstract AND/OR theory (`C2`):
- At root initialization (`O2: compile_strategy_goal_context`), target object references (points, lines, planes, solids, curved anchors) are extracted once per goal.
- At state $s$, `O1: ExactTargetKeyCache` resolves exact geometric signatures (`point3`, normalized `line3` direction+moment, normalized `plane3` normal+offset) in amortized $O(1)$ dictionary lookups via `state.key_to_ids` instead of repeated linear scans and plane evaluations.
- `build_strategy_aware_prerequisite_plan(state, unmet_goals, for_heuristic_only=True)` constructs an acyclic (`validate_dependency_acyclicity`) prerequisite DAG containing `satisfied` vs `unmet` subgoal nodes tied to specific target objects, enumerating `alternative_branches` (`OR` theorem paths, e.g. `direct_projection_or_formula` vs `two_intersecting_lines_perp_plane`) and counting `shared_subgoal_keys` across goals plus `PendingConstruction` dependency chains.
- `compute_strategy_aware_heuristic_fast(state, goals, ctx)` aggregates unmet prerequisite depth, unmet-goal count, remaining pending chain count, and shared multi-goal discounts into the deterministic `M0` scalar heuristic $h_{\text{strat}}(s, G) \ge 0$.


## C3. Exact Execution Order of M0 Search (`DynamicConstructionPlanner.plan`, `planner.py:2973–4260`)

Verified directly against `planner.py`:
1. **Validate inputs & initial state** (`_build_initial_state`, extract geometric relations and root pending constructions; fail closed on missing/contradictory premises).
2. **Check trivial / 0-step goal satisfaction** or certified early rejection (when `enable_certified_early_rejection=True` and goal provably unconstructible).
3. **Compile O2 goal context** (`compile_strategy_goal_context(goals)`) and per-request **O1 `ExactTargetKeyCache`** + exact `op_cache` + `ver_cache`.
4. **Initialize min-heap `frontier`** ordered by `(priority, depth, seq, state_sig, state)` starting from $(h(s_0, G), 0, 0, \sigma_0, s_0)$.
5. **Loop while `frontier` non-empty** (`planner.py:3322`):
   - **Top-of-loop cooperative resource checks (`planner.py:3325–3375`)**: wall-clock deadline (`SEARCH_TIMEOUT`), structural guard (`max_frontier_states=600`, `max_state_objects=256`, `max_coordinate_bits=4096`), global budget (`expanded_states >= 250` or `candidate_ops_evaluated >= 600`), Stage-B switch/disable checks, and **Stage-B progress window (`planner.py:3442`: stop as `CONTINUATION_PROGRESS_LIMIT` if `expanded_states - last_plan_expanded_states >= 128` while `len(collected_solutions) >= 1`)**.
   - Pop minimum-priority state `cur`; increment `expanded_states`.
   - Evaluate all goals `goal_evals` against `cur` (using O1 target resolution); collect `unmet_goals` (`planner.py:3510`).
   - **If `not cur.pending` and all goals evaluated**: verify deferred pending consistency, materialize `ProofGraph`, check duplicate substantive footprint, run exact verification `verify_full_proof_and_scene` (`strict_node_replay=True`), project `PresentationGraph`, store solution snapshot, and stop with `MAX_PLANS_REACHED` when `len(collected_solutions) >= max_plans` (`3`). **Else**:
   - Generate applicable actions `cands` (`_generate_candidates` with goal-focused multi-goal sibling ordering & action-equivalence pruning; `enable_partial_order_reduction=False`).
   - Compute `for` each candidate `cand`: deterministic priority $p_{\text{M0}}(s, c) = \text{cost}' + h_{\text{strat}}(s', G) + \varepsilon_{\text{multigoal}}$.
   - **Stage-A / Post-filter Model 2 Gate (`planner.py:4145–4239`)**: when `active_guide` is active (`goal_scoped_first_plan_only=True`: active in Stage A for single-goal, also eligible in Stage B for multi-goal unless switched on stall `>= 36`), evaluate `calibrated_adaptive_gate` (skip 1-step completions and clear single-goal winners with $(p_{(2)} - p_{(1)}) > 1.5$).
   - If gate admits, compute sparse `Rel98` offsets with `work_units <= 4096` cap (`timeout_mode='work_units'`) and add **non-negative local offset** `prio(child) = p_M0 + offset` (`local_offset_only=True`).
   - Push children into `frontier`; track visited signatures.
6. **Sort collected plans** by `(cost, aux_count, depth, step_count, substantive_sig)`, classify method equivalence (`canonical_method_signature_v2`, `_COMMUTATIVE_SLOTS_V2`), and compile `Scene3D` + `student-construction-bundle/1` (`presentation_adapter.py`).


## C4. Model 2 Mathematical Definition (`Rel98`, `policy.py:1819–2660, 3875–4146`)

- **Architecture:** Linear ranking function (**not** a neural network; `architecture.hidden = 0`) over 98 features from schema `construction-policy-features/5`:
  $$s_\theta(s, a_i, G) = b + \sum_{j=1}^{98} w_j \frac{\phi_{5,j}(s, a_i, G) - \mu_j}{\sigma_j}$$
  implemented at runtime via pre-fused constants `_lin_w[j] = w_j / \sigma_j` and `_lin_b = b - \sum_j w_j \mu_j / \sigma_j`, yielding bit-equivalent affine scoring in sparse $O(\text{active features})$ without dense allocations.
- **Local Softmax NLL Priority Offset (`priority_mode='cumulative_nll'`, `local_offset_only=True`, `beta=0.75`):**
  Given candidate sibling scores $\{s_1, \dots, s_k\}$ with $s_{\max} = \max_i s_i$:
  $$\text{offset}_i = \beta \left(\log \sum_{r=1}^k \exp(s_r - s_{\max}) - (s_i - s_{\max})\right) = -\beta \log \text{softmax}(s)_i \ge 0$$
  Note: `Rel98` outputs **uncalibrated local log-odds ranking scores** converted to bounded non-negative priority penalties (`>= 0`); it does NOT predict calibrated action probabilities and adds no cumulative path bias (`path_nll` unused under `local_offset_only=True`).
- **Failure / Budget Safety:** Any exception, NaN, out-of-domain schema mismatch, or `work_units = k \cdot (|Obj(s)| + 1) > 4096` sets `disabled_reason` and falls back fail-closed to deterministic M0 ordering; states are never deleted or fabricated by `Model 2`.


## C5 & C6. Complexity, Operational Bounds & Formal Guarantees

- **Theoretical vs Operational Complexity:** In worst case without bounds, combinatorial spatial construction search has exponential branching $O(b^d)$ in depth $d$ (with exact rational bit-growth if unguarded). Operational safety relies strictly on hard structural bounds (`max_depth=8`, `max_expanded_states=250`, `max_candidate_operators=600`, `max_frontier_states=600`, `max_coordinate_bits=4096`, `MAX_RADICAND`) — **these operational limits do NOT constitute a polynomial-time complexity proof**.
- **Admissibility & Completeness:** `h_strat` is a heuristic estimate (not proved admissible); Stage-A/B best-first search with depth/state/progress caps (`max_depth=8`, `250` states, `W128`) is explicitly **bounded and incomplete**: exhausting budget (`SEARCH_RESOURCE_LIMIT` / `NO_PLAN_FOUND_WITHIN_BUDGET` / `CONTINUATION_PROGRESS_LIMIT`) does **not** prove mathematical non-existence.
- **Soundness Guarantee (`V(P, G)`):** Every trajectory returned as `GOAL_VERIFIED` satisfies exact algebraic preconditions (`Fraction`/`Radical` + Gram metric) and passes strict uncached L0–L4 node-by-node verification (`replay_cache=None`), guaranteeing mathematical validity within the supported exact geometry domain.
