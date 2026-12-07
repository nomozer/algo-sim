# -*- coding: utf-8 -*-
"""Workstream D: Witness-Only Causal & Trajectory-Parity Verification."""
from __future__ import annotations

from fractions import Fraction
import json
import sys
from pathlib import Path
from typing import Any
from unittest.mock import patch

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cinsl_common as CC  # noqa: E402
from app.simulation.geometry import exact as E, metric as M, section as S  # noqa: E402


def _coprime_metric_realizations() -> list[dict[str, Any]]:
    """Generate two distinct coprime non-orthogonal realizations of the same abstract pyramid/prism structure."""
    realizations: list[dict[str, Any]] = []
    # Realization 1: orthonormal scaled metric g = diag(4, 9, 25) -> coprime sqrt(4)=2, sqrt(9)=3, sqrt(25)=5
    # Realization 2: sheared coprime SPD metric with off-diagonal dot product (g01=2, g00=9, g11=13, g22=17)
    specs = [
        (
            "COPRIME_DIAG_2_3_5",
            ((Fraction(4), Fraction(0), Fraction(0)), (Fraction(0), Fraction(9), Fraction(0)), (Fraction(0), Fraction(0), Fraction(25))),
            (("4", "0", "0"), ("0", "9", "0"), ("0", "0", "25")),
        ),
        (
            "COPRIME_SHEARED_SPD",
            ((Fraction(9), Fraction(2), Fraction(0)), (Fraction(2), Fraction(13), Fraction(1)), (Fraction(0), Fraction(1), Fraction(17))),
            (("9", "2", "0"), ("2", "13", "1"), ("0", "1", "17")),
        ),
    ]
    pts = {
        "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
        "B": E.Vec3(Fraction(1), Fraction(0), Fraction(0)),
        "C": E.Vec3(Fraction(0), Fraction(1), Fraction(0)),
        "S": E.Vec3(Fraction(0), Fraction(0), Fraction(1)),
    }
    poly = S.Polyhedron(
        vertices=(pts["A"], pts["B"], pts["C"], pts["S"]),
        faces=((0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3)),
    )
    for label, g_rows, g_strs in specs:
        cm = M.Metric(g=g_rows)
        segs = {f"seg_{u}_{v}": E.Segment3.between(pts[u], pts[v]) for u, v in (("A", "B"), ("B", "C"), ("C", "A"), ("S", "A"), ("S", "B"), ("S", "C"))}
        lns = {f"ln_{u}_{v}": E.Line3.through(pts[u], pts[v]) for u, v in (("A", "B"), ("B", "C"), ("C", "A"), ("S", "A"), ("S", "B"), ("S", "C"))}
        with M.using(cm):
            pls = {
                "day_ABC": E.Plane3.through(pts["A"], pts["B"], pts["C"]),
                "mp_SBC": E.Plane3.through(pts["S"], pts["B"], pts["C"]),
                "mp_SAB": E.Plane3.through(pts["S"], pts["A"], pts["B"]),
                "mp_SAC": E.Plane3.through(pts["S"], pts["A"], pts["C"]),
            }
        fr = CC.ST.InitialGeometryFrame(
            case_id=label,
            problem_text=f"Coprime metric realization {label} pyramid S.ABC",
            length_unit="a",
            chart_metric=cm,
            chart_metric_strs=g_strs,
            points=pts,
            lines=lns,
            segments=segs,
            planes=pls,
            polyhedron=poly,
            given_relations=(),
            source_fact_refs={"solid": ("s1",)},
            pending_constructions=(),
        )
        gs = (
            CC.GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),
            CC.GoalSpec("angle_plane_plane", {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}, "a"),
        )
        realizations.append({"case_id": label, "cohort": "CoprimeMetricRealizations", "frame": fr, "goal_specs": gs, "expected_positive": True})
    return realizations


def main() -> None:
    dirs = CC.ensure_dirs()
    pools = CC.SRFRA.load_regression_pools()
    dev185 = list(pools["development_185"])
    cppfv = [c for c in CC.load_blind_cohort(CC.CPPFV_IH_PATH, "CPPFV_17_POS") if c["expected_positive"]]

    # Gather canonical representatives across ALL supported positive goal families present in dev185 + cppfv
    family_reps: dict[str, dict[str, Any]] = {}
    for item in dev185 + cppfv:
        if item.get("frame") is None or not item.get("expected_positive", True):
            continue
        for g in item["goal_specs"]:
            gk = g.goal_kind
            if gk != "unsupported_goal" and gk not in family_reps:
                family_reps[gk] = item

    probe_items: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for gk, it in sorted(family_reps.items()):
        cid = str(it["case_id"])
        if cid not in seen_ids:
            probe_items.append({**it, "probe_tag": f"family:{gk}"})
            seen_ids.add(cid)
    for it in cppfv:
        cid = str(it["case_id"])
        if cid not in seen_ids:
            probe_items.append({**it, "probe_tag": "cppfv_pos"})
            seen_ids.add(cid)
    probe_items.extend([{**it, "probe_tag": "coprime_frame"} for it in _coprime_metric_realizations()])

    planner = CC.DynamicConstructionPlanner(mode="v2")
    gf = CC.CPPFV.guide_factory(CC.CPPFV.REL98_PROFILE)
    budget = CC.SearchBudget(**CC.CPPFV.BUDGET_COMMON, **CC.POL.SEARCH_ENGINES["optimized-s2-cpseq"])

    scalar_call_count_when_false = 0
    orig_format_angle = CC.OP._format_angle_answer

    def _spied_format_angle(*a: Any, **kw: Any) -> str:
        nonlocal scalar_call_count_when_false
        scalar_call_count_when_false += 1
        return orig_format_angle(*a, **kw)

    rows: list[dict[str, Any]] = []
    parity_matches = 0
    l0_l4_witness_pass = 0
    empty_answer_pass = 0
    scalar_zero_leak_cases = 0

    for it in probe_items:
        cid = str(it["case_id"])
        fr = it["frame"]
        gs = it["goal_specs"]
        res_true = planner.plan(frame=fr, goal_specs=gs, budget=budget, policy_guide=gf(), compute_scalar_answer=True)

        calls_before = scalar_call_count_when_false
        with patch.object(CC.OP, "_format_angle_answer", side_effect=_spied_format_angle):
            res_false = planner.plan(frame=fr, goal_specs=gs, budget=budget, policy_guide=gf(), compute_scalar_answer=False)
        calls_delta = scalar_call_count_when_false - calls_before

        ok_status = res_true.status == res_false.status == "GOAL_VERIFIED"
        ok_exp = res_true.telemetry.get("expanded_states") == res_false.telemetry.get("expanded_states")
        ok_ops = (
            res_true.best_plan is not None
            and res_false.best_plan is not None
            and list(res_true.best_plan.operator_lineage) == list(res_false.best_plan.operator_lineage)
        )
        ok_plans_count = len(res_true.plans) == len(res_false.plans)
        ok_witness_empty = (
            res_false.best_plan is not None
            and res_false.best_plan.answer == ""
            and all(v == "" for v in res_false.best_plan.answers.values())
            and all(
                bool(gn.geometry_context.get("witness_only"))
                for gn in res_false.best_plan.proof_graph.nodes
                if gn.node_type == "GOAL"
            )
        )
        ok_no_scalar_fmt = calls_delta == 0

        l0_l4_ok = False
        if res_false.best_plan is not None:
            pg = res_false.best_plan.proof_graph
            pres = res_false.best_plan.presentation_graph
            sc = CC.PA.compile_proof_graph_to_scene3d(fr, pg, pres)
            rep = CC.VR.verify_full_proof_and_scene(pg, fr.chart_metric, scene3d=sc, strict_node_replay=True, replay_cache=None)
            l0_l4_ok = bool(rep.passed)

        traj_parity = bool(ok_status and ok_exp and ok_ops and ok_plans_count)
        if traj_parity:
            parity_matches += 1
        if l0_l4_ok:
            l0_l4_witness_pass += 1
        if ok_witness_empty:
            empty_answer_pass += 1
        if ok_no_scalar_fmt:
            scalar_zero_leak_cases += 1

        rows.append(
            {
                "case_id": cid,
                "probe_tag": it["probe_tag"],
                "goal_kinds": [g.goal_kind for g in gs],
                "status_true": res_true.status,
                "status_false": res_false.status,
                "expanded_true": res_true.telemetry.get("expanded_states"),
                "expanded_false": res_false.telemetry.get("expanded_states"),
                "plans_true": len(res_true.plans),
                "plans_false": len(res_false.plans),
                "trajectory_parity": traj_parity,
                "witness_only_empty_answers": ok_witness_empty,
                "scalar_angle_fmt_calls": calls_delta,
                "l0_l4_strict_replay_passed": l0_l4_ok,
                "true_answer_sample": res_true.best_plan.answer if res_true.best_plan else None,
            }
        )

    out = {
        "schema_version": "cinsl-witness-only-causal-verification/1",
        "campaign_id": CC.RUN_ID,
        "goal_families_covered": sorted(family_reps.keys()),
        "goal_families_count": len(family_reps),
        "total_cases_verified": len(rows),
        "trajectory_parity_matches": parity_matches,
        "witness_only_empty_answer_cases": empty_answer_pass,
        "l0_l4_strict_replay_passed": l0_l4_witness_pass,
        "scalar_angle_format_calls_total": scalar_call_count_when_false,
        "zero_scalar_format_leak_cases": scalar_zero_leak_cases,
        "all_verified": (
            parity_matches == len(rows)
            and empty_answer_pass == len(rows)
            and l0_l4_witness_pass == len(rows)
            and scalar_call_count_when_false == 0
        ),
        "cases": rows,
    }
    out_p = dirs["artifacts"] / "WITNESS_ONLY_CAUSAL_VERIFICATION.json"
    CC.write_json_clean(out_p, out)
    print(json.dumps({k: v for k, v in out.items() if k not in ("cases", "goal_families_covered")}, indent=2))


if __name__ == "__main__":
    main()
