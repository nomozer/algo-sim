# -*- coding: utf-8 -*-
"""Final reconciliation regression suite for Session 2 (P1.1, P1.2, P2, P3, P5)."""
from __future__ import annotations

import dataclasses
import json
import os
from fractions import Fraction
from pathlib import Path
from types import MappingProxyType

import pytest

os.environ["ALLOW_LIVE_AI"] = "0"

from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.operators import (  # noqa: E402
    OPERATOR_SPECS,
    SUPPORTED_GOAL_KINDS,
    export_operator_inventory,
    verify_operator_contract_compliance,
)
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.policy import (  # noqa: E402
    FEATURE_DIM,
    OP_CATEGORIES,
    OPTIMIZED_S2_SEARCH_FLAGS,
    WITNESS_RELATIONS,
    PolicyLoadError,
    load_policy_artifact,
    operator_contract_hash,
)
from app.simulation.construction.state import make_initial_search_state  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402

_REPO_ROOT = Path(__file__).resolve().parents[3]
_V3_S1_PATH = _REPO_ROOT / "backend" / "app" / "simulation" / "construction" / "policy_artifacts" / "axo-construction-policy-v3_s1.json"


def _parse_and_bridge(text: str, cid: str):
    parsed = parse_geometry_problem_locally(text)
    assert parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None, (cid, parsed.status, parsed.reason_code)
    br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=text, raw_facts_payload=parsed.payload)
    assert br.accepted and br.frame is not None and br.goal_specs, (cid, br.source_gate_code, br.source_gate_reason)
    return br


# ---------------------------------------------------------------------------
# P1.1: Deep immutability & _sig_cache safety
# ---------------------------------------------------------------------------
def test_p1_1_planner_search_state_immutability_and_sig_cache() -> None:
    br = _parse_and_bridge(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính thể tích khối chóp S.ABCD.",
        "p11_state",
    )
    st0 = make_initial_search_state(br.frame)
    for attr in ("objects", "key_to_ids", "last_node_by_object", "relation_node_ids", "label_aliases"):
        mapping = getattr(st0, attr)
        assert isinstance(mapping, MappingProxyType), attr
        with pytest.raises(TypeError):
            mapping["__illegal__"] = None  # type: ignore[index]

    sig0 = st0.canonical_state_signature()
    assert st0._sig_cache == sig0
    assert st0.recompute_state_signature() == sig0

    # Variant 1: dataclasses.replace on relations must NOT alias parent _sig_cache
    st_rel = dataclasses.replace(
        st0,
        relations=frozenset(set(st0.relations) | {("synthetic_witness", ("pt_A",))}),
    )
    assert st_rel._sig_cache is None
    sig_rel = st_rel.canonical_state_signature()
    assert sig_rel != sig0
    assert sig_rel == st_rel.recompute_state_signature()
    assert st0._sig_cache == sig0

    # Variant 2: objects difference
    objs2 = dict(st0.objects)
    first_k = next(iter(objs2))
    objs2["pt_EXTRA_SYNTH"] = dataclasses.replace(objs2[first_k], object_id="pt_EXTRA_SYNTH", canonical_geom_key="pt(99,99,99)")
    st_obj = dataclasses.replace(st0, objects=objs2)
    assert st_obj._sig_cache is None
    assert st_obj.canonical_state_signature() != sig0
    assert st_obj.canonical_state_signature() == st_obj.recompute_state_signature()

    # Variant 3: label_aliases difference
    st_alias = dataclasses.replace(st0, label_aliases={"pt_TMP": "pt_A"})
    assert st_alias.canonical_state_signature() != sig0
    assert st_alias.canonical_state_signature() == st_alias.recompute_state_signature()


# ---------------------------------------------------------------------------
# P1.2: Completeness guards in optimized-s2 pruning & edge ordering
# ---------------------------------------------------------------------------
def test_p1_2_multigoal_root_projection_not_pruned_after_goal1_aux() -> None:
    br_int = _parse_and_bridge(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tìm giao tuyến của (SAB) và (SCD).",
        "p12_mg_1",
    )
    br_dist = _parse_and_bridge(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính khoảng cách từ A đến mặt phẳng (SBD).",
        "p12_mg_2",
    )
    combined_goals = (br_int.goal_specs[0], br_dist.goal_specs[0])
    res = DynamicConstructionPlanner(mode="v2").plan(
        frame=br_int.frame,
        goal_specs=combined_goals,
        budget=SearchBudget(max_plans=1, **OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res.status == "GOAL_VERIFIED" and res.plans, (res.status, res.failure_code, res.failure_detail)
    answers = list(res.plans[0].answers.values())
    assert len(answers) == 2
    assert answers[1] == "2a√3/3"


def test_p1_2_deferred_projection_after_derived_line_plane_meet() -> None:
    # Distance from midpoint M of BC to (SBD): requires pending midpoint M first, then projecting M at depth >= 1.
    br = _parse_and_bridge(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của BC. Tính khoảng cách từ M đến mặt phẳng (SBD).",
        "p12_deferred_proj",
    )
    res_opt = DynamicConstructionPlanner(mode="v2").plan(
        frame=br.frame,
        goal_specs=br.goal_specs,
        budget=SearchBudget(max_plans=2, **OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res_opt.status == "GOAL_VERIFIED" and res_opt.plans, (res_opt.status, res_opt.failure_detail)
    assert res_opt.plans[0].answer == "a√3/3"

    # Angle between oblique line SC and vertical face (SAB)
    br_ang = _parse_and_bridge(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính góc giữa đường thẳng SC và mặt phẳng (SAB).",
        "p12_ang_sc_sab",
    )
    res_ang = DynamicConstructionPlanner(mode="v2").plan(
        frame=br_ang.frame,
        goal_specs=br_ang.goal_specs,
        budget=SearchBudget(max_plans=2, **OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res_ang.status == "GOAL_VERIFIED" and res_ang.plans, (res_ang.status, res_ang.failure_detail)


def test_p1_2_fourth_lateral_edge_sd_midpoint_prioritized_in_circumsphere() -> None:
    br = _parse_and_bridge(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của SD. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.",
        "p12_4th_edge_sd",
    )
    res = DynamicConstructionPlanner(mode="v2").plan(
        frame=br.frame,
        goal_specs=br.goal_specs,
        budget=SearchBudget(max_plans=2, **OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res.status == "GOAL_VERIFIED" and res.plans, (res.status, res.failure_detail)
    assert res.plans[0].answer == "a√3"
    first_plan_uses_sd_midpoint = any(
        n.producing_operation_id == "op.plane_through_point_perp_line"
        and "M" in n.input_object_ids
        for n in res.plans[0].proof_graph.nodes
    )
    assert first_plan_uses_sd_midpoint, "Expected given midpoint M on 4th edge SD to be prioritized before [:3] truncation"


def test_box_circumsphere_centre_is_space_diagonal_midpoint_and_bisector_method_is_kept() -> None:
    br = _parse_and_bridge(
        "Cho hình hộp chữ nhật EFGH.E'F'G'H' có EF = 1, EH = 2 và EE' = 2. Tính bán kính mặt cầu ngoại tiếp hình hộp chữ nhật.",
        "box_circum_space_diagonal",
    )
    res = DynamicConstructionPlanner(mode="v2").plan(
        frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=3, **OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res.status == "GOAL_VERIFIED" and len(res.plans) >= 2, (res.status, res.failure_detail)
    assert {p.answer for p in res.plans} == {"3/2"}

    def _sphere_inputs(plan):
        return next(n.geometry_context["inputs"] for n in plan.proof_graph.nodes if n.producing_operation_id == "op.circumscribed_sphere_polyhedron")

    first = _sphere_inputs(res.plans[0])
    top, bot = {first["edge_a"], first["edge_b"]}, set("EFGH")
    # A space diagonal (top vertex to the opposite bottom vertex), whose midpoint is itself the centre.
    assert len(top & bot) == 1 and not any(v.rstrip("'") == next(iter(top & bot)) for v in top - bot)
    assert first["center"] == first["midpoint"]
    # The lateral-edge bisector-plane method stays available as another plan.
    assert any(_sphere_inputs(p)["center"] != _sphere_inputs(p)["midpoint"] for p in res.plans[1:])


def test_regular_pyramid_circumsphere_never_bisects_the_segment_along_the_axis() -> None:
    # S over the base centre O: SO lies on the axis, so its midpoint is trivially "on the axis" yet O is no vertex.
    br = _parse_and_bridge(
        "Cho hình chóp đều S.ABC có cạnh đáy bằng 6a và cạnh bên bằng 5a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC.",
        "regular_pyramid_axis_segment",
    )
    res = DynamicConstructionPlanner(mode="v2").plan(
        frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=3, **OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res.status == "GOAL_VERIFIED" and len(res.plans) == 3, (res.status, res.failure_detail, len(res.plans))
    for p in res.plans:
        inp = next(n.geometry_context["inputs"] for n in p.proof_graph.nodes if n.producing_operation_id == "op.circumscribed_sphere_polyhedron")
        assert {inp["edge_a"], inp["edge_b"]} <= {"S", "A", "B", "C"}


# ---------------------------------------------------------------------------
# P2: True S4-06 (OABC, 9πa²) vs oblique S.ABC 60deg (8πa²)
# ---------------------------------------------------------------------------
def test_p2_reconciled_s406_oabc_and_oblique_sabc_spheres() -> None:
    br_s406 = _parse_and_bridge(
        "Cho tứ diện vuông OABC có OA = a, OB = 2a, OC = 2a. Tính diện tích mặt cầu ngoại tiếp tứ diện vuông OABC.",
        "p2_s406_oabc",
    )
    res_s406 = DynamicConstructionPlanner(mode="v2").plan(
        frame=br_s406.frame,
        goal_specs=br_s406.goal_specs,
        budget=SearchBudget(max_plans=2, **OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res_s406.status == "GOAL_VERIFIED" and res_s406.plans
    assert res_s406.plans[0].answer == "9πa²"
    sph_s406 = next(
        o.exact_value for o in res_s406.plans[0].proof_graph.objects.values() if o.object_kind == "sphere3"
    )
    assert sph_s406.radius_sq == Fraction(9, 4)
    with M.using(br_s406.frame.chart_metric):
        for pt in br_s406.frame.points.values():
            assert M.norm_sq(pt - sph_s406.center) == sph_s406.radius_sq

    br_obl = _parse_and_bridge(
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B, AB = a, cạnh bên SA vuông góc với đáy và góc giữa SC và mặt đáy bằng 60 độ. Tính diện tích mặt cầu ngoại tiếp hình chóp S.ABC.",
        "p2_oblique_sabc_60deg",
    )
    res_obl = DynamicConstructionPlanner(mode="v2").plan(
        frame=br_obl.frame,
        goal_specs=br_obl.goal_specs,
        budget=SearchBudget(max_plans=2, **OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res_obl.status == "GOAL_VERIFIED" and res_obl.plans
    assert res_obl.plans[0].answer == "8πa²"
    sph_obl = next(
        o.exact_value for o in res_obl.plans[0].proof_graph.objects.values() if o.object_kind == "sphere3"
    )
    assert sph_obl.radius_sq == Fraction(2, 1)


# ---------------------------------------------------------------------------
# P3: Authoritative operator inventory (single source of truth)
# ---------------------------------------------------------------------------
def test_p3_authoritative_operator_inventory_exact_counts() -> None:
    from app.simulation.construction.policy import V1_GOAL_COUNT, V1_OPERATOR_COUNT, V1_OPERATOR_IDS

    comp = verify_operator_contract_compliance()
    inv_list = export_operator_inventory()
    assert V1_OPERATOR_COUNT == 29
    assert V1_GOAL_COUNT == 20
    assert len(inv_list) == comp["operator_count"] >= 29
    assert len(OP_CATEGORIES) == 7
    assert len(SUPPORTED_GOAL_KINDS) >= 20
    assert len(SUPPORTED_GOAL_KINDS - {"unsupported_goal"}) >= 19
    assert len(WITNESS_RELATIONS) == 14
    assert FEATURE_DIM == 86
    assert comp["compliant"] is True
    assert comp["registry_33_count"] == 65
    assert "op.triangle_incenter" not in OPERATOR_SPECS

    defer_ids = set(
        oid for oid, spec in OPERATOR_SPECS.items()
        if oid in V1_OPERATOR_IDS and spec.unification_decision == "DEFER_PROPOSE_REGISTRY_ADDITION"
    )
    assert defer_ids == {
        "op.circumscribed_sphere_polyhedron",
        "op.common_perpendicular_skew_lines",
        "op.line_parallel_through_point",
        "op.line_perp_plane_through_point",
        "op.plane_through_line_parallel_line",
        "op.plane_through_point_parallel_plane",
        "op.plane_through_point_parallel_two_lines",
        "op.plane_through_point_perp_line",
        "op.project_line_to_plane",
    }
    for direct_oid in (
        "op.construct_dihedral_linear_angle",
        "op.midpoint_segment",
        "op.triangle_centroid",
    ):
        assert OPERATOR_SPECS[direct_oid].unification_decision == "MAPPED_DIRECT"


# ---------------------------------------------------------------------------
# P5: Model 2 artifact v3_s1 honest schema incompatibility with 86-dim features
# ---------------------------------------------------------------------------
def test_p5_v3_s1_artifact_incompatible_with_86_dim_contract() -> None:
    assert _V3_S1_PATH.is_file()
    raw = json.loads(_V3_S1_PATH.read_text(encoding="utf-8"))
    assert len(raw["feature_names"]) == 69
    assert len(raw["weights"]["w"]) == 69
    assert raw["parameter_count"] == 70
    assert raw["operator_contract"] == "dd2bb4efebf760a4"
    assert raw["operator_contract"] != operator_contract_hash()
    assert "feature_dim" not in raw

    with pytest.raises(PolicyLoadError) as exc_info:
        load_policy_artifact(_V3_S1_PATH)
    assert exc_info.value.code == "INCOMPATIBLE_FEATURE_SCHEMA"
