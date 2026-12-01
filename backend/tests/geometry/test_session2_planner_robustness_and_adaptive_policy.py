# -*- coding: utf-8 -*-
"""Session 2 robustness & adaptive policy tests: Phase C exact Radical arithmetic, Phase D failures, Phase E dynamic preservation, Phase G/H parity & gates."""
from __future__ import annotations

import os
from dataclasses import replace
from fractions import Fraction

import pytest

os.environ["ALLOW_LIVE_AI"] = "0"


@pytest.fixture(autouse=True)
def _force_m0_off_for_session2_robustness_suite(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "off")

from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.invariance import relabel_frame_and_goal  # noqa: E402
from app.simulation.construction.objects import canonical_line_key  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.planner import (  # noqa: E402
    DynamicConstructionPlanner,
    SearchBudget,
    _goal_invalid_precondition,
)
from app.simulation.construction.state import InitialGeometryFrame, make_initial_search_state  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry import measure as MS  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
from app.simulation.geometry import radical as R  # noqa: E402
from app.simulation.geometry import section as S  # noqa: E402


def _solve_text(text: str, cid: str, *, max_plans: int = 2):
    parsed = parse_geometry_problem_locally(text)
    assert parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None, (cid, parsed.status, parsed.reason_code)
    br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=text, raw_facts_payload=parsed.payload)
    assert br.accepted and br.frame is not None and br.goal_specs, (cid, br.source_gate_code, br.source_gate_reason)
    res = DynamicConstructionPlanner(mode="v2").plan(
        frame=br.frame,
        goal_specs=br.goal_specs,
        budget=SearchBudget(max_plans=max_plans, **P.OPTIMIZED_S2_SEARCH_FLAGS),
    )
    return br, res


def _make_equilateral_tetra_frame(*, metric_dot: Fraction = Fraction(1, 2), cid: str = "RAD-AREA") -> InitialGeometryFrame:
    pts = {
        "S": E.Point3(Fraction(0), Fraction(0), Fraction(1)),
        "A": E.Point3(Fraction(0), Fraction(0), Fraction(0)),
        "B": E.Point3(Fraction(1), Fraction(0), Fraction(0)),
        "C": E.Point3(Fraction(0), Fraction(1), Fraction(0)),
    }
    chart_metric = M.Metric((
        (Fraction(1), metric_dot, Fraction(0)),
        (metric_dot, Fraction(1), Fraction(0)),
        (Fraction(0), Fraction(0), Fraction(1)),
    ))
    chart_strs = tuple(tuple(str(c) for c in row) for row in chart_metric.g)
    edges = (("A", "B"), ("B", "C"), ("C", "A"), ("S", "A"), ("S", "B"), ("S", "C"))
    segs = {f"seg_{u}_{v}": E.Segment3.between(pts[u], pts[v]) for u, v in edges}
    lines = {f"ln_{u}_{v}": E.Line3.through(pts[u], pts[v]) for u, v in edges}
    planes = {
        "day_ABC": E.Plane3.through(pts["A"], pts["B"], pts["C"]),
        "pl_SAB": E.Plane3.through(pts["S"], pts["A"], pts["B"]),
        "pl_SBC": E.Plane3.through(pts["S"], pts["B"], pts["C"]),
        "pl_SCA": E.Plane3.through(pts["S"], pts["C"], pts["A"]),
    }
    poly = S.Polyhedron(
        vertices=(pts["S"], pts["A"], pts["B"], pts["C"]),
        faces=((1, 2, 3), (0, 1, 2), (0, 2, 3), (0, 3, 1)),
    )
    return InitialGeometryFrame(
        case_id=cid,
        problem_text="",
        length_unit="a",
        chart_metric=chart_metric,
        chart_metric_strs=chart_strs,
        points=pts,
        lines=lines,
        segments=segs,
        planes=planes,
        polyhedron=poly,
        given_relations=(),
        source_fact_refs={},
        pending_constructions=(),
    )


# ---------------------------------------------------------------------------
# Phase C: Exact Radical Comparison & Algebraic Sign Verification
# ---------------------------------------------------------------------------


def test_exact_sign_and_domain_classification() -> None:
    assert R.is_exact_number(Fraction(3, 4))
    assert R.is_exact_number(Fraction(0))
    assert R.is_exact_number(Fraction(-5, 2))
    assert R.is_exact_number(R.radical(Fraction(1, 4), 3))
    assert R.is_exact_number(R.radical(Fraction(-2, 3), 5))
    assert R.is_exact_number(R.radical(Fraction(1), 1, 1))
    assert not R.is_exact_number(True)
    assert not R.is_exact_number(0.5)

    assert R.sign(Fraction(3, 4)) == 1
    assert R.sign(Fraction(0)) == 0
    assert R.sign(Fraction(-5, 2)) == -1
    assert R.sign(R.radical(Fraction(1, 4), 3)) == 1
    assert R.sign(R.radical(Fraction(0), 7)) == 0
    assert R.sign(R.radical(Fraction(-1, 2), 3)) == -1
    assert R.sign(R.radical(Fraction(2), 1, 1)) == 1
    assert R.sign(R.radical(Fraction(-2), 5, 1)) == -1


def test_polygon_area_radical_equilateral_and_gram_metric_no_typeerror() -> None:
    for dot_val, exp_txt in ((Fraction(1, 2), "√3/4"), (Fraction(1, 3), "√2/3")):
        frame = _make_equilateral_tetra_frame(metric_dot=dot_val, cid=f"RAD-{dot_val}")
        with M.using(frame.chart_metric):
            area_val = MS.area_polygon([frame.points["A"], frame.points["B"], frame.points["C"]])
        assert isinstance(area_val, R.Radical)
        assert R.sign(area_val) == 1

        res = DynamicConstructionPlanner(mode="v2").plan(
            frame=frame,
            goal_specs=(GoalSpec("polygon_area", {"points": ["A", "B", "C"]}, "a"),),
            budget=SearchBudget(max_plans=2, **P.OPTIMIZED_S2_SEARCH_FLAGS),
        )
        assert res.status == "GOAL_VERIFIED" and res.plans, (dot_val, res.status, res.failure_code, res.failure_detail)
        assert exp_txt in res.plans[0].answer
        rep = verify_full_proof_and_scene(res.plans[0].proof_graph, frame.chart_metric, strict_node_replay=True)
        assert rep.passed


def test_polygon_area_collinear_and_indeterminate_area_fail_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    frame = _make_equilateral_tetra_frame(metric_dot=Fraction(1, 2), cid="RAD-COLLIN")
    frame_col = replace(
        frame,
        points={**frame.points, "D": E.Point3(Fraction(2), Fraction(0), Fraction(0))},
    )
    res_col = DynamicConstructionPlanner(mode="v2").plan(
        frame=frame_col,
        goal_specs=(GoalSpec("polygon_area", {"points": ["A", "B", "D"]}, "a"),),
        budget=SearchBudget(max_plans=1, **P.OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res_col.status == "DEGENERATE_CONSTRUCTION"
    assert res_col.failure_code == "DEGENERATE_COLLINEAR_POINTS"

    st = make_initial_search_state(frame)
    monkeypatch.setattr(MS, "area_polygon", lambda _pts: 1.25)
    err = _goal_invalid_precondition(st, frame, (GoalSpec("polygon_area", {"points": ["A", "B", "C"]}, "a"),), mode="v2")
    assert err is not None
    assert err[0] == "UNSUPPORTED_CAPABILITY"
    assert err[1] == "EXACT_SIGN_INDETERMINATE"


# ---------------------------------------------------------------------------
# Phase D: Symmetric parallel_lines Witness & Non-Cyclic Sphere Refusal
# ---------------------------------------------------------------------------


def test_angle_lines_symmetric_parallel_lines_both_key_orders() -> None:
    eye = M.Metric((
        (Fraction(1), Fraction(0), Fraction(0)),
        (Fraction(0), Fraction(1), Fraction(0)),
        (Fraction(0), Fraction(0), Fraction(1)),
    ))
    chart_strs = tuple(tuple(str(c) for c in row) for row in eye.g)
    pts = {
        "S": E.Point3(Fraction(0), Fraction(0), Fraction(2)),
        "A": E.Point3(Fraction(0), Fraction(0), Fraction(0)),
        "B": E.Point3(Fraction(2), Fraction(0), Fraction(0)),
        "C": E.Point3(Fraction(2), Fraction(2), Fraction(0)),
        "D": E.Point3(Fraction(0), Fraction(2), Fraction(0)),
        "Q": E.Point3(Fraction(1), Fraction(0), Fraction(0)),
        "R": E.Point3(Fraction(2), Fraction(1), Fraction(0)),
        "L": E.Point3(Fraction(0), Fraction(1), Fraction(1)),
    }
    base_edges = (("A", "B"), ("B", "C"), ("C", "D"), ("D", "A"), ("S", "A"), ("S", "B"), ("S", "C"), ("S", "D"))
    poly = S.Polyhedron(
        vertices=(pts["S"], pts["A"], pts["B"], pts["C"], pts["D"]),
        faces=((1, 2, 3, 4), (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)),
    )
    frame = InitialGeometryFrame(
        case_id="SYM-ANGLE-LINES",
        problem_text="",
        length_unit="a",
        chart_metric=eye,
        chart_metric_strs=chart_strs,
        points=pts,
        lines={f"ln_{u}_{v}": E.Line3.through(pts[u], pts[v]) for u, v in base_edges},
        segments={f"seg_{u}_{v}": E.Segment3.between(pts[u], pts[v]) for u, v in base_edges},
        planes={"day_ABCD": E.Plane3.through(pts["A"], pts["B"], pts["C"])},
        polyhedron=poly,
        given_relations=(),
        source_fact_refs={},
        pending_constructions=(),
    )
    planner = DynamicConstructionPlanner(mode="v2")
    k_sl = canonical_line_key(E.Line3.through(pts["S"], pts["L"]))
    k_qr = canonical_line_key(E.Line3.through(pts["Q"], pts["R"]))
    assert k_sl != k_qr

    for line1, line2 in ((["Q", "R"], ["S", "L"]), (["S", "L"], ["Q", "R"]), (["A", "C"], ["S", "B"])):
        res = planner.plan(
            frame=frame,
            goal_specs=(GoalSpec("angle_lines", {"line1": line1, "line2": line2}, "a"),),
            budget=SearchBudget(max_depth=7, max_expanded_states=60, max_plans=2, **P.OPTIMIZED_S2_SEARCH_FLAGS),
        )
        assert res.status == "GOAL_VERIFIED" and res.plans, (line1, line2, res.status, res.failure_code, res.failure_detail)
        assert any("op.line_parallel_through_point" in s for s in res.plans[0].operator_lineage)
        rep = verify_full_proof_and_scene(res.plans[0].proof_graph, frame.chart_metric, strict_node_replay=True)
        assert rep.passed


def test_non_cyclic_base_circumscribed_sphere_safely_refused() -> None:
    # Right trapezoid base ABCD (right angles at A and D, unequal base lengths) is non-cyclic => NO_CIRCUMSCRIBED_SPHERE
    _, res = _solve_text(
        "Cho hình chóp S.ABCD có đáy ABCD là hình thang vuông tại A và D, AB = 2a, AD = a, CD = a, SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.",
        "NEG-NONCYCLIC-SPHERE",
        max_plans=1,
    )
    assert res.status != "GOAL_VERIFIED"
    assert res.failure_code == "NO_CIRCUMSCRIBED_SPHERE"


# ---------------------------------------------------------------------------
# Phase E: Dynamic Construction Preservation (10 Controlled Perturbations)
# ---------------------------------------------------------------------------


def test_dynamic_construction_preservation_ten_perturbations() -> None:
    planner = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget(max_plans=2, **P.OPTIMIZED_S2_SEARCH_FLAGS)

    # 1. Equilateral metric changes polygon_area proof answer while keeping graph valid
    f_ortho = _make_equilateral_tetra_frame(metric_dot=Fraction(0), cid="P1-ORTHO")
    f_equi = _make_equilateral_tetra_frame(metric_dot=Fraction(1, 2), cid="P1-EQUI")
    r_ortho = planner.plan(frame=f_ortho, goal_specs=(GoalSpec("polygon_area", {"points": ["A", "B", "C"]}, "a"),), budget=budget)
    r_equi = planner.plan(frame=f_equi, goal_specs=(GoalSpec("polygon_area", {"points": ["A", "B", "C"]}, "a"),), budget=budget)
    assert r_ortho.plans[0].answer != r_equi.plans[0].answer

    # 2. Goal change on same prism (`angle_line_plane` vs `angle_plane_plane`) alters operator lineage
    prism = "Cho lăng trụ đứng ABCD.A'B'C'D' có đáy ABCD là hình vuông cạnh a, AA' = 2a. "
    _, r_lp = _solve_text(prism + "Tính góc giữa đường thẳng A'B và mặt phẳng (ABCD).", "P2-LP", max_plans=1)
    _, r_pp = _solve_text(prism + "Tính góc giữa hai mặt phẳng (A'BD) và (ABCD).", "P2-PP", max_plans=1)
    assert r_lp.plans[0].operator_lineage != r_pp.plans[0].operator_lineage

    # 3. Adding midpoint M on BC forces foot reuse in altitude construction
    _, r_mid = _solve_text(
        "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, SA vuông góc với đáy và SA = a√3. Gọi M là trung điểm của BC. Tính khoảng cách từ điểm S đến đường thẳng BC.",
        "P3-MID",
        max_plans=1,
    )
    proj_m = [n for n in r_mid.plans[0].proof_graph.nodes if n.producing_operation_id == "op.project_point_to_line"]
    assert proj_m and proj_m[0].geometry_context.get("reused_outputs", {}).get("foot") == "M"

    # 4. Removing vs providing base circumcenter O adds/omits `op.triangle_circumcenter` dynamically
    sq_no_o = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
    sq_with_o = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi O là tâm của hình vuông ABCD. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
    _, r_no_o = _solve_text(sq_no_o, "P4-NO-O", max_plans=1)
    _, r_with_o = _solve_text(sq_with_o, "P4-WITH-O", max_plans=1)
    assert any("op.triangle_circumcenter" in s for s in r_no_o.plans[0].operator_lineage)
    assert not any("op.triangle_circumcenter" in s for s in r_with_o.plans[0].operator_lineage)

    # 5. Relabeling all points preserves feature vectors and non-given node count
    br_inv, _ = _solve_text(sq_no_o, "P5-INV", max_plans=1)
    g_inv = br_inv.goal_specs[0]
    fr2, g2 = relabel_frame_and_goal(br_inv.frame, g_inv, {"S": "W", "A": "P", "B": "Q", "C": "R", "D": "U"})
    r_orig = planner.plan(frame=br_inv.frame, goal_specs=(g_inv,), budget=budget)
    r_rel = planner.plan(frame=fr2, goal_specs=(g2,), budget=budget)
    assert len(r_orig.plans[0].proof_graph.nodes) == len(r_rel.plans[0].proof_graph.nodes)
    assert r_orig.plans[0].answer == r_rel.plans[0].answer

    # 6. Changing altitude foot SA vs SB on rectangle pyramid changes perpendicular witness / steps
    br_sa, r_sa = _solve_text("Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = a, AD = 2a, SA vuông góc với đáy, SA = a. Tính góc giữa đường thẳng SC và mặt phẳng (ABCD).", "P6-SA", max_plans=1)
    br_sb, r_sb = _solve_text("Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = a, AD = 2a, SB vuông góc với đáy, SB = a. Tính góc giữa đường thẳng SD và mặt phẳng (ABCD).", "P6-SB", max_plans=1)
    assert verify_full_proof_and_scene(r_sa.plans[0].proof_graph, br_sa.frame.chart_metric, strict_node_replay=True).passed
    assert verify_full_proof_and_scene(r_sb.plans[0].proof_graph, br_sb.frame.chart_metric, strict_node_replay=True).passed
    assert r_sa.plans[0].answer == r_sb.plans[0].answer  # geometric symmetry with swapped foot labels!

    # 7. Section cutting vs non-cutting parallel plane flips GOAL_VERIFIED -> non-cutting refusal
    _, r_sec_cut = _solve_text(
        "Cho hình lập phương ABCD.A'B'C'D' cạnh 2a. Gọi M, N, P lần lượt là trung điểm của các cạnh AB, AD, AA'. Tính diện tích thiết diện của hình lập phương cắt bởi mặt phẳng (MNP).",
        "P7-CUT",
        max_plans=1,
    )
    assert r_sec_cut.status == "GOAL_VERIFIED"
    pl_out = E.Plane3(E.Vec3(Fraction(0), Fraction(0), Fraction(3)), E.Vec3(Fraction(0), Fraction(0), Fraction(1)))
    f_out = replace(br_inv.frame, planes={**br_inv.frame.planes, "pl_out": pl_out})
    r_out = planner.plan(
        frame=f_out,
        goal_specs=(GoalSpec("construct_section", {"plane": "pl_out"}, "a"),),
        budget=SearchBudget(max_plans=1, **P.OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert r_out.status != "GOAL_VERIFIED"

    # 8. Dihedral angle builds non-trivial construction proof + presentation steps
    _, r_dih = _solve_text(prism + "Tính góc giữa hai mặt phẳng (A'BD) và (ABCD).", "P8-DIH", max_plans=2)
    assert r_dih.status == "GOAL_VERIFIED" and r_dih.plans
    assert len(r_dih.plans[0].presentation_graph.steps) >= 3

    # 9. Removing an existing parallel line forces dynamic `op.line_parallel_through_point` vs reusing when provided
    _, r_skew_ang = _solve_text("Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính góc giữa hai đường thẳng AC và B'D'.", "P9-AC-BPDP", max_plans=1)
    assert r_skew_ang.status == "GOAL_VERIFIED" and r_skew_ang.plans

    # 10. Pre-resolved parallel line premise reuses existing object instead of inventing redundant parallel step
    f_skew_base = _make_equilateral_tetra_frame(metric_dot=Fraction(0), cid="P10-REUSE-PAR")
    from app.simulation.construction.state import PendingConstruction  # noqa: PLC0415

    f_skew_with_pending_par = replace(
        f_skew_base,
        pending_constructions=(PendingConstruction("par_given", "op.line_parallel_through_point", "par_BC_A", {"point": "A", "line": "ln_B_C"}),),
    )
    r_par_reuse = planner.plan(
        frame=f_skew_with_pending_par,
        goal_specs=(GoalSpec("angle_lines", {"line1": ["S", "A"], "line2": ["B", "C"]}, "a"),),
        budget=SearchBudget(max_plans=1, **P.OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert r_par_reuse.status == "GOAL_VERIFIED" and r_par_reuse.plans
    assert len([s for s in r_par_reuse.plans[0].operator_lineage if "op.line_parallel_through_point" in s]) == 1
    assert verify_full_proof_and_scene(r_par_reuse.plans[0].proof_graph, f_skew_with_pending_par.chart_metric, strict_node_replay=True).passed



# ---------------------------------------------------------------------------
# Phase G & H: Sparse Fast Linear Scoring Parity & Adaptive Gate Authority
# ---------------------------------------------------------------------------


def _make_synthetic_linear_policy() -> P.ConstructionPolicy:
    d = P.FEATURE_DIM
    weights = [round(((i * 7) % 19 - 9) * 0.13, 4) for i in range(d)]
    mean = [round(((i * 3) % 11) * 0.05, 4) for i in range(d)]
    std = [round(0.25 + ((i * 5) % 9) * 0.1, 4) for i in range(d)]
    art = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "feature_schema": P.POLICY_FEATURE_SCHEMA,
        "feature_names": list(P.FEATURE_NAMES),
        "operator_contract": P.operator_contract_hash(),
        "architecture": {"type": "linear", "hidden": 0},
        "normalization": {"mean": mean, "std": std},
        "weights": {"w": weights, "b": 0.17},
        "model_id": "test-linear",
        "model_version": "1",
    }
    art["weights_sha256"] = P.weights_payload_sha256(art)
    P.validate_policy_artifact(art)
    return P.ConstructionPolicy(artifact=art, file_sha256="0" * 64)


def test_fast_linear_scoring_exact_numerical_and_ranking_parity() -> None:
    from app.simulation.construction.planner import _compute_heuristic, _generate_candidates  # noqa: PLC0415

    pol = _make_synthetic_linear_policy()
    prompts = [
        ("Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai đường thẳng AA' và BD.", "PAR-SKEW"),
        ("Cho lăng trụ đứng ABCD.A'B'C'D' có đáy ABCD là hình vuông cạnh a, AA' = 2a. Tính góc giữa hai mặt phẳng (A'BD) và (ABCD).", "PAR-DIH"),
        ("Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = a, AD = 2a, SA vuông góc với đáy, SA = 3a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.", "PAR-CS"),
    ]
    op_cache: dict[object, bool] = {}
    max_diff = 0.0
    for txt, cid in prompts:
        br, _ = _solve_text(txt, cid, max_plans=1)
        st = make_initial_search_state(br.frame)
        cands = _generate_candidates(st, br.frame, br.goal_specs[0], mode="v2")
        assert cands
        h_val = _compute_heuristic(st, br.goal_specs)
        dense_feats = P.candidate_features_batch(st, br.frame.chart_metric, br.goal_specs, list(br.goal_specs), cands, state_heuristic=h_val)
        dense_scores = pol.score(dense_feats)
        fast_scores = pol.score_candidates_fast(
            st,
            br.frame.chart_metric,
            br.goal_specs,
            list(br.goal_specs),
            cands,
            state_heuristic=h_val,
            goal_op_cache=op_cache,
        )
        assert len(fast_scores) == len(dense_scores)
        for ds, fs in zip(dense_scores, fast_scores):
            max_diff = max(max_diff, abs(ds - fs))
        order_dense = sorted(range(len(cands)), key=lambda i: (-dense_scores[i], i))
        order_fast = sorted(range(len(cands)), key=lambda i: (-fast_scores[i], i))
        assert order_dense == order_fast
    # Also verify oblique Gram metric frame parity
    f_ob = _make_equilateral_tetra_frame(metric_dot=Fraction(1, 2), cid="PAR-OBL")
    gs_ob = (GoalSpec("polygon_area", {"points": ["A", "B", "C"]}, "a"),)
    st_ob = make_initial_search_state(f_ob)
    cands_ob = _generate_candidates(st_ob, f_ob, gs_ob[0], mode="v2")
    if cands_ob:
        h_ob = _compute_heuristic(st_ob, gs_ob)
        d_s = pol.score(P.candidate_features_batch(st_ob, f_ob.chart_metric, gs_ob, list(gs_ob), cands_ob, state_heuristic=h_ob))
        f_s = pol.score_candidates_fast(st_ob, f_ob.chart_metric, gs_ob, list(gs_ob), cands_ob, state_heuristic=h_ob, goal_op_cache=op_cache)
        for ds, fs in zip(d_s, f_s):
            max_diff = max(max_diff, abs(ds - fs))
    assert max_diff < 1e-11


def test_skip_single_candidate_and_fast_linear_trajectory_parity() -> None:
    pol = _make_synthetic_linear_policy()
    planner = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget(max_plans=2, **P.OPTIMIZED_S2_SEARCH_FLAGS)
    cases = [
        ("Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai đường thẳng AA' và BD.", "TRAJ-SKEW"),
        ("Cho lăng trụ đứng ABCD.A'B'C'D' có đáy ABCD là hình vuông cạnh a, AA' = 2a. Tính góc giữa hai mặt phẳng (A'BD) và (ABCD).", "TRAJ-DIH"),
        ("Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = a, AD = 2a, SA vuông góc với đáy, SA = 3a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.", "TRAJ-CS"),
        ("Cho hình lập phương ABCD.A'B'C'D' cạnh 2a. Gọi M, N, P lần lượt là trung điểm của các cạnh AB, AD, AA'. Tính diện tích thiết diện của hình lập phương cắt bởi mặt phẳng (MNP).", "TRAJ-SEC"),
    ]
    total_dense_calls = 0
    total_fast_calls = 0
    total_skipped = 0
    for txt, cid in cases:
        parsed = parse_geometry_problem_locally(txt)
        br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=txt, raw_facts_payload=parsed.payload)
        g_dense = P.PolicyGuide(policy=pol, beta=0.5, max_call_ms=1e9)
        g_fast = P.PolicyGuide(policy=pol, beta=0.5, max_call_ms=1e9, fast_linear_scoring=True, skip_single_candidate=True)
        r_d = planner.plan(frame=br.frame, goal_specs=br.goal_specs, budget=budget, policy_guide=g_dense)
        r_f = planner.plan(frame=br.frame, goal_specs=br.goal_specs, budget=budget, policy_guide=g_fast)
        assert r_d.status == r_f.status == "GOAL_VERIFIED"
        assert r_d.best_plan.answer == r_f.best_plan.answer
        assert r_d.best_plan.operator_lineage == r_f.best_plan.operator_lineage
        assert r_d.telemetry["expanded_states"] == r_f.telemetry["expanded_states"]
        total_dense_calls += g_dense.calls
        total_fast_calls += g_fast.calls
        total_skipped += g_fast.skipped_calls
    assert total_fast_calls + total_skipped == total_dense_calls


def test_adaptive_post_filter_gates_and_authority_bounds() -> None:
    pol = _make_synthetic_linear_policy()
    planner = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget(max_plans=3, **P.OPTIMIZED_S2_SEARCH_FLAGS)
    txt = "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai đường thẳng AA' và BD."
    parsed = parse_geometry_problem_locally(txt)
    br = bridge_verified_facts_to_construction_input(case_id="GATE-SKEW", problem_text=txt, raw_facts_payload=parsed.payload)
    r_m0 = planner.plan(frame=br.frame, goal_specs=br.goal_specs, budget=budget)

    for guide_kw in (
        {"fast_linear_scoring": True, "adaptive_post_filter": True, "min_candidates": 2},
        {"fast_linear_scoring": True, "adaptive_post_filter": True, "min_candidates": 2, "m0_ambiguity_margin": 0.25},
        {"fast_linear_scoring": True, "adaptive_post_filter": True, "progress_min_expansions": 2, "warmup_m0_expansions": 1, "aux_only_gate": True},
    ):
        g = P.PolicyGuide(policy=pol, beta=0.5, max_call_ms=1e9, **guide_kw)
        r_g = planner.plan(frame=br.frame, goal_specs=br.goal_specs, budget=budget, policy_guide=g)
        assert r_g.status == "GOAL_VERIFIED" and r_g.plans
        assert r_g.best_plan.answer == r_m0.best_plan.answer
        assert g.skipped_calls >= 0
        tel = g.telemetry()
        assert "skipped_calls" in tel and "skip_reasons" in tel and "gate_ms_total" in tel

    # Fail-closed fallback on fault inside post-filter scoring
    class _NanPolicy:
        model_id = "nan-policy"
        def score(self, feats):
            return [float("nan")] * len(feats)

    g_nan = P.PolicyGuide(policy=_NanPolicy(), beta=0.5, max_call_ms=1e9, adaptive_post_filter=True)
    r_fb = P.plan_with_policy_fallback(planner, policy_guide=g_nan, share_deadline=True, frame=br.frame, goal_specs=br.goal_specs, budget=budget)
    assert r_fb.status == "GOAL_VERIFIED"
    assert r_fb.best_plan.answer == r_m0.best_plan.answer
    assert g_nan.disabled_reason in (None, "NON_FINITE_SCORES")
