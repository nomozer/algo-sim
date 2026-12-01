# Search Optimization Soundness Report (P0, P1)

- **Branch:** `feat/geometry-capability-expansion`
- **Baseline Wave 2 Commit:** `acd618e49d5716d09f6ee7d27be48af5035d73b0`
- **Run ID:** `session2-final-evidence-reconciliation`
- **Authoritative Benchmark:** [`REPRODUCIBLE_SEARCH_ABLATION.json`](REPRODUCIBLE_SEARCH_ABLATION.json)

---

## 1. Ablation Evidence Reconciliation (P0)

Two distinct runs during Wave 2 (`geometry-construction-soundness-maturation`) produced conflicting numbers on the same commit:
- **Wave 2 `FINAL_MASTER_REPORT.md` table:** Legacy `6205.067 ms` (`455` exp, `41` plans), M0 `757.313 ms` (`456`, `42`), M5 `679.615 ms` (`456`, `42`), Optimized S2 `479.670 ms` (`234`, `42`).
- **Wave 2 `DETERMINISTIC_PLANNER_ABLATION.json`:** Legacy `6762.458 ms` (`383` exp, `40` plans), M0 `1148.120 ms` (`456`, `42`), M5 `858.403 ms` (`456`, `42`), Optimized S2 `511.522 ms` (`234`, `42`).

**Root cause confirmed empirically:** The Legacy baseline arm (`resource_guard="tracemalloc"`, `{}`) on Wave 1 case `S1-01` operates directly on the `max_wall_clock_ms = 2000.0 ms` wall-clock cutoff (measured at `2020.029 ms` in our uncontended median round). When Run 2 executed alongside background pytest CPU load, `legacy` crossed `2000.0 ms` earlier during Plan 2 search on `S1-01`, aborting early at `40` plans (`383` expansions) and overwriting `DETERMINISTIC_PLANNER_ABLATION.json` while prose tables kept Run 1 figures.

### Reproducible Uncontended Rotated Results (1 Warm-Up + Rotated Rounds)

| Corpus | `legacy` | `optimized` (Current Default) | `optimized-o1` | `optimized-s2` | `s2` vs Default | `s2` vs Legacy |
|---|---:|---:|---:|---:|---:|---:|
| Wave-1 26 cases (5 rounds, `advisor=None`) | `6183.470 ms` (`40` plans, wall-clock jitter) | `1036.629 ms` (`456` exp, `42` plans) | `841.131 ms` | `520.364 ms` (`234` exp, `42` plans) | **1.99x** | **11.88x** |
| Full 96 cases (3 rounds, `advisor=None`) | `17842.589 ms` | `3321.760 ms` (`1255` exp, `129` plans) | `2268.975 ms` | `1730.364 ms` (`807` exp, `129` plans) | **1.92x** | **10.31x** |

All structural-guard arms (`optimized`, `optimized-o1`, `optimized-s2`) exhibited **100% deterministic expansion counts, candidate op counts, and plan counts across all rotated rounds**, whereas `legacy` failed cross-round determinism due to `tracemalloc` overhead hitting `2000 ms` on `S1-01`.

**Experiment B (Advisor Isolation, 3 rotated rounds):** On 96 cases with `optimized-s2`, total median search time was `1954.760 ms` (`advisor=None`), `1970.155 ms` (`DeterministicStrategyAdvisor`), and `2104.118 ms` (`PedagogicalFeatureRankerAdvisor`) with identical `807` expansions and `129` verified plans across all three advisor modes.

---

## 2. State Signature Cache & Deep Immutability Hardening (P1.1)

Wave 2 introduced `_sig_cache: list[str] = field(default_factory=list)` inside `PlannerSearchState` (`backend/app/simulation/construction/state.py`), leaving two latent hazards:
1. Mapping attributes (`objects`, `key_to_ids`, `last_node_by_object`, `relation_node_ids`, `label_aliases`) were typed as mutable `dict`s.
2. Omitting `init=False` on `_sig_cache` meant any `dataclasses.replace(state, ...)` copy inherited the parent's list reference by alias, potentially returning a stale parent signature.

**Hardening applied in `state.py` & `objects.py`:**
- Wrapped all five dictionary attributes in `types.MappingProxyType` inside `PlannerSearchState.__post_init__`, enforcing runtime immutability (`TypeError` on external mutation).
- Updated `objects.py` (`serialize_exact_value` and `_json_safe`) to accept `collections.abc.Mapping` so frozen `MappingProxyType` metadata (such as `label_aliases`) serializes cleanly in `ConstructionProofGraph.to_dict()`.
- Replaced `_sig_cache: list[str]` with `_sig_cache: str | None = field(default=None, init=False, repr=False, compare=False, hash=False)` and added `recompute_state_signature()`.
- Regression-tested in [`test_session2_final_reconciliation.py`](../../../../../backend/tests/geometry/test_session2_final_reconciliation.py) across `dataclasses.replace` mutations on `relations`, `objects`, and `label_aliases`.

---

## 3. Pruning Soundness & Edge-Pair Completeness (P1.2)

Audit of `prune_redundant_root_actions=True` and `edge_pairs[:3]` in `backend/app/simulation/construction/planner.py` identified two completeness hazards now fixed:
1. **Root-projection pruning scope:** Previously skipped any `op.project_point_to_plane` / `op.project_point_to_line` whose inputs existed in `init_state.objects` after any `AUXILIARY_CONSTRUCTION`. That risked breaking:
   - Multi-goal queries (`len(goals) >= 2`), where Goal 2 starts at `depth >= 1` after Goal 1's auxiliary step.
   - Deferred single-goal projections unlocked at `depth >= 1` (after derived meet/midpoint relations).
   - **Fix:** Track exact root projection keys `(goal_kind, operator_id, tuple(sorted(inputs.items())))` emitted at `cur.depth == 0`, gate `prune_root_after_aux` with `len(goals) == 1`, and only skip projections present in `root_projection_keys`.
2. **4th-edge circumsphere truncation (`edge_pairs[:3]`):** For quadrilateral-base pyramids `S.ABCD`, `(S, D)` was the 4th edge and was truncated BEFORE checking `_edge_stage(tid, bid)`. If `M` was a given midpoint on `SD`, `(S, D)` could be ignored in favor of `(S, A..C)`.
   - **Fix:** Compute `_edge_stage(tid, bid)` across all `edge_pairs`, pass cached `pts=pts`, and stably sort by `(-aux_progress, -int(mid_id is not None), -int(eln_id is not None))` prior to `[:3]`.
   - **Explicit remaining boundary:** When `>= 4` lateral edges exist and *none* have prior auxiliary progress, pre-given midpoints, or pre-given edge lines, candidate enumeration still caps at the first `3` sorted edges to prevent cubic frontier blow-up on hexagonal/polygonal prisms.

### 96-Case Per-Case Equivalence Audit (`optimized-s2` vs `optimized` Default)

- `zero_lost_valid_plans_vs_default`: **`true`** (`129` plans vs `129` plans across all `79` positive cases; `0` lost answers).
- `zero_false_refusal_increase`: **`true`** (`0` positive regressions).
- `zero_wrong_served_negatives`: **`true`** (`17/17` negatives refused).
- **8 Node-ID Ordering Diffs Observed:** In `S1-01`, `S1-02`, `DEV-01`, `DEV-02`, `DEV-03`, `EV-01`, `EV-02`, and `EV-04`, exact answers and `plan_lineages` match 100% identically (`def == s2`), while Plan 2's `proof_graph_sha256` differs only in the `cand_idx` suffix embedded in derived node IDs (`n_step_4_1_...` vs `n_step_4_0_...`) after pruning a redundant root projection sibling.

**Honest Generalization Disclaimer:** These results establish zero plan loss across the audited 96-case internal benchmark under bounded search (`max_depth=5, max_expanded_states=120, max_candidate_operators=600, max_wall_clock_ms=2000.0`). They do not claim universal completeness across unbounded geometric configurations.

**Promotion Posture:** `OPTIMIZED_S2_DEFAULT_PROMOTION_READINESS = READY_FOR_INTEGRATION_REVIEW_NOT_SELF_PROMOTED` (`DEFAULT_SEARCH_ENGINE` remains `"optimized"`).
