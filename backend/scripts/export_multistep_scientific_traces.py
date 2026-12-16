# -*- coding: utf-8 -*-
"""Phase N: Export Machine-Executed Multi-Step Scientific Traces.

Records state, unmet prerequisites, valid candidate sets, V3 policy scores,
selected actions, symbolic transitions, bounded counterfactual sibling outcomes,
and independent L0-L4 mathematical verification — strictly separating learned
priority heuristics from mathematical proof authority.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

import build_multistep_hard_dataset as DS  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.graph import trace_dependencies  # noqa: E402
from app.simulation.construction.planner import (  # noqa: E402
    DynamicConstructionPlanner,
    SearchBudget,
    _apply_candidate_step,
    _compute_heuristic,
)
from app.simulation.construction.presentation_adapter import compile_proof_graph_to_scene3d  # noqa: E402
from app.simulation.construction.state import make_initial_search_state  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"learnable-multi-step-construction-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
SPLITS_PATH = Path(r"D:\tmp\axo-session2-ms-intel\splits\ms_splits.json")
MS_CAND_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json"


def _trace_problem(prob: dict[str, Any], planner: DynamicConstructionPlanner, ms_pol: P.ConstructionPolicy) -> dict[str, Any]:
    fr, gs = DS._item_problem_spec_to_input(prob)
    b = SearchBudget(max_plans=2, max_depth=8, max_expanded_states=200, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.OPTIMIZED_S2_SEARCH_FLAGS)

    # Compare M0 vs Adaptive_MS_V1
    r_m0 = planner.plan(frame=fr, goal_specs=gs, budget=b)
    guide = P.PolicyGuide(
        policy=ms_pol,
        beta=0.75,
        first_plan_only=True,
        stall_expansions=36,
        fast_linear_scoring=True,
        skip_single_candidate=True,
        multistep_adaptive_gate=True,
        min_candidates=2,
        m0_ambiguity_margin=0.25,
    )
    r_ms = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=fr, goal_specs=gs, budget=b)

    # Record rich root & sequential step trace along chosen verified plan
    steps_trace: list[dict[str, Any]] = []
    cur = make_initial_search_state(fr)
    cols = ms_pol._v2_cols
    g5_names = P.V3_G5_NAMES

    pg = r_ms.best_plan.proof_graph
    goal_ids = set(pg.goal_node_ids)
    plan_nodes = [
        nd for nd in pg.nodes
        if nd.node_type in ("CONSTRUCTION", "DERIVED_RELATION")
        and nd.node_id not in goal_ids
        and nd.producing_operation_id
    ]

    with M.using(fr.chart_metric):
        for s_i, nd in enumerate(plan_nodes):
            if len(steps_trace) >= 5:
                break
            unmet, cands = DS._mine_state_cands(cur, fr, gs)
            if not cands:
                break
            h = _compute_heuristic(cur, gs)
            feats_full = P.candidate_features_v3_batch(cur, fr.chart_metric, gs, unmet, cands, state_heuristic=h)
            scores = ms_pol.score([[row[k] for k in cols] for row in feats_full])
            chosen_idx = None
            nd_inputs = set(nd.input_object_ids)
            for ci, c in enumerate(cands):
                if c["operator_id"] == nd.producing_operation_id and set(c["inputs"].values()) == nd_inputs:
                    chosen_idx = ci
                    break
            if chosen_idx is None:
                for ci, c in enumerate(cands):
                    if c["operator_id"] == nd.producing_operation_id:
                        chosen_idx = ci
                        break
            if chosen_idx is None:
                continue
            # Evaluate counterfactual rollouts for top 3 candidates when branching >= 2 and first multi-choice step
            cf_siblings: list[dict[str, Any]] = []
            if len(cands) >= 2 and not steps_trace:
                eval_order = sorted(range(min(len(cands), 4)), key=lambda i: (-scores[i], i))
                for ci in eval_order[:3]:
                    sc = cands[ci]
                    nx = _apply_candidate_step(
                        cur, fr,
                        operator_id=sc["operator_id"], input_id_map=sc["inputs"],
                        output_label_overrides=sc.get("overrides"), params=sc.get("params"),
                        pending_resolved_id=sc.get("pending_id"), origin=sc.get("origin", "AUXILIARY_CONSTRUCTION"),
                        learner_hint="", step_seq=s_i + 1,
                    )
                    if nx is None:
                        continue
                    rr = DS._rollout_child_bounded(cur, nx, fr, gs, max_expansions=48, max_cand_ops=160, max_depth=7)
                    cf_siblings.append({
                        "cand_idx": ci,
                        "operator_id": sc["operator_id"],
                        "input_slots": sc["inputs"],
                        "policy_score": round(scores[ci], 4),
                        "rollout_solved": rr["solved"],
                        "rem_ops": rr["math_cost"].get("rem_ops") if rr["solved"] else None,
                        "rem_aux_delta": rr["math_cost"].get("rem_aux_delta") if rr["solved"] else None,
                        "label_certainty": "BEST_FOUND_UNDER_DEFINED_BUDGET",
                    })

            sel_i = chosen_idx
            sel_c = cands[sel_i]
            nxt_state = _apply_candidate_step(
                cur, fr,
                operator_id=sel_c["operator_id"], input_id_map=sel_c["inputs"],
                output_label_overrides=sel_c.get("overrides"), params=sel_c.get("params"),
                pending_resolved_id=sel_c.get("pending_id"), origin=sel_c.get("origin", "AUXILIARY_CONSTRUCTION"),
                learner_hint="", step_seq=s_i + 1,
            )
            new_objs = sorted(set(nxt_state.objects.keys()) - set(cur.objects.keys())) if nxt_state else []
            new_rels = sorted(set(nxt_state.relations) - set(cur.relations)) if nxt_state else []
            steps_trace.append({
                "step_index": len(steps_trace),
                "proof_node_id": nd.node_id,
                "state_sig": cur.canonical_state_signature(),
                "depth": cur.depth,
                "unmet_goals": [g.goal_kind for g in unmet],
                "valid_candidates_count": len(cands),
                "top_candidates": [
                    {
                        "idx": ci,
                        "operator_id": cands[ci]["operator_id"],
                        "origin": cands[ci].get("origin"),
                        "policy_score": round(scores[ci], 4),
                        "v3_g5": {g5_names[k]: round(float(feats_full[ci][P._V3_G5_BASE + k]), 4) for k in range(len(g5_names))},
                    }
                    for ci in sorted(range(len(cands)), key=lambda i: (-scores[i], i))[:4]
                ],
                "selected_action": {
                    "idx": sel_i,
                    "operator_id": sel_c["operator_id"],
                    "input_slots": sel_c["inputs"],
                    "policy_score": round(scores[sel_i], 4),
                },
                "symbolic_transition": {
                    "new_objects": new_objs,
                    "new_relation_kinds": sorted({r[0] for r in new_rels}),
                },
                "counterfactual_sibling_evidence": cf_siblings,
            })
            if nxt_state is None:
                break
            cur = nxt_state

    sc = compile_proof_graph_to_scene3d(fr, pg, r_ms.best_plan.presentation_graph)
    ver = verify_full_proof_and_scene(pg, fr.chart_metric, scene3d=sc, strict_node_replay=True)

    # Intermediate shared nodes across goals
    shared_nodes = []
    if len(gs) >= 2:
        ng = {n.node_id for n in plan_nodes}
        hits = {}
        for gid in pg.goal_node_ids:
            for cnid in set(trace_dependencies(pg, (gid,))):
                if cnid in ng:
                    hits[cnid] = hits.get(cnid, 0) + 1
        shared_nodes = [nid for nid, cnt in hits.items() if cnt >= 2]

    return {
        "problem_id": prob["problem_id"],
        "split": prob.get("split"),
        "structural_family": prob.get("family"),
        "stratum": prob.get("stratum"),
        "goals": [g.goal_kind for g in gs],
        "m0_summary": {
            "status": r_m0.status,
            "fp_exp": (r_m0.telemetry or {}).get("first_plan_expanded_states"),
            "tot_exp": (r_m0.telemetry or {}).get("expanded_states"),
            "answer": r_m0.best_plan.answer if r_m0.best_plan else None,
        },
        "adaptive_ms_v1_summary": {
            "status": r_ms.status,
            "fp_exp": (r_ms.telemetry or {}).get("first_plan_expanded_states"),
            "tot_exp": (r_ms.telemetry or {}).get("expanded_states"),
            "policy_calls": guide.calls,
            "policy_skips": guide.skipped_calls,
            "shared_intermediate_nodes_across_goals": shared_nodes,
            "answer": r_ms.best_plan.answer if r_ms.best_plan else None,
        },
        "mathematical_verification_l0_l4": {
            "passed": ver.passed,
            "levels": {k: {"passed": v.passed, "detail": v.detail} for k, v in ver.levels.items()},
            "semantic_note": "L0-L4 exact Kernel verification certifies mathematical validity; learned policy scores are strictly non-authoritative search heuristics.",
        },
        "step_by_step_trace": steps_trace,
    }


def main() -> int:
    splits = json.loads(SPLITS_PATH.read_text(encoding="utf-8"))
    ms_pol = P.load_policy_artifact(MS_CAND_PATH)
    planner = DynamicConstructionPlanner(mode="v2")

    picks: list[dict[str, Any]] = []
    # Pick 1 Policy_sensitive, 1 Multi_goal_hard from ms_final_eval, plus unseen F25/F26/F27/H1_H3 from holdout
    for grp_list, stratum_pref in (
        (splits["ms_final_eval"], "Policy_sensitive"),
        (splits["ms_final_eval"], "Multi_goal_hard"),
    ):
        for p in grp_list:
            if p.get("stratum") == stratum_pref:
                picks.append(p)
                break
    for pid_pref in ("F25_oblique_rect_prism", "F26_parallelogram_oblique_prism", "H1_holdout_oblique", "H3_holdout"):
        for p in splits["ms_structural_holdout"]:
            if p.get("family") == pid_pref or p["problem_id"] == "MS_SH_H1_H3_multigoal":
                picks.append(p)
                break

    dedup = []
    seen = set()
    for p in picks:
        if p["problem_id"] not in seen:
            seen.add(p["problem_id"])
            dedup.append(p)

    traces = [_trace_problem(p, planner, ms_pol) for p in dedup[:5]]
    out_doc = {
        "schema_version": "scientific-multistep-traces/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "epistemic_separation": {
            "policy_score": "Heuristic priority offset beta*(-log softmax); NEVER mathematical proof.",
            "counterfactual_evidence": "Bounded continuation comparison under fixed SearchBudget (BEST_FOUND_UNDER_DEFINED_BUDGET).",
            "exact_proof": "Exact Kernel (Fraction/Gram Metric) + L0-L4 verifier with strict node replay.",
        },
        "traces_count": len(traces),
        "traces": traces,
    }
    out_path = RUN_DIR / "traces/scientific_multistep_traces.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out_doc, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"traces_count": len(traces), "ids": [t["problem_id"] for t in traces], "all_l0_l4_passed": all(t["mathematical_verification_l0_l4"]["passed"] for t in traces)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
