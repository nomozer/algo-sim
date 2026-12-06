# Formal Problem and Algorithm Specification (CSISV)

- **Campaign:** `construction-strategy-intelligence-scientific-validation`
- **Topic:** *Phương pháp tự động sinh chuỗi bước dựng hình không gian 3D dựa trên lập kế hoạch hướng mục tiêu và kiến trúc Neuro-Symbolic.*
- **Product Mission Boundary:** Axo generates **verified 3D geometric construction sequences** to support student observation, exploration, and spatial reasoning — **never** an automatic math solver serving direct answers or complete algebraic solutions to students.

---

## 1. Scientific Terminology Clarification (Phase A5)

To keep exact alignment between scientific prose and the verified implementation in `backend/app/simulation/construction/`:

1. **System-level Architecture (Neuro-Symbolic):** Full Axo combines neural extraction (`Model 1`, converting Vietnamese geometry problem text/images into grounded symbolic facts), exact symbolic geometry (`Exact Kernel`, `Fraction` + `Radical`), goal-directed symbolic construction planning (`M0`, `DynamicConstructionPlanner`), and learned search guidance (`Model 2`, `PolicyGuide`).
2. **SS2 Sub-system Architecture (Learning-Guided Symbolic Planning):** Within Session 2 (`planner.py`, `prerequisites.py`, `policy.py`), search is a **bounded, goal-directed, dependency-aware best-first forward state-space search** augmented by an **explicit backward prerequisite AND/OR DAG heuristic** (`build_prerequisite_plan_for_goals`) and **learned local priority guidance** (`PolicyGuide`).
3. **Actual Model 2 Candidate (`Rel98`):** Artifact `axo-construction-policy-unified-rel98-candidate.json` (`model_id = axo-amocl-unified_v5_rel98_linear@c2`, `feature_schema = construction-policy-features/5`, SHA-256 `efc30dde...`) has **`architecture.hidden = 0`**: it is a **98-dimensional linear ranking function** $f_\theta(s, a, G) = w^\top \phi_5(s, a, G) + b$ (plus feature standardization `(mean, std)` stored inside the artifact). It does **not** use a neural network and does **not** output normalized action probabilities; rather, `PolicyGuide` maps negative preference scores into bounded priority offsets `offset_i = -beta * score_i` (with `beta = 0.75`, `local_offset_only = True`) gated by `calibrated_adaptive_gate` (`m0_ambiguity_margin = 1.5`). Historical neural policy experiments (e.g., `SGCCI_V6_CompactRel107_MLP16`) were ablated previously and did **not** outperform linear `Rel98`.
4. **Honest Search Bounds & Terminology:** M0 is **not** pure backward chaining, and finite search under `SearchBudget(max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0)` with `stage_b_progress_window = 128` is **neither globally optimal nor complete** outside its bounded horizon. Termination after Plan 1 follows `BEST_FOUND_UNDER_DEFINED_BUDGET`, never false mathematical impossibility.

---

## 2. Formal Problem Formulation (Phase A3)

We formulate verified multi-strategy 3D construction planning as a constrained state-space tuple:

$$\mathcal{M} = (s_0, \mathcal{G}, \mathcal{O}, \mathcal{A}, T, h, f_\theta, \mathcal{V}, C, \Pi_{\text{student}})$$

- **Initial Geometry State $s_0$:** Constructed deterministically by `make_initial_search_state(frame)` from an `InitialGeometryFrame` (sourced from verified `TypedFactNext /2` facts and `ChartMetric`), containing exact points, lines, planes, segments, solids, curved solids, spheres, initial exact relations, pending construction queue (`PendingConstruction`), and a Gram chart metric.
- **Goal Specification $\mathcal{G} = (g_1, \dots, g_m)$:** Tuple of `GoalSpec(goal_kind, operands, ...)` representing construction/witness objectives (e.g., projecting a point onto a plane, constructing a dihedral linear angle, constructing a circumscribed sphere center/radius witness, intersecting solids with cutting planes). Computing the target quantity internally serves solely to verify mathematical equivalence and consistency during construction — never as the student-facing deliverable.
- **Construction Operators $\mathcal{O}$:** $33$ locked V2 operators (`operator_contract_hash_v2 = "be5d09cbf387319c"`) + $2$ opt-in Research V3 operators (`op.circumscribed_sphere_cone`, `op.derive_cone_subsolid_from_section`) = $35$ total specifications (`operators.py`). Each operator specifies typed inputs, geometric preconditions, and an `estimated_cost > 0`.
- **Feasible Action Generator $\mathcal{A}(s, \mathcal{G})$:** `_generate_candidates` returns candidate operator applications paired with resolved input bindings, prioritizing unresolved `pending` DAG obligations first and optionally focusing on a primary unmet goal (while retaining reusable multi-goal prerequisite operators). Action equivalence pruning merges syntactically distinct bindings yielding identical canonical geometry inputs when `enable_action_equivalence_pruning=True`.
- **Exact State Transition $T(s, a) \to s' \cup \{\bot\}$:** `_apply_candidate_step` executes the operator in exact algebraic arithmetic (`Fraction`, canonical quadratic `Radical`, exact Gram vectors). Invalid preconditions raise `VerificationError` and domain overflows raise `RadicalDomainError`, both deterministically pruned; no-op transitions (no new geometry object or relation) return `None`. Valid states update immutable `PlannerSearchState` via lazy Copy-on-Write (`MappingProxyType`, `relations.union`), incrementing `cost` and `depth`.
- **Symbolic Dependency-Aware Heuristic $h(s, \mathcal{G})$:** Built from an explicit acyclic prerequisite AND/OR DAG (`PrerequisitePlan` in `prerequisites.py`) over unmet goals and pending chains, summing unmet unique node lower-bound costs plus discounted pending items minus shared-subgoal credit `0.25 * |shared|`. CSISV Strategy-Aware M0 adds target-resolved object/relation checks and subgoal decompositions for skew lines, line-plane transfer, parallel planes, line angles, and circumscribed spheres.
- **Learned Priority Guidance $f_\theta(a \mid s, \mathcal{G})$:** When active and not skipped by `calibrated_adaptive_gate`, linear model `Rel98` scores sibling candidates `cands`, adding bounded local offset `-beta * f_theta` (`local_offset_only=True`) to `nxt.cost + h(nxt, G)`. Low learned scores never delete valid actions from the frontier.
- **Independent Mathematical Verification $\mathcal{V}(P, \mathcal{G})$:** Every candidate solution reaching all goal witnesses compiles a `ConstructionProofGraph` (`L0` schema/acyclicity + `L1–L3` uncached exact arithmetic & relation replay via `verifier.verify_plan`) plus cross-plan `answer_equivalence` consistency checks.
- **Plan Cost $C(P)$:** Multi-dimensional vector tracking exact step count, operator cost sum, auxiliary object count, search expansions `C_first` / `C_total`, and presentation clutter.
- **Student-Facing Projection $\Pi_{\text{student}}(P)$:** `project_student_facing_construction_bundle` constructs `student-construction-bundle/1`, removing all prohibited target answers, computed non-given quantity readouts, and worked conclusion phrases while retaining verified coordinates/objects needed for 3D interactive rendering and continuous step formation (`L4`), checked by `validate_student_facing_no_answer_leakage`.

---

## 3. Actual Algorithm (15-Step Implemented Flow, Phase A4)

Matching `DynamicConstructionPlanner.plan()` (`planner.py:2937–4324`), `prerequisites.py`, and `presentation_adapter.py`:

1. **Initialize Frame & Guards:** Check `frame.error_code`, missing goal operands (`_goal_missing_operand_reason`), resource guards (`structural` coordinate bit cap + state object cap), and initialize `visited_sigs`, `op_cache`, `goal_op_cache`.
2. **Precondition & Certified Rejection:** Validate initial geometric preconditions (`_goal_invalid_precondition`: coincident/collinear/non-coplanar operands, parallel planes in `distance_planes`, intersecting/coincident lines in `distance_skew_lines`, invalid polygons/solids). Fail closed immediately on invalid frames.
3. **Initialize Heuristic & Frontier:** Instantiate `_state_h` (legacy `_compute_heuristic`, `compute_dependency_aware_heuristic`, `compute_strategy_aware_heuristic`, or `0.0` under `disable_heuristic`), push `(h(s0, G), depth=0, seq, sig0, s0)` onto min-heap `frontier`.
4. **Budget & Stage-B Checks (Loop Guard):** Before popping each node, enforce `REQUEST_TIMEOUT`, `RESOURCE_GUARD`, `GLOBAL_EXPANSION_BUDGET_EXHAUSTED` (`250`), `GLOBAL_OPERATOR_BUDGET_EXHAUSTED` (`600`), then Stage-B continuation limit (`expanded_states - last_plan_exp >= stage_b_progress_window` when `len(collected_solutions) >= 1` and `stage_b_progress_window = 128`).
5. **Pop Best State:** Pop minimum-priority state `cur` from `frontier`; increment `expanded_states`.
6. **Evaluate Goal Satisfaction:** For every `gs in goals`, evaluate exact geometric witness (`evaluate_goal_if_witnessed`). Collect `unmet_goals`.
7. **Goal Completion & Exact Verification:** When `not unmet_goals` and `not cur.pending`, compute `_plan_footprint(pg)` (skipping duplicate footprint verification if `skip_duplicate_plan_verification` holds), build `ConstructionProofGraph` (`graph.py`), and run full exact L0–L3 verification (`verify_plan`).
8. **Stage-A -> Stage-B Transition:** On Plan 1 verification, snapshot `p1_snap` (expansions, ops, timings, policy calls) and record `plan_milestones`. Subsequent goal states up to `max_plans=3` execute under Stage-B continuation tracking.
9. **Generate Feasible Candidates:** On non-terminal states with `cur.depth < cfg.max_depth`, call `_generate_candidates` per active goal, resolve `pending` chains first, optionally focus primary unmet goal while sharing reusable multi-goal prerequisites, and apply `_action_equivalence_key` pruning.
10. **Deterministic Ordering (when unguided):** When `policy_guide is None` and `enable_prerequisite_intelligence`, sort `cands` deterministically by `(pending, shared_multi_goal, op in active_prereq_ops, derived_origin)`.
11. **Learned Guidance Scoring & Gate:** When active (`not post_filter_mode` or after `post_children` passes `min_candidates=2`, non-trivial 1-step check, and `m0_ambiguity_margin=1.5`), score via sparse `Rel98` dot product (`score_candidates_fast`) guarded by `PolicyGuide.max_call_work_units=4096` (or `max_call_ms`).
12. **Execute Exact Operator Step:** For each candidate, run `_apply_candidate_step` (with per-search `op_cache` memoization and CoW state sharing), catching `VerificationError` / `RadicalDomainError` and pruning `None` (no-op) children.
13. **Duplicate State Filtering & Push:** Canonicalize `nxt.canonical_state_signature()`, prune if already visited at `depth <= nxt.depth`, compute `prio = nxt.cost + _state_h(nxt, goals) [+ local_offset]`, and push to `frontier`.
14. **Multi-Plan Strategy Classification:** Deduplicate & classify collected plans via `canonical_method_signature_v2` and `classify_method_equivalence` (folding commutative operator slots and symmetric role colorings) into `IDENTICAL_CORE_METHOD`, `TRIVIAL_REORDERING`, `EQUIVALENT_AUXILIARY_PERMUTATION`, or `GENUINELY_DISTINCT_METHOD`.
15. **Presentation Compilation & Student Projection:** Compile `PresentationStepGraph` + L4 `Scene3D` (`compile_multiplan_scene3d_bundle`, suppressing Class-5 redundant visual lines while preserving all ProofGraph nodes), verify `answer_parity_verified`, and project `student-construction-bundle/1` with zero-leakage validation (`validate_student_facing_no_answer_leakage`).

---

## 4. Complexity Discussion (Phase I3)

- **Worst-Case Unbounded Search:** Exponential in depth, $O(\sum_{d=0}^{D_{\max}} b^d)$, where branching factor $b$ grows with combinatorially available points/lines/planes.
- **Effective Bounded Complexity:** Hard structural & work bounds enforce strict worst-case polynomial caps per request: $E \le 250$ expanded states, $C \le 600$ operator evaluations, object count and bit-length bounds via `resource_guard="structural"`, and linear scoring $O(|\mathcal{C}(s)| \cdot K_{\text{active}})$ capped at `4096` work units per call (`max_observed = 246` on dev-185). Empirical scaling across Polyhedral/Curved/Multi-goal corpora is near-constant per state for `CoW` copies ($O(1)$ unchanged dict sharing) and $O(|V_{\text{dag}}| + |E_{\text{dag}}|)$ per heuristic evaluation.
