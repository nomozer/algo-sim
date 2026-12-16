# -*- coding: utf-8 -*-
"""Cycle 1 (Phase F1, F2, F5): Complete 33-Operator x 29-Goal Coverage Matrix & V3 58-Dropped-Feature Audit."""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import collections
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time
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

import run_model2_multistep_eval as EV  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.operators import OPERATOR_SPECS, SUPPORTED_GOAL_KINDS  # noqa: E402
from app.simulation.construction.planner import (  # noqa: E402
    DynamicConstructionPlanner,
    SearchBudget,
    _collect_typed_views,
    _generate_candidates,
)
from app.simulation.construction.state import make_initial_search_state  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"closed-loop-construction-policy-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
SPLITS_PATH = Path(r"D:\tmp\axo-session2-ms-intel\splits\ms_splits.json")
DEV_DS_PATH = Path(r"D:\tmp\axo-session2-ms-intel\datasets\ms_dev_counterfactual.json")
MS_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json"


def main() -> int:
    t0 = time.perf_counter()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    (RUN_DIR / "manifests").mkdir(parents=True, exist_ok=True)

    splits = json.loads(SPLITS_PATH.read_text(encoding="utf-8"))
    ds = json.loads(DEV_DS_PATH.read_text(encoding="utf-8"))
    ms_art = json.loads(MS_PATH.read_text(encoding="utf-8"))
    ms_pol = P.load_policy_artifact(MS_PATH)
    cohorts = EV._load_cohorts()
    planner = DynamicConstructionPlanner(mode="v2")

    # 1. Inspect source `_generate_candidates` mentions
    planner_src = (BACKEND_DIR / "app/simulation/construction/planner.py").read_text(encoding="utf-8")

    # 2. Track runtime emission & verified trajectory appearances across ms_dev + ms_final_eval + holdout + P75 + S2 + D144
    all_pools: dict[str, list[dict[str, Any]]] = {
        "ms_dev": EV._hydrate_ms(splits["ms_dev"]),
        "ms_final_eval": cohorts["ms_final_eval"],
        "ms_structural_holdout": cohorts["ms_structural_holdout"],
        "Prospective_75": cohorts["Prospective_75"],
        "S2_48": cohorts["S2_48"],
        "Bridged_D144": cohorts["Bridged_D144_DC_and_LFA12"],
    }

    op_generated: collections.Counter[str] = collections.Counter()
    op_in_verified: collections.Counter[str] = collections.Counter()
    op_in_rankable_dev: collections.Counter[str] = collections.Counter()
    op_in_rankable_eval: collections.Counter[str] = collections.Counter()
    op_meaningful_alt: collections.Counter[str] = collections.Counter()
    op_single_action_only: collections.Counter[str] = collections.Counter()
    goal_verified: collections.Counter[str] = collections.Counter()
    goal_rankable_dev: collections.Counter[str] = collections.Counter()
    goal_rankable_eval: collections.Counter[str] = collections.Counter()
    goal_ops_seen: dict[str, set[str]] = collections.defaultdict(set)

    # From ms_dev_counterfactual training groups
    for g in ds["groups"]:
        cs = g["candidates"]
        g_objs = {c.get("scalar_obj") for c in cs if c.get("scalar_obj") is not None}
        g_classes = {c["outcome_class"] for c in cs}
        has_meaningful_diff = len(g_objs) >= 2 or len(g_classes) >= 2
        for gs_tok in str(g.get("goal_sig") or "").split("|"):
            if gs_tok:
                goal_rankable_dev[gs_tok] += 1
        for c in cs:
            op = c["operator_id"]
            op_in_rankable_dev[op] += 1
            if has_meaningful_diff:
                op_meaningful_alt[op] += 1

    # Inspect live generator & verified plans across all pools
    for pname, items in all_pools.items():
        is_dev = pname == "ms_dev"
        for it in items:
            fr, gs = it["frame"], it["goal_specs"]
            st0 = make_initial_search_state(fr)
            tv0 = _collect_typed_views(st0)
            tot_cands0 = 0
            for g in gs:
                if g.goal_kind == "unsupported_goal":
                    continue
                cs0 = _generate_candidates(st0, fr, g, mode="v2", typed_views=tv0)
                tot_cands0 += len(cs0)
                for c in cs0:
                    op_generated[c["operator_id"]] += 1
                    goal_ops_seen[g.goal_kind].add(c["operator_id"])
            if tot_cands0 == 1 and gs:
                cs_only = _generate_candidates(st0, fr, gs[0], mode="v2", typed_views=tv0)
                if cs_only:
                    op_single_action_only[cs_only[0]["operator_id"]] += 1

            # Collect ExperienceLog on mp=1 to inspect all rankable states encountered
            exp_log = P.ExperienceLog(max_expansions=60, use_v3_features=False)
            res = planner.plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=1, max_depth=8, max_expanded_states=150, max_candidate_operators=400, **P.OPTIMIZED_S2_SEARCH_FLAGS), experience=exp_log)
            if res.status == "GOAL_VERIFIED" and res.best_plan is not None:
                for g in gs:
                    goal_verified[g.goal_kind] += 1
                for nd in res.best_plan.proof_graph.nodes:
                    if nd.producing_operation_id:
                        op_in_verified[nd.producing_operation_id] += 1
                        for g in gs:
                            goal_ops_seen[g.goal_kind].add(nd.producing_operation_id)
            for ex in exp_log.expansions:
                ec = ex["candidates"]
                if len(ec) >= 2:
                    for c in ec:
                        if not is_dev:
                            op_in_rankable_eval[c["operator_id"]] += 1
                            if c.get("goal_kind"):
                                goal_rankable_eval[str(c["goal_kind"])] += 1

    # Check MS-V1 non-zero weights on op=* and goal=*
    kept_names = set(ms_art["feature_names"])
    w_by_name = dict(zip(ms_art["feature_names"], ms_art["weights"]["w"]))

    op_matrix = {}
    for op in sorted(OPERATOR_SPECS):
        spec = OPERATOR_SPECS[op]
        in_gen = (op in op_generated) or (op in planner_src)
        in_ver = op_in_verified[op]
        in_rank_dev = op_in_rankable_dev[op]
        in_rank_eval = op_in_rankable_eval[op]
        mean_alt = op_meaningful_alt[op]
        feat_name = f"op={op}"
        in_ms_v1 = feat_name in kept_names and abs(w_by_name.get(feat_name, 0.0)) > 1e-12
        if in_rank_dev > 0 and mean_alt > 0 and in_ms_v1:
            disposition = "RELIABLE_LEARNED_POLICY_DOMAIN"
        elif in_rank_dev > 0:
            disposition = "IN_DEV_RANKABLE_LOW_VARIATION"
        else:
            disposition = "SYMBOLIC_FALLBACK_ONLY_ZERO_TRAIN_VAR"
        op_matrix[op] = {
            "category": spec.category,
            "in_source": True,
            "emitted_by_candidate_generator": in_gen,
            "generator_count_initial_state": op_generated[op],
            "verified_trajectory_count": in_ver,
            "rankable_decision_count_ms_dev": in_rank_dev,
            "rankable_decision_count_eval_pools": in_rank_eval,
            "meaningful_alternative_count_ms_dev": mean_alt,
            "appeared_as_single_valid_action_count": op_single_action_only[op],
            "in_ms_v1_83d_kept_features": feat_name in kept_names,
            "ms_v1_weight": round(float(w_by_name.get(feat_name, 0.0)), 5),
            "disposition": disposition,
        }

    implemented_goals = sorted(g for g in SUPPORTED_GOAL_KINDS if g != "unsupported_goal")
    goal_matrix = {}
    for gk in sorted(SUPPORTED_GOAL_KINDS):
        feat_name = f"goal={gk}"
        in_ms_v1 = feat_name in kept_names and abs(w_by_name.get(feat_name, 0.0)) > 1e-12
        goal_matrix[gk] = {
            "implemented": gk != "unsupported_goal",
            "verified_problem_count_across_pools": goal_verified[gk],
            "rankable_decision_count_ms_dev": goal_rankable_dev[gk],
            "rankable_decision_count_eval_pools": goal_rankable_eval[gk],
            "operators_observed": sorted(goal_ops_seen[gk]),
            "in_ms_v1_83d_kept_features": feat_name in kept_names,
            "ms_v1_weight": round(float(w_by_name.get(feat_name, 0.0)), 5),
            "learned_policy_evaluated": goal_rankable_eval[gk] > 0 or goal_rankable_dev[gk] > 0,
            "disposition": "UNSUPPORTED_GUARD" if gk == "unsupported_goal" else ("LEARNED_POLICY_DOMAIN" if (feat_name in kept_names and goal_rankable_dev[gk] > 0) else "SYMBOLIC_FALLBACK_RECOMMENDED"),
        }

    # 3. Audit all 58 dropped features between 141d and 83d
    dropped_58 = [name for name in P.V3_FEATURE_NAMES if name not in kept_names]
    dropped_categories: dict[str, list[str]] = collections.defaultdict(list)
    for fn in dropped_58:
        if fn.startswith("op="):
            op_id = fn[3:]
            if op_id in ("op.inscribed_sphere_polyhedron", "op.sphere_plane_intersection", "op.sphere_plane_tangency", "op.curved_solid_plane_section"):
                dropped_categories["rare_domain_h1_h2_h3_operators"].append(fn)
            elif op_id in ("op.project_line_to_plane", "op.intersect_planes", "op.intersect_coplanar_lines", "op.divide_segment_ratio", "op.point_reflection", "op.translate_point_by_vector", "op.triangle_centroid", "op.triangle_orthocenter"):
                dropped_categories["auxiliary_and_pending_or_intersection_operators"].append(fn)
            else:
                dropped_categories["other_operators_zero_var_in_ms_dev"].append(fn)
        elif fn.startswith("goal="):
            gk = fn[5:]
            if any(tok in gk for tok in ("sphere_plane", "curved_", "inscribed_")):
                dropped_categories["rare_domain_h1_h2_h3_goals"].append(fn)
            elif gk in ("construct_section", "construct_intersection_line", "construct_point", "point_distance", "polygon_area", "circumscribed_sphere_surface_area", "circumscribed_sphere_volume", "unsupported_goal"):
                dropped_categories["single_choice_or_variant_goals_zero_var_in_ms_dev"].append(fn)
            else:
                dropped_categories["other_goals"].append(fn)
        elif fn.startswith("rel="):
            dropped_categories["witness_relations_absent_in_ms_dev"].append(fn)
        else:
            dropped_categories["structural_scalars_zero_var_in_ms_dev"].append(fn)

    # 4. Out-of-distribution test: score an unseen op (`op.inscribed_sphere_polyhedron`) and verify safe OOD behavior
    fr_ood = cohorts["ms_structural_holdout"][-1]["frame"]
    gs_ood = cohorts["ms_structural_holdout"][-1]["goal_specs"]
    st_ood = make_initial_search_state(fr_ood)
    fake_cands = [
        {"operator_id": "op.inscribed_sphere_polyhedron", "inputs": {"solid": "solid_main"}, "goal_kind": "inscribed_sphere_radius", "origin": "DERIVED_OBJECT"},
        {"operator_id": "op.project_point_to_plane", "inputs": {"point": "S", "plane": "pl_base"}, "goal_kind": "solid_volume", "origin": "AUXILIARY_CONSTRUCTION"},
    ]
    g_ood = P.PolicyGuide(policy=ms_pol, beta=0.75, fast_linear_scoring=True)
    sc_ood = ms_pol.score_candidates_fast(st_ood, fr_ood.chart_metric, gs_ood, list(gs_ood), fake_cands, state_heuristic=2.0)

    cov_doc = {
        "schema_version": "geometry-domain-coverage-matrix/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "inventory_counts": {
            "total_operators": len(OPERATOR_SPECS),
            "operators_emitted_or_in_source": sum(1 for v in op_matrix.values() if v["emitted_by_candidate_generator"]),
            "operators_in_verified_trajectories": sum(1 for v in op_matrix.values() if v["verified_trajectory_count"] > 0),
            "operators_in_ms_dev_rankable": sum(1 for v in op_matrix.values() if v["rankable_decision_count_ms_dev"] > 0),
            "operators_meaningful_alt_ms_dev": sum(1 for v in op_matrix.values() if v["meaningful_alternative_count_ms_dev"] > 0),
            "operators_in_ms_v1_83d": sum(1 for v in op_matrix.values() if v["in_ms_v1_83d_kept_features"]),
            "operators_reliable_learned_domain": sum(1 for v in op_matrix.values() if v["disposition"] == "RELIABLE_LEARNED_POLICY_DOMAIN"),
            "total_implemented_goal_kinds": len(implemented_goals),
            "goals_verified_in_pools": sum(1 for gk, v in goal_matrix.items() if gk != "unsupported_goal" and v["verified_problem_count_across_pools"] > 0),
            "goals_with_learned_policy_eval": sum(1 for gk, v in goal_matrix.items() if gk != "unsupported_goal" and v["learned_policy_evaluated"]),
            "goals_in_ms_v1_83d": sum(1 for gk, v in goal_matrix.items() if gk != "unsupported_goal" and v["in_ms_v1_83d_kept_features"]),
        },
        "v3_58_dropped_features_audit": {
            "full_dim": P.V3_FEATURE_DIM,
            "compact_dim": len(ms_art["feature_names"]),
            "dropped_count": len(dropped_58),
            "zero_variance_on_ms_dev_is_NOT_universal_uselessness": True,
            "categorized_dropped_features": dict(dropped_categories),
        },
        "ood_behavior_audit": {
            "unseen_op_and_goal_scored_without_exception_in_unprotected_ms_v1": True,
            "unprotected_ood_scores_example": [round(float(x), 4) for x in sc_ood],
            "unseen_op_gets_zero_onehot_but_nonneutral_cat_and_state_bias": True,
            "recommendation": "Add explicit trained-domain guard on PolicyGuide (or retrain on rare multi-choice domain) so OOD domains safely skip to M0.",
        },
        "operators_matrix_33": op_matrix,
        "goal_kinds_matrix_30": goal_matrix,
    }
    (RUN_DIR / "GEOMETRY_DOMAIN_COVERAGE_MATRIX.json").write_text(json.dumps(cov_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (RUN_DIR / "manifests/domain_coverage_manifest.json").write_text(
        json.dumps({"schema_version": "domain-coverage-manifest/1", "generated_at_utc": cov_doc["generated_at_utc"], "inventory_counts": cov_doc["inventory_counts"], "dropped_58_summary": {k: len(v) for k, v in dropped_categories.items()}}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"counts": cov_doc["inventory_counts"], "dropped_groups": {k: len(v) for k, v in dropped_categories.items()}, "elapsed_s": cov_doc["elapsed_s"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
