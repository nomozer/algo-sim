# -*- coding: utf-8 -*-
"""GACLQ Generalized Quality Gate (§9), Multi-Plan Distinctness, Epistemic Fidelity (§6–§7), and Provenance Answer-Protection (§10) Qualification Suite."""
from __future__ import annotations

import copy
from fractions import Fraction
import json
from pathlib import Path
import sys
from typing import Any

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
RUNS_DIR = REPO_ROOT / "backend" / "tests" / "fixtures"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from scripts.eval_tools import benchmark_workloads as CP  # noqa: E402
from scripts.eval_tools.presentation import educational_rubric as CR  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction import presentation_adapter as PA  # noqa: E402
from app.simulation.construction.educational_presentation import (  # noqa: E402
    PRESENTATION_ISSUE_SEVERITY,
    SEVERITY_CRITICAL,
    SEVERITY_MAJOR,
    SEVERITY_MINOR,
    SEVERITY_NONE,
    classify_presentation_issue_severity,
    validate_official_sample_scene_presentation,
    validate_student_presentation_output,
)
from app.simulation.construction.objects import ConstructionObject  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.state import InitialGeometryFrame  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import exact as E, metric as M, section as S  # noqa: E402


def _make_planner() -> tuple[DynamicConstructionPlanner, SearchBudget, Any]:
    planner = DynamicConstructionPlanner(mode="v2")
    gf = CP.guide_factory(CP.REL98_PROFILE)
    bd = SearchBudget(**CP.BUDGET_COMMON, **P.SEARCH_ENGINES[CP.CPSEQ_ENGINE])
    return planner, bd, gf


def _pt(x: int | Fraction, y: int | Fraction, z: int | Fraction) -> E.Point3:
    return E.Vec3(Fraction(x), Fraction(y), Fraction(z))


def _id_metric() -> tuple[M.Metric, tuple[tuple[str, ...], ...]]:
    id_g = (
        (Fraction(1), Fraction(0), Fraction(0)),
        (Fraction(0), Fraction(1), Fraction(0)),
        (Fraction(0), Fraction(0), Fraction(1)),
    )
    return M.Metric(id_g), (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))


def _build_square_pyramid_dihedral_case(
    *,
    case_id: str,
    apex: str,
    base_quad: tuple[str, str, str, str],
    side: int = 2,
    height: int = 2,
    unit: str = "a",
) -> tuple[InitialGeometryFrame, tuple[GoalSpec, ...]]:
    a_l, b_l, c_l, d_l = base_quad
    pts = {
        a_l: _pt(0, 0, 0),
        b_l: _pt(side, 0, 0),
        c_l: _pt(side, side, 0),
        d_l: _pt(0, side, 0),
        apex: _pt(0, 0, height),
    }
    poly = S.Polyhedron(
        vertices=(pts[a_l], pts[b_l], pts[c_l], pts[d_l], pts[apex]),
        faces=((0, 3, 2, 1), (4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0)),
    )
    metric, metric_strs = _id_metric()
    base_str = f"{a_l}{b_l}{c_l}{d_l}"
    side_tok = f"{side}{unit}" if (unit != "1" and side != 1) else (unit if unit != "1" else str(side))
    h_tok = f"{height}{unit}" if (unit != "1" and height != 1) else (unit if unit != "1" else str(height))
    ptext = (
        f"Cho hình chóp {apex}.{base_str} có đáy {base_str} là hình vuông cạnh {side_tok}, "
        f"{apex}{a_l} vuông góc với mặt phẳng ({base_str}) và {apex}{a_l} = {h_tok}. "
        f"Tính góc giữa hai mặt phẳng ({apex}{b_l}{c_l}) và ({base_str})."
    )
    frame = InitialGeometryFrame(
        case_id=case_id,
        problem_text=ptext,
        length_unit=unit,
        chart_metric=metric,
        chart_metric_strs=metric_strs,
        points=pts,
        lines={},
        segments={},
        planes={},
        polyhedron=poly,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
    )
    goals = (
        GoalSpec(
            goal_kind="angle_plane_plane",
            operands={"plane1": (apex, b_l, c_l), "plane2": (a_l, b_l, c_l, d_l)},
            length_unit=unit,
        ),
    )
    return frame, goals


def _build_right_triangle_circumsphere_case(
    *,
    case_id: str,
    apex: str,
    tri: tuple[str, str, str],
    leg: int = 2,
    height: int = 2,
) -> tuple[InitialGeometryFrame, tuple[GoalSpec, ...]]:
    a0, b0, c0 = tri
    base_name = f"day_{a0}{b0}{c0}"
    spec = {
        "case_id": case_id,
        "family_bucket": "circumsphere",
        "title": f"Chóp {apex}.{a0}{b0}{c0} mặt cầu ngoại tiếp",
        "expected_outcome": "GOAL_VERIFIED",
        "spec_kind": "poly_frame_v1",
        "problem_text": (
            f"Cho hình chóp {apex}.{a0}{b0}{c0} có đáy {a0}{b0}{c0} vuông tại {b0} với "
            f"{a0}{b0} = {leg}a, {b0}{c0} = {leg}a, {apex}{a0} vuông góc với ({a0}{b0}{c0}) và {apex}{a0} = {height}a. "
            f"Tính bán kính mặt cầu ngoại tiếp hình chóp {apex}.{a0}{b0}{c0}."
        ),
        "poly_config": {
            "length_unit": "a",
            "points": {
                a0: ["0", "0", "0"],
                b0: [str(leg), "0", "0"],
                c0: [str(leg), str(leg), "0"],
                apex: ["0", "0", str(height)],
            },
            "poly_vertices": [apex, a0, b0, c0],
            "faces": [
                [base_name, [a0, b0, c0]],
                [f"mat_{apex}{a0}{b0}", [apex, a0, b0]],
                [f"mat_{apex}{b0}{c0}", [apex, b0, c0]],
                [f"mat_{apex}{c0}{a0}", [apex, c0, a0]],
            ],
            "edges": [[a0, b0], [b0, c0], [c0, a0], [apex, a0], [apex, b0], [apex, c0]],
            "given_relations": [
                ["perp_lines", [["ln", f"ln_{a0}_{b0}"], ["ln", f"ln_{b0}_{c0}"]]],
                ["perp_line_plane", [["ln", f"ln_{apex}_{a0}"], ["pl", base_name]]],
                ["perp_point_plane_witness", [["pt", apex], ["pl", base_name], ["pt", a0]]],
            ],
            "goals": [
                {
                    "goal_kind": "circumscribed_sphere_radius",
                    "operands": {"solid": f"{apex}.{a0}{b0}{c0}", "base": [a0, b0, c0]},
                    "length_unit": "a",
                }
            ],
        },
    }
    _, frame, goals, _ = CP.materialize_case(spec)
    return frame, goals


@pytest.fixture(scope="module")
def compiled_fixtures() -> dict[str, dict[str, Any]]:
    planner, bd, gf = _make_planner()
    hold = json.loads(CP.CPPFV_IH_PATH.read_text(encoding="utf-8"))
    by_id = {c["case_id"]: c for c in hold["cases"]}

    mapping = {
        "sec": "CPPFV_IH_08_PYR_RATIO_SEC",
        "cone": "CPPFV_IH_10_CONE_MG_CIRCUM_SEC",
        "mg3": "CPPFV_IH_13_PYR_3GOAL_FULL",
        "dih": "CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE",
    }
    out: dict[str, dict[str, Any]] = {}
    for key, cid in mapping.items():
        _, fr, gs, _ = CP.materialize_case(by_id[cid])
        pr = planner.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=gf())
        assert pr.status == "GOAL_VERIFIED" and pr.best_plan is not None, f"{cid} failed to plan"
        mb = PA.compile_multiplan_scene3d_bundle(fr, pr.plans)
        sb = PA.project_student_facing_construction_bundle(mb)
        out[key] = {"case_id": cid, "frame": fr, "goals": gs, "pr": pr, "mb": mb, "sb": sb}

    fr_dpp, _ = _build_square_pyramid_dihedral_case(
        case_id="GACLQ_FIX_DPP",
        apex="S",
        base_quad=("A", "B", "C", "D"),
        side=2,
        height=2,
        unit="a",
    )
    gs_dpp = (GoalSpec(goal_kind="distance_point_plane", operands={"point": "A", "plane": ("S", "B", "C")}, length_unit="a"),)
    pr_dpp = planner.plan(frame=fr_dpp, goal_specs=gs_dpp, budget=bd, policy_guide=gf())
    assert pr_dpp.status == "GOAL_VERIFIED" and pr_dpp.best_plan is not None
    mb_dpp = PA.compile_multiplan_scene3d_bundle(fr_dpp, pr_dpp.plans)
    out["dpp"] = {
        "case_id": "GACLQ_FIX_DPP",
        "frame": fr_dpp,
        "goals": gs_dpp,
        "pr": pr_dpp,
        "mb": mb_dpp,
        "sb": PA.project_student_facing_construction_bundle(mb_dpp),
    }

    fr_circ, gs_circ = _build_right_triangle_circumsphere_case(
        case_id="GACLQ_FIX_CIRCUM",
        apex="S",
        tri=("A", "B", "C"),
        leg=2,
        height=2,
    )
    pr_circ = planner.plan(frame=fr_circ, goal_specs=gs_circ, budget=bd, policy_guide=gf())
    assert pr_circ.status == "GOAL_VERIFIED" and pr_circ.best_plan is not None
    mb_circ = PA.compile_multiplan_scene3d_bundle(fr_circ, pr_circ.plans)
    out["circum"] = {
        "case_id": "GACLQ_FIX_CIRCUM",
        "frame": fr_circ,
        "goals": gs_circ,
        "pr": pr_circ,
        "mb": mb_circ,
        "sb": PA.project_student_facing_construction_bundle(mb_circ),
    }
    return out


def test_clean_fixtures_pass_19_plus_7_checks_with_zero_false_positives(
    compiled_fixtures: dict[str, dict[str, Any]],
) -> None:
    """Clean baseline across section, multi-goal, obtuse dihedral, and curved-solid fixtures has FP=0 and backwards-compatible schema."""
    for key, pkg in compiled_fixtures.items():
        fr = pkg["frame"]
        pr = pkg["pr"]
        sc = pkg["mb"]["plans"][0]["scene3d"]
        pg = pr.best_plan.proof_graph

        res = validate_student_presentation_output(sc, fr, pg)
        assert res["valid"] is True, f"{key} failed clean check: {res['issues']}"
        assert res["blocking_valid"] is True
        assert res["check_count"] == 19
        assert res["semantic_check_count"] == 7
        assert res["issue_count"] == 0
        assert res["severity_counts"][SEVERITY_CRITICAL] == 0
        assert res["severity_counts"][SEVERITY_MAJOR] == 0
        assert res["max_severity"] in (SEVERITY_NONE, SEVERITY_MINOR)

        vr = verify_full_proof_and_scene(pg, fr.chart_metric, scene3d=sc, strict_node_replay=True)
        assert vr.passed, f"{key} failed L0-L4 verifier: {vr.failure_code} {vr.failure_detail}"

        target_ans = {k: str(v) for pl in pr.plans for k, v in (pl.answers or {}).items() if v is not None}
        proj_rep = PA.validate_projected_student_bundle(pkg["sb"], target_answers=target_ans, given_texts=(fr.problem_text,))
        assert proj_rep["valid"] is True, f"{key} failed projected bundle audit: {proj_rep}"
        assert proj_rep["severity_counts"][SEVERITY_CRITICAL] == 0
        assert proj_rep["max_severity"] == SEVERITY_NONE

    # Official sample validator also exposes additive severity fields cleanly
    samples = CR.build_22_sample_envelopes()
    s0_rep = validate_official_sample_scene_presentation(samples[0]["scene3d"])
    assert s0_rep["valid"] is True
    assert s0_rep["severity_counts"][SEVERITY_CRITICAL] == 0
    assert s0_rep["severity_counts"][SEVERITY_MAJOR] == 0


def test_all_15_quality_gate_detection_capabilities_and_severity_taxonomy(
    compiled_fixtures: dict[str, dict[str, Any]],
) -> None:
    """Verify all 15 §9 quality-gate detection capabilities and CRITICAL/MAJOR/MINOR severity classification."""
    sc_dih = compiled_fixtures["dih"]["mb"]["plans"][0]["scene3d"]
    fr_dih = compiled_fixtures["dih"]["frame"]
    pg_dih = compiled_fixtures["dih"]["pr"].best_plan.proof_graph

    sc_sec = compiled_fixtures["sec"]["mb"]["plans"][0]["scene3d"]
    fr_sec = compiled_fixtures["sec"]["frame"]
    pg_sec = compiled_fixtures["sec"]["pr"].best_plan.proof_graph

    sc_mg3 = compiled_fixtures["mg3"]["mb"]["plans"][0]["scene3d"]
    fr_mg3 = compiled_fixtures["mg3"]["frame"]
    pg_mg3 = compiled_fixtures["mg3"]["pr"].best_plan.proof_graph

    sc_cone = compiled_fixtures["cone"]["mb"]["plans"][0]["scene3d"]
    fr_cone = compiled_fixtures["cone"]["frame"]
    pg_cone = compiled_fixtures["cone"]["pr"].best_plan.proof_graph

    # 1. Source symbol fidelity drift ((β) -> (P)) => CRITICAL
    m1 = copy.deepcopy(sc_sec)
    for o in m1["objects"]:
        if o["id"] == "pl_sec":
            o["display_label"] = "(P)"
            o["notation"] = "(P)"
    r1 = validate_student_presentation_output(m1, fr_sec, pg_sec)
    assert r1["valid"] is False and r1["check_count"] == 19 and r1["semantic_check_count"] == 7
    assert any(i["code"] == "SOURCE_SYMBOL_FIDELITY_ERROR" and i["severity"] == SEVERITY_CRITICAL for i in r1["issues"])
    assert r1["max_severity"] == SEVERITY_CRITICAL

    # 2. Unit fidelity mismatch => CRITICAL
    m2 = copy.deepcopy(sc_cone)
    m2["length_unit"] = "cm" if fr_cone.length_unit != "cm" else "m"
    r2 = validate_student_presentation_output(m2, fr_cone, pg_cone)
    assert r2["valid"] is False
    assert any(i["code"] == "UNIT_MISMATCH" and i["severity"] == SEVERITY_CRITICAL for i in r2["issues"])
    assert r2["max_severity"] == SEVERITY_CRITICAL

    # 3. Orphan / unnecessary point leak => MAJOR
    m3 = copy.deepcopy(sc_dih)
    pg_orphan = copy.deepcopy(pg_dih)
    pg_orphan.objects["P_orphan"] = ConstructionObject(
        object_id="P_orphan",
        object_kind="point3",
        label="Z9",
        canonical_geom_key="pt:99,99,99",
        exact_value=_pt(99, 99, 99),
        origin="GIVEN_OBJECT",
        supporting_node_id=None,
    )
    m3["objects"].append({
        "id": "P_orphan",
        "type": "point3",
        "origin": "derived",
        "display_label": "Z",
        "notation": "Z",
        "xyz": ["99", "99", "99"],
        "visual_role": "construction_helper",
        "visibility_lifecycle": {
            "first_step": 1,
            "hide_after_step": None,
            "active_steps": [1],
            "reappear_steps": [],
            "goal_group_ids": ["q1"],
            "lifecycle_reason": "persistent_active",
        },
        "point_provenance": {"category": "DERIVED_INTERSECTION", "is_free_representative": False},
    })
    for st in m3["formation"]["steps"][1:]:
        st["visible_ids"].append("P_orphan")
    r3 = validate_student_presentation_output(m3, fr_dih, pg_orphan)
    assert r3["valid"] is False
    assert any(i["code"] == "ORPHAN_POINTS_PRESENT" and i["severity"] == SEVERITY_MAJOR for i in r3["issues"])

    # 4. Invalid point provenance => MAJOR
    m4 = copy.deepcopy(sc_dih)
    for o in m4["objects"]:
        if o.get("type") == "point3":
            o["point_provenance"] = {"category": "FREE_ARBITRARY", "is_free_representative": False}
            break
    r4 = validate_student_presentation_output(m4, fr_dih, pg_dih)
    assert r4["valid"] is False
    assert any(i["code"] == "INVALID_POINT_PROVENANCE" and i["severity"] == SEVERITY_MAJOR for i in r4["issues"])

    # 5. Circle center vs rim role mismatch ("qua H") => MAJOR
    m5 = copy.deepcopy(sc_cone)
    for st in m5["formation"]["steps"]:
        if "csec_1" in (st.get("created_ids") or ()):
            st["learner_text"] = "Mặt phẳng (Q) cắt hình nón theo đường tròn thiết diện qua H, E, F."
    r5 = validate_student_presentation_output(m5, fr_cone, pg_cone)
    assert r5["valid"] is False
    assert any(i["code"] == "OBJECT_ROLE_SEMANTIC_MISMATCH" and i["severity"] == SEVERITY_MAJOR for i in r5["issues"])

    # 6. Fabricated plane alias `(BAC)` when `(ABCD)` exists => MAJOR
    m6 = copy.deepcopy(sc_dih)
    m6["formation"]["steps"][-1]["pedagogical_subtitle"] = "Xét góc nhị diện trong (BAC); góc nhọn kề bù 180° − ∠BAD."
    r6 = validate_student_presentation_output(m6, fr_dih, pg_dih)
    assert r6["valid"] is False
    assert any(i["code"] == "ANGLE_WITNESS_OR_ALIAS_ERROR" and i["severity"] == SEVERITY_MAJOR for i in r6["issues"])

    # 7. Missing two-ray angle witness / obtuse supplement (MAJOR) & tampered dihedral perpendicular certificate (CRITICAL)
    m7a = copy.deepcopy(sc_dih)
    for st in m7a["formation"]["steps"]:
        st.pop("pedagogical_subtitle", None)
        st.pop("justification_text", None)
    r7a = validate_student_presentation_output(m7a, fr_dih, pg_dih)
    assert r7a["valid"] is False
    assert any(i["code"] == "ANGLE_WITNESS_OR_ALIAS_ERROR" and i["severity"] == SEVERITY_MAJOR for i in r7a["issues"])

    m7b = copy.deepcopy(sc_dih)
    m7b["objects"].append({
        "id": "seg_ang_tampered",
        "type": "segment3",
        "producer": "dihedral_linear_angle_witness",
        "endpoint_ids": ["A", "B"],
        "visual_role": "construction_helper",
        "visibility_lifecycle": {
            "first_step": 1,
            "hide_after_step": None,
            "active_steps": [1],
            "reappear_steps": [],
            "goal_group_ids": ["q1"],
            "lifecycle_reason": "persistent_active",
        },
    })
    r7b = validate_student_presentation_output(m7b, fr_dih, pg_dih)
    assert r7b["valid"] is False
    assert any(i["code"] == "INVALID_DIHEDRAL_PERP_WITNESS" and i["severity"] == SEVERITY_CRITICAL for i in r7b["issues"])

    # 8. Continuity / monotonicity drop & empty visual delta => MAJOR
    m8 = copy.deepcopy(sc_dih)
    m8["formation"]["steps"][-1]["visible_ids"] = []
    m8["formation"]["steps"][-1]["highlighted_ids"] = []
    m8["formation"]["steps"][-1]["readout_ids"] = []
    m8["formation"]["steps"][-1].pop("geometry_progress", None)
    r8 = validate_student_presentation_output(m8, fr_dih, pg_dih)
    assert r8["valid"] is False
    codes8 = {i["code"] for i in r8["issues"]}
    assert "CONTINUITY_OR_MONOTONICITY_ERROR" in codes8 and "EMPTY_VISUAL_DELTA" in codes8

    # 9. Banned phrases ("Kết luận mục tiêu"), raw machine IDs ("solid_main"), or continuity filler => MAJOR
    m9 = copy.deepcopy(sc_sec)
    m9["formation"]["steps"][1]["learner_text"] = "Kết luận mục tiêu trên khối solid_main."
    m9["formation"]["steps"][1]["pedagogical_subtitle"] = "Dựng đối tượng từ các điểm và cạnh đã xác định ở các bước trước."
    r9 = validate_student_presentation_output(m9, fr_sec, pg_sec)
    assert r9["valid"] is False
    assert any(i["code"] == "BANNED_PHRASE_OR_RAW_ID" and i["severity"] == SEVERITY_MAJOR for i in r9["issues"])

    # 10. 3-tier copy policy violations (duplicate subtitle, step_0 justification, "Vì..." Cap-1 prefix) => MAJOR
    m10 = copy.deepcopy(sc_sec)
    m10["formation"]["steps"][0]["justification_text"] = "Theo định lý giao tuyến ba mặt phẳng song song trong không gian."
    m10["formation"]["steps"][1]["pedagogical_subtitle"] = m10["formation"]["steps"][1]["learner_text"]
    m10["formation"]["steps"][-1]["learner_text"] = "Vì M thuộc cạnh bên nên thiết diện được khép kín."
    r10 = validate_student_presentation_output(m10, fr_sec, pg_sec)
    assert r10["valid"] is False
    codes10 = {i["code"] for i in r10["issues"]}
    assert "PARAPHRASE_OR_FILLER_SUBTITLE" in codes10
    assert "LOW_VALUE_OR_DUPLICATE_JUSTIFICATION" in codes10
    assert "STEP_COPY_SEMANTIC_MISALIGNMENT" in codes10

    # 11. Redundant trailing FINAL_RESULT step & incomplete multi-goal readout => MAJOR
    m11 = copy.deepcopy(sc_mg3)
    trailing_q = str(m11["formation"]["steps"][-1]["readout_ids"][0])
    for st in m11["formation"]["steps"]:
        st["readout_ids"] = [r for r in (st.get("readout_ids") or ()) if r != trailing_q]
    new_idx = len(m11["formation"]["steps"])
    m11["events"].append({
        "step_index": new_idx,
        "action": "READOUT",
        "object": trailing_q,
        "objects": [trailing_q],
        "depends": [],
        "semantic_kind": "FINAL_RESULT",
        "learner_text": "Ghi nhận đại lượng mục tiêu trên hình.",
        "explanation": "Ghi nhận đại lượng mục tiêu trên hình.",
    })
    m11["formation"]["steps"].append({
        "step_index": new_idx,
        "step_id": f"step_{new_idx}",
        "visible_ids": list(m11["formation"]["steps"][-1]["visible_ids"]),
        "readout_ids": [],
        "created_ids": [],
        "focus_ids": [],
        "highlighted_ids": [m11["objects"][0]["id"]],
        "retired_ids": [],
        "semantic_kind": "FINAL_RESULT",
        "presentation_role": "OBSERVATION",
        "pedagogical_category": "derived",
        "active_goal_groups": ["q1"],
        "learner_text": "Ghi nhận đại lượng mục tiêu trên hình.",
    })
    r11 = validate_student_presentation_output(m11, fr_mg3, pg_mg3)
    assert r11["valid"] is False
    assert any(i["code"] == "INCOMPLETE_MULTI_GOAL_READOUT" and i["severity"] == SEVERITY_MAJOR for i in r11["issues"])

    m11b = copy.deepcopy(m11)
    m11b["formation"]["steps"][-1]["readout_ids"] = [trailing_q]
    r11b = validate_student_presentation_output(m11b, fr_mg3, pg_mg3)
    assert r11b["valid"] is False
    assert any(i["code"] == "REDUNDANT_TRAILING_MEASURE_STEP" and i["severity"] == SEVERITY_MAJOR for i in r11b["issues"])

    # 12. Auxiliary lifecycle, cross-goal leak, wiped retired_ids, and missing plane face flag => MAJOR
    m12a = copy.deepcopy(sc_mg3)
    for st in m12a["formation"]["steps"]:
        st["retired_ids"] = []
    r12a = validate_student_presentation_output(m12a, fr_mg3, pg_mg3)
    assert r12a["valid"] is False
    assert any(i["code"] == "RETIRED_LIFECYCLE_HYGIENE_ERROR" and i["severity"] == SEVERITY_MAJOR for i in r12a["issues"])

    # The face-flag drop hits every plane; the leak is any derived helper kept alive past its goal.
    m12 = copy.deepcopy(sc_mg3)
    n_flag_drop = n_leak = 0
    for o in m12["objects"]:
        if o.get("type") == "plane3":
            o.pop("coincides_with_solid_face", None)
            n_flag_drop += 1
        if o.get("origin") != "given" and o.get("visual_role") in ("construction_helper", "cutting_plane", "solid_face_plane"):
            vlc = o.setdefault("visibility_lifecycle", {})
            vlc["hide_after_step"] = None
            vlc["goal_group_ids"] = ["q1"]
            n_leak += 1
    if n_leak == 0:
        # When the clean multi-goal baseline has zero leftover derived clutter helpers, inject a synthetic
        # cross-goal construction_helper leak on the first derived non-solid object to verify detection.
        for o in m12["objects"]:
            if o.get("origin") != "given" and o.get("type") in ("line3", "segment3", "point3"):
                o["visual_role"] = "construction_helper"
                vlc = o.setdefault("visibility_lifecycle", {})
                vlc["hide_after_step"] = None
                vlc["goal_group_ids"] = ["q1"]
                n_leak += 1
                break
    assert n_flag_drop and n_leak, (n_flag_drop, n_leak)
    r12 = validate_student_presentation_output(m12, fr_mg3, pg_mg3)
    assert r12["valid"] is False
    codes12 = {i["code"] for i in r12["issues"]}
    assert "MISSING_PLANE_FACE_FLAG" in codes12
    assert "CROSS_GOAL_AUXILIARY_LEAK" in codes12

    # 13. Whole-solid over-highlighting & missing semantic presentation contract => MAJOR
    m13 = copy.deepcopy(sc_dih)
    m13.pop("semantic_presentation_contract", None)
    m13["formation"]["steps"][-1]["highlighted_ids"].append("solid_main")
    r13 = validate_student_presentation_output(m13, fr_dih, pg_dih)
    assert r13["valid"] is False
    codes13 = {i["code"] for i in r13["issues"]}
    assert "OVER_HIGHLIGHT_HYGIENE_ERROR" in codes13
    assert "MISSING_SEMANTIC_CONTRACT" in codes13

    # 14. Disguised duplicate alternative plan in multi-plan switching => MAJOR
    pr_dih = compiled_fixtures["dih"]["pr"]
    assert len(pr_dih.plans) >= 2
    s_plan1 = copy.deepcopy(compiled_fixtures["dih"]["mb"]["plans"][0]["scene3d"])
    s_plan2_disguised = copy.deepcopy(s_plan1)
    s_plan2_disguised["diagnostics"]["source_proof_graph_id"] = pr_dih.plans[1].proof_graph.graph_id
    mp_dup = PA.validate_multiplan_switching(
        fr_dih,
        pr_dih.plans[:2],
        compiled_scenes=[s_plan1, s_plan2_disguised],
    )
    assert mp_dup["valid"] is False
    assert any(ci["code"] == "DISGUISED_DUPLICATE_PLAN" and ci["severity"] == SEVERITY_MAJOR for ci in mp_dup["classified_issues"])

    # 15. Answer leak in student presentation => CRITICAL
    m15 = copy.deepcopy(sc_dih)
    m15["formation"]["steps"][-1]["pedagogical_subtitle"] = "Kết quả là 60°."
    r15 = validate_student_presentation_output(m15, fr_dih, pg_dih)
    assert r15["valid"] is False
    assert any(i["code"] == "STUDENT_ANSWER_LEAK" and i["severity"] == SEVERITY_CRITICAL for i in r15["issues"])


def test_minor_colocated_point_label_advisory_is_non_blocking(
    compiled_fixtures: dict[str, dict[str, Any]],
) -> None:
    """Co-located visible point labels (`B ≡ U`) emit a MINOR advisory while keeping `valid=True` and `blocking_valid=True`."""
    sc = copy.deepcopy(compiled_fixtures["dih"]["mb"]["plans"][0]["scene3d"])
    fr = compiled_fixtures["dih"]["frame"]

    pt_obj = next(o for o in sc["objects"] if o.get("type") == "point3" and o.get("xyz"))
    orig_lbl = str(pt_obj.get("display_label") or pt_obj.get("notation") or pt_obj.get("label") or "").strip()
    u_pt = copy.deepcopy(pt_obj)
    u_pt["id"] = "U_alias"
    u_pt["display_label"] = "U_co"
    u_pt["notation"] = "U_co"
    u_pt["label"] = "U_co"
    sc["objects"].append(u_pt)
    for st in sc["formation"]["steps"]:
        st["visible_ids"].append("U_alias")

    res = validate_student_presentation_output(sc, fr, proof_graph=None)
    assert res["valid"] is True
    assert res["blocking_valid"] is True
    assert res["check_count"] == 19
    assert res["semantic_check_count"] == 7
    assert res["issue_count"] == 0
    assert res["advisory_count"] >= 1
    expected_pair = " ≡ ".join(sorted((orig_lbl, "U_co")))
    assert any(
        adv["code"] == "COLOCATED_POINT_LABELS"
        and adv["severity"] == SEVERITY_MINOR
        and expected_pair in adv["detail"]
        for adv in res["minor_advisories"]
    )
    assert res["severity_counts"] == {SEVERITY_CRITICAL: 0, SEVERITY_MAJOR: 0, SEVERITY_MINOR: res["advisory_count"]}
    assert res["max_severity"] == SEVERITY_MINOR


def test_multiplan_dihedral_distinctness_regression_and_renamed_variant() -> None:
    """Regression + renamed/rescaled variant test: alternative dihedral plans preserve distinct step sequences and retire helper planes."""
    planner, bd, gf = _make_planner()

    fr_canon, gs_canon = _build_square_pyramid_dihedral_case(
        case_id="GACLQ_DIH_CANON",
        apex="T",
        base_quad=("E", "F", "G", "H"),
        side=2,
        height=2,
        unit="a",
    )
    fr_var, gs_var = _build_square_pyramid_dihedral_case(
        case_id="GACLQ_DIH_VARIANT",
        apex="K",
        base_quad=("P", "Q", "R", "S"),
        side=3,
        height=3,
        unit="a",
    )

    for tag, fr, gs in (("canonical", fr_canon, gs_canon), ("renamed_variant", fr_var, gs_var)):
        pr = planner.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=gf())
        assert pr.status == "GOAL_VERIFIED" and len(pr.plans) >= 2, f"{tag} expected >=2 dihedral plans"
        mb = PA.compile_multiplan_scene3d_bundle(fr, pr.plans)
        mp_rep = PA.validate_multiplan_switching(fr, pr.plans, compiled_scenes=[p["scene3d"] for p in mb["plans"]])
        assert mp_rep["valid"] is True, f"{tag} multiplan failed: {mp_rep['issues']}"
        assert mp_rep["severity_counts"][SEVERITY_MAJOR] == 0
        assert mp_rep["severity_counts"][SEVERITY_CRITICAL] == 0

        step_text_tuples = []
        for idx, pl_entry in enumerate(mb["plans"]):
            sc_i = pl_entry["scene3d"]
            pg_i = pr.plans[idx].proof_graph
            v_i = validate_student_presentation_output(sc_i, fr, pg_i)
            assert v_i["valid"] is True, f"{tag} plan_{idx + 1} failed 19+7 checks: {v_i['issues']}"
            txts = tuple(str(s.get("learner_text") or "").strip() for s in sc_i["formation"]["steps"])
            step_text_tuples.append(txts)
        assert len(step_text_tuples) == len(set(step_text_tuples)), (
            f"{tag} produced duplicate student-facing step sequences across distinct plans: {step_text_tuples}"
        )


def test_perpendicular_bisector_prose_and_epistemic_badge_fidelity_with_variant(
    compiled_fixtures: dict[str, dict[str, Any]],
) -> None:
    """Verify 3-tier epistemic badges (`given`/`constructed`/`derived`/`auxiliary`), non-forced final steps, and clean bisector prose across variants."""
    planner, bd, gf = _make_planner()

    all_cats: set[str] = set()
    final_cats: set[str] = set()
    allowed = {"given", "constructed", "derived", "auxiliary"}
    for key, pkg in compiled_fixtures.items():
        steps = pkg["mb"]["plans"][0]["scene3d"]["formation"]["steps"]
        for st in steps:
            cat = st.get("pedagogical_category")
            assert cat in allowed, f"{key} emitted disallowed category {cat!r}"
            all_cats.add(str(cat))
            for fld in ("learner_text", "pedagogical_subtitle", "justification_text"):
                assert "kết luận mục tiêu" not in str(st.get(fld) or "").lower()
        final_cats.add(str(steps[-1]["pedagogical_category"]))

    # True intermediate scaffolding (e.g. mg3) preserves `auxiliary`, while primary goal final steps reflect `constructed` / `derived`
    assert all_cats == allowed
    assert "constructed" in final_cats
    assert "auxiliary" not in final_cats
    assert "derived" in final_cats

    for pid, apex, tri, leg in (
        ("CIRCUM_REG", "S", ("A", "B", "C"), 2),
        ("CIRCUM_VAR", "V", ("M", "N", "P"), 4),
    ):
        fr_c, gs_c = _build_right_triangle_circumsphere_case(
            case_id=pid,
            apex=apex,
            tri=tri,
            leg=leg,
            height=leg,
        )
        pr_c = planner.plan(frame=fr_c, goal_specs=gs_c, budget=bd, policy_guide=gf())
        assert pr_c.status == "GOAL_VERIFIED" and pr_c.best_plan is not None
        sc_c = PA.compile_proof_graph_to_scene3d(fr_c, pr_c.best_plan.proof_graph, pr_c.best_plan.presentation_graph)
        v_c = validate_student_presentation_output(sc_c, fr_c, pr_c.best_plan.proof_graph)
        assert v_c["valid"] is True, v_c["issues"]
        all_prose = " ".join(
            str(st.get(k) or "")
            for st in sc_c["formation"]["steps"]
            for k in ("learner_text", "pedagogical_subtitle", "justification_text")
        )
        assert "đoạn đường thẳng" not in all_prose.lower(), f"{pid} emitted doubled noun: {all_prose}"
        assert sc_c["formation"]["steps"][-1]["pedagogical_category"] == "constructed"


def test_provenance_answer_protection_across_all_student_surfaces(
    compiled_fixtures: dict[str, dict[str, Any]],
) -> None:
    """§10 Provenance answer-leak audit across payload keys, steps, subtitles, justifications, explanations, labels, overlays, and equivalents."""
    sb_base = compiled_fixtures["dih"]["sb"]
    fr_dih = compiled_fixtures["dih"]["frame"]
    gtexts = (fr_dih.problem_text,)

    # Legitimate verified premise restatement from problem_text passes with FP=0
    rep_clean = PA.validate_projected_student_bundle(sb_base, target_answers=("120°", "a√3/2"), given_texts=gtexts)
    assert rep_clean["valid"] is True, f"False positive on verified given restatement: {rep_clean}"

    # 1. Prohibited raw answer key in payload => CRITICAL
    b_key = copy.deepcopy(sb_base)
    b_key["plans"][0]["final_answer"] = "a√3/2"
    r_key = PA.validate_projected_student_bundle(b_key, target_answers=("a√3/2",), given_texts=gtexts)
    assert r_key["valid"] is False and r_key["max_severity"] == SEVERITY_CRITICAL
    assert any(ci["code"] == "PROHIBITED_ANSWER_KEY" for ci in r_key["classified_issues"])

    # 2. Level-2 pedagogical_subtitle leak (with algebraic equivalent `√3a/2` for `a√3/2`) => CRITICAL
    b_sub = copy.deepcopy(sb_base)
    b_sub["plans"][0]["scene3d"]["formation"]["steps"][1]["pedagogical_subtitle"] = "Độ dài đoạn cần dựng bằng √3a/2."
    r_sub = PA.validate_projected_student_bundle(b_sub, target_answers=("a√3/2",), given_texts=gtexts)
    assert r_sub["valid"] is False and r_sub["max_severity"] == SEVERITY_CRITICAL
    assert any("pedagogical_subtitle" in v for v in r_sub["leakage_violations"])

    # 3. Level-3 justification_text leak (with grouped algebraic equivalent `(4/3)πa³` for `4πa³/3`) => CRITICAL
    b_just = copy.deepcopy(sb_base)
    b_just["plans"][0]["scene3d"]["formation"]["steps"][1]["justification_text"] = "Theo công thức thể tích khối cầu, ta thu được (4/3)πa³."
    r_just = PA.validate_projected_student_bundle(b_just, target_answers=("4πa³/3",), given_texts=gtexts)
    assert r_just["valid"] is False and r_just["max_severity"] == SEVERITY_CRITICAL
    assert any("justification_text" in v for v in r_just["leakage_violations"])

    # 4. Event explanation leak (decimal equivalent `1.5` for `3/2`) => CRITICAL
    b_ev = copy.deepcopy(sb_base)
    b_ev["plans"][0]["scene3d"]["events"][1]["explanation"] = "Bán kính đường tròn thiết diện bằng 1.5."
    r_ev = PA.validate_projected_student_bundle(b_ev, target_answers=("3/2",), given_texts=gtexts)
    assert r_ev["valid"] is False and any("explanation" in v for v in r_ev["leakage_violations"])

    # 5. Object label / tooltip / role leak (degree equivalent `60 độ` for `60°`) => CRITICAL
    b_lbl = copy.deepcopy(sb_base)
    b_lbl["plans"][0]["scene3d"]["objects"][0]["tooltip"] = "Góc nhị diện bằng 60 độ"
    r_lbl = PA.validate_projected_student_bundle(b_lbl, target_answers=("60°",), given_texts=gtexts)
    assert r_lbl["valid"] is False and any("tooltip" in v for v in r_lbl["leakage_violations"])

    # 6. Overlay / badge / semantic_contract leak => CRITICAL
    b_ov = copy.deepcopy(sb_base)
    b_ov["plans"][0]["scene3d"]["overlays"] = [{"badge_id": "ov_1", "text": "d(S, (ABCD)) = 4a"}]
    r_ov = PA.validate_projected_student_bundle(b_ov, target_answers=("4a",), given_texts=gtexts)
    assert r_ov["valid"] is False and any("overlays" in v for v in r_ov["leakage_violations"])

    b_sc = copy.deepcopy(sb_base)
    b_sc["plans"][0]["scene3d"]["formation"]["steps"][1]["semantic_contract"] = {"goal_link": "Xác định khoảng cách bằng 4a."}
    r_sc = PA.validate_projected_student_bundle(b_sc, target_answers=("4a",), given_texts=gtexts)
    assert r_sc["valid"] is False and any("semantic_contract.goal_link" in v for v in r_sc["leakage_violations"])

    b_spc = copy.deepcopy(sb_base)
    b_spc["plans"][0]["scene3d"]["semantic_presentation_contract"]["note"] = "Khoảng cách mục tiêu bằng 4a."
    r_spc = PA.validate_projected_student_bundle(b_spc, target_answers=("4a",), given_texts=gtexts)
    assert r_spc["valid"] is False and any("semantic_presentation_contract" in v for v in r_spc["leakage_violations"])

    # 7. Cross-subject collision spoofing in INIT / step_0 ("120°" is ∠BAD in premise, NOT dihedral goal angle) => CRITICAL
    b_init = copy.deepcopy(sb_base)
    b_init["plans"][0]["scene3d"]["formation"]["steps"][0]["learner_text"] = "Dựng đáy ABCD (với góc nhị diện cần tìm SH = 120°)."
    r_init = PA.validate_projected_student_bundle(b_init, target_answers=("120°",), given_texts=gtexts)
    assert r_init["valid"] is False and r_init["max_severity"] == SEVERITY_CRITICAL

    # 8. Spoofed `origin="given"` quantity object => CRITICAL
    b_spoof = copy.deepcopy(sb_base)
    b_spoof["plans"][0]["scene3d"]["objects"].append({
        "id": "q_spoof",
        "type": "quantity",
        "origin": "given",
        "label": "Khoảng cách mục tiêu",
        "value": "4a",
        "render": "readout",
    })
    r_spoof = PA.validate_projected_student_bundle(b_spoof, target_answers=("4a",), given_texts=gtexts)
    assert r_spoof["valid"] is False and any("spoofed_given_quantity" in v for v in r_spoof["leakage_violations"])

    # 9. Severity map completeness check
    for code, sev in PRESENTATION_ISSUE_SEVERITY.items():
        assert sev in (SEVERITY_CRITICAL, SEVERITY_MAJOR, SEVERITY_MINOR)
        assert classify_presentation_issue_severity(code) == sev


def test_gaclq_c173_opposing_dihedral_hinge_and_multi_goal_witness_retention() -> None:
    """Verify opposing hinge ray signs on interior dihedral foot and Goal 1 witness retention across passive solid_volume."""
    planner, bd, gf = _make_planner()
    metric, metric_strs = _id_metric()

    # 1. Opposing interior dihedral hinge witness markers (±u along hinge PQ) via PA._build_dihedral_ray_perp_cert
    p_foot = _pt(3, 3, 0)
    edge_dir = _pt(-2, 4, 0)
    ray_a = _pt(-4, -2, 0)  # ray_a . edge_dir = 8 - 8 = 0
    ray_b = _pt(-4, -2, 5)  # ray_b . edge_dir = 8 - 8 + 0 = 0
    cert_pos = PA._build_dihedral_ray_perp_cert(
        tip_id="R1", foot_id="H_int", foot_vec=p_foot, ray_vec=ray_a, edge_dir=edge_dir,
        edge_on_id="seg_P_Q", chart_metric=metric, u_sign=1,
    )
    cert_neg = PA._build_dihedral_ray_perp_cert(
        tip_id="R2", foot_id="H_int", foot_vec=p_foot, ray_vec=ray_b, edge_dir=edge_dir,
        edge_on_id="seg_P_Q", chart_metric=metric, u_sign=-1,
    )
    assert cert_pos is not None and cert_neg is not None
    u1 = [Fraction(x) for x in cert_pos["marker"]["u"]]
    u2 = [Fraction(x) for x in cert_neg["marker"]["u"]]
    assert all(u1[i] == -u2[i] for i in range(3)), f"Expected opposing ±u markers, got u1={u1}, u2={u2}"

    # 2. Multi-goal frame: Goal 1 distance_point_plane + Goal 2 passive solid_volume
    pts = {
        "A": _pt(0, 0, 0),
        "B": _pt(2, 0, 0),
        "C": _pt(2, 2, 0),
        "D": _pt(0, 2, 0),
        "S": _pt(0, 0, 2),
    }
    poly = S.Polyhedron(
        vertices=(pts["A"], pts["B"], pts["C"], pts["D"], pts["S"]),
        faces=((0, 3, 2, 1), (4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0)),
    )
    frame = InitialGeometryFrame(
        case_id="GACLQ_C173_MULTIGOAL_RETENTION",
        problem_text="Cho chóp S.ABCD đáy vuông cạnh 2a, SA vuông góc (ABCD) và SA = 2a. Tính khoảng cách từ A đến (SBC) và thể tích khối chóp S.ABCD.",
        length_unit="a",
        chart_metric=metric,
        chart_metric_strs=metric_strs,
        points=pts,
        lines={},
        segments={},
        planes={"pl_SBC": E.Plane3.through(pts["S"], pts["B"], pts["C"])},
        polyhedron=poly,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
    )
    gs = (
        GoalSpec(goal_kind="distance_point_plane", operands={"point": "A", "plane": ["S", "B", "C"]}, length_unit="a"),
        GoalSpec(goal_kind="solid_volume", operands={"apex": "S", "base": ["A", "B", "C", "D"]}, length_unit="a"),
    )
    pr = planner.plan(frame=frame, goal_specs=gs, budget=bd, policy_guide=gf())
    assert pr.plans
    mb = PA.compile_multiplan_scene3d_bundle(frame, pr.plans)
    sc = mb["plans"][0]["scene3d"]
    steps = sc["formation"]["steps"]
    final_vis = set(steps[-1].get("visible_ids") or ())
    # Goal 1 point/segment witness (projection foot of A onto (SBC)) must remain retained when Goal 2 is passive solid_volume
    witness_pts = [
        o for o in sc["objects"]
        if o.get("type") == "point3" and o.get("origin") != "given" and o.get("visual_role") == "goal_witness"
    ]
    assert witness_pts, "Expected Goal 1 derived goal_witness point"
    for wp in witness_pts:
        assert wp["visibility_lifecycle"]["hide_after_step"] is None
        assert wp["id"] in final_vis, f"Goal 1 witness {wp['id']} was dropped before passive Goal 2!"
    rep = validate_student_presentation_output(sc, frame, proof_graph=pr.plans[0].proof_graph)
    assert rep["blocking_valid"] is True, rep["issues"]

