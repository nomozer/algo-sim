# -*- coding: utf-8 -*-
"""SRFRA Cycle 1 (Phases B & C): Scientific Method Freeze Manifest, Live Effective-Config Receipt & Formal Specification."""
from __future__ import annotations

from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import sys
from types import MappingProxyType
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import srfra_common as S  # noqa: E402
from app.simulation.construction import (  # noqa: E402
    operators as OP,
    planner as PL,
    policy as P,
    presentation_adapter as PA,
    prerequisites as PR,
    state as ST,
    verifier as VR,
)
from app.simulation.geometry import exact as E, metric as M, radical as RD, section as SEC  # noqa: E402


def _source_hashes() -> dict[str, str]:
    files = sorted(
        list((S.BACKEND_DIR / "app/simulation/construction").glob("*.py"))
        + list((S.BACKEND_DIR / "app/simulation/geometry").glob("*.py"))
        + [S.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH, S.BACKEND_DIR / "cache_identity.lock.json"]
    )
    out = {}
    for p in files:
        if p.is_file():
            out[p.relative_to(S.REPO_ROOT).as_posix()] = S.sha256_file(p)
    return out


def _live_effective_config_receipt() -> dict[str, Any]:
    m = M.Metric(
        g=(
            (Fraction(1), Fraction(0), Fraction(0)),
            (Fraction(0), Fraction(1), Fraction(0)),
            (Fraction(0), Fraction(0), Fraction(1)),
        )
    )
    pts = {
        "S": E.Vec3(Fraction(0), Fraction(0), Fraction(12)),
        "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
        "B": E.Vec3(Fraction(5), Fraction(0), Fraction(0)),
        "C": E.Vec3(Fraction(5), Fraction(7), Fraction(0)),
        "D": E.Vec3(Fraction(0), Fraction(7), Fraction(0)),
    }
    poly = SEC.Polyhedron(
        vertices=(pts["S"], pts["A"], pts["B"], pts["C"], pts["D"]),
        faces=((1, 2, 3, 4), (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)),
    )
    # Multi-goal case forces Stage-A + Stage-B multiplan + Model 2 calibrated gate engagement
    fr = ST.InitialGeometryFrame(
        case_id="SRFRA_EFFECTIVE_CONFIG_PROBE",
        problem_text="Chóp S.ABCD đáy chữ nhật AB=5a, BC=7a, SA=12a vuông đáy; tính d(A,(SBC)) và góc ((SBC),(ABC)).",
        length_unit="a",
        chart_metric=m,
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points=pts,
        lines={},
        segments={},
        planes={},
        polyhedron=poly,
        given_relations=(),
        source_fact_refs={},
        pending_constructions=(),
    )
    gs = (
        OP.GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),
        OP.GoalSpec("angle_plane_plane", {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}, "a"),
    )
    init_st = ST.make_initial_search_state(fr)
    cow_verified = (
        isinstance(init_st.objects, MappingProxyType)
        and isinstance(init_st.key_to_ids, MappingProxyType)
        and isinstance(init_st.last_node_by_object, MappingProxyType)
        and isinstance(init_st.relation_node_ids, MappingProxyType)
        and isinstance(init_st.label_aliases, MappingProxyType)
    )

    pl = PL.DynamicConstructionPlanner(mode="v2")
    gf = S.guide_factory(S.REL98_PROFILE)
    guide = gf(fr, gs, m)
    for k, v in S.WORK_UNITS_DEFAULT.items():
        setattr(guide, k, v)
    bd = PL.SearchBudget(
        max_plans=3,
        **S.BUDGET_COMMON,
        **P.SEARCH_ENGINES[S.CPSEQ_ENGINE],
    )
    res = pl.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=guide)
    pol_tel = dict(guide.telemetry())

    PA._BUNDLE_SCENE_CACHE.clear()
    bundle = PA.compile_multiplan_scene3d_bundle(fr, res.plans)
    safe = PA.project_student_facing_construction_bundle(bundle)

    # Check raw policy_guide_from_env defaults vs research override (J2 plumbing check)
    import os
    old_prof = os.environ.get("AXO_MODEL2_POLICY_PROFILE")
    try:
        os.environ["AXO_MODEL2_POLICY_PROFILE"] = S.REL98_PROFILE
        env_guide, env_reason = P.policy_guide_from_env()
        env_timeout_default = env_guide.timeout_mode if env_guide else None
        env_wu_default = env_guide.max_call_work_units if env_guide else None
    finally:
        if old_prof is None:
            os.environ.pop("AXO_MODEL2_POLICY_PROFILE", None)
        else:
            os.environ["AXO_MODEL2_POLICY_PROFILE"] = old_prof

    return {
        "probe_case_id": fr.case_id,
        "status": res.status,
        "plans_count": len(res.plans),
        "cow_mapping_proxy_verified": cow_verified,
        "search_budget_effective": {
            "search_engine_name": S.CPSEQ_ENGINE,
            "enable_strategy_aware_prereq_heuristic": bd.enable_strategy_aware_prereq_heuristic,
            "enable_fast_target_resolution": bd.enable_fast_target_resolution,
            "enable_fast_strategy_heuristic": bd.enable_fast_strategy_heuristic,
            "enable_multigoal_prereq_sharing": bd.enable_multigoal_prereq_sharing,
            "preserve_multigoal_focus_across_plans": bd.preserve_multigoal_focus_across_plans,
            "enable_lazy_pending_closure": bd.enable_lazy_pending_closure,
            "enable_certified_early_rejection": bd.enable_certified_early_rejection,
            "enable_partial_order_reduction": bd.enable_partial_order_reduction,
            "reuse_verified_proof_fragments": bd.reuse_verified_proof_fragments,
            "stage_b_progress_window": bd.stage_b_progress_window,
            "max_depth": bd.max_depth,
            "max_expanded_states": bd.max_expanded_states,
            "max_candidate_operators": bd.max_candidate_operators,
            "max_wall_clock_ms": bd.max_wall_clock_ms,
        },
        "planner_telemetry_effective": {
            "expanded_states": res.telemetry.get("expanded_states"),
            "first_plan_expanded_states": res.telemetry.get("first_plan_expanded_states"),
            "candidate_operators_evaluated": res.telemetry.get("candidate_operators_evaluated"),
            "stop_reason": res.telemetry.get("stop_reason"),
            "partial_order_pruned_present": "partial_order_pruned" in res.telemetry,
        },
        "policy_guide_telemetry_effective": {
            "model_id": pol_tel.get("model_id"),
            "beta": pol_tel.get("beta"),
            "local_offset_only": pol_tel.get("local_offset_only"),
            "priority_mode": pol_tel.get("priority_mode"),
            "calibrated_adaptive_gate": pol_tel.get("calibrated_adaptive_gate"),
            "m0_ambiguity_margin": pol_tel.get("m0_ambiguity_margin"),
            "fast_linear_scoring": pol_tel.get("fast_linear_scoring"),
            "timeout_mode": pol_tel.get("timeout_mode"),
            "max_call_work_units": pol_tel.get("max_call_work_units"),
            "calls": pol_tel.get("calls"),
            "skipped_calls": pol_tel.get("skipped_calls"),
        },
        "student_projection_effective": {
            "student_projection_version": safe.get("student_projection_version"),
            "audience": safe.get("audience"),
            "bundle_multiplan_valid": bundle.get("multiplan_validation", {}).get("valid"),
        },
        "env_plumbing_audit_j2": {
            "policy_guide_from_env_reason": env_reason,
            "policy_guide_from_env_default_timeout_mode": env_timeout_default,
            "policy_guide_from_env_default_max_call_work_units": env_wu_default,
            "plumbing_note": (
                "MODEL2_POLICY_PROFILES['unified_rel98_consolidated'] and policy_guide_from_env() currently leave "
                "timeout_mode at PolicyGuide's default 'wall_clock'; CPSEQ research harness injects work_units=4096 via guide_overrides. "
                "Coordinated Stage II integration must decide whether to explicitly plumb timeout_mode='work_units' for integrated Rel98."
            ),
        },
    }


def _build_formal_spec_md(manifest: dict[str, Any]) -> str:
    op_n = manifest["contracts"]["operators_v2_public_count"]
    op_v3 = manifest["contracts"]["operators_research_v3_count"]
    gk_n = manifest["contracts"]["goal_kinds_v2_public_count"]
    gk_v3 = manifest["contracts"]["goal_kinds_research_v3_count"]
    rel98 = manifest["model2_frozen_specification"]
    lines = [
        "# Formal Construction Planning Method & Mathematical Specification (`CPSEQ / SRFRA`)\n",
        f"- **Exact Frozen Source Subject:** `{manifest['source_identity']['exact_evaluated_subject']}` (`backend/app` tree == `{manifest['source_identity']['backend_app_tree_hash']}`)\n",
        f"- **Selected Configuration:** `B7b_CPSEQ_Rel98` (`{S.CPSEQ_ENGINE}` + `{S.REL98_PROFILE}`, Rel98 SHA-256 `{rel98['artifact_sha256']}`)\n",
        "\n## C1. Formal Problem Definition (3D Verified Educational Construction Planning)\n",
        "Given verified initial geometric premises and goal specifications `(s_0, G)`, the objective of **Learning-Guided Symbolic Construction Planning (`SS2`)** is to synthesize and formally verify up to `K_max = 3` structurally distinct construction trajectories `P_1, ..., P_k` that reach mathematically verified states satisfying all goals `G` and map deterministically to interactive 3D student-safe exploration bundles (`student-construction-bundle/1`), **without exposing final numerical answers or solution formulas to students**.\n\n"
        "Formally, a problem instance is a tuple $\\mathcal{I} = (\\mathcal{U}_0, \\Sigma_g, s_0, G, \\mathcal{O}, \\mathcal{B})$:\n"
        f"- **Gram Metric Tensor** $\\Sigma_g \\in \\mathbb{{Q}}^{{3\\times 3}}$ (`Fraction` exact inner product allowing arbitrary non-orthogonal charts).\n"
        f"- **Exact Geometric Universe** $\\mathcal{{U}}(s)$: finite typed dictionary of exact points $\\mathbb{{E}}^3$, lines, segments, planes, circles, spheres, polyhedra, and curved solids with coordinates in the exact closed scalar domain `Fraction` / `Radical` (`MAX_RADICAND = {manifest['exact_kernel']['max_radicand']}`, bounded exponents).\n"
        f"- **Geometric State** $s = (\\text{{V}}, \\text{{Obj}}, \\text{{Key}}, \\text{{Rel}}, \\text{{Pend}}, \\text{{Nodes}}, \\text{{Cost}}, \\text{{Depth}})$ stored with Copy-on-Write (`MappingProxyType` across `objects`, `key_to_ids`, `last_node_by_object`, `relation_node_ids`, `label_aliases`).\n"
        f"- **Goal Set** $G = (g_1, \\dots, g_m)$, with $g_i = (\\text{{kind}}_i, \\text{{operands}}_i, \\text{{unit}}_i)$ over `{gk_n}` V2 goal kinds (+ `{gk_v3}` V3 research kinds; total `{gk_n + gk_v3}` distinct kinds excluding unsupported sentinels).\n"
        f"- **Operator Set** $\\mathcal{{O}}$ (`{op_n}` V2 public + `{op_v3}` V3 research operators): each $o \\in \\mathcal{{O}}$ maps a state and bound object tuples to applicable candidate action $a = (o, \\text{{args}}, \\text{{params}}, \\Delta c)$ when exact symbolic preconditions `Pre(s, a)` hold.\n"
        "- **Transition** $T(s, a) \\to s' \\cup \\{\\bot\\}$ executes exact geometry in `Exact Kernel`, appends verified `ConstructionNode`(s) with causal dependencies, clears any resolved `PendingConstruction` items, increments `cost` and `depth`, and rejects degenerate or exact-domain-exceeding states ($\\bot$).\n"
        "- **Construction Sequence & Verification** $P = (a_1, \\dots, a_L)$ reaches goal state $s_L$ where `pending(s_L) == empty`, deferred pending checks pass, and every $g_i \\in G$ evaluates identically under exact kernel inspection; uncached strict verification `V(P, G) = L0..L4` replays every node in $P$ with `replay_cache=None`.\n"
        "- **Presentation Mapping** $\\Pi: \\text{ProofGraph} \\to (\\text{PresentationGraph}, \\text{Scene3D}) \\to \\text{student-construction-bundle/1}$ strips answer tokens, proof formulas, and hidden internal witnesses.\n",
        "\n## C2. Target-Resolved Strategy-Aware Prerequisite Planning (`prerequisites.py`)\n",
        "Distinguishing implementation from abstract AND/OR theory (`C2`):\n"
        "- At root initialization (`O2: compile_strategy_goal_context`), target object references (points, lines, planes, solids, curved anchors) are extracted once per goal.\n"
        "- At state $s$, `O1: ExactTargetKeyCache` resolves exact geometric signatures (`point3`, normalized `line3` direction+moment, normalized `plane3` normal+offset) in amortized $O(1)$ dictionary lookups via `state.key_to_ids` instead of repeated linear scans and plane evaluations.\n"
        "- `build_strategy_aware_prerequisite_plan(state, unmet_goals, for_heuristic_only=True)` constructs an acyclic (`validate_dependency_acyclicity`) prerequisite DAG containing `satisfied` vs `unmet` subgoal nodes tied to specific target objects, enumerating `alternative_branches` (`OR` theorem paths, e.g. `direct_projection_or_formula` vs `two_intersecting_lines_perp_plane`) and counting `shared_subgoal_keys` across goals plus `PendingConstruction` dependency chains.\n"
        "- `compute_strategy_aware_heuristic_fast(state, goals, ctx)` aggregates unmet prerequisite depth, unmet-goal count, remaining pending chain count, and shared multi-goal discounts into the deterministic `M0` scalar heuristic $h_{\\text{strat}}(s, G) \\ge 0$.\n",
        "\n## C3. Exact Execution Order of M0 Search (`DynamicConstructionPlanner.plan`, `planner.py:2973–4260`)\n",
        "Verified directly against `planner.py`:\n"
        "1. **Validate inputs & initial state** (`_build_initial_state`, extract geometric relations and root pending constructions; fail closed on missing/contradictory premises).\n"
        "2. **Check trivial / 0-step goal satisfaction** or certified early rejection (when `enable_certified_early_rejection=True` and goal provably unconstructible).\n"
        "3. **Compile O2 goal context** (`compile_strategy_goal_context(goals)`) and per-request **O1 `ExactTargetKeyCache`** + exact `op_cache` + `ver_cache`.\n"
        "4. **Initialize min-heap `frontier`** ordered by `(priority, depth, seq, state_sig, state)` starting from $(h(s_0, G), 0, 0, \\sigma_0, s_0)$.\n"
        "5. **Loop while `frontier` non-empty** (`planner.py:3322`):\n"
        "   - **Top-of-loop cooperative resource checks (`planner.py:3325–3375`)**: wall-clock deadline (`SEARCH_TIMEOUT`), structural guard (`max_frontier_states=600`, `max_state_objects=256`, `max_coordinate_bits=4096`), global budget (`expanded_states >= 250` or `candidate_ops_evaluated >= 600`), Stage-B switch/disable checks, and **Stage-B progress window (`planner.py:3442`: stop as `CONTINUATION_PROGRESS_LIMIT` if `expanded_states - last_plan_expanded_states >= 128` while `len(collected_solutions) >= 1`)**.\n"
        "   - Pop minimum-priority state `cur`; increment `expanded_states`.\n"
        "   - Evaluate all goals `goal_evals` against `cur` (using O1 target resolution); collect `unmet_goals` (`planner.py:3510`).\n"
        "   - **If `not cur.pending` and all goals evaluated**: verify deferred pending consistency, materialize `ProofGraph`, check duplicate substantive footprint, run exact verification `verify_full_proof_and_scene` (`strict_node_replay=True`), project `PresentationGraph`, store solution snapshot, and stop with `MAX_PLANS_REACHED` when `len(collected_solutions) >= max_plans` (`3`). **Else**:\n"
        "   - Generate applicable actions `cands` (`_generate_candidates` with goal-focused multi-goal sibling ordering & action-equivalence pruning; `enable_partial_order_reduction=False`).\n"
        "   - Compute `for` each candidate `cand`: deterministic priority $p_{\\text{M0}}(s, c) = \\text{cost}' + h_{\\text{strat}}(s', G) + \\varepsilon_{\\text{multigoal}}$.\n"
        "   - **Stage-A / Post-filter Model 2 Gate (`planner.py:4145–4239`)**: when `active_guide` is active (`goal_scoped_first_plan_only=True`: active in Stage A for single-goal, also eligible in Stage B for multi-goal unless switched on stall `>= 36`), evaluate `calibrated_adaptive_gate` (skip 1-step completions and clear single-goal winners with $(p_{(2)} - p_{(1)}) > 1.5$).\n"
        "   - If gate admits, compute sparse `Rel98` offsets with `work_units <= 4096` cap (`timeout_mode='work_units'`) and add **non-negative local offset** `prio(child) = p_M0 + offset` (`local_offset_only=True`).\n"
        "   - Push children into `frontier`; track visited signatures.\n"
        "6. **Sort collected plans** by `(cost, aux_count, depth, step_count, substantive_sig)`, classify method equivalence (`canonical_method_signature_v2`, `_COMMUTATIVE_SLOTS_V2`), and compile `Scene3D` + `student-construction-bundle/1` (`presentation_adapter.py`).\n",
        "\n## C4. Model 2 Mathematical Definition (`Rel98`, `policy.py:1819–2660, 3875–4146`)\n",
        "- **Architecture:** Linear ranking function (**not** a neural network; `architecture.hidden = 0`) over 98 features from schema `construction-policy-features/5`:\n"
        "  $$s_\\theta(s, a_i, G) = b + \\sum_{j=1}^{98} w_j \\frac{\\phi_{5,j}(s, a_i, G) - \\mu_j}{\\sigma_j}$$\n"
        "  implemented at runtime via pre-fused constants `_lin_w[j] = w_j / \\sigma_j` and `_lin_b = b - \\sum_j w_j \\mu_j / \\sigma_j`, yielding bit-equivalent affine scoring in sparse $O(\\text{active features})$ without dense allocations.\n"
        "- **Local Softmax NLL Priority Offset (`priority_mode='cumulative_nll'`, `local_offset_only=True`, `beta=0.75`):**\n"
        "  Given candidate sibling scores $\\{s_1, \\dots, s_k\\}$ with $s_{\\max} = \\max_i s_i$:\n"
        "  $$\\text{offset}_i = \\beta \\left(\\log \\sum_{r=1}^k \\exp(s_r - s_{\\max}) - (s_i - s_{\\max})\\right) = -\\beta \\log \\text{softmax}(s)_i \\ge 0$$\n"
        "  Note: `Rel98` outputs **uncalibrated local log-odds ranking scores** converted to bounded non-negative priority penalties (`>= 0`); it does NOT predict calibrated action probabilities and adds no cumulative path bias (`path_nll` unused under `local_offset_only=True`).\n"
        "- **Failure / Budget Safety:** Any exception, NaN, out-of-domain schema mismatch, or `work_units = k \\cdot (|Obj(s)| + 1) > 4096` sets `disabled_reason` and falls back fail-closed to deterministic M0 ordering; states are never deleted or fabricated by `Model 2`.\n",
        "\n## C5 & C6. Complexity, Operational Bounds & Formal Guarantees\n",
        "- **Theoretical vs Operational Complexity:** In worst case without bounds, combinatorial spatial construction search has exponential branching $O(b^d)$ in depth $d$ (with exact rational bit-growth if unguarded). Operational safety relies strictly on hard structural bounds (`max_depth=8`, `max_expanded_states=250`, `max_candidate_operators=600`, `max_frontier_states=600`, `max_coordinate_bits=4096`, `MAX_RADICAND`) — **these operational limits do NOT constitute a polynomial-time complexity proof**.\n"
        "- **Admissibility & Completeness:** `h_strat` is a heuristic estimate (not proved admissible); Stage-A/B best-first search with depth/state/progress caps (`max_depth=8`, `250` states, `W128`) is explicitly **bounded and incomplete**: exhausting budget (`SEARCH_RESOURCE_LIMIT` / `NO_PLAN_FOUND_WITHIN_BUDGET` / `CONTINUATION_PROGRESS_LIMIT`) does **not** prove mathematical non-existence.\n"
        "- **Soundness Guarantee (`V(P, G)`):** Every trajectory returned as `GOAL_VERIFIED` satisfies exact algebraic preconditions (`Fraction`/`Radical` + Gram metric) and passes strict uncached L0–L4 node-by-node verification (`replay_cache=None`), guaranteeing mathematical validity within the supported exact geometry domain.\n",
    ]
    return "\n".join(lines)


def main() -> None:
    dirs = S.make_run_dirs()
    art_path = S.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    art = json.loads(art_path.read_text(encoding="utf-8"))
    bud_def = PL.SearchBudget()
    src_hashes = _source_hashes()
    live_receipt = _live_effective_config_receipt()

    manifest = {
        "schema_version": "srfra-frozen-scientific-method-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": S.RUN_ID,
        "freeze_nature": "SCIENTIFIC_METHOD_FREEZE_ONLY_NOT_PRODUCT_CANDIDATE_167",
        "source_identity": {
            "exact_evaluated_subject": S.CPSEQ_EVAL_COMMIT,
            "cpseq_final_head": S.CPSEQ_FINAL_COMMIT,
            "srfra_branch": "feat/geometry-model2-development",
            "backend_app_tree_hash": S.run_git(S.REPO_ROOT, "rev-parse", "HEAD:backend/app"),
            "backend_app_matches_28b0d933": (
                S.run_git(S.REPO_ROOT, "rev-parse", f"{S.CPSEQ_EVAL_COMMIT}:backend/app")
                == S.run_git(S.REPO_ROOT, "rev-parse", "HEAD:backend/app")
            ),
            "source_file_sha256s": src_hashes,
        },
        "selected_method": {
            "candidate_arm": "B7b_CPSEQ_Rel98",
            "subsystem_terminology": "Learning-Guided Symbolic Construction Planning",
            "search_engine_id": S.CPSEQ_ENGINE,
            "search_engine_flags": dict(P.SEARCH_ENGINES[S.CPSEQ_ENGINE]),
            "strategy_aware_prereq_planning": True,
            "exact_target_key_cache_o1": True,
            "compiled_strategy_goal_context_o2": True,
            "copy_on_write_mapping_proxy": True,
            "stage_b_progress_window": 128,
            "por_enabled": False,
            "reuse_verified_proof_fragments": False,
        },
        "model2_frozen_specification": {
            "profile_name": S.REL98_PROFILE,
            "artifact_rel_path": P.UNIFIED_REL98_MODEL2_POLICY_PATH,
            "artifact_sha256": S.sha256_file(art_path),
            "expected_frozen_sha256": S.REL98_SHA256,
            "weights_sha256": art["weights_sha256"],
            "model_id": art["model_id"],
            "model_version": art["model_version"],
            "architecture": art["architecture"],
            "feature_schema": art["feature_schema"],
            "feature_dim": len(art["feature_names"]),
            "ordered_feature_names": list(art["feature_names"]),
            "trained_ops": list(art["trained_ops"]),
            "trained_goals": list(art["trained_goals"]),
            "policy_profile_config": dict(P.MODEL2_POLICY_PROFILES[S.REL98_PROFILE]),
            "research_work_units_policy": dict(S.WORK_UNITS_DEFAULT),
            "score_formula": "s = b + sum(w_j * (phi_5_j - mu_j) / std_j)",
            "offset_formula": "offset_i = beta * (log(sum_k exp(s_k - s_max)) - (s_i - s_max))  [>= 0, local_offset_only=True]",
        },
        "contracts": {
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "operators_v2_public_count": len(OP.OPERATOR_SPECS),
            "operators_research_v3_count": len(OP.RESEARCH_V3_OPERATOR_SPECS),
            "operators_total_declared_count": len(OP.ALL_OPERATOR_SPECS),
            "goal_kinds_v2_public_count": len(OP.SUPPORTED_GOAL_KINDS),
            "goal_kinds_research_v3_count": len(OP.RESEARCH_V3_GOAL_KINDS),
            "goal_kinds_total_excl_unsupported": len([g for g in OP.ALL_GOAL_KINDS if g != "unsupported_goal"]),
            "cache_version": json.loads((S.BACKEND_DIR / "cache_identity.lock.json").read_text(encoding="utf-8"))["cache_version"],
            "presentation_validator_version": PA.PRESENTATION_VALIDATOR_VERSION,
            "scene3d_bridge_version": PA.SCENE3D_BRIDGE_VERSION,
            "student_bundle_version": live_receipt["student_projection_effective"]["student_projection_version"],
            "commutative_slots_v2": {k: [list(grp) for grp in v] for k, v in PA._COMMUTATIVE_SLOTS_V2.items()},
        },
        "exact_kernel": {
            "coordinate_rings": ["Fraction (Q)", "Radical (a + b*sqrt(d))"],
            "max_radicand": RD.MAX_RADICAND,
            "pi_exponent_domain": list(RD.PI_EXPONENT_DOMAIN),
            "uncached_verification": "verify_full_proof_and_scene(..., strict_node_replay=True, replay_cache=None)",
        },
        "operational_search_budget": dict(S.BUDGET_COMMON) | {
            "max_plans": 3,
            "max_frontier_states": bud_def.max_frontier_states,
            "max_state_objects": bud_def.max_state_objects,
            "max_coordinate_bits": bud_def.max_coordinate_bits,
            "max_graph_nodes": bud_def.max_graph_nodes,
        },
        "production_defaults_untouched": {
            "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
            "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
        },
        "preserved_recoverable_baselines": [
            {"id": "B1_Shipped_V5", "engine": "optimized", "profile": "v5_shipped"},
            {"id": "B4b_Reconciled_W128_Rel98", "engine": S.RECONCILED_ENGINE, "profile": S.REL98_PROFILE},
            {"id": "B5b_Frozen_CSISV_Rel98", "engine": S.STRATEGY_ENGINE, "profile": S.REL98_PROFILE},
            {"id": "B7b_CPSEQ_Rel98", "engine": S.CPSEQ_ENGINE, "profile": S.REL98_PROFILE},
        ],
        "live_effective_configuration_receipt": live_receipt,
    }
    S.write_json_clean(dirs["run"] / "FROZEN_SCIENTIFIC_METHOD_MANIFEST.json", manifest)
    S.write_text_clean(dirs["run"] / "FORMAL_CONSTRUCTION_PLANNING_METHOD.md", _build_formal_spec_md(manifest))
    print(
        f"SRFRA_CYCLE1_DONE tree_eq={manifest['source_identity']['backend_app_matches_28b0d933']} "
        f"rel98_sha={manifest['model2_frozen_specification']['artifact_sha256'][:12]} "
        f"cow={live_receipt['cow_mapping_proxy_verified']} wu={live_receipt['policy_guide_telemetry_effective']['timeout_mode']} "
        f"env_default_to={live_receipt['env_plumbing_audit_j2']['policy_guide_from_env_default_timeout_mode']}",
        flush=True,
    )


if __name__ == "__main__":
    main()
