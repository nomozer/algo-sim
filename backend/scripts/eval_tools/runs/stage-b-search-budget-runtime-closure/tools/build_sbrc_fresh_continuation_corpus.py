# -*- coding: utf-8 -*-
"""SBRC — build & freeze the FRESH bounded continuation qualification corpus (zero planner calls).

Generated AFTER the controller choice (Cycle 1-2) and BEFORE candidate lock / any fresh evaluation, under the rules in
preregistered/SBRC_PROTOCOL.json (fresh_corpus_generation_rules). Oracles are independent exact formulas (Fraction/Radical)
or the AGCI independent oracle (BG.verify_spec_with_independent_oracle); the Dynamic Construction Planner is never called.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sbrc_common as C  # noqa: E402

import build_agci_benchmark_corpus as BG  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.state import PendingConstruction, build_initial_frame  # noqa: E402
from app.simulation.geometry import radical as RD  # noqa: E402

OUT = C.RUN_DIR / "inputs/fresh_continuation_corpus.json"
MANIFEST = C.RUN_DIR / "manifests/FRESH_CONTINUATION_CORPUS_MANIFEST.json"


def _cicesq_builder():
    src = (Path(__file__).resolve().parents[6] / "backend/scripts/eval_tools/runs/construction-intelligence-consolidation-educational-simulation-qualification/tools/build_cicesq_fresh_corpus.py")
    spec = importlib.util.spec_from_file_location("cicesq_builder", src)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def _rd(x: Any) -> str:
    return RD.display(x) if not isinstance(x, Fraction) else (str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}")


def _len(pid: str, a: str, b: str, v: int) -> dict[str, Any]:
    return {"id": pid, "role": "premise", "kind": "length", "measure": "segment", "points": [a, b], "value": f"{v}a", "quotes": [f"{a}{b} = {v}a"]}


def _p75(pid: str, family: str, stratum: str, text: str, solid_spec: dict[str, Any], premises: list[dict[str, Any]], goals: list[dict[str, Any]], oracle: dict[str, str], *, pending: list[dict[str, Any]] | None = None, role: str) -> dict[str, Any]:
    return {
        "problem_id": pid, "spec_kind": "p75_style", "family": family, "stratum": stratum, "continuation_role": role,
        "problem_text": text, "solid_spec": solid_spec, "chart_premises": premises, "pending": pending or [], "goal_specs": goals,
        "is_positive": True, "expected_negative": False, "mathematical_reference": {"ok": True, "answers": oracle},
        "prohibited_target_disclosures": [v for v in oracle.values()],
    }


def hydrate_p75(sp: dict[str, Any]) -> tuple[Any, tuple[Any, ...]]:
    pend = [PendingConstruction(p["req_id"], p["operator_id"], p["output_label"], p["input_refs"], p.get("params") or {}) for p in sp["pending"]]
    fr = build_initial_frame(case_id=sp["problem_id"], problem_text=sp["problem_text"], solid_spec=sp["solid_spec"], chart_premises=sp["chart_premises"], pending_constructions=pend, length_unit="a")
    gs = tuple(GoalSpec(g["goal_kind"], dict(g["operands"]), g.get("length_unit", "a")) for g in sp["goal_specs"])
    return fr, gs


def build_cases(CB: Any) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    # F1 regular triangular pyramid volume — long inter-plan gap family (premature stopping can lose plans 2/3)
    for i, (s, l, lab) in enumerate([(6, 8, ("D", "A", "B", "C")), (10, 13, ("O", "U", "V", "X")), (12, 10, ("L", "P", "Q", "R")), (4, 7, ("Z", "H", "I", "J")), (9, 11, ("Y", "M", "N", "T"))]):
        ap, a, b, c = lab
        vol = RD.times_rational(RD.sqrt_rational(Fraction(3 * l * l - s * s)), Fraction(s * s, 12))
        cases.append(_p75(
            f"SB_F1_REGTRI_VOL_{i+1}", "SBRC_REGTRI_VOLUME", "multi_strategy_long_gap",
            f"Cho hình chóp tam giác đều {ap}.{a}{b}{c} có cạnh đáy {s}a, cạnh bên {l}a.",
            {"solid_name": f"{ap}.{a}{b}{c}", "solid_type": "pyramid", "regular": True, "apex": ap, "base_vertices": [a, b, c], "quote": f"Cho hình chóp tam giác đều {ap}.{a}{b}{c}"},
            [{**_len("p_b", a, b, s), "quotes": [f"cạnh đáy {s}a"]}, {**_len("p_l", ap, a, l), "quotes": [f"cạnh bên {l}a"]}],
            [{"goal_kind": "solid_volume", "operands": {"apex": ap, "base": [a, b, c]}, "length_unit": "a"}],
            {"0": _rd(vol)}, role="high_yield_long_gap",
        ))
    # F2 cuboid volume — single-plan, low-yield continuation (large fruitless Stage-B frontier)
    for i, (x, y, z, lab) in enumerate([(6, 7, 9, ("A", "B", "C", "D")), (5, 8, 11, ("E", "F", "G", "H")), (3, 10, 13, ("K", "L", "M", "N")), (9, 9, 4, ("P", "Q", "R", "S"))]):
        a, b, c, d = lab
        cases.append(_p75(
            f"SB_F2_CUBOID_VOL_{i+1}", "SBRC_CUBOID_VOLUME", "single_plan_low_yield",
            f"Cho hình hộp chữ nhật {a}{b}{c}{d}.{a}'{b}'{c}'{d}' có {a}{b} = {x}a, {a}{d} = {y}a, {a}{a}' = {z}a.",
            {"solid_name": f"{a}{b}{c}{d}.{a}'{b}'{c}'{d}'", "solid_type": "prism", "right": True, "base_vertices": [a, b, c, d], "top_vertices": [f"{a}'", f"{b}'", f"{c}'", f"{d}'"], "quote": f"Cho hình hộp chữ nhật {a}{b}{c}{d}.{a}'{b}'{c}'{d}'"},
            [{"id": "p_shape", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": [a, b, c, d], "quotes": [f"Cho hình hộp chữ nhật {a}{b}{c}{d}.{a}'{b}'{c}'{d}'"]}, _len("p_e1", a, b, x), _len("p_e2", a, d, y), _len("p_h", a, f"{a}'", z)],
            [{"goal_kind": "solid_volume", "operands": {"base": [a, b, c, d], "top_vertices": [f"{a}'", f"{b}'", f"{c}'", f"{d}'"]}, "length_unit": "a"}],
            {"0": str(x * y * z)}, role="low_yield_single_plan",
        ))
    # F3 multi-goal cuboid (diagonal + volume + point-plane distance) — difficult multi-goal, large frontier
    for i, (x, y, z, lab) in enumerate([(2, 5, 14, ("A", "B", "C", "D")), (5, 5, 9, ("E", "F", "G", "H")), (1, 4, 8, ("K", "L", "M", "N"))]):
        a, b, c, d = lab
        dist = RD.times_rational(RD.sqrt_rational(Fraction(1, 1) / (Fraction(1, x * x) + Fraction(1, y * y) + Fraction(1, z * z))), 1)
        cases.append(_p75(
            f"SB_F3_MG_CUBOID_{i+1}", "SBRC_MULTIGOAL_CUBOID", "difficult_multi_goal",
            f"Cho hình hộp chữ nhật {a}{b}{c}{d}.{a}'{b}'{c}'{d}' có {a}{b} = {x}a, {a}{d} = {y}a, {a}{a}' = {z}a.",
            {"solid_name": f"{a}{b}{c}{d}.{a}'{b}'{c}'{d}'", "solid_type": "prism", "right": True, "base_vertices": [a, b, c, d], "top_vertices": [f"{a}'", f"{b}'", f"{c}'", f"{d}'"], "quote": f"Cho hình hộp chữ nhật {a}{b}{c}{d}.{a}'{b}'{c}'{d}'"},
            [{"id": "p_shape", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": [a, b, c, d], "quotes": [f"Cho hình hộp chữ nhật {a}{b}{c}{d}.{a}'{b}'{c}'{d}'"]}, _len("p_e1", a, b, x), _len("p_e2", a, d, y), _len("p_h", a, f"{a}'", z)],
            [
                {"goal_kind": "segment_length", "operands": {"a": a, "b": f"{c}'"}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"base": [a, b, c, d], "top_vertices": [f"{a}'", f"{b}'", f"{c}'", f"{d}'"]}, "length_unit": "a"},
                {"goal_kind": "distance_point_plane", "operands": {"point": a, "plane": [f"{a}'", b, d]}, "length_unit": "a"},
            ],
            {"0": _rd(RD.sqrt_rational(Fraction(x * x + y * y + z * z))), "1": str(x * y * z), "2": _rd(dist)}, role="multi_goal_large_frontier",
        ))
    # F4 multi-goal right-triangle pyramid (distance + dihedral + circumsphere) — P75_47-type continuation pressure
    for i, (p, q, h, lab) in enumerate([(5, 12, 9, ("S", "A", "B", "C")), (8, 6, 15, ("T", "M", "N", "P")), (7, 24, 10, ("W", "D", "E", "F"))]):
        k, e, f, g = lab
        cases.append(_p75(
            f"SB_F4_MG_RTRI_{i+1}", "SBRC_MULTIGOAL_RTRI_PYR", "difficult_multi_goal",
            f"Cho hình chóp {k}.{e}{f}{g} có đáy {e}{f}{g} vuông tại {f}, {e}{f} = {p}a, {f}{g} = {q}a, {k}{e} vuông góc ({e}{f}{g}), {k}{e} = {h}a.",
            {"solid_name": f"{k}.{e}{f}{g}", "solid_type": "pyramid", "apex": k, "base_vertices": [e, f, g], "quote": f"Cho hình chóp {k}.{e}{f}{g}"},
            [
                {"id": "p_ra", "role": "premise", "kind": "right_angle", "at": f, "points": [e, g], "quotes": [f"đáy {e}{f}{g} vuông tại {f}"]},
                _len("p_e1", e, f, p), _len("p_e2", f, g, q),
                {"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": [k, e], "points_b": [e, f, g], "quotes": [f"{k}{e} vuông góc ({e}{f}{g})"]},
                _len("p_h", k, e, h),
            ],
            [
                {"goal_kind": "distance_point_plane", "operands": {"point": e, "plane": [k, f, g]}, "length_unit": "a"},
                {"goal_kind": "angle_plane_plane", "operands": {"plane1": [k, f, g], "plane2": [e, f, g]}, "length_unit": "a"},
                {"goal_kind": "circumscribed_sphere_radius", "operands": {"solid": f"{k}.{e}{f}{g}", "base": [e, f, g]}, "length_unit": "a"},
            ],
            {
                "0": _rd(RD.times_rational(RD.sqrt_rational(Fraction(1, p * p + h * h)), p * h)),
                "1": f"cos^2={_rd(Fraction(p * p, p * p + h * h))}",
                "2": f"R^2={_rd(Fraction(p * p + q * q + h * h, 4))}",
            },
            role="multi_goal_continuation_pressure",
        ))
    # F5 deep prerequisite chains (midpoint -> centroid / orthocenter) via AGCI independent oracle
    deep = [
        BG._tri_pyr("SB_F5_DEEP_CENT_1", "deep", 37, 53, 71, 11, 7, [{"goal_kind": "distance_point_plane", "operands": {"point": "G_c", "plane": ["T", "V", "W"]}, "length_unit": "a"}], "deep", family="SBRC_DEEP", pending=[BG._pend("p1", "op.midpoint_segment", "M_1", {"a": "T", "b": "U"}), BG._pend("p2", "op.triangle_centroid", "G_c", {"a": "M_1", "b": "V", "c": "W"})]),
        BG._rect_pyr("SB_F5_DEEP_MID_2", "deep", 35, 46, 58, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "M_1", "plane": ["K", "F", "G"]}, "length_unit": "a"}], "deep", family="SBRC_DEEP", pending=[BG._pend("p1", "op.midpoint_segment", "M_1", {"a": "E", "b": "H"})]),
        BG._cf_poly("SB_F5_DEEP_ORTHO_3", "deep", "SBRC_DEEP", "deep", {"solid_name": "T.UVW", "solid_type": "pyramid", "apex": "T", "base_vertices": ["U", "V", "W"]}, {"T": [19, 31, 97], "U": [0, 0, 0], "V": [113, 0, 0], "W": [41, 89, 0]}, [{"goal_kind": "distance_point_plane", "operands": {"point": "H_o", "plane": ["T", "V", "W"]}, "length_unit": "a"}], pending=[BG._pend("p1", "op.triangle_orthocenter", "H_o", {"a": "U", "b": "V", "c": "W"})]),
    ]
    for sp in deep:
        cases.append({**CB._wrap_poly(sp, stratum_g2="deep_prerequisite", relations=["deep prerequisite chain"], visual_elements=[], necessary_deps=["prerequisite points"]), "continuation_role": "deep_prerequisite"})
    # F6 equivalent candidate branches (symmetric skew-line distances in cuboids / triangular prism)
    eq = [
        BG._rect_prism("SB_F6_SKEW_1", "equiv", 22, 28, 35, 0, 0, [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"}], "equiv", family="SBRC_EQUIV"),
        BG._rect_prism("SB_F6_SKEW_2", "equiv", 33, 33, 47, 0, 0, [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["P", "Q'"], "line2": ["S", "R'"]}, "length_unit": "a"}], "equiv", family="SBRC_EQUIV"),
        BG._tri_pyr("SB_F6_SKEW_3", "equiv", 40, 52, 65, 0, 0, [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["T", "V"], "line2": ["U", "W"]}, "length_unit": "a"}], "equiv", family="SBRC_EQUIV"),
    ]
    for sp in eq:
        cases.append({**CB._wrap_poly(sp, stratum_g2="equivalent_branches", relations=["symmetric alternatives"], visual_elements=[], necessary_deps=[]), "continuation_role": "equivalent_branches"})
    # F7 high-yield continuation (dihedral / line-plane angles with several genuinely distinct methods)
    hy = [
        BG._tri_prism("SB_F7_DIH_PRISM_1", "high_yield", 29, 41, 53, 0, 0, [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["M'", "N", "P"], "plane2": ["M", "N", "P"]}, "length_unit": "a"}], "high_yield", family="SBRC_HIGH_YIELD"),
        BG._rect_prism("SB_F7_DIH_BOX_2", "high_yield", 26, 38, 44, 0, 0, [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["P'", "Q", "S"], "plane2": ["P", "Q", "S"]}, "length_unit": "a"}], "high_yield", family="SBRC_HIGH_YIELD"),
        BG._rect_pyr("SB_F7_ANG_PYR_3", "high_yield", 47, 47, 59, 0, 0, [{"goal_kind": "angle_line_plane", "operands": {"line": ["K", "G"], "plane": ["E", "F", "G"]}, "length_unit": "a"}], "high_yield", family="SBRC_HIGH_YIELD"),
        BG._rect_pyr("SB_F7_DIST_PYR_4", "high_yield", 36, 45, 52, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}], "high_yield", family="SBRC_HIGH_YIELD"),
        BG._cf_poly("SB_F7_DIH_TRI_5", "high_yield", "SBRC_HIGH_YIELD", "high_yield", {"solid_name": "S.ABC", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C"]}, {"S": [14, 14, 61], "A": [0, 0, 0], "B": [42, 0, 0], "C": [0, 42, 0]}, [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}, "length_unit": "a"}]),
    ]
    for sp in hy:
        cases.append({**CB._wrap_poly(sp, stratum_g2="high_yield_continuation", relations=["multiple valid strategies"], visual_elements=[], necessary_deps=[]), "continuation_role": "high_yield"})
    # F8 large post-first-plan frontier (hexagonal prisms)
    for sp in (
        BG._hex_prism("SB_F8_HEX_DIH_1", "large_frontier", 31, 57, 0, 0, [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["A'", "B", "F"], "plane2": ["A", "B", "C"]}, "length_unit": "a"}], "large_frontier"),
        BG._hex_prism("SB_F8_HEX_VOL_2", "large_frontier", 27, 49, 11, 5, [{"goal_kind": "solid_volume", "operands": {"base": ["A", "B", "C", "D", "E", "F"], "top_vertices": ["A'", "B'", "C'", "D'", "E'", "F'"]}, "length_unit": "a"}], "large_frontier"),
    ):
        cases.append({**CB._wrap_poly(sp, stratum_g2="large_frontier", relations=["hexagonal prism"], visual_elements=[], necessary_deps=[]), "continuation_role": "large_frontier"})
    # F9 curved geometry (scalar formula, zero fake auxiliaries; axial construct-only)
    cases.append({**CB._wrap_tfn(
        pid="SB_F9_CYL_VOL_1", stratum_g2="curved", family="SBRC_CURVED",
        problem_text="Cho hình trụ (Q4) có tâm của hai đáy là I và J, bán kính đáy R = 11a và chiều cao IJ = 23a. Tính thể tích khối trụ (Q4).", length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "cylinder", "notation": "(Q4)", "quote": "Cho hình trụ (Q4) có tâm của hai đáy là I và J, bán kính đáy R = 11a và chiều cao IJ = 23a.", "center": "I", "apex_or_top": "J", "radius": "11a", "height": "23a"}],
        premises=[], derived_sections=[], simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình trụ (Q4) có tâm của hai đáy là I và J, bán kính đáy R = 11a và chiều cao IJ = 23a."}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối trụ (Q4)."}],
        oracle_answers={"q1": "2783πa³"}, applicability="scalar_formula_problem", expected_zero_aux=True, witness_formula="V=pi*11^2*23=2783pi",
        visual_elements=["cylinder"], required_relations=["R=11a", "h=23a"], necessary_deps=[]), "continuation_role": "curved"})
    cases.append({**CB._wrap_tfn(
        pid="SB_F9_CONE_VOL_2", stratum_g2="curved", family="SBRC_CURVED",
        problem_text="Cho hình nón (K5) đỉnh S, tâm đáy O, bán kính đáy R = 15a và chiều cao SO = 31a. Tính thể tích khối nón (K5).", length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(K5)", "quote": "Cho hình nón (K5) đỉnh S, tâm đáy O, bán kính đáy R = 15a và chiều cao SO = 31a", "center": "O", "apex_or_top": "S", "radius": "15a", "height": "31a"}],
        premises=[], derived_sections=[], simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón (K5)"}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối nón (K5)."}],
        oracle_answers={"q1": "2325πa³"}, applicability="scalar_formula_problem", expected_zero_aux=True, witness_formula="V=(1/3)*pi*15^2*31=2325pi",
        visual_elements=["cone"], required_relations=["R=15a", "h=31a"], necessary_deps=[]), "continuation_role": "curved"})
    cases.append({**CB._wrap_tfn(
        pid="SB_F9_SPH_AREA_3", stratum_g2="curved", family="SBRC_CURVED",
        problem_text="Cho mặt cầu (C7) tâm I bán kính R = 23a. Tính diện tích mặt cầu (C7).", length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "sphere", "notation": "(C7)", "quote": "Cho mặt cầu (C7) tâm I bán kính R = 23a", "center": "I", "radius": "23a"}],
        premises=[], derived_sections=[], simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho mặt cầu (C7)"}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính diện tích mặt cầu (C7)."}],
        oracle_answers={"q1": "2116πa²"}, applicability="scalar_formula_problem", expected_zero_aux=True, witness_formula="S=4*pi*23^2=2116pi",
        visual_elements=["sphere"], required_relations=["R=23a"], necessary_deps=[]), "continuation_role": "curved"})
    cases.append({**CB._wrap_tfn(
        pid="SB_F9_CONE_AXIAL_4", stratum_g2="curved", family="SBRC_CURVED",
        problem_text="Cho hình nón (K6) có bán kính đáy bằng 13a và chiều cao bằng 29a. Mặt phẳng (P) qua trục của hình nón cắt hình nón theo một tam giác.", length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(K6)", "quote": "Cho hình nón (K6) có bán kính đáy bằng 13a và chiều cao bằng 29a.", "radius": "13a", "height": "29a"}],
        premises=[], derived_sections=[{"section_id": "td", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "axial_section", "section_shape": "polygon", "quote": "Mặt phẳng (P) qua trục của hình nón cắt hình nón theo một tam giác."}],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón (K6) có bán kính đáy bằng 13a và chiều cao bằng 29a."}, {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": "Mặt phẳng (P) qua trục của hình nón cắt hình nón theo một tam giác."}],
        math_goals=[], oracle_answers={}, applicability="geometric_construction_problem", witness_formula="cone axial -> ISOSCELES_TRIANGLE_THROUGH_APEX",
        visual_elements=["cone", "axial triangle"], required_relations=["(P) contains axis"], necessary_deps=["axial plane"], expected_construct_section_type="ISOSCELES_TRIANGLE_THROUGH_APEX"), "continuation_role": "curved"})
    # F10 invalid / unsupported (certified refusals + public C1-C5 fail-closed)
    negs = [
        CB._cf_neg_spec("SB_F10_NEG_DEGEN_1", "invalid", "SBRC_NEG", {"solid_name": "S.ABCD", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C", "D"]}, {"S": [0, 0, 9], "A": [0, 0, 0], "B": [7, 0, 0], "C": [0, 7, 0], "D": [3, 0, 0]}, [{"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": "S", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}], problem_text="Cho hình chóp suy biến S.ABCD có A, B, D thẳng hàng."),
        CB._cf_neg_spec("SB_F10_NEG_NONCYC_2", "invalid", "SBRC_NEG", {"solid_name": "S.ABCD", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C", "D"]}, {"S": [0, 0, 11], "A": [0, 0, 0], "B": [5, 0, 0], "C": [5, 5, 0], "D": [0, 13, 0]}, [{"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": "S", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}], problem_text="Cho hình chóp S.ABCD có đáy không nội tiếp đường tròn."),
        CB._cf_neg_spec("SB_F10_NEG_FLAT_3", "invalid", "SBRC_NEG", {"solid_name": "S.ABC", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C"]}, {"S": [2, 1, 0], "A": [0, 0, 0], "B": [9, 0, 0], "C": [0, 9, 0]}, [{"goal_kind": "inscribed_sphere_radius", "operands": {"apex": "S", "base": ["A", "B", "C"]}, "length_unit": "a"}], problem_text="Cho tứ diện suy biến S nằm trong mặt (ABC)."),
    ]
    for sp in negs:
        cases.append({**CB._wrap_poly(sp, stratum_g2="invalid_unsupported", relations=["invalid"], visual_elements=[], necessary_deps=[], applicability="certified_invalid_refusal"), "continuation_role": "invalid"})
    cases.append({**CB._wrap_tfn(
        pid="SB_F10_NEG_C1_4", stratum_g2="invalid_unsupported", family="SBRC_NEG_C1",
        problem_text="Cho một khối trụ chưa đặt tên có bán kính đáy r = 6 và chiều cao h = 17. Tính thể tích khối trụ.", length_unit="1",
        solids=[{"solid_id": "s1", "solid_type": "cylinder", "notation": "()", "quote": "Cho một khối trụ chưa đặt tên có bán kính đáy r = 6 và chiều cao h = 17", "radius": "6", "height": "17"}],
        premises=[], derived_sections=[], simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho một khối trụ chưa đặt tên"}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối trụ."}],
        oracle_answers={}, applicability="contract_refusal_negative", witness_formula="C1 refused", visual_elements=[], required_relations=["WAITING_C1"], necessary_deps=[],
        expected_positive=False, expected_bridge_refusal=True, contract_status=CB.WAITING_SHARED_CONTRACT), "continuation_role": "invalid"})
    cases.append({**CB._wrap_tfn(
        pid="SB_F10_NEG_C2_5", stratum_g2="invalid_unsupported", family="SBRC_NEG_C2",
        problem_text="Cho hình nón cụt có bán kính hai đáy lần lượt bằng 4 và 11, chiều cao bằng 24. Tính thể tích khối nón cụt.", length_unit="1",
        solids=[{"solid_id": "s1", "solid_type": "cone_frustum", "notation": "()", "quote": "Cho hình nón cụt có bán kính hai đáy lần lượt bằng 4 và 11, chiều cao bằng 24"}],
        premises=[], derived_sections=[], simulation_goals=[],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối nón cụt."}],
        oracle_answers={}, applicability="contract_refusal_negative", witness_formula="C2 refused", visual_elements=[], required_relations=["WAITING_C2"], necessary_deps=[],
        expected_positive=False, expected_bridge_refusal=True, contract_status=CB.WAITING_SHARED_CONTRACT), "continuation_role": "invalid"})
    cases.append({**CB._wrap_tfn(
        pid="SB_F10_NEG_C3_6", stratum_g2="invalid_unsupported", family="SBRC_NEG_C3",
        problem_text="Cho hình nón (K9) đỉnh S, tâm đáy O, bán kính đáy R = 9 và góc ở đỉnh bằng 50°. Tính diện tích xung quanh.", length_unit="1",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(K9)", "quote": "Cho hình nón (K9) đỉnh S, tâm đáy O, bán kính đáy R = 9", "center": "O", "apex_or_top": "S", "radius": "9"}],
        premises=[], derived_sections=[], simulation_goals=[],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "lateral_area", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính diện tích xung quanh."}],
        oracle_answers={}, applicability="contract_refusal_negative", witness_formula="C3 refused", visual_elements=[], required_relations=["WAITING_C3"], necessary_deps=[],
        expected_positive=False, expected_bridge_refusal=True, contract_status=CB.WAITING_SHARED_CONTRACT), "continuation_role": "invalid"})
    return cases


def main() -> int:
    CB = _cicesq_builder()
    cases = build_cases(CB)
    hist, sources = CB._collect_all_10_historical_index()
    # add CICESQ Fresh-64 (exposed historical) signatures
    f64 = json.loads((C.CICESQ_DIR / "inputs/fresh_educational_simulation_corpus.json").read_text(encoding="utf-8"))
    ex_sigs, nm_sigs, ids, texts = set(hist["exact_sigs"]), set(hist["norm_sigs"]), set(hist["ids"]), set(hist["texts"])
    for c in f64["cases"]:
        ids.add(c["problem_id"])
        texts.add(str(c.get("problem_text") or ""))
        if c.get("_geom_sig"):
            ex_sigs.add(c["_geom_sig"])
        if c.get("_norm_sig"):
            nm_sigs.add(c["_norm_sig"])
    # add the 185 development workload signatures computed the same way
    wl185, _ = C.load_cicesq_workloads()
    for it in wl185:
        es, ns = CB._canon_geom_sigs(it["frame"], tuple(it["goal_specs"]))
        ex_sigs.add(es)
        nm_sigs.add(ns)
        ids.add(it["case_id"])
        texts.add(str(it.get("problem_text") or ""))
    overlap = Counter()
    offenders: list[tuple[str, str]] = []
    seen = set()
    for c in cases:
        pid = c["problem_id"]
        if c.get("spec_kind") == "p75_style":
            fr, gs = hydrate_p75(c)
            assert not getattr(fr, "error_code", None), f"{pid}: frame error {fr.error_code}"
            es, ns = CB._canon_geom_sigs(fr, gs)
            c["_geom_sig"], c["_norm_sig"] = es, ns
        elif c.get("spec_kind") == "typed_fact_next_v2":
            es = ns = ""
        else:
            es, ns = c.get("_geom_sig") or "", c.get("_norm_sig") or ""
        for kind, hit in (("case_id", pid in ids or pid in seen), ("original_text", c.get("problem_text") in texts), ("exact_geom_sig", bool(es) and es in ex_sigs), ("norm_geom_sig", bool(ns) and ns in nm_sigs)):
            if hit:
                overlap[kind] += 1
                offenders.append((pid, kind))
        seen.add(pid)
    assert sum(overlap.values()) == 0, f"Overlap detected: {dict(overlap)} {offenders}"
    roles = Counter(c["continuation_role"] for c in cases)
    doc = {
        "schema_version": "sbrc-fresh-continuation-corpus/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "zero_planner_calls_during_build": True,
        "total_cases": len(cases),
        "positive_cases": sum(1 for c in cases if c.get("is_positive")),
        "negative_cases": sum(1 for c in cases if not c.get("is_positive")),
        "continuation_roles": dict(sorted(roles.items())),
        "zero_overlap_audit": {"checked_sources": [*sources, "cicesq_fresh64", "cicesq_dev185"], "overlap_counts": {k: overlap.get(k, 0) for k in ("case_id", "original_text", "exact_geom_sig", "norm_geom_sig")}, "all_zero_overlap": True},
        "cases": cases,
    }
    C.assert_zero_paths(doc, OUT.name)
    if "--dry-run" in sys.argv:
        print(f"DRY RUN OK | n={len(cases)} pos={doc['positive_cases']} neg={doc['negative_cases']} roles={dict(roles)}")
        return 0
    lock_path = C.RUN_DIR / "manifests/SBRC_CANDIDATE_LOCK.json"
    assert lock_path.is_file(), "Candidate lock must be committed before the fresh corpus is generated"
    doc["generated_after_lock_sha256"] = C.sha256_file(lock_path)
    raw = (json.dumps(doc, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(raw)
    sha = hashlib.sha256(raw).hexdigest()
    C.write_json(MANIFEST, {k: v for k, v in doc.items() if k != "cases"} | {"corpus_rel_path": "inputs/fresh_continuation_corpus.json", "corpus_sha256": sha, "case_ids": [c["problem_id"] for c in cases]})
    print(f"FRESH CONTINUATION CORPUS | n={len(cases)} pos={doc['positive_cases']} neg={doc['negative_cases']} roles={dict(roles)} sha={sha[:16]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
