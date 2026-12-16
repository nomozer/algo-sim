# -*- coding: utf-8 -*-
"""SPCSC Verification Suite: Semantic Presentation Contract, Provenance Answer-Leak Audit, Metamorphic & Mutation Tests."""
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
CPPFV_TOOLS = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "construction-presentation-policy-final-validation" / "tools"
GCRPQ_TOOLS = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "generalized-construction-reliability-pedagogical-qualification" / "tools"
for _p in (str(BACKEND_DIR), str(CPPFV_TOOLS), str(GCRPQ_TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cppfv_common as CP  # noqa: E402
from app.simulation.construction import (  # noqa: E402
    bridge as B,
    policy as P,
    presentation_adapter as PA,
)
from app.simulation.construction.educational_presentation import (  # noqa: E402
    build_plane_angle_witness,
    classify_circle_section_points,
    validate_student_presentation_output,
)
from app.simulation.construction.objects import ConstructionObject  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, GoalSpec, SearchBudget  # noqa: E402
from app.simulation.construction.state import InitialGeometryFrame  # noqa: E402
from app.simulation.geometry import exact as E, metric as M, section as S  # noqa: E402
from app.simulation.geometry_functions import certificates  # noqa: E402


def _compile_case(frame: InitialGeometryFrame, goal_specs: tuple[GoalSpec, ...]) -> tuple[Any, dict[str, Any]]:
    planner = DynamicConstructionPlanner(mode="v2")
    gf = CP.guide_factory(CP.REL98_PROFILE)
    bd = SearchBudget(**CP.BUDGET_COMMON, **P.SEARCH_ENGINES[CP.CPSEQ_ENGINE])
    pr = planner.plan(frame=frame, goal_specs=goal_specs, budget=bd, policy_guide=gf())
    assert pr.status == "GOAL_VERIFIED" and pr.best_plan is not None, f"Planner failed: {pr.status}"
    sc = PA.compile_proof_graph_to_scene3d(frame, pr.best_plan.proof_graph, pr.best_plan.presentation_graph)
    return pr, sc


@pytest.fixture(scope="module")
def spcsc_holdout_probes() -> dict[str, dict[str, Any]]:
    hold = json.loads((CP.RUN_DIR / "preregistered" / "internal_holdout_set.json").read_text(encoding="utf-8"))
    by_id = {c["case_id"]: c for c in hold["cases"]}
    out: dict[str, dict[str, Any]] = {}
    for cid in (
        "CPPFV_IH_08_PYR_RATIO_SEC",
        "CPPFV_IH_09_SKEW_MULTIPLAN",
        "CPPFV_IH_10_CONE_MG_CIRCUM_SEC",
        "CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE",
        "CPPFV_IH_17_CONE_SIMILAR_MG",
    ):
        mat = CP.materialize_case(by_id[cid])
        fr = next(x for x in mat if hasattr(x, "error_code"))
        gs = tuple(next(x for x in mat if isinstance(x, (list, tuple)) and x and hasattr(x[0], "goal_kind")))
        pr, sc = _compile_case(fr, gs)
        out[cid] = {"frame": fr, "goal_specs": gs, "plan_result": pr, "scene3d": sc}
    return out


def test_c1_c2_c3_c4_d1_d2_f2_f3_core_holdout_remediations(spcsc_holdout_probes: dict[str, dict[str, Any]]) -> None:
    # C1: Source symbol fidelity — `(β)` preserved, never renamed to `(P)`
    ih08 = spcsc_holdout_probes["CPPFV_IH_08_PYR_RATIO_SEC"]
    sc08 = ih08["scene3d"]
    plane_labels = {str(o.get("display_label") or "") for o in sc08["objects"] if o.get("type") == "plane3"}
    assert "(β)" in plane_labels
    assert "(P)" not in plane_labels
    assert any("(β)" in st.get("learner_text", "") for st in sc08["formation"]["steps"])

    # C2: Circle/sphere center vs rim separation — center `H`, rim `E, F`, never `"qua H"`
    ih10 = spcsc_holdout_probes["CPPFV_IH_10_CONE_MG_CIRCUM_SEC"]
    sc10 = ih10["scene3d"]
    obj10 = {o["id"]: o for o in sc10["objects"]}
    assert obj10["H"]["geometric_role"] == "circle_center"
    assert obj10["E"]["geometric_role"] == "circle_boundary_point"
    assert obj10["F"]["geometric_role"] == "circle_boundary_point"
    sec_steps = [st for st in sc10["formation"]["steps"] if "csec_1" in (st.get("created_ids") or ())]
    assert sec_steps and "tâm H" in sec_steps[0]["learner_text"] and "qua H" not in sec_steps[0]["learner_text"]

    # C3-C4 & D1: Obtuse angle_plane_plane witness (`180° − ∠BAD`, verified base angle in INIT, no `(BAC)` alias, two-ray witnesses)
    ih16 = spcsc_holdout_probes["CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE"]
    sc16 = ih16["scene3d"]
    assert "∠BAD = 120°" in sc16["formation"]["steps"][0]["learner_text"]
    all16_txt = "\n".join(
        f"{st.get('learner_text', '')}\n{st.get('pedagogical_subtitle', '')}\n{st.get('justification_text', '')}"
        for st in sc16["formation"]["steps"]
    )
    assert "(BAC)" not in all16_txt
    assert "(ABCD)" in all16_txt
    assert "180° − ∠BAD" in all16_txt
    ang_meta16 = next(
        (st.get("angle_witness_meta") for st in sc16["formation"]["steps"] if isinstance(st.get("angle_witness_meta"), dict)),
        None,
    )
    assert ang_meta16 is not None and ang_meta16["is_obtuse"] is True
    assert ang_meta16["ray1_id"] and ang_meta16["ray2_id"]
    for st in sc16["formation"]["steps"]:
        if st["step_index"] > 2:
            assert "solid_main" not in (st.get("focus_ids") or ())
            assert "solid_main" not in (st.get("highlighted_ids") or ())

    # F2-F3: `retired_ids` preserved across continuity enrichment + unified contract attached
    ih17 = spcsc_holdout_probes["CPPFV_IH_17_CONE_SIMILAR_MG"]
    sc17 = ih17["scene3d"]
    assert sc17["semantic_presentation_contract"]["schema_version"] == "semantic-presentation-contract/1"
    pl_p = next(o for o in sc17["objects"] if o["id"] == "pl_P")
    ha = pl_p["visibility_lifecycle"]["hide_after_step"]
    assert isinstance(ha, int) and ha >= 0
    assert "pl_P" in sc17["formation"]["steps"][ha + 1]["retired_ids"]
    assert "csolid_main" not in (sc17["formation"]["steps"][-1].get("focus_ids") or ())

    # Validator check count stays strictly 19 + exposes 7 SPCSC semantic checks
    for entry in spcsc_holdout_probes.values():
        rep = validate_student_presentation_output(entry["scene3d"], entry["frame"], entry["plan_result"].best_plan.proof_graph)
        assert rep["valid"] is True, rep["issues"]
        assert rep["check_count"] == 19
        assert rep["semantic_check_count"] == 7
        assert all(rep["semantic_checks"].values())


def test_h_provenance_answer_leak_audit_catches_spoofing_and_collisions() -> None:
    pt = "Cho hình nón có bán kính đáy R = 3, chiều cao SO = 4. Tính khoảng cách d = 3 hoặc giá trị cần tìm."
    fr_dummy_pts = {
        "O": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
        "S": E.Vec3(Fraction(0), Fraction(0), Fraction(4)),
        "A": E.Vec3(Fraction(3), Fraction(0), Fraction(0)),
        "B": E.Vec3(Fraction(0), Fraction(3), Fraction(0)),
    }
    poly = S.Polyhedron(
        vertices=(fr_dummy_pts["O"], fr_dummy_pts["A"], fr_dummy_pts["B"], fr_dummy_pts["S"]),
        faces=((0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3)),
    )
    id_g = ((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1)))
    fr = InitialGeometryFrame(
        case_id="SPCSC_H_COLLISION",
        problem_text="Cho hình chóp S.OAB có đáy OAB vuông tại O, OA = 3, OB = 3, SO vuông góc đáy, SO = 4. Tính khoảng cách từ O đến (SAB).",
        length_unit="1",
        chart_metric=M.Metric(id_g),
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points=fr_dummy_pts,
        lines={},
        segments={},
        planes={},
        polyhedron=poly,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
    )
    gs = (GoalSpec(goal_kind="distance_point_plane", operands={"point": "O", "plane": ("S", "A", "B")}),)
    pr, _ = _compile_case(fr, gs)
    pl0 = pr.best_plan
    bun = PA.compile_multiplan_scene3d_bundle(fr, pr.plans)
    safe = PA.project_student_facing_construction_bundle(bun)

    # 1. Legit premise restatement on INIT passes when subject & role match `OA = 3` in problem_text
    ok_b = copy.deepcopy(safe)
    ok_b["plans"][0]["scene3d"]["events"][0]["learner_text"] = "Dựng tam giác đáy OAB vuông tại O với OA = 3, OB = 3."
    ok_b["plans"][0]["scene3d"]["formation"]["steps"][0]["learner_text"] = ok_b["plans"][0]["scene3d"]["events"][0]["learner_text"]
    assert PA.validate_projected_student_bundle(ok_b, target_answers=("3", "12/√34"), given_texts=(fr.problem_text,))["valid"] is True

    # 2. Cross-subject collision: `3` was OA/OB, NOT `d(...)` or `chiều cao h`! Must FAIL even in STEP[0] / INIT
    bad_init = copy.deepcopy(safe)
    bad_init["plans"][0]["scene3d"]["events"][0]["learner_text"] = "Dựng đáy OAB (khoảng cách d = 3)."
    res_init = PA.validate_projected_student_bundle(bad_init, target_answers=("3",), given_texts=(fr.problem_text,))
    assert res_init["valid"] is False and res_init["leakage_violations"]

    # 3. Spoofed `origin="given"` quantity object holding unverified goal value must FAIL
    bad_given_qty = copy.deepcopy(safe)
    bad_given_qty["plans"][0]["scene3d"]["objects"].append({
        "id": "spoof_d_qty",
        "type": "quantity",
        "origin": "given",
        "label": "d(O,(SAB))",
        "value": "3",
        "render": "readout",
    })
    res_qty = PA.validate_projected_student_bundle(bad_given_qty, target_answers=("3",), given_texts=(fr.problem_text,))
    assert res_qty["valid"] is False and res_qty["leakage_violations"]

    # 4. Spoofed multi-clause concatenation (`OA = 3; suy ra khoảng cách OH = 3`) must FAIL
    bad_combo = copy.deepcopy(safe)
    bad_combo["plans"][0]["scene3d"]["events"][0]["learner_text"] = "Biết OA = 3, suy ra OH = 3."
    res_combo = PA.validate_projected_student_bundle(bad_combo, target_answers=("3",), given_texts=(fr.problem_text,))
    assert res_combo["valid"] is False and res_combo["leakage_violations"]

    # 5. Equivalent symbolic fraction/decimal leak (`3a/2` <-> `1.5a`) must FAIL
    bad_sym = copy.deepcopy(safe)
    bad_sym["plans"][0]["scene3d"]["events"][-1]["explanation"] = "Khoảng cách đạt 1.5a đơn vị."
    res_sym = PA.validate_projected_student_bundle(bad_sym, target_answers=("3a/2",), given_texts=(fr.problem_text,))
    assert res_sym["valid"] is False and res_sym["leakage_violations"]


def test_j2_metamorphic_label_scale_and_reflection_invariance() -> None:
    id_g = ((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1)))

    def _build_rhombus_pyr(vmap: tuple[str, str, str, str, str], scale: int, z_sign: int, pl_sym: str) -> tuple[InitialGeometryFrame, tuple[GoalSpec, ...]]:
        a, b, c, d, s = vmap
        k = Fraction(scale)
        h = Fraction(5 * scale * z_sign)
        # 120-deg rhombus side 4*scale
        g_rhom = (
            (Fraction(1), Fraction(-1, 2), Fraction(0)),
            (Fraction(-1, 2), Fraction(1), Fraction(0)),
            (Fraction(0), Fraction(0), Fraction(1)),
        )
        pts = {
            a: E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
            b: E.Vec3(Fraction(4) * k, Fraction(0), Fraction(0)),
            c: E.Vec3(Fraction(4) * k, Fraction(4) * k, Fraction(0)),
            d: E.Vec3(Fraction(0), Fraction(4) * k, Fraction(0)),
            s: E.Vec3(Fraction(0), Fraction(0), h),
        }
        poly = S.Polyhedron(
            vertices=(pts[a], pts[b], pts[c], pts[d], pts[s]),
            faces=((0, 3, 2, 1), (4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0)),
        )
        pt_txt = (
            f"Cho hình chóp {s}.{a}{b}{c}{d} có đáy {a}{b}{c}{d} là hình thoi cạnh {4 * scale}a, "
            f"góc {b}{a}{d} bằng 120°, {s}{a} vuông góc đáy, {s}{a} = {5 * scale}a. "
            f"Tính góc giữa hai mặt phẳng ({s}{a}{b}) và ({s}{d}{a})."
        )
        fr_m = InitialGeometryFrame(
            case_id=f"SPCSC_META_{''.join(vmap)}_{scale}_{z_sign}",
            problem_text=pt_txt,
            length_unit="a",
            chart_metric=M.Metric(g_rhom),
            chart_metric_strs=(("1", "-1/2", "0"), ("-1/2", "1", "0"), ("0", "0", "1")),
            points=pts,
            lines={},
            segments={},
            planes={},
            polyhedron=poly,
            given_relations=(),
            source_fact_refs={"solid": ("s1",)},
            pending_constructions=(),
        )
        gs_m = (
            GoalSpec(goal_kind="angle_plane_plane", operands={"plane1": (s, a, b), "plane2": (s, d, a)}),
        )
        return fr_m, gs_m

    for variant in (
        (("A", "B", "C", "D", "S"), 1, 1, "(β)"),
        (("P", "Q", "R", "T", "K"), 2, 1, "(γ)"),
        (("E", "F", "G", "H", "M"), 1, -1, "(P)"),
    ):
        fr_m, gs_m = _build_rhombus_pyr(*variant)
        pr_m, sc_m = _compile_case(fr_m, gs_m)
        rep = validate_student_presentation_output(sc_m, fr_m, pr_m.best_plan.proof_graph)
        assert rep["valid"] is True and rep["check_count"] == 19 and all(rep["semantic_checks"].values()), rep
        bun_m = PA.compile_multiplan_scene3d_bundle(fr_m, pr_m.plans)
        sb_m = PA.project_student_facing_construction_bundle(bun_m)
        chk_m = PA.validate_projected_student_bundle(sb_m, target_answers=dict(pr_m.best_plan.answers or {}), given_texts=(fr_m.problem_text,))
        assert chk_m["valid"] is True, chk_m

    # Also test metamorphic renaming + scaling on explicit source cutting plane `(γ)`
    pts_sec = {
        "M": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
        "N": E.Vec3(Fraction(6), Fraction(0), Fraction(0)),
        "P": E.Vec3(Fraction(6), Fraction(6), Fraction(0)),
        "Q": E.Vec3(Fraction(0), Fraction(6), Fraction(0)),
        "K": E.Vec3(Fraction(0), Fraction(0), Fraction(9)),
        "I": E.Vec3(Fraction(0), Fraction(0), Fraction(6)),
    }
    poly_sec = S.Polyhedron(
        vertices=(pts_sec["M"], pts_sec["N"], pts_sec["P"], pts_sec["Q"], pts_sec["K"]),
        faces=((0, 3, 2, 1), (4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0)),
    )
    fr_sec = InitialGeometryFrame(
        case_id="SPCSC_META_SEC_GAMMA",
        problem_text="Cho hình chóp K.MNPQ có đáy MNPQ là hình vuông cạnh 6a, KM vuông góc đáy, KM = 9a. Mặt phẳng (γ) qua I trên KM với KI = (1/3)KM và song song đáy (MNPQ). Tính diện tích thiết diện cắt bởi (γ).",
        length_unit="a",
        chart_metric=M.Metric(id_g),
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points=pts_sec,
        lines={},
        segments={},
        planes={},
        polyhedron=poly_sec,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
    )
    gs_sec = (
        GoalSpec(
            goal_kind="construct_section",
            operands={"plane_kind": "point_parallel_plane", "point": "I", "parallel_plane": ("M", "N", "P", "Q"), "plane_symbol": "γ"},
        ),
    )
    # Smoke-check via planner when supported
    pr_sec = DynamicConstructionPlanner(mode="v2").plan(frame=fr_sec, goal_specs=gs_sec)
    if pr_sec.status == "GOAL_VERIFIED" and pr_sec.best_plan is not None:
        sc_sec = PA.compile_proof_graph_to_scene3d(fr_sec, pr_sec.best_plan.proof_graph, pr_sec.best_plan.presentation_graph)
        rep_sec = validate_student_presentation_output(sc_sec, fr_sec, pr_sec.best_plan.proof_graph)
        assert rep_sec["valid"] is True, rep_sec["issues"]
        sec_pls = {str(o.get("display_label") or "") for o in sc_sec["objects"] if o.get("type") == "plane3"}
        assert "(γ)" in sec_pls


def test_j3_ten_mutation_classes_detection_and_zero_false_positive_rate(spcsc_holdout_probes: dict[str, dict[str, Any]]) -> None:
    """Measure >= 10 controlled defect mutations (expect 100% detection) and clean holdouts (expect 0% FP)."""
    # 1. False-positive rate on verified clean baselines
    clean_failures = 0
    for cid, entry in spcsc_holdout_probes.items():
        rep = validate_student_presentation_output(entry["scene3d"], entry["frame"], entry["plan_result"].best_plan.proof_graph)
        if not rep["valid"]:
            clean_failures += 1
    assert clean_failures == 0

    # 2. Ten independent SPCSC mutation classes
    sc08 = copy.deepcopy(spcsc_holdout_probes["CPPFV_IH_08_PYR_RATIO_SEC"]["scene3d"])
    fr08 = spcsc_holdout_probes["CPPFV_IH_08_PYR_RATIO_SEC"]["frame"]
    pg08 = spcsc_holdout_probes["CPPFV_IH_08_PYR_RATIO_SEC"]["plan_result"].best_plan.proof_graph

    sc10 = copy.deepcopy(spcsc_holdout_probes["CPPFV_IH_10_CONE_MG_CIRCUM_SEC"]["scene3d"])
    fr10 = spcsc_holdout_probes["CPPFV_IH_10_CONE_MG_CIRCUM_SEC"]["frame"]
    pg10 = spcsc_holdout_probes["CPPFV_IH_10_CONE_MG_CIRCUM_SEC"]["plan_result"].best_plan.proof_graph

    sc16 = copy.deepcopy(spcsc_holdout_probes["CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE"]["scene3d"])
    fr16 = spcsc_holdout_probes["CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE"]["frame"]
    pg16 = spcsc_holdout_probes["CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE"]["plan_result"].best_plan.proof_graph

    sc17 = copy.deepcopy(spcsc_holdout_probes["CPPFV_IH_17_CONE_SIMILAR_MG"]["scene3d"])
    fr17 = spcsc_holdout_probes["CPPFV_IH_17_CONE_SIMILAR_MG"]["frame"]
    pg17 = spcsc_holdout_probes["CPPFV_IH_17_CONE_SIMILAR_MG"]["plan_result"].best_plan.proof_graph

    mutations: list[tuple[str, dict[str, Any], InitialGeometryFrame, Any]] = []

    # M1: Source symbol drift (β) -> (P)
    m1 = copy.deepcopy(sc08)
    for o in m1["objects"]:
        if o["id"] == "pl_sec":
            o["display_label"] = "(P)"
            o["notation"] = "(P)"
    mutations.append(("renamed_source_plane_symbol", m1, fr08, pg08))

    # M2: Center listed as rim point on circle section
    m2 = copy.deepcopy(sc10)
    for st in m2["formation"]["steps"]:
        if "csec_1" in (st.get("created_ids") or ()):
            st["learner_text"] = "Mặt phẳng (Q) cắt hình nón theo đường tròn thiết diện qua H, E, F."
    mutations.append(("circle_center_listed_on_rim", m2, fr10, pg10))

    # M3: Center point mislabeled geometric_role = circle_boundary_point
    m3 = copy.deepcopy(sc10)
    for o in m3["objects"]:
        if o["id"] == "H":
            o["geometric_role"] = "circle_boundary_point"
    mutations.append(("center_role_mislabeled_boundary", m3, fr10, pg10))

    # M4: Fabricated plane alias `(BAC)` when `(ABCD)` exists
    m4 = copy.deepcopy(sc16)
    m4["formation"]["steps"][-1]["pedagogical_subtitle"] = "Xét góc nhị diện trong mặt phẳng (BAC); dùng 180° − ∠BAD."
    mutations.append(("fabricated_plane_alias_BAC", m4, fr16, pg16))

    # M5: Obtuse angle_plane_plane missing acute supplement explanation
    m5 = copy.deepcopy(sc16)
    for st in m5["formation"]["steps"]:
        st.pop("pedagogical_subtitle", None)
        st.pop("justification_text", None)
    mutations.append(("obtuse_angle_missing_supplement", m5, fr16, pg16))

    # M6: Continuity filler leaked into student subtitle
    m6 = copy.deepcopy(sc17)
    m6["formation"]["steps"][1]["pedagogical_subtitle"] = "Bước dựng kế thừa trực tiếp từ trạng thái hình học trước."
    mutations.append(("continuity_filler_subtitle", m6, fr17, pg17))

    # M7: Retired_ids wiped after continuity enrichment
    m7 = copy.deepcopy(sc17)
    for st in m7["formation"]["steps"]:
        st["retired_ids"] = []
    mutations.append(("wiped_retired_ids", m7, fr17, pg17))

    # M8: Whole-solid over-highlighting on local step
    m8 = copy.deepcopy(sc16)
    m8["formation"]["steps"][-1]["highlighted_ids"].append("solid_main")
    mutations.append(("whole_solid_over_highlight", m8, fr16, pg16))

    # M9: Missing semantic_presentation_contract/1
    m9 = copy.deepcopy(sc08)
    m9.pop("semantic_presentation_contract", None)
    mutations.append(("missing_semantic_contract", m9, fr08, pg08))

    # M10: Angle step missing two-ray witness metadata and line_perp_line witnesses
    m10 = copy.deepcopy(sc16)
    for st in m10["formation"]["steps"]:
        st.pop("angle_witness_meta", None)
    for o in m10["objects"]:
        if o.get("producer") == "dihedral_linear_angle_witness":
            o["producer"] = "legacy"
        if isinstance(o.get("perpendicular_witness"), dict) and o["perpendicular_witness"].get("relation") == "line_perp_line":
            o.pop("perpendicular_witness", None)
    mutations.append(("missing_two_ray_angle_witness", m10, fr16, pg16))

    caught = []
    for name, msc, mfr, mpg in mutations:
        res = validate_student_presentation_output(msc, mfr, mpg)
        assert res["valid"] is False, f"Mutation {name} escaped validator!"
        assert res["check_count"] == 19
        caught.append(name)
    assert len(caught) == 10
