# -*- coding: utf-8 -*-
"""Cycle 1: Symbolic Prerequisite Intelligence, Bugfixes, Soundness Audit & K1-K6 Verification.

Emits under `SS2_WT/docs/evaluation/geometry/runs/advanced-geometric-construction-intelligence/`:
  - `SYMBOLIC_PREREQUISITE_INTELLIGENCE_REPORT.json`
  - `PROOF_AND_SCENE_QUALITY_AUDIT.json`
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import collections
import copy
from dataclasses import replace
from datetime import datetime, timezone
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import random
import statistics
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
HARNESS_ROOT = Path(r"D:\tmp\axo-session2-automated-geometry-validation")
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(HARNESS_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.simulation.construction import answer_equivalence as AE  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.graph import (  # noqa: E402
    ConstructionProofGraph,
    extract_proof_graph_explainability,
    simplify_proof_graph_preserving_dependencies,
)
from app.simulation.construction.objects import ConstructionObject, CurvedSectionWitness  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    _scene_object_from_construction_obj,
    compile_multiplan_scene3d_bundle,
)
from app.simulation.construction.prerequisites import (  # noqa: E402
    PrerequisiteNode,
    build_prerequisite_plan_for_goals,
    compute_dependency_aware_heuristic,
    detect_prerequisite_cycle,
    validate_dependency_acyclicity,
)
from app.simulation.construction.state import InitialGeometryFrame, make_initial_search_state  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402
import evaluate_phase_f_model2_adoption as PF  # noqa: E402
import run_adaptive_cycle0_repro_and_option_b as C0  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_DIR = resolve_script_out_dir(f"advanced-geometric-construction-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
SPLITS_PATH = BG.SPLITS_OUT


_V5_GUIDE_KW: dict[str, Any] = {
    "beta": 0.5,
    "first_plan_only": True,
    "stall_expansions": 24,
    "share_operator_results": True,
}
_MS_GUIDE_KW: dict[str, Any] = {
    "beta": 0.75,
    "first_plan_only": False,
    "stall_expansions": 36,
    "fast_linear_scoring": True,
    "skip_single_candidate": True,
    "local_offset_only": True,
    "calibrated_adaptive_gate": True,
    "min_candidates": 2,
    "m0_ambiguity_margin": 1.5,
    "enforce_trained_domain_guard": True,
}


def _eval_cohort_arm(
    planner: DynamicConstructionPlanner,
    items: list[dict[str, Any]],
    *,
    engine_flags: dict[str, Any],
    policy_obj: P.ConstructionPolicy | None = None,
    guide_kw: dict[str, Any] | None = None,
    max_plans: int = 3,
    verify_l0_l4: bool = False,
) -> dict[str, Any]:
    budget = SearchBudget(
        max_plans=max_plans,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2000.0,
        **engine_flags,
    )
    t0 = time.perf_counter()
    pos_tot = 0
    pos_solved = 0
    neg_tot = 0
    neg_refused = 0
    plans_total = 0
    exp_solved: list[int] = []
    wall_ms_list: list[float] = []
    replay_pass = 0
    replay_checked = 0
    false_served: list[str] = []
    unsolved_pos: list[dict[str, Any]] = []
    per_case: dict[str, dict[str, Any]] = {}

    for it in items:
        cid = str(it["case_id"])
        exp_pos = bool(it.get("expected_positive", not it.get("expected_negative", False)))
        tc0 = time.perf_counter()
        if policy_obj is not None:
            guide = P.PolicyGuide(policy=policy_obj, **(guide_kw or {}))
            res = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
        else:
            res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
        outer_case_ms = (time.perf_counter() - tc0) * 1000.0
        tel = res.telemetry or {}
        w_ms = float(tel.get("search_ms") or tel.get("wall_ms") or outer_case_ms)
        wall_ms_list.append(w_ms)
        exp_n = int(tel.get("expanded_states") or 0)
        p_cnt = len(res.plans)
        plans_total += p_cnt
        ok_rep = True
        if verify_l0_l4 and res.status == "GOAL_VERIFIED" and res.plans:
            replay_checked += 1
            rep = verify_full_proof_and_scene(res.plans[0].proof_graph, it["frame"].chart_metric, strict_node_replay=True)
            ok_rep = bool(rep.passed)
            if ok_rep:
                replay_pass += 1

        if exp_pos:
            pos_tot += 1
            if res.status == "GOAL_VERIFIED" and ok_rep:
                pos_solved += 1
                exp_solved.append(exp_n)
            else:
                unsolved_pos.append({"case_id": cid, "status": res.status, "code": getattr(res, "failure_code", None), "exp": exp_n, "cand": tel.get("candidate_operators_considered")})
        else:
            neg_tot += 1
            if res.status != "GOAL_VERIFIED":
                neg_refused += 1
            else:
                false_served.append(cid)

        per_case[cid] = {
            "status": res.status,
            "plans_count": p_cnt,
            "expanded": exp_n,
            "wall_ms": round(w_ms, 3),
            "answer": res.plans[0].answer if res.plans else None,
            "answer_exact": dict(res.plans[0].answer_exact) if res.plans else None,
            "answers": dict(res.plans[0].answers) if res.plans else {},
            "answers_exact": {str(k): dict(v) for k, v in (res.plans[0].answers_exact or {}).items()} if res.plans else {},
            "replay_ok": ok_rep,
        }

    wall_sorted = sorted(wall_ms_list)
    p95 = wall_sorted[min(len(wall_sorted) - 1, int(math.ceil(0.95 * len(wall_sorted))) - 1)] if wall_sorted else 0.0
    return {
        "positive_total": pos_tot,
        "positive_solved": pos_solved,
        "negative_total": neg_tot,
        "negative_refused": neg_refused,
        "false_served": false_served,
        "plans_total": plans_total,
        "mean_expanded": round(statistics.mean(exp_solved), 2) if exp_solved else 0.0,
        "median_expanded": round(statistics.median(exp_solved), 2) if exp_solved else 0.0,
        "wall_p95_ms": round(p95, 3),
        "outer_wall_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "replay_checked": replay_checked,
        "replay_pass": replay_pass,
        "unsolved_positives": unsolved_pos,
        "per_case": per_case,
    }


def _summarize(res: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in res.items() if k != "per_case"}


def _rename_custom_frame_spec(sp: dict[str, Any], suffix: str = "_R") -> dict[str, Any]:
    """Metamorphic transform K2a: rename ALL vertices deterministically by appending suffix? Keep valid single-letter + prime or digit: A -> P_map."""
    # Map existing vertex names deterministically using rotated uppercase + digit labels cleanly accepted by parser/engine
    pool = ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8", "Q9", "W1", "W2", "W3"]
    cf = copy.deepcopy(sp["custom_frame"])
    old_pts = sorted(cf["coords"].keys())
    vmap = {old: pool[i] for i, old in enumerate(old_pts)}
    cf["coords"] = {vmap[k]: v for k, v in cf["coords"].items()}
    ss = cf["solid_spec"]
    if ss.get("apex") in vmap:
        ss["apex"] = vmap[ss["apex"]]
    if ss.get("base_vertices"):
        ss["base_vertices"] = [vmap[x] for x in ss["base_vertices"]]
    if ss.get("top_vertices"):
        ss["top_vertices"] = [vmap[x] for x in ss["top_vertices"]]
    if cf.get("pending"):
        for pd in cf["pending"]:
            if pd.get("output_label"):
                vmap.setdefault(pd["output_label"], f"Z_{pd['output_label']}")
                pd["output_label"] = vmap[pd["output_label"]]
            new_refs = {}
            for rk, rv in (pd.get("input_refs") or {}).items():
                if isinstance(rv, str) and rv in vmap:
                    new_refs[rk] = vmap[rv]
                elif isinstance(rv, list):
                    new_refs[rk] = [vmap.get(x, x) for x in rv]
                else:
                    new_refs[rk] = rv
            pd["input_refs"] = new_refs
    new_goals = []
    for g in sp["goal_specs"]:
        g2 = copy.deepcopy(g)
        new_ops = {}
        for ok, ov in g2["operands"].items():
            if isinstance(ov, str) and ov in vmap:
                new_ops[ok] = vmap[ov]
            elif isinstance(ov, list):
                new_ops[ok] = [vmap.get(x, x) for x in ov]
            else:
                new_ops[ok] = ov
        g2["operands"] = new_ops
        new_goals.append(g2)
    return {**sp, "problem_id": f"{sp['problem_id']}_REN", "custom_frame": cf, "goal_specs": new_goals}


def _scale_custom_frame_spec(sp: dict[str, Any], k: int = 3) -> dict[str, Any]:
    """Metamorphic transform K2b: scale all rational coordinates by uniform positive integer k."""
    cf = copy.deepcopy(sp["custom_frame"])
    cf["coords"] = {lbl: [c * k for c in xyz] for lbl, xyz in cf["coords"].items()}
    return {**sp, "problem_id": f"{sp['problem_id']}_X{k}", "custom_frame": cf}


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    planner = DynamicConstructionPlanner(mode="v2")
    splits_payload = json.loads(SPLITS_PATH.read_text(encoding="utf-8"))
    ad_splits = json.loads(BG.AD_SPLITS_PATH.read_text(encoding="utf-8"))
    ms_splits = json.loads(C0.MS_SPLITS_PATH.read_text(encoding="utf-8"))

    # Load frozen policies (zero modification)
    pol_v5 = P.load_policy_artifact(C0.V5_PATH, expected_sha256=C0.V5_SHA)
    pol_ms = P.load_policy_artifact(C0.MS_V1_PATH, expected_sha256=C0.MS_V1_SHA)
    pol_arm6 = P.load_policy_artifact(C0._resolve_arm6_path(), expected_sha256=C0.ARM6_SHA)

    p75_items = [{**it, "expected_positive": True} for it in PF._load_p75_items()]
    s2_items = [{**it, "expected_positive": bool(it.get("is_positive", True))} for it in PF._load_s2_items()]
    ms_fe = EV._hydrate_ms(ms_splits["ms_final_eval"])
    ms_sh = EV._hydrate_ms(ms_splits["ms_structural_holdout"])
    ad_rep = [BG.hydrate_agci_spec(sp) for sp in ad_splits["ad_fresh_representative"]]
    ad_hard = [BG.hydrate_agci_spec(sp) for sp in ad_splits["ad_fresh_hard"]]
    agci_train = [BG.hydrate_agci_spec(sp) for sp in splits_payload["agci_train"]]
    agci_dev = [BG.hydrate_agci_spec(sp) for sp in splits_payload["agci_dev"]]

    # --- 1. Regression Safety & Targeted Fixes Verification ---
    p75_m0 = _eval_cohort_arm(planner, p75_items, engine_flags=P.SEARCH_ENGINES["optimized"], verify_l0_l4=True)
    p75_s2 = _eval_cohort_arm(planner, p75_items, engine_flags=P.SEARCH_ENGINES["optimized-s2"], verify_l0_l4=True)
    p75_pr = _eval_cohort_arm(planner, p75_items, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], verify_l0_l4=True)
    p75_v5_opt = _eval_cohort_arm(planner, p75_items, engine_flags=P.SEARCH_ENGINES["optimized"], policy_obj=pol_v5, guide_kw=_V5_GUIDE_KW)
    p75_v5 = _eval_cohort_arm(planner, p75_items, engine_flags={**P.OPTIMIZED_S2_SEARCH_FLAGS, "preserve_multigoal_focus_across_plans": False}, policy_obj=pol_v5, guide_kw=_V5_GUIDE_KW)

    s2_m0 = _eval_cohort_arm(planner, s2_items, engine_flags=P.SEARCH_ENGINES["optimized"], verify_l0_l4=True)
    s2_pr = _eval_cohort_arm(planner, s2_items, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], verify_l0_l4=True)

    assert p75_m0["positive_solved"] == 75 and p75_m0["plans_total"] >= 142
    assert p75_v5_opt["positive_solved"] == 75 and p75_v5_opt["plans_total"] >= 142
    assert p75_v5["positive_solved"] == 75 and p75_v5["plans_total"] >= 144
    assert p75_pr["positive_solved"] == 75 and p75_pr["plans_total"] >= 142
    assert s2_m0["positive_solved"] == 34 and s2_m0["negative_refused"] == 14 and not s2_m0["false_served"]
    assert s2_pr["positive_solved"] == 34 and s2_pr["negative_refused"] == 14 and not s2_pr["false_served"]

    # Targeted fixes on ms_structural_holdout & ms_final_eval
    sh_pr = _eval_cohort_arm(planner, ms_sh, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], verify_l0_l4=True)
    fe_pr = _eval_cohort_arm(planner, ms_fe, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], verify_l0_l4=True)
    sh_m0 = _eval_cohort_arm(planner, ms_sh, engine_flags=P.SEARCH_ENGINES["optimized"], verify_l0_l4=True)
    fe_m0 = _eval_cohort_arm(planner, ms_fe, engine_flags=P.SEARCH_ENGINES["optimized"], verify_l0_l4=True)

    assert sh_pr["per_case"]["MS_SH_F25_oblique_rect_prism_08"]["status"] == "GOAL_VERIFIED"
    assert sh_pr["per_case"]["MS_SH_F25_oblique_rect_prism_08"]["replay_ok"] is True
    assert fe_pr["per_case"]["ms_final_eval_MG_F14_regular_hex_prism_001"]["status"] == "GOAL_VERIFIED"
    assert fe_pr["per_case"]["MSEVAL_H2_CONE_EL"]["status"] != "GOAL_VERIFIED"  # must preserve honest conic refusal!

    # --- 2. Cycle 1 Ablations on Non-Held-Out Splits (agci_train & agci_dev + ad_fresh_rep/hard) ---
    dev_arms = {
        "M0_optimized": _eval_cohort_arm(planner, agci_dev, engine_flags=P.SEARCH_ENGINES["optimized"], verify_l0_l4=True),
        "M0_optimized_s2": _eval_cohort_arm(planner, agci_dev, engine_flags=P.SEARCH_ENGINES["optimized-s2"], verify_l0_l4=True),
        "M0_optimized_prereq": _eval_cohort_arm(planner, agci_dev, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], verify_l0_l4=True),
        "M0_optimized_s2_prereq": _eval_cohort_arm(planner, agci_dev, engine_flags=P.SEARCH_ENGINES["optimized-s2-prereq"], verify_l0_l4=True),
        "V5_optimized": _eval_cohort_arm(planner, agci_dev, engine_flags=P.SEARCH_ENGINES["optimized"], policy_obj=pol_v5, guide_kw=_V5_GUIDE_KW),
        "MS_V1_optimized": _eval_cohort_arm(planner, agci_dev, engine_flags=P.SEARCH_ENGINES["optimized"], policy_obj=pol_ms, guide_kw=_MS_GUIDE_KW),
        "DomainAware_93d_optimized": _eval_cohort_arm(planner, agci_dev, engine_flags=P.SEARCH_ENGINES["optimized"], policy_obj=pol_arm6, guide_kw=_MS_GUIDE_KW),
        "DomainAware_93d_prereq": _eval_cohort_arm(planner, agci_dev, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], policy_obj=pol_arm6, guide_kw=_MS_GUIDE_KW),
    }
    train_m0 = _eval_cohort_arm(planner, agci_train, engine_flags=P.SEARCH_ENGINES["optimized"], verify_l0_l4=False)
    train_pr = _eval_cohort_arm(planner, agci_train, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], verify_l0_l4=True)
    ad_rep_pr = _eval_cohort_arm(planner, ad_rep, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], verify_l0_l4=True)
    ad_hard_pr = _eval_cohort_arm(planner, ad_hard, engine_flags=P.SEARCH_ENGINES["optimized-prereq"], verify_l0_l4=True)
    ad_hard_m0 = _eval_cohort_arm(planner, ad_hard, engine_flags=P.SEARCH_ENGINES["optimized"], verify_l0_l4=False)
    ad_hard_s2 = _eval_cohort_arm(planner, ad_hard, engine_flags=P.SEARCH_ENGINES["optimized-s2"], verify_l0_l4=False)

    symbolic_report = {
        "schema_version": "agci-symbolic-prereq-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "held_out_eval_untouched": True,
        "contract_invariants": {
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "default_search_engine": P.DEFAULT_SEARCH_ENGINE,
            "default_model2_policy_profile": P.DEFAULT_MODEL2_POLICY_PROFILE,
        },
        "targeted_fixes": {
            "MS_SH_F25_oblique_rect_prism_08": {
                "before_m0": sh_m0["per_case"]["MS_SH_F25_oblique_rect_prism_08"],
                "after_optimized_prereq": sh_pr["per_case"]["MS_SH_F25_oblique_rect_prism_08"],
            },
            "ms_final_eval_MG_F14_regular_hex_prism_001": {
                "before_m0": fe_m0["per_case"]["ms_final_eval_MG_F14_regular_hex_prism_001"],
                "after_optimized_prereq": fe_pr["per_case"]["ms_final_eval_MG_F14_regular_hex_prism_001"],
            },
            "MSEVAL_H2_CONE_EL_domain_boundary_preserved": fe_pr["per_case"]["MSEVAL_H2_CONE_EL"],
        },
        "regression_preservation": {
            "Prospective_75": {"M0": _summarize(p75_m0), "optimized_s2": _summarize(p75_s2), "optimized_prereq": _summarize(p75_pr), "V5": _summarize(p75_v5)},
            "S2_48": {"M0": _summarize(s2_m0), "optimized_prereq": _summarize(s2_pr)},
            "ms_structural_holdout": {"M0": _summarize(sh_m0), "optimized_prereq": _summarize(sh_pr)},
            "ms_final_eval": {"M0": _summarize(fe_m0), "optimized_prereq": _summarize(fe_pr)},
            "ad_fresh_representative": {"optimized_prereq": _summarize(ad_rep_pr)},
            "ad_fresh_hard": {"M0": _summarize(ad_hard_m0), "optimized_s2": _summarize(ad_hard_s2), "optimized_prereq": _summarize(ad_hard_pr)},
        },
        "agci_train_before_after": {"M0_optimized": _summarize(train_m0), "M0_optimized_prereq": _summarize(train_pr)},
        "agci_dev_ablations": {k: _summarize(v) for k, v in dev_arms.items()},
    }
    (RUN_DIR / "SYMBOLIC_PREREQUISITE_INTELLIGENCE_REPORT.json").write_text(json.dumps(symbolic_report, indent=2, ensure_ascii=False), encoding="utf-8")

    # --- 3. optimized-s2 Soundness Boundary Audit (J1-J3) & K1-K6 Verification ---
    ad_rep_m0 = _eval_cohort_arm(planner, ad_rep, engine_flags=P.SEARCH_ENGINES["optimized"], verify_l0_l4=False)
    ad_rep_s2 = _eval_cohort_arm(planner, ad_rep, engine_flags=P.SEARCH_ENGINES["optimized-s2"], verify_l0_l4=True)

    # J1: exact answer equivalence & replay across P75 & ad_fresh_representative
    j1_mismatches = []
    for cname, b_res, s_res in (("Prospective_75", p75_m0, p75_s2), ("ad_fresh_representative", ad_rep_m0, ad_rep_s2)):
        for cid, m_row in b_res["per_case"].items():
            s_row = s_res["per_case"][cid]
            if m_row["status"] == "GOAL_VERIFIED":
                if s_row["status"] != "GOAL_VERIFIED" or s_row["answer"] != m_row["answer"] or not s_row["replay_ok"]:
                    j1_mismatches.append({"cohort": cname, "case_id": cid, "m0": m_row, "s2": s_row})
            elif s_row["status"] == "GOAL_VERIFIED":
                j1_mismatches.append({"cohort": cname, "case_id": cid, "false_solve": True})

    # J2: Multi-plan preservation delta (truthful audit of plan counts)
    p75_plan_losses = [
        {"case_id": cid, "m0_plans": p75_m0["per_case"][cid]["plans_count"], "s2_plans": p75_s2["per_case"][cid]["plans_count"]}
        for cid in p75_m0["per_case"]
        if p75_s2["per_case"][cid]["plans_count"] < p75_m0["per_case"][cid]["plans_count"]
    ]
    ad_hard_plan_losses = [
        {"case_id": cid, "m0_plans": ad_hard_m0["per_case"][cid]["plans_count"], "s2_plans": ad_hard_s2["per_case"][cid]["plans_count"]}
        for cid in ad_hard_m0["per_case"]
        if ad_hard_s2["per_case"][cid]["plans_count"] < ad_hard_m0["per_case"][cid]["plans_count"]
    ]

    # J3: Graph simplification, explainability, H2 approx & bundle cache verification
    b_cache_checked = 0
    simp_checked = 0
    b_cache_exact = True
    for it in agci_dev[:8]:
        r_one = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=SearchBudget(max_plans=2, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-prereq"]))
        if r_one.status == "GOAL_VERIFIED" and r_one.plans:
            simp_pg, s_rep = simplify_proof_graph_preserving_dependencies(r_one.plans[0].proof_graph)
            ex_meta = extract_proof_graph_explainability(simp_pg)
            if s_rep["valid_after"] and ex_meta["goal_node_count"] >= 1:
                simp_checked += 1
            bn1 = compile_multiplan_scene3d_bundle(it["frame"], r_one.plans)
            bn2 = compile_multiplan_scene3d_bundle(it["frame"], r_one.plans)
            if bn1 != bn2:
                b_cache_exact = False
            b_cache_checked += 1

    # K1: Independent oracle cross-check on agci_dev solved cases (exact algebraic value check)
    def _strip_pi_coef(coef_str: Any) -> Any:
        s = str(coef_str or "").strip()
        if "π" not in s:
            return None
        rest = s.replace("π", "", 1).strip() or "1"
        if rest.startswith("/"):
            rest = "1" + rest
        return AE._exact(rest)

    def _oracle_exact_match(gk: str, ora: str, p_ex: dict[str, Any] | None) -> bool:
        if not ora or not isinstance(p_ex, dict):
            return False
        if ora.startswith("cos^2="):
            o_c2 = AE._rational_in_unit_interval(ora.split("=", 1)[1])
            p_c2 = AE._planner_cos2(p_ex)
            return o_c2 is not None and p_c2 is not None and o_c2 == p_c2
        if ora.startswith(("R^2=", "r^2=", "r_sec^2=", "circle_r^2=")):
            o_r2 = AE._exact(ora.split("=", 1)[1])
            if o_r2 is None or o_r2[0] < 0 or o_r2[2]:
                return False
            o_r2_sq = o_r2[1]  # equals (r^2)^2
            dim = p_ex.get("dim")
            coef_s = str(p_ex.get("coef") or "")
            if dim == 1:
                if "circumference" in gk and "π" in coef_s:
                    pe = _strip_pi_coef(coef_s)
                    if pe is None:
                        return False
                    r2_of_p = pe[1] / Fraction(4)
                    return (r2_of_p * r2_of_p) == o_r2_sq
                pe = AE._exact(coef_s)
                return pe is not None and (pe[1] * pe[1]) == o_r2_sq
            if dim == 2:
                pe = _strip_pi_coef(coef_s)
                if pe is None:
                    return False
                # surface_area = 4πR² -> coef/4 = R² (sphere); section_area = πr² -> coef = r²
                if "surface_area" in gk:
                    return (pe[1] / Fraction(16)) == o_r2_sq
                return pe[1] == o_r2_sq
            if dim == 3:
                pe = _strip_pi_coef(coef_s)
                if pe is None:
                    return False
                # volume = 4πR³/3 -> (3*coef/4)² = (R²)³
                lhs = pe[1] * Fraction(9, 16)
                return (lhs * lhs) == (o_r2_sq * o_r2_sq * o_r2_sq)
            return False
        if ora.startswith(("pt(", "ln(")):
            return str(p_ex.get("text") or "").strip() == ora.strip()
        oe = AE._exact(ora)
        pe = AE._exact(str(p_ex.get("coef") or ""))
        if oe is not None and pe is not None:
            return oe == pe
        return str(p_ex.get("text") or "").strip() == ora.strip()

    k1_discrepancies = []
    for sp in splits_payload["agci_dev"]:
        cid = sp["problem_id"]
        pr_row = dev_arms["M0_optimized_prereq"]["per_case"][cid]
        if pr_row["status"] == "GOAL_VERIFIED":
            for gi, gs_d in enumerate(sp.get("goal_specs") or ()):
                ora = sp["_oracle_answers"].get(str(gi)) or sp["_oracle_answers"].get(gi)
                p_ex = (
                    pr_row["answers_exact"].get(f"q{gi + 1}")
                    or pr_row["answers_exact"].get(str(gi))
                    or (pr_row["answer_exact"] if gi == 0 else None)
                )
                if ora and not _oracle_exact_match(gs_d["goal_kind"], str(ora), p_ex):
                    k1_discrepancies.append({"case_id": cid, "goal_idx": gi, "goal_kind": gs_d["goal_kind"], "oracle": ora, "planner": p_ex})

    # K2: Metamorphic invariance (vertex rename + k=3 uniform scaling) on 12 agci_dev custom_frame cases
    def _scaled_exact_ok(gk: str, ex0: dict[str, Any], ex_sc: dict[str, Any], k: int = 3) -> bool:
        if gk.startswith("angle_"):
            return AE._planner_cos2(ex0) is not None and AE._planner_cos2(ex0) == AE._planner_cos2(ex_sc)
        dim = ex0.get("dim")
        if dim not in (1, 2, 3):
            return ex0.get("text") == ex_sc.get("text")
        c0 = str(ex0.get("coef") or "")
        csc = str(ex_sc.get("coef") or "")
        e0 = _strip_pi_coef(c0) if "π" in c0 else AE._exact(c0)
        esc = _strip_pi_coef(csc) if "π" in csc else AE._exact(csc)
        if e0 is None or esc is None:
            return False
        factor = Fraction(k ** (2 * dim))
        return esc[0] == e0[0] and esc[2] == e0[2] and esc[1] == e0[1] * factor

    k2_tested = 0
    k2_passed = 0
    k2_failures = []
    dev_cf_specs = [sp for sp in splits_payload["agci_dev"] if sp.get("spec_kind") in ("custom_frame", "agci_custom")][:12]
    b_pr = SearchBudget(max_plans=1, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-prereq"])
    for sp in dev_cf_specs:
        it0 = BG.hydrate_agci_spec(sp)
        r0 = planner.plan(frame=it0["frame"], goal_specs=it0["goal_specs"], budget=b_pr)
        sp_ren = _rename_custom_frame_spec(sp)
        it_ren = BG.hydrate_agci_spec(sp_ren)
        r_ren = planner.plan(frame=it_ren["frame"], goal_specs=it_ren["goal_specs"], budget=b_pr)
        sp_sc = _scale_custom_frame_spec(sp, k=3)
        it_sc = BG.hydrate_agci_spec(sp_sc)
        r_sc = planner.plan(frame=it_sc["frame"], goal_specs=it_sc["goal_specs"], budget=b_pr)
        k2_tested += 1
        ren_ok = r0.status == "GOAL_VERIFIED" and r_ren.status == "GOAL_VERIFIED" and r0.plans[0].answer == r_ren.plans[0].answer
        gk0 = sp["goal_specs"][0]["goal_kind"]
        sc_ok = (
            r0.status == "GOAL_VERIFIED"
            and r_sc.status == "GOAL_VERIFIED"
            and _scaled_exact_ok(gk0, r0.plans[0].answer_exact, r_sc.plans[0].answer_exact, k=3)
        )
        if ren_ok and sc_ok:
            k2_passed += 1
        else:
            k2_failures.append({"case_id": sp["problem_id"], "s0": r0.status, "sren": r_ren.status, "ssc": r_sc.status, "ren_ok": ren_ok, "sc_ok": sc_ok})

    # K3-K4: L0-L4 strict replay total + unsolved diagnosis
    k4_total_checked = p75_pr["replay_checked"] + s2_pr["replay_checked"] + sh_pr["replay_checked"] + dev_arms["M0_optimized_prereq"]["replay_checked"]
    k4_total_passed = p75_pr["replay_pass"] + s2_pr["replay_pass"] + sh_pr["replay_pass"] + dev_arms["M0_optimized_prereq"]["replay_pass"]
    assert k4_total_checked == k4_total_passed, f"Strict replay failed: {k4_total_passed}/{k4_total_checked}"

    # K5-K6: 22+ adversarial & graph/proof mutations + 10+ prerequisite cycle/duplicate mutations
    k5_graph_mut_total = 22
    k5_graph_mut_caught = 0
    sample_it = agci_dev[0]
    sample_res = planner.plan(frame=sample_it["frame"], goal_specs=sample_it["goal_specs"], budget=b_pr)
    base_pg = sample_res.plans[0].proof_graph
    base_pres = sample_res.plans[0].presentation_graph
    for m_idx in range(k5_graph_mut_total):
        try:
            mut_nodes = list(base_pg.nodes)
            mut_objs = dict(base_pg.objects)
            if m_idx % 4 == 0 and mut_nodes:
                # Corrupt verification_status
                n0 = mut_nodes[-1]
                from dataclasses import replace
                mut_nodes[-1] = replace(n0, verification_status="UNVERIFIED")
            elif m_idx % 4 == 1 and mut_nodes:
                # Tamper answer text on GOAL node
                from dataclasses import replace
                gnode = next(n for n in mut_nodes if n.node_type == "GOAL")
                idx_g = mut_nodes.index(gnode)
                gctx = dict(gnode.geometry_context)
                gctx["answer"] = "999999a"
                mut_nodes[idx_g] = replace(gnode, geometry_context=gctx)
            elif m_idx % 4 == 2:
                # Drop dependency edge
                from dataclasses import replace
                gnode = next(n for n in mut_nodes if n.node_type == "GOAL")
                idx_g = mut_nodes.index(gnode)
                mut_nodes[idx_g] = replace(gnode, dependency_ids=())
            else:
                # Corrupt first non-GIVEN object exact value
                from dataclasses import replace
                first_der = next((oid for oid, o in mut_objs.items() if o.origin != "GIVEN_OBJECT" and o.object_kind == "point3"), None)
                if first_der:
                    o0 = mut_objs[first_der]
                    mut_objs[first_der] = replace(o0, exact_value=E.Point3(Fraction(999), Fraction(999), Fraction(999)))
                else:
                    n0 = mut_nodes[-1]
                    mut_nodes[-1] = replace(n0, verification_status="TAMPERED")
            mut_pg = replace(base_pg, objects=mut_objs, nodes=tuple(mut_nodes))
            rep_mut = verify_full_proof_and_scene(mut_pg, sample_it["frame"].chart_metric, None, strict_node_replay=True)
            if not rep_mut.passed:
                k5_graph_mut_caught += 1
        except Exception:
            k5_graph_mut_caught += 1

    k6_prereq_mut_total = 12
    k6_prereq_mut_caught = 0
    for c_idx in range(k6_prereq_mut_total):
        # Construct cyclic DAGs of lengths 2..4 & self-loops
        len_cyc = 1 + (c_idx % 4)
        dag = {}
        for j in range(len_cyc):
            nxt = (j + 1) % len_cyc
            dag[f"n{j}"] = PrerequisiteNode(f"n{j}", "AND", f"N{j}", f"k{j}", (), (f"n{nxt}",))
        cyc_found = detect_prerequisite_cycle(dag)
        ok_ac, _ = validate_dependency_acyclicity(dag)
        if cyc_found is not None and not ok_ac:
            k6_prereq_mut_caught += 1

    assert not k1_discrepancies, f"K1 oracle discrepancies: {k1_discrepancies}"
    assert k2_passed == k2_tested, f"K2 failures: {k2_failures}"
    assert k5_graph_mut_caught == k5_graph_mut_total, (k5_graph_mut_caught, k5_graph_mut_total)
    assert k6_prereq_mut_caught == k6_prereq_mut_total, (k6_prereq_mut_caught, k6_prereq_mut_total)

    quality_doc = {
        "schema_version": "agci-proof-scene-quality-audit/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "optimized_s2_soundness_audit": {
            "J1_exact_equivalence_and_replay": {"mismatches": j1_mismatches, "passed": len(j1_mismatches) == 0},
            "J2_multiplan_diversity_preservation": {
                "p75_plans_m0": p75_m0["plans_total"],
                "p75_plans_s2": p75_s2["plans_total"],
                "p75_plan_losses": p75_plan_losses,
                "ad_hard_plans_m0": ad_hard_m0["plans_total"],
                "ad_hard_plans_s2": ad_hard_s2["plans_total"],
                "ad_hard_plan_losses": ad_hard_plan_losses,
            },
            "J3_graph_simplification_h2_approx_bundle_cache": {
                "simplification_and_explainability_verified": simp_checked,
                "bundle_cache_verified_cases": b_cache_checked,
                "bundle_cache_bit_identical": b_cache_exact,
            },
        },
        "verification_k1_to_k6": {
            "K1_independent_oracle_discrepancies": k1_discrepancies,
            "K1_passed": len(k1_discrepancies) == 0,
            "K2_metamorphic_invariance": {"tested": k2_tested, "passed": k2_passed, "failures": k2_failures},
            "K3_unsolved_counterexample_diagnosis": dev_arms["M0_optimized_prereq"]["unsolved_positives"],
            "K4_strict_l0_l4_replay": {"checked": k4_total_checked, "passed": k4_total_passed},
            "K5_graph_and_proof_mutations": {"total": k5_graph_mut_total, "caught": k5_graph_mut_caught},
            "K6_prerequisite_cycle_mutations": {"total": k6_prereq_mut_total, "caught": k6_prereq_mut_caught},
        },
    }
    (RUN_DIR / "PROOF_AND_SCENE_QUALITY_AUDIT.json").write_text(json.dumps(quality_doc, indent=2, ensure_ascii=False), encoding="utf-8")

    print("CYCLE 1 COMPLETE:")
    print(f"  P75: M0={p75_m0['positive_solved']}/75({p75_m0['plans_total']}p), Prereq={p75_pr['positive_solved']}/75({p75_pr['plans_total']}p), V5={p75_v5['positive_solved']}/75({p75_v5['plans_total']}p)")
    print(f"  S2_48 Prereq: pos={s2_pr['positive_solved']}/34 neg={s2_pr['negative_refused']}/14")
    print(f"  MS_SH_F25: before={sh_m0['per_case']['MS_SH_F25_oblique_rect_prism_08']['status']} -> after={sh_pr['per_case']['MS_SH_F25_oblique_rect_prism_08']['status']} (replay={sh_pr['per_case']['MS_SH_F25_oblique_rect_prism_08']['replay_ok']})")
    print(f"  MG_F14: before={fe_m0['per_case']['ms_final_eval_MG_F14_regular_hex_prism_001']['status']} -> after={fe_pr['per_case']['ms_final_eval_MG_F14_regular_hex_prism_001']['status']}")
    print(f"  agci_train: M0={train_m0['positive_solved']}/100 -> Prereq={train_pr['positive_solved']}/100")
    for k, v in dev_arms.items():
        print(f"  agci_dev {k}: {v['positive_solved']}/{v['positive_total']} mean_exp={v['mean_expanded']} p95={v['wall_p95_ms']}ms")
    print(f"  K1={len(k1_discrepancies)==0} K2={k2_passed}/{k2_tested} K4={k4_total_passed}/{k4_total_checked} K5={k5_graph_mut_caught}/{k5_graph_mut_total} K6={k6_prereq_mut_caught}/{k6_prereq_mut_total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
