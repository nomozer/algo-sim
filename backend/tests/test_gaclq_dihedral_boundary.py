# -*- coding: utf-8 -*-
"""GACLQ Stage-A (§4.1): Dihedral `[0°, 180°]` vs Two-Plane `[0°, 90°]` Capability Boundary Tests."""
from __future__ import annotations

from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
SPCSC_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "semantic-presentation-contract-and-ss2-closure"
CPPFV_TOOLS = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "construction-presentation-policy-final-validation" / "tools"
GCRPQ_TOOLS = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "generalized-construction-reliability-pedagogical-qualification" / "tools"
for _p in (str(BACKEND_DIR), str(CPPFV_TOOLS), str(GCRPQ_TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cppfv_common as CP  # noqa: E402
from app.ai.local_geometry_parser import parse_geometry_problem_locally  # noqa: E402
from app.simulation.construction import (  # noqa: E402
    answer_equivalence as AE,
    bridge as B,
    operators as OP,
    policy as P,
    presentation_adapter as PA,
)
from app.simulation.construction.educational_presentation import validate_student_presentation_output  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, GoalSpec, SearchBudget  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
from app.simulation.geometry_functions.typed_fact_next import (  # noqa: E402
    GOAL_TARGET_ALTERNATIVES,
    TypedFactNextValidationError,
    parse_typed_fact_next_v2,
)

SPCSC_IQ_PATH = SPCSC_DIR / "preregistered" / "spcsc_internal_qualification_set.json"
EXPECTED_SPCSC_IQ_SHA256 = "111829488f18f1d9bf9b7c6edfce11a7c579a83f77e26c25f510168b879b3705"
EXPECTED_REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
EXPECTED_REL98_WEIGHTS_SHA256 = "3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca"
EXPECTED_OPERATOR_CONTRACT_HASH_V2 = "be5d09cbf387319c"


@pytest.fixture(scope="module")
def spcsc_iq_cases() -> dict[str, dict[str, Any]]:
    raw_bytes = SPCSC_IQ_PATH.read_bytes()
    assert hashlib.sha256(raw_bytes).hexdigest() == EXPECTED_SPCSC_IQ_SHA256
    data = json.loads(raw_bytes.decode("utf-8"))
    return {c["case_id"]: c for c in data["cases"]}


def _extract_frame_and_goals(spec: dict[str, Any]) -> tuple[Any, tuple[GoalSpec, ...]]:
    mat = CP.materialize_case(spec)
    frame = next(x for x in mat if hasattr(x, "chart_metric") and hasattr(x, "points"))
    goals = tuple(next(x for x in mat if isinstance(x, (list, tuple)) and x and hasattr(x[0], "goal_kind")))
    return frame, goals


def test_frozen_dihedral_goal_inventory_and_rel98_contract_invariants() -> None:
    assert "angle_plane_plane" in OP.SUPPORTED_GOAL_KINDS
    assert "dihedral_angle" not in OP.SUPPORTED_GOAL_KINDS
    assert "dihedral_angle" not in OP.RESEARCH_V3_GOAL_KINDS
    assert "dihedral_angle" not in OP.ALL_GOAL_KINDS
    assert OP.OPERATOR_SPECS["op.construct_dihedral_linear_angle"].registry_function_id == "dihedral_angle"

    assert P.operator_contract_hash_v2() == EXPECTED_OPERATOR_CONTRACT_HASH_V2
    rel98_bytes = (BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH).read_bytes()
    assert hashlib.sha256(rel98_bytes).hexdigest() == EXPECTED_REL98_SHA256
    assert json.loads(rel98_bytes.decode("utf-8"))["weights_sha256"] == EXPECTED_REL98_WEIGHTS_SHA256


def test_true_half_plane_dihedral_goalspec_fails_closed_without_coercing_120_to_60(
    spcsc_iq_cases: dict[str, dict[str, Any]],
) -> None:
    iq05_spec = spcsc_iq_cases["SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL"]
    frame, goals = _extract_frame_and_goals(iq05_spec)
    assert len(goals) == 1 and goals[0].goal_kind == "dihedral_angle"

    # Exact Gram verification on P.EUV: UE ⟂ PU, UV ⟂ PU, and <UE, UV>_G = -8 < 0 => true [E, PU, V] = 120° (not 60°).
    u_vec, e_vec, v_vec, p_vec = frame.points["U"], frame.points["E"], frame.points["V"], frame.points["P"]
    ue, uv, up = e_vec - u_vec, v_vec - u_vec, p_vec - u_vec
    with M.using(frame.chart_metric):
        assert M.dot(ue, up) == 0 and M.dot(uv, up) == 0
        assert M.dot(ue, ue) == Fraction(16) and M.dot(uv, uv) == Fraction(16)
        assert M.dot(ue, uv) == Fraction(-8)  # cos(120°) = -8 / sqrt(16*16) = -1/2 < 0

    planner = DynamicConstructionPlanner(mode="v2")
    bd = SearchBudget(**CP.BUDGET_COMMON, **P.SEARCH_ENGINES[CP.CPSEQ_ENGINE])
    gf = CP.guide_factory(CP.REL98_PROFILE)

    for guide in (None, gf()):
        res = planner.plan(frame=frame, goal_specs=goals, budget=bd, policy_guide=guide)
        assert res.status == "UNSUPPORTED_OPERATOR"
        assert res.failure_code == "UNSUPPORTED_OPERATOR"
        assert res.plans == () and res.best_plan is None

    # Answer comparator never equates cos²=1/4 across [0°, 180°] dihedral_angle goals.
    assert "angle_plane_plane" in AE.ANGLE_0_90_FAMILIES
    assert "dihedral_angle" not in AE.ANGLE_0_90_FAMILIES
    cmp_rep = AE.compare_answers(
        hybrid_calls=[{"id": "q1", "fn": "ask_dihedral_angle", "args": {"plane1": ["P", "U", "E"], "plane2": ["P", "V", "U"]}}],
        hybrid_exact={"q1": {"coef": "1/4", "dim": 0, "unit": None}},
        planner_goals=[
            {
                "goal_kind": "dihedral_angle",
                "operands": goals[0].operands,
                "exact": {"text": "120°", "cos_sq": "1/4", "dim": 0, "unit": ""},
            }
        ],
    )
    assert cmp_rep["verdict"] == AE.UNKNOWN


def test_undirected_angle_plane_plane_on_obtuse_geometry_serves_acute_60_with_supplement_witness(
    spcsc_iq_cases: dict[str, dict[str, Any]],
) -> None:
    planner = DynamicConstructionPlanner(mode="v2")
    bd = SearchBudget(**CP.BUDGET_COMMON, **P.SEARCH_ENGINES[CP.CPSEQ_ENGINE])
    gf = CP.guide_factory(CP.REL98_PROFILE)

    # 1) SPCSC_IQ_04: Rhombus base ∠NMQ = 120°, genuinely asking undirected angle between (KMN) and (KQM) -> 60°
    fr04, gs04 = _extract_frame_and_goals(spcsc_iq_cases["SPCSC_IQ_04_PYR_RHOMBUS_ANGLE_PLANES"])
    assert gs04[0].goal_kind == "angle_plane_plane"
    pr04 = planner.plan(frame=fr04, goal_specs=gs04, budget=bd, policy_guide=gf())
    assert pr04.status == "GOAL_VERIFIED" and pr04.best_plan is not None
    assert pr04.best_plan.answers["q1"] == "60°"
    assert pr04.best_plan.answers_exact["q1"]["cos_sq"] == "1/4"

    sc04 = PA.compile_proof_graph_to_scene3d(fr04, pr04.best_plan.proof_graph, pr04.best_plan.presentation_graph)
    vr04 = verify_full_proof_and_scene(pr04.best_plan.proof_graph, fr04.chart_metric, scene3d=sc04, strict_node_replay=True)
    assert vr04.passed is True
    val04 = validate_student_presentation_output(sc04, fr04, pr04.best_plan.proof_graph)
    assert val04["valid"] is True, val04["issues"]
    meta04 = next(
        (st.get("angle_witness_meta") for st in sc04["formation"]["steps"] if isinstance(st.get("angle_witness_meta"), dict)),
        None,
    )
    assert meta04 is not None and meta04["is_obtuse"] is True
    assert meta04["ray1_id"] and meta04["ray2_id"]
    all_copy04 = "\n".join(
        f"{st.get('learner_text', '')}\n{st.get('pedagogical_subtitle', '')}\n{st.get('justification_text', '')}"
        for st in sc04["formation"]["steps"]
    )
    assert "180° − ∠NMQ" in all_copy04

    # 2) Paired undirected variant on P.EUV (∠EUV = 120°): asking angle between planes (PUE) and (PVU) -> 60° + 180° − ∠EUV
    iq05_two_plane = json.loads(json.dumps(spcsc_iq_cases["SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL"]))
    iq05_two_plane["case_id"] = "GACLQ_PAIR_PEUV_UNDIRECTED_PLANES"
    iq05_two_plane["problem_text"] = (
        "Cho hình chóp P.EUV có EU = UV = 4dm, góc EUV bằng 120°, PU vuông góc với (EUV) và PU = 7dm. "
        "Tính góc giữa hai mặt phẳng (PUE) và (PVU)."
    )
    iq05_two_plane["poly_config"]["goals"] = [
        {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["P", "U", "E"], "plane2": ["P", "V", "U"]}, "length_unit": "dm"}
    ]
    fr_pair, gs_pair = _extract_frame_and_goals(iq05_two_plane)
    pr_pair = planner.plan(frame=fr_pair, goal_specs=gs_pair, budget=bd, policy_guide=gf())
    assert pr_pair.status == "GOAL_VERIFIED" and pr_pair.best_plan is not None
    assert pr_pair.best_plan.answers["q1"] == "60°"
    assert pr_pair.best_plan.answers_exact["q1"]["cos_sq"] == "1/4"
    sc_pair = PA.compile_proof_graph_to_scene3d(fr_pair, pr_pair.best_plan.proof_graph, pr_pair.best_plan.presentation_graph)
    val_pair = validate_student_presentation_output(sc_pair, fr_pair, pr_pair.best_plan.proof_graph)
    assert val_pair["valid"] is True, val_pair["issues"]
    copy_pair = "\n".join(
        f"{st.get('learner_text', '')}\n{st.get('pedagogical_subtitle', '')}\n{st.get('justification_text', '')}"
        for st in sc_pair["formation"]["steps"]
    )
    assert "180° − ∠EUV" in copy_pair


def test_typed_fact_next_and_bridge_dihedral_boundary_behaviors() -> None:
    # (A) TypedFactNext /2 schema strictly rejects half-plane {'point_a', 'edge', 'point_b'} target keys on angle goals.
    assert GOAL_TARGET_ALTERNATIVES["angle"] == [["line", "plane"], ["line1", "line2"], ["plane1", "plane2"]]
    t_so_do = (
        "Cho hình chóp P.EUV có EU = UV = 4dm, góc EUV bằng 120°, PU vuông góc với (EUV) và PU = 7dm. "
        "Tính số đo góc nhị diện [E, PU, V]."
    )
    base_payload: dict[str, Any] = {
        "schema_version": "typed-fact-next/2",
        "problem_text": t_so_do,
        "length_unit": "1",
        "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "P.EUV", "quote": "Cho hình chóp P.EUV"}],
        "premises": [
            {"kind": "segment_length", "args": {"segment": ["E", "U"], "value": "4"}, "quote": "EU = UV = 4dm", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["U", "V"], "value": "4"}, "quote": "EU = UV = 4dm", "solid_id": "s1"},
            {"kind": "vertex_angle", "args": {"vertex": "U", "rays": ["E", "V"], "value": "120"}, "quote": "góc EUV bằng 120°", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["P", "U"], "plane": ["E", "U", "V"]}, "quote": "PU vuông góc với (EUV)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["P", "U"], "value": "7"}, "quote": "PU = 7dm", "solid_id": "s1"},
        ],
        "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình chóp P.EUV"}],
    }
    with pytest.raises(TypedFactNextValidationError) as exc_info:
        parse_typed_fact_next_v2(
            {
                **base_payload,
                "math_goals": [
                    {
                        "goal_id": "q1",
                        "kind": "measurement",
                        "goal_type": "angle",
                        "target": {"point_a": "E", "edge": ["P", "U"], "point_b": "V"},
                        "solid_id": "s1",
                        "quote": "Tính số đo góc nhị diện [E, PU, V]",
                    }
                ],
            }
        )
    assert exc_info.value.code == "INVALID_MATH_GOAL"

    # (B) SPCSC_IQ_05 exact prose ("Tính số đo góc nhị diện [E, PU, V]."): "số đo góc" needs the output policy, which
    # construction/bridge.py now forwards to the Source Gate like the Hybrid route does.
    for extra in ({}, {"requested_unit": "deg"}):
        p_iq05 = parse_typed_fact_next_v2(
            {
                **base_payload,
                "math_goals": [
                    {
                        "goal_id": "q1",
                        "kind": "measurement",
                        "goal_type": "angle",
                        "target": {"plane1": ["E", "P", "U"], "plane2": ["V", "P", "U"]},
                        "solid_id": "s1",
                        "quote": "Tính số đo góc nhị diện [E, PU, V]",
                        **extra,
                    }
                ],
            }
        )
        bo_so_do = B.bridge_verified_facts_to_construction_input(
            case_id="GACLQ_IQ05_SO_DO",
            problem_text=t_so_do,
            raw_facts_payload=p_iq05,
        )
        if not extra:
            # No unit requested: the Source Gate refuses the measure wording, exactly as on the Hybrid route.
            assert bo_so_do.accepted is False
            assert bo_so_do.source_gate_status == "REFUSED"
            assert bo_so_do.source_gate_code == "QUESTION_CONTEXT_UNSUPPORTED"
            continue
        # With the unit requested the bridge now applies the same output policy as Hybrid (it used to drop it and
        # refuse): the source is accepted, the obtuse dihedral stays `dihedral_angle` (never coerced to the acute
        # plane-plane 60°) and the frozen planner fails closed — no wrong answer can be served.
        assert bo_so_do.accepted is True and bo_so_do.source_gate_status == "VERIFIED"
        assert [g.goal_kind for g in bo_so_do.goal_specs] == ["dihedral_angle"]
        res_so_do = DynamicConstructionPlanner(mode="v2").plan(frame=bo_so_do.frame, goal_specs=bo_so_do.goal_specs)
        assert res_so_do.status == "UNSUPPORTED_OPERATOR" and res_so_do.plans == ()

    # (C) Bare bracketed obtuse dihedral ("Tính góc nhị diện [E, PU, V]." without "số đo", 120°):
    # Exact rational Gram determinant N_AB < 0 prevents bridge.py from coercing [E, PU, V] to acute angle_plane_plane (60°),
    # preserving GoalSpec(goal_kind="dihedral_angle") -> deterministic fail-closed UNSUPPORTED_OPERATOR in frozen planner.py.
    t_bare_obtuse = (
        "Cho hình chóp P.EUV có EU = UV = 4a, góc EUV bằng 120°, PU vuông góc với (EUV) và PU = 7a. "
        "Tính góc nhị diện [E, PU, V]."
    )
    pr_bare = parse_geometry_problem_locally(t_bare_obtuse)
    assert pr_bare.status == "LOCAL_PARSE_COMPLETE" and pr_bare.payload is not None
    bo_bare = B.bridge_verified_facts_to_construction_input(
        case_id="GACLQ_IQ05_BARE_OBTUSE_FAIL_CLOSED",
        problem_text=t_bare_obtuse,
        raw_facts_payload=pr_bare.payload,
    )
    assert bo_bare.accepted is True and bo_bare.frame is not None
    assert len(bo_bare.goal_specs) == 1 and bo_bare.goal_specs[0].goal_kind == "dihedral_angle"
    res_bare = DynamicConstructionPlanner(mode="v2").plan(frame=bo_bare.frame, goal_specs=bo_bare.goal_specs)
    assert res_bare.status == "UNSUPPORTED_OPERATOR"
    assert res_bare.failure_code == "UNSUPPORTED_OPERATOR"
    assert res_bare.plans == () and res_bare.best_plan is None

    # (D) Derived-point obtuse bracketed dihedral ("Gọi M là trung điểm của PE. Tính góc nhị diện [M, PU, V].", 120°):
    # bridge.py replays pending midpoint M on exact Gram metric, finds N_AB < 0, and fails closed as dihedral_angle.
    t_mid_obtuse = (
        "Cho hình chóp P.EUV có EU = UV = 4a, góc EUV bằng 120°, PU vuông góc với (EUV) và PU = 7a. "
        "Gọi M là trung điểm của PE. Tính góc nhị diện [M, PU, V]."
    )
    pr_mid = parse_geometry_problem_locally(t_mid_obtuse)
    assert pr_mid.status == "LOCAL_PARSE_COMPLETE" and pr_mid.payload is not None
    bo_mid = B.bridge_verified_facts_to_construction_input(
        case_id="GACLQ_IQ05_DERIVED_MID_OBTUSE_FAIL_CLOSED",
        problem_text=t_mid_obtuse,
        raw_facts_payload=pr_mid.payload,
    )
    assert bo_mid.accepted is True and bo_mid.frame is not None
    assert len(bo_mid.goal_specs) == 1 and bo_mid.goal_specs[0].goal_kind == "dihedral_angle"
    res_mid = DynamicConstructionPlanner(mode="v2").plan(frame=bo_mid.frame, goal_specs=bo_mid.goal_specs)
    assert res_mid.status == "UNSUPPORTED_OPERATOR" and res_mid.plans == ()

    # (E) Certified non-obtuse bracketed dihedral ([0°, 90°], N_AB >= 0): [S, BC, A] == angle_plane_plane((SBC), (ABC)) = 45°
    t_acute = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy và SA = a. "
        "Tính góc nhị diện [S, BC, A]."
    )
    pr_acute = parse_geometry_problem_locally(t_acute)
    assert pr_acute.status == "LOCAL_PARSE_COMPLETE" and pr_acute.payload is not None
    bo_acute = B.bridge_verified_facts_to_construction_input(
        case_id="GACLQ_ACUTE_DIHEDRAL_PRESERVED",
        problem_text=t_acute,
        raw_facts_payload=pr_acute.payload,
    )
    assert bo_acute.accepted is True and bo_acute.frame is not None
    assert len(bo_acute.goal_specs) == 1 and bo_acute.goal_specs[0].goal_kind == "angle_plane_plane"
    res_acute = DynamicConstructionPlanner(mode="v2").plan(frame=bo_acute.frame, goal_specs=bo_acute.goal_specs)
    assert res_acute.status == "GOAL_VERIFIED" and res_acute.best_plan is not None
    assert res_acute.best_plan.answers["q1"] == "45°"
