"""Read-only probe of Source Gate + Exact Kernel capabilities for curved axial sections and trig."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(REPO / "backend"))
sys.path.insert(0, str(REPO / "backend/scripts"))

from app.ai import local_clause_refs_wire as w2  # noqa: E402
from app.ai.adapter4_route import run_typed_fact_next_v2_route  # noqa: E402
from app.simulation.geometry_functions import TuChoi  # noqa: E402
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2  # noqa: E402


def _probe(name: str, text: str, r2_obj: dict) -> None:
    raw = json.dumps(r2_obj, ensure_ascii=False, separators=(",", ":"))
    try:
        canon = w2.lower(text, raw)
        bridge_v2(canon)
        res = run_typed_fact_next_v2_route(canon)
        print(f"PROBE [{name:35s}] status={res.status:7s} code={res.code} ans={res.answer_exact}")
    except Exception as exc:
        code = getattr(exc, "code", type(exc).__name__)
        print(f"PROBE [{name:35s}] EXC={code} detail={str(exc)[:140]}")


def main() -> None:
    os.environ.update(ALLOW_LIVE_AI="0", AXO_DYNAMIC_CONSTRUCTION_MODE="off", AXO_CONSTRUCTION_EXECUTION="inline", ALGOSIM_DISABLE_DOTENV="1")

    _probe(
        "cone_height_before_radius",
        "Cho hình nón (N) có chiều cao bằng 12a và bán kính đáy bằng 5a. Tính thể tích khối nón (N).",
        {"v": "r2", "s": [[0, "cone", "s1", "(N)", "5a", "12a"]], "m": [[1, "s1", "volume", "q1", "s1"]]},
    )
    _probe(
        "cone_axial_section_and_lat_area",
        "Cho hình nón (N) có bán kính đáy 4a và chiều cao 3a. Mặt phẳng (P) đi qua trục cắt (N) theo tam giác SAB. Tính diện tích xung quanh hình nón (N).",
        {
            "v": "r2",
            "s": [[0, "cone", "s1", "(N)", "4a", "3a"]],
            "x": [[1, "s1", "axial_section", "sec", "P"]],
            "g": [[1, "construct_plane_section", "sg2", "sec"]],
            "m": [[2, "s1", "lateral_area", "q1", "(N)"]],
        },
    )
    _probe(
        "cyl_axial_sec_area_phrasing_1",
        "Cho hình trụ (T) có bán kính đáy bằng 3a và chiều cao bằng 8a. Mặt phẳng (P) đi qua trục của hình trụ cắt hình trụ theo một thiết diện. Tính diện tích toàn phần của hình trụ (T).",
        {
            "v": "r2",
            "s": [[0, "cylinder", "s1", "(T)", "3a", "8a"]],
            "x": [[1, "s1", "axial_section", "sec", "P"]],
            "g": [[1, "construct_plane_section", "sg2", "sec"]],
            "m": [[2, "s1", "area", "q1", "(T)"]],
        },
    )
    _probe(
        "cyl_axial_sec_section_area_goal",
        "Cho hình trụ (T) có bán kính đáy bằng 3a và chiều cao bằng 8a. Mặt phẳng (P) đi qua trục cắt (T) theo thiết diện hình chữ nhật. Tính diện tích thiết diện đó.",
        {
            "v": "r2",
            "s": [[0, "cylinder", "s1", "(T)", "3a", "8a"]],
            "x": [[1, "s1", "axial_section", "sec", "P"]],
            "g": [[1, "construct_plane_section", "sg2", "sec"]],
            "m": [[2, "s1", "area", "q1", "sec:sec"]],
        },
    )
    _probe(
        "cone_slant_height_only",
        "Cho hình nón (N) có bán kính đáy bằng 3a và đường sinh bằng 5a. Tính thể tích khối nón (N).",
        {"v": "r2", "s": [[0, "cone", "s1", "(N)", "3a", ""]], "p": [[0, "s1", "height", "5a"]], "m": [[1, "s1", "volume", "q1", "s1"]]},
    )
    _probe(
        "trig_line_plane_angle_sin",
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a. Biết SA vuông góc với (ABC) và sin góc giữa SB và (ABC) bằng 1/2. Tính thể tích khối chóp S.ABC.",
        {
            "v": "r2",
            "s": [[0, "pyramid", "s1", "S.ABC"]],
            "p": [
                [0, "s1", "right_angle", "B", "AC"],
                [0, "s1", "segment_length", "AB", "a"],
                [0, "s1", "segment_length", "BC", "2a"],
                [1, "s1", "perpendicular_line_plane", "SA", "ABC"],
                [1, "s1", "line_plane_angle", "SB", "ABC", "sin=1/2"],
            ],
            "m": [[2, "s1", "volume", "q1", "s1"]],
        },
    )
    _probe(
        "missing_dimension_pyr_explicit",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a và SA vuông góc với đáy (ABCD). Tính thể tích khối chóp S.ABCD.",
        {
            "v": "r2",
            "u": [[0, "missing_operand", "u1", "", ["dimension"]]],
        },
    )
    _probe(
        "missing_dimension_pyr_omit_edge",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a và SA vuông góc với đáy (ABCD). Tính thể tích khối chóp S.ABCD.",
        {
            "v": "r2",
            "s": [[0, "pyramid", "s1", "S.ABCD"]],
            "p": [
                [0, "s1", "regular_polygon", "ABCD", "4a"],
                [0, "s1", "perpendicular_line_plane", "SA", "ABCD"],
            ],
            "m": [[1, "s1", "volume", "q1", "s1"]],
        },
    )
    _probe(
        "cone_axial_sec_s1_target_exact",
        "Cho hình nón (N) có bán kính đáy 4a và chiều cao 3a. Mặt phẳng (P) đi qua trục của hình nón cắt hình nón theo một tam giác cân. Tính diện tích xung quanh hình nón (N).",
        {
            "v": "r2",
            "s": [[0, "cone", "s1", "(N)", "4a", "3a"]],
            "x": [[1, "s1", "axial_section", "sec", "P"]],
            "g": [[1, "construct_plane_section", "sg2", "sec"]],
            "m": [[2, "s1", "lateral_area", "q1", "s1"]],
        },
    )
    _probe(
        "cyl_axial_sec_s1_rect_exact",
        "Cho hình trụ (T) có bán kính đáy bằng 3a và chiều cao bằng 8a. Mặt phẳng (P) đi qua trục của hình trụ cắt hình trụ theo một hình chữ nhật. Tính diện tích toàn phần của hình trụ (T).",
        {
            "v": "r2",
            "s": [[0, "cylinder", "s1", "(T)", "3a", "8a"]],
            "x": [[1, "s1", "axial_section", "sec", "P"]],
            "g": [[1, "construct_plane_section", "sg2", "sec"]],
            "m": [[2, "s1", "area", "q1", "s1"]],
        },
    )
    _probe(
        "cyl_height_before_radius",
        "Cho hình trụ (T) có chiều cao bằng 8a và bán kính đáy bằng 3a. Tính diện tích xung quanh hình trụ (T).",
        {
            "v": "r2",
            "s": [[0, "cylinder", "s1", "(T)", "3a", "8a"]],
            "m": [[1, "s1", "lateral_area", "q1", "s1"]],
        },
    )
    _probe(
        "sphere_area_vol_multi",
        "Cho mặt cầu (S) có bán kính bằng 3a. Tính diện tích mặt cầu và thể tích khối cầu đó.",
        {
            "v": "r2",
            "s": [[0, "sphere", "s1", "(S)", "3a", ""]],
            "m": [[1, "s1", "area", "q1", "s1"], [1, "s1", "volume", "q2", "s1"]],
        },
    )
    _probe(
        "cone_frustum_volume_exact",
        "Cho hình nón cụt có bán kính hai đáy lần lượt bằng 2a và 5a, chiều cao bằng 4a. Tính thể tích khối nón cụt.",
        {
            "v": "r2",
            "s": [[0, "cone_frustum", "s1", "(C)", "2a", "5a", "4a"]],
            "m": [[1, "s1", "volume", "q1", "s1"]],
        },
    )
    _probe(
        "pyr_multi_vol_and_dist_pt_plane",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 3a. Tính thể tích khối chóp S.ABCD và khoảng cách từ A đến mặt phẳng (SBD).",
        {
            "v": "r2",
            "s": [[0, "pyramid", "s1", "S.ABCD"]],
            "p": [
                [0, "s1", "regular_polygon", "ABCD", "4a"],
                [0, "s1", "perpendicular_line_plane", "SA", "ABCD"],
                [0, "s1", "segment_length", "SA", "3a"],
            ],
            "m": [
                [1, "s1", "volume", "q1", "s1"],
                [1, "s1", "dist_pt_plane", "q2", "A", "SBD"],
            ],
        },
    )
    _probe(
        "derived_centroid_dist_pt_plane",
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 3a, BC = 4a, SA vuông góc với (ABC) và SA = 6a. Gọi G là trọng tâm tam giác ABC. Tính khoảng cách từ G đến mặt phẳng (SBC).",
        {
            "v": "r2",
            "s": [[0, "pyramid", "s1", "S.ABC"]],
            "p": [
                [0, "s1", "right_angle", "B", "AC"],
                [0, "s1", "segment_length", "AB", "3a"],
                [0, "s1", "segment_length", "BC", "4a"],
                [0, "s1", "perpendicular_line_plane", "SA", "ABC"],
                [0, "s1", "segment_length", "SA", "6a"],
            ],
            "d": [[1, "centroid", "d1", "ABC"]],
            "m": [[2, "s1", "dist_pt_plane", "q1", "@d1", "SBC"]],
        },
    )
    _probe(
        "undefined_plane_neg",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 3a, SA vuông góc với (ABCD) và SA = 4a. Tính khoảng cách từ A đến mặt phẳng (P).",
        {
            "v": "r2",
            "s": [[0, "pyramid", "s1", "S.ABCD"]],
            "p": [
                [0, "s1", "regular_polygon", "ABCD", "3a"],
                [0, "s1", "perpendicular_line_plane", "SA", "ABCD"],
                [0, "s1", "segment_length", "SA", "4a"],
            ],
            "m": [[1, "s1", "dist_pt_plane", "q1", "A", "P"]],
        },
    )
    _probe(
        "contradictory_right_tri_pyr",
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 5a, BC = 4a, AC = 3a, SA vuông góc với (ABC) và SA = 6a. Tính thể tích khối chóp S.ABC.",
        {
            "v": "r2",
            "s": [[0, "pyramid", "s1", "S.ABC"]],
            "p": [
                [0, "s1", "right_angle", "B", "AC"],
                [0, "s1", "segment_length", "AB", "5a"],
                [0, "s1", "segment_length", "BC", "4a"],
                [0, "s1", "segment_length", "AC", "3a"],
                [0, "s1", "perpendicular_line_plane", "SA", "ABCD"[:3]],
                [0, "s1", "segment_length", "SA", "6a"],
            ],
            "m": [[1, "s1", "volume", "q1", "s1"]],
        },
    )
    _probe(
        "circumscribed_sphere_reg_pyr",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. Mặt cầu (S) ngoại tiếp hình chóp S.ABCD. Tính bán kính mặt cầu (S).",
        {
            "v": "r2",
            "s": [
                [0, "pyramid", "s1", "S.ABCD"],
                [1, "sphere", "s2", "(S)", "", ""],
            ],
            "p": [
                [0, "s1", "regular_polygon", "ABCD", "2a"],
                [0, "s1", "perpendicular_line_plane", "SA", "ABCD"],
                [0, "s1", "segment_length", "SA", "2a"],
            ],
            "r": [[1, "circumscribes", "r1", "s2", "s1"]],
            "m": [[2, "s2", "radius", "q1", "s2"]],
        },
    )


if __name__ == "__main__":
    main()
