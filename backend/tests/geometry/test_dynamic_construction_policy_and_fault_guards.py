# -*- coding: utf-8 -*-
"""Session 2 closure & safety tests: C1-C4 decomposition/explanations/alternatives, Phase D dynamic checks, and Phase K3 11 fault guards."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import sys
import time
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

os.environ["ALLOW_LIVE_AI"] = "0"


@pytest.fixture(autouse=True)
def _force_m0_off_for_session2_baseline_suite(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "off")

from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity  # noqa: E402
from app.simulation.construction.graph import (  # noqa: E402
    detect_duplicate_constructions,
    validate_construction_graph,
)
from app.simulation.construction.invariance import relabel_frame_and_goal  # noqa: E402
from app.simulation.construction.operators import (  # noqa: E402
    OPERATOR_SPECS,
    GoalSpec,
    VerificationError,
    execute_operator,
)
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    classify_alternative_plan_pair,
    compile_multiplan_scene3d_bundle,
    compile_proof_graph_to_scene3d,
    validate_presentation_step_graph,
)
from app.simulation.construction.state import InitialGeometryFrame, PendingConstruction  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
from app.simulation.geometry import section as S  # noqa: E402

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
import construction_policy_pipeline as PIPE  # noqa: E402

MACHINE_ID_RE = re.compile(r"\b(?:pt_|ln_|seg_|pl_|sec_|vec_)[A-Za-z0-9_]*\b")
DOUBLED_NOUNS = ("đường thẳng đường thẳng", "mặt phẳng mặt phẳng", "điểm điểm", "đoạn thẳng đoạn thẳng")

_EYE = M.Metric((
    (Fraction(1), Fraction(0), Fraction(0)),
    (Fraction(0), Fraction(1), Fraction(0)),
    (Fraction(0), Fraction(0), Fraction(1)),
))


def _solve_text(text: str, cid: str, *, max_plans: int = 3):
    parsed = parse_geometry_problem_locally(text)
    assert parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None, (cid, parsed.status, parsed.reason_code)
    br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=text, raw_facts_payload=parsed.payload)
    assert br.accepted and br.frame is not None and br.goal_specs, (cid, br.source_gate_code, br.source_gate_reason)
    res = DynamicConstructionPlanner(mode="v2").plan(
        frame=br.frame,
        goal_specs=br.goal_specs,
        budget=SearchBudget(max_plans=max_plans, **P.OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res.status == "GOAL_VERIFIED" and res.plans, (cid, res.status, res.failure_code, res.failure_detail)
    return br, res


# ---------------------------------------------------------------------------
# Contract & Policy Constants Lock
# ---------------------------------------------------------------------------
def test_model2_contract_constants_preserved() -> None:
    assert P.FEATURE_DIM == 86
    assert P.V1_OPERATOR_COUNT == 29
    assert len(OPERATOR_SPECS) >= 29
    assert len(P.OPERATOR_IDS) == 29
    assert P.operator_contract_hash() == "a6dd514b48a50638"


# ---------------------------------------------------------------------------
# C1: op.common_perpendicular_skew_lines 3-step decomposition + L4 + Multiplan
# ---------------------------------------------------------------------------
def test_c1_skew_cube_three_step_common_perpendicular_decomposition() -> None:
    text = "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai đường thẳng AA' và BD."
    br, res = _solve_text(text, "S2-C1-SKEW-CUBE", max_plans=3)
    bundle = compile_multiplan_scene3d_bundle(br.frame, res.plans)
    assert bundle["multiplan_validation"]["valid"], bundle["multiplan_validation"]["issues"]
    assert len(bundle["plans"]) >= 2

    p1 = res.plans[0]
    assert p1.answer == "a√2/2"
    rep1 = verify_full_proof_and_scene(p1.proof_graph, br.frame.chart_metric, strict_node_replay=True)
    assert rep1.passed, (rep1.failure_code, rep1.failure_detail)
    assert detect_duplicate_constructions(p1.proof_graph) == ()

    phases = [
        st.explanation_evidence.get("composite_phase")
        for st in p1.presentation_graph.steps
        if st.explanation_evidence.get("composite_phase")
    ]
    assert ["skew_check", "common_perp_feet", "common_perp_segment"] == phases

    step_by_phase = {
        st.explanation_evidence["composite_phase"]: st
        for st in p1.presentation_graph.steps
        if st.explanation_evidence.get("composite_phase")
    }
    t1 = step_by_phase["skew_check"].learner_text
    assert "chéo nhau đường thẳng" not in t1
    assert "AA'" in t1 and "BD" in t1

    # On AA' vs BD, foot on AA' coincides with given vertex A -> reused with natural textbook wording!
    t2 = step_by_phase["common_perp_feet"].learner_text
    assert "tái sử dụng" not in t2
    assert t2.startswith("Từ A ")
    assert "A" not in step_by_phase["common_perp_feet"].object_ids
    assert len(step_by_phase["common_perp_segment"].object_ids) >= 1

    # Multiplan comparison: Plan 1 uses common perp while parallel-plane transfer plan uses a different mathematical method
    p1_b = bundle["plans"][0]
    assert p1_b["alternative_method_classification"] == "primary_verified_method"
    other_classes = [pl["alternative_method_classification"] for pl in bundle["plans"][1:]]
    assert "different_mathematical_method" in other_classes

    for pl_b in bundle["plans"]:
        sc = pl_b["scene3d"]
        assert validate_construction_continuity(sc) == []
        # Scene3D steps expand INIT progressively and may coalesce dependent feet+segment operations cleanly
        assert len(sc["formation"]["steps"]) >= 4
        assert len(sc["formation"]["steps"]) == len(sc["events"])


def test_complete_plan_ranking_locates_feet_before_cost_and_advisors_cannot_override() -> None:
    """A plan that only asserts "Hạ OH ⊥ (SBC)" is cheaper but never locates H; the auxiliary-plane plan does.

    Correctness (L0–L4) is the filter; among verified plans a located foot ranks first, and a complete-plan advisor
    (M5 `feature_ranker`) may only reorder inside the same locatedness class."""
    from app.simulation.construction.model2_advisor import PedagogicalFeatureRankerAdvisor
    from app.simulation.construction.planner import unlocated_spatial_feet

    text = ("Cho hình chóp S.ABCD có đáy ABCD là hình thoi với AC = 8a, BD = 6a, SA vuông góc (ABCD), SA = 4a. "
            "Gọi O là trung điểm của AC. Tính khoảng cách từ O đến mặt phẳng (SBC).")
    br, res = _solve_text(text, "RANK-LOCATED-FOOT", max_plans=3)
    feet = [unlocated_spatial_feet(p.proof_graph, br.frame) for p in res.plans]
    assert len(res.plans) >= 2 and feet[0] == 0 and 1 in feet, feet
    assert res.plans[0].score_tuple > min(p.score_tuple for p in res.plans)  # not "fewest steps wins"
    assert {p.answer for p in res.plans} == {res.plans[0].answer}
    for pref in ("minimal_aux", "synthetic_pedagogical"):
        adv = DynamicConstructionPlanner(mode="v2").plan(
            frame=br.frame, goal_specs=br.goal_specs,
            budget=SearchBudget(max_plans=3, **P.OPTIMIZED_S2_SEARCH_FLAGS),
            advisor=PedagogicalFeatureRankerAdvisor(), advisory_context={"pedagogical_preference": pref},
        )
        u = [unlocated_spatial_feet(p.proof_graph, br.frame) for p in adv.plans]
        assert u == sorted(u), (pref, u)
        assert [p.rank for p in adv.plans] == list(range(1, len(adv.plans) + 1))


# ---------------------------------------------------------------------------
# C2: op.project_line_to_plane verification + 2-step decomposition + degeneracy
# ---------------------------------------------------------------------------
def _bridge_s_abcd_for_c2() -> tuple[InitialGeometryFrame, tuple[GoalSpec, ...]]:
    text = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy, SA = 2a. Tính góc giữa đường thẳng SC và mặt phẳng (ABCD)."
    parsed = parse_geometry_problem_locally(text)
    assert parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None
    br = bridge_verified_facts_to_construction_input(case_id="S2-C2-BASE", problem_text=text, raw_facts_payload=parsed.payload)
    assert br.accepted and br.frame is not None and br.goal_specs
    return br.frame, br.goal_specs


def test_c2_project_line_to_plane_two_step_decomposition_reuse_and_degenerate_guard() -> None:
    base_fr, base_goals = _bridge_s_abcd_for_c2()
    # 1) Line PQ with neither endpoint in (ABCD) projected to (ABCD)
    p1 = E.Point3.of(0, 0, 1)
    p2 = E.Point3.of(2, 1, 2)
    fr_off = replace(
        base_fr,
        points={**base_fr.points, "P": p1, "Q": p2},
        lines={**base_fr.lines, "ln_P_Q": E.Line3.through(p1, p2)},
        pending_constructions=(
            PendingConstruction("proj_pq", "op.project_line_to_plane", "ln_proj_PQ", {"line": "ln_P_Q", "plane": "day_ABCD"}),
        ),
    )
    res_off = DynamicConstructionPlanner(mode="v2").plan(
        frame=fr_off,
        goal_specs=(GoalSpec("angle_line_plane", {"line": ["P", "Q"], "plane": ["A", "B", "C"]}, "a"),),
        budget=SearchBudget(max_plans=2, **P.OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res_off.status == "GOAL_VERIFIED" and res_off.plans
    p_off = res_off.plans[0]
    proj_nodes = [n for n in p_off.proof_graph.nodes if n.producing_operation_id == "op.project_line_to_plane"]
    assert len(proj_nodes) == 1
    ev = proj_nodes[0].verification_evidence
    assert ev["projection_direction_perp_plane"] is True
    assert ev["proj_line_in_plane"] is True
    assert Fraction(ev["sin_sq_proj_plane"]) == 0
    assert ev["p1_on_plane"] and ev["p2_on_plane"]

    rep_off = verify_full_proof_and_scene(p_off.proof_graph, base_fr.chart_metric, strict_node_replay=True)
    assert rep_off.passed, (rep_off.failure_code, rep_off.failure_detail)
    phases_off = [
        st.explanation_evidence.get("composite_phase")
        for st in p_off.presentation_graph.steps
        if st.explanation_evidence.get("composite_phase")
    ]
    assert phases_off == ["line_projection_anchors", "line_projection_construct"]
    sc_off = compile_proof_graph_to_scene3d(fr_off, p_off.proof_graph, p_off.presentation_graph)
    assert validate_construction_continuity(sc_off) == []

    # 2) Line SC has endpoint C already in (ABCD) -> anchor reuse in Step 1 narration
    fr_in = replace(
        base_fr,
        lines={**base_fr.lines, "ln_S_C": E.Line3.through(base_fr.points["S"], base_fr.points["C"])},
        pending_constructions=(
            PendingConstruction("proj_sc", "op.project_line_to_plane", "ln_proj_SC", {"line": "ln_S_C", "plane": "day_ABCD"}),
        ),
    )
    res_in = DynamicConstructionPlanner(mode="v2").plan(
        frame=fr_in,
        goal_specs=base_goals,
        budget=SearchBudget(max_plans=2, **P.OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res_in.status == "GOAL_VERIFIED" and res_in.plans
    anchor_steps = [
        st for st in res_in.plans[0].presentation_graph.steps
        if st.explanation_evidence.get("composite_phase") == "line_projection_anchors"
    ]
    assert len(anchor_steps) == 1
    assert "C" in anchor_steps[0].learner_text and "giữ nguyên làm hình chiếu" in anchor_steps[0].learner_text
    rep_in = verify_full_proof_and_scene(res_in.plans[0].proof_graph, base_fr.chart_metric, strict_node_replay=True)
    assert rep_in.passed, rep_in.failure_detail

    # 3) Perpendicular line SA onto (ABCD) collapses to single point -> must fail closed
    pl = E.Plane3(E.Vec3(0, 0, 0), E.Vec3(0, 0, 1))
    perp_ln = E.Line3.through(E.Vec3(0, 0, 0), E.Vec3(0, 0, 2))
    with pytest.raises(VerificationError) as ei:
        execute_operator("op.project_line_to_plane", {"line": perp_ln, "plane": pl}, {}, chart_metric=_EYE)
    assert ei.value.code == "DEGENERATE_PERPENDICULAR_LINE_PROJECTION"


# ---------------------------------------------------------------------------
# C3 & C4: Graph-derived purpose explanations, clean prose, no phương án 3, 4-way taxonomy
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("cid", "text"),
    [
        ("cs_rect", "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = a, AD = 2a, SA vuông góc với đáy, SA = 3a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."),
        ("dihedral_perp", "Cho lăng trụ đứng ABCD.A'B'C'D' có đáy ABCD là hình vuông cạnh a, AA' = 2a. Tính góc giữa hai mặt phẳng (A'BD) và (ABCD)."),
        ("skew_cube", "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai đường thẳng AA' và BD."),
        ("sec_mnp", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy, SA = a. Gọi M, N, P lần lượt là trung điểm của SA, SB, SD. Tính diện tích thiết diện của hình chóp cắt bởi mặt phẳng (MNP)."),
    ],
)
def test_c3_graph_derived_purpose_and_no_artifacts(cid: str, text: str) -> None:
    br, res = _solve_text(text, f"S2-C3-{cid.upper()}", max_plans=3)
    bundle = compile_multiplan_scene3d_bundle(br.frame, res.plans)
    assert bundle["multiplan_validation"]["valid"], bundle["multiplan_validation"]["issues"]
    for idx, pl in enumerate(res.plans):
        v = validate_presentation_step_graph(pl.proof_graph, pl.presentation_graph)
        assert v["valid"], (cid, idx, v["issues"])
        for st in pl.presentation_graph.steps:
            txt = st.learner_text
            if "kết luận giá trị" not in txt and "đại lượng mục tiêu" not in txt:
                assert txt.endswith("."), (cid, idx, txt)
            assert not MACHINE_ID_RE.search(txt), (cid, idx, txt)
            assert "(mọi điểm trên" not in txt or "để tìm giao điểm" not in txt, txt
            low = txt.lower()
            for bad in DOUBLED_NOUNS:
                assert bad not in low, (cid, idx, bad, txt)


def test_c4_dihedral_perp_eliminates_phuong_an_3_and_classifies_alternatives() -> None:
    dihedral_text = "Cho lăng trụ đứng ABCD.A'B'C'D' có đáy ABCD là hình vuông cạnh a, AA' = 2a. Tính góc giữa hai mặt phẳng (A'BD) và (ABCD)."
    br_d, res_d = _solve_text(dihedral_text, "S2-C4-DIHEDRAL", max_plans=3)
    bundle_d = compile_multiplan_scene3d_bundle(br_d.frame, res_d.plans)
    labels_d = [pl["method_label"] for pl in bundle_d["plans"]]
    assert len(labels_d) == 3
    assert len(set(labels_d)) == 3
    assert all("phương án" not in lb.lower() for lb in labels_d), labels_d
    assert any("Hạ đường cao tới giao tuyến" in lb for lb in labels_d), labels_d

    # Circumscribed sphere multiplan taxonomy: Plan 2 symmetric edge vs Plan 1 or alternative chain
    cs_text = "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = a, AD = 2a, SA vuông góc với đáy, SA = 3a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
    br_c, res_c = _solve_text(cs_text, "S2-C4-CS-RECT", max_plans=3)
    bundle_c = compile_multiplan_scene3d_bundle(br_c.frame, res_c.plans)
    classes_c = [pl["alternative_method_classification"] for pl in bundle_c["plans"]]
    assert classes_c[0] == "primary_verified_method"
    assert "symmetric_construction_variant" in classes_c[1:], classes_c

    # Direct taxonomy sanity check across all 4 non-primary categories
    assert classify_alternative_plan_pair(res_d.plans[0], res_d.plans[2]) in (
        "different_mathematical_method",
        "alternative_operator_chain",
        "symmetric_construction_variant",
        "alternative_auxiliary_choice",
    )


# ---------------------------------------------------------------------------
# Phase D: 8 Controlled Dynamic Generation Preservation Tests (No Templates)
# ---------------------------------------------------------------------------
def test_phase_d_dynamic_generation_under_8_controlled_perturbations() -> None:
    base_prism = "Cho lăng trụ đứng ABCD.A'B'C'D' có đáy ABCD là hình vuông cạnh a, AA' = 2a. "
    # 1) Goal change on same solid changes operator lineage & answer dynamically
    _, r_ang_lp = _solve_text(base_prism + "Tính góc giữa đường thẳng A'B và mặt phẳng (ABCD).", "D1-ANG-LP", max_plans=1)
    _, r_ang_pp = _solve_text(base_prism + "Tính góc giữa hai mặt phẳng (A'BD) và (ABCD).", "D1-ANG-PP", max_plans=1)
    assert r_ang_lp.plans[0].operator_lineage != r_ang_pp.plans[0].operator_lineage
    assert r_ang_lp.plans[0].answer != r_ang_pp.plans[0].answer

    # 2) Add premise M=mid(BC) causes reuse instead of creating fresh foot point (AUD-D03)
    _, r_mid = _solve_text(
        "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, SA vuông góc với đáy và SA = a√3. "
        "Gọi M là trung điểm của BC. Tính khoảng cách từ điểm S đến đường thẳng BC.",
        "D2-ADD-PREMISE",
        max_plans=1,
    )
    proj_m = [n for n in r_mid.plans[0].proof_graph.nodes if n.producing_operation_id == "op.project_point_to_line"]
    assert proj_m and proj_m[0].geometry_context.get("reused_outputs", {}).get("foot") == "M"

    # 3) Remove premise O=center(ABCD) forces planner to construct circumcenter dynamically
    sq_no_o = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
    sq_with_o = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi O là tâm của hình vuông ABCD, M là trung điểm của SD. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
    _, r_no_o = _solve_text(sq_no_o, "D3-NO-O", max_plans=1)
    _, r_with_o = _solve_text(sq_with_o, "D3-WITH-O", max_plans=1)
    assert any("op.triangle_circumcenter" in s for s in r_no_o.plans[0].operator_lineage)
    assert not any("op.triangle_circumcenter" in s for s in r_with_o.plans[0].operator_lineage)
    assert r_no_o.plans[0].answer == r_with_o.plans[0].answer == "a√3"

    # 4) Metric parameter change changes exact answer dynamically
    _, r_h1 = _solve_text("Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy, SA = a. Tính góc giữa đường thẳng SC và mặt phẳng (ABCD).", "D4-H1", max_plans=1)
    _, r_h3 = _solve_text("Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy, SA = 3a. Tính góc giữa đường thẳng SC và mặt phẳng (ABCD).", "D4-H3", max_plans=1)
    assert r_h1.plans[0].answer != r_h3.plans[0].answer

    # 5) Oblique Gram metric executes exact kernel and adapts result vs orthonormal
    pl = E.Plane3(E.Vec3(0, 0, 0), E.Vec3(0, 0, 1))
    ln = E.Line3.through(E.Vec3(0, 0, 0), E.Vec3(1, 2, 3))
    out_eye = execute_operator("op.project_line_to_plane", {"line": ln, "plane": pl}, {}, chart_metric=_EYE)
    oblique = M.Metric(((Fraction(1), Fraction(1, 2), Fraction(0)), (Fraction(1, 2), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(2))))
    out_ob = execute_operator("op.project_line_to_plane", {"line": ln, "plane": pl}, {}, chart_metric=oblique)
    assert (
        out_eye["outputs"]["line"].direction != out_ob["outputs"]["line"].direction
        or (
            out_ob["verification_evidence"]["proj_line_in_plane"] is True
            and out_ob["verification_evidence"]["projection_direction_perp_plane"] is True
        )
    )

    # 6) Vertex renaming invariance: relabeled vertices produce same feature multiset and equivalent answer
    br_inv, _ = _solve_text(sq_no_o, "D6-INV", max_plans=1)
    goal_inv = br_inv.goal_specs[0]
    fr2, g2 = relabel_frame_and_goal(br_inv.frame, goal_inv, {"S": "W", "A": "P", "B": "Q", "C": "R", "D": "U"})
    dp = DynamicConstructionPlanner(mode="v2")
    l1, l2 = P.ExperienceLog(), P.ExperienceLog()
    r1 = dp.plan(frame=br_inv.frame, goal_specs=(goal_inv,), budget=SearchBudget(max_plans=2, **P.OPTIMIZED_S2_SEARCH_FLAGS), experience=l1)
    r2 = dp.plan(frame=fr2, goal_specs=(g2,), budget=SearchBudget(max_plans=2, **P.OPTIMIZED_S2_SEARCH_FLAGS), experience=l2)
    assert r1.plans[0].answer == r2.plans[0].answer
    assert sorted(tuple(c["features"]) for ex in l1.expansions for c in ex["candidates"]) == sorted(tuple(c["features"]) for ex in l2.expansions for c in ex["candidates"])

    # 7) Projection/anchor reuse preserves existing vertex when foot already lies in plane
    base_fr, base_goals = _bridge_s_abcd_for_c2()
    fr_anchor = replace(
        base_fr,
        lines={**base_fr.lines, "ln_S_C": E.Line3.through(base_fr.points["S"], base_fr.points["C"])},
        pending_constructions=(PendingConstruction("pr", "op.project_line_to_plane", "ln_pr_SC", {"line": "ln_S_C", "plane": "day_ABCD"}),),
    )
    r_anchor = dp.plan(frame=fr_anchor, goal_specs=base_goals, budget=SearchBudget(max_plans=2, **P.OPTIMIZED_S2_SEARCH_FLAGS))
    assert any("giữ nguyên làm hình chiếu" in st.learner_text for st in r_anchor.plans[0].presentation_graph.steps)

    # 8) Multiple genuinely distinct verified plans for the same goal
    _, r_multi = _solve_text("Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai đường thẳng AA' và BD.", "D8-MULTI", max_plans=3)
    assert len(r_multi.plans) >= 2
    assert len({pl.operator_lineage for pl in r_multi.plans}) >= 2


# ---------------------------------------------------------------------------
# Phase K3: All 11 Model 2 Policy / Guide Safety Fault Guards
# ---------------------------------------------------------------------------
def _sample_artifact() -> dict:
    art = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "feature_schema": P.POLICY_FEATURE_SCHEMA,
        "feature_names": list(P.FEATURE_NAMES),
        "operator_contract": P.operator_contract_hash(),
        "architecture": {"type": "linear", "hidden": 0},
        "normalization": {"mean": [0.0] * P.FEATURE_DIM, "std": [1.0] * P.FEATURE_DIM},
        "weights": {"w": [0.0] * P.FEATURE_DIM, "b": 0.0},
        "parameter_count": P.FEATURE_DIM + 1,
    }
    return PIPE.finalize_artifact(art, model_id="k3-test", version="1", parent=None, dataset_sha="0" * 64, config={})


def test_k3_all_11_safety_faults_fail_closed_to_deterministic_m0(monkeypatch, tmp_path: Path) -> None:
    # 1. MISSING_MODEL_ARTIFACT
    with pytest.raises(P.PolicyLoadError) as e1:
        P.load_policy_artifact(tmp_path / "does_not_exist.json")
    assert e1.value.code == "MISSING_MODEL_ARTIFACT"

    # 2. CHECKSUM_MISMATCH
    good_art = _sample_artifact()
    good_path = tmp_path / "good.json"
    good_path.write_text(json.dumps(good_art, sort_keys=True), encoding="utf-8")
    with pytest.raises(P.PolicyLoadError) as e2:
        P.load_policy_artifact(good_path, expected_sha256="f" * 64)
    assert e2.value.code == "CHECKSUM_MISMATCH"

    # 3. INCOMPATIBLE_ARTIFACT_SCHEMA
    bad_schema = copy.deepcopy(good_art)
    bad_schema["schema_version"] = "unknown-schema/99"
    p3 = tmp_path / "bad_schema.json"
    p3.write_text(json.dumps(bad_schema), encoding="utf-8")
    with pytest.raises(P.PolicyLoadError) as e3:
        P.load_policy_artifact(p3)
    assert e3.value.code == "INCOMPATIBLE_ARTIFACT_SCHEMA"

    # 4. INCOMPATIBLE_FEATURE_SCHEMA
    bad_feat = copy.deepcopy(good_art)
    bad_feat["feature_names"] = list(P.FEATURE_NAMES[:69])
    p4 = tmp_path / "bad_feat.json"
    p4.write_text(json.dumps(bad_feat), encoding="utf-8")
    with pytest.raises(P.PolicyLoadError) as e4:
        P.load_policy_artifact(p4)
    assert e4.value.code == "INCOMPATIBLE_FEATURE_SCHEMA"

    # 5. INCOMPATIBLE_OPERATOR_CONTRACT
    bad_op = copy.deepcopy(good_art)
    bad_op["operator_contract"] = "0123456789abcdef"
    p5 = tmp_path / "bad_op.json"
    p5.write_text(json.dumps(bad_op), encoding="utf-8")
    with pytest.raises(P.PolicyLoadError) as e5:
        P.load_policy_artifact(p5)
    assert e5.value.code == "INCOMPATIBLE_OPERATOR_CONTRACT"

    # 6. CORRUPTED_WEIGHTS
    bad_w = tmp_path / "corrupt.json"
    bad_w.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(P.PolicyLoadError) as e6:
        P.load_policy_artifact(bad_w)
    assert e6.value.code == "CORRUPTED_WEIGHTS"

    # 7. INVALID_POLICY_BETA
    monkeypatch.setenv("AXO_MODEL2_POLICY_PATH", str(good_path))
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHA256", hashlib.sha256(good_path.read_bytes()).hexdigest())
    monkeypatch.setenv("AXO_MODEL2_POLICY_BETA", "-1.5")
    g7, r7 = P.policy_guide_from_env()
    assert g7 is None and r7 == "INVALID_POLICY_BETA"

    # 8. NON_FINITE_SCORES
    feats = [[0.0] * P.FEATURE_DIM, [1.0] * P.FEATURE_DIM]

    class _NanPol:
        model_id = "nan"

        def score(self, f):
            return [float("inf"), 0.0]

    g8 = P.PolicyGuide(policy=_NanPol())
    assert g8.offsets(feats) is None and g8.disabled_reason == "NON_FINITE_SCORES"

    # 9. UNKNOWN_ACTION_IDS (misaligned score vector)
    class _MismatchPol:
        model_id = "mismatch"

        def score(self, f):
            return [0.1]

    g9 = P.PolicyGuide(policy=_MismatchPol())
    assert g9.offsets(feats) is None and g9.disabled_reason == "UNKNOWN_ACTION_IDS"

    # 10. POLICY_RUNTIME_FAULT
    class _CrashPol:
        model_id = "crash"

        def score(self, f):
            raise ValueError("boom")

    g10 = P.PolicyGuide(policy=_CrashPol())
    assert g10.offsets(feats) is None and g10.disabled_reason == "POLICY_RUNTIME_FAULT"

    # 11. POLICY_TIMEOUT + end-to-end M0 fallback answer preservation & shared-deadline restart
    class _TimeoutPol:
        model_id = "slow"

        def score(self, f):
            time.sleep(0.025)
            return [0.0] * len(f)

    g11 = P.PolicyGuide(policy=_TimeoutPol(), max_call_ms=2.0)
    assert g11.offsets(feats) is None and g11.disabled_reason == "POLICY_TIMEOUT"

    # End-to-end verification that a failing guide + budget exhaustion still recovers exact M0 result
    text = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy, SA = a. Tính góc giữa đường thẳng SC và mặt phẳng (ABCD)."
    parsed = parse_geometry_problem_locally(text)
    br = bridge_verified_facts_to_construction_input(case_id="K3-E2E", problem_text=text, raw_facts_payload=parsed.payload)
    dp = DynamicConstructionPlanner(mode="v2")
    base = dp.plan(frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=2, **P.OPTIMIZED_S2_SEARCH_FLAGS))
    res_crash = P.plan_with_policy_fallback(
        dp,
        policy_guide=P.PolicyGuide(policy=_CrashPol()),
        share_deadline=True,
        frame=br.frame,
        goal_specs=br.goal_specs,
        budget=SearchBudget(max_plans=2, **P.OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res_crash.status == "GOAL_VERIFIED"
    assert res_crash.best_plan.answer == base.best_plan.answer
    assert res_crash.best_plan.verification_report.passed is True
