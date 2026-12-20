# -*- coding: utf-8 -*-
"""Curved SECTIONS and the cone volume ratio on Route D /4 (run `hybrid-master-backend-replacement`, sixth continuation;
registry /24, planner /20, engine /16). 0 provider calls.

Hand oracles: `tools/curved_section_probe.py`, written before the implementation (RED: all refused at `9f4f61d2`). One
route: the section is the kernel's `intersect_plane_curved` of the plane z = d (or the polygon through the axis); the
small cone is built by the kernel from the apex and the radius it MEASURES on the section; a ratio is certified by
cross-multiplication, a remaining volume by subtraction; every answer equals an independent similarity certificate.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from app.ai.adapter4_route import run_typed_fact_next_v2_route
from app.simulation.geometry.radical import from_json, parse_exact

_P = (Path(__file__).resolve().parents[3]
      / "backend/scripts/eval_tools/runs/hybrid-master-backend-replacement/tools/curved_section_probe.py")
_spec = importlib.util.spec_from_file_location("curved_section_probe", _P)
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)

NEGATIVE_CODES = {
    "n.cyl.d_above": "CURVED_PLANE_DOES_NOT_CUT", "n.cone.at_apex": "CURVED_PLANE_TANGENT",
    "n.wrong_distance": "UNGROUNDED_VALUE", "n.from_apex": "CURVED_WORDING_UNSUPPORTED",
    "n.unread_tail": "CURVED_WORDING_UNSUPPORTED", "n.not_parallel": "CURVED_WORDING_UNSUPPORTED",
    "n.ratio_inverted": "SOURCE_OBJECT_MISMATCH", "n.volume_of_section": "INVALID_MATH_GOAL",
    "n.sphere_axial": "BRIDGE_UNSUPPORTED_CURVED", "n.section_kind_mismatch": "SOURCE_OBJECT_MISMATCH",
    # independent review round 1: wrong-section binding (B1), shape contradictions (M2), foreign notation (m1)
    **{cid: "SOURCE_OBJECT_MISMATCH" for cid, *_ in S.NEGATIVES if cid.startswith("rv.")},
    "rv2.two_sections_same_name": "AMBIGUOUS_REFERENCE",           # review round 2, B2
}


@pytest.mark.parametrize("cid,payload,oracle", S.CASES, ids=[c[0] for c in S.CASES])
def test_sections_and_cone_ratios_are_served_exactly(cid, payload, oracle):
    r = run_typed_fact_next_v2_route(payload)
    assert r.status == "SERVED" and r.kernel_check is True, (r.code, r.reason)
    assert parse_exact(r.answer_exact["mg1"]["coef"]) == parse_exact(oracle)


@pytest.mark.parametrize("cid,payload,oracle", S.NEGATIVES, ids=[c[0] for c in S.NEGATIVES])
def test_section_negatives_are_refused_for_the_right_reason(cid, payload, oracle):
    r = run_typed_fact_next_v2_route(payload)
    assert r.status == "REFUSED" and not r.answer_exact and r.scene3d is None
    assert r.code == NEGATIVE_CODES[cid], (r.code, r.reason)


def test_a_ratio_with_a_symbolic_unit_is_dimensionless_for_the_learner():
    (cid, p, _o) = next(c for c in S.CASES if c[0] == "rv.unit_a_ratio")     # review M1: crashed with KeyError before
    r = run_typed_fact_next_v2_route(p)
    assert r.status == "SERVED" and r.answers["mg1"] == "1/8" and r.answer_exact["mg1"] == {"coef": "1/8", "dim": 0, "unit": None}


def test_the_full_hybrid_path_shows_one_target_with_the_scorer_kind():
    from app.ai.hybrid_offline import hybrid_offline_policy, run_hybrid_offline
    from app.ai.typed_fact_next_extraction import ReplayExtractor

    kinds = {"cyl.par.S": "measure.area", "cone.par.r": "measure.radius", "cone.ratio": "assign.volume_ratio",
             "cone.residual": "assign.residual_volume", "cone.ax.S": "measure.area"}
    for cid, p, oracle in (c for c in S.CASES if c[0] in kinds):
        out = run_hybrid_offline(p["problem_text"], ReplayExtractor({p["problem_text"]: p}),
                                 policy=hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"}))
        assert out.response["route_d"]["status"] == "SERVED", (cid, out.response["envelope"].get("reason_code"))
        targets = [(o["producer"], from_json(o["exact"])) for o in out.response["envelope"]["scene3d"]["objects"]
                   if o.get("type") == "quantity" and "target" in (o.get("display_group") or [])]
        assert targets == [(kinds[cid], parse_exact(oracle))], cid


def test_the_construction_trace_records_the_dependency_chain():
    (cid, p, _o) = next(c for c in S.CASES if c[0] == "cone.residual")
    r = run_typed_fact_next_v2_route(p)
    steps = [s["step"] for s in r.trace]
    order = ["construct_solid", "construct_section", "derive_dimension", "construct_subsolid", "compose_quantity",
             "certify_answer"]
    assert [x for x in steps if x in order] == order                 # solid → section → k → small cone → V − V' → ✓
    (sub,) = [s for s in r.trace if s["step"] == "construct_subsolid"]
    assert sub["parts"][0].startswith("td_")                          # the small cone REUSES the section circle


def test_a_tampered_section_certificate_is_never_served(monkeypatch):
    from app.simulation.geometry.radical import radical
    from app.simulation.geometry_functions import engine as E

    real = E._dung_phan_cong

    def wrong(*a, **k):
        hoi, cert, muc, kiem = real(*a, **k)
        return hoi, {c: radical(7, 1, 1) for c in cert}, muc, kiem
    monkeypatch.setattr(E, "_dung_phan_cong", wrong)
    (cid, p, _o) = S.CASES[0]
    r = run_typed_fact_next_v2_route(p)
    assert r.status == "REFUSED" and r.code == "ENGINE_SELF_CHECK_FAILED"


def test_parallel_to_base_at_apex_distance_serves_and_preserves_from_apex_refusal():
    from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally
    from app.simulation.geometry_functions import registry as FR

    text = (
        "Cho hình nón đỉnh S, tâm đáy O, bán kính đáy R = 6, chiều cao SO = 8. "
        "Mặt phẳng (P) song song với mặt phẳng đáy và cách đỉnh S một khoảng bằng 4 "
        "cắt hình nón theo đường tròn thiết diện. Tính bán kính đường tròn thiết diện."
    )
    parsed = parse_geometry_problem_locally(text, use_cache=False)
    assert parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None, (parsed.status, parsed.reason_code)
    r = run_typed_fact_next_v2_route(parsed.payload)
    assert r.status == "SERVED" and r.answers.get("q1") == "3", (r.status, r.answers)

    # Preserve fail-closed Source Gate refusal when parallel_to_base_at_distance tries to use `cách đỉnh` wording
    with pytest.raises(FR.TuChoi) as exc:
        calls = FR.doc_ke_hoach(
            {
                "calls": [
                    {"id": "k", "fn": "curved_solid", "args": {"kind": "cone", "solid": "S.O", "apex": "S", "center": "O", "radius": "6", "height": "8"}, "source": {"quotes": ["Cho hình nón đỉnh S, tâm đáy O, bán kính đáy R = 6, chiều cao SO = 8."]}},
                    {"id": "td", "fn": "curved_section", "args": {"kind": "parallel_to_base_at_distance", "solid": "S.O", "plane": "(P)", "distance": "4"}, "source": {"quotes": ["Mặt phẳng (P) song song với mặt phẳng đáy và cách đỉnh S một khoảng bằng 4 cắt hình nón theo đường tròn thiết diện."]}},
                    {"id": "q1", "fn": "ask_curved_section_radius", "args": {"section": "(P)"}, "source": {"quotes": ["Tính bán kính đường tròn thiết diện."]}},
                ]
            }
        )
        FR.kiem_nguon(calls, text)
    assert exc.value.code in ("CURVED_WORDING_UNSUPPORTED", "SOURCE_OBJECT_MISMATCH", "SCHEMA_INVALID", "INVALID_ARGUMENTS"), exc.value.code


@pytest.mark.parametrize(
    "problem_text, expected_answer",
    [
        # E1 + E2: cone parallel-base at apex distance & thiet dien hinh tron
        (
            "Cho hình nón có bán kính đáy R = 6a, chiều cao h = 9a. "
            "Mặt phẳng (P) song song với mặt đáy và cách đỉnh 3a cắt hình nón theo thiết diện hình tròn. "
            "Tính diện tích thiết diện.",
            "4πa²",
        ),
        (
            "Cho hình nón có bán kính đáy R = 8a, chiều cao h = 12a. "
            "Mặt phẳng (P) song song với mặt đáy và cách đỉnh 6a cắt hình nón theo thiết diện hình tròn. "
            "Tính diện tích thiết diện.",
            "16πa²",
        ),
        # Unseen cone paraphrase without '='
        (
            "Xét hình nón có bán kính đáy 10a, chiều cao 15a. "
            "Mặt phẳng (Q) song song với mặt đáy và cách đỉnh 9a cắt hình nón theo thiết diện hình tròn. "
            "Tính diện tích thiết diện.",
            "36πa²",
        ),
        # E1 + E3: inline sphere+plane & cach <center> without 'tam'
        (
            "Cho mặt cầu tâm I bán kính R = 5a bị cắt bởi mặt phẳng (Q) cách tâm I một khoảng bằng 3a theo giao tuyến đường tròn. "
            "Tính bán kính đường tròn giao tuyến.",
            "4a",
        ),
        (
            "Cho mặt cầu tâm K bán kính 10a và mặt phẳng (Q) cách K một khoảng 6a. "
            "Tính bán kính của đường tròn giao tuyến.",
            "8a",
        ),
        # Unseen sphere secant paraphrase
        (
            "Cho mặt cầu tâm M bán kính 13a bị cắt bởi mặt phẳng (R) cách M một khoảng 5a theo giao tuyến đường tròn. "
            "Tính bán kính của đường tròn giao tuyến.",
            "12a",
        ),
        # the two cut objects named after "giao tuyến" (either order), plane in its own sentence by the centre's name
        (
            "Cho mặt cầu tâm O bán kính bằng 5 và mặt phẳng (P) cách O một khoảng bằng 3. "
            "Tính bán kính của đường tròn giao tuyến giữa mặt cầu và mặt phẳng (P).",
            "4",
        ),
        (
            "Cho mặt cầu (S) tâm I bán kính R = 5. Mặt phẳng (P) cách tâm I một khoảng bằng 3. "
            "Tính bán kính đường tròn giao tuyến của (P) và (S).",
            "4",
        ),
        (
            "Cho mặt cầu (S) tâm I bán kính R = 5. Mặt phẳng (P) cách tâm I một khoảng bằng 3. "
            "Tính diện tích hình tròn giao tuyến của mặt cầu (S) và mặt phẳng (P).",
            "16π",
        ),
    ],
)
def test_c175_phase_e_curved_and_sphere_sections_lower_and_serve(problem_text: str, expected_answer: str):
    from app.ai.adapter4_route import run_typed_fact_next_v2_route
    from app.ai.local_curved_sphere_lowering import try_lower_curved_or_hosted_sphere_locally
    from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally

    local_res = parse_geometry_problem_locally(problem_text, use_cache=False)
    if local_res.status != LOCAL_PARSE_COMPLETE:
        lowered = try_lower_curved_or_hosted_sphere_locally(problem_text, local_res)
        if lowered is not None:
            local_res = lowered
    assert local_res.status == LOCAL_PARSE_COMPLETE, (local_res.status, local_res.reason_code, local_res.source_coverage)
    assert local_res.payload is not None
    route_res = run_typed_fact_next_v2_route(local_res.payload)
    assert route_res.status == "SERVED", (route_res.code, getattr(route_res, "message", ""))
    assert expected_answer in route_res.answers.values(), route_res.answers


@pytest.mark.parametrize(
    "problem_text",
    [
        # the named plane is not the section's plane
        "Cho mặt cầu (S) tâm I bán kính R = 5. Mặt phẳng (P) cách tâm I một khoảng bằng 3. "
        "Tính bán kính đường tròn giao tuyến của (Q) và (S).",
        # the named sphere is not the solid
        "Cho mặt cầu (S) tâm I bán kính R = 5. Mặt phẳng (P) cách tâm I một khoảng bằng 3. "
        "Tính bán kính đường tròn giao tuyến của (P) và (T).",
    ],
)
def test_section_named_by_other_objects_is_not_served(problem_text: str):
    from app.ai.adaptive_input_router import route_text_input

    assert route_text_input(problem_text).status != "SERVED"


def test_c175_phase_e_curved_lowering_preserves_anaphora_and_strict_source_guards():
    from app.ai.adapter4_route import run_typed_fact_next_v2_route
    from app.ai.local_curved_sphere_lowering import (
        analyze_unnamed_curved_solid_request,
        try_lower_curved_or_hosted_sphere_locally,
    )
    from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally

    # E5: 'cat hinh tru' in sentence 2 is anaphora on the single cylinder, NOT two solids
    cyl_axis = (
        "Cho hình trụ có bán kính đáy R = 5a, chiều cao h = 8a. "
        "Một mặt phẳng song song với trục hình trụ và cách trục một khoảng bằng 3a cắt hình trụ theo thiết diện. "
        "Tính diện tích thiết diện."
    )
    info = analyze_unnamed_curved_solid_request(cyl_axis)
    assert info.get("solid_count") == 1, info
    assert info.get("reason_code") != "AMBIGUOUS_REFERENCE", info

    # Real two-solid request remains AMBIGUOUS_REFERENCE (solid_count == 2)
    two_solids = "Cho một hình trụ và một hình nón có cùng bán kính đáy bằng 3a. Tính tổng thể tích."
    info2 = analyze_unnamed_curved_solid_request(two_solids)
    assert info2.get("solid_count") == 2 and info2.get("reason_code") == "AMBIGUOUS_REFERENCE", info2

    # Bare number without role noun/=' must not serve, and unread prefix junk before inline sphere section must refuse
    for bad in (
        "Cho mặt cầu tâm K 10a và mặt phẳng (Q) cách K một khoảng 6a. Tính bán kính của đường tròn giao tuyến.",
        "Cho mặt cầu tâm I bán kính 5a xoay tròn vô định và mặt phẳng (Q) cách tâm I một khoảng 3a. Tính bán kính đường tròn giao tuyến.",
    ):
        res = parse_geometry_problem_locally(bad, use_cache=False)
        if res.status != LOCAL_PARSE_COMPLETE:
            lowered = try_lower_curved_or_hosted_sphere_locally(bad, res)
            if lowered is not None:
                res = lowered
        if res.status == LOCAL_PARSE_COMPLETE and res.payload is not None:
            rr = run_typed_fact_next_v2_route(res.payload)
            assert rr.status != "SERVED", (bad, rr.answers)

