"""Slice 1 (run `hybrid-section-slice`): section of a polyhedron by a plane, intersection line of two planes, and the area
of a section — on the Hybrid route, built by the EXISTING shared engine (`construct_section`, `intersect_plane_plane`,
`measure area`), reached through new Registry functions, Typed Fact kinds and planner rules.

Evidence class: offline typed facts (and route-A calls). Oracle: Euclidean coordinates of `hybrid_compiler_benchmark`
(no product import) and hand-derived areas; section vertices are checked against points built from named vertices.
"""
from __future__ import annotations

from fractions import Fraction as F

import pytest

from app.ai.function_route import run_fact_route, run_function_route
from tests.geometry import hybrid_compiler_benchmark as HB

f, ask = HB._f, HB._ask


def _section(fid, quote, plane, solid="S.ABCD", role="question"):
    return f(fid, "section", quote, role=role, solid=solid, points=list(plane))


def _area(quote, plane, solid="S.ABCD"):
    return ask("q", quote, "area", solid=solid, points=list(plane))


def _line(fid, quote, p1, p2, role="question"):
    return f(fid, "intersection_line", quote, role=role, points_a=list(p1), points_b=list(p2))


def _run(*extra, base=None):
    q, facts = HB._with(base or HB._square(), *extra)
    return run_fact_route(" ".join(q), {"facts": facts})


def _section_obj(r):
    (o,) = [o for o in r.scene3d["objects"] if o["type"] == "section"]
    return o


def _vertices(r):
    """Section polygon in chart coordinates, from the executed program."""
    var = _section_obj(r)["id"]
    return {(p.x, p.y, p.z) for p in r.exec_result.final_memory[var].polygon}


def _pt(r, *names):
    """Mean of named engine points (midpoint for two names)."""
    ps = [r.points[n] for n in names]
    return tuple(sum(p[i] for p in ps) / len(ps) for i in range(3))


# ── sections ───────────────────────────────────────────────────────────────────────────────────────────────────

def test_section_by_plane_through_an_edge_and_a_midpoint():
    """(MAB), M = mid SC: AB ∥ CD ⇒ the plane meets (SCD) in MN ∥ CD, N = mid SD — trapezoid A, B, M, N.
    Area (Euclid): bases AB = 2, MN = 1, height dist(AB, MN) = |(0,1,3/2)| = √13/2 ⇒ S = 3√13/4, S² = 117/16."""
    r = _run(HB._mid("f5", "M", "S", "C"), _section("f6", "Xác định thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (MAB).", "MAB"),
             _area("Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (MAB).", "MAB"))
    assert r.status == "SERVED", (r.code, r.reason)
    assert _vertices(r) == {r.points["A"], r.points["B"], _pt(r, "S", "C"), _pt(r, "S", "D")}
    assert HB.answer_square(r.answers["q"]) == F(117, 16)
    assert _section_obj(r)["render"] == "polygon"


def test_diagonal_section_is_triangle_sac():
    """(SAC) through the apex and a diagonal: triangle S, A, C; S² = (½|AS × AC|)² = (½·6√2)² = 18."""
    r = _run(_section("f5", "Xác định thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (SAC).", "SAC"),
             _area("Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (SAC).", "SAC"))
    assert _vertices(r) == {r.points["S"], r.points["A"], r.points["C"]}
    assert HB.answer_square(r.answers["q"]) == 18


def test_section_through_three_lateral_midpoints_is_the_mid_square():
    """(MNP), midpoints of SA, SB, SC: plane ∥ base at half height ⇒ square of side 1 with Q = mid SD; S² = 1."""
    r = _run(HB._mid("f5", "M", "S", "A"), HB._mid("f6", "N", "S", "B"), HB._mid("f7", "P", "S", "C"),
             _section("f8", "Xác định thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (MNP).", "MNP"),
             _area("Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (MNP).", "MNP"))
    assert _vertices(r) == {_pt(r, "S", x) for x in "ABCD"}
    assert HB.answer_square(r.answers["q"]) == 1


def test_cube_section_a1bd_is_equilateral_triangle():
    """Cube edge 2, (A'BD): triangle with side 2√2 ⇒ S = (√3/4)·8 = 2√3, S² = 12."""
    q = ["Cho hình lập phương ABCD.A'B'C'D' cạnh 2.", "Xác định thiết diện của hình lập phương cắt bởi mặt phẳng (A'BD).",
         "Tính diện tích thiết diện của hình lập phương cắt bởi mặt phẳng (A'BD)."]
    facts = [f("f1", "solid", q[0], solid="ABCD.A'B'C'D'", solid_type="cube"),
             f("f2", "length", q[0], solid="ABCD.A'B'C'D'", measure="edge", value="2"),
             _section("f3", q[1], ["A'", "B", "D"], solid="ABCD.A'B'C'D'"),
             _area(q[2], ["A'", "B", "D"], solid="ABCD.A'B'C'D'")]
    r = run_fact_route(" ".join(q), {"facts": facts})
    assert r.status == "SERVED", (r.code, r.reason)
    assert _vertices(r) == {r.points["A'"], r.points["B"], r.points["D"]}
    assert HB.answer_square(r.answers["q"]) == 12


def test_section_only_without_area_is_a_simulation():
    r = _run(HB._mid("f5", "M", "S", "C"), _section("f6", "Dựng thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (MAB).", "MAB"))
    assert r.status == "SERVED" and r.answers == {}
    assert len(_vertices(r)) == 4


def test_section_renamed_and_reordered_is_invariant():
    names = "TMNPQ"
    q, facts = HB._square(names)
    extra = [HB._mid("f5", "K", "T", "P"), _section("f6", "Xác định thiết diện của hình chóp T.MNPQ cắt bởi mặt phẳng (KMN).",
                                                     "KMN", solid="T.MNPQ"),
             _area("Tính diện tích thiết diện của hình chóp T.MNPQ cắt bởi mặt phẳng (KMN).", "KMN", solid="T.MNPQ")]
    q, facts = HB._with((q, facts), *extra)
    r = run_fact_route(" ".join(reversed(q)), {"facts": list(reversed(facts))})
    assert HB.answer_square(r.answers["q"]) == F(117, 16), (r.code, r.reason)


# ── intersection lines ─────────────────────────────────────────────────────────────────────────────────────────

def _line_obj(r):
    (o,) = [o for o in r.scene3d["objects"] if o["type"] == "line3" and o["id"].startswith("gt_")]
    return o


def _on_line(o, p):
    pt, d = [tuple(map(F, o["point"])), tuple(map(F, o["direction"]))]
    w = tuple(p[i] - pt[i] for i in range(3))
    return HB.cross(w, d) == (0, 0, 0)


def test_intersection_line_of_sab_and_scd_is_parallel_to_ab_through_s():
    r = _run(_line("f5", "Tìm giao tuyến của (SAB) và (SCD).", "SAB", "SCD"))
    assert r.status == "SERVED", (r.code, r.reason)
    o = _line_obj(r)
    ab = tuple(r.points["B"][i] - r.points["A"][i] for i in range(3))
    assert HB.cross(tuple(map(F, o["direction"])), ab) == (0, 0, 0)
    assert _on_line(o, r.points["S"])


def test_intersection_line_of_sac_and_sbd_passes_through_s_and_the_centre():
    r = _run(_line("f5", "Tìm giao tuyến của (SAC) và (SBD).", "SAC", "SBD"))
    o = _line_obj(r)
    assert _on_line(o, r.points["S"]) and _on_line(o, _pt(r, "A", "C"))


# ── refusals ───────────────────────────────────────────────────────────────────────────────────────────────────

def test_parallel_planes_have_no_intersection_line():
    r = _run(HB._mid("f5", "M", "S", "A"), HB._mid("f6", "N", "S", "B"), HB._mid("f7", "P", "S", "C"),
             _line("f8", "Tìm giao tuyến của (MNP) và (ABC).", "MNP", "ABC"))
    assert (r.status, r.code) == ("REFUSED", "PARALLEL_PLANES"), (r.answers, r.reason)


def test_section_by_collinear_points_is_refused():
    r = _run(HB._mid("f5", "M", "A", "B"), _section("f6", "Xác định thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (MAB).", "MAB"))
    assert r.status == "REFUSED", r.answers


@pytest.mark.parametrize("quote,plane,code", [
    ("Chứng minh rằng thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (MAB) là hình thang.", "MAB", "GOAL_CLAUSE_NOT_PREMISE"),
    ("Nếu thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (MAB) là hình thang thì SA = 3.", "MAB", "CONDITIONAL_CLAUSE"),
    ("Xác định thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (MCD).", "MAB", "PLANE_NOT_IN_QUOTE"),
    ("Mặt phẳng (MAB) cắt hình chóp S.ABCD.", "MAB", "PREDICATE_NOT_IN_QUOTE"),
])
def test_section_grounding(quote, plane, code):
    r = _run(HB._mid("f5", "M", "S", "C"), _section("f6", quote, plane))
    assert (r.status, r.code) == ("REFUSED", code), (r.answers, r.reason)


def test_section_area_must_be_asked():
    r = _run(HB._mid("f5", "M", "S", "C"),
             _area("Diện tích thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (MAB) bằng 3.", "MAB"))
    assert (r.status, r.code) == ("REFUSED", "NOT_ASKED_IN_SOURCE"), r.answers


# ── independent review 2 (run `hybrid-slice-review`) ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("fact", [
    # I1: the quote names a DIFFERENT plane than the one typed (a plane "qua M song song với …" is another construction)
    _section("f6", "Xác định thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng qua M song song với đáy.", "MAB"),
    _area("Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng qua M song song với đáy.", "MAB"),
    _section("f6", "Xác định thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng qua M và song song với (SAB).", "SAB"),
    _line("f6", "Tìm giao tuyến của (SAB) với mặt đáy.", "SAB", "SCD"),
    # I3: the quote names another solid
    _section("f6", "Xác định thiết diện của hình chóp S.ABC cắt bởi mặt phẳng (MAB).", "MAB"),
], ids=["parallel-to-base-as-MAB", "area-parallel-to-base-as-MAB", "parallel-to-SAB-as-SAB", "base-typed-as-SCD",
        "other-solid-named"])
def test_cutting_plane_and_solid_must_be_the_ones_the_quote_names(fact):
    r = _run(HB._mid("f5", "M", "S", "C"), fact)
    assert (r.status, r.code) == ("REFUSED", "SOURCE_OBJECT_MISMATCH"), (r.answers, r.reason)


def test_base_named_as_mat_day_binds_to_the_base():
    r = _run(_line("f5", "Tìm giao tuyến của (SAB) với mặt đáy.", "SAB", "ABCD"))
    o = _line_obj(r)
    assert _on_line(o, r.points["A"]) and _on_line(o, r.points["B"]), (r.code, r.reason)


def test_section_without_a_solid_symbol_in_a_one_solid_problem():
    r = _run(HB._mid("f5", "M", "S", "C"), _section("f6", "Xác định thiết diện cắt bởi mặt phẳng (MAB).", "MAB"))
    assert r.status == "SERVED", (r.code, r.reason)


def test_polygon_area_with_a_solid_is_not_a_section_area():
    """I2. Triangle MAB, M = mid SC: AB × AM = (0,−3,2) ⇒ S² = 13/4 (not the trapezoid 117/16). SAB: legs 2, 3 ⇒ S² = 9."""
    r = _run(HB._mid("f5", "M", "S", "C"), ask("q", "Tính diện tích tam giác MAB.", "area", solid="S.ABCD", points=list("MAB")))
    assert HB.answer_square(r.answers["q"]) == F(13, 4), (r.code, r.reason)
    r = _run(ask("q", "Tính diện tích tam giác SAB.", "area", solid="S.ABCD", points=list("SAB")))
    assert HB.answer_square(r.answers["q"]) == 9, (r.code, r.reason)


def test_triangle_area_next_to_a_section_sentence_is_not_the_section_area():
    """Re-verification of review 2 (I2): the quote mentions "thiết diện" but the question asks the triangle MAB (S² = 13/4)."""
    quote = "Thiết diện của hình chóp S.ABCD cắt bởi (MAB) là hình thang. Tính diện tích tam giác MAB."
    r = _run(HB._mid("f5", "M", "S", "C"), ask("q", quote, "area", solid="S.ABCD", points=list("MAB")))
    # run source-grounding-completeness: "… là hình thang" is a premise no call reads, so the request is refused as a
    # whole — the I2 property (never serving the section area for the triangle) still holds: nothing is served.
    assert (r.status, r.code) == ("REFUSED", "SOURCE_PREMISE_UNREAD"), (r.code, r.reason, r.answers)
    # without the unread claim the triangle question is bound to the triangle, not the section
    quote = "Tính diện tích tam giác MAB."
    r = _run(HB._mid("f5", "M", "S", "C"), ask("q", quote, "area", solid="S.ABCD", points=list("MAB")))
    assert r.status == "SERVED" and HB.answer_square(r.answers["q"]) == F(13, 4), (r.code, r.reason, r.answers)


def test_one_question_fact_for_two_different_areas_is_refused():
    quote = "Tính diện tích tam giác MAB và diện tích thiết diện của hình chóp S.ABCD cắt bởi (MAB)."
    r = _run(HB._mid("f5", "M", "S", "C"), ask("q", quote, "area", solid="S.ABCD", points=list("MAB")))
    assert r.status == "REFUSED", r.answers


@pytest.mark.parametrize("fact", [
    _section("f6", "Xác định thiết diện của hình chóp S.ABCD khi cắt bởi mặt phẳng (MAB).", "MAB"),
    _area("Tính diện tích thiết diện của hình chóp S.ABCD khi cắt bởi mặt phẳng (MAB).", "MAB"),
    _area("Tính diện tích thiết diện của hình chóp cắt bởi mp(MAB).", "MAB"),
    _section("f6", "Xác định thiết diện của hình chóp S.ABCD tạo bởi mặt phẳng (MAB).", "MAB"),
    _section("f6", "Xác định thiết diện do mặt phẳng (MAB) cắt hình chóp S.ABCD.", "MAB"),
    _section("f6", "Xác định thiết diện của hình chóp S.ABCD với mặt phẳng (MAB).", "MAB"),
    _section("f6", "Mặt phẳng (MAB) cắt hình chóp S.ABCD theo một thiết diện. Xác định thiết diện đó.", "MAB"),
], ids=["khi-cat-boi", "area-khi-cat-boi", "mp-no-space", "tao-boi", "do-P-cat", "voi-P", "P-cat-theo-thiet-dien"])
def test_common_section_wordings_are_served(fact):
    r = _run(HB._mid("f5", "M", "S", "C"), fact)
    assert r.status == "SERVED", (r.code, r.reason)


@pytest.mark.parametrize("quote", [
    # Second re-verification (N1): the quote describes ANOTHER plane related to (SAB); (SAB) is not the cutting plane.
    "Xác định thiết diện của hình chóp S.ABCD với mặt phẳng qua M tạo với (SAB) một góc 45 độ.",
    "Xác định thiết diện của hình chóp S.ABCD với mặt phẳng qua M đối xứng với (SAB) qua SC.",
    "Thiết diện của hình chóp S.ABCD với mặt phẳng (P) qua M có cùng diện tích với (SAB). Tìm thiết diện.",
    "Mặt phẳng (P) qua M song song với (SAB) cắt hình chóp S.ABCD theo một thiết diện. Xác định thiết diện đó.",
], ids=["tao-voi", "doi-xung-voi", "cung-dien-tich-voi", "P-song-song-voi-cat"])
def test_section_plane_related_to_a_named_plane_is_not_that_plane(quote):
    r = _run(HB._mid("f5", "M", "S", "C"), _section("f6", quote, "SAB"))
    assert r.status == "REFUSED", (r.answers, r.code)


@pytest.mark.parametrize("quote", ["Tìm giao tuyến của hai mặt phẳng (SAB) và (SCD).", "Tìm giao tuyến của 2 mặt phẳng (SAB) và (SCD).",
                                   "Tìm giao tuyến của các mặt phẳng (SAB) và (SCD).", "Tìm giao tuyến của mp(SAB) và mp(SCD)."])
def test_common_intersection_line_wordings_are_served(quote):
    r = _run(_line("f5", quote, "SAB", "SCD"))
    assert r.status == "SERVED", (r.code, r.reason)


def test_plane_touching_an_edge_keeps_the_kernel_code():
    """M1. I = AB ∩ DM, K = AD ∩ BN (M, N midpoints of BC, CD): I = (4,0,0), K = (0,4,0); plane x/4 + y/4 + z/3 = 1
    contains S and C, so it touches the pyramid along SC only."""
    r = _run(HB._mid("f5", "M", "B", "C"), HB._ill("f6", "I", "AB", "DM"), HB._mid("f7", "N", "C", "D"),
             HB._ill("f8", "K", "AD", "BN"), _section("f9", "Xác định thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (SIK).", "SIK"))
    assert (r.status, r.code) == ("REFUSED", "PLANE_TOUCHES_EDGE"), (r.code, r.reason)


def test_one_plane_named_twice_is_one_section():
    """M2. (MAB) and (NAB), M = mid SC, N = mid SD, are the same plane: one section object; M3: its trace lists both calls."""
    r = _run(HB._mid("f5", "M", "S", "C"), HB._mid("f6", "N", "S", "D"),
             _section("f7", "Xác định thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (MAB).", "MAB"),
             _area("Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (NAB).", "NAB"))
    assert len([o for o in r.scene3d["objects"] if o["type"] == "section"]) == 1, (r.code, r.reason)
    assert HB.answer_square(r.answers["q"]) == F(117, 16)
    (t,) = [t for t in r.trace if t.get("step") == "construct_section"]
    assert set(t["calls"]) == {"f7", "q"}


# ── route A uses the same functions ───────────────────────────────────────────────────────────────────────────

def test_route_a_section_area():
    q, facts = HB._with(HB._square(), HB._mid("f5", "M", "S", "C"))
    text = " ".join(q) + " Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (MAB)."
    from app.simulation.geometry_functions.planner import lap_ke_hoach

    calls = lap_ke_hoach({"facts": facts}, text).calls + [
        {"id": "a1", "fn": "ask_section_area", "args": {"solid": "S.ABCD", "plane": ["M", "A", "B"]},
         "source": {"quotes": ["Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (MAB)."]}}]
    r = run_function_route(text, {"calls": calls})
    assert HB.answer_square(r.answers["a1"]) == F(117, 16), (r.code, r.reason)


# ── source mutants of the slice must be killed ─────────────────────────────────────────────────────────────────

def _mutant(monkeypatch, mod, old, new):
    import sys
    import types
    from pathlib import Path

    src = Path(mod.__file__).read_text(encoding="utf-8")
    assert src.count(old) == 1, old
    m = types.ModuleType(mod.__name__ + "_mutant")
    m.__package__ = mod.__package__
    monkeypatch.setitem(sys.modules, m.__name__, m)
    exec(compile(src.replace(old, new), mod.__file__, "exec"), m.__dict__)
    return m


def _mid_square_case():
    return [HB._mid("f5", "M", "S", "A"), HB._mid("f6", "N", "S", "B"), HB._mid("f7", "P", "S", "C")]


def _trapezoid_case():
    return [HB._mid("f5", "M", "S", "C"), _section("f6", "Xác định thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (MAB).", "MAB"),
            _area("Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (MAB).", "MAB")]


def _engine_mutant(monkeypatch, old, new):
    from app.ai import function_route as FR
    from app.simulation.geometry_functions import engine as EN

    monkeypatch.setattr(FR, "dung_tu_loi_goi", _mutant(monkeypatch, EN, old, new).dung_tu_loi_goi)


def _gate_mutant(monkeypatch, old, new):
    from app.simulation.geometry_functions import engine as EN
    from app.simulation.geometry_functions import registry as RG

    m = _mutant(monkeypatch, RG, old, new)
    m.TuChoi = RG.TuChoi
    monkeypatch.setattr(EN, "kiem_nguon", m.kiem_nguon)                  # the engine holds its own reference


def _planner_mutant(monkeypatch, old, new):
    from app.simulation.geometry_functions import planner as PL

    monkeypatch.setattr(PL, "lap_ke_hoach", _mutant(monkeypatch, PL, old, new).lap_ke_hoach)


SLICE_MUTANTS = [
    ("parallel-plane precheck dropped", _engine_mutant,
     "                    p1, p2 = self._plane(c.args.plane1), self._plane(c.args.plane2)\n                    if p1.normal.cross(p2.normal).is_zero():",
     "                    p1, p2 = self._plane(c.args.plane1), self._plane(c.args.plane2)\n                    if False:",
     lambda: _run(*_mid_square_case(), _line("f8", "Tìm giao tuyến của (MNP) và (ABC).", "MNP", "ABC")).code != "PARALLEL_PLANES"),
    ("section built twice", _engine_mutant, "if (khoa := self._khoa_mat_cat(c)) in td:",
     "if (khoa := self._khoa_mat_cat(c)) in ():",
     lambda: len([o for o in _run(*_trapezoid_case()).scene3d["objects"] if o["type"] == "section"]) != 1),
    ("section keyed by point names, not by plane", _engine_mutant,
     "return c.args.solid, n, sum(a * Fraction(b) for a, b in zip(n, (mp.point.x, mp.point.y, mp.point.z)))",
     "return c.args.solid, frozenset(c.args.plane)",
     lambda: len([o for o in _run(HB._mid("f5", "M", "S", "C"), HB._mid("f6", "N", "S", "D"),
                                  _section("f7", "Xác định thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (MAB).", "MAB"),
                                  _area("Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng (NAB).", "NAB")
                                  ).scene3d["objects"] if o["type"] == "section"]) != 1),
    ("section area routed to polygon area", _planner_mutant,
     'if n == "area" and f.solid and len(f.points or []) >= 3 and hoi_td:',
     "if False:", lambda: _run(*_trapezoid_case()).answers.get("q") is None
     or HB.answer_square(_run(*_trapezoid_case()).answers["q"]) != F(117, 16)),
    ("subject-of-clause anchoring dropped", _gate_mutant,
     '    _DAU_MENH_DE + _MAT_TOAN_HANG + r"\\s+cắt\\s+(?:hình|khối)', '    _MAT_TOAN_HANG + r"\\s+cắt\\s+(?:hình|khối)',
     lambda: _run(HB._mid("f5", "M", "S", "C"), _section(
         "f6", "Mặt phẳng (P) qua M song song với (SAB) cắt hình chóp S.ABCD theo một thiết diện. Xác định thiết diện đó.",
         "SAB")).status != "REFUSED"),
    ("cutting-plane binding dropped", _gate_mutant, '        if c.fn in ("section", "ask_section_area", "intersection_line", "common_perpendicular") '
     'and not mat_cat_dung_nguon(c, calls):', "        if False:",
     # hybrid-master tenth continuation (PE-1): the unread remainder of this request sentence is now refused by a second,
     # independent guard, so the mutant is observed by the reason the binding check gives, not by a serve
     lambda: _run(HB._mid("f5", "M", "S", "C"), _section(
         "f6", "Xác định thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng qua M song song với đáy.", "MAB")).code
     != "SOURCE_OBJECT_MISMATCH"),
]


@pytest.mark.parametrize("name,apply,old,new,killed", SLICE_MUTANTS, ids=[m[0] for m in SLICE_MUTANTS])
def test_slice_mutant_is_killed(monkeypatch, name, apply, old, new, killed):
    assert not killed(), "the unmutated code must pass the kill check"
    apply(monkeypatch, old, new)
    assert killed(), f"mutant survived: {name}"


# hybrid-master tenth continuation, review round 3: an anaphoric request is answered only by the call of ITS noun
@pytest.mark.parametrize("text,served", [
    ("Mặt phẳng (MAB) cắt hình chóp S.ABCD theo một thiết diện. Xác định thiết diện đó.", True),
    ("Mặt phẳng (MAB) cắt hình chóp S.ABCD theo một thiết diện. Xác định thiết diện vừa dựng.", True),
    ("Mặt phẳng (MAB) cắt hình chóp S.ABCD theo một thiết diện. Xác định giao tuyến đó.", False),
    ("Mặt phẳng (MAB) cắt hình chóp S.ABCD theo một thiết diện. Tìm giao tuyến này.", False),
])
def test_anaphoric_request_needs_the_call_of_its_own_noun(text, served):
    r = _run(HB._mid("f5", "M", "S", "C"), _section("f6", text, "MAB"))
    assert (r.status == "SERVED") is served, (r.code, r.reason)
