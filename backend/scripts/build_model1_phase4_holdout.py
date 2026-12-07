# -*- coding: utf-8 -*-
"""Build and lock the 60-case Phase4-Internal-Holdout-60 (10 required H2 strata x 6).

Pre-eval invariants verified BEFORE running Model 1:
1. Exact mathematical oracle passes `adapter4_route.run_typed_fact_next_v2_route`
   for every positive case (SERVED) and fails-closed for kernel-level negatives.
2. Zero normalized exact text duplicates or 2-gram skeleton Jaccard >= 0.85
   leakage against ALL prior datasets/suites AND Phase 4 corrective experiences.
3. Explicitly distinct from `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any


os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from app.ai import adapter4_route as A4  # noqa: E402
import build_model1_phase3_holdout as BPH3  # noqa: E402


RUN_DIR = (
    REPO_ROOT
    / "docs/evaluation/geometry/runs/model1-capability-closure-reliability-coordinated-integration"
)
INPUTS_DIR = RUN_DIR / "inputs"
HOLDOUT_PATH = INPUTS_DIR / "model1_phase4_internal_holdout.json"
LOCK_PATH = INPUTS_DIR / "model1_phase4_internal_holdout.lock.json"
PHASE3_HOLDOUT_PATH = (
    REPO_ROOT
    / "docs/evaluation/geometry/runs/model1-geometry-knowledge-expansion-adaptive-learning-optimization/inputs/model1_phase3_capability_holdout.json"
)
PHASE4_CORRECTIVE_PATH = RUN_DIR / "corrective_learning/phase4_corrective_experiences.jsonl"


def _solid(
    solid_id: str,
    solid_type: str,
    notation: str,
    quote: str,
    **extras: Any,
) -> dict[str, Any]:
    out: dict[str, Any] = {
        "solid_id": solid_id,
        "solid_type": solid_type,
        "notation": notation,
        "quote": quote,
    }
    out.update(extras)
    return out


def _collect_all_prior_texts() -> dict[str, list[str]]:
    sources = BPH3._collect_prior_texts()
    # Add Phase3-Capability-Holdout-88 (development/regression scope in Phase 4)
    if PHASE3_HOLDOUT_PATH.is_file():
        ph3 = json.loads(PHASE3_HOLDOUT_PATH.read_text(encoding="utf-8")).get("cases") or []
        sources["PHASE3_CAPABILITY_HOLDOUT_88"] = [
            str(c.get("problem_text") or "").strip() for c in ph3 if c.get("problem_text")
        ]
    # Add Phase 4 corrective experiences
    if PHASE4_CORRECTIVE_PATH.is_file():
        p4_texts: list[str] = []
        for ln in PHASE4_CORRECTIVE_PATH.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            obj = json.loads(ln)
            vco = obj.get("verified_corrected_output") or {}
            pt = str(vco.get("problem_text") or "").strip()
            if pt:
                p4_texts.append(pt)
        sources["PHASE4_CORRECTIVE_EXPERIENCES"] = p4_texts
    # Also ensure disjointness from Phase 4 runtime replacement prompts
    rt_extra = [
        "Xét khối chóp K.ABCD trong đó ABCD là hình chữ nhật có AB=3a, AD=6a. Tam giác KAB vuông cân tại K và nằm trong mặt phẳng vuông góc với đáy. Tính thể tích khối chóp K.ABCD.",
        "Xét khối chóp Q.EFGH trong đó EFGH là hình chữ nhật có EF=2a, EH=5a. Tam giác QEF vuông cân tại Q và nằm trong mặt phẳng vuông góc với đáy. Tính thể tích khối chóp Q.EFGH.",
        "Xét khối chóp R.MNPQ trong đó MNPQ là hình chữ nhật có MN=4a, MQ=7a. Tam giác RMN vuông cân tại R và nằm trong mặt phẳng vuông góc với đáy. Tính thể tích khối chóp R.MNPQ.",
        "Xét khối chóp T.KLMN trong đó KLMN là hình chữ nhật có KL=5a, KN=6a. Tam giác TKL vuông cân tại T và nằm trong mặt phẳng vuông góc với đáy. Tính thể tích khối chóp T.KLMN.",
        "Xét khối chóp E.KLMN trong đó KLMN là hình chữ nhật có KL=4a, KN=5a. Tam giác EKL vuông cân tại E và nằm trong mặt phẳng vuông góc với đáy. Tính thể tích khối chóp E.KLMN.",
        "Ai biết làm bài này không: chóp P.EFGH đáy hình chữ nhật, EF = 5, EH = 12, PE ⊥ (EFGH), PE = 4, tính thể tích khối chóp.",
        "Mọi người ơi giúp em: chóp tứ giác đều K.MNPQ cạnh đáy 4, chiều cao 6, tính thể tích.",
        "Em đang làm bài hình hộp chữ nhật MNPQ.M'N'P'Q' có MN = 3, MQ = 5, MM' = 6, cần tính thể tích ạ.",
        "Em đang làm bài hình hộp chữ nhật EFGH.E'F'G'H' có EF = 2, EH = 5, EE' = 9, cần tính thể tích ạ.",
        "Xét khối chóp H.QRST trong đó QRST là hình chữ nhật có QR=3a, QT=4a. Tam giác HQR vuông cân tại H và nằm trong mặt phẳng vuông góc với đáy. Tính thể tích khối chóp H.QRST.",
    ]
    sources["PHASE4_RUNTIME_EXTRA_GENUINE_SLM"] = rt_extra
    return sources


def _build_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []

    def add_pos(
        cid: str,
        stratum: str,
        family: str,
        text: str,
        gold: dict[str, Any],
    ) -> None:
        cases.append({
            "case_id": cid,
            "stratum": stratum,
            "capability_family": family,
            "problem_text": text,
            "expected_outcome": "SERVED",
            "expected_refusal_category": None,
            "gold_typed_facts": gold,
        })

    def add_neg(
        cid: str,
        stratum: str,
        family: str,
        text: str,
        refusal_category: str,
        gold: dict[str, Any] | None = None,
    ) -> None:
        cases.append({
            "case_id": cid,
            "stratum": stratum,
            "capability_family": family,
            "problem_text": text,
            "expected_outcome": "REFUSED",
            "expected_refusal_category": refusal_category,
            "gold_typed_facts": gold,
        })

    # =========================================================================
    # Stratum 1: supported_geometry (6 positives)
    # =========================================================================
    p01 = "Cho hình chóp K.EFG có đáy EFG là tam giác vuông tại F với FE = 5a, FG = 12a. Cạnh bên KE vuông góc với mặt phẳng (EFG) và KE = 7a. Tính thể tích khối chóp K.EFG."
    add_pos("PH4_01", "supported_geometry", "right_triangle_pyramid_vol", p01, BPH3._v2(
        problem_text=p01,
        solids=[_solid("s1", "pyramid", "K.EFG", "Cho hình chóp K.EFG")],
        premises=[
            {"kind": "right_angle", "args": {"vertex": "F", "rays": ["E", "G"]}, "quote": "đáy EFG là tam giác vuông tại F", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["F", "E"], "value": "5a"}, "quote": "FE = 5a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["F", "G"], "value": "12a"}, "quote": "FG = 12a", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["K", "E"], "plane": ["E", "F", "G"]}, "quote": "Cạnh bên KE vuông góc với mặt phẳng (EFG)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["K", "E"], "value": "7a"}, "quote": "KE = 7a", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối chóp K.EFG."}],
    ))

    p02 = "Cho hình chóp tứ giác đều T.PQRS có cạnh đáy bằng 4a và góc giữa cạnh bên TP và mặt đáy (PQRS) bằng 45°. Tính thể tích khối chóp T.PQRS."
    add_pos("PH4_02", "supported_geometry", "regular_square_pyramid_angle", p02, BPH3._v2(
        problem_text=p02,
        solids=[_solid("s1", "pyramid", "T.PQRS", "Cho hình chóp tứ giác đều T.PQRS")],
        premises=[
            {"kind": "regular_pyramid", "args": {"apex": "T", "base": ["P", "Q", "R", "S"]}, "quote": "Cho hình chóp tứ giác đều T.PQRS", "solid_id": "s1"},
            {"kind": "regular_polygon", "args": {"vertices": ["P", "Q", "R", "S"], "side": "4a"}, "quote": "cạnh đáy bằng 4a", "solid_id": "s1"},
            {"kind": "line_plane_angle", "args": {"line": ["T", "P"], "plane": ["P", "Q", "R", "S"], "value": "45", "unit": "deg"}, "quote": "góc giữa cạnh bên TP và mặt đáy (PQRS) bằng 45°", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối chóp T.PQRS."}],
    ))

    p03 = "Cho khối lăng trụ tam giác đều PQR.P'Q'R' có độ dài cạnh đáy bằng 4 và cạnh bên PP' bằng 9. Tính thể tích khối lăng trụ PQR.P'Q'R'."
    add_pos("PH4_03", "supported_geometry", "regular_triangular_prism", p03, BPH3._v2(
        problem_text=p03, length_unit="1",
        solids=[_solid("s1", "prism", "PQR.P'Q'R'", "Cho khối lăng trụ tam giác đều PQR.P'Q'R'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["P", "Q", "R"], "top": ["P'", "Q'", "R'"]}, "quote": "khối lăng trụ tam giác đều PQR.P'Q'R'", "solid_id": "s1"},
            {"kind": "regular_polygon", "args": {"vertices": ["P", "Q", "R"], "side": "4"}, "quote": "khối lăng trụ tam giác đều PQR.P'Q'R' có độ dài cạnh đáy bằng 4", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["P", "P'"], "value": "9"}, "quote": "cạnh bên PP' bằng 9", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối lăng trụ PQR.P'Q'R'."}],
    ))

    p04 = "Cho hình hộp chữ nhật EFGH.E'F'G'H' có EF = 3, EH = 5 và cạnh bên EE' = 7. Tính khoảng cách từ điểm E đến đường thẳng F'H'."
    add_pos("PH4_04", "supported_geometry", "rect_box_distance", p04, BPH3._v2(
        problem_text=p04, length_unit="1",
        solids=[_solid("s1", "prism", "EFGH.E'F'G'H'", "Cho hình hộp chữ nhật EFGH.E'F'G'H'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["E", "F", "G", "H"], "top": ["E'", "F'", "G'", "H'"]}, "quote": "Cho hình hộp chữ nhật EFGH.E'F'G'H'", "solid_id": "s1"},
            {"kind": "rectangle", "args": {"vertices": ["E", "F", "G", "H"]}, "quote": "Cho hình hộp chữ nhật EFGH.E'F'G'H'", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["E", "F"], "value": "3"}, "quote": "EF = 3", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["E", "H"], "value": "5"}, "quote": "EH = 5", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["E", "E'"], "value": "7"}, "quote": "EE' = 7", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "E", "line": ["F'", "H'"]}, "solid_id": "s1", "quote": "Tính khoảng cách từ điểm E đến đường thẳng F'H'."}],
    ))

    p05 = "Cho hình lập phương KLMN.K'L'M'N' có cạnh bằng 3a. Tính khoảng cách từ K đến mặt phẳng (LMN'K') và thể tích khối lập phương KLMN.K'L'M'N'."
    add_pos("PH4_05", "supported_geometry", "cube_plane_dist_vol", p05, BPH3._v2(
        problem_text=p05,
        solids=[_solid("s1", "prism", "KLMN.K'L'M'N'", "Cho hình lập phương KLMN.K'L'M'N'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["K", "L", "M", "N"], "top": ["K'", "L'", "M'", "N'"]}, "quote": "Cho hình lập phương KLMN.K'L'M'N'", "solid_id": "s1"},
            {"kind": "regular_polygon", "args": {"vertices": ["K", "L", "M", "N"], "side": "3a"}, "quote": "Cho hình lập phương KLMN.K'L'M'N' có cạnh bằng 3a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["K", "K'"], "value": "3a"}, "quote": "Cho hình lập phương KLMN.K'L'M'N' có cạnh bằng 3a", "solid_id": "s1"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "K", "plane": ["L", "M", "N'", "K'"]}, "solid_id": "s1", "quote": "Tính khoảng cách từ K đến mặt phẳng (LMN'K')"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "thể tích khối lập phương KLMN.K'L'M'N'."},
        ],
    ))

    p06 = "Cho tứ diện đều PQRS có độ dài cạnh bằng 4a. Gọi M là trung điểm của đoạn RS. Tính độ dài đoạn thẳng PM."
    add_pos("PH4_06", "supported_geometry", "regular_tetrahedron_median", p06, BPH3._v2(
        problem_text=p06,
        solids=[_solid("s1", "pyramid", "P.QRS", "Cho tứ diện đều PQRS")],
        premises=[
            {"kind": "regular_pyramid", "args": {"apex": "P", "base": ["Q", "R", "S"]}, "quote": "Cho tứ diện đều PQRS", "solid_id": "s1"},
            {"kind": "regular_polygon", "args": {"vertices": ["Q", "R", "S"], "side": "4a"}, "quote": "độ dài cạnh bằng 4a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["P", "Q"], "value": "4a"}, "quote": "độ dài cạnh bằng 4a", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "M", "segment": ["R", "S"]}, "quote": "Gọi M là trung điểm của đoạn RS", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"segment": ["P", "M"]}, "solid_id": "s1", "quote": "Tính độ dài đoạn thẳng PM."}],
    ))

    # =========================================================================
    # Stratum 2: newly_supported_capabilities (6 positives, Phase 4 C2/C3/C4)
    # =========================================================================
    p07 = "Cho hình chóp K.EFGH có đáy EFGH là hình thang vuông tại E và H, biết EF = 6a, EH = 3a và GH = 2a. Cạnh bên KE vuông góc với (EFGH) và KE = 4a. Tính thể tích khối chóp K.EFGH."
    add_pos("PH4_07", "newly_supported_capabilities", "right_trapezoid_closed_c3", p07, BPH3._v2(
        problem_text=p07,
        solids=[_solid("s1", "pyramid", "K.EFGH", "Cho hình chóp K.EFGH")],
        premises=[
            {"kind": "right_angle", "args": {"vertex": "E", "rays": ["H", "F"]}, "quote": "đáy EFGH là hình thang vuông tại E và H", "solid_id": "s1"},
            {"kind": "right_angle", "args": {"vertex": "H", "rays": ["E", "G"]}, "quote": "đáy EFGH là hình thang vuông tại E và H", "solid_id": "s1"},
            {"kind": "trapezoid", "args": {"vertices": ["E", "F", "G", "H"], "base_a": ["E", "F"], "base_b": ["H", "G"]}, "quote": "đáy EFGH là hình thang vuông tại E và H, biết EF = 6a, EH = 3a và GH = 2a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["E", "F"], "value": "6a"}, "quote": "EF = 6a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["E", "H"], "value": "3a"}, "quote": "EH = 3a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["G", "H"], "value": "2a"}, "quote": "GH = 2a", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["K", "E"], "plane": ["E", "F", "G", "H"]}, "quote": "Cạnh bên KE vuông góc với (EFGH)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["K", "E"], "value": "4a"}, "quote": "KE = 4a", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối chóp K.EFGH."}],
    ))

    p08 = "Cho hình nón đỉnh K, đáy là đường tròn tâm I, bán kính đáy R = 10 và chiều cao h = 15. Mặt phẳng (Q) song song với đáy và cắt trục KI tại E sao cho KE/KI = 2/5 cắt hình nón theo một đường tròn. Tính bán kính thiết diện."
    add_pos("PH4_08", "newly_supported_capabilities", "c2_cone_axis_point_ratio_radius", p08, BPH3._v2(
        problem_text=p08, length_unit="1",
        solids=[_solid("s1", "cone", "K.I", "Cho hình nón đỉnh K, đáy là đường tròn tâm I, bán kính đáy R = 10 và chiều cao h = 15.", center="I", apex_or_top="K", radius="10", height="15")],
        derived_sections=[{"section_id": "sec1", "plane_name": "Q", "target_solid_id": "s1", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": "2/5", "section_shape": "circle", "through_point": "E", "quote": "Mặt phẳng (Q) song song với đáy và cắt trục KI tại E sao cho KE/KI = 2/5 cắt hình nón theo một đường tròn."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón đỉnh K, đáy là đường tròn tâm I, bán kính đáy R = 10 và chiều cao h = 15."},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Mặt phẳng (Q) song song với đáy và cắt trục KI tại E sao cho KE/KI = 2/5 cắt hình nón theo một đường tròn."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"section_id": "sec1"}, "solid_id": "s1", "quote": "Tính bán kính thiết diện."}],
    ))

    p09 = "Xét hình nón đỉnh H, đáy là đường tròn tâm O, chiều cao HO = 12 và bán kính đáy R = 8. Mặt phẳng (α) song song với mặt phẳng đáy và cắt đường cao HO theo tỉ lệ 1/2 tính từ đỉnh H cắt hình nón theo một đường tròn. Mặt phẳng (α) chia hình nón thành hai phần: một khối nón nhỏ đỉnh H và phần còn lại. Hãy tìm thể tích của phần còn lại của khối nón."
    add_pos("PH4_09", "newly_supported_capabilities", "c2_cone_axis_ratio_frustum_vol", p09, BPH3._v2(
        problem_text=p09, length_unit="1",
        solids=[_solid("s1", "cone", "H.O", "Xét hình nón đỉnh H, đáy là đường tròn tâm O, chiều cao HO = 12 và bán kính đáy R = 8.", center="O", apex_or_top="H", radius="8", height="12")],
        derived_sections=[{"section_id": "sec1", "plane_name": "α", "target_solid_id": "s1", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": "1/2", "section_shape": "circle", "quote": "Mặt phẳng (α) song song với mặt phẳng đáy và cắt đường cao HO theo tỉ lệ 1/2 tính từ đỉnh H cắt hình nón theo một đường tròn."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Xét hình nón đỉnh H, đáy là đường tròn tâm O, chiều cao HO = 12 và bán kính đáy R = 8."},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Mặt phẳng (α) song song với mặt phẳng đáy và cắt đường cao HO theo tỉ lệ 1/2 tính từ đỉnh H cắt hình nón theo một đường tròn."},
            {"goal_id": "sg3", "kind": "construct_derived_solid", "derived_solid_id": "kn", "parent_solid_id": "s1", "target_section_id": "sec1", "apex_ref": "H", "quote": "Mặt phẳng (α) chia hình nón thành hai phần: một khối nón nhỏ đỉnh H và phần còn lại."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "residual_volume", "parent_solid_id": "s1", "cut_solid_id": "kn", "quote": "Hãy tìm thể tích của phần còn lại của khối nón."}],
    ))

    p10 = "Cho hình nón đỉnh T, đáy là đường tròn tâm E, điểm M thuộc đường tròn đáy, chiều cao TE = 8, bán kính đáy EM = 6. Tính diện tích xung quanh của hình nón."
    add_pos("PH4_10", "newly_supported_capabilities", "c3_cone_rim_height_radius_seg", p10, BPH3._v2(
        problem_text=p10, length_unit="1",
        solids=[_solid("s1", "cone", "T.E", "Cho hình nón đỉnh T, đáy là đường tròn tâm E, điểm M thuộc đường tròn đáy, chiều cao TE = 8, bán kính đáy EM = 6.", center="E", apex_or_top="T", rim_point="M", radius="6", height="8")],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "lateral_area", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính diện tích xung quanh của hình nón."}],
    ))

    p11 = "Cho hình trụ (H) có tâm của hai đáy là I và J, điểm K thuộc đường tròn đáy tâm I, chiều cao IJ = 12 và bán kính đáy IK = 4. Tính thể tích khối trụ (H)."
    add_pos("PH4_11", "newly_supported_capabilities", "c3_cylinder_rim_height_radius_seg", p11, BPH3._v2(
        problem_text=p11, length_unit="1",
        solids=[_solid("s1", "cylinder", "(H)", "Cho hình trụ (H) có tâm của hai đáy là I và J, điểm K thuộc đường tròn đáy tâm I, chiều cao IJ = 12 và bán kính đáy IK = 4.", center="I", apex_or_top="J", rim_point="K", radius="4", height="12")],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối trụ (H)."}],
    ))

    p12 = "Cho hình nón đỉnh M, đáy là đường tròn tâm K, bán kính đáy R = 6 và chiều cao h = 8. Gọi (J) là mặt cầu có tâm J ngoại tiếp hình nón M.K. Tính bán kính mặt cầu (J)."
    add_pos("PH4_12", "newly_supported_capabilities", "c4_cone_circum_explicit_center", p12, BPH3._v2(
        problem_text=p12, length_unit="1",
        solids=[
            _solid("s1", "cone", "M.K", "Cho hình nón đỉnh M, đáy là đường tròn tâm K, bán kính đáy R = 6 và chiều cao h = 8.", center="K", apex_or_top="M", radius="6", height="8"),
            _solid("sph1", "sphere", "(J)", "Gọi (J) là mặt cầu có tâm J ngoại tiếp hình nón M.K.", center="J", circumscribes="s1"),
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"solid": "(J)"}, "solid_id": "sph1", "quote": "Tính bán kính mặt cầu (J)."}],
    ))

    # =========================================================================
    # Stratum 3: structural_compositions (6 positives)
    # =========================================================================
    p13 = "Cho hình chóp K.EFG có đáy EFG là tam giác cân tại E, EF = 2a, EG = 2a và góc FEG = 120°. Biết KE vuông góc với mặt phẳng (EFG) và góc giữa mặt phẳng (KFG) và mặt phẳng (EFG) bằng 60°. Tính thể tích khối chóp K.EFG."
    add_pos("PH4_13", "structural_compositions", "isosceles_base_dihedral_height", p13, BPH3._v2(
        problem_text=p13,
        solids=[_solid("s1", "pyramid", "K.EFG", "Cho hình chóp K.EFG")],
        premises=[
            {"kind": "equal_length", "args": {"segment_a": ["E", "F"], "segment_b": ["E", "G"]}, "quote": "đáy EFG là tam giác cân tại E", "solid_id": "s1"},
            {"kind": "vertex_angle", "args": {"vertex": "E", "rays": ["F", "G"], "value": "120", "unit": "deg"}, "quote": "góc FEG = 120°", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["E", "F"], "value": "2a"}, "quote": "EF = 2a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["E", "G"], "value": "2a"}, "quote": "EG = 2a", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["K", "E"], "plane": ["E", "F", "G"]}, "quote": "KE vuông góc với mặt phẳng (EFG)", "solid_id": "s1"},
            {"kind": "plane_plane_angle", "args": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"], "value": "60", "unit": "deg"}, "quote": "góc giữa mặt phẳng (KFG) và mặt phẳng (EFG) bằng 60°", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối chóp K.EFG."}],
    ))

    p14 = "Cho hình chóp M.NPQ có đáy NPQ là tam giác đều cạnh 4a. Gọi H là trung điểm cạnh PQ. Hình chiếu vuông góc của M lên mặt phẳng (NPQ) là H và MH = 2a√3. Tính khoảng cách từ N đến mặt phẳng (MPQ)."
    add_pos("PH4_14", "structural_compositions", "midpoint_projection_dist", p14, BPH3._v2(
        problem_text=p14,
        solids=[_solid("s1", "pyramid", "M.NPQ", "Cho hình chóp M.NPQ")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["N", "P", "Q"], "side": "4a"}, "quote": "đáy NPQ là tam giác đều cạnh 4a", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "H", "segment": ["P", "Q"]}, "quote": "Gọi H là trung điểm cạnh PQ", "solid_id": "s1"},
            {"kind": "orthogonal_projection", "args": {"point": "M", "image": "H", "plane": ["N", "P", "Q"]}, "quote": "Hình chiếu vuông góc của M lên mặt phẳng (NPQ) là H", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["M", "H"], "value": "2a√3"}, "quote": "MH = 2a√3", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "N", "plane": ["M", "P", "Q"]}, "solid_id": "s1", "quote": "Tính khoảng cách từ N đến mặt phẳng (MPQ)."}],
    ))

    p15 = "Cho hình chóp T.DEF có đáy DEF là tam giác đều cạnh 3a. Gọi G là trọng tâm tam giác DEF. Hình chiếu vuông góc của T lên (DEF) là G và góc giữa TE với (DEF) bằng 60°. Gọi M là trung điểm EF. Tính khoảng cách giữa hai đường thẳng TG và DF."
    add_pos("PH4_15", "structural_compositions", "centroid_proj_skew_distance", p15, BPH3._v2(
        problem_text=p15,
        solids=[_solid("s1", "pyramid", "T.DEF", "Cho hình chóp T.DEF")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["D", "E", "F"], "side": "3a"}, "quote": "đáy DEF là tam giác đều cạnh 3a", "solid_id": "s1"},
            {"kind": "centroid", "args": {"point": "G", "polygon": ["D", "E", "F"]}, "quote": "Gọi G là trọng tâm tam giác DEF", "solid_id": "s1"},
            {"kind": "orthogonal_projection", "args": {"point": "T", "image": "G", "plane": ["D", "E", "F"]}, "quote": "Hình chiếu vuông góc của T lên (DEF) là G", "solid_id": "s1"},
            {"kind": "line_plane_angle", "args": {"line": ["T", "E"], "plane": ["D", "E", "F"], "value": "60", "unit": "deg"}, "quote": "góc giữa TE với (DEF) bằng 60°", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "M", "segment": ["E", "F"]}, "quote": "Gọi M là trung điểm EF", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"line1": ["T", "G"], "line2": ["D", "F"]}, "solid_id": "s1", "quote": "Tính khoảng cách giữa hai đường thẳng TG và DF."}],
    ))

    p16 = "Cho hình chóp H.KLMN có đáy KLMN là hình thoi cạnh 4a và góc LKN = 60°. Gọi I là giao điểm của KM và LN. Hình chiếu vuông góc của H lên mặt phẳng (KLMN) là I và HL = 5a. Tính thể tích khối chóp H.KLMN."
    add_pos("PH4_16", "structural_compositions", "rhombus_diag_proj_vol", p16, BPH3._v2(
        problem_text=p16,
        solids=[_solid("s1", "pyramid", "H.KLMN", "Cho hình chóp H.KLMN")],
        premises=[
            {"kind": "rhombus", "args": {"vertices": ["K", "L", "M", "N"], "side": "4a"}, "quote": "đáy KLMN là hình thoi cạnh 4a", "solid_id": "s1"},
            {"kind": "vertex_angle", "args": {"vertex": "K", "rays": ["L", "N"], "value": "60", "unit": "deg"}, "quote": "góc LKN = 60°", "solid_id": "s1"},
            {"kind": "intersect_line_line", "args": {"point": "I", "line1": ["K", "M"], "line2": ["L", "N"]}, "quote": "Gọi I là giao điểm của KM và LN", "solid_id": "s1"},
            {"kind": "orthogonal_projection", "args": {"point": "H", "image": "I", "plane": ["K", "L", "M", "N"]}, "quote": "Hình chiếu vuông góc của H lên mặt phẳng (KLMN) là I", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["H", "L"], "value": "5a"}, "quote": "HL = 5a", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối chóp H.KLMN."}],
    ))

    p17 = "Cho hình lăng trụ EFG.E'F'G' có đáy EFG là tam giác đều cạnh 2a. Gọi M là trung điểm cạnh EF. Hình chiếu vuông góc của E' lên mặt phẳng (EFG) là M và góc giữa E'E với (EFG) bằng 45°. Tính thể tích khối lăng trụ EFG.E'F'G'."
    add_pos("PH4_17", "structural_compositions", "oblique_prism_midpoint_proj_angle", p17, BPH3._v2(
        problem_text=p17,
        solids=[_solid("s1", "prism", "EFG.E'F'G'", "Cho hình lăng trụ EFG.E'F'G'")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["E", "F", "G"], "side": "2a"}, "quote": "đáy EFG là tam giác đều cạnh 2a", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "M", "segment": ["E", "F"]}, "quote": "Gọi M là trung điểm cạnh EF", "solid_id": "s1"},
            {"kind": "orthogonal_projection", "args": {"point": "E'", "image": "M", "plane": ["E", "F", "G"]}, "quote": "Hình chiếu vuông góc của E' lên mặt phẳng (EFG) là M", "solid_id": "s1"},
            {"kind": "line_plane_angle", "args": {"line": ["E'", "E"], "plane": ["E", "F", "G"], "value": "45", "unit": "deg"}, "quote": "góc giữa E'E với (EFG) bằng 45°", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối lăng trụ EFG.E'F'G'."}],
    ))

    p18 = "Cho hình chóp P.EFGH có đáy EFGH là hình vuông cạnh 2a. PE vuông góc với mặt phẳng (EFGH) và PE = 2a√3. Gọi M là trung điểm cạnh PF. Tính thể tích khối chóp P.EFGH, khoảng cách từ E đến (PFG) và góc giữa PG và mặt phẳng (EFGH)."
    add_pos("PH4_18", "structural_compositions", "multi_goal_square_pyramid", p18, BPH3._v2(
        problem_text=p18,
        solids=[_solid("s1", "pyramid", "P.EFGH", "Cho hình chóp P.EFGH")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["E", "F", "G", "H"], "side": "2a"}, "quote": "đáy EFGH là hình vuông cạnh 2a", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["P", "E"], "plane": ["E", "F", "G", "H"]}, "quote": "PE vuông góc với mặt phẳng (EFGH)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["P", "E"], "value": "2a√3"}, "quote": "PE = 2a√3", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "M", "segment": ["P", "F"]}, "quote": "Gọi M là trung điểm cạnh PF", "solid_id": "s1"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối chóp P.EFGH"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "distance", "target": {"point": "E", "plane": ["P", "F", "G"]}, "solid_id": "s1", "quote": "khoảng cách từ E đến (PFG)"},
            {"goal_id": "q3", "kind": "measurement", "goal_type": "angle", "target": {"line": ["P", "G"], "plane": ["E", "F", "G", "H"]}, "solid_id": "s1", "quote": "góc giữa PG và mặt phẳng (EFGH)."},
        ],
    ))

    # =========================================================================
    # Stratum 4: unseen_natural_language (6 positives)
    # =========================================================================
    p19 = "Xét khối chóp M.EFG với ba đoạn thẳng ME, MF, MG từng đôi một vuông góc tại đỉnh M, có ME = 4, MF = 5 và MG = 6. Hãy tìm thể tích của khối chóp M.EFG."
    add_pos("PH4_19", "unseen_natural_language", "pairwise_perp_paraphrase", p19, BPH3._v2(
        problem_text=p19, length_unit="1",
        solids=[_solid("s1", "pyramid", "M.EFG", "khối chóp M.EFG")],
        premises=[
            {"kind": "perpendicular_lines", "args": {"line1": ["M", "E"], "line2": ["M", "F"]}, "quote": "ba đoạn thẳng ME, MF, MG từng đôi một vuông góc tại đỉnh M", "solid_id": "s1"},
            {"kind": "perpendicular_lines", "args": {"line1": ["M", "E"], "line2": ["M", "G"]}, "quote": "ba đoạn thẳng ME, MF, MG từng đôi một vuông góc tại đỉnh M", "solid_id": "s1"},
            {"kind": "perpendicular_lines", "args": {"line1": ["M", "F"], "line2": ["M", "G"]}, "quote": "ba đoạn thẳng ME, MF, MG từng đôi một vuông góc tại đỉnh M", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["M", "E"], "value": "4"}, "quote": "ME = 4", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["M", "F"], "value": "5"}, "quote": "MF = 5", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["M", "G"], "value": "6"}, "quote": "MG = 6", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "tìm thể tích của khối chóp M.EFG."}],
    ))

    p20 = "Hãy tính thể tích khối chóp H.MNP và khoảng cách từ H đến mặt phẳng (MNP), biết đáy MNP vuông tại N, MN = 6a, NP = 8a, HN ⊥ (MNP) và HN = 5a."
    add_pos("PH4_20", "unseen_natural_language", "question_first_biet_unicode_perp", p20, BPH3._v2(
        problem_text=p20,
        solids=[_solid("s1", "pyramid", "H.MNP", "khối chóp H.MNP")],
        premises=[
            {"kind": "right_angle", "args": {"vertex": "N", "rays": ["M", "P"]}, "quote": "đáy MNP vuông tại N", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["M", "N"], "value": "6a"}, "quote": "MN = 6a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["N", "P"], "value": "8a"}, "quote": "NP = 8a", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["H", "N"], "plane": ["M", "N", "P"]}, "quote": "HN ⊥ (MNP)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["H", "N"], "value": "5a"}, "quote": "HN = 5a", "solid_id": "s1"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "tính thể tích khối chóp H.MNP"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "distance", "target": {"point": "H", "plane": ["M", "N", "P"]}, "solid_id": "s1", "quote": "khoảng cách từ H đến mặt phẳng (MNP)"},
        ],
    ))

    p21 = "Cho lăng trụ đứng GHK.G'H'K' có mặt đáy là tam giác vuông cân tại H, biết GH = HK = 3a và độ dài cạnh bên GG' = 4a. Tính thể tích khối lăng trụ GHK.G'H'K'."
    add_pos("PH4_21", "unseen_natural_language", "prism_implicit_base_right_iso", p21, BPH3._v2(
        problem_text=p21,
        solids=[_solid("s1", "prism", "GHK.G'H'K'", "Cho lăng trụ đứng GHK.G'H'K'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["G", "H", "K"], "top": ["G'", "H'", "K'"]}, "quote": "Cho lăng trụ đứng GHK.G'H'K'", "solid_id": "s1"},
            {"kind": "right_angle", "args": {"vertex": "H", "rays": ["G", "K"]}, "quote": "mặt đáy là tam giác vuông cân tại H", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["G", "H"], "value": "3a"}, "quote": "GH = HK = 3a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["H", "K"], "value": "3a"}, "quote": "GH = HK = 3a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["G", "G'"], "value": "4a"}, "quote": "GG' = 4a", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối lăng trụ GHK.G'H'K'."}],
    ))

    p22 = "Cho hình chóp tam giác đều K.PQR có các cạnh đáy bằng 4a và độ dài cạnh bên KP bằng 5a. Tính thể tích khối chóp K.PQR."
    add_pos("PH4_22", "unseen_natural_language", "regular_tri_pyr_side_edge", p22, BPH3._v2(
        problem_text=p22,
        solids=[_solid("s1", "pyramid", "K.PQR", "Cho hình chóp tam giác đều K.PQR")],
        premises=[
            {"kind": "regular_pyramid", "args": {"apex": "K", "base": ["P", "Q", "R"]}, "quote": "Cho hình chóp tam giác đều K.PQR", "solid_id": "s1"},
            {"kind": "regular_polygon", "args": {"vertices": ["P", "Q", "R"], "side": "4a"}, "quote": "Cho hình chóp tam giác đều K.PQR có các cạnh đáy bằng 4a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["K", "P"], "value": "5a"}, "quote": "cạnh bên KP bằng 5a", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối chóp K.PQR."}],
    ))

    p23 = "Một khối hộp chữ nhật RSTU.R'S'T'U' có các cạnh RS = 4, RU = 7 và RR' = 5. Xác định thể tích của khối hộp chữ nhật đó."
    add_pos("PH4_23", "unseen_natural_language", "rect_box_paraphrase_dimensions", p23, BPH3._v2(
        problem_text=p23, length_unit="1",
        solids=[_solid("s1", "prism", "RSTU.R'S'T'U'", "khối hộp chữ nhật RSTU.R'S'T'U'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["R", "S", "T", "U"], "top": ["R'", "S'", "T'", "U'"]}, "quote": "khối hộp chữ nhật RSTU.R'S'T'U'", "solid_id": "s1"},
            {"kind": "rectangle", "args": {"vertices": ["R", "S", "T", "U"]}, "quote": "khối hộp chữ nhật RSTU.R'S'T'U'", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["R", "S"], "value": "4"}, "quote": "RS = 4", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["R", "U"], "value": "7"}, "quote": "RU = 7", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["R", "R'"], "value": "5"}, "quote": "RR' = 5", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Xác định thể tích của khối hộp chữ nhật đó."}],
    ))

    p24 = "Cho hình chóp T.KLM có đáy KLM là tam giác đều cạnh 2a. Gọi G là trọng tâm tam giác KLM, đường thẳng TG vuông góc với mặt phẳng (KLM) và biết TK = 3a. Tính góc giữa đường thẳng TK và mặt phẳng (KLM)."
    add_pos("PH4_24", "unseen_natural_language", "centroid_perp_paraphrase", p24, BPH3._v2(
        problem_text=p24,
        solids=[_solid("s1", "pyramid", "T.KLM", "Cho hình chóp T.KLM")],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["K", "L", "M"], "side": "2a"}, "quote": "đáy KLM là tam giác đều cạnh 2a", "solid_id": "s1"},
            {"kind": "centroid", "args": {"point": "G", "polygon": ["K", "L", "M"]}, "quote": "Gọi G là trọng tâm tam giác KLM", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["T", "G"], "plane": ["K", "L", "M"]}, "quote": "đường thẳng TG vuông góc với mặt phẳng (KLM)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["T", "K"], "value": "3a"}, "quote": "TK = 3a", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "angle", "target": {"line": ["T", "K"], "plane": ["K", "L", "M"]}, "solid_id": "s1", "quote": "Tính góc giữa đường thẳng TK và mặt phẳng (KLM)."}],
    ))

    # =========================================================================
    # Stratum 5: multiple_solids (6 positives)
    # =========================================================================
    p25 = "Cho hình chóp K.EFG có đáy EFG là tam giác vuông tại F với EF = 6, FG = 8, cạnh bên KE vuông góc với mặt phẳng (EFG) và KE = 10. Gọi (I) là mặt cầu có tâm I ngoại tiếp hình chóp K.EFG. Tính bán kính mặt cầu (I)."
    add_pos("PH4_25", "multiple_solids", "pyramid_hosted_circum_sphere", p25, BPH3._v2(
        problem_text=p25, length_unit="1",
        solids=[
            _solid("s1", "pyramid", "K.EFG", "Cho hình chóp K.EFG"),
            _solid("sph1", "sphere", "(I)", "Gọi (I) là mặt cầu có tâm I ngoại tiếp hình chóp K.EFG.", center="I", circumscribes="s1"),
        ],
        premises=[
            {"kind": "right_angle", "args": {"vertex": "F", "rays": ["E", "G"]}, "quote": "đáy EFG là tam giác vuông tại F", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["E", "F"], "value": "6"}, "quote": "EF = 6", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["F", "G"], "value": "8"}, "quote": "FG = 8", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["K", "E"], "plane": ["E", "F", "G"]}, "quote": "cạnh bên KE vuông góc với mặt phẳng (EFG)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["K", "E"], "value": "10"}, "quote": "KE = 10", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"solid": "(I)"}, "solid_id": "sph1", "quote": "Tính bán kính mặt cầu (I)."}],
    ))

    p26 = "Cho hình lăng trụ đứng PQR.P'Q'R' có đáy PQR là tam giác vuông tại P, PQ = 5a, PR = 12a và PP' = 12a. Tính thể tích khối cầu ngoại tiếp hình lăng trụ PQR.P'Q'R'."
    add_pos("PH4_26", "multiple_solids", "right_prism_circum_sphere_vol", p26, BPH3._v2(
        problem_text=p26,
        solids=[
            _solid("s1", "prism", "PQR.P'Q'R'", "Cho hình lăng trụ đứng PQR.P'Q'R'"),
            _solid("sph1", "sphere", "()", "khối cầu ngoại tiếp hình lăng trụ PQR.P'Q'R'", circumscribes="s1"),
        ],
        premises=[
            {"kind": "right_prism", "args": {"base": ["P", "Q", "R"], "top": ["P'", "Q'", "R'"]}, "quote": "Cho hình lăng trụ đứng PQR.P'Q'R'", "solid_id": "s1"},
            {"kind": "right_angle", "args": {"vertex": "P", "rays": ["Q", "R"]}, "quote": "đáy PQR là tam giác vuông tại P", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["P", "Q"], "value": "5a"}, "quote": "PQ = 5a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["P", "R"], "value": "12a"}, "quote": "PR = 12a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["P", "P'"], "value": "12a"}, "quote": "PP' = 12a", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "()"}, "solid_id": "sph1", "quote": "Tính thể tích khối cầu ngoại tiếp hình lăng trụ PQR.P'Q'R'."}],
    ))

    p27 = "Cho hình chóp tứ giác đều H.EFGK có cạnh đáy bằng 4a. Gọi O là giao điểm của EG và FK, chiều cao HO = 2a√2. Tính bán kính mặt cầu ngoại tiếp hình chóp H.EFGK và diện tích mặt cầu đó."
    add_pos("PH4_27", "multiple_solids", "regular_pyramid_circum_sphere_area", p27, BPH3._v2(
        problem_text=p27,
        solids=[
            _solid("s1", "pyramid", "H.EFGK", "Cho hình chóp tứ giác đều H.EFGK"),
            _solid("sph1", "sphere", "()", "mặt cầu ngoại tiếp hình chóp H.EFGK", circumscribes="s1"),
        ],
        premises=[
            {"kind": "regular_pyramid", "args": {"apex": "H", "base": ["E", "F", "G", "K"]}, "quote": "Cho hình chóp tứ giác đều H.EFGK", "solid_id": "s1"},
            {"kind": "regular_polygon", "args": {"vertices": ["E", "F", "G", "K"], "side": "4a"}, "quote": "Cho hình chóp tứ giác đều H.EFGK có cạnh đáy bằng 4a", "solid_id": "s1"},
            {"kind": "intersect_line_line", "args": {"point": "O", "line1": ["E", "G"], "line2": ["F", "K"]}, "quote": "Gọi O là giao điểm của EG và FK", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["H", "O"], "value": "2a√2"}, "quote": "chiều cao HO = 2a√2", "solid_id": "s1"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"solid": "()"}, "solid_id": "sph1", "quote": "Tính bán kính mặt cầu ngoại tiếp hình chóp H.EFGK"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "area", "target": {"solid": "()"}, "solid_id": "sph1", "quote": "diện tích mặt cầu đó."},
        ],
    ))

    p28 = "Cho hình lập phương MNPQ.M'N'P'Q' có cạnh bằng 6. Tính diện tích mặt cầu ngoại tiếp hình lập phương MNPQ.M'N'P'Q'."
    add_pos("PH4_28", "multiple_solids", "cube_circum_sphere_area", p28, BPH3._v2(
        problem_text=p28, length_unit="1",
        solids=[
            _solid("s1", "prism", "MNPQ.M'N'P'Q'", "Cho hình lập phương MNPQ.M'N'P'Q'"),
            _solid("sph1", "sphere", "()", "mặt cầu ngoại tiếp hình lập phương MNPQ.M'N'P'Q'", circumscribes="s1"),
        ],
        premises=[
            {"kind": "right_prism", "args": {"base": ["M", "N", "P", "Q"], "top": ["M'", "N'", "P'", "Q'"]}, "quote": "Cho hình lập phương MNPQ.M'N'P'Q'", "solid_id": "s1"},
            {"kind": "regular_polygon", "args": {"vertices": ["M", "N", "P", "Q"], "side": "6"}, "quote": "Cho hình lập phương MNPQ.M'N'P'Q' có cạnh bằng 6", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["M", "M'"], "value": "6"}, "quote": "Cho hình lập phương MNPQ.M'N'P'Q' có cạnh bằng 6", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"solid": "()"}, "solid_id": "sph1", "quote": "Tính diện tích mặt cầu ngoại tiếp hình lập phương MNPQ.M'N'P'Q'."}],
    ))

    p29 = "Cho hình hộp chữ nhật DEFG.D'E'F'G' có DE = 2a, DG = 4a và DD' = 4a. Gọi (K) là mặt cầu có tâm K ngoại tiếp hình hộp chữ nhật DEFG.D'E'F'G'. Tính bán kính mặt cầu (K)."
    add_pos("PH4_29", "multiple_solids", "rect_box_hosted_circum_sphere", p29, BPH3._v2(
        problem_text=p29,
        solids=[
            _solid("s1", "prism", "DEFG.D'E'F'G'", "Cho hình hộp chữ nhật DEFG.D'E'F'G'"),
            _solid("sph1", "sphere", "(K)", "Gọi (K) là mặt cầu có tâm K ngoại tiếp hình hộp chữ nhật DEFG.D'E'F'G'.", center="K", circumscribes="s1"),
        ],
        premises=[
            {"kind": "right_prism", "args": {"base": ["D", "E", "F", "G"], "top": ["D'", "E'", "F'", "G'"]}, "quote": "Cho hình hộp chữ nhật DEFG.D'E'F'G'", "solid_id": "s1"},
            {"kind": "rectangle", "args": {"vertices": ["D", "E", "F", "G"]}, "quote": "Cho hình hộp chữ nhật DEFG.D'E'F'G'", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["D", "E"], "value": "2a"}, "quote": "DE = 2a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["D", "G"], "value": "4a"}, "quote": "DG = 4a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["D", "D'"], "value": "4a"}, "quote": "DD' = 4a", "solid_id": "s1"},
        ],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"solid": "(K)"}, "solid_id": "sph1", "quote": "Tính bán kính mặt cầu (K)."}],
    ))

    p30 = "Cho hình nón (T) đỉnh P tâm đáy Q, bán kính đáy bằng 9 và chiều cao PQ = 12. Mặt phẳng (α) song song với đáy và cắt trục PQ theo tỉ lệ 1/3 tính từ đỉnh P cắt hình nón theo một đường tròn. Mặt phẳng (α) chia hình nón thành một khối nón nhỏ đỉnh P và một khối nón cụt. Tính tỉ số thể tích của khối nón nhỏ và khối nón đã cho."
    add_pos("PH4_30", "multiple_solids", "cone_derived_subsolid_ratio", p30, BPH3._v2(
        problem_text=p30, length_unit="1",
        solids=[_solid("T", "cone", "(T)", "Cho hình nón (T) đỉnh P tâm đáy Q, bán kính đáy bằng 9 và chiều cao PQ = 12.", center="Q", apex_or_top="P", radius="9", height="12")],
        derived_sections=[{"section_id": "sec1", "plane_name": "α", "target_solid_id": "T", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": "1/3", "section_shape": "circle", "quote": "Mặt phẳng (α) song song với đáy và cắt trục PQ theo tỉ lệ 1/3 tính từ đỉnh P cắt hình nón theo một đường tròn."}],
        simulation_goals=[
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "T", "quote": "Cho hình nón (T) đỉnh P tâm đáy Q, bán kính đáy bằng 9 và chiều cao PQ = 12."},
            {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Mặt phẳng (α) song song với đáy và cắt trục PQ theo tỉ lệ 1/3 tính từ đỉnh P cắt hình nón theo một đường tròn."},
            {"goal_id": "sg3", "kind": "construct_derived_solid", "derived_solid_id": "kn", "parent_solid_id": "T", "target_section_id": "sec1", "apex_ref": "P", "quote": "Mặt phẳng (α) chia hình nón thành một khối nón nhỏ đỉnh P và một khối nón cụt."},
        ],
        math_goals=[{"goal_id": "q1", "kind": "volume_ratio", "numerator_solid_id": "kn", "denominator_solid_id": "T", "quote": "Tính tỉ số thể tích của khối nón nhỏ và khối nón đã cho."}],
    ))

    # =========================================================================
    # Stratum 6: long_premises (6 positives)
    # =========================================================================
    p31 = (
        "Cho hình chóp K.MNPQ có đáy MNPQ là hình chữ nhật có tâm I là giao điểm của MP và NQ. Biết độ dài MN = 3a và độ dài MQ = 4a. "
        "Cạnh bên KM vuông góc với mặt phẳng (MNPQ) và có độ dài KM = 5a. Gọi E là trung điểm của cạnh KN. "
        "Gọi F là trung điểm của cạnh KP. Tính thể tích khối chóp K.MNPQ. Tính khoảng cách từ M đến mặt phẳng (KPQ). "
        "Tính góc giữa đường thẳng KN và mặt phẳng (MNPQ)."
    )
    add_pos("PH4_31", "long_premises", "long_rect_pyramid_8clauses", p31, BPH3._v2(
        problem_text=p31,
        solids=[_solid("s1", "pyramid", "K.MNPQ", "Cho hình chóp K.MNPQ")],
        premises=[
            {"kind": "rectangle", "args": {"vertices": ["M", "N", "P", "Q"]}, "quote": "đáy MNPQ là hình chữ nhật", "solid_id": "s1"},
            {"kind": "intersect_line_line", "args": {"point": "I", "line1": ["M", "P"], "line2": ["N", "Q"]}, "quote": "tâm I là giao điểm của MP và NQ", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["M", "N"], "value": "3a"}, "quote": "MN = 3a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["M", "Q"], "value": "4a"}, "quote": "MQ = 4a", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["K", "M"], "plane": ["M", "N", "P", "Q"]}, "quote": "Cạnh bên KM vuông góc với mặt phẳng (MNPQ)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["K", "M"], "value": "5a"}, "quote": "KM = 5a", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "E", "segment": ["K", "N"]}, "quote": "Gọi E là trung điểm của cạnh KN", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "F", "segment": ["K", "P"]}, "quote": "Gọi F là trung điểm của cạnh KP", "solid_id": "s1"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối chóp K.MNPQ."},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "distance", "target": {"point": "M", "plane": ["K", "P", "Q"]}, "solid_id": "s1", "quote": "Tính khoảng cách từ M đến mặt phẳng (KPQ)."},
            {"goal_id": "q3", "kind": "measurement", "goal_type": "angle", "target": {"line": ["K", "N"], "plane": ["M", "N", "P", "Q"]}, "solid_id": "s1", "quote": "Tính góc giữa đường thẳng KN và mặt phẳng (MNPQ)."},
        ],
    ))

    p32 = (
        "Cho hình lăng trụ đứng HIK.H'I'K' có đáy HIK là tam giác vuông tại H. Biết HI = 6, HK = 8 và cạnh bên HH' = 10. "
        "Gọi E là trung điểm của cạnh IK. Gọi F là trung điểm của cạnh HH'. Gọi G là trung điểm của cạnh H'K'. "
        "Tính thể tích khối lăng trụ HIK.H'I'K'. Tính độ dài đoạn thẳng EF. Tính khoảng cách từ H đến mặt phẳng (II'K'K)."
    )
    add_pos("PH4_32", "long_premises", "long_right_prism_9clauses", p32, BPH3._v2(
        problem_text=p32, length_unit="1",
        solids=[_solid("s1", "prism", "HIK.H'I'K'", "Cho hình lăng trụ đứng HIK.H'I'K'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["H", "I", "K"], "top": ["H'", "I'", "K'"]}, "quote": "Cho hình lăng trụ đứng HIK.H'I'K'", "solid_id": "s1"},
            {"kind": "right_angle", "args": {"vertex": "H", "rays": ["I", "K"]}, "quote": "đáy HIK là tam giác vuông tại H", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["H", "I"], "value": "6"}, "quote": "HI = 6", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["H", "K"], "value": "8"}, "quote": "HK = 8", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["H", "H'"], "value": "10"}, "quote": "HH' = 10", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "E", "segment": ["I", "K"]}, "quote": "Gọi E là trung điểm của cạnh IK", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "F", "segment": ["H", "H'"]}, "quote": "Gọi F là trung điểm của cạnh HH'", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "G", "segment": ["H'", "K'"]}, "quote": "Gọi G là trung điểm của cạnh H'K'", "solid_id": "s1"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối lăng trụ HIK.H'I'K'."},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "distance", "target": {"segment": ["E", "F"]}, "solid_id": "s1", "quote": "Tính độ dài đoạn thẳng EF."},
            {"goal_id": "q3", "kind": "measurement", "goal_type": "distance", "target": {"point": "H", "plane": ["I", "I'", "K'", "K"]}, "solid_id": "s1", "quote": "Tính khoảng cách từ H đến mặt phẳng (II'K'K)."},
        ],
    ))

    p33 = (
        "Cho hình chóp tứ giác đều T.EFGH có cạnh đáy bằng 4a. Gọi I là giao điểm của EG và FH. "
        "Biết độ dài đường cao TI = 4a√3. Gọi P là trung điểm của cạnh TE. Gọi Q là trung điểm của cạnh FG. "
        "Tính thể tích khối chóp T.EFGH. Tính độ dài đoạn thẳng PQ. Tính góc giữa cạnh bên TG và mặt phẳng (EFGH)."
    )
    add_pos("PH4_33", "long_premises", "long_regular_pyramid_8clauses", p33, BPH3._v2(
        problem_text=p33,
        solids=[_solid("s1", "pyramid", "T.EFGH", "Cho hình chóp tứ giác đều T.EFGH")],
        premises=[
            {"kind": "regular_pyramid", "args": {"apex": "T", "base": ["E", "F", "G", "H"]}, "quote": "Cho hình chóp tứ giác đều T.EFGH", "solid_id": "s1"},
            {"kind": "regular_polygon", "args": {"vertices": ["E", "F", "G", "H"], "side": "4a"}, "quote": "Cho hình chóp tứ giác đều T.EFGH có cạnh đáy bằng 4a", "solid_id": "s1"},
            {"kind": "intersect_line_line", "args": {"point": "I", "line1": ["E", "G"], "line2": ["F", "H"]}, "quote": "Gọi I là giao điểm của EG và FH", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["T", "I"], "value": "4a√3"}, "quote": "TI = 4a√3", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "P", "segment": ["T", "E"]}, "quote": "Gọi P là trung điểm của cạnh TE", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "Q", "segment": ["F", "G"]}, "quote": "Gọi Q là trung điểm của cạnh FG", "solid_id": "s1"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối chóp T.EFGH."},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "distance", "target": {"segment": ["P", "Q"]}, "solid_id": "s1", "quote": "Tính độ dài đoạn thẳng PQ."},
            {"goal_id": "q3", "kind": "measurement", "goal_type": "angle", "target": {"line": ["T", "G"], "plane": ["E", "F", "G", "H"]}, "solid_id": "s1", "quote": "Tính góc giữa cạnh bên TG và mặt phẳng (EFGH)."},
        ],
    ))

    p34 = (
        "Cho hình lập phương PQRS.P'Q'R'S' có độ dài cạnh bằng 4a. Gọi I là trung điểm của cạnh PQ. "
        "Gọi J là trung điểm của cạnh QR. Gọi K là trung điểm của cạnh PP'. Gọi L là trung điểm của cạnh Q'R'. "
        "Tính thể tích khối lập phương PQRS.P'Q'R'S'. Tính khoảng cách giữa đường thẳng IK và đường thẳng P'Q. "
        "Tính khoảng cách từ điểm R đến mặt phẳng (P'SQ)."
    )
    add_pos("PH4_34", "long_premises", "long_cube_multi_midpoint_9clauses", p34, BPH3._v2(
        problem_text=p34,
        solids=[_solid("s1", "prism", "PQRS.P'Q'R'S'", "Cho hình lập phương PQRS.P'Q'R'S'")],
        premises=[
            {"kind": "right_prism", "args": {"base": ["P", "Q", "R", "S"], "top": ["P'", "Q'", "R'", "S'"]}, "quote": "Cho hình lập phương PQRS.P'Q'R'S'", "solid_id": "s1"},
            {"kind": "regular_polygon", "args": {"vertices": ["P", "Q", "R", "S"], "side": "4a"}, "quote": "Cho hình lập phương PQRS.P'Q'R'S' có độ dài cạnh bằng 4a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["P", "P'"], "value": "4a"}, "quote": "Cho hình lập phương PQRS.P'Q'R'S' có độ dài cạnh bằng 4a", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "I", "segment": ["P", "Q"]}, "quote": "Gọi I là trung điểm của cạnh PQ", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "J", "segment": ["Q", "R"]}, "quote": "Gọi J là trung điểm của cạnh QR", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "K", "segment": ["P", "P'"]}, "quote": "Gọi K là trung điểm của cạnh PP'", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "L", "segment": ["Q'", "R'"]}, "quote": "Gọi L là trung điểm của cạnh Q'R'", "solid_id": "s1"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối lập phương PQRS.P'Q'R'S'."},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "distance", "target": {"line1": ["I", "K"], "line2": ["P'", "Q"]}, "solid_id": "s1", "quote": "Tính khoảng cách giữa đường thẳng IK và đường thẳng P'Q."},
            {"goal_id": "q3", "kind": "measurement", "goal_type": "distance", "target": {"point": "R", "plane": ["P'", "S", "Q"]}, "solid_id": "s1", "quote": "Tính khoảng cách từ điểm R đến mặt phẳng (P'SQ)."},
        ],
    ))

    p35 = (
        "Cho hình chóp K.EFG có đáy EFG là tam giác vuông tại E, biết EF = 3a và EG = 4a. "
        "Gọi H là trung điểm của cạnh FG. Biết KH vuông góc với mặt phẳng (EFG) và góc giữa KF với (EFG) bằng 60°. "
        "Gọi M là trung điểm của cạnh KE. Gọi N là trung điểm của cạnh KG. "
        "Tính thể tích khối chóp K.EFG và tính khoảng cách từ E đến mặt phẳng (KFG)."
    )
    add_pos("PH4_35", "long_premises", "long_tri_pyr_hyp_proj_angle", p35, BPH3._v2(
        problem_text=p35,
        solids=[_solid("s1", "pyramid", "K.EFG", "Cho hình chóp K.EFG")],
        premises=[
            {"kind": "right_angle", "args": {"vertex": "E", "rays": ["F", "G"]}, "quote": "đáy EFG là tam giác vuông tại E", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["E", "F"], "value": "3a"}, "quote": "EF = 3a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["E", "G"], "value": "4a"}, "quote": "EG = 4a", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "H", "segment": ["F", "G"]}, "quote": "Gọi H là trung điểm của cạnh FG", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["K", "H"], "plane": ["E", "F", "G"]}, "quote": "KH vuông góc với mặt phẳng (EFG)", "solid_id": "s1"},
            {"kind": "line_plane_angle", "args": {"line": ["K", "F"], "plane": ["E", "F", "G"], "value": "60", "unit": "deg"}, "quote": "góc giữa KF với (EFG) bằng 60°", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "M", "segment": ["K", "E"]}, "quote": "Gọi M là trung điểm của cạnh KE", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "N", "segment": ["K", "G"]}, "quote": "Gọi N là trung điểm của cạnh KG", "solid_id": "s1"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối chóp K.EFG"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "distance", "target": {"point": "E", "plane": ["K", "F", "G"]}, "solid_id": "s1", "quote": "tính khoảng cách từ E đến mặt phẳng (KFG)."},
        ],
    ))

    p36 = (
        "Cho hình chóp M.PQRS có đáy PQRS là hình thang vuông tại P và Q, biết PQ = 2a, PS = 4a và QR = 2a. "
        "Cạnh bên MP vuông góc với mặt phẳng (PQRS) và độ dài MP = 3a. Gọi I là trung điểm của cạnh MS. "
        "Gọi J là trung điểm của cạnh MR. Tính thể tích khối chóp M.PQRS và khoảng cách từ P đến mặt phẳng (MRS)."
    )
    add_pos("PH4_36", "long_premises", "long_trapezoid_pyr_multi_goal", p36, BPH3._v2(
        problem_text=p36,
        solids=[_solid("s1", "pyramid", "M.PQRS", "Cho hình chóp M.PQRS")],
        premises=[
            {"kind": "right_angle", "args": {"vertex": "P", "rays": ["Q", "S"]}, "quote": "đáy PQRS là hình thang vuông tại P và Q", "solid_id": "s1"},
            {"kind": "right_angle", "args": {"vertex": "Q", "rays": ["P", "R"]}, "quote": "đáy PQRS là hình thang vuông tại P và Q", "solid_id": "s1"},
            {"kind": "trapezoid", "args": {"vertices": ["P", "Q", "R", "S"], "base_a": ["P", "S"], "base_b": ["Q", "R"]}, "quote": "đáy PQRS là hình thang vuông tại P và Q, biết PQ = 2a, PS = 4a và QR = 2a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["P", "Q"], "value": "2a"}, "quote": "PQ = 2a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["P", "S"], "value": "4a"}, "quote": "PS = 4a", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["Q", "R"], "value": "2a"}, "quote": "QR = 2a", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["M", "P"], "plane": ["P", "Q", "R", "S"]}, "quote": "Cạnh bên MP vuông góc với mặt phẳng (PQRS)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["M", "P"], "value": "3a"}, "quote": "MP = 3a", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "I", "segment": ["M", "S"]}, "quote": "Gọi I là trung điểm của cạnh MS", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "J", "segment": ["M", "R"]}, "quote": "Gọi J là trung điểm của cạnh MR", "solid_id": "s1"},
        ],
        math_goals=[
            {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối chóp M.PQRS"},
            {"goal_id": "q2", "kind": "measurement", "goal_type": "distance", "target": {"point": "P", "plane": ["M", "R", "S"]}, "solid_id": "s1", "quote": "khoảng cách từ P đến mặt phẳng (MRS)."},
        ],
    ))

    # =========================================================================
    # Stratum 7: hard_negatives (6 negatives)
    # =========================================================================
    add_neg(
        "PH4_37", "hard_negatives", "conditional_clause_trap",
        "Cho hình chóp K.EFG có đáy EFG là tam giác đều cạnh 3a, KE vuông góc với (EFG) và KE = 4a khi biết khoảng cách từ E đến (KFG) lớn hơn 2a. Tính thể tích khối chóp K.EFG.",
        "CONDITIONAL_CLAUSE",
    )
    add_neg(
        "PH4_38", "hard_negatives", "negated_perpendicular_trap",
        "Cho hình chóp H.MNP có đáy MNP là tam giác vuông tại M, MN = 3a, MP = 4a, không phải HM vuông góc với (MNP) và HM = 5a. Tính thể tích khối chóp H.MNP.",
        "NEGATED_PREMISE",
    )
    add_neg(
        "PH4_39", "hard_negatives", "ambiguous_foot_in_interior",
        "Cho hình chóp P.KLM có đáy KLM là tam giác đều cạnh 4a. Hình chiếu vuông góc của P lên (KLM) nằm bên trong tam giác KLM và các cạnh bên hợp với đáy một góc nào đó chưa rõ. Tính thể tích khối chóp P.KLM.",
        "MISSING_DATA",
    )
    add_neg(
        "PH4_40", "hard_negatives", "sphere_tangent_plane_no_sec_circle",
        "Cho mặt cầu (T) tâm J bán kính R = 6. Mặt phẳng (P) cách tâm J một khoảng bằng 6 cắt mặt cầu theo một đường tròn bán kính dương. Tính diện tích thiết diện.",
        "INVALID_DATA",
        BPH3._v2(
            problem_text="Cho mặt cầu (T) tâm J bán kính R = 6. Mặt phẳng (P) cách tâm J một khoảng bằng 6 cắt mặt cầu theo một đường tròn bán kính dương. Tính diện tích thiết diện.",
            length_unit="1",
            solids=[_solid("SPH", "sphere", "(T)", "Cho mặt cầu (T) tâm J bán kính R = 6.", center="J", radius="6")],
            derived_sections=[{"section_id": "sec1", "plane_name": "P", "target_solid_id": "SPH", "plane_kind": "at_distance_from_center", "distance_from_center": "6", "section_shape": "circle", "quote": "Mặt phẳng (P) cách tâm J một khoảng bằng 6 cắt mặt cầu theo một đường tròn bán kính dương."}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "sec1"}, "solid_id": "SPH", "quote": "Tính diện tích thiết diện."}],
        ),
    )
    add_neg(
        "PH4_41", "hard_negatives", "ambiguous_lateral_edge_without_equality",
        "Cho hình chóp T.EFG có đáy EFG là tam giác vuông tại E, EF = 3a, EG = 4a và biết độ dài TE = 5a nhưng không cho vị trí hình chiếu của T lên đáy. Tính thể tích khối chóp T.EFG.",
        "MISSING_DATA",
    )
    add_neg(
        "PH4_42", "hard_negatives", "disjoint_parallel_section_outside_cone",
        "Cho hình nón (M) đỉnh P tâm đáy Q bán kính R = 5 và chiều cao PQ = 8. Mặt phẳng (α) song song với đáy và cách đáy một khoảng bằng 10 cắt hình nón theo thiết diện. Tính bán kính thiết diện.",
        "INVALID_DATA",
        BPH3._v2(
            problem_text="Cho hình nón (M) đỉnh P tâm đáy Q bán kính R = 5 và chiều cao PQ = 8. Mặt phẳng (α) song song với đáy và cách đáy một khoảng bằng 10 cắt hình nón theo thiết diện. Tính bán kính thiết diện.",
            length_unit="1",
            solids=[_solid("M", "cone", "(M)", "Cho hình nón (M) đỉnh P tâm đáy Q bán kính R = 5 và chiều cao PQ = 8.", center="Q", apex_or_top="P", radius="5", height="8")],
            derived_sections=[{"section_id": "sec1", "plane_name": "α", "target_solid_id": "M", "plane_kind": "parallel_to_base_at_distance", "distance_from_base": "10", "section_shape": "circle", "quote": "Mặt phẳng (α) song song với đáy và cách đáy một khoảng bằng 10 cắt hình nón theo thiết diện."}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"section_id": "sec1"}, "solid_id": "M", "quote": "Tính bán kính thiết diện."}],
        ),
    )

    # =========================================================================
    # Stratum 8: missing_information (6 negatives)
    # =========================================================================
    add_neg(
        "PH4_43", "missing_information", "pyramid_missing_height",
        "Xét khối chóp tứ giác K.EFGH có đáy EFGH là hình thoi cạnh 5a, biết KE vuông góc với mặt phẳng đáy nhưng chưa nêu góc của hình thoi hay độ dài đường cao KE. Tính thể tích khối chóp K.EFGH.",
        "MISSING_DATA",
    )
    add_neg(
        "PH4_44", "missing_information", "right_prism_missing_lateral_edge",
        "Cho hình lăng trụ xiên EFG.E'F'G' có đáy EFG là tam giác đều cạnh 4a và độ dài cạnh bên EE' = 6a nhưng chưa cho góc nghiêng giữa cạnh bên với mặt đáy. Xác định thể tích khối lăng trụ EFG.E'F'G'.",
        "MISSING_DATA",
    )
    add_neg(
        "PH4_45", "missing_information", "cylinder_missing_height",
        "Cho hình trụ (T) có tâm hai đáy là I và J, bán kính đáy bằng 5a. Tính diện tích xung quanh hình trụ (T).",
        "MISSING_DATA",
    )
    add_neg(
        "PH4_46", "missing_information", "sphere_missing_radius",
        "Cho mặt cầu (K) tâm I trong không gian. Tính diện tích mặt cầu (K) và thể tích khối cầu (K).",
        "MISSING_DATA",
    )
    add_neg(
        "PH4_47", "missing_information", "cone_missing_height_and_slant",
        "Cho hình nón (H) có đỉnh T, tâm đáy E và bán kính đáy R = 7. Tính thể tích khối nón (H).",
        "MISSING_DATA",
    )
    add_neg(
        "PH4_48", "missing_information", "rect_box_missing_third_edge",
        "Cho hình chóp K.MNPQ có hai đường chéo đáy MP = 6a, NQ = 8a vuông góc với nhau và chưa cho độ cao hạ từ đỉnh K. Xác định thể tích khối chóp K.MNPQ.",
        "MISSING_DATA",
    )

    # =========================================================================
    # Stratum 9: contradictory_information (6 negatives)
    # =========================================================================
    add_neg(
        "PH4_49", "contradictory_information", "equilateral_and_right_triangle",
        "Cho hình chóp K.MNP có đáy MNP là tam giác đều cạnh 3a đồng thời vuông tại M, cạnh bên KM vuông góc với (MNP) và KM = 4a. Tính thể tích khối chóp K.MNP.",
        "INVALID_DATA",
        BPH3._v2(
            problem_text="Cho hình chóp K.MNP có đáy MNP là tam giác đều cạnh 3a đồng thời vuông tại M, cạnh bên KM vuông góc với (MNP) và KM = 4a. Tính thể tích khối chóp K.MNP.",
            solids=[_solid("s1", "pyramid", "K.MNP", "Cho hình chóp K.MNP")],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["M", "N", "P"], "side": "3a"}, "quote": "đáy MNP là tam giác đều cạnh 3a", "solid_id": "s1"},
                {"kind": "right_angle", "args": {"vertex": "M", "rays": ["N", "P"]}, "quote": "đồng thời vuông tại M", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["K", "M"], "plane": ["M", "N", "P"]}, "quote": "cạnh bên KM vuông góc với (MNP)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["K", "M"], "value": "4a"}, "quote": "KM = 4a", "solid_id": "s1"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối chóp K.MNP."}],
        ),
    )
    add_neg(
        "PH4_50", "contradictory_information", "negative_edge_length",
        "Cho hình chóp P.DEF có đáy DEF là tam giác vuông tại D, DE = 3a, DF = 4a, cạnh bên PD vuông góc với (DEF) và PD = -5a. Tính thể tích khối chóp P.DEF.",
        "INVALID_DATA",
    )
    add_neg(
        "PH4_51", "contradictory_information", "sphere_sec_dist_exceeds_radius",
        "Xét khối cầu (M) tâm J có bán kính R = 4. Một mặt phẳng (Q) cách tâm J một khoảng bằng 7 nhưng vẫn cho cắt khối cầu (M) theo một thiết diện đường tròn bán kính dương. Hãy tìm diện tích đường tròn thiết diện đó.",
        "INVALID_DATA",
        BPH3._v2(
            problem_text="Xét khối cầu (M) tâm J có bán kính R = 4. Một mặt phẳng (Q) cách tâm J một khoảng bằng 7 nhưng vẫn cho cắt khối cầu (M) theo một thiết diện đường tròn bán kính dương. Hãy tìm diện tích đường tròn thiết diện đó.",
            length_unit="1",
            solids=[_solid("SPH", "sphere", "(M)", "Xét khối cầu (M) tâm J có bán kính R = 4.", center="J", radius="4")],
            derived_sections=[{"section_id": "sec1", "plane_name": "Q", "target_solid_id": "SPH", "plane_kind": "at_distance_from_center", "distance_from_center": "7", "section_shape": "circle", "quote": "mặt phẳng (Q) cách tâm J một khoảng bằng 7 nhưng vẫn cho cắt khối cầu (M) theo một thiết diện đường tròn bán kính dương"}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "sec1"}, "solid_id": "SPH", "quote": "Hãy tìm diện tích đường tròn thiết diện đó."}],
        ),
    )
    add_neg(
        "PH4_52", "contradictory_information", "hypotenuse_shorter_than_leg",
        "Cho hình chóp T.EFG có đáy EFG là tam giác vuông tại F với cạnh EF = 8a và cạnh huyền EG = 5a, TE vuông góc với (EFG) và TE = 4a. Tính thể tích khối chóp T.EFG.",
        "INVALID_DATA",
        BPH3._v2(
            problem_text="Cho hình chóp T.EFG có đáy EFG là tam giác vuông tại F với cạnh EF = 8a và cạnh huyền EG = 5a, TE vuông góc với (EFG) và TE = 4a. Tính thể tích khối chóp T.EFG.",
            solids=[_solid("s1", "pyramid", "T.EFG", "Cho hình chóp T.EFG")],
            premises=[
                {"kind": "right_angle", "args": {"vertex": "F", "rays": ["E", "G"]}, "quote": "đáy EFG là tam giác vuông tại F", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["E", "F"], "value": "8a"}, "quote": "EF = 8a", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["E", "G"], "value": "5a"}, "quote": "cạnh huyền EG = 5a", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["T", "E"], "plane": ["E", "F", "G"]}, "quote": "TE vuông góc với (EFG)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["T", "E"], "value": "4a"}, "quote": "TE = 4a", "solid_id": "s1"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối chóp T.EFG."}],
        ),
    )
    add_neg(
        "PH4_53", "contradictory_information", "zero_radius_cone",
        "Cho hình nón (K) đỉnh P tâm đáy Q bán kính đáy R = 0 và chiều cao PQ = 9. Tính thể tích khối nón (K).",
        "INVALID_DATA",
    )
    add_neg(
        "PH4_54", "contradictory_information", "regular_pyramid_contradictory_height_slant",
        "Cho hình chóp tam giác đều K.DEF có cạnh đáy bằng 2a, trọng tâm đáy là G, đoạn KG vuông góc với (DEF) và KG = 5a trong khi cạnh bên KD = 3a. Tính thể tích khối chóp K.DEF.",
        "INVALID_DATA",
        BPH3._v2(
            problem_text="Cho hình chóp tam giác đều K.DEF có cạnh đáy bằng 2a, trọng tâm đáy là G, đoạn KG vuông góc với (DEF) và KG = 5a trong khi cạnh bên KD = 3a. Tính thể tích khối chóp K.DEF.",
            solids=[_solid("s1", "pyramid", "K.DEF", "Cho hình chóp tam giác đều K.DEF")],
            premises=[
                {"kind": "regular_pyramid", "args": {"apex": "K", "base": ["D", "E", "F"]}, "quote": "Cho hình chóp tam giác đều K.DEF", "solid_id": "s1"},
                {"kind": "regular_polygon", "args": {"vertices": ["D", "E", "F"], "side": "2a"}, "quote": "cạnh đáy bằng 2a", "solid_id": "s1"},
                {"kind": "centroid", "args": {"point": "G", "polygon": ["D", "E", "F"]}, "quote": "trọng tâm đáy là G", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["K", "G"], "plane": ["D", "E", "F"]}, "quote": "đoạn KG vuông góc với (DEF)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["K", "G"], "value": "5a"}, "quote": "KG = 5a", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["K", "D"], "value": "3a"}, "quote": "cạnh bên KD = 3a", "solid_id": "s1"},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối chóp K.DEF."}],
        ),
    )

    # =========================================================================
    # Stratum 10: unsupported_capabilities (6 negatives)
    # =========================================================================
    add_neg(
        "PH4_55", "unsupported_capabilities", "c1_unnamed_cylinder_waiting_contract",
        "Cho một khối trụ tròn xoay có bán kính đáy R = 5 và chiều cao h = 11. Tính diện tích toàn phần khối trụ đó.",
        "CONTRACT_C1_UNNAMED_CURVED_SOLIDS",
    )
    add_neg(
        "PH4_56", "unsupported_capabilities", "c2_standalone_frustum_waiting_contract",
        "Cho hình nón cụt có bán kính hai đáy lần lượt bằng 3 và 7, độ dài đường sinh bằng 5. Tính diện tích xung quanh hình nón cụt đó.",
        "CONTRACT_C2_FRUSTUM_DERIVED_SUBSOLID",
    )
    add_neg(
        "PH4_57", "unsupported_capabilities", "c3_cone_apex_angle_waiting_contract",
        "Cho hình nón (L) đỉnh K tâm đáy M có góc ở đỉnh bằng 90° và độ dài đường sinh bằng 6a. Tính thể tích khối nón (L).",
        "CONTRACT_C3_CURVED_QUANTITIES_AND_TANGENCY",
    )
    add_neg(
        "PH4_58", "unsupported_capabilities", "c4_tangent_sphere_cone_waiting_contract",
        "Cho hình nón (N) có mặt cầu nội tiếp tiếp xúc với mặt đáy và tất cả các đường sinh của hình nón, biết bán kính mặt cầu nội tiếp bằng 2 và chiều cao nón bằng 6. Tính thể tích khối nón.",
        "CONTRACT_C4_MULTI_SOLID_AND_HOSTED_SPHERE",
    )
    add_neg(
        "PH4_59", "unsupported_capabilities", "oxyz_analytic_oos",
        "Trong không gian Oxyz, cho điểm M(2; -1; 4) và mặt phẳng (P): 2x - 2y + z - 5 = 0. Tính khoảng cách từ M đến mặt phẳng (P).",
        "OUT_OF_SCOPE",
    )
    add_neg(
        "PH4_60", "unsupported_capabilities", "calculus_extrema_oos",
        "Tìm giá trị lớn nhất của hàm số y = x³ - 3x² + 2 trên đoạn từ 0 đến 3.",
        "OUT_OF_SCOPE",
    )

    return cases


def main() -> int:
    INPUTS_DIR.mkdir(parents=True, exist_ok=True)
    cases = _build_cases()
    if len(cases) != 60:
        raise RuntimeError(f"Expected 60 cases, got {len(cases)}")

    oracle_failures: list[str] = []
    pos_count = 0
    neg_count = 0
    stratum_counts: dict[str, int] = {}

    for c in cases:
        cid = c["case_id"]
        st = c["stratum"]
        stratum_counts[st] = stratum_counts.get(st, 0) + 1
        gold = c.get("gold_typed_facts")
        if c["expected_outcome"] == "SERVED":
            pos_count += 1
            if not isinstance(gold, dict):
                oracle_failures.append(f"{cid}: missing gold_typed_facts")
                continue
            res = A4.run_typed_fact_next_v2_route(gold)
            rd = res.route_d or {}
            ref = rd.get("refusal") or {}
            if res.status != "SERVED":
                oracle_failures.append(
                    f"{cid}: expected SERVED, got {res.status} ({ref.get('code')}: {ref.get('detail') or ref.get('reason')})"
                )
                continue
            c["oracle_answers"] = dict(rd.get("answers") or {})
        else:
            neg_count += 1
            if isinstance(gold, dict):
                res = A4.run_typed_fact_next_v2_route(gold)
                rd = res.route_d or {}
                ref = rd.get("refusal") or {}
                if res.status != "REFUSED":
                    oracle_failures.append(f"{cid}: expected REFUSED on negative gold, got {res.status}")
                    continue
                c["oracle_refusal_code"] = ref.get("code")

    if oracle_failures:
        print("ORACLE FAILURES:", file=sys.stderr)
        for err in oracle_failures:
            print(" ", err, file=sys.stderr)
        return 2

    prior_sources = _collect_all_prior_texts()
    prior_norm_map: dict[str, list[str]] = {}
    prior_skel_list: list[tuple[str, str, set[str]]] = []
    total_prior_texts = 0
    for src_name, texts in prior_sources.items():
        total_prior_texts += len(texts)
        for t in texts:
            nt = BPH3._norm_text(t)
            prior_norm_map.setdefault(nt, []).append(src_name)
            prior_skel_list.append((src_name, t[:80], BPH3._skeleton_tokens(t)))

    intra_dups: list[tuple[str, str]] = []
    exact_overlaps: list[dict[str, Any]] = []
    skel_overlaps: list[dict[str, Any]] = []
    seen_intra: dict[str, str] = {}

    for c in cases:
        cid = c["case_id"]
        nt = BPH3._norm_text(c["problem_text"])
        if nt in seen_intra:
            intra_dups.append((seen_intra[nt], cid))
        seen_intra[nt] = cid
        if nt in prior_norm_map:
            exact_overlaps.append({"case_id": cid, "sources": prior_norm_map[nt]})
        sk = BPH3._skeleton_tokens(c["problem_text"])
        for src_name, preview, psk in prior_skel_list:
            jac = BPH3._jaccard(sk, psk)
            if jac >= 0.85:
                skel_overlaps.append({"case_id": cid, "source": src_name, "jaccard": round(jac, 4), "prior_preview": preview})

    print(
        f"LEAKAGE AUDIT: prior_texts={total_prior_texts}, intra_dups={len(intra_dups)}, "
        f"exact={len(exact_overlaps)}, skel>=0.85={len(skel_overlaps)}"
    )
    if skel_overlaps:
        print("SKELETON OVERLAPS:", json.dumps(skel_overlaps[:10], indent=2, ensure_ascii=False), file=sys.stderr)
    if exact_overlaps:
        print("EXACT OVERLAPS:", json.dumps(exact_overlaps[:10], indent=2, ensure_ascii=False), file=sys.stderr)
    if intra_dups or exact_overlaps or skel_overlaps:
        return 3

    doc = {
        "schema": "axo-model1-phase4-internal-holdout/1",
        "evidence_class": (
            "INTERNAL_LOCKED_PHASE4_HOLDOUT (oracle-verified & SHA-locked PRIOR to Model 1 evaluation; "
            "distinct from external independent H-1; NEVER used for tuning or training)"
        ),
        "total_cases": len(cases),
        "positive_cases": pos_count,
        "negative_or_oos_cases": neg_count,
        "stratum_counts": stratum_counts,
        "leakage_audit_vs_all_prior": {
            "prior_sources_checked": sorted(prior_sources.keys()),
            "prior_texts_checked": total_prior_texts,
            "intra_holdout_duplicates": intra_dups,
            "exact_normalized_overlaps": exact_overlaps,
            "skeleton_2gram_jaccard_ge_0_85": skel_overlaps,
            "zero_leakage_verified": True,
        },
        "cases": cases,
    }
    raw_doc = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
    HOLDOUT_PATH.write_text(raw_doc, encoding="utf-8")
    sha = hashlib.sha256(HOLDOUT_PATH.read_bytes()).hexdigest()

    lock_doc = {
        "schema": "axo-holdout-lock/1",
        "dataset_path": HOLDOUT_PATH.relative_to(REPO_ROOT).as_posix(),
        "dataset_sha256": sha,
        "locked_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "locked_prior_to_model1_eval": True,
        "total_cases": len(cases),
        "positive_cases": pos_count,
        "negative_or_oos_cases": neg_count,
        "stratum_counts": stratum_counts,
        "zero_leakage_verified": True,
        "independent_h1_validation": "NOT_MEASURED",
    }
    LOCK_PATH.write_text(json.dumps(lock_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[LOCKED] Phase4-Internal-Holdout-60 sha256={sha} (pos={pos_count}, neg={neg_count}, strata={len(stratum_counts)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
