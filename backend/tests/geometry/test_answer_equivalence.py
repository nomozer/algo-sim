# -*- coding: utf-8 -*-
"""Exact semantic answer comparator: Hybrid (authority) vs dynamic planner, per goal, three-state, fail-closed."""
from __future__ import annotations

import pytest

from app.simulation.construction import answer_equivalence as AE

EQ, NE, UNK = AE.EQUIVALENT, AE.NOT_EQUIVALENT, AE.UNKNOWN


def H(qid, fn, args, coef, dim=0, unit=None):
    """One Hybrid goal: its ask call + its exact answer."""
    return {"call": {"id": qid, "fn": fn, "args": args}, "exact": {"coef": coef, "dim": dim, "unit": unit}}


def P(kind, operands, exact):
    return {"goal_kind": kind, "operands": operands, "exact": exact}


def cmp(hybrid, planner):
    calls = [h["call"] for h in hybrid]
    exact = {h["call"]["id"]: h["exact"] for h in hybrid}
    return AE.compare_answers(hybrid_calls=calls, hybrid_exact=exact, planner_goals=planner)


PLANES = {"plane1": ["F", "B'", "U'"], "plane2": ["B", "B'", "F"]}


# ---------------------------------------------------------------- accept3 regressions (as typed data, not strings)
@pytest.mark.parametrize("hyb_cos2, planner_exact", [
    ("0", {"text": "90°", "cos_sq": "0", "dim": 0, "unit": ""}),           # accept3_F2_square_prism_006
    ("1/2", {"text": "45°", "cos_sq": "1/2", "dim": 0, "unit": ""}),       # accept3_F4_square_pyramid_perp_edge_003
    ("0", {"text": "90°", "dim": 0, "unit": ""}),                          # degree-only planner path (operators.py:1543)
])
def test_accept3_angle_regressions_are_equivalent(hyb_cos2, planner_exact):
    r = cmp([H("q1", "ask_angle_plane_plane", PLANES, hyb_cos2)], [P("angle_plane_plane", {"plane1": ["B'", "U'", "F"], "plane2": ["F", "B", "B'"]}, planner_exact)])
    assert r["verdict"] == EQ, r


# ---------------------------------------------------------------- angle domain safety
def test_cos2_injective_only_on_the_0_90_domain():
    # cos²60° = cos²120° = 1/4. Undirected line/plane angles live in [0°, 90°], so 120° is not a value of these goals:
    r = cmp([H("q1", "ask_angle_lines", {"line1": ["A", "B"], "line2": ["C", "D"]}, "1/4")], [P("angle_lines", {"line1": ["A", "B"], "line2": ["C", "D"]}, {"text": "120°", "dim": 0, "unit": ""})])
    assert r["verdict"] == UNK  # an out-of-domain value is malformed, never "equal by cos²"
    r = cmp([H("q1", "ask_angle_lines", {"line1": ["A", "B"], "line2": ["C", "D"]}, "1/4")], [P("angle_lines", {"line1": ["A", "B"], "line2": ["C", "D"]}, {"text": "60°", "dim": 0, "unit": ""})])
    assert r["verdict"] == EQ


def test_goal_without_a_registered_0_90_domain_is_unknown_even_with_equal_cos2():
    """A dihedral angle ranges over [0°, 180°]: equal cos² (60° vs 120°) proves nothing there."""
    r = cmp([H("q1", "ask_dihedral_angle", {"plane1": ["S", "A", "B"], "plane2": ["C", "A", "B"]}, "1/4")], [P("dihedral_angle", {"plane1": ["S", "A", "B"], "plane2": ["C", "A", "B"]}, {"text": "120°", "cos_sq": "1/4", "dim": 0, "unit": ""})])
    assert r["verdict"] == UNK


@pytest.mark.parametrize("planner_exact", [{"text": "60°", "cos_sq": "1/4", "dim": 0, "unit": ""}, {"text": "cos²=1/3", "cos_sq": "1/3", "dim": 0, "unit": ""}])
def test_different_angles_are_not_equivalent(planner_exact):
    r = cmp([H("q1", "ask_angle_line_plane", {"line": ["S", "C"], "plane": ["A", "B", "C"]}, "1/2")], [P("angle_line_plane", {"line": ["C", "S"], "plane": ["C", "B", "A"]}, planner_exact)])
    assert r["verdict"] == NE


@pytest.mark.parametrize("bad", ["5/4", "-1/2", "x", "", None, "1" * 400])
def test_malformed_or_out_of_range_cos2_is_unknown(bad):
    r = cmp([H("q1", "ask_angle_lines", {"line1": ["A", "B"], "line2": ["C", "D"]}, bad)], [P("angle_lines", {"line1": ["A", "B"], "line2": ["C", "D"]}, {"text": "60°", "cos_sq": "1/4", "dim": 0, "unit": ""})])
    assert r["verdict"] == UNK


# ---------------------------------------------------------------- exact lengths / areas / volumes
@pytest.mark.parametrize("h_coef, p_coef", [("2√5/5", "2√5/5"), ("1/2", "2/4"), ("√8", "2√2"), ("2√2", "√8"), ("√2/2", "1/√2"), ("3", "3")])
def test_exact_length_equivalence(h_coef, p_coef):
    r = cmp([H("q1", "ask_distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, h_coef, 1, "a")], [P("distance_point_plane", {"point": "A", "plane": ["C", "B", "S"]}, {"text": "", "coef": p_coef, "dim": 1, "unit": "a"})])
    assert r["verdict"] == EQ, r


@pytest.mark.parametrize("h, p, want", [
    (("2√5/5", 1, "a"), ("√5/5", 1, "a"), NE),            # different value
    (("1/3", 1, "a"), ("0.333", 1, "a"), NE),              # an approximation is a different exact value
    (("2", 1, "a"), ("2", 2, "a"), UNK),                   # different dimension for the same goal: malformed
    (("2", 1, "a"), ("2", 1, None), UNK),                  # unit symbol vs none: incomparable semantics
    (("2", 1, "a"), ("2+√3", 1, "a"), UNK),                # outside the monomial exact domain ⇒ undecidable here
    (("2", 1, "a"), ("__import__('os')", 1, "a"), UNK),    # never evaluated as code
    (("2", 1, "a"), ("9" * 5000, 1, "a"), UNK),            # oversized
    # unitless (numeric problem): Hybrid `dim 0, unit None`, bridge `dim 1, unit "1"` since the P4 length_unit fix
    (("15√34/34", 0, None), ("15√34/34", 1, "1"), EQ),
    (("15√34/34", 0, None), ("15*sqrt(34)/34", 1, "1"), EQ),
    (("2", 0, None), ("2", 1, ""), EQ),
    (("15√34/34", 0, None), ("14√34/34", 1, "1"), NE),      # unitless, different value
    (("2", 0, None), ("2", 1, "a"), UNK),                  # unitless vs symbolic unit stays incomparable
    (("2", 1, "a"), ("2", 1, "1"), UNK),
])
def test_length_negatives(h, p, want):
    r = cmp([H("q1", "ask_distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, *h)], [P("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, {"text": "", "coef": p[0], "dim": p[1], "unit": p[2]})])
    assert r["verdict"] == want, r


# ---------------------------------------------------------------- goal identity and multi-goal matching
def test_multigoal_matches_by_goal_identity_not_by_position():
    hyb = [H("q1", "ask_distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "2√5/5", 1, "a"), H("q2", "ask_angle_line_plane", {"line": ["S", "C"], "plane": ["A", "B", "C"]}, "5/9")]
    pl = [P("angle_line_plane", {"line": ["S", "C"], "plane": ["A", "B", "C"]}, {"text": "cos²=5/9", "cos_sq": "5/9", "dim": 0, "unit": ""}), P("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, {"text": "", "coef": "2√5/5", "dim": 1, "unit": "a"})]
    assert cmp(hyb, pl)["verdict"] == EQ


def test_same_numbers_on_swapped_goals_are_not_equivalent():
    hyb = [H("q1", "ask_distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "2", 1, "a"), H("q2", "ask_distance_point_plane", {"point": "B", "plane": ["S", "A", "C"]}, "3", 1, "a")]
    # planner lists B first with 2 and A second with 3: position-wise the numbers line up (2, 3) — a FALSE equivalence —
    # goal-wise both differ (A: 2 vs 3, B: 3 vs 2)
    pl = [P("distance_point_plane", {"point": "B", "plane": ["S", "A", "C"]}, {"text": "", "coef": "2", "dim": 1, "unit": "a"}), P("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, {"text": "", "coef": "3", "dim": 1, "unit": "a"})]
    assert cmp(hyb, pl)["verdict"] == NE


@pytest.mark.parametrize("planner", [
    [],                                                                                         # missing goal
    [P("distance_point_plane", {"point": "B", "plane": ["S", "B", "C"]}, {"text": "", "coef": "2", "dim": 1, "unit": "a"})],   # other operands
    [P("distance_point_line", {"point": "A", "line": ["S", "B"]}, {"text": "", "coef": "2", "dim": 1, "unit": "a"})],          # other goal kind
    [P("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, {"text": "", "coef": "2", "dim": 1, "unit": "a"}),
     P("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, {"text": "", "coef": "2", "dim": 1, "unit": "a"})],    # duplicate goal
    [P("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, {"text": "", "coef": "2", "dim": 1, "unit": "a"}),
     P("segment_length", {"a": "S", "b": "A"}, {"text": "", "coef": "4", "dim": 1, "unit": "a"})],                            # extra goal
])
def test_goal_set_must_match_exactly(planner):
    r = cmp([H("q1", "ask_distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "2", 1, "a")], planner)
    assert r["verdict"] == UNK, r


def test_duplicate_hybrid_goal_and_unmapped_ask_are_unknown():
    dup = [H("q1", "ask_length", {"segment": ["S", "A"]}, "4", 1, "a"), H("q2", "ask_length", {"segment": ["A", "S"]}, "4", 1, "a")]
    assert cmp(dup, [P("segment_length", {"a": "S", "b": "A"}, {"text": "", "coef": "4", "dim": 1, "unit": "a"})])["verdict"] == UNK
    assert cmp([H("q1", "ask_something_new", {"x": ["A", "B"]}, "4", 1, "a")], [P("segment_length", {"a": "A", "b": "B"}, {"text": "", "coef": "4", "dim": 1, "unit": "a"})])["verdict"] == UNK


@pytest.mark.parametrize("payload", [None, "x", [1], {"coef": 3}, {"dim": "1"}])
def test_malformed_payloads_fail_closed(payload):
    r = AE.compare_answers(hybrid_calls=[{"id": "q1", "fn": "ask_length", "args": {"segment": ["A", "B"]}}], hybrid_exact={"q1": payload}, planner_goals=[P("segment_length", {"a": "A", "b": "B"}, {"text": "", "coef": "4", "dim": 1, "unit": "a"})])
    assert r["verdict"] == UNK


# ---------------------------------------------------------------- point–line distance through Hybrid's own projection foot
def _pl_calls(point="S", foot_of="S", line=("P", "Y"), seg=("S", "H")):
    return [{"id": "q1_aux", "fn": "orthogonal_projection_line", "args": {"point": foot_of, "line": list(line), "line_ref": None, "image": "H"}},
            {"id": "q1", "fn": "ask_length", "args": {"segment": list(seg)}}]


def test_point_line_distance_matches_hybrid_length_to_its_verified_foot():
    """Hybrid answers d(S, PY) as ask_length(SH) where H = orthogonal_projection_line(S, PY) — its own construction."""
    r = AE.compare_answers(hybrid_calls=_pl_calls(), hybrid_exact={"q1": {"coef": "2", "dim": 1, "unit": "a"}},
                           planner_goals=[P("distance_point_line", {"point": "S", "line": ["Y", "P"]}, {"text": "", "coef": "2", "dim": 1, "unit": "a"})])
    assert r["verdict"] == EQ, r


@pytest.mark.parametrize("calls", [
    _pl_calls(foot_of="A"),                 # H is the foot of ANOTHER point: SH is not d(S, PY)
    _pl_calls(line=("P", "F")),             # foot on another line
    _pl_calls(seg=("A", "H")),              # the measured segment does not start at the projected point
    [_pl_calls()[1]],                       # no defining projection call at all
])
def test_point_line_distance_never_matched_without_the_exact_projection(calls):
    r = AE.compare_answers(hybrid_calls=calls, hybrid_exact={"q1": {"coef": "2", "dim": 1, "unit": "a"}},
                           planner_goals=[P("distance_point_line", {"point": "S", "line": ["P", "Y"]}, {"text": "", "coef": "2", "dim": 1, "unit": "a"})])
    assert r["verdict"] == UNK, r


# ---------------------------------------------------------------- metamorphic: value-preserving vs value-changing rewrites
@pytest.mark.parametrize("rewrite, want", [(lambda c: c, EQ), (lambda c: "2" + c if not c.startswith("2") else c[1:], NE)])
def test_metamorphic_rewrites(rewrite, want):
    base = "√3"
    hyb = [H("q1", "ask_length", {"segment": ["A", "C'"]}, base, 1, "a")]
    pl = [P("segment_length", {"a": "C′", "b": "A"}, {"text": "", "coef": rewrite(base), "dim": 1, "unit": "a"})]  # ′ vs ' and order
    assert cmp(hyb, pl)["verdict"] == want


def test_solid_volume_canonical_matching_and_fail_closed_mismatch():
    hyb_pyr = [H("q1", "ask_volume", {"solid": "S.ABCD"}, "12", 0, None)]
    pl_pyr = [P("solid_volume", {"apex": "S", "base": ["A", "B", "C", "D"]}, {"text": "12", "coef": "12", "dim": 3, "unit": "1"})]
    assert cmp(hyb_pyr, pl_pyr)["verdict"] == EQ

    hyb_pri = [H("q1", "ask_volume", {"solid": "ABC.A'B'C'"}, "24√3", 0, None)]
    pl_pri = [P("solid_volume", {"base": ["A", "B", "C"], "top_vertices": ["A'", "B'", "C'"]}, {"text": "24√3", "coef": "24√3", "dim": 3, "unit": "1"})]
    assert cmp(hyb_pri, pl_pri)["verdict"] == EQ

    # Different solid vertex count / base must remain UNKNOWN
    bad = cmp([H("q1", "ask_volume", {"solid": "S.ABC"}, "12", 0, None)], pl_pyr)
    assert bad["verdict"] == UNK

    # 4-vertex base plane equality
    hyb_ang = [H("q1", "ask_angle_line_plane", {"line": ["S", "C"], "plane": ["A", "B", "C", "D"]}, "1/2")]
    pl_ang = [P("angle_line_plane", {"line": ["S", "C"], "plane": ["A", "B", "C", "D"]}, {"text": "45°", "cos_sq": "1/2", "dim": 0, "unit": ""})]
    assert cmp(hyb_ang, pl_ang)["verdict"] == EQ

