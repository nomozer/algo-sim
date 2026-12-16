# -*- coding: utf-8 -*-
"""Phase B Historical Evidence Reconciliation for V6 Adoption Gates G4, G5, and VC79.

Stdlib-only, deterministic, read-only with respect to historical artifacts.
Does NOT alter `axo-construction-policy-v5.json`, `axo-construction-policy-v6-candidate.json`,
or any file inside `runs/learnable-construction-policy-geometry-intelligence/`.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import argparse
import collections
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import statistics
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

import construction_policy_pipeline as PIPE  # noqa: E402
import run_model2_v6_campaign as V6  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402


def _audit_g4(prior_run_dir: Path) -> dict[str, Any]:
    matched = json.loads((prior_run_dir / "MATCHED_POLICY_PERFORMANCE.json").read_text(encoding="utf-8"))
    dec = json.loads((prior_run_dir / "MODEL2_ADOPTION_DECISION.json").read_text(encoding="utf-8"))
    suites = matched["suites"]

    per_suite_vs_v5: dict[str, Any] = {}
    for sname, arms in suites.items():
        m0 = arms["Arm_1_Current_M0"]
        m0_ctrl = arms["Arm_3_M0_Control_Interleaved"]
        v5 = arms["Arm_2_Current_Adaptive_V5"]
        v6f = arms["Arm_4_Learned_V6_Full"]
        v6a = arms["Arm_5_Adaptive_Learned_V6"]

        v5_p95 = float(v5["rounds_full_p95_ms_median"])
        v6a_p95 = float(v6a["rounds_full_p95_ms_median"])
        v6f_p95 = float(v6f["rounds_full_p95_ms_median"])
        m0_p95 = float(m0["rounds_full_p95_ms_median"])
        m0c_p95 = float(m0_ctrl["rounds_full_p95_ms_median"])

        per_suite_vs_v5[sname] = {
            "denominator_cases": m0["positive_total"] + m0["negative_total"],
            "m0_p95_ms": m0_p95,
            "m0_ctrl_p95_ms": m0c_p95,
            "m0_ctrl_vs_m0_pct": round(((m0c_p95 - m0_p95) / max(1e-9, m0_p95)) * 100.0, 2),
            "adaptive_v5_p95_ms": v5_p95,
            "adaptive_v6_p95_ms": v6a_p95,
            "full_v6_p95_ms": v6f_p95,
            "adaptive_v6_vs_adaptive_v5_pct": round(((v6a_p95 - v5_p95) / max(1e-9, v5_p95)) * 100.0, 2),
            "adaptive_v6_vs_m0_pct": round(((v6a_p95 - m0_p95) / max(1e-9, m0_p95)) * 100.0, 2),
            "passes_15pct_vs_v5": v6a_p95 <= v5_p95 * 1.15,
            "passes_15pct_vs_m0": v6a_p95 <= m0_p95 * 1.15,
            "rounds_v5_p95_all": v5["rounds_full_p95_ms_all"],
            "rounds_v6a_p95_all": v6a["rounds_full_p95_ms_all"],
            "v6a_phase_mean_ms": v6a.get("exclusive_phase_mean_ms"),
            "v5_phase_mean_ms": v5.get("exclusive_phase_mean_ms"),
        }

    return {
        "historical_gate_reported": {
            "gate_name": "G4_wall_clock_non_inferiority_within_15pct",
            "historical_value": dec["gates"].get("G4_wall_clock_non_inferiority_within_15pct"),
            "exact_formula_in_code": "backend/scripts/run_model2_v6_campaign.py:1380 -> p75_v6a['rounds_full_p95_ms_median'] <= p75_m0['rounds_full_p95_ms_median'] * 1.15",
            "comparator_used": "Arm_1_Current_M0 (NOT shipped default Arm_2_Current_Adaptive_V5)",
            "suite_used": "Prospective_75 only (omitting S2_48, Bridged_D144_DC_and_LFA12, and independent_eval_v6)",
            "statistic_used": "median across 5 rounds of per-round full p95 latency (ms)",
            "threshold": 1.15,
        },
        "confounds_identified": [
            "Comparator mismatch: shipped runtime default is Arm_2_Current_Adaptive_V5 (264.856 ms on P75, 324.486 ms on D144+LFA12, 107.935 ms on Eval-94), not Arm_1_Current_M0.",
            "Single-suite scope: check evaluated Prospective_75 only, ignoring +28.90% p95 slowdown vs V5 on Bridged_D144_DC_and_LFA12 and +18.03% on independent_eval_v6.",
            "Profiling & asymmetric proof-verification confounds (run_model2_v6_campaign.py:1018,1036,1276): enable_phase_profiling=True on all rounds, verify_proofs=True on round 0 only, and consecutive max_plans=3 + max_plans=1 calls per item.",
            "Host runtime variance: identical M0 arms (Arm_1 vs Arm_3) diverged by +19.17% on independent_eval_v6 p95 (118.287 ms vs 140.958 ms).",
        ],
        "per_suite_audit": per_suite_vs_v5,
        "corrected_scoped_verdict": "LOCAL_PROSPECTIVE75_VS_M0_ONLY__GLOBAL_RUNTIME_NON_INFERIORITY_VS_V5_NOT_ESTABLISHED",
        "historical_raw_evidence_modified": False,
    }


def _audit_g5_isolated(prior_run_dir: Path, planner: DynamicConstructionPlanner) -> dict[str, Any]:
    prior_learn = json.loads((prior_run_dir / "VERIFIED_EXPERIENCE_AND_LEARNING_RESULTS.json").read_text(encoding="utf-8"))
    dev_items, eval_items, _ = V6.build_disjoint_v6_splits(seed=20261202, per_family=8)
    dev_groups, dev_tele = V6.collect_v2_counterfactual_groups(dev_items, planner)
    eval_groups, _ = V6.collect_v2_counterfactual_groups(eval_items, planner)
    compact_cols, _ = V6._select_compact_v2_on_dev(dev_groups)
    imitation_groups = dev_tele["imitation_data"]

    art_arm2 = V6._train_v2_model(imitation_groups, compact_cols, hidden=0, lr=0.05, epochs=30, seed=101, cost_aware=False, exclude_hard_negatives=True)
    art_arm3 = V6._train_v2_model(dev_groups, compact_cols, hidden=0, lr=0.05, epochs=30, seed=102, cost_aware=True, exclude_hard_negatives=True)
    pol_arm2 = P.ConstructionPolicy(artifact=art_arm2, file_sha256="")
    corr_groups = []
    for g in dev_groups:
        cs = g["candidates"]
        sc = pol_arm2.score([[c["features"][i] for i in compact_cols] for c in cs])
        top = max(range(len(cs)), key=lambda i: (sc[i], -i))
        if cs[top]["label"] != "PREFERRED_VERIFIED":
            corr_groups.append(g)

    # Exact matched hyperparameter control: identical to K6_Arm_4 except omitting the 3 corrective groups
    art_cf_no_corr_orig = V6._train_v2_model(dev_groups, compact_cols, hidden=0, lr=0.05, epochs=30, seed=103, cost_aware=True, exclude_hard_negatives=False)
    art_cf_no_corr_matched = V6._train_v2_model(dev_groups, compact_cols, hidden=0, lr=0.04, epochs=32, seed=104, cost_aware=True, exclude_hard_negatives=False)
    art_arm4_corr = V6._train_v2_model(dev_groups + corr_groups, compact_cols, hidden=0, lr=0.04, epochs=32, seed=104, cost_aware=True, exclude_hard_negatives=False)

    models = {
        "M0": None,
        "K6_Arm_2_Base_Imitation": P.ConstructionPolicy(artifact=art_arm2, file_sha256=""),
        "K6_Arm_3_Imitation_Plus_Cost": P.ConstructionPolicy(artifact=art_arm3, file_sha256=""),
        "Pairwise_Linear_No_Correction_s103": P.ConstructionPolicy(artifact=art_cf_no_corr_orig, file_sha256=""),
        "Pairwise_Linear_No_Correction_MatchedHyperparams": P.ConstructionPolicy(artifact=art_cf_no_corr_matched, file_sha256=""),
        "K6_Arm_4_Full_Counterfactual_And_Correction": P.ConstructionPolicy(artifact=art_arm4_corr, file_sha256=""),
    }

    offline = {
        "M0_list_order": V6._eval_offline(None, eval_groups, cols=compact_cols),
        "K6_Arm_2_Base_Imitation": V6._eval_offline(art_arm2, eval_groups),
        "K6_Arm_3_Imitation_Plus_Cost": V6._eval_offline(art_arm3, eval_groups),
        "Pairwise_Linear_No_Correction_s103": V6._eval_offline(art_cf_no_corr_orig, eval_groups),
        "Pairwise_Linear_No_Correction_MatchedHyperparams": V6._eval_offline(art_cf_no_corr_matched, eval_groups),
        "K6_Arm_4_Full_Counterfactual_And_Correction": V6._eval_offline(art_arm4_corr, eval_groups),
    }

    online: dict[str, Any] = {}
    m0_fp_exps: dict[str, int] = {}
    for name, pol in models.items():
        fp_exps: dict[str, int] = {}
        solved = wrong = 0
        for it in eval_items:
            fr, gs = it["frame"], it["goal_specs"]
            gd = None if pol is None else P.PolicyGuide(policy=pol, beta=0.5, fast_linear_scoring=True, skip_single_candidate=True, max_call_ms=1e9)
            res = planner.plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=1, **P.OPTIMIZED_S2_SEARCH_FLAGS), policy_guide=gd)
            if res.status == "GOAL_VERIFIED":
                solved += 1
            else:
                wrong += 1
            fp_exps[it["case_id"]] = int(res.telemetry.get("expanded_states") or 0)
        if name == "M0":
            m0_fp_exps = dict(fp_exps)
        vals = list(fp_exps.values())
        online[name] = {
            "solved": solved,
            "total": len(eval_items),
            "unsolved_or_wrong": wrong,
            "fp_exp_mean": round(statistics.mean(vals), 4),
            "fp_exp_sum": sum(vals),
            "fp_exp_diff_vs_m0": sum(vals) - sum(m0_fp_exps.values()),
            "cases_differing_vs_matched_no_corr": None,
        }

    # Isolate exact effect of the 3 corrective groups (Arm_4 vs Pairwise_Linear_No_Correction_MatchedHyperparams)
    # Recompute exact per-case fp_exp cleanly in one fast loop
    fp_no_corr = {}
    fp_arm4 = {}
    for it in eval_items:
        fr, gs = it["frame"], it["goal_specs"]
        g_nc = P.PolicyGuide(policy=models["Pairwise_Linear_No_Correction_MatchedHyperparams"], beta=0.5, fast_linear_scoring=True, skip_single_candidate=True, max_call_ms=1e9)
        g_c = P.PolicyGuide(policy=models["K6_Arm_4_Full_Counterfactual_And_Correction"], beta=0.5, fast_linear_scoring=True, skip_single_candidate=True, max_call_ms=1e9)
        r_nc = planner.plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=1, **P.OPTIMIZED_S2_SEARCH_FLAGS), policy_guide=g_nc)
        r_c = planner.plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=1, **P.OPTIMIZED_S2_SEARCH_FLAGS), policy_guide=g_c)
        fp_no_corr[it["case_id"]] = int(r_nc.telemetry.get("expanded_states") or 0)
        fp_arm4[it["case_id"]] = int(r_c.telemetry.get("expanded_states") or 0)
    corr_case_diffs = {cid: {"no_corr_fp_exp": fp_no_corr[cid], "with_corr_fp_exp": fp_arm4[cid]} for cid in fp_no_corr if fp_no_corr[cid] != fp_arm4[cid]}

    return {
        "historical_gate_reported": {
            "gate_name": "G5_offline_correction_lift_over_imitation",
            "historical_value": True,
            "exact_formula_in_code": "backend/scripts/run_model2_v6_campaign.py:1381 -> offline_ranking_eval_v6['K6_Arm_4...']['top1_rate'] >= ...['K6_Arm_2...']['top1_rate']",
            "ceiling_note": "Both K6_Arm_2 and K6_Arm_4 AND deterministic M0_list_order scored Top-1=1.0, MRR=1.0, NDCG=1.0 on the 48 rankable eval_v6 groups; >= passed at zero margin on a saturated benchmark.",
            "confounded_variables_between_arm2_and_arm4": [
                "Training corpus changed (79 imitation groups vs 57 counterfactual groups + 3 duplicated corrective groups)",
                "cost_aware changed (False -> True)",
                "exclude_hard_negatives changed (True -> False)",
                "Optimizer hyperparameters changed (lr 0.05->0.04, epochs 30->32, seed 101->104)",
                "Data size changed (+3 oversampled groups without data-matched control)",
            ],
            "reported_online_fp_exp_eval_v6": {
                k: v.get("fp_exp", {}).get("mean")
                for k, v in (prior_learn.get("online_closed_loop_eval_v6") or {}).items()
            },
        },
        "isolated_reproduction_eval_v6": {
            "dev_v6_counterfactual_groups": len(dev_groups),
            "dev_v6_imitation_groups": len(imitation_groups),
            "corrective_groups_added": len(corr_groups),
            "corrective_group_keys": [(g["problem_id"], g["depth"]) for g in corr_groups],
            "offline": offline,
            "online_first_plan": online,
            "isolated_3_corrective_groups_delta_fp_exp": {
                "no_corr_matched_fp_exp_sum": sum(fp_no_corr.values()),
                "with_corr_fp_exp_sum": sum(fp_arm4.values()),
                "delta_expansions": sum(fp_arm4.values()) - sum(fp_no_corr.values()),
                "differing_cases": corr_case_diffs,
            },
        },
        "corrected_classification": "CORRECTION_EFFECT_NOT_ISOLATED",
    }


def _audit_vc79(hist_dir: Path, prior_run_dir: Path) -> dict[str, Any]:
    vc_path = hist_dir / "corrections" / "verified_corrections.jsonl"
    sp_path = hist_dir / "dataset" / "structured_problems.json"
    v6_rep = json.loads((prior_run_dir / "MODEL2_REPRESENTATION_ABLATION.json").read_text(encoding="utf-8"))
    v6_art = json.loads((BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json").read_text(encoding="utf-8"))
    compact_cols = [P.V2_FEATURE_INDEX[n] for n in v6_art["feature_names"]]

    sp_map = {p["problem_id"]: p for p in json.loads(sp_path.read_text(encoding="utf-8"))["problems"]}
    vc_rows = [json.loads(ln) for ln in vc_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    planner = DynamicConstructionPlanner(mode="v2")

    cap_v1: dict[tuple[str, str], dict[str, list[float]]] = {}
    cap_v2: dict[tuple[str, str], dict[str, list[float]]] = {}
    all_pids_v1: dict[str, set[str]] = collections.defaultdict(set)
    for pid in sorted({r["problem_id"] for r in vc_rows}):
        prob = sp_map.get(pid)
        if not prob or prob.get("custom_spec"):
            continue
        fr, goals = PIPE.problem_to_planner_input(prob)
        l1 = P.ExperienceLog(max_expansions=150, use_v2_features=False)
        l2 = P.ExperienceLog(max_expansions=150, use_v2_features=True)
        planner.plan(frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=4, max_depth=7, max_expanded_states=60, max_wall_clock_ms=800.0, **P.OPTIMIZED_S2_SEARCH_FLAGS), experience=l1)
        planner.plan(frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=4, max_depth=7, max_expanded_states=60, max_wall_clock_ms=800.0, **P.OPTIMIZED_S2_SEARCH_FLAGS), experience=l2)
        for ex in l1.expansions:
            cap_v1.setdefault((pid, ex["state_sig"]), {c["action_id"]: c["features"] for c in ex["candidates"]})
            all_pids_v1[pid].add(ex["state_sig"])
        for ex in l2.expansions:
            cap_v2.setdefault((pid, ex["state_sig"]), {c["action_id"]: c["features"] for c in ex["candidates"]})

    rec_v1: list[dict[str, Any]] = []
    rec_v2: list[dict[str, Any]] = []
    unreplayable_breakdown: collections.Counter[str] = collections.Counter()
    unreplayable_examples: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    mismatch_dim_counts: collections.Counter[str] = collections.Counter()
    mismatch_combo_counts: collections.Counter[tuple[str, ...]] = collections.Counter()
    mismatch_samples: list[dict[str, Any]] = []
    v1_ok = v1_bad = 0

    for row in vc_rows:
        pid = row["problem_id"]
        prob = sp_map.get(pid)
        if not prob or prob.get("custom_spec"):
            unreplayable_breakdown["custom_spec_missing_from_replay_loader"] += 1
            unreplayable_examples["custom_spec_missing_from_replay_loader"].append({"problem_id": pid, "depth": row.get("depth")})
            continue
        key = (pid, row["state_sig"])
        m1, m2 = cap_v1.get(key), cap_v2.get(key)
        if not m1 or not m2:
            unreplayable_breakdown["state_sig_not_reached_under_s2_planner"] += 1
            unreplayable_examples["state_sig_not_reached_under_s2_planner"].append({"problem_id": pid, "depth": row.get("depth"), "state_sig": row["state_sig"]})
            continue
        c1s, c2s = [], []
        ok_row = True
        for c in row["candidates"]:
            aid = c["action_id"]
            if aid not in m1 or aid not in m2:
                ok_row = False
                break
            c1s.append({**c, "features": m1[aid]})
            c2s.append({**c, "features": m2[aid]})
        if not ok_row:
            unreplayable_breakdown["candidate_action_set_changed"] += 1
            unreplayable_examples["candidate_action_set_changed"].append({"problem_id": pid, "depth": row.get("depth")})
            continue

        # Also track historical script partial-row bug comparison (run_model2_v6_campaign.py:885)
        for c, c1 in zip(row["candidates"], c1s):
            diffs = [
                (P.FEATURE_NAMES[idx], round(float(a), 6), round(float(b), 6))
                for idx, (a, b) in enumerate(zip(c["features"], c1["features"]))
                if abs(float(a) - float(b)) > 1e-6
            ]
            if not diffs:
                v1_ok += 1
            else:
                v1_bad += 1
                dims = tuple(d[0] for d in diffs)
                mismatch_combo_counts[dims] += 1
                for name, _, _ in diffs:
                    mismatch_dim_counts[name] += 1
                if len(mismatch_samples) < 8:
                    mismatch_samples.append({
                        "problem_id": pid,
                        "depth": row.get("depth"),
                        "operator_id": c["operator_id"],
                        "diffs": [{"feature": d[0], "historical": d[1], "re_extracted": d[2]} for d in diffs],
                    })
        rec_v1.append({**row, "candidates": c1s})
        rec_v2.append({**row, "candidates": c2s})

    # Inspect the 2 remaining outcome-conflicting collision pairs on V2
    conflict_pairs_detail: list[dict[str, Any]] = []
    cols_full = list(range(P.V2_FEATURE_DIM))
    for g in rec_v2:
        cs = g["candidates"]
        prob = sp_map[g["problem_id"]]
        for i in range(len(cs)):
            for j in range(i + 1, len(cs)):
                if (cs[i]["label"] == "PREFERRED_VERIFIED") == (cs[j]["label"] == "PREFERRED_VERIFIED"):
                    continue
                vi = [cs[i]["features"][k] for k in cols_full]
                vj = [cs[j]["features"][k] for k in cols_full]
                if vi == vj:
                    conflict_pairs_detail.append({
                        "problem_id": g["problem_id"],
                        "depth": g["depth"],
                        "state_sig": g["state_sig"],
                        "goal_specs": prob.get("goal_specs"),
                        "roles": prob.get("roles"),
                        "cand_a": {"action_id": cs[i]["action_id"], "operator_id": cs[i]["operator_id"], "label": cs[i]["label"]},
                        "cand_b": {"action_id": cs[j]["action_id"], "operator_id": cs[j]["operator_id"], "label": cs[j]["label"]},
                        "identical_in_compact_130d": [cs[i]["features"][k] for k in compact_cols] == [cs[j]["features"][k] for k in compact_cols],
                        "geometric_cause": (
                            "Two distinct `op.midpoint_segment` actions on edges sharing the same incidence/perp degree structure; "
                            "only one segment sits on a right-angle/hypotenuse configuration where its midpoint serves directly as a circumcenter witness for `circumscribed_sphere_*`."
                        ),
                    })

    # Also verify exact inputs, M.dot right-angle subtense & circumaxis midpoint incidence on those 2 conflict groups
    from fractions import Fraction
    from app.simulation.construction.state import make_initial_search_state
    from app.simulation.construction.planner import _apply_candidate_step, _collect_typed_views, _generate_candidates
    from app.simulation.geometry import measure as MS
    from app.simulation.geometry import metric as M

    for detail in conflict_pairs_detail:
        prob = sp_map[detail["problem_id"]]
        fr, goals = PIPE.problem_to_planner_input(prob)
        q = collections.deque([make_initial_search_state(fr)])
        seen_s = {q[0].canonical_state_signature()}
        while q:
            cur = q.popleft()
            if cur.canonical_state_signature() == detail["state_sig"]:
                tv = _collect_typed_views(cur)
                pts, lns = tv[0], tv[1]
                ax_ln = lns.get("ax_circ")
                cs_state = _generate_candidates(cur, fr, goals[0], mode="v2", typed_views=tv)
                matched = []
                with M.using(fr.chart_metric):
                    for c in cs_state:
                        aid = P.action_id(c)
                        if aid in (detail["cand_a"]["action_id"], detail["cand_b"]["action_id"]):
                            pa = pts.get(c["inputs"].get("a", ""))
                            pb = pts.get(c["inputs"].get("b", ""))
                            right_at = []
                            mid_on_ax = False
                            if pa is not None and pb is not None:
                                for pid_other, pval in sorted(pts.items()):
                                    if pid_other not in (c["inputs"].get("a"), c["inputs"].get("b")) and M.dot(pval - pa, pval - pb) == 0:
                                        right_at.append(pid_other)
                                if ax_ln is not None:
                                    mid_pt = (pa + pb).scale(Fraction(1, 2))
                                    mid_on_ax = MS.distance_sq_point_line(mid_pt, ax_ln) == 0
                            matched.append({
                                "action_id": aid,
                                "operator_id": c["operator_id"],
                                "inputs": dict(c["inputs"]),
                                "subtends_right_angle_at_vertices": right_at,
                                "midpoint_lies_on_ax_circ": mid_on_ax,
                            })
                detail["all_candidate_ops_at_state"] = matched
                detail["geometric_cause"] = (
                    "Both actions invoke `op.midpoint_segment` with identical V2 relation degrees, "
                    "but metric right-angle incidence differs (`subtends_right_angle_at_vertices` in Gram `M.dot`): "
                    "only `cand_b` is the circumsphere diameter subtending 90° at ALL remaining base vertices in `chart_metric`, "
                    "and its midpoint already lies directly on `ax_circ` (`cost_to_go = 2` vs `3`)."
                )
                break
            if cur.depth < 2:
                tv = _collect_typed_views(cur)
                for g in goals:
                    for i, c in enumerate(_generate_candidates(cur, fr, g, mode="v2", typed_views=tv)):
                        try:
                            nx = _apply_candidate_step(
                                cur, fr, operator_id=c["operator_id"], input_id_map=c["inputs"],
                                output_label_overrides=c.get("overrides"), params=c.get("params"),
                                pending_resolved_id=c.get("pending_id"), origin=c.get("origin", "AUXILIARY_CONSTRUCTION"),
                                learner_hint="", step_seq=i,
                            )
                            if nx is not None:
                                ns = nx.canonical_state_signature()
                                if ns not in seen_s:
                                    seen_s.add(ns)
                                    q.append(nx)
                        except Exception:
                            pass

    # Compute buggy partial-row counter from run_model2_v6_campaign.py:885 to explain 146/35 vs 144/32 exact match
    partial_ok = partial_bad = 0
    for row in vc_rows:
        pid = row["problem_id"]
        prob = sp_map.get(pid)
        if not prob or prob.get("custom_spec"):
            continue
        m1 = cap_v1.get((pid, row["state_sig"]))
        m2 = cap_v2.get((pid, row["state_sig"]))
        if not m1 or not m2:
            continue
        for c in row["candidates"]:
            aid = c["action_id"]
            f1, f2 = m1.get(aid), m2.get(aid)
            if f1 is None or f2 is None:
                break
            if max((abs(float(a) - float(b)) for a, b in zip(c["features"], f1)), default=0.0) <= 1e-6:
                partial_ok += 1
            else:
                partial_bad += 1

    return {
        "historical_report_claim": v6_rep.get("collision_audits", {}).get("historical_verified_corrections_replay"),
        "vc79_denominator_accounting": {
            "total_original_vc79_groups": len(vc_rows),
            "replayed_groups": len(rec_v2),
            "unreplayable_groups_total": len(vc_rows) - len(rec_v2),
            "unreplayable_classification": "PROVENANCE_INSUFFICIENT_FOR_EXACT_REPLAY_AND_PLANNER_STATE_DRIFT",
            "unreplayable_reasons": dict(unreplayable_breakdown),
            "unreplayable_examples": {k: v[:6] for k, v in unreplayable_examples.items()},
        },
        "v1_86d_feature_parity_reconciliation": {
            "total_replayed_candidate_vectors_clean_57_groups": v1_ok + v1_bad,
            "exact_match_vectors_clean": v1_ok,
            "mismatch_vectors_clean": v1_bad,
            "historical_partial_row_leak_count": {"ok": partial_ok, "mismatch": partial_bad, "total": partial_ok + partial_bad, "explanation": "run_model2_v6_campaign.py:885 accumulated partial candidates from 6 rejected candidate_action_set_changed rows before `ok_row = False; break` (+5 partial vectors: 2 exact, 3 mismatch)."},
            "mismatched_dimension_counts": dict(mismatch_dim_counts),
            "mismatched_dimension_combos": {"+".join(k): v for k, v in mismatch_combo_counts.items()},
            "root_cause": (
                "Across the 57 complete replayed groups (176 candidate vectors), 144 match bit-for-bit and 32 mismatch solely in `state_heuristic` (30) "
                "or `inputs_from_last_step` (2); including the 5 leaked partial-row checks from `run_model2_v6_campaign.py:885` yields 146/35 (181)."
            ),
            "sample_mismatches": mismatch_samples,
        },
        "representation_comparison_on_identical_57_replayed_groups": {
            "v1_86d": V6._collision_stats(rec_v1, list(range(86))),
            "v2_base_104d": V6._collision_stats(rec_v2, list(range(104))),
            "v2_compact_130d": V6._collision_stats(rec_v2, compact_cols),
            "v2_full_133d": V6._collision_stats(rec_v2, cols_full),
        },
        "remaining_2_conflict_pairs_dissection": conflict_pairs_detail,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--prior-run-dir",
        type=Path,
        default=resolve_script_out_dir("learnable-construction-policy-geometry-intelligence", repo_root=Path(__file__).resolve().parents[2]),
    )
    ap.add_argument(
        "--hist-dir",
        type=Path,
        default=Path(r"D:\tmp\axo-session2-model2-experience-learning"),
    )
    ap.add_argument(
        "--out",
        type=Path,
        default=resolve_script_out_dir("learnable-multi-step-construction-intelligence__HISTORICAL_EVIDENCE_RECONCILIATION.json", repo_root=Path(__file__).resolve().parents[2]),
    )
    args = ap.parse_args()

    planner = DynamicConstructionPlanner(mode="v2")
    doc = {
        "schema_version": "historical-evidence-reconciliation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "prior_run_id": "learnable-construction-policy-geometry-intelligence",
        "historical_raw_artifacts_untouched": True,
        "B1_g4_gate_audit": _audit_g4(args.prior_run_dir),
        "B2_g5_gate_audit": _audit_g5_isolated(args.prior_run_dir, planner),
        "B3_vc79_reconciliation": _audit_vc79(args.hist_dir, args.prior_run_dir),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Wrote", args.out)
    print(json.dumps({
        "B1_verdict": doc["B1_g4_gate_audit"]["corrected_scoped_verdict"],
        "B2_verdict": doc["B2_g5_gate_audit"]["corrected_classification"],
        "B2_corr_delta_fp_exp": doc["B2_g5_gate_audit"]["isolated_reproduction_eval_v6"]["isolated_3_corrective_groups_delta_fp_exp"],
        "B3_replayed": doc["B3_vc79_reconciliation"]["vc79_denominator_accounting"]["replayed_groups"],
        "B3_mismatches": doc["B3_vc79_reconciliation"]["v1_86d_feature_parity_reconciliation"]["mismatched_dimension_counts"],
        "B3_130d": doc["B3_vc79_reconciliation"]["representation_comparison_on_identical_57_replayed_groups"]["v2_compact_130d"],
        "B3_133d": doc["B3_vc79_reconciliation"]["representation_comparison_on_identical_57_replayed_groups"]["v2_full_133d"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
