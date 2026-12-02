# Multi-Step Neuro-Symbolic Construction Intelligence: Method, Representation, Learning, and Empirical Evaluation

**Supporting Paper:** *Automatic Generation of 3D Geometric Construction Sequences Using Goal-Directed Neuro-Symbolic Planning*  
**Vietnamese Title:** *Phương pháp tự động sinh chuỗi bước dựng hình không gian 3D dựa trên lập kế hoạch hướng mục tiêu và kiến trúc Neuro-Symbolic*  
**Campaign / Run ID:** `learnable-multi-step-construction-intelligence`  
**Artifact Checksums Preserved:** Shipped Default `V5` (`bd190eae...`) & Prior Candidate `V6` (`28baddba...`) untouched; Research Candidate `axo-construction-policy-ms@1-candidate` (`e0c2a816fc2bcbbb6a20d38ddd2d30634bcf53dc6c15bdd665b608426d4db294`, `9,862` bytes).

---

## 1. Architecture Separation: Exact Symbolic Authority vs. Learnable Guidance

Axo strictly separates **mathematical authority** from **search guidance**:

$$
\text{Initial Frame }(F, G) \xrightarrow{\text{Goal-Directed Symbolic Rules}} \mathcal{A}_{\text{valid}}(s, G) \xrightarrow{T(s,a)} s' \xrightarrow{\text{Exact Kernel + } L_0\text{--}L_4} \text{Verified ProofGraph + Scene3D}
$$

- **Symbolic Planner & Exact Kernel (`dynamic-construction-planner/2`, `33` Operators, `29` Implemented Goals):** Deterministically identifies missing goal prerequisites (`unmet_goals`), enumerates symbolically valid operators & operand bindings $\mathcal{A}_{\text{valid}}(s, G)$ obeying pre-conditions, executes transitions in exact rational (`Fraction`) / quadratic radical (`Radical`) / Gram metric (`M.Metric`) arithmetic, and certifies every terminal closure via transitive backward-closure replay (`L0–L4`).
- **Learnable Policy Model 2 (`\pi_\theta`):** Operates strictly as a priority offset inside `heapq` best-first search:
  $$\text{priority}(s') = \text{cost}(s') + h_{\text{sym}}(s', G) + \beta \cdot \bigl(-\log \text{softmax}_a\, s_\theta(s, G, a)\bigr)$$
  **Guarantees:** Policy scores are never mathematical proofs, never bypass preconditions, never hard-prune valid actions, never synthesize operators per problem, and fail closed deterministically to $M_0$ on any domain/schema/checksum/timeout fault.

---

## 2. Long-Horizon Decision Formulation & Censored Counterfactual Supervision (`Phase C & D`)

Let $s$ be the current construction state, $U(s, G)$ the unmet goal set, and $a \in \mathcal{A}_{\text{valid}}(s, G)$. Evaluating true downstream action value requires rolling out symbolic continuations $T(s, a) \rightsquigarrow \text{terminal}$ under fixed compatible search budgets (`max_expansions=64, max_cand_ops=220, max_depth=7`):

$$\text{primary\_obj}(s, a) = \text{rem\_ops} + 0.35\,\Delta\text{aux} + 0.02\,\text{rem\_expansions} - 0.25\,\text{shared\_aux\_reuse}$$

We enforce **9-class censored supervision** (`BUDGET_EXHAUSTED_CONTINUATION` isolated: `0` budget-exhausted rollouts labeled negative) and label every best-found cost strictly as **`BEST_FOUND_UNDER_DEFINED_BUDGET`** (never global optimality). On `ms_dev` (`123` problems), hardening mined **`109` rankable decision groups** (`76` multi-goal), surfacing **`32` `M0`-suboptimal states** (`M0 Top-1 = 0.7064`, eliminating the historical `eval_v6` `1.0` ceiling effect), and extracting **`313` preference pairs** (`232` `VERIFIED_COST_DOMINANCE`, `79` `CENSORED_EFFORT_BOUND_DOMINANCE`, `2` `VERIFIED_VS_PROVEN_DEAD_END`) with `1.0` ranking agreement across primary, balanced, and search-effort sensitivity weights.

---

## 3. Dependency-Aware & Gram-Invariant Compact Representation (`construction-policy-features/3`)

We extend `V2` (`133d`) with 8 strictly pre-execution **G5 long-horizon features** (`141d` full):
1. `v3_cand_enables_unmet_goal_prereq` — whether `spec.derived_relationships` unlocks an unsatisfied relation in `V2_GOAL_REL_CONTRACTS`.
2. `v3_seg_gram_right_angle_subtended_frac` — fraction of other `GIVEN_OBJECT` vertices $W \notin \{A,B\}$ satisfying $M.\text{dot}(W - A, W - B) = 0$ under exact Gram metric $M$.
3. `v3_seg_midpoint_on_aux_line` — exact incidence check $MS.\text{distance\_sq\_point\_line}(\frac{A+B}{2}, \ell) = 0$ on auxiliary axis/lines.
4. `v3_shared_unmet_goal_prereq_score` — fraction of unmet goals whose contracts/operands overlap this candidate's inputs or derived relations.
5. `v3_reuses_verified_perp_or_parallel` — whether candidate binds existing perpendicular/parallel witnesses.
6. `v3_cand_redundant_with_state` — whether derived relation is already satisfied on input keys without resolving a pending goal.
7. `v3_unmet_prereq_gap_norm` — mean normalized deficit across `V2_GOAL_REL_CONTRACTS` of unmet goals.
8. `v3_cand_multi_goal_bridge` — multi-goal bridge indicator combining shared hits across unmet goals with given-object grounding.

**Exact Invariance & Collision Closure:**
- Verified max numerical discrepancy `< 1e-12` (`6.66e-16` full, `2.22e-16` compact) between dense extraction and sparse fused scoring, and `0.0` discrepancy across vertex renaming, coordinate translation, orthogonal rotation, and non-orthogonal Gram metric shear (`G' = A^T G A`).
- On `VC57` historical collisions, `V3_G5` reduces outcome-conflicting pairs **`13 (V1) -> 2 (V2) -> 0 (V3)`**, lifting the Bayes Top-1 ceiling to **`1.0000`**.
- **Principled Compression (`141 -> 83` dims, `< 130`):** Retaining hierarchical operator-category priors (`cat=*`) while dropping strictly zero-variance features on `ms_dev` cuts feature dimensionality by **`41.1%`** (`83` vs `141`) while matching full `141d` **5-fold family-grouped OOF Hard Top-1 = `0.9688` (`31/32`)** and outperforming `V3_Compact_MLP16` (`0.8750`).

| Representation / Architecture | Dim | `VC57` Outcome Conflicts | `VC57` Bayes Top-1 | `ms_dev` 5-Fold OOF Overall Top-1 | `ms_dev` 5-Fold OOF Hard Top-1 (`32` groups) |
|---|---:|---:|---:|---:|---:|
| `M0_ListOrder` | — | — | — | `0.7064` | `0.0000` |
| `V1_86d_Linear` | `86` | `13` | `0.9211` | `0.9358` | `0.7812` |
| `V2_Base_104d_Linear` | `104` | `13` | `0.9211` | `0.9358` | `0.7812` |
| `V2_Compact_130d_Linear` | `130` | `2` | `0.9825` | `0.9450` | `0.8125` |
| `V2_Full_133d_Linear` | `133` | `2` | `0.9825` | `0.9541` | `0.8438` |
| **`V3_Compact_Linear`** | **`83`** | **`0`** | **`1.0000`** | **`0.9908`** | **`0.9688` (`31/32`)** |
| `V3_Full_141d_Linear` | `141` | `0` | `1.0000` | `0.9908` | `0.9688` (`31/32`) |
| `V3_Compact_MLP16` | `83` | `0` | `1.0000` | `0.9725` | `0.8750` |

---

## 4. Controlled Learning & Adaptive Search Optimizations

1. **Downstream Supervision & Data-Matched Correction (`Phase F2`):** Pairwise counterfactual ranking (`L3 = 0.9688` OOF Hard Top-1) outperforms both pure binary imitation (`L1 = 0.9375`) and unscaled scalar cost regression (`L2 = 0.4062`). Under a strict pair-count-matched control on `ms_dev`, `L5_Counterfactual_Plus_VerifiedCorrection` (`0.9375`) tied `L4_DataMatched_Control` (`0.9375`), yielding an honest verdict of `NO_ISOLATED_CORRECTION_GAIN_OVER_DATA_MATCHED_CONTROL`.
2. **Per-Search Cached Fast Scoring + Adaptive Multi-Step Gate (`Phase G4–G6`):**
   - `PolicyGuide` isolates `_state_topo_cache` and `_goal_target_cache` per search without mutating shared `ConstructionPolicy` weights (`0` cross-request state).
   - `multistep_adaptive_gate=True` skips scoring on immediate 1-step goal completions (`immediate_1step_goal_solved`) and high-confidence single-goal M0 gaps (`m0_clear_winner`), engaging guidance only on ambiguous multi-binding / multi-goal branching states.
   - Across 5 interleaved rounds on **`ms_final_eval (105)`**, this cut policy calls from `292` (`Adaptive_V5`) / `109` (`MS_V1_Ungated`) down to **`36`** (`-87.7%` vs V5), cutting Full p95 from `303.759 ms` (ungated) / `276.629 ms` (`Adaptive_V5`) / `281.774 ms` (`Adaptive_V6`) to **`273.209 ms`** (`104/105` solved vs `M0` `103/105`, `+1` multi-goal solve on `ms_final_eval_MG_F14_regular_hex_prism_001`).

---

## 5. Research Questions Synthesis (`§16 RQ1–RQ7`)

1. **How does Planner determine prerequisites & generate candidates?** Goal contracts (`_goal_specs` + pending dependencies) filter valid symbol rules and typed views without static solution templates.
2. **How are sequences composed?** Best-first search expands valid primitive operators (`33` specs) accumulating objects/relations in `PlannerSearchState` until `evaluate_goal_if_witnessed` succeeds across all goals and `L0–L4` replays deterministically.
3. **Where does Model 2 help?** At ambiguous / multi-binding / multi-goal branching states where M0 list-order picks suboptimal or budget-exhausting branches (`ms_dev` `+2`, `ms_final_eval` `+1` solved over M0; `99.08%` offline Top-1 on `ms_dev`).
4. **Does downstream counterfactual value help over imitation / scalar regression?** Margin-weighted counterfactual pairwise ranking (`L3: 0.9688` OOF Hard) outperformed binary imitation (`L1: 0.9375`) and unscaled scalar regression (`L2: 0.4062`); however, verified correction did not isolate an independent lift beyond the data-matched control (`L4 == L5 = 0.9375`).
5. **Generalization to unseen families (`ms_structural_holdout`, `36`):** Solves `35/36` across unseen oblique prisms (`F25`, `F26`), centroid-height pyramids (`F27`), and H1/H2/H3 holdouts, reducing unseen expansions by `76` vs `Adaptive_V6` (`597` vs `673`), while remaining slightly above `V5` (`578`) and `M0` (`566`) in closed-loop expansions (`+5.35%` p95 vs V5).
6. **Learned vs. symbolic contribution:** Table A vs Table B control shows the `+1` coverage gain on `ms_final_eval_MG_F14_regular_hex_prism_001` (`+2` on `ms_dev` `F8`) comes from learned V3 policy ordering, not deterministic `enable_multigoal_prereq_sharing`.
7. **Is guidance overhead justified?** With fused `83d` extraction + per-search caching + `multistep_adaptive_gate`, overhead drops to `28.96 ms` across 105 problems (`~0.28 ms`/problem), achieving full runtime parity/superiority vs V5 (`-1.24%` eval, `-9.51%` S2_48, `-0.40%` P75, `-0.03%` D144; Peak RSS `~90 MB`). However, because closed-loop search expansions on `ms_hard_diagnostic` did not reach the preregistered `-10%` threshold, **`Arm_C_Runtime_Adaptive_V5` remains the default production runtime** while `Adaptive_MS_V1` advances as `SELECTIVE_ADOPTION_CANDIDATE`.
