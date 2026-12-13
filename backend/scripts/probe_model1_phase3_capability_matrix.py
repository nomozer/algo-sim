# -*- coding: utf-8 -*-
"""Three-layer Geometry & Semantic Capability Matrix probe for Model 1 Phase 3.

Probes every capability across:
1. SS1 Extraction (Routed `route_text_input_local_slm` + Isolated `run_local_slm_extraction`)
2. Contract + Exact Kernel (`run_typed_fact_next_v2_route` with `AXO_DYNAMIC_CONSTRUCTION_MODE=off`)
3. SS2 Dynamic Construction (`run_typed_fact_next_v2_route` with `AXO_DYNAMIC_CONSTRUCTION_MODE=experimental`)

All runtime probes use offline local env (`ALGOSIM_DISABLE_DOTENV=1`, `ALLOW_LIVE_AI=0`, `GEMINI_API_KEY=""`).
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sys
from typing import Any

os.environ.setdefault("ALGOSIM_DISABLE_DOTENV", "1")
os.environ.setdefault("ALLOW_LIVE_AI", "0")
os.environ.setdefault("GEMINI_API_KEY", "")

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai import adaptive_input_router as AIR  # noqa: E402
from app.ai import adapter4_route as A4  # noqa: E402
from app.ai import hybrid_offline as HO  # noqa: E402
from app.ai import local_slm_runtime as LSR  # noqa: E402
from app.ai.local_geometry_parser import clear_local_geometry_parser_cache  # noqa: E402
from app.ai.local_slm_extractor import (  # noqa: E402
    V9_CLOSURE_MODE,
    clear_grammar_cache,
    run_local_slm_extraction,
)


def _v2_payload(
    *,
    problem_text: str,
    solids: list[dict[str, Any]],
    premises: list[dict[str, Any]] | None = None,
    relations: list[dict[str, Any]] | None = None,
    described_points: list[dict[str, Any]] | None = None,
    derived_sections: list[dict[str, Any]] | None = None,
    simulation_goals: list[dict[str, Any]] | None = None,
    math_goals: list[dict[str, Any]] | None = None,
    length_unit: str = "a",
) -> dict[str, Any]:
    return {
        "schema_version": "typed-fact-next/2",
        "problem_text": problem_text,
        "length_unit": length_unit,
        "solids": solids,
        "premises": premises or [],
        "relations": relations or [],
        "described_points": described_points or [],
        "derived_sections": derived_sections or [],
        "simulation_goals": simulation_goals or [
            {
                "goal_id": "sg1",
                "kind": "construct_object",
                "target_solid_id": solids[0]["solid_id"],
                "quote": solids[0]["quote"],
            }
        ],
        "math_goals": math_goals or [],
        "unresolved": [],
    }


def _solid(
    solid_id: str,
    solid_type: str,
    notation: str,
    quote: str,
    **extra: Any,
) -> dict[str, Any]:
    out = {"solid_id": solid_id, "solid_type": solid_type, "notation": notation, "quote": quote}
    out.update({k: v for k, v in extra.items() if v is not None})
    return out


def build_capability_probes() -> list[dict[str, Any]]:
    probes: list[dict[str, Any]] = []

    def add(
        cap_id: str,
        group: str,
        capability: str,
        problem_text: str,
        oracle_payload: dict[str, Any] | None,
        *,
        expected_outcome: str = "SERVED",
        note: str = "",
    ) -> None:
        probes.append({
            "cap_id": cap_id,
            "group": group,
            "capability": capability,
            "problem_text": problem_text,
            "oracle_payload": oracle_payload,
            "expected_outcome": expected_outcome,
            "note": note,
        })

    # ── 1. Entities ────────────────────────────────────────────────────────────────────────────
    t_pyr = "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a, SA vuông góc với (ABC) và SA = 2a. Tính thể tích khối chóp S.ABC."
    add(
        "ENT_PYRAMID",
        "entity",
        "General pyramid S.ABC / S.ABCD",
        t_pyr,
        _v2_payload(
            problem_text=t_pyr,
            solids=[_solid("S_ABC", "pyramid", "S.ABC", "Cho hình chóp S.ABC")],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C"], "side": "a"}, "quote": "đáy ABC là tam giác đều cạnh a", "solid_id": "S_ABC"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": "SA vuông góc với (ABC)", "solid_id": "S_ABC"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "SA = 2a", "solid_id": "S_ABC"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "S_ABC"}, "solid_id": "S_ABC", "quote": "Tính thể tích khối chóp S.ABC."}],
        ),
    )

    t_reg_pyr = "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 2a và cạnh bên bằng 3a. Tính thể tích khối chóp S.ABCD."
    add(
        "ENT_REGULAR_PYRAMID",
        "entity",
        "Regular pyramid (tam giác đều / tứ giác đều)",
        t_reg_pyr,
        _v2_payload(
            problem_text=t_reg_pyr,
            solids=[_solid("S_ABCD", "pyramid", "S.ABCD", "Cho hình chóp tứ giác đều S.ABCD")],
            premises=[
                {"kind": "regular_pyramid", "args": {"apex": "S", "base": ["A", "B", "C", "D"]}, "quote": "hình chóp tứ giác đều S.ABCD", "solid_id": "S_ABCD"},
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "2a"}, "quote": "hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 2a", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "3a"}, "quote": "cạnh bên bằng 3a", "solid_id": "S_ABCD"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "S_ABCD"}, "solid_id": "S_ABCD", "quote": "Tính thể tích khối chóp S.ABCD."}],
        ),
    )

    t_tet = "Cho tứ diện đều ABCD cạnh 6. Tính thể tích khối tứ diện ABCD."
    add(
        "ENT_TETRAHEDRON",
        "entity",
        "General & regular tetrahedron",
        t_tet,
        _v2_payload(
            problem_text=t_tet,
            length_unit="1",
            solids=[_solid("A_BCD", "pyramid", "A.BCD", "Cho tứ diện đều ABCD")],
            premises=[
                {"kind": "regular_pyramid", "args": {"apex": "A", "base": ["B", "C", "D"]}, "quote": "tứ diện đều ABCD", "solid_id": "A_BCD"},
                {"kind": "regular_polygon", "args": {"vertices": ["B", "C", "D"], "side": "6"}, "quote": "tứ diện đều ABCD cạnh 6", "solid_id": "A_BCD"},
                {"kind": "segment_length", "args": {"segment": ["A", "B"], "value": "6"}, "quote": "tứ diện đều ABCD cạnh 6", "solid_id": "A_BCD"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "A_BCD"}, "solid_id": "A_BCD", "quote": "Tính thể tích khối tứ diện ABCD."}],
        ),
    )

    t_rprism = "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác vuông tại A, AB = a, AC = 2a, AA' = 3a. Tính thể tích khối lăng trụ ABC.A'B'C'."
    add(
        "ENT_RIGHT_PRISM",
        "entity",
        "Right / regular prism",
        t_rprism,
        _v2_payload(
            problem_text=t_rprism,
            solids=[_solid("P", "prism", "ABC.A'B'C'", "Cho hình lăng trụ đứng ABC.A'B'C'")],
            premises=[
                {"kind": "right_prism", "args": {"base": ["A", "B", "C"], "top": ["A'", "B'", "C'"]}, "quote": "hình lăng trụ đứng ABC.A'B'C'", "solid_id": "P"},
                {"kind": "right_angle", "args": {"vertex": "A", "rays": ["B", "C"]}, "quote": "đáy ABC là tam giác vuông tại A", "solid_id": "P"},
                {"kind": "segment_length", "args": {"segment": ["A", "B"], "value": "a"}, "quote": "AB = a", "solid_id": "P"},
                {"kind": "segment_length", "args": {"segment": ["A", "C"], "value": "2a"}, "quote": "AC = 2a", "solid_id": "P"},
                {"kind": "segment_length", "args": {"segment": ["A", "A'"], "value": "3a"}, "quote": "AA' = 3a", "solid_id": "P"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối lăng trụ ABC.A'B'C'."}],
        ),
    )

    t_oprism = "Cho hình lăng trụ ABC.A'B'C' có đáy ABC là tam giác đều cạnh 2a. Hình chiếu vuông góc của A' lên mặt phẳng (ABC) là trung điểm H của AB, biết AA' = 2a. Tính thể tích khối lăng trụ ABC.A'B'C'."
    add(
        "ENT_OBLIQUE_PRISM",
        "entity",
        "Oblique prism",
        t_oprism,
        _v2_payload(
            problem_text=t_oprism,
            solids=[_solid("P", "prism", "ABC.A'B'C'", "Cho hình lăng trụ ABC.A'B'C'")],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C"], "side": "2a"}, "quote": "đáy ABC là tam giác đều cạnh 2a", "solid_id": "P"},
                {"kind": "midpoint", "args": {"point": "H", "segment": ["A", "B"]}, "quote": "trung điểm H của AB", "solid_id": "P"},
                {"kind": "orthogonal_projection", "args": {"point": "A'", "image": "H", "plane": ["A", "B", "C"]}, "quote": "Hình chiếu vuông góc của A' lên mặt phẳng (ABC) là trung điểm H của AB", "solid_id": "P"},
                {"kind": "segment_length", "args": {"segment": ["A", "A'"], "value": "2a"}, "quote": "AA' = 2a", "solid_id": "P"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối lăng trụ ABC.A'B'C'."}],
        ),
    )

    t_cube = "Cho hình lập phương ABCD.A'B'C'D' cạnh 2a. Tính thể tích khối lập phương ABCD.A'B'C'D'."
    add(
        "ENT_CUBE",
        "entity",
        "Cube (hình lập phương)",
        t_cube,
        _v2_payload(
            problem_text=t_cube,
            solids=[_solid("C", "prism", "ABCD.A'B'C'D'", "Cho hình lập phương ABCD.A'B'C'D'")],
            premises=[
                {"kind": "right_prism", "args": {"base": ["A", "B", "C", "D"], "top": ["A'", "B'", "C'", "D'"]}, "quote": "hình lập phương ABCD.A'B'C'D'", "solid_id": "C"},
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "2a"}, "quote": "hình lập phương ABCD.A'B'C'D' cạnh 2a", "solid_id": "C"},
                {"kind": "segment_length", "args": {"segment": ["A", "A'"], "value": "2a"}, "quote": "hình lập phương ABCD.A'B'C'D' cạnh 2a", "solid_id": "C"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "C"}, "solid_id": "C", "quote": "Tính thể tích khối lập phương ABCD.A'B'C'D'."}],
        ),
    )

    t_box = "Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 2a, AD = 3a và AA' = 4a. Tính thể tích khối hộp chữ nhật ABCD.A'B'C'D'."
    add(
        "ENT_RECT_BOX",
        "entity",
        "Rectangular box (hình hộp chữ nhật)",
        t_box,
        _v2_payload(
            problem_text=t_box,
            solids=[_solid("B", "prism", "ABCD.A'B'C'D'", "Cho hình hộp chữ nhật ABCD.A'B'C'D'")],
            premises=[
                {"kind": "right_prism", "args": {"base": ["A", "B", "C", "D"], "top": ["A'", "B'", "C'", "D'"]}, "quote": "hình hộp chữ nhật ABCD.A'B'C'D'", "solid_id": "B"},
                {"kind": "rectangle", "args": {"vertices": ["A", "B", "C", "D"]}, "quote": "hình hộp chữ nhật ABCD.A'B'C'D'", "solid_id": "B"},
                {"kind": "segment_length", "args": {"segment": ["A", "B"], "value": "2a"}, "quote": "AB = 2a", "solid_id": "B"},
                {"kind": "segment_length", "args": {"segment": ["A", "D"], "value": "3a"}, "quote": "AD = 3a", "solid_id": "B"},
                {"kind": "segment_length", "args": {"segment": ["A", "A'"], "value": "4a"}, "quote": "AA' = 4a", "solid_id": "B"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "B"}, "solid_id": "B", "quote": "Tính thể tích khối hộp chữ nhật ABCD.A'B'C'D'."}],
        ),
    )

    t_cyl_named = "Cho hình trụ (T) có tâm của hai đáy là O và O', bán kính đáy bằng 3a và chiều cao bằng 4a. Tính thể tích khối trụ (T)."
    add(
        "ENT_CYLINDER_NAMED",
        "entity",
        "Cylinder (named (T) / OO')",
        t_cyl_named,
        _v2_payload(
            problem_text=t_cyl_named,
            solids=[_solid("T", "cylinder", "(T)", "Cho hình trụ (T) có tâm của hai đáy là O và O', bán kính đáy bằng 3a và chiều cao bằng 4a.", center="O", apex_or_top="O'", radius="3a", height="4a")],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "T"}, "solid_id": "T", "quote": "Tính thể tích khối trụ (T)."}],
        ),
    )

    t_cyl_unnamed = "Cho hình trụ có bán kính đáy R = 3 và chiều cao h = 4. Tính thể tích khối trụ."
    add(
        "ENT_CYLINDER_UNNAMED",
        "entity",
        "Cylinder (unnamed standalone)",
        t_cyl_unnamed,
        _v2_payload(
            problem_text=t_cyl_unnamed,
            length_unit="1",
            solids=[_solid("T", "cylinder", "()", "Cho hình trụ có bán kính đáy R = 3 và chiều cao h = 4.", radius="3", height="4")],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "T"}, "solid_id": "T", "quote": "Tính thể tích khối trụ."}],
        ),
    )

    t_cone_named = "Cho hình nón (N) đỉnh S tâm đáy O, bán kính đáy bằng 3 và chiều cao SO = 4. Tính diện tích xung quanh hình nón (N)."
    add(
        "ENT_CONE_NAMED",
        "entity",
        "Cone (named (N) / đỉnh S tâm O)",
        t_cone_named,
        _v2_payload(
            problem_text=t_cone_named,
            length_unit="1",
            solids=[_solid("N", "cone", "(N)", "Cho hình nón (N) đỉnh S tâm đáy O, bán kính đáy bằng 3 và chiều cao SO = 4.", center="O", apex_or_top="S", radius="3", height="4")],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "lateral_area", "target": {"solid": "(N)"}, "solid_id": "N", "quote": "Tính diện tích xung quanh hình nón (N)."}],
        ),
    )

    t_cone_unnamed = "Cho hình nón có bán kính đáy r = 3 và chiều cao h = 4. Tính thể tích khối nón."
    add(
        "ENT_CONE_UNNAMED",
        "entity",
        "Cone (unnamed standalone)",
        t_cone_unnamed,
        _v2_payload(
            problem_text=t_cone_unnamed,
            length_unit="1",
            solids=[_solid("N", "cone", "()", "Cho hình nón có bán kính đáy r = 3 và chiều cao h = 4.", radius="3", height="4")],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "N"}, "solid_id": "N", "quote": "Tính thể tích khối nón."}],
        ),
    )

    t_sph_named = "Cho mặt cầu (S) tâm O bán kính R = 3a. Tính diện tích mặt cầu (S) và thể tích khối cầu (S)."
    add(
        "ENT_SPHERE_NAMED",
        "entity",
        "Sphere (named (S) / tâm O)",
        t_sph_named,
        _v2_payload(
            problem_text=t_sph_named,
            solids=[_solid("S_sph", "sphere", "(S)", "Cho mặt cầu (S) tâm O bán kính R = 3a.", center="O", radius="3a")],
            math_goals=[
                {"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"solid": "(S)"}, "solid_id": "S_sph", "quote": "Tính diện tích mặt cầu (S)"},
                {"goal_id": "q2", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "S_sph"}, "solid_id": "S_sph", "quote": "thể tích khối cầu (S)."},
            ],
        ),
    )

    t_sph_unnamed = "Cho mặt cầu có bán kính R = 5. Tính thể tích khối cầu đó."
    add(
        "ENT_SPHERE_UNNAMED",
        "entity",
        "Sphere (unnamed standalone)",
        t_sph_unnamed,
        _v2_payload(
            problem_text=t_sph_unnamed,
            length_unit="1",
            solids=[_solid("S_sph", "sphere", "()", "Cho mặt cầu có bán kính R = 5.", radius="5")],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "S_sph"}, "solid_id": "S_sph", "quote": "Tính thể tích khối cầu đó."}],
        ),
    )

    t_cfrust = "Cho hình nón cụt có bán kính hai đáy lần lượt bằng 2 và 5, chiều cao bằng 4. Tính thể tích khối nón cụt."
    add(
        "ENT_CONE_FRUSTUM",
        "entity",
        "Standalone cone frustum (hình nón cụt)",
        t_cfrust,
        _v2_payload(
            problem_text=t_cfrust,
            length_unit="1",
            solids=[_solid("CF", "cone_frustum", "()", "Cho hình nón cụt có bán kính hai đáy lần lượt bằng 2 và 5, chiều cao bằng 4.", height="4")],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "CF"}, "solid_id": "CF", "quote": "Tính thể tích khối nón cụt."}],
        ),
        expected_outcome="REFUSED",
    )

    t_pfrust = "Cho hình chóp cụt tứ giác đều ABCD.A'B'C'D' có cạnh đáy lớn bằng 4a, cạnh đáy nhỏ bằng 2a và chiều cao bằng 3a. Tính thể tích khối chóp cụt."
    add(
        "ENT_PYRAMID_FRUSTUM",
        "entity",
        "Pyramid frustum (hình chóp cụt)",
        t_pfrust,
        None,
        expected_outcome="REFUSED",
        note="No SolidSpec solid_type for pyramid_frustum in TypedFactNext /2.",
    )

    t_hc_sph = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = a√3, SA vuông góc với đáy (ABC) và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC."
    add(
        "ENT_HOSTED_CIRCUM_SPHERE",
        "entity",
        "Hosted circumscribed sphere",
        t_hc_sph,
        _v2_payload(
            problem_text=t_hc_sph,
            solids=[
                _solid("P", "pyramid", "S.ABC", "Cho hình chóp S.ABC"),
                _solid("SPH", "sphere", "()", "Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC", circumscribes="P"),
            ],
            premises=[
                {"kind": "right_angle", "args": {"vertex": "B", "rays": ["A", "C"]}, "quote": "S.ABC có đáy ABC là tam giác vuông tại B", "solid_id": "P"},
                {"kind": "segment_length", "args": {"segment": ["A", "B"], "value": "a"}, "quote": "AB = a", "solid_id": "P"},
                {"kind": "segment_length", "args": {"segment": ["B", "C"], "value": "a√3"}, "quote": "BC = a√3", "solid_id": "P"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": "SA vuông góc với đáy", "solid_id": "P"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "SA = 2a", "solid_id": "P"},
            ],
            relations=[],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "P", "quote": "Cho hình chóp S.ABC"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"solid": "()"}, "solid_id": "SPH", "quote": "Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC"}],
        ),
    )

    t_hi_sph = "Cho hình lập phương ABCD.A'B'C'D' cạnh 2a. Tính bán kính mặt cầu nội tiếp hình lập phương ABCD.A'B'C'D'."
    add(
        "ENT_HOSTED_INSCRIBED_SPHERE",
        "entity",
        "Hosted inscribed sphere (polyhedron)",
        t_hi_sph,
        _v2_payload(
            problem_text=t_hi_sph,
            solids=[
                _solid("P", "prism", "ABCD.A'B'C'D'", "Cho hình lập phương ABCD.A'B'C'D'"),
                _solid("SPH", "sphere", "()", "Tính bán kính mặt cầu nội tiếp hình lập phương ABCD.A'B'C'D'.", inscribed_in="P"),
            ],
            premises=[
                {"kind": "right_prism", "args": {"base": ["A", "B", "C", "D"], "top": ["A'", "B'", "C'", "D'"]}, "quote": "hình lập phương ABCD.A'B'C'D'", "solid_id": "P"},
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "2a"}, "quote": "hình lập phương ABCD.A'B'C'D' cạnh 2a", "solid_id": "P"},
                {"kind": "segment_length", "args": {"segment": ["A", "A'"], "value": "2a"}, "quote": "hình lập phương ABCD.A'B'C'D' cạnh 2a", "solid_id": "P"},
            ],
            relations=[],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "P", "quote": "Cho hình lập phương ABCD.A'B'C'D'"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"solid": "()"}, "solid_id": "SPH", "quote": "Tính bán kính mặt cầu nội tiếp hình lập phương ABCD.A'B'C'D'."}],
        ),
    )

    t_multi_s = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. Tính thể tích khối chóp S.ABC."
    add(
        "ENT_MULTI_SOLID",
        "entity",
        "Derived sub-solid sharing host vertices",
        t_multi_s,
        _v2_payload(
            problem_text=t_multi_s,
            solids=[
                _solid("P1", "pyramid", "S.ABCD", "Cho hình chóp S.ABCD"),
                _solid("P2", "pyramid", "S.ABC", "khối chóp S.ABC."),
            ],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "2a"}, "quote": "đáy ABCD là hình vuông cạnh 2a", "solid_id": "P1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "P1"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "SA = 2a", "solid_id": "P1"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P2"}, "solid_id": "P2", "quote": "Tính thể tích khối chóp S.ABC."}],
        ),
    )

    # ── 2. Base shapes ─────────────────────────────────────────────────────────────────────────
    t_trap = "Cho hình chóp S.ABCD có đáy ABCD là hình thang vuông tại A và D với đáy lớn AB = 2a, đáy nhỏ DC = a, AD = a. Cạnh SA vuông góc với đáy và SA = a√2. Tính thể tích khối chóp S.ABCD."
    add(
        "BASE_RIGHT_TRAPEZOID",
        "base_shape",
        "Right / isosceles / general trapezoid base",
        t_trap,
        _v2_payload(
            problem_text=t_trap,
            solids=[_solid("S_ABCD", "pyramid", "S.ABCD", "Cho hình chóp S.ABCD")],
            premises=[
                {"kind": "right_angle", "args": {"vertex": "A", "rays": ["D", "B"]}, "quote": "đáy ABCD là hình thang vuông tại A và D", "solid_id": "S_ABCD"},
                {"kind": "right_angle", "args": {"vertex": "D", "rays": ["A", "C"]}, "quote": "đáy ABCD là hình thang vuông tại A và D", "solid_id": "S_ABCD"},
                {"kind": "trapezoid", "args": {"vertices": ["A", "B", "C", "D"], "base_a": ["A", "B"], "base_b": ["D", "C"]}, "quote": "đáy ABCD là hình thang vuông tại A và D với đáy lớn AB = 2a, đáy nhỏ DC = a", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["A", "B"], "value": "2a"}, "quote": "AB = 2a", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["D", "C"], "value": "a"}, "quote": "DC = a", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["A", "D"], "value": "a"}, "quote": "AD = a", "solid_id": "S_ABCD"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với đáy", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "a√2"}, "quote": "SA = a√2", "solid_id": "S_ABCD"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "S_ABCD"}, "solid_id": "S_ABCD", "quote": "Tính thể tích khối chóp S.ABCD."}],
        ),
    )

    t_rhom = "Cho hình chóp S.ABCD có đáy ABCD là hình thoi cạnh 2a, ∠BAD = 60°, SA vuông góc với (ABCD) và SA = 2a√3. Tính góc giữa đường thẳng SC và mặt phẳng (ABCD)."
    add(
        "BASE_RHOMBUS",
        "base_shape",
        "Rhombus & parallelogram base",
        t_rhom,
        _v2_payload(
            problem_text=t_rhom,
            solids=[_solid("S_ABCD", "pyramid", "S.ABCD", "Cho hình chóp S.ABCD")],
            premises=[
                {"kind": "rhombus", "args": {"vertices": ["A", "B", "C", "D"], "side": "2a"}, "quote": "đáy ABCD là hình thoi cạnh 2a", "solid_id": "S_ABCD"},
                {"kind": "vertex_angle", "args": {"vertex": "A", "rays": ["B", "D"], "value": "60", "unit": "deg"}, "quote": "∠BAD = 60°", "solid_id": "S_ABCD"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a√3"}, "quote": "SA = 2a√3", "solid_id": "S_ABCD"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "angle", "target": {"line": ["S", "C"], "plane": ["A", "B", "C", "D"]}, "solid_id": "S_ABCD", "quote": "Tính góc giữa đường thẳng SC và mặt phẳng (ABCD)."}],
        ),
    )

    t_para = "Cho hình chóp S.ABCD có đáy ABCD là hình bình hành với AB = 2a, AD = a, ∠BAD = 60°, SA vuông góc với (ABCD) và SA = 2a. Tính thể tích khối chóp S.ABCD."
    add(
        "BASE_PARALLELOGRAM",
        "base_shape",
        "Parallelogram base",
        t_para,
        _v2_payload(
            problem_text=t_para,
            solids=[_solid("S_ABCD", "pyramid", "S.ABCD", "Cho hình chóp S.ABCD")],
            premises=[
                {"kind": "parallelogram", "args": {"vertices": ["A", "B", "C", "D"]}, "quote": "đáy ABCD là hình bình hành", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["A", "B"], "value": "2a"}, "quote": "AB = 2a", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["A", "D"], "value": "a"}, "quote": "AD = a", "solid_id": "S_ABCD"},
                {"kind": "vertex_angle", "args": {"vertex": "A", "rays": ["B", "D"], "value": "60", "unit": "deg"}, "quote": "∠BAD = 60°", "solid_id": "S_ABCD"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "SA = 2a", "solid_id": "S_ABCD"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "S_ABCD"}, "solid_id": "S_ABCD", "quote": "Tính thể tích khối chóp S.ABCD."}],
        ),
    )

    t_itrap = "Cho hình chóp S.ABCD có đáy ABCD là hình thang cân có hai đáy AB và CD, AB = 2a, CD = a, AD = a, SA vuông góc với (ABCD) và SA = 2a. Tính thể tích khối chóp S.ABCD."
    add(
        "BASE_ISOSCELES_TRAPEZOID",
        "base_shape",
        "Isosceles trapezoid base",
        t_itrap,
        _v2_payload(
            problem_text=t_itrap,
            solids=[_solid("S_ABCD", "pyramid", "S.ABCD", "Cho hình chóp S.ABCD")],
            premises=[
                {"kind": "isosceles_trapezoid", "args": {"vertices": ["A", "B", "C", "D"], "base_a": ["A", "B"], "base_b": ["C", "D"]}, "quote": "đáy ABCD là hình thang cân có hai đáy AB và CD", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["A", "B"], "value": "2a"}, "quote": "AB = 2a", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["C", "D"], "value": "a"}, "quote": "CD = a", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["A", "D"], "value": "a"}, "quote": "AD = a", "solid_id": "S_ABCD"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "SA = 2a", "solid_id": "S_ABCD"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "S_ABCD"}, "solid_id": "S_ABCD", "quote": "Tính thể tích khối chóp S.ABCD."}],
        ),
    )

    # ── 3. Quantities ──────────────────────────────────────────────────────────────────────────
    t_dih = "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, SA vuông góc với (ABC), góc nhị diện [S, BC, A] bằng 60°. Tính thể tích khối chóp S.ABC."
    add(
        "QTY_DIHEDRAL",
        "quantity",
        "Dihedral angle [P, XY, Q]",
        t_dih,
        _v2_payload(
            problem_text=t_dih,
            solids=[_solid("S_ABC", "pyramid", "S.ABC", "Cho hình chóp S.ABC")],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C"], "side": "2a"}, "quote": "đáy ABC là tam giác đều cạnh 2a", "solid_id": "S_ABC"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": "SA vuông góc với (ABC)", "solid_id": "S_ABC"},
                {"kind": "dihedral_angle", "args": {"point_a": "S", "edge": ["B", "C"], "point_b": "A", "value": "60", "unit": "deg"}, "quote": "góc nhị diện [S, BC, A] bằng 60°", "solid_id": "S_ABC"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "S_ABC"}, "solid_id": "S_ABC", "quote": "Tính thể tích khối chóp S.ABC."}],
        ),
    )

    t_farea = "Cho hình lăng trụ đứng ABCD.A'B'C'D' có đáy ABCD là hình vuông với diện tích đáy bằng 9a², chiều cao AA' = 4a. Tính thể tích khối lăng trụ ABCD.A'B'C'D'."
    add(
        "QTY_FACE_AREA",
        "quantity",
        "Face area & solid volume premise",
        t_farea,
        _v2_payload(
            problem_text=t_farea,
            solids=[_solid("P", "prism", "ABCD.A'B'C'D'", "Cho hình lăng trụ đứng ABCD.A'B'C'D'")],
            premises=[
                {"kind": "right_prism", "args": {"base": ["A", "B", "C", "D"], "top": ["A'", "B'", "C'", "D'"]}, "quote": "hình lăng trụ đứng ABCD.A'B'C'D'", "solid_id": "P"},
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"]}, "quote": "đáy ABCD là hình vuông", "solid_id": "P"},
                {"kind": "face_area", "args": {"polygon": ["A", "B", "C", "D"], "value": "9a²"}, "quote": "diện tích đáy bằng 9a²", "solid_id": "P"},
                {"kind": "segment_length", "args": {"segment": ["A", "A'"], "value": "4a"}, "quote": "AA' = 4a", "solid_id": "P"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "P"}, "solid_id": "P", "quote": "Tính thể tích khối lăng trụ ABCD.A'B'C'D'."}],
        ),
    )

    t_svol = "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, SA vuông góc với (ABC), thể tích khối chóp S.ABC bằng 2a³. Tính độ dài đoạn SA."
    add(
        "QTY_SOLID_VOLUME",
        "quantity",
        "Solid volume premise (V = val)",
        t_svol,
        _v2_payload(
            problem_text=t_svol,
            solids=[_solid("S_ABC", "pyramid", "S.ABC", "Cho hình chóp S.ABC")],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C"], "side": "2a"}, "quote": "đáy ABC là tam giác đều cạnh 2a", "solid_id": "S_ABC"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": "SA vuông góc với (ABC)", "solid_id": "S_ABC"},
                {"kind": "solid_volume", "args": {"solid": "S_ABC", "value": "2a³"}, "quote": "thể tích khối chóp S.ABC bằng 2a³", "solid_id": "S_ABC"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"segment": ["S", "A"]}, "solid_id": "S_ABC", "quote": "Tính độ dài đoạn SA."}],
        ),
    )

    t_hstand = "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 2a và chiều cao bằng 3a. Tính thể tích khối chóp S.ABCD."
    add(
        "QTY_HEIGHT_STANDALONE",
        "quantity",
        "Standalone solid height premise",
        t_hstand,
        _v2_payload(
            problem_text=t_hstand,
            solids=[_solid("S_ABCD", "pyramid", "S.ABCD", "Cho hình chóp tứ giác đều S.ABCD")],
            premises=[
                {"kind": "regular_pyramid", "args": {"apex": "S", "base": ["A", "B", "C", "D"]}, "quote": "hình chóp tứ giác đều S.ABCD", "solid_id": "S_ABCD"},
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "2a"}, "quote": "hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 2a", "solid_id": "S_ABCD"},
                {"kind": "height", "args": {"solid": "S_ABCD", "value": "3a"}, "quote": "chiều cao bằng 3a", "solid_id": "S_ABCD"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "S_ABCD"}, "solid_id": "S_ABCD", "quote": "Tính thể tích khối chóp S.ABCD."}],
        ),
    )

    t_srat = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD), SA / AB = 3/2. Tính thể tích khối chóp S.ABCD."
    add(
        "QTY_SEGMENT_RATIO",
        "quantity",
        "Segment ratio premise (SA / AB = k)",
        t_srat,
        _v2_payload(
            problem_text=t_srat,
            solids=[_solid("S_ABCD", "pyramid", "S.ABCD", "Cho hình chóp S.ABCD")],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "2a"}, "quote": "đáy ABCD là hình vuông cạnh 2a", "solid_id": "S_ABCD"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "S_ABCD"},
                {"kind": "segment_ratio", "args": {"segment_a": ["S", "A"], "segment_b": ["A", "B"], "ratio": "3/2"}, "quote": "SA / AB = 3/2", "solid_id": "S_ABCD"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "S_ABCD"}, "solid_id": "S_ABCD", "quote": "Tính thể tích khối chóp S.ABCD."}],
        ),
    )

    t_cone_g = "Cho hình nón (N) đỉnh S tâm O có bán kính đáy bằng 3 và đường sinh bằng 5. Tính thể tích khối nón (N)."
    add(
        "QTY_CURVED_SLANT_AND_APEX_ANGLE",
        "quantity",
        "Curved solid diameter / slant height / apex angle",
        t_cone_g,
        None,
        note="Check how Source Gate & curved kernel accept đường sinh / đường kính / góc ở đỉnh.",
    )

    # ── 4. Relations & Constructions ───────────────────────────────────────────────────────────
    t_refl = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. Gọi E là điểm đối xứng của A qua B. Tính khoảng cách từ E đến mặt phẳng (SCD)."
    add(
        "REL_POINT_REFLECTION",
        "relation",
        "Point reflection (đối xứng qua điểm)",
        t_refl,
        _v2_payload(
            problem_text=t_refl,
            solids=[_solid("S_ABCD", "pyramid", "S.ABCD", "Cho hình chóp S.ABCD")],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "2a"}, "quote": "đáy ABCD là hình vuông cạnh 2a", "solid_id": "S_ABCD"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "SA = 2a", "solid_id": "S_ABCD"},
                {"kind": "point_reflection", "args": {"point": "A", "center": "B", "image": "E"}, "quote": "Gọi E là điểm đối xứng của A qua B.", "solid_id": "S_ABCD"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "E", "plane": ["S", "C", "D"]}, "solid_id": "S_ABCD", "quote": "Tính khoảng cách từ E đến mặt phẳng (SCD)."}],
        ),
    )

    t_proj_ln = "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, SA vuông góc với (ABC) và SA = 2a. Gọi H là hình chiếu vuông góc của A lên đường thẳng SB. Tính độ dài đoạn AH."
    add(
        "REL_ORTHO_PROJ_LINE",
        "relation",
        "Orthogonal projection onto line",
        t_proj_ln,
        _v2_payload(
            problem_text=t_proj_ln,
            solids=[_solid("S_ABC", "pyramid", "S.ABC", "Cho hình chóp S.ABC")],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C"], "side": "2a"}, "quote": "đáy ABC là tam giác đều cạnh 2a", "solid_id": "S_ABC"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": "SA vuông góc với (ABC)", "solid_id": "S_ABC"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "SA = 2a", "solid_id": "S_ABC"},
                {"kind": "orthogonal_projection_line", "args": {"point": "A", "line": ["S", "B"], "image": "H"}, "quote": "Gọi H là hình chiếu vuông góc của A lên đường thẳng SB.", "solid_id": "S_ABC"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"segment": ["A", "H"]}, "solid_id": "S_ABC", "quote": "Tính độ dài đoạn AH."}],
        ),
    )

    t_ortho = "Cho tứ diện ABCD có đáy BCD là tam giác đều cạnh 4 và AB vuông góc với (BCD), AB = 2. Tính khoảng cách từ trực tâm tam giác BCD đến mặt phẳng (ACD)."
    add(
        "REL_ORTHOCENTER_DESC",
        "relation",
        "Triangle orthocenter / circumcenter (named & described)",
        t_ortho,
        _v2_payload(
            problem_text=t_ortho,
            length_unit="1",
            solids=[_solid("A_BCD", "pyramid", "A.BCD", "Cho tứ diện ABCD")],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["B", "C", "D"], "side": "4"}, "quote": "đáy BCD là tam giác đều cạnh 4", "solid_id": "A_BCD"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["A", "B"], "plane": ["B", "C", "D"]}, "quote": "AB vuông góc với (BCD)", "solid_id": "A_BCD"},
                {"kind": "segment_length", "args": {"segment": ["A", "B"], "value": "2"}, "quote": "AB = 2", "solid_id": "A_BCD"},
            ],
            described_points=[{"described_id": "h", "kind": "orthocenter", "polygon": ["B", "C", "D"], "quote": "trực tâm tam giác BCD"}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "@h", "plane": ["A", "C", "D"]}, "solid_id": "A_BCD", "quote": "Tính khoảng cách từ trực tâm tam giác BCD đến mặt phẳng (ACD)."}],
        ),
    )

    t_tang_host = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = a√3, SA vuông góc với đáy (ABC) và SA = 2a. Gọi (I) là mặt cầu tâm O tiếp xúc với mặt phẳng (ABC). Tính bán kính mặt cầu (I)."
    add(
        "REL_TANGENT_STANDALONE",
        "relation",
        "Sphere tangent to plane (underdetermined standalone vs hosted)",
        t_tang_host,
        _v2_payload(
            problem_text=t_tang_host,
            solids=[
                _solid("P", "pyramid", "S.ABC", "Cho hình chóp S.ABC"),
                _solid("I", "sphere", "(I)", "Gọi (I) là mặt cầu tâm O tiếp xúc với mặt phẳng (ABC).", center="O"),
            ],
            premises=[
                {"kind": "right_angle", "args": {"vertex": "B", "rays": ["A", "C"]}, "quote": "đáy ABC là tam giác vuông tại B", "solid_id": "P"},
                {"kind": "segment_length", "args": {"segment": ["A", "B"], "value": "a"}, "quote": "AB = a", "solid_id": "P"},
                {"kind": "segment_length", "args": {"segment": ["B", "C"], "value": "a√3"}, "quote": "BC = a√3", "solid_id": "P"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": "SA vuông góc với đáy (ABC)", "solid_id": "P"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "SA = 2a", "solid_id": "P"},
            ],
            relations=[{"relation_id": "r1", "kind": "tangent_to", "solid_a": "I", "solid_b": "P", "entity_b": ["A", "B", "C"], "quote": "Gọi (I) là mặt cầu tâm O tiếp xúc với mặt phẳng (ABC)."}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"solid": "(I)"}, "solid_id": "I", "quote": "Tính bán kính mặt cầu (I)."}],
        ),
        expected_outcome="REFUSED",
    )

    t_tang_pt = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = a√3, SA vuông góc với (ABC), SA = 2a. Gọi (I) là mặt cầu tâm S tiếp xúc với mặt phẳng (ABC) tại điểm A. Tính bán kính mặt cầu (I)."
    add(
        "REL_TANGENT_AT_POINT",
        "relation",
        "Sphere tangent_to plane with named center & contact point",
        t_tang_pt,
        _v2_payload(
            problem_text=t_tang_pt,
            solids=[
                _solid("P", "pyramid", "S.ABC", "Cho hình chóp S.ABC"),
                _solid("I", "sphere", "(I)", "Gọi (I) là mặt cầu tâm S tiếp xúc với mặt phẳng (ABC) tại điểm A.", center="S"),
            ],
            premises=[
                {"kind": "right_angle", "args": {"vertex": "B", "rays": ["A", "C"]}, "quote": "đáy ABC là tam giác vuông tại B", "solid_id": "P"},
                {"kind": "segment_length", "args": {"segment": ["A", "B"], "value": "a"}, "quote": "AB = a", "solid_id": "P"},
                {"kind": "segment_length", "args": {"segment": ["B", "C"], "value": "a√3"}, "quote": "BC = a√3", "solid_id": "P"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": "SA vuông góc với (ABC)", "solid_id": "P"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "SA = 2a", "solid_id": "P"},
            ],
            relations=[{"relation_id": "r1", "kind": "tangent_to", "solid_a": "I", "solid_b": "P", "entity_b": ["A", "B", "C"], "contact_ref": "A", "quote": "Gọi (I) là mặt cầu tâm S tiếp xúc với mặt phẳng (ABC) tại điểm A."}],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "P", "quote": "Cho hình chóp S.ABC"},
                {"goal_id": "sg2", "kind": "construct_object", "target_solid_id": "I", "quote": "Gọi (I) là mặt cầu tâm S tiếp xúc với mặt phẳng (ABC) tại điểm A."},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"solid": "(I)"}, "solid_id": "I", "quote": "Tính bán kính mặt cầu (I)."}],
        ),
    )

    # ── 5. Derived Sections & Curved Sections ──────────────────────────────────────────────────
    t_sec_poly = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. Gọi M là trung điểm của SA. Mặt phẳng (α) qua M và song song với (ABCD). Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi (α)."
    add(
        "SEC_POLY_PAR_PLANE",
        "section",
        "Polyhedral plane section (through point || plane)",
        t_sec_poly,
        _v2_payload(
            problem_text=t_sec_poly,
            solids=[_solid("S_ABCD", "pyramid", "S.ABCD", "Cho hình chóp S.ABCD")],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "2a"}, "quote": "đáy ABCD là hình vuông cạnh 2a", "solid_id": "S_ABCD"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "SA = 2a", "solid_id": "S_ABCD"},
                {"kind": "midpoint", "args": {"point": "M", "segment": ["S", "A"]}, "quote": "Gọi M là trung điểm của SA.", "solid_id": "S_ABCD"},
            ],
            derived_sections=[{
                "section_id": "sec",
                "plane_name": "α",
                "target_solid_id": "S_ABCD",
                "plane_kind": "through_point_parallel_plane",
                "through_point": "M",
                "parallel_plane": ["A", "B", "C"],
                "section_shape": "polygon",
                "quote": "Mặt phẳng (α) qua M và song song với (ABCD).",
            }],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "S_ABCD", "quote": "Cho hình chóp S.ABCD"},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec", "quote": "Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi (α)."},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "sec"}, "solid_id": "S_ABCD", "quote": "Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi (α)."}],
        ),
    )

    t_sec_axial = "Cho hình trụ (T) có tâm của hai đáy là O và O', bán kính đáy bằng 3 và chiều cao bằng 4. Mặt phẳng (P) qua trục cắt hình trụ theo một hình chữ nhật. Tính diện tích thiết diện đó."
    add(
        "SEC_CURVED_AXIAL",
        "section",
        "Curved axial section (cylinder/cone)",
        t_sec_axial,
        _v2_payload(
            problem_text=t_sec_axial,
            length_unit="1",
            solids=[_solid("T", "cylinder", "(T)", "Cho hình trụ (T) có tâm của hai đáy là O và O', bán kính đáy bằng 3 và chiều cao bằng 4.", center="O", apex_or_top="O'", radius="3", height="4")],
            derived_sections=[{
                "section_id": "td",
                "plane_name": "P",
                "target_solid_id": "T",
                "plane_kind": "axial_section",
                "section_shape": "polygon",
                "quote": "Mặt phẳng (P) qua trục cắt hình trụ theo một hình chữ nhật.",
            }],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "T", "quote": "Cho hình trụ (T) có tâm của hai đáy là O và O', bán kính đáy bằng 3 và chiều cao bằng 4."},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": "Mặt phẳng (P) qua trục cắt hình trụ theo một hình chữ nhật."},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "td"}, "solid_id": "T", "quote": "Tính diện tích thiết diện đó."}],
        ),
    )

    t_sec_cone_ratio = "Cho hình nón (N) đỉnh S, tâm đáy O, bán kính đáy bằng 6 và chiều cao SO = 4. Mặt phẳng (P) đi qua trung điểm của đường cao SO và song song với đáy cắt hình nón theo một đường tròn. Mặt phẳng (P) chia hình nón thành một khối nón nhỏ đỉnh S và một khối nón cụt. Tính tỉ số thể tích của khối nón nhỏ và khối nón ban đầu."
    add(
        "SEC_CONE_RATIO_SUBSOLID",
        "section",
        "Curved section at ratio + volume_ratio / residual_volume",
        t_sec_cone_ratio,
        _v2_payload(
            problem_text=t_sec_cone_ratio,
            length_unit="1",
            solids=[_solid("N", "cone", "(N)", "Cho hình nón (N) đỉnh S, tâm đáy O, bán kính đáy bằng 6 và chiều cao SO = 4.", center="O", apex_or_top="S", radius="6", height="4")],
            derived_sections=[{
                "section_id": "td",
                "plane_name": "P",
                "target_solid_id": "N",
                "plane_kind": "parallel_to_base_at_ratio",
                "ratio_from_apex": "1/2",
                "section_shape": "circle",
                "quote": "Mặt phẳng (P) đi qua trung điểm của đường cao SO và song song với đáy cắt hình nón theo một đường tròn.",
            }],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "N", "quote": "Cho hình nón (N) đỉnh S, tâm đáy O, bán kính đáy bằng 6 và chiều cao SO = 4."},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": "Mặt phẳng (P) đi qua trung điểm của đường cao SO và song song với đáy cắt hình nón theo một đường tròn."},
                {"goal_id": "sg3", "kind": "construct_derived_solid", "derived_solid_id": "kn", "parent_solid_id": "N", "target_section_id": "td", "apex_ref": "S", "quote": "Mặt phẳng (P) chia hình nón thành một khối nón nhỏ đỉnh S và một khối nón cụt."},
            ],
            math_goals=[{"goal_id": "q1", "kind": "volume_ratio", "numerator_solid_id": "kn", "denominator_solid_id": "N", "quote": "Tính tỉ số thể tích của khối nón nhỏ và khối nón ban đầu."}],
        ),
    )

    t_sec_sph_dist = "Cho mặt cầu (S) tâm O bán kính R = 5. Mặt phẳng (P) cách tâm O một khoảng bằng 3 cắt mặt cầu theo một đường tròn. Tính diện tích thiết diện đó."
    add(
        "SEC_SPHERE_AT_DIST",
        "section",
        "Sphere plane section (at_distance_from_center / through_center)",
        t_sec_sph_dist,
        _v2_payload(
            problem_text=t_sec_sph_dist,
            length_unit="1",
            solids=[_solid("S_sph", "sphere", "(S)", "Cho mặt cầu (S) tâm O bán kính R = 5.", center="O", radius="5")],
            derived_sections=[{
                "section_id": "td",
                "plane_name": "P",
                "target_solid_id": "S_sph",
                "plane_kind": "at_distance_from_center",
                "distance_from_center": "3",
                "section_shape": "circle",
                "quote": "Mặt phẳng (P) cách tâm O một khoảng bằng 3 cắt mặt cầu theo một đường tròn.",
            }],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "S_sph", "quote": "Cho mặt cầu (S) tâm O bán kính R = 5."},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": "Mặt phẳng (P) cách tâm O một khoảng bằng 3 cắt mặt cầu theo một đường tròn."},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "td"}, "solid_id": "S_sph", "quote": "Tính diện tích thiết diện đó."}],
        ),
    )

    t_iline = "Cho hình chóp S.ABCD có đáy ABCD là hình thang vuông tại A và D với đáy lớn AB = 2a, đáy nhỏ DC = a, AD = a, SA vuông góc với (ABCD) và SA = 2a. Tìm giao tuyến của hai mặt phẳng (SAB) và (SCD)."
    add(
        "SEC_INTERSECTION_LINE",
        "section",
        "Construct intersection line of two planes",
        t_iline,
        _v2_payload(
            problem_text=t_iline,
            solids=[_solid("S_ABCD", "pyramid", "S.ABCD", "Cho hình chóp S.ABCD")],
            premises=[
                {"kind": "right_angle", "args": {"vertex": "A", "rays": ["D", "B"]}, "quote": "hình thang vuông tại A và D", "solid_id": "S_ABCD"},
                {"kind": "right_angle", "args": {"vertex": "D", "rays": ["A", "C"]}, "quote": "hình thang vuông tại A và D", "solid_id": "S_ABCD"},
                {"kind": "trapezoid", "args": {"vertices": ["A", "B", "C", "D"], "base_a": ["A", "B"], "base_b": ["D", "C"]}, "quote": "đáy ABCD là hình thang vuông tại A và D với đáy lớn AB = 2a, đáy nhỏ DC = a", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["A", "B"], "value": "2a"}, "quote": "AB = 2a", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["D", "C"], "value": "a"}, "quote": "DC = a", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["A", "D"], "value": "a"}, "quote": "AD = a", "solid_id": "S_ABCD"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "SA = 2a", "solid_id": "S_ABCD"},
            ],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "S_ABCD", "quote": "Cho hình chóp S.ABCD"},
                {"goal_id": "sg2", "kind": "construct_intersection_line", "target_planes": [["S", "A", "B"], ["S", "C", "D"]], "target_solid_id": "S_ABCD", "quote": "Tìm giao tuyến của hai mặt phẳng (SAB) và (SCD)."},
            ],
            math_goals=[],
        ),
    )

    # ── 6. Goals & Shared-Contract Boundaries ──────────────────────────────────────────────────
    t_dist_lp = "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác đều cạnh 2a, AA' = 3a. Tính khoảng cách giữa đường thẳng B'C' và mặt phẳng (A'BC)."
    add(
        "GOAL_DIST_LINE_PLANE",
        "goal",
        "Distance between line and plane",
        t_dist_lp,
        _v2_payload(
            problem_text=t_dist_lp,
            solids=[_solid("P", "prism", "ABC.A'B'C'", "Cho hình lăng trụ đứng ABC.A'B'C'")],
            premises=[
                {"kind": "right_prism", "args": {"base": ["A", "B", "C"], "top": ["A'", "B'", "C'"]}, "quote": "hình lăng trụ đứng ABC.A'B'C'", "solid_id": "P"},
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C"], "side": "2a"}, "quote": "đáy ABC là tam giác đều cạnh 2a", "solid_id": "P"},
                {"kind": "segment_length", "args": {"segment": ["A", "A'"], "value": "3a"}, "quote": "AA' = 3a", "solid_id": "P"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"line": ["B'", "C'"], "plane": ["A'", "B", "C"]}, "solid_id": "P", "quote": "Tính khoảng cách giữa đường thẳng B'C' và mặt phẳng (A'BC)."}],
        ),
    )

    t_dist_pp = "Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 2a, AD = 3a và AA' = 4a. Tính khoảng cách giữa hai mặt phẳng (ABCD) và (A'B'C'D')."
    add(
        "GOAL_DIST_PLANES",
        "goal",
        "Distance between parallel planes",
        t_dist_pp,
        _v2_payload(
            problem_text=t_dist_pp,
            solids=[_solid("B", "prism", "ABCD.A'B'C'D'", "Cho hình hộp chữ nhật ABCD.A'B'C'D'")],
            premises=[
                {"kind": "right_prism", "args": {"base": ["A", "B", "C", "D"], "top": ["A'", "B'", "C'", "D'"]}, "quote": "hình hộp chữ nhật ABCD.A'B'C'D'", "solid_id": "B"},
                {"kind": "rectangle", "args": {"vertices": ["A", "B", "C", "D"]}, "quote": "hình hộp chữ nhật ABCD.A'B'C'D'", "solid_id": "B"},
                {"kind": "segment_length", "args": {"segment": ["A", "B"], "value": "2a"}, "quote": "AB = 2a", "solid_id": "B"},
                {"kind": "segment_length", "args": {"segment": ["A", "D"], "value": "3a"}, "quote": "AD = 3a", "solid_id": "B"},
                {"kind": "segment_length", "args": {"segment": ["A", "A'"], "value": "4a"}, "quote": "AA' = 4a", "solid_id": "B"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"plane1": ["A", "B", "C"], "plane2": ["A'", "B'", "C'"]}, "solid_id": "B", "quote": "Tính khoảng cách giữa hai mặt phẳng (ABCD) và (A'B'C'D')."}],
        ),
    )

    t_lratio = "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, SA vuông góc với (ABC), SA = 2a. Gọi M là trung điểm SB. Tính tỉ số SM / SB."
    add(
        "GOAL_LENGTH_RATIO",
        "goal",
        "Length ratio & polygon area ratio goals",
        t_lratio,
        _v2_payload(
            problem_text=t_lratio,
            solids=[_solid("S_ABC", "pyramid", "S.ABC", "Cho hình chóp S.ABC")],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C"], "side": "2a"}, "quote": "đáy ABC là tam giác đều cạnh 2a", "solid_id": "S_ABC"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": "SA vuông góc với (ABC)", "solid_id": "S_ABC"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "SA = 2a", "solid_id": "S_ABC"},
                {"kind": "midpoint", "args": {"point": "M", "segment": ["S", "B"]}, "quote": "Gọi M là trung điểm SB.", "solid_id": "S_ABC"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "length_ratio", "numerator_segment": ["S", "M"], "denominator_segment": ["S", "B"], "solid_id": "S_ABC", "quote": "Tính tỉ số SM / SB."}],
        ),
    )

    t_multi_3 = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a√3. Gọi M là trung điểm của BC. Tính độ dài đoạn thẳng SM, khoảng cách từ A đến mặt phẳng (SBC), và thể tích khối chóp S.ABCD."
    add(
        "GOAL_MULTI_3",
        "goal",
        "Multi-goal extraction (2-3 goals in one prompt)",
        t_multi_3,
        _v2_payload(
            problem_text=t_multi_3,
            solids=[_solid("S_ABCD", "pyramid", "S.ABCD", "Cho hình chóp S.ABCD")],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "2a"}, "quote": "đáy ABCD là hình vuông cạnh 2a", "solid_id": "S_ABCD"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "S_ABCD"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a√3"}, "quote": "SA = 2a√3", "solid_id": "S_ABCD"},
                {"kind": "midpoint", "args": {"point": "M", "segment": ["B", "C"]}, "quote": "Gọi M là trung điểm của BC.", "solid_id": "S_ABCD"},
            ],
            math_goals=[
                {"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"segment": ["S", "M"]}, "solid_id": "S_ABCD", "quote": "Tính độ dài đoạn thẳng SM"},
                {"goal_id": "q2", "kind": "measurement", "goal_type": "distance", "target": {"point": "A", "plane": ["S", "B", "C"]}, "solid_id": "S_ABCD", "quote": "khoảng cách từ A đến mặt phẳng (SBC)"},
                {"goal_id": "q3", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "S_ABCD"}, "solid_id": "S_ABCD", "quote": "thể tích khối chóp S.ABCD."},
            ],
        ),
    )

    t_ang_cos = "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, SA vuông góc với (ABC) và SA = 2a. Tìm côsin của góc giữa hai mặt phẳng (SBC) và (ABC)."
    add(
        "GOAL_ANGLE_TRIG_COS",
        "goal",
        "Trigonometric angle goal wrapper (Tìm côsin/sin/tan của góc)",
        t_ang_cos,
        _v2_payload(
            problem_text=t_ang_cos,
            solids=[_solid("S_ABC", "pyramid", "S.ABC", "Cho hình chóp S.ABC")],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C"], "side": "2a"}, "quote": "đáy ABC là tam giác đều cạnh 2a", "solid_id": "S_ABC"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": "SA vuông góc với (ABC)", "solid_id": "S_ABC"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "SA = 2a", "solid_id": "S_ABC"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "angle", "target": {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}, "solid_id": "S_ABC", "quote": "Tìm côsin của góc giữa hai mặt phẳng (SBC) và (ABC)."}],
        ),
    )

    t_sec_sph_ctr = "Cho mặt cầu (S) tâm O bán kính R = 4. Mặt phẳng (P) qua tâm O cắt mặt cầu theo một đường tròn. Tính diện tích thiết diện đó."
    add(
        "SEC_SPHERE_THROUGH_CENTER",
        "section",
        "Sphere section through center (through_center)",
        t_sec_sph_ctr,
        _v2_payload(
            problem_text=t_sec_sph_ctr,
            length_unit="1",
            solids=[_solid("S_sph", "sphere", "(S)", "Cho mặt cầu (S) tâm O bán kính R = 4.", center="O", radius="4")],
            derived_sections=[{
                "section_id": "td",
                "plane_name": "P",
                "target_solid_id": "S_sph",
                "plane_kind": "through_center",
                "section_shape": "circle",
                "quote": "Mặt phẳng (P) qua tâm O cắt mặt cầu theo một đường tròn.",
            }],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "S_sph", "quote": "Cho mặt cầu (S) tâm O bán kính R = 4."},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": "Mặt phẳng (P) qua tâm O cắt mặt cầu theo một đường tròn."},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "td"}, "solid_id": "S_sph", "quote": "Tính diện tích thiết diện đó."}],
        ),
    )

    t_sec_poly_perp = "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, SA vuông góc với (ABC) và SA = 2a. Gọi M là trung điểm của SA. Mặt phẳng (P) qua M và vuông góc với SA. Tính diện tích thiết diện của hình chóp S.ABC cắt bởi (P)."
    add(
        "SEC_POLY_PERP_LINE",
        "section",
        "Polyhedral plane section (through point ⊥ line)",
        t_sec_poly_perp,
        _v2_payload(
            problem_text=t_sec_poly_perp,
            solids=[_solid("S_ABC", "pyramid", "S.ABC", "Cho hình chóp S.ABC")],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C"], "side": "2a"}, "quote": "đáy ABC là tam giác đều cạnh 2a", "solid_id": "S_ABC"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": "SA vuông góc với (ABC)", "solid_id": "S_ABC"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "SA = 2a", "solid_id": "S_ABC"},
                {"kind": "midpoint", "args": {"point": "M", "segment": ["S", "A"]}, "quote": "Gọi M là trung điểm của SA.", "solid_id": "S_ABC"},
            ],
            derived_sections=[{
                "section_id": "sec",
                "plane_name": "P",
                "target_solid_id": "S_ABC",
                "plane_kind": "through_point_perpendicular_line",
                "through_point": "M",
                "perpendicular_line": ["S", "A"],
                "section_shape": "polygon",
                "quote": "Mặt phẳng (P) qua M và vuông góc với SA.",
            }],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "S_ABC", "quote": "Cho hình chóp S.ABC"},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec", "quote": "Tính diện tích thiết diện của hình chóp S.ABC cắt bởi (P)."},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "sec"}, "solid_id": "S_ABC", "quote": "Tính diện tích thiết diện của hình chóp S.ABC cắt bởi (P)."}],
        ),
    )

    t_sec_cone_res = "Cho hình nón (N) đỉnh S, tâm đáy O, bán kính đáy bằng 6 và chiều cao SO = 4. Mặt phẳng (P) đi qua trung điểm của đường cao SO và song song với đáy cắt hình nón theo một đường tròn. Mặt phẳng (P) chia hình nón thành một khối nón nhỏ đỉnh S và một khối nón cụt. Tính thể tích phần còn lại."
    add(
        "GOAL_RESIDUAL_VOLUME",
        "goal",
        "Residual volume after section cut (partial frustum)",
        t_sec_cone_res,
        _v2_payload(
            problem_text=t_sec_cone_res,
            length_unit="1",
            solids=[_solid("N", "cone", "(N)", "Cho hình nón (N) đỉnh S, tâm đáy O, bán kính đáy bằng 6 và chiều cao SO = 4.", center="O", apex_or_top="S", radius="6", height="4")],
            derived_sections=[{
                "section_id": "td",
                "plane_name": "P",
                "target_solid_id": "N",
                "plane_kind": "parallel_to_base_at_ratio",
                "ratio_from_apex": "1/2",
                "section_shape": "circle",
                "quote": "Mặt phẳng (P) đi qua trung điểm của đường cao SO và song song với đáy cắt hình nón theo một đường tròn.",
            }],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "N", "quote": "Cho hình nón (N) đỉnh S, tâm đáy O, bán kính đáy bằng 6 và chiều cao SO = 4."},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": "Mặt phẳng (P) đi qua trung điểm của đường cao SO và song song với đáy cắt hình nón theo một đường tròn."},
                {"goal_id": "sg3", "kind": "construct_derived_solid", "derived_solid_id": "kn", "parent_solid_id": "N", "target_section_id": "td", "apex_ref": "S", "quote": "Mặt phẳng (P) chia hình nón thành một khối nón nhỏ đỉnh S và một khối nón cụt."},
            ],
            math_goals=[{"goal_id": "q1", "kind": "residual_volume", "parent_solid_id": "N", "cut_solid_id": "kn", "quote": "Tính thể tích phần còn lại."}],
        ),
    )

    t_sec_cone_dist = "Cho hình nón (N) đỉnh S, tâm đáy O, bán kính đáy bằng 6 và chiều cao SO = 4. Mặt phẳng (P) song song với đáy và cách đáy một khoảng bằng 2 cắt hình nón theo một đường tròn. Tính diện tích thiết diện đó."
    add(
        "SEC_CURVED_PARALLEL_DIST",
        "section",
        "Curved section parallel to base at distance",
        t_sec_cone_dist,
        _v2_payload(
            problem_text=t_sec_cone_dist,
            length_unit="1",
            solids=[_solid("N", "cone", "(N)", "Cho hình nón (N) đỉnh S, tâm đáy O, bán kính đáy bằng 6 và chiều cao SO = 4.", center="O", apex_or_top="S", radius="6", height="4")],
            derived_sections=[{
                "section_id": "td",
                "plane_name": "P",
                "target_solid_id": "N",
                "plane_kind": "parallel_to_base_at_distance",
                "distance_from_base": "2",
                "section_shape": "circle",
                "quote": "Mặt phẳng (P) song song với đáy và cách đáy một khoảng bằng 2 cắt hình nón theo một đường tròn.",
            }],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "N", "quote": "Cho hình nón (N) đỉnh S, tâm đáy O, bán kính đáy bằng 6 và chiều cao SO = 4."},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": "Mặt phẳng (P) song song với đáy và cách đáy một khoảng bằng 2 cắt hình nón theo một đường tròn."},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "td"}, "solid_id": "N", "quote": "Tính diện tích thiết diện đó."}],
        ),
    )

    t_day_parens = "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a, SA vuông góc với đáy (ABC) và SA = 2a. Tính thể tích khối chóp S.ABC."
    add(
        "CONT_SA_DAY_PARENS_SOURCE_GATE",
        "contract_boundary",
        "Source Gate phrase 'vuông góc với đáy (ABC)' in role-bound sentence",
        t_day_parens,
        _v2_payload(
            problem_text=t_day_parens,
            solids=[_solid("S_ABC", "pyramid", "S.ABC", "Cho hình chóp S.ABC")],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C"], "side": "a"}, "quote": "đáy ABC là tam giác đều cạnh a", "solid_id": "S_ABC"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": "SA vuông góc với đáy (ABC)", "solid_id": "S_ABC"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "SA = 2a", "solid_id": "S_ABC"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "S_ABC"}, "solid_id": "S_ABC", "quote": "Tính thể tích khối chóp S.ABC."}],
        ),
        expected_outcome="REFUSED",
        note="Measures read-only registry.py _C_VUONG L1842 requiring 'đáy' OR '(ABC)' (not 'đáy (ABC)') inside sentence role-binding.",
    )

    t_sec_ell = "Cho hình trụ (T) có hai tâm đáy O, O', bán kính đáy bằng 3 và chiều cao bằng 4. Mặt phẳng (P) cắt hình trụ theo thiết diện là một elip. Tính diện tích thiết diện đó."
    add(
        "SEC_OBLIQUE_ELLIPSE_REFUSAL",
        "contract_boundary",
        "Oblique elliptical curved section refusal",
        t_sec_ell,
        None,
        expected_outcome="REFUSED",
        note="Curved module intentionally refuses oblique elliptical sections (ERR_NGOAI_BAO_DONG).",
    )

    t_proof = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, SA vuông góc với mặt phẳng (ABC). Chứng minh rằng BC vuông góc với SB."
    add(
        "GOAL_PROOF_REFUSAL",
        "contract_boundary",
        "Pure proof goal honest refusal",
        t_proof,
        None,
        expected_outcome="REFUSED",
    )

    # Probe exact Source Gate behavior for "khi biết" vs equivalent clause without "khi biết"
    t_khi_biet = "Tính thể tích của khối hộp chữ nhật KLMN.K'L'M'N' khi biết đáy KLMN là hình vuông có cạnh bằng 2 và chiều cao KK' bằng 4."
    add(
        "CONT_KHI_BIET_SOURCE_GATE",
        "contract_boundary",
        "Source Gate conditional phrase 'khi biết'",
        t_khi_biet,
        _v2_payload(
            problem_text=t_khi_biet,
            length_unit="1",
            solids=[_solid("BOX", "prism", "KLMN.K'L'M'N'", "khối hộp chữ nhật KLMN.K'L'M'N'")],
            premises=[
                {"kind": "right_prism", "args": {"base": ["K", "L", "M", "N"], "top": ["K'", "L'", "M'", "N'"]}, "quote": "khối hộp chữ nhật KLMN.K'L'M'N'", "solid_id": "BOX"},
                {"kind": "regular_polygon", "args": {"vertices": ["K", "L", "M", "N"], "side": "2"}, "quote": "đáy KLMN là hình vuông có cạnh bằng 2", "solid_id": "BOX"},
                {"kind": "segment_length", "args": {"segment": ["K", "K'"], "value": "4"}, "quote": "chiều cao KK' bằng 4", "solid_id": "BOX"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "BOX"}, "solid_id": "BOX", "quote": "Tính thể tích của khối hộp chữ nhật KLMN.K'L'M'N'"}],
        ),
        expected_outcome="REFUSED",
        note="Measures whether read-only registry.kiem_nguon _DIEU_KIEN_SAU refuses 'khi biết'.",
    )

    return probes


@contextmanager
def _temp_env(overrides: dict[str, str]):
    prev = {k: os.environ.get(k) for k in overrides}
    try:
        for k, v in overrides.items():
            os.environ[k] = v
        yield
    finally:
        for k, old in prev.items():
            if old is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = old


def _run_kernel_and_ss2(oracle_payload: dict[str, Any] | None) -> tuple[dict[str, Any], dict[str, Any]]:
    if oracle_payload is None:
        return (
            {"status": "NO_ORACLE_CONTRACT", "reason_code": "NO_TYPED_FACT_NEXT_REPRESENTATION"},
            {"route_status": "NO_ORACLE_CONTRACT", "dc_status": "NO_ORACLE_CONTRACT", "dc_reason_code": "NO_TYPED_FACT_NEXT_REPRESENTATION"},
        )
    with _temp_env({"AXO_DYNAMIC_CONSTRUCTION_MODE": "off", "AXO_CONSTRUCTION_EXECUTION": "inline"}):
        k_res = A4.run_typed_fact_next_v2_route(oracle_payload)
        k_rd = k_res.route_d or {}
        k_ref = k_rd.get("refusal") or {}
        kernel_info = {
            "status": k_res.status,
            "reason_code": k_ref.get("code") or getattr(k_res, "code", None),
            "reason": k_ref.get("reason") or getattr(k_res, "reason", None),
            "answers": k_rd.get("answers"),
        }
    with _temp_env({"AXO_DYNAMIC_CONSTRUCTION_MODE": "experimental", "AXO_CONSTRUCTION_EXECUTION": "inline"}):
        s_res = A4.run_typed_fact_next_v2_route(oracle_payload)
        dc = (s_res.details or {}).get("dynamic_construction") or {}
        dc_inner = dc.get("dynamic_construction") or {}
        ss2_info = {
            "route_status": s_res.status,
            "dc_status": dc.get("status") or ("NOT_SERVED" if s_res.status != "SERVED" else "ABSENT"),
            "dc_reason_code": dc.get("reason_code"),
            "dc_plans_count": dc_inner.get("plans_count") or len(dc.get("alternative_plans") or []),
            "dc_answer_agreement": dc_inner.get("answer_agreement"),
        }
    return kernel_info, ss2_info


def _derive_verdict(row: dict[str, Any], before_row: dict[str, Any] | None) -> str:
    ss1_ok = row["ss1_routed"].get("matches_expected", False)
    k_ok = row["kernel"]["status"] == row["expected_outcome"] if row["oracle_payload_present"] else False
    ss2_attached = row["ss2_dynamic"].get("dc_status") == "ATTACHED"
    if before_row is None:
        if not row["oracle_payload_present"]:
            return "NOT_SUPPORTED"
        if ss1_ok and k_ok:
            return "IMPROVED_EXISTING"
        if k_ok and not ss1_ok:
            return "WAITING_SS2_CONTRACT" if not ss2_attached else "SEMANTIC_ONLY"
        return "NOT_SUPPORTED"
    b_ss1_ok = before_row["ss1_routed"]["matches_expected"]
    if not row["oracle_payload_present"]:
        return "NOT_SUPPORTED"
    if not k_ok:
        return "SEMANTIC_ONLY" if ss1_ok and not b_ss1_ok else "NOT_SUPPORTED"
    if ss1_ok and not b_ss1_ok:
        return "NEWLY_SUPPORTED"
    if ss1_ok and b_ss1_ok:
        return "IMPROVED_EXISTING"
    return "WAITING_SS2_CONTRACT" if not ss2_attached else "NOT_SUPPORTED"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("all", "oracle-only"), default="all")
    ap.add_argument("--label", default="before")
    ap.add_argument("--out", required=True)
    ap.add_argument("--compare-before", default=None)
    ap.add_argument("--p3-expansion", choices=("0", "1"), default="0")
    ap.add_argument("--runtime-profile", default="p2")
    args = ap.parse_args()

    before_map: dict[str, dict[str, Any]] = {}
    if args.compare_before:
        b_data = json.loads(Path(args.compare_before).read_text(encoding="utf-8"))
        before_map = {c["cap_id"]: c for c in b_data.get("capabilities", [])}

    probes = build_capability_probes()
    rows: list[dict[str, Any]] = []

    env_ovr = {
        "LOCAL_SLM_B1_CLOSURE": "1",
        "LOCAL_SLM_P2_CLOSURE": "1",
        "LOCAL_SLM_P3_EXPANSION": args.p3_expansion,
        "LOCAL_SLM_RUNTIME_PROFILE": args.runtime_profile,
        "LOCAL_SLM_WIRE_FORMAT": "v9_dict",
        "LOCAL_SLM_MODEL": LSR.V9_LOCAL_SLM_MODEL_KEY,
        "AXO_DYNAMIC_CONSTRUCTION_MODE": "off",
        "AXO_CONSTRUCTION_EXECUTION": "inline",
    }

    rt = None
    try:
        with _temp_env(env_ovr):
            pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
            if args.mode == "all":
                clear_grammar_cache()
                rt = LSR.LocalSlmRuntime()
                rt.warmup(model_key=LSR.V9_LOCAL_SLM_MODEL_KEY, ctx_size=2048, allow_download=False, run_dummy_inference=True)
            for idx_p, p in enumerate(probes, 1):
                kernel_info, ss2_info = _run_kernel_and_ss2(p["oracle_payload"])
                ss1_routed: dict[str, Any] = {"skipped": True, "matches_expected": False}
                ss1_isolated: dict[str, Any] = {"skipped": True}
                if args.mode == "all":
                    clear_local_geometry_parser_cache()
                    routed = AIR.route_text_input_local_slm(
                        p["problem_text"],
                        model_key=LSR.V9_LOCAL_SLM_MODEL_KEY,
                        closure_mode=V9_CLOSURE_MODE,
                        normalizer_version="v4",
                        policy=pol,
                        use_cache=False,
                        runtime=rt,
                    )
                    rd = (routed.response or {}).get("route_d") or {}
                    ref = rd.get("refusal") or {}
                    ss1_routed = {
                        "status": routed.status,
                        "chosen_route": getattr(routed.telemetry, "chosen_route", None),
                        "refusal_code": ref.get("code") or ref.get("reason_code"),
                        "refusal_reason": ref.get("reason"),
                        "answers": rd.get("answers"),
                        "matches_expected": routed.status == p["expected_outcome"],
                    }
                    ext = run_local_slm_extraction(
                        p["problem_text"],
                        model_key=LSR.V9_LOCAL_SLM_MODEL_KEY,
                        runtime=rt,
                        allow_download=False,
                        use_cache=False,
                        allow_parser_reconcile=False,
                        closure_mode=V9_CLOSURE_MODE,
                        wire_format="v9_dict",
                    )
                    ss1_isolated = {
                        "ok": ext.ok,
                        "reason_code": ext.reason_code,
                        "reason_detail": ext.reason_detail,
                        "premise_kinds": [pr.get("kind") for pr in (ext.canonical_payload or {}).get("premises", ())],
                    }
                    print(f"[{args.label} {idx_p}/{len(probes)}] {p['cap_id']}: ss1={routed.status}({ss1_routed['chosen_route']}/{ss1_routed['refusal_code']}) k={kernel_info['status']}", flush=True)
                row = {
                    "cap_id": p["cap_id"],
                    "group": p["group"],
                    "capability": p["capability"],
                    "expected_outcome": p["expected_outcome"],
                    "oracle_payload_present": p["oracle_payload"] is not None,
                    "ss1_routed": ss1_routed,
                    "ss1_isolated": ss1_isolated,
                    "kernel": kernel_info,
                    "ss2_dynamic": ss2_info,
                    "note": p["note"],
                }
                row["verdict"] = _derive_verdict(row, before_map.get(p["cap_id"]))
                rows.append(row)
    finally:
        if rt is not None:
            rt.shutdown()
            LSR.shutdown_global_local_slm_runtimes()

    summary: dict[str, Any] = {
        "total": len(rows),
        "ss1_routed_match": sum(1 for r in rows if r["ss1_routed"].get("matches_expected")),
        "kernel_match": sum(1 for r in rows if r["oracle_payload_present"] and r["kernel"]["status"] == r["expected_outcome"]),
        "ss2_attached": sum(1 for r in rows if r["ss2_dynamic"].get("dc_status") == "ATTACHED"),
        "by_group": {},
    }
    for grp in sorted({r["group"] for r in rows}):
        sub = [r for r in rows if r["group"] == grp]
        summary["by_group"][grp] = {
            "total": len(sub),
            "ss1_routed_match": sum(1 for r in sub if r["ss1_routed"].get("matches_expected")),
            "kernel_match": sum(1 for r in sub if r["oracle_payload_present"] and r["kernel"]["status"] == r["expected_outcome"]),
            "ss2_attached": sum(1 for r in sub if r["ss2_dynamic"].get("dc_status") == "ATTACHED"),
        }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_obj = {
        "schema_version": "axo-model1-phase3-capability-matrix/1",
        "label": args.label,
        "mode": args.mode,
        "config": {
            "p3_expansion": args.p3_expansion,
            "runtime_profile": args.runtime_profile,
        },
        "summary": summary,
        "capabilities": rows,
    }
    out_path.write_text(json.dumps(out_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"label": args.label, "mode": args.mode, "summary": summary}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
