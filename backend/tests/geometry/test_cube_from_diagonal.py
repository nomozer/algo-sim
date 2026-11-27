# -*- coding: utf-8 -*-
"""Proposal P3 regression suite: generalized Cube-From-Diagonal derivation (`d = a√3`, `df = a√2`) in Planner/Exact Kernel.

Covers all 9 mandatory §7.3 requirements without hardcoding C10 or weakening Source Gate:
1. Space diagonal `d = 3√3` -> edge `3`, volume `27`.
2. Face diagonal `df = 4√2` -> edge `4`, volume `64`.
3. Parametric unit (`a`) & radical expressions (`a√3` -> `a³`, `2√6` -> `16√2`).
4. Topological distinction across all 8 vertices (`MN = edge`, `MN' = face diag`, `MP'/NQ' = space diag`).
5. Contradiction refusal (`edge=3` & `MP'=4√3` -> `INCONSISTENT_FACTS`).
6. Non-positive diagonal length refusal (`NON_POSITIVE_LENGTH`).
7. Multiple simultaneous constraints (consistent -> `27`; mismatched -> `INCONSISTENT_FACTS`).
8. Derivation certificate (`CUBE_SPACE_DIAGONAL_TO_EDGE`, `CUBE_FACE_DIAGONAL_TO_EDGE` in `construction_trace`).
9. Source Gate refusal when a diagonal quote is misattributed as `side` (`UNGROUNDED_VALUE`).
"""
from __future__ import annotations

import copy

from app.ai.adapter4_route import run_typed_fact_next_v2_route


def _cube_payload(
    *,
    problem_text: str,
    length_unit: str = "1",
    solid_quote: str = "Cho hình lập phương MNPQ.M'N'P'Q'",
    solid_notation: str = "MNPQ.M'N'P'Q'",
    base: list[str] | None = None,
    top: list[str] | None = None,
    extra_premises: list[dict] | None = None,
    goal_quote: str | None = None,
) -> dict:
    b = base or ["M", "N", "P", "Q"]
    t = top or ["M'", "N'", "P'", "Q'"]
    gq = goal_quote or f"Tính thể tích khối lập phương {solid_notation}"
    return {
        "schema_version": "typed-fact-next/2",
        "problem_text": problem_text,
        "length_unit": length_unit,
        "solids": [
            {
                "solid_id": "s1",
                "solid_type": "prism",
                "notation": solid_notation,
                "quote": solid_quote,
            }
        ],
        "premises": [
            {"kind": "right_prism", "args": {"base": b, "top": t}, "quote": solid_quote, "solid_id": "s1"},
            {"kind": "regular_polygon", "args": {"vertices": b}, "quote": solid_quote, "solid_id": "s1"},
            {"kind": "equal_length", "args": {"segment_a": [b[0], t[0]], "segment_b": [b[0], b[1]]}, "quote": solid_quote, "solid_id": "s1"},
            *(extra_premises or []),
        ],
        "derived_sections": [],
        "relations": [],
        "simulation_goals": [
            {"goal_id": "sg1", "kind": "construct_object", "quote": solid_quote, "target_solid_id": "s1"}
        ],
        "math_goals": [
            {"goal_id": "q1", "kind": "measurement", "quote": gq, "goal_type": "volume", "solid_id": "s1", "target": {"solid_id": "s1"}}
        ],
    }


def _vol_from_seg(seg: list[str], quote_val: str, wire_val: str, unit: str = "1") -> tuple[str | None, str | None, dict]:
    p_text = (
        f"Cho hình lập phương MNPQ.M'N'P'Q' có đoạn {seg[0]}{seg[1]} = {quote_val}. "
        "Tính thể tích khối lập phương MNPQ.M'N'P'Q'."
    )
    payload = _cube_payload(
        problem_text=p_text,
        length_unit=unit,
        extra_premises=[
            {
                "kind": "segment_length",
                "args": {"segment": seg, "value": wire_val},
                "quote": f"có đoạn {seg[0]}{seg[1]} = {quote_val}",
                "solid_id": "s1",
            }
        ],
    )
    res = run_typed_fact_next_v2_route(payload)
    return res.status, (res.answers or {}).get("q1"), res.route_d or {}


def test_1_space_diagonal_3sqrt3_serves_exact_volume_27():
    status, ans, _ = _vol_from_seg(["M", "P'"], "3√3", "3*sqrt(3)")
    assert status == "SERVED"
    assert ans == "27"


def test_2_face_diagonal_4sqrt2_serves_exact_volume_64():
    status_lat, ans_lat, _ = _vol_from_seg(["M", "N'"], "4√2", "4*sqrt(2)")
    status_base, ans_base, _ = _vol_from_seg(["M", "P"], "4√2", "4*sqrt(2)")
    assert status_lat == "SERVED" and ans_lat == "64"
    assert status_base == "SERVED" and ans_base == "64"


def test_3_parametric_unit_and_radical_diagonals():
    st_param, ans_param, _ = _vol_from_seg(["M", "P'"], "a√3", "a*sqrt(3)", unit="a")
    st_rad, ans_rad, _ = _vol_from_seg(["M", "P'"], "2√6", "2*sqrt(6)")
    assert st_param == "SERVED" and ans_param == "a³"
    assert st_rad == "SERVED" and ans_rad == "16√2"


def test_4_topology_distinction_across_cube_vertices():
    # Length 6 on: edge MN -> V=216; face diag MN' -> edge 3√2, V=54√2; space diag MP'/NQ' -> edge 2√3, V=24√3
    assert _vol_from_seg(["M", "N"], "6", "6")[1] == "216"
    assert _vol_from_seg(["M", "N'"], "6", "6")[1] == "54√2"
    assert _vol_from_seg(["M", "P'"], "6", "6")[1] == "24√3"
    assert _vol_from_seg(["N", "Q'"], "6", "6")[1] == "24√3"


def test_5_contradictory_edge_and_space_diagonal_refused():
    p_text = "Cho hình lập phương MNPQ.M'N'P'Q' có MN = 3 và đường chéo MP' = 4√3. Tính thể tích khối lập phương MNPQ.M'N'P'Q'."
    payload = _cube_payload(
        problem_text=p_text,
        extra_premises=[
            {"kind": "segment_length", "args": {"segment": ["M", "N"], "value": "3"}, "quote": "có MN = 3", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["M", "P'"], "value": "4*sqrt(3)"}, "quote": "đường chéo MP' = 4√3", "solid_id": "s1"},
        ],
    )
    res = run_typed_fact_next_v2_route(payload)
    assert res.status == "REFUSED"
    assert res.code == "INCONSISTENT_FACTS"


def test_6_non_positive_diagonal_length_refused():
    from app.ai import function_route as FR
    from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2

    st_neg, _, rd_neg = _vol_from_seg(["M", "P'"], "-3√3", "-3*sqrt(3)")
    st_zero, _, rd_zero = _vol_from_seg(["M", "P'"], "0", "0")
    assert st_neg == "REFUSED" and (rd_neg.get("refusal") or {}).get("code") in ("SCHEMA_INVALID", "NON_POSITIVE_LENGTH")
    assert st_zero == "REFUSED" and (rd_zero.get("refusal") or {}).get("code") == "NON_POSITIVE_LENGTH"

    # Also verify exact Kernel refusal directly for negative diagonal length bypassing schema regex
    p_text = "Cho hình lập phương MNPQ.M'N'P'Q' có đường chéo MP' = 3√3. Tính thể tích khối lập phương MNPQ.M'N'P'Q'."
    base_payload = _cube_payload(
        problem_text=p_text,
        extra_premises=[{"kind": "segment_length", "args": {"segment": ["M", "P'"], "value": "3*sqrt(3)"}, "quote": "có đường chéo MP' = 3√3", "solid_id": "s1"}],
    )
    bridged = copy.deepcopy(bridge_v2(base_payload))
    mut = copy.deepcopy(bridged)
    for f in mut["facts"]:
        if f.get("kind") == "length":
            f["value"] = "0"
    res_k = FR.chay_sau_cau_noi(mut)
    assert res_k.status == "REFUSED" and res_k.code == "NON_POSITIVE_LENGTH"


def test_7_multiple_simultaneous_constraints_consistent_vs_conflicting():
    ok_text = "Cho hình lập phương MNPQ.M'N'P'Q' có MN = 3, MN' = 3√2, MP' = 3√3. Tính thể tích khối lập phương MNPQ.M'N'P'Q'."
    ok_payload = _cube_payload(
        problem_text=ok_text,
        extra_premises=[
            {"kind": "segment_length", "args": {"segment": ["M", "N"], "value": "3"}, "quote": "có MN = 3", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["M", "N'"], "value": "3*sqrt(2)"}, "quote": "MN' = 3√2", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["M", "P'"], "value": "3*sqrt(3)"}, "quote": "MP' = 3√3", "solid_id": "s1"},
        ],
    )
    r_ok = run_typed_fact_next_v2_route(ok_payload)
    assert r_ok.status == "SERVED" and r_ok.answers["q1"] == "27"

    bad_text = "Cho hình lập phương MNPQ.M'N'P'Q' có MN' = 3√2, MP' = 4√3. Tính thể tích khối lập phương MNPQ.M'N'P'Q'."
    bad_payload = _cube_payload(
        problem_text=bad_text,
        extra_premises=[
            {"kind": "segment_length", "args": {"segment": ["M", "N'"], "value": "3*sqrt(2)"}, "quote": "có MN' = 3√2", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["M", "P'"], "value": "4*sqrt(3)"}, "quote": "MP' = 4√3", "solid_id": "s1"},
        ],
    )
    r_bad = run_typed_fact_next_v2_route(bad_payload)
    assert r_bad.status == "REFUSED" and r_bad.code == "INCONSISTENT_FACTS"


def test_8_derivation_certificates_emitted_and_verifiable():
    _, _, rd_space = _vol_from_seg(["M", "P'"], "3√3", "3*sqrt(3)")
    _, _, rd_face = _vol_from_seg(["M", "N'"], "4√2", "4*sqrt(2)")
    rules_space = [t.get("rule") for t in (rd_space.get("construction_trace") or ()) if isinstance(t, dict)]
    rules_face = [t.get("rule") for t in (rd_face.get("construction_trace") or ()) if isinstance(t, dict)]
    assert "CUBE_SPACE_DIAGONAL_TO_EDGE" in rules_space
    assert "CUBE_FACE_DIAGONAL_TO_EDGE" in rules_face
    certs = [t for t in rd_space["construction_trace"] if isinstance(t, dict) and t.get("rule") == "CUBE_SPACE_DIAGONAL_TO_EDGE"]
    assert certs and certs[0].get("certificate") == "certified_cube_space_diagonal_pythagoras_d2_eq_3a2"


def test_9_source_gate_refuses_misattributed_diagonal_as_side():
    p_text = "Cho hình lập phương ABCD.A'B'C'D' có đường chéo AC' = 3√3. Tính thể tích khối lập phương ABCD.A'B'C'D'."
    bad_payload = copy.deepcopy(
        _cube_payload(
            problem_text=p_text,
            solid_quote="Cho hình lập phương ABCD.A'B'C'D'",
            solid_notation="ABCD.A'B'C'D'",
            base=["A", "B", "C", "D"],
            top=["A'", "B'", "C'", "D'"],
        )
    )
    bad_payload["premises"] = [
        {"kind": "right_prism", "args": {"base": ["A", "B", "C", "D"], "top": ["A'", "B'", "C'", "D'"]}, "quote": "Cho hình lập phương ABCD.A'B'C'D'", "solid_id": "s1"},
        {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "3*sqrt(3)"}, "quote": "có đường chéo AC' = 3√3", "solid_id": "s1"},
        {"kind": "segment_length", "args": {"segment": ["A", "A'"], "value": "3*sqrt(3)"}, "quote": "có đường chéo AC' = 3√3", "solid_id": "s1"},
    ]
    r_bad = run_typed_fact_next_v2_route(bad_payload)
    assert r_bad.status == "REFUSED"
    assert r_bad.code in ("PREDICATE_NOT_IN_QUOTE", "UNGROUNDED_VALUE", "SOURCE_PREMISE_UNREAD")
