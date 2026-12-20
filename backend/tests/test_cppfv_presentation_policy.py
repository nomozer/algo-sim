# -*- coding: utf-8 -*-
"""CPPFV Verification Suite: 3-Tier Copy, 19-Check Validator, Dihedral Grounding, Multi-Goal Folding & Lifecycle."""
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
CRPF_TOOLS = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "construction-reasoning-pedagogical-fidelity" / "tools"
UCP_TOOLS = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "unified-construction-presentation-final-ss2-qualification" / "tools"
for _p in (str(BACKEND_DIR), str(CPPFV_TOOLS), str(GCRPQ_TOOLS), str(CRPF_TOOLS), str(UCP_TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import crpf_common as C  # noqa: E402
import crpf_rubric_and_cases as CR  # noqa: E402
import gcrpq_common as G  # noqa: E402
from app.simulation.construction import (  # noqa: E402
    bridge as B,
    policy as P,
    presentation_adapter as PA,
)
from app.simulation.construction.educational_presentation import (  # noqa: E402
    are_texts_paraphrase_or_duplicate,
    detect_dihedral_linear_angle_witness,
    normalize_three_tier_step_copy,
    validate_official_sample_scene_presentation,
    validate_student_presentation_output,
)
from app.simulation.construction.state import InitialGeometryFrame  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, GoalSpec, SearchBudget  # noqa: E402
from app.simulation.construction.vacl.edit_bridge import (  # noqa: E402
    build_edit_context_from_plan_result,
    inspect_step_editability,
)
from app.simulation.construction.vacl.schema import (  # noqa: E402
    AUTHORIZED_TRAINING_ROLES,
    STUDENT_TRAINING_ALLOWED,
)
from app.simulation.geometry import exact as E, metric as M, section as S  # noqa: E402
from app.simulation.geometry_functions import certificates  # noqa: E402


def _compile_case(frame: InitialGeometryFrame, goal_specs: tuple[GoalSpec, ...]) -> tuple[Any, dict[str, Any]]:
    planner = DynamicConstructionPlanner(mode="v2")
    gf = C.guide_factory(C.REL98_PROFILE)
    bd = SearchBudget(**C.BUDGET_COMMON, **P.SEARCH_ENGINES[C.CPSEQ_ENGINE])
    pr = planner.plan(frame=frame, goal_specs=goal_specs, budget=bd, policy_guide=gf())
    assert pr.status == "GOAL_VERIFIED" and pr.best_plan is not None, f"Planner failed: {pr.status}"
    sc = PA.compile_proof_graph_to_scene3d(frame, pr.best_plan.proof_graph, pr.best_plan.presentation_graph)
    return pr, sc


@pytest.fixture(scope="module")
def cppfv_regression_and_diag_suite() -> dict[str, dict[str, Any]]:
    cases22 = {sp["case_id"]: sp for sp in CR.build_22_acceptance_cases()}
    iq_path = (
        REPO_ROOT
        / "tests" / "fixtures" / "geometry" / "runs" / "generalized-construction-reliability-pedagogical-qualification"
        / "preregistered"
        / "independent_qualification_set.json"
    )
    iq_by_id = {c["case_id"]: c for c in json.loads(iq_path.read_text(encoding="utf-8"))["cases"]}

    selected: dict[str, tuple[InitialGeometryFrame, tuple[GoalSpec, ...]]] = {}
    for cid in (
        "P75_01_dpp_rect_pyr",
        "P75_47_mg_rtri",
        "P75_67_m0_cuboid_vol",
        "S2_17_prism_eqtri23_dihedral_ApBC_ABC",
        "S2_19_rightsq24_parallel_sec_M",
        "CPSEQ_CURVED_CONE_1",
        "CPSEQ_CURVED_CYL_1",
        "CGVIS_REF_C3_CONE_AXIAL_AND_VOL",
    ):
        sp = cases22[cid]
        if "item" in sp:
            fr, gs = sp["item"]["frame"], sp["item"]["goal_specs"]
        elif "frame" in sp:
            fr, gs = sp["frame"], sp["goal_specs"]
        else:
            br = B.bridge_verified_facts_to_construction_input(
                case_id=cid, problem_text=sp["problem_text"], raw_facts_payload=sp["payload"]
            )
            assert br.accepted and br.frame is not None
            fr, gs = br.frame, br.goal_specs
        selected[cid] = (fr, gs)

    for diag_cid in (
        "GCRPQ_BLIND_04_RTRI_MG_ANGLE_SPHERE",
        "GCRPQ_BLIND_05_PRISM_DIHEDRAL_NUM",
        "GCRPQ_BLIND_08_CUBOID_MG_VOL_DIAG",
        "GCRPQ_BLIND_09_CYL_NUM_NO_ORPHAN",
        "GCRPQ_BLIND_10_CYL_LAT_AREA_SYMB",
        "GCRPQ_BLIND_11_CONE_MG_NUM",
    ):
        mat = G.materialize_blind_case(iq_by_id[diag_cid])
        fr = next(x for x in mat if hasattr(x, "error_code"))
        gs = next(x for x in mat if isinstance(x, (list, tuple)) and x and hasattr(x[0], "goal_kind"))
        selected[diag_cid] = (fr, tuple(gs))

    out: dict[str, dict[str, Any]] = {}
    for cid, (fr, gs) in selected.items():
        pr, sc = _compile_case(fr, gs)
        out[cid] = {"frame": fr, "goal_specs": gs, "plan_result": pr, "scene3d": sc}
    return out


def test_cppfv_three_tier_copy_normalization() -> None:
    assert are_texts_paraphrase_or_duplicate(
        "Dựng trung điểm M của BC.", "Lấy điểm M là trung điểm đoạn thẳng BC."
    ) is True
    assert are_texts_paraphrase_or_duplicate(
        "Hạ SH vuông góc (ABCD) tại H.", "SH ⊥ (ABCD) theo hai đường cắt nhau."
    ) is False

    t1, s1, j1 = normalize_three_tier_step_copy(
        "Dựng trung điểm M của BC phục vụ phép dựng tiếp theo.",
        "Xác định trung điểm của đoạn thẳng phục vụ các bước dựng tiếp theo.",
        "Trung điểm đoạn thẳng.",
    )
    assert "phục vụ" not in t1
    assert s1 is None
    assert j1 is None

    t2, s2, j2 = normalize_three_tier_step_copy(
        "Hạ AH ⊥ SM tại H.",
        "AH ⊥ (SBC) tại H.",
        "Vì BC ⊥ (SAM) nên AH ⊥ BC, kết hợp AH ⊥ SM suy ra AH ⊥ (SBC).",
    )
    assert t2 == "Hạ AH ⊥ SM tại H."
    assert s2 == "AH ⊥ (SBC) tại H."
    assert j2 is not None and "suy ra AH ⊥ (SBC)" in j2


def test_cppfv_validator_19_checks_and_mutations(cppfv_regression_and_diag_suite: dict[str, dict[str, Any]]) -> None:
    for cid, entry in cppfv_regression_and_diag_suite.items():
        rep = validate_student_presentation_output(
            entry["scene3d"], entry["frame"], entry["plan_result"].best_plan.proof_graph
        )
        assert rep["valid"] is True, f"{cid} failed 19-check validator: {rep['issues']}"
        assert rep["check_count"] == 19

    p01 = cppfv_regression_and_diag_suite["P75_01_dpp_rect_pyr"]
    mg08 = cppfv_regression_and_diag_suite["GCRPQ_BLIND_08_CUBOID_MG_VOL_DIAG"]
    dih = cppfv_regression_and_diag_suite["S2_17_prism_eqtri23_dihedral_ApBC_ABC"]

    # Mutation 12: paraphrase subtitle
    sc12 = copy.deepcopy(p01["scene3d"])
    sc12["formation"]["steps"][1]["pedagogical_subtitle"] = "Tìm trung điểm EF làm bước tiếp theo phục vụ phép dựng tiếp theo."
    r12 = validate_student_presentation_output(sc12, p01["frame"], p01["plan_result"].best_plan.proof_graph)
    assert r12["checks"]["no_paraphrase_or_duplicate_subtitle"] is False

    # Mutation 13: empty/bogus justification on step 0
    sc13 = copy.deepcopy(p01["scene3d"])
    sc13["formation"]["steps"][0]["justification_text"] = "Vì đề cho sẵn khối chóp nên ghi nhận các đỉnh đáy theo đề bài."
    r13 = validate_student_presentation_output(sc13, p01["frame"], p01["plan_result"].best_plan.proof_graph)
    assert r13["checks"]["selective_valuable_justification"] is False

    # Mutation 14: proof prefix in Cap 1
    sc14 = copy.deepcopy(p01["scene3d"])
    sc14["formation"]["steps"][1]["learner_text"] = "Vì tam giác cân nên hạ đường cao."
    r14 = validate_student_presentation_output(sc14, p01["frame"], p01["plan_result"].best_plan.proof_graph)
    assert r14["checks"]["step_copy_semantic_alignment"] is False

    # Mutation 15: missing active_goal_groups in multi-goal scene
    sc15 = copy.deepcopy(mg08["scene3d"])
    sc15["formation"]["steps"][-1]["active_goal_groups"] = []
    r15 = validate_student_presentation_output(sc15, mg08["frame"], mg08["plan_result"].best_plan.proof_graph)
    assert r15["checks"]["multi_goal_readout_completeness"] is False

    # Mutation 16: superseded_math_helper leaked into focus_ids
    sc16 = copy.deepcopy(dih["scene3d"])
    sup_obj = next(o for o in sc16["objects"] if o.get("visual_role") == "superseded_math_helper")
    sc16["formation"]["steps"][-1]["focus_ids"].append(sup_obj["id"])
    r16 = validate_student_presentation_output(sc16, dih["frame"], dih["plan_result"].best_plan.proof_graph)
    assert r16["checks"]["auxiliary_lifecycle_completeness"] is False

    # Mutation 17: cross-goal auxiliary kept active past earlier goal end
    sc17 = copy.deepcopy(mg08["scene3d"])
    early_aux = next(
        (
            o for o in sc17["objects"]
            if o.get("origin") != "given"
            and o.get("visual_role") in ("construction_helper", "cutting_plane", "solid_face_plane")
            and o["visibility_lifecycle"].get("hide_after_step") is not None
            and o["visibility_lifecycle"]["hide_after_step"] >= 0
        ),
        None,
    )
    if early_aux is not None:
        early_aux["visibility_lifecycle"]["hide_after_step"] = len(sc17["formation"]["steps"]) + 5
        r17 = validate_student_presentation_output(sc17, mg08["frame"], mg08["plan_result"].best_plan.proof_graph)
        assert r17["checks"]["cross_goal_auxiliary_isolation"] is False

    # Mutation 18: corrupt dihedral perpendicular_witness
    sc18 = copy.deepcopy(dih["scene3d"])
    dseg = next(o for o in sc18["objects"] if o.get("producer") == "dihedral_linear_angle_witness" and o.get("type") == "segment3")
    dseg["perpendicular_witness"]["marker"]["v"] = ["1", "1", "1"]
    r18 = validate_student_presentation_output(sc18, dih["frame"], dih["plan_result"].best_plan.proof_graph)
    assert r18["checks"]["dihedral_grounded_perp_witness"] is False

    # Mutation 19: event count mismatch breaks consistency
    sc19 = copy.deepcopy(p01["scene3d"])
    sc19["events"].pop()
    r19 = validate_student_presentation_output(sc19, p01["frame"], p01["plan_result"].best_plan.proof_graph)
    assert r19["checks"]["sample_and_generated_contract_consistency"] is False


def test_cppfv_dihedral_grounded_markers_and_obtuse(cppfv_regression_and_diag_suite: dict[str, dict[str, Any]]) -> None:
    sc = cppfv_regression_and_diag_suite["S2_17_prism_eqtri23_dihedral_ApBC_ABC"]["scene3d"]
    sup_helpers = [o for o in sc["objects"] if o.get("visual_role") == "superseded_math_helper"]
    sup_ids = {o["id"] for o in sup_helpers}
    assert {"pl_dihedral", "ray_p1", "ray_p2"}.issubset(sup_ids)
    for o in sup_helpers:
        lc = o["visibility_lifecycle"]
        assert lc["hide_after_step"] == -1
        assert lc["reappear_steps"] == []
    for st in sc["formation"]["steps"]:
        assert not (sup_ids & set(st.get("focus_ids") or ()))
        assert not (sup_ids & set(st.get("highlighted_ids") or ()))

    dih_segs = [o for o in sc["objects"] if o.get("producer") == "dihedral_linear_angle_witness" and o.get("type") == "segment3"]
    assert len(dih_segs) == 2
    for ds in dih_segs:
        pw = ds["perpendicular_witness"]
        assert pw["relation"] == "line_perp_line"
        assert str(pw["foot_id"]).startswith("dih_mid_")
        ok, code = certificates.verify_perpendicular_witness(pw, sc, segment_obj=ds)
        assert ok is True, f"Certificate check failed: {code}"

    # Synthetic obtuse dihedral tetrahedron (A=(0,0,0), B=(2,0,0), C=(0,2,0), S=(0,-1,2)):
    # rays perpendicular to edge AB at midpoint M=(1,0,0): r1 || (0,2,0), r2 || (0,-1,2) -> dot = -2 < 0
    pts_obt = {
        "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
        "B": E.Vec3(Fraction(2), Fraction(0), Fraction(0)),
        "C": E.Vec3(Fraction(0), Fraction(2), Fraction(0)),
        "S": E.Vec3(Fraction(0), Fraction(-1), Fraction(2)),
    }
    poly_obt = S.Polyhedron(
        vertices=(pts_obt["A"], pts_obt["B"], pts_obt["C"], pts_obt["S"]),
        faces=((0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3)),
    )
    id_g = (
        (Fraction(1), Fraction(0), Fraction(0)),
        (Fraction(0), Fraction(1), Fraction(0)),
        (Fraction(0), Fraction(0), Fraction(1)),
    )
    fr_obt = InitialGeometryFrame(
        case_id="CPPFV_SYNTH_OBTUSE_DIHEDRAL",
        problem_text="Cho tứ diện S.ABC có A(0;0;0), B(2;0;0), C(0;2;0), S(0;-1;2). Tính góc giữa hai mặt phẳng (ABC) và (SAB).",
        length_unit="1",
        chart_metric=M.Metric(id_g),
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points=pts_obt,
        lines={},
        segments={},
        planes={},
        polyhedron=poly_obt,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
    )
    gs_obt = (GoalSpec(goal_kind="angle_plane_plane", operands={"plane1": ("A", "B", "C"), "plane2": ("S", "A", "B")}),)
    pr_obt, sc_obt = _compile_case(fr_obt, gs_obt)
    pg_obt = pr_obt.best_plan.proof_graph
    dih_nd = next(n for n in pg_obt.nodes if n.producing_operation_id == "op.construct_dihedral_linear_angle")
    wit = detect_dihedral_linear_angle_witness(fr_obt, pg_obt, dih_nd, {"edge_AB": "AB", "day_ABC": "(ABC)", "pl_SAB": "(SAB)"})
    assert wit is not None and wit["is_obtuse"] is True
    assert validate_student_presentation_output(sc_obt, fr_obt, pg_obt)["valid"] is True
    all_obt_text = "\n".join(
        f"{st.get('pedagogical_subtitle', '')}\n{st.get('justification_text', '')}"
        for st in sc_obt["formation"]["steps"]
    )
    assert "180° −" in all_obt_text


def test_cppfv_multi_goal_folding_and_standalone_observation(cppfv_regression_and_diag_suite: dict[str, dict[str, Any]]) -> None:
    # Multi-goal problems fold every goal onto its true supporting construction step with zero redundant trailing steps
    for mg_cid in (
        "GCRPQ_BLIND_04_RTRI_MG_ANGLE_SPHERE",
        "GCRPQ_BLIND_08_CUBOID_MG_VOL_DIAG",
        "GCRPQ_BLIND_09_CYL_NUM_NO_ORPHAN",
        "GCRPQ_BLIND_11_CONE_MG_NUM",
    ):
        entry = cppfv_regression_and_diag_suite[mg_cid]
        sc = entry["scene3d"]
        steps = sc["formation"]["steps"]
        qty_ids = {o["id"] for o in sc["objects"] if o["type"] == "quantity"}
        read_ids = {r for st in steps for r in (st.get("readout_ids") or ())}
        assert qty_ids <= read_ids
        assert all(st.get("active_goal_groups") for st in steps)
        # Verify zero redundant observation steps
        assert all(
            not (st.get("semantic_kind") == "FINAL_RESULT" and not [x for x in st.get("created_ids", ()) if not x.startswith("kq_")])
            for st in steps
        ), f"{mg_cid} left an unfolded OBSERVATION step despite supporting constructions"

    # A goal read directly off the given solid folds onto the step completing that solid: no closing step restates it
    sc_cyl_lat = cppfv_regression_and_diag_suite["GCRPQ_BLIND_10_CYL_LAT_AREA_SYMB"]["scene3d"]
    cyl_lat_steps = sc_cyl_lat["formation"]["steps"]
    assert any(st.get("presentation_role") == "CONSTRUCTION" and st.get("readout_ids") for st in cyl_lat_steps)
    assert not any(st.get("presentation_role") == "OBSERVATION" and st.get("readout_ids") for st in cyl_lat_steps)

    # Right-prism cuboid volume folds kq_goal directly onto the solid completion step without a formal height step
    sc_cub = cppfv_regression_and_diag_suite["P75_67_m0_cuboid_vol"]["scene3d"]
    assert len(sc_cub["formation"]["steps"]) == 3
    assert sc_cub["formation"]["steps"][-1]["pedagogical_category"] == "given"
    assert "kq_goal" in (sc_cub["formation"]["steps"][-1].get("readout_ids") or ())

    # Mixed multi-goal: CPSEQ_CURVED_CYL_1 folds section area, distance and the direct lateral area
    sc_cyl = cppfv_regression_and_diag_suite["CPSEQ_CURVED_CYL_1"]["scene3d"]
    cyl_steps = sc_cyl["formation"]["steps"]
    assert any(st.get("presentation_role") == "CONSTRUCTION" and st.get("readout_ids") for st in cyl_steps)
    assert not any(st.get("presentation_role") == "OBSERVATION" and st.get("readout_ids") for st in cyl_steps)
    assert {o["id"] for o in sc_cyl["objects"] if o["type"] == "quantity"} <= {r for st in cyl_steps for r in (st.get("readout_ids") or ())}


def test_cppfv_lifecycle_official_samples_and_vacl(cppfv_regression_and_diag_suite: dict[str, dict[str, Any]]) -> None:
    # Cutting plane on S2_19 receives cutting_plane role
    sc_19 = cppfv_regression_and_diag_suite["S2_19_rightsq24_parallel_sec_M"]["scene3d"]
    assert any(o.get("visual_role") == "cutting_plane" for o in sc_19["objects"])

    # All 22 official samples pass 3-tier language, category, raw ID, and zero-answer-leak validation
    sample_count = 0
    for fname in ("geometry-samples.json", "advanced-geometry-samples.json"):
        data = json.loads((REPO_ROOT / "frontend" / "src" / "data" / fname).read_text(encoding="utf-8"))
        for it in data["samples"]:
            sample_count += 1
            env = it.get("envelope") or {}
            sc_s = env.get("scene3d") or env.get("scene") or (env.get("payload") or {}).get("scene3d") or {}
            if not sc_s:
                sc_s = next(v for v in env.values() if isinstance(v, dict) and "objects" in v and "events" in v)
            rep = validate_official_sample_scene_presentation(sc_s)
            assert rep["valid"] is True, f"Official sample {it.get('id')} failed: {rep['issues']}"
    assert sample_count == 22

    # Step Editor editability on multi-goal folded step + Teacher/Admin vs Student RBAC invariants
    mg08 = cppfv_regression_and_diag_suite["GCRPQ_BLIND_08_CUBOID_MG_VOL_DIAG"]
    ctx = build_edit_context_from_plan_result(
        problem_id="GCRPQ_BLIND_08_CUBOID_MG_VOL_DIAG",
        problem_text=mg08["frame"].problem_text,
        structural_family="prism",
        frame=mg08["frame"],
        goal_specs=mg08["goal_specs"],
        plan_result=mg08["plan_result"],
    )
    given_vol_step = next(
        st for st in mg08["scene3d"]["formation"]["steps"]
        if st.get("readout_ids") and st.get("pedagogical_category") == "given"
    )
    assert inspect_step_editability(ctx, given_vol_step["step_id"]).editable is False
    folded_mg_step = next(
        st for st in mg08["scene3d"]["formation"]["steps"]
        if st.get("readout_ids")
        and st.get("presentation_role") == "CONSTRUCTION"
        and st.get("pedagogical_category") != "given"
    )
    assert inspect_step_editability(ctx, folded_mg_step["step_id"]).editable is True
    assert STUDENT_TRAINING_ALLOWED is False
    assert set(AUTHORIZED_TRAINING_ROLES) == {"admin", "teacher"}
