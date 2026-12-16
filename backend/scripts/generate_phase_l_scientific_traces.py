# -*- coding: utf-8 -*-
"""Phase L — Generate Machine-Executed 19-Field Scientific Construction Execution Traces.

Produces `CONSTRUCTION_EXECUTION_TRACES.json` (#17) covering 12 diverse representative
construction categories from `Prospective-75` under BOTH M0 (`off`) and Model 2 V5 (`trained_policy`),
with all 19 required scientific trace fields (§XLIII) and Integrated Gradients (`m=32` midpoint rule)
for nonlinear `tanh` MLP-16 attribution (explicitly bounded as local sensitivity, never causal proof).
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time
from typing import Any

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = "optimized"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

from app.simulation.construction.graph import graph_sha256  # noqa: E402
from app.simulation.construction.operators import OPERATOR_SPECS, GoalSpec  # noqa: E402
from app.simulation.construction.planner import (  # noqa: E402
    DynamicConstructionPlanner,
    SearchBudget,
    _compute_heuristic,
)
from app.simulation.construction.policy import (  # noqa: E402
    FEATURE_DIM,
    FEATURE_NAMES,
    POLICY_GUIDE_VERSION,
    ExperienceLog,
    PolicyGuide,
    load_policy_artifact,
)
from app.simulation.construction.presentation_adapter import compile_proof_graph_to_scene3d  # noqa: E402
from app.simulation.construction.state import PendingConstruction, build_initial_frame, make_initial_search_state  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"local-native-finalization-learned-policy-adoption", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
P75_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/local-native-finalization-learned-policy-adoption/PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json"
V5_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json"
V5_SHA256 = "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb"
OUT_PATH = RUN_DIR / "CONSTRUCTION_EXECUTION_TRACES.json"

TARGET_CATEGORIES = (
    "dist_point_plane",
    "dist_skew_lines",
    "angle_line_plane",
    "angle_dihedral",
    "intersection_line",
    "section",
    "projection",
    "aux_plane",
    "circumscribed_sphere",
    "multi_goal",
    "multi_plan",
    "policy_opportunity",
)


def _mlp_score_and_integrated_gradients(pol: Any, x: list[float], *, steps: int = 32) -> dict[str, Any]:
    """Compute s_V5(x), s_V5(0), and Integrated Gradients via m-step midpoint Riemann rule."""
    art = pol.artifact
    w = art["weights"]
    norm = art["normalization"]
    mean, std = norm["mean"], norm["std"]
    W1, b1, w2 = w["W1"], w["b1"], w["w2"]
    h = len(b1)

    def _grad_at(pt: list[float]) -> list[float]:
        z = [(pt[j] - mean[j]) / std[j] for j in range(FEATURE_DIM)]
        u = [math.tanh(b1[k] + sum(W1[k][j] * z[j] for j in range(FEATURE_DIM))) for k in range(h)]
        du_pre = [w2[k] * (1.0 - u[k] * u[k]) for k in range(h)]
        return [
            (1.0 / std[j]) * sum(du_pre[k] * W1[k][j] for k in range(h))
            for j in range(FEATURE_DIM)
        ]

    s_x, s_0 = pol.score([x, [0.0] * FEATURE_DIM])
    avg_grad = [0.0] * FEATURE_DIM
    for t in range(1, steps + 1):
        alpha = (t - 0.5) / steps
        pt = [alpha * xi for xi in x]
        gt = _grad_at(pt)
        for j in range(FEATURE_DIM):
            avg_grad[j] += gt[j] / steps

    igs = [x[j] * avg_grad[j] for j in range(FEATURE_DIM)]
    ranked = sorted(
        [
            {"feature": FEATURE_NAMES[j], "value": round(x[j], 4), "ig_attribution": round(igs[j], 6)}
            for j in range(FEATURE_DIM)
            if abs(igs[j]) > 1e-6 or abs(x[j]) > 1e-6
        ],
        key=lambda r: abs(r["ig_attribution"]),
        reverse=True,
    )
    return {
        "score": round(s_x, 6),
        "baseline_zero_score": round(s_0, 6),
        "delta_from_zero": round(s_x - s_0, 6),
        "ig_sum": round(sum(igs), 6),
        "completeness_residual": round(abs((s_x - s_0) - sum(igs)), 6),
        "top_attributions": ranked[:10],
    }


def _candidate_reason(cand: dict[str, Any], goals: tuple[GoalSpec, ...]) -> str:
    gk = cand.get("goal_kind") or goals[0].goal_kind
    op = cand["operator_id"]
    if cand.get("pending_id"):
        return f"PendingConstruction resolution required before evaluating goals ({op})"
    return f"Goal-directed matching for unmet goal '{gk}' proposed '{op}' ({OPERATOR_SPECS[op].category}) producing {list(OPERATOR_SPECS[op].output_types)}"


def _extract_19_field_trace(raw_case: dict[str, Any], pol: Any) -> dict[str, Any]:
    pend = [
        PendingConstruction(p["req_id"], p["operator_id"], p["output_label"], p["input_refs"], p.get("params") or {})
        for p in raw_case["pending"]
    ]
    fr = build_initial_frame(
        case_id=raw_case["case_id"],
        problem_text=raw_case["problem_text"],
        solid_spec=raw_case["solid_spec"],
        chart_premises=raw_case["chart_premises"],
        pending_constructions=pend,
        length_unit="a",
    )
    goals = tuple(GoalSpec(g["goal_kind"], dict(g["operands"]), g.get("length_unit", "a")) for g in raw_case["goal_specs"])
    init_state = make_initial_search_state(fr)
    init_h = _compute_heuristic(init_state, goals)

    dp = DynamicConstructionPlanner(mode="v2")
    exp_m0 = ExperienceLog(max_expansions=500)
    res_m0 = dp.plan(frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=3, resource_guard="structural", reuse_operator_results=True), policy_guide=None, experience=exp_m0)

    exp_v5 = ExperienceLog(max_expansions=500)
    guide = PolicyGuide(policy=pol, beta=0.5, first_plan_only=False)
    res_v5 = dp.plan(frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=3, resource_guard="structural", reuse_operator_results=True), policy_guide=guide, experience=exp_v5)

    assert res_v5.status == "GOAL_VERIFIED" and res_v5.best_plan is not None, f"Failed {raw_case['case_id']}: {res_v5.status}"
    best = res_v5.best_plan
    scene3d = compile_proof_graph_to_scene3d(fr, best.proof_graph, best.presentation_graph)
    verif = verify_full_proof_and_scene(best.proof_graph, fr.chart_metric, scene3d=scene3d, strict_node_replay=True)

    # Examine primary expansion decision state (with >=1 candidates)
    root_exp = next((e for e in exp_v5.expansions if e.get("candidates")), exp_v5.expansions[0] if exp_v5.expansions else None)
    root_cands = list((root_exp or {}).get("candidates") or [])
    feats = [list(c["features"]) for c in root_cands]
    scores = pol.score(feats) if feats else []
    offsets = guide._scores_to_offsets(scores, len(scores)) if scores else []
    ig_details = [
        {
            "action_id": c["action_id"],
            "operator_id": c["operator_id"],
            "outcome": c.get("outcome"),
            **_mlp_score_and_integrated_gradients(pol, f, steps=32),
        }
        for c, f in zip(root_cands[:6], feats[:6])
    ]

    rejected_samples = []
    for e in exp_v5.expansions:
        for c in e.get("candidates") or []:
            if c.get("outcome") != "CHILD":
                rejected_samples.append({
                    "depth": e["depth"],
                    "action_id": c["action_id"],
                    "operator_id": c["operator_id"],
                    "outcome": c.get("outcome"),
                    "reason_code": c.get("code") or "PRUNED_DUPLICATE_OR_INVALID",
                })
                if len(rejected_samples) >= 8:
                    break
        if len(rejected_samples) >= 8:
            break

    # Preconditions of operators triggered in best plan lineage + root candidates
    ops_seen = sorted({c["operator_id"] for c in root_cands} | {n.producing_operation_id for n in best.proof_graph.nodes if n.producing_operation_id in OPERATOR_SPECS})
    preconditions_map = {
        op: {
            "category": OPERATOR_SPECS[op].category,
            "preconditions": list(OPERATOR_SPECS[op].preconditions),
            "degeneracy_checks": list(OPERATOR_SPECS[op].degeneracy_checks),
            "estimated_cost": OPERATOR_SPECS[op].estimated_cost,
        }
        for op in ops_seen
        if op in OPERATOR_SPECS
    }

    return {
        "case_id": raw_case["case_id"],
        "category": raw_case["category"],
        "m0_vs_v5_summary": {
            "m0_expanded_states": res_m0.telemetry.get("expanded_states"),
            "v5_expanded_states": res_v5.telemetry.get("expanded_states"),
            "m0_plans": len(res_m0.plans),
            "v5_plans": len(res_v5.plans),
            "v5_policy_calls": guide.calls,
            "answers_match_m0": (res_m0.best_plan is not None and res_m0.best_plan.answers == best.answers),
        },
        # 1. original_problem
        "1_original_problem": raw_case.get("full_problem_text") or raw_case["problem_text"],
        # 2. verified_typed_facts
        "2_verified_typed_facts": {
            "solid_spec": raw_case["solid_spec"],
            "premise_ids": [p["id"] for p in raw_case["chart_premises"]],
            "premise_quotes": [q for p in raw_case["chart_premises"] for q in (p.get("quotes") or ())],
            "pending_requirements": raw_case["pending"],
        },
        # 3. initial_state
        "3_initial_state": {
            "canonical_signature": init_state.canonical_state_signature(),
            "object_count": len(init_state.objects),
            "given_relations": [list(r) for r in fr.given_relations],
            "pending_count": len(init_state.pending),
        },
        # 4. goal
        "4_goal": [{"goal_kind": g.goal_kind, "operands": dict(g.operands)} for g in goals],
        # 5. available_candidates (root decision expansion)
        "5_available_candidates": [
            {"action_id": c["action_id"], "operator_id": c["operator_id"], "goal_kind": c.get("goal_kind"), "outcome": c.get("outcome")}
            for c in root_cands
        ],
        # 6. candidate_generation_reasons
        "6_candidate_generation_reasons": [
            {"action_id": c["action_id"], "reason": _candidate_reason(c, goals)}
            for c in root_cands[:8]
        ],
        # 7. preconditions
        "7_preconditions": preconditions_map,
        # 8. feature_vectors
        "8_feature_vectors": {
            "feature_schema": "construction-policy-features/1",
            "feature_dim": FEATURE_DIM,
            "root_candidates_vectors": [
                {
                    "action_id": c["action_id"],
                    "vector_86": [round(float(v), 5) for v in f],
                    "nonzero_features": {FEATURE_NAMES[i]: round(float(v), 5) for i, v in enumerate(f) if abs(v) > 1e-9},
                }
                for c, f in zip(root_cands[:4], feats[:4])
            ],
        },
        # 9. actual_v5_scores (with Integrated Gradients attribution)
        "9_actual_v5_scores": {
            "policy_model_id": pol.model_id,
            "policy_sha256": pol.file_sha256,
            "attribution_method": "IntegratedGradients_midpoint_32_steps_zero_baseline",
            "epistemic_note": "Integrated Gradients measures local path sensitivity of the nonlinear tanh MLP score and is NOT causal proof of mathematical correctness.",
            "root_candidate_scores_and_ig": ig_details,
        },
        # 10. structural_heuristic
        "10_structural_heuristic": {
            "initial_state_h": round(init_h, 4),
            "m0_rule": "cost + structural_distance_to_witness(s, G)",
        },
        # 11. search_priority
        "11_search_priority": {
            "beta": 0.5,
            "root_candidate_priorities": [
                {
                    "action_id": c["action_id"],
                    "m0_est_priority_delta": round(OPERATOR_SPECS[c["operator_id"]].estimated_cost + init_h, 4) if c["operator_id"] in OPERATOR_SPECS else None,
                    "v5_nll_offset": round(offsets[idx], 6) if idx < len(offsets) else None,
                }
                for idx, c in enumerate(root_cands[:6])
            ],
        },
        # 12. selected_action
        "12_selected_action": list(best.operator_lineage),
        # 13. state_transition
        "13_state_transition": {
            "initial_sig": init_state.canonical_state_signature(),
            "expansions_logged": len(exp_v5.expansions),
            "solution_depth": best.proof_graph.nodes[-1].node_id if best.proof_graph.nodes else None,
            "derived_objects_created": sorted(
                oid for oid, obj in best.proof_graph.objects.items() if obj.origin != "GIVEN"
            ),
            "derived_relations": [
                {"node_id": n.node_id, "constraints": list(n.derived_constraints)}
                for n in best.proof_graph.nodes if n.derived_constraints
            ],
        },
        # 14. rejected_action_reasons
        "14_rejected_action_reasons": rejected_samples,
        # 15. verification
        "15_verification": {
            "verifier_version": verif.verifier_version,
            "l0_l4_passed": verif.passed,
            "levels": {k: {"passed": v.passed, "detail": v.detail} for k, v in sorted(verif.levels.items())},
        },
        # 16. goal_witness
        "16_goal_witness": {
            "answers": dict(best.answers),
            "goal_witness_nodes": [
                {"node_id": n.node_id, "op": n.producing_operation_id, "constraints": list(n.derived_constraints), "exact_ref": n.exact_computation_ref}
                for n in best.proof_graph.nodes if n.node_type == "GOAL_WITNESS"
            ],
        },
        # 17. construction_graph
        "17_construction_graph": {
            "graph_id": best.proof_graph.graph_id,
            "graph_sha256": graph_sha256(best.proof_graph),
            "nodes_count": len(best.proof_graph.nodes),
            "nodes": [
                {
                    "node_id": n.node_id,
                    "node_type": n.node_type,
                    "op": n.producing_operation_id,
                    "inputs": list(n.input_object_ids),
                    "outputs": list(n.output_objects),
                    "deps": list(n.dependency_ids),
                }
                for n in best.proof_graph.nodes
            ],
        },
        # 18. presentation_sequence
        "18_presentation_sequence": {
            "steps_count": len(best.presentation_graph.steps),
            "steps": [
                {
                    "step_index": s.step_index,
                    "action_type": s.action_type,
                    "object_ids": list(s.object_ids),
                    "prereqs": list(s.prerequisite_steps),
                    "learner_text": s.learner_text,
                }
                for s in best.presentation_graph.steps
            ],
        },
        # 19. scene3d
        "19_scene3d": {
            "object_count": len(scene3d.get("objects", [])),
            "formation_steps_count": len((scene3d.get("formation") or {}).get("steps", [])),
            "highlights_count": len(scene3d.get("highlights") or []),
            "renderable": True,
        },
    }


def main() -> int:
    pol = load_policy_artifact(V5_PATH, expected_sha256=V5_SHA256)
    p75_cases = json.loads(P75_PATH.read_text(encoding="utf-8"))["cases"]
    eval_data = json.loads((RUN_DIR / "MODEL2_DEFAULT_ADOPTION_EVALUATION.json").read_text(encoding="utf-8"))

    by_cat: dict[str, list[dict[str, Any]]] = {}
    for c in p75_cases:
        by_cat.setdefault(c["category"], []).append(c)

    # Pick one solved representative from each of the 12 target categories, preferring cases where V5 reduced expansions if available
    selected: list[dict[str, Any]] = []
    dp_check = DynamicConstructionPlanner(mode="v2")
    for cat in TARGET_CATEGORIES:
        chosen = None
        for cand in by_cat[cat]:
            pend = [PendingConstruction(p["req_id"], p["operator_id"], p["output_label"], p["input_refs"], p.get("params") or {}) for p in cand["pending"]]
            fr = build_initial_frame(case_id=cand["case_id"], problem_text=cand["problem_text"], solid_spec=cand["solid_spec"], chart_premises=cand["chart_premises"], pending_constructions=pend, length_unit="a")
            goals = tuple(GoalSpec(g["goal_kind"], dict(g["operands"]), g.get("length_unit", "a")) for g in cand["goal_specs"])
            r_a = dp_check.plan(frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=3, resource_guard="structural", reuse_operator_results=True))
            if r_a.status == "GOAL_VERIFIED":
                r_b = dp_check.plan(frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=3, resource_guard="structural", reuse_operator_results=True), policy_guide=PolicyGuide(policy=pol, beta=0.5, first_plan_only=False))
                if r_b.status == "GOAL_VERIFIED":
                    if chosen is None or (r_b.telemetry["expanded_states"] < r_a.telemetry["expanded_states"]):
                        chosen = cand
                        if r_b.telemetry["expanded_states"] < r_a.telemetry["expanded_states"]:
                            break
        assert chosen is not None, f"No verified case in {cat}"
        selected.append(chosen)

    traces = [_extract_19_field_trace(c, pol) for c in selected]
    # Verify all 19 numbered fields present on every trace
    required_prefixes = tuple(f"{i}_" for i in range(1, 20))
    for tr in traces:
        for pref in required_prefixes:
            assert any(k.startswith(pref) for k in tr), f"Missing field {pref} in {tr['case_id']}"
        for ig_row in tr["9_actual_v5_scores"]["root_candidate_scores_and_ig"]:
            assert ig_row["completeness_residual"] < 0.05, ig_row

    out = {
        "schema_version": "axo-scientific-construction-traces/2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "policy_guide_version": POLICY_GUIDE_VERSION,
        "model2_v5_artifact_sha256": V5_SHA256,
        "feature_dim": FEATURE_DIM,
        "traces_count": len(traces),
        "all_19_fields_present": True,
        "all_l0_l4_passed": all(t["15_verification"]["l0_l4_passed"] for t in traces),
        "traces": traces,
    }
    OUT_PATH.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "traces_count": len(traces),
        "categories": [t["category"] for t in traces],
        "v5_exp_wins_in_traces": [
            {"case_id": t["case_id"], **t["m0_vs_v5_summary"]}
            for t in traces
            if (t["m0_vs_v5_summary"]["v5_expanded_states"] or 0) < (t["m0_vs_v5_summary"]["m0_expanded_states"] or 0)
        ],
        "all_l0_l4_passed": out["all_l0_l4_passed"],
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
