# -*- coding: utf-8 -*-
"""Integrated Phase D soundness, parity, and Section XV generalization tests (ALLOW_LIVE_AI=0)."""
from __future__ import annotations

import copy
import os

import pytest

os.environ["ALLOW_LIVE_AI"] = "0"

from app.ai.adapter4_route import run_typed_fact_next_v2_route  # noqa: E402
from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402


def _solve_local(text: str):
    parsed = parse_geometry_problem_locally(text)
    assert parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None, (
        parsed.status,
        parsed.reason_code,
        text,
    )
    return parsed, run_typed_fact_next_v2_route(parsed.payload)


# ---------------------------------------------------------------------------
# 1. Nine dynamic-only circumsphere cases + uf_18 now SERVED with Hybrid/DC parity
# ---------------------------------------------------------------------------
CLOSED_CIRCUMSPHERE_CASES = [
    (
        "S4-06",
        "Cho tứ diện vuông OABC có OA = a, OB = 2a, OC = 2a. Tính diện tích mặt cầu ngoại tiếp tứ diện vuông OABC.",
        "9πa²",
    ),
    (
        "S4-07",
        "Cho tứ diện vuông OABC có OA = a, OB = 2a, OC = 2a. Tính thể tích khối cầu ngoại tiếp tứ diện vuông OABC.",
        "9πa³/2",
    ),
    (
        "DEV-23",
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = a√2, SA vuông góc với đáy và SA = 2a√2. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC.",
        "a√11/2",
    ),
    (
        "EV-31",
        "Cho tứ diện vuông OABC có OA = 2a, OB = 2a, OC = a. Tính diện tích mặt cầu ngoại tiếp tứ diện vuông OABC.",
        "9πa²",
    ),
    (
        "EV-32",
        "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác đều cạnh 2a, AA' = 2a. Tính bán kính mặt cầu ngoại tiếp hình lăng trụ ABC.A'B'C'.",
        "a√21/3",
    ),
    (
        "AUD-C02",
        "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = 2a, AD = 2a√3, SA vuông góc với đáy và SA = 2a√3. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.",
        "a√7",
    ),
    (
        "AUD-C03",
        "Cho tứ diện vuông OABC có OA = 2a, OB = 2a, OC = 4a. Tính bán kính mặt cầu ngoại tiếp tứ diện vuông OABC.",
        "a√6",
    ),
    (
        "AUD-C04",
        "Cho tứ diện đều ABCD cạnh 2a. Tính diện tích mặt cầu ngoại tiếp tứ diện đều ABCD.",
        "6πa²",
    ),
    (
        "AUD-C06",
        "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác đều cạnh 2a, AA' = 2a√3. Tính diện tích mặt cầu ngoại tiếp hình lăng trụ đứng ABC.A'B'C'.",
        "52πa²/3",
    ),
    (
        "uf_18_equiv",
        "Cho hình chóp tứ giác đều P.UVWX có cạnh đáy bằng 4a√2, chiều cao bằng 3a. Tính bán kính mặt cầu ngoại tiếp hình chóp P.UVWX.",
        "25a/6",
    ),
]


@pytest.mark.parametrize(("cid", "text", "expected"), CLOSED_CIRCUMSPHERE_CASES, ids=[c[0] for c in CLOSED_CIRCUMSPHERE_CASES])
def test_closed_circumsphere_cases_served_with_dc_parity(cid: str, text: str, expected: str) -> None:
    _, res = _solve_local(text)
    assert res.status == "SERVED" and res.kernel_check is True, (cid, res.code, res.reason)
    assert res.answers.get("q1") == expected, (cid, res.answers, expected)
    dc_wrap = (res.details or {}).get("dynamic_construction") or {}
    assert dc_wrap.get("status") == "ATTACHED", (cid, dc_wrap)
    dc_meta = dc_wrap.get("dynamic_construction") or {}
    assert dc_meta.get("answer_agreement") == "EQUIVALENT", (cid, dc_meta)
    assert len(dc_wrap.get("alternative_plans") or []) >= 1, cid
    assert res.scene3d is not None and len(res.scene3d.get("objects") or []) > 0, cid


# ---------------------------------------------------------------------------
# 2. Precondition, intersecting zero-distance, boundary-face, and negative closures
# ---------------------------------------------------------------------------
def test_ask_distance_planes_coincident_refuses_and_intersecting_returns_zero() -> None:
    # DEV-26: coincident planes (ABC) and (BCD) fail closed.
    _, res_coinc = _solve_local(
        "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai mặt phẳng (ABC) và (BCD)."
    )
    assert res_coinc.status == "REFUSED" and res_coinc.code == "CONTAINED_INFINITE_INTERSECTION", (
        res_coinc.status,
        res_coinc.code,
        res_coinc.reason,
    )

    # Intersecting planes have Euclidean infimum 0a in Hybrid, while DC skips parallel-plane transfer construction.
    intersecting_cases = [
        ("S3-06", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy và SA = a. Tính khoảng cách giữa hai mặt phẳng (SAB) và (ABC)."),
        ("DEV-25", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy và SA = a. Tính khoảng cách giữa hai mặt phẳng (SAB) và (SCD)."),
        ("EV-33", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính khoảng cách giữa hai mặt phẳng (SAD) và (ABCD)."),
        ("AUD-D08", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính khoảng cách giữa hai mặt phẳng (SBC) và (SCD)."),
    ]
    for cid, txt in intersecting_cases:
        _, res = _solve_local(txt)
        assert res.status == "SERVED" and res.answers.get("q1") == "0a", (cid, res.status, res.answers)
        assert "dynamic_construction" not in (res.details or {}), cid
        assert any(s.get("rule") == "intersecting_planes_zero_distance" for s in (res.trace or [])), cid


def test_legitimate_point_in_plane_zero_distance_is_served_with_dc() -> None:
    _, res = _solve_local(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính khoảng cách từ điểm B đến mặt phẳng (ABCD)."
    )
    assert res.status == "SERVED" and res.answers.get("q1") == "0a", (res.status, res.code, res.answers)
    dc_wrap = (res.details or {}).get("dynamic_construction") or {}
    assert dc_wrap.get("status") == "ATTACHED"
    assert (dc_wrap.get("dynamic_construction") or {}).get("answer_agreement") == "EQUIVALENT"


def test_aud_s01_boundary_face_plane_refused_fail_closed() -> None:
    # M = mid(SA), plane (P) through M parallel to BC and SD coincides with boundary face (SAD).
    _, res = _solve_local(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. "
        "Gọi M là trung điểm của SA. Mặt phẳng (P) qua M và song song với hai đường thẳng BC, SD. "
        "Dựng thiết diện của hình chóp S.ABCD cắt bởi (P)."
    )
    assert res.status == "REFUSED" and res.code == "LINE_CONTAINED_IN_PLANE", (res.status, res.code, res.reason)


def test_missing_and_contradictory_inputs_fail_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.ai.adaptive_input_router import route_text_input
    from app.ai.local_geometry_parser import clear_local_geometry_parser_cache

    miss_text = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông, SA vuông góc với đáy. Tính thể tích khối chóp S.ABCD."
    # Under default Simulation-First ("on"), serves illustrative 3D construction with zero fabricated answers
    out_on = route_text_input(miss_text, allow_live_ai=False)
    if out_on.status == "SERVED":
        assert (out_on.response["route_d"].get("answers") or {}) == {}

    # Missing dimension at parser / route boundary fails closed when Simulation-First is off
    monkeypatch.setenv("AXO_SIMULATION_FIRST_MODE", "off")
    clear_local_geometry_parser_cache()
    p_miss = parse_geometry_problem_locally(miss_text)
    assert p_miss.status != LOCAL_PARSE_COMPLETE
    assert p_miss.reason_code in {"AMBIGUOUS_FACT", "MISSING_DIMENSION"}
    monkeypatch.setenv("AXO_SIMULATION_FIRST_MODE", "on")
    clear_local_geometry_parser_cache()

    # Dropped source premise in typed-fact-next/2 payload still fails closed at Source Gate / Engine
    p_valid, _ = _solve_local(
        "Cho tứ diện vuông OABC có OA = a, OB = 2a, OC = 2a. Tính diện tích mặt cầu ngoại tiếp tứ diện vuông OABC."
    )
    dropped = copy.deepcopy(p_valid.payload)
    dropped["premises"] = [x for x in dropped["premises"] if "OC" not in x.get("quote", "")]
    r_drop = run_typed_fact_next_v2_route(dropped)
    assert r_drop.status == "REFUSED" and r_drop.code in {"SOURCE_PREMISE_UNREAD", "MISSING_DIMENSION"}

    # Contradictory right triangle lengths: AB=3a, BC=4a, AC=2a (!= 5a)
    _, r_contra = _solve_local(
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 3a, BC = 4a, AC = 2a, "
        "SA vuông góc với đáy và SA = a. Tính thể tích khối chóp S.ABC."
    )
    assert r_contra.status == "REFUSED" and r_contra.code == "INCONSISTENT_FACTS", (
        r_contra.status,
        r_contra.code,
        r_contra.reason,
    )


# ---------------------------------------------------------------------------
# 3. Section XV Generalization Invariance Checks
# ---------------------------------------------------------------------------
def test_section_xv_renaming_scaling_reordering_paraphrase_and_cross_goal() -> None:
    # Renaming OABC -> KXYZ
    _, r_rename = _solve_local(
        "Cho tứ diện vuông KXYZ có KX = a, KY = 2a, KZ = 2a. Tính diện tích mặt cầu ngoại tiếp tứ diện vuông KXYZ."
    )
    assert r_rename.status == "SERVED" and r_rename.answers.get("q1") == "9πa²"

    # Scaling a -> 3a (9 * 9πa² = 81πa²)
    _, r_scale = _solve_local(
        "Cho tứ diện vuông OABC có OA = 3a, OB = 6a, OC = 6a. Tính diện tích mặt cầu ngoại tiếp tứ diện vuông OABC."
    )
    assert r_scale.status == "SERVED" and r_scale.answers.get("q1") == "81πa²"

    # Premise reordering + paraphrase ("Hãy tìm ...")
    _, r_reorder = _solve_local(
        "Cho tứ diện vuông OABC có OC = 2a, OA = a, OB = 2a. Hãy tìm diện tích mặt cầu ngoại tiếp tứ diện vuông OABC."
    )
    assert r_reorder.status == "SERVED" and r_reorder.answers.get("q1") == "9πa²"

    # Vietnamese paraphrase on DEV-23
    _, r_para = _solve_local(
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, cạnh AB = a, cạnh BC = a√2, "
        "SA vuông góc với mặt phẳng (ABC) và SA = 2a√2. Hãy tìm bán kính mặt cầu ngoại tiếp hình chóp S.ABC."
    )
    assert r_para.status == "SERVED" and r_para.answers.get("q1") == "a√11/2"

    # Same solid (S.ABCD square side 2a, SA=2a), different goals: volume vs circumsphere radius
    _, r_g1 = _solve_local(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính thể tích khối chóp S.ABCD."
    )
    _, r_g2 = _solve_local(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
    )
    assert r_g1.status == "SERVED" and r_g1.answers.get("q1") == "8a³/3"
    assert r_g2.status == "SERVED" and r_g2.answers.get("q1") == "a√3"

    # Same goal (circumsphere surface area) across different solids: cube vs regular tetrahedron vs ortho tetra
    _, r_cube = _solve_local(
        "Cho hình lập phương ABCD.A'B'C'D' cạnh 2a. Tính diện tích mặt cầu ngoại tiếp hình lập phương ABCD.A'B'C'D'."
    )
    assert r_cube.status == "SERVED" and r_cube.answers.get("q1") == "12πa²"

    # Multi-goal query: volume + point-to-plane distance simultaneously
    _, r_multi = _solve_local(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD), SA = 2a. "
        "Tính thể tích khối chóp S.ABCD và khoảng cách từ A đến (SBC)."
    )
    assert r_multi.status == "SERVED"
    assert r_multi.answers.get("q1") == "8a³/3"
    assert r_multi.answers.get("q2") == "a√2"
    dc_wrap = (r_multi.details or {}).get("dynamic_construction") or {}
    assert dc_wrap.get("status") == "ATTACHED"
    assert (dc_wrap.get("dynamic_construction") or {}).get("answer_agreement") == "EQUIVALENT"

    # Confirm non-Euclidean metric constant remains canonical error code
    assert M.ERR_CAN_EUCLID == "METRIC_REQUIRES_EUCLIDEAN_CHART"
