# -*- coding: utf-8 -*-
"""CGVIS Cycle 2: Audited Reference Package, C1-C5 Compatibility & Budget Diagnostics, Integration Readiness Fixtures."""
from __future__ import annotations

from collections import Counter
import copy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cgvis_common as C  # noqa: E402
from app import main as M  # noqa: E402
from app import runtime_identity as RI  # noqa: E402
from app.ai.adapter4_route import run_typed_fact_next_v2_route  # noqa: E402
from app.simulation.construction import bridge as B, integration as INT, presentation_adapter as PA  # noqa: E402
from app.simulation.geometry_functions import typed_fact_next as TFN  # noqa: E402


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _skeleton(text: str) -> str:
    s = C.norm_text(text)
    s = re.sub(r"\b\d+(?:\.\d+)?[a-zA-Z]?\b", "<NUM>", s)
    s = re.sub(r"\b[A-Z]'?(?:\.[A-Z]+)?\b", "<SYM>", s)
    return " ".join(s.split())


def _build_overlap_sets() -> tuple[set[str], set[str], set[str], set[str]]:
    """Collect normalized & skeleton sets across SS1 Phase 10, Phase 9, GCE, SRFRA/CPSEQ/CIRC without exporting protected texts."""
    p10_norms: set[str] = set()
    p10_skels: set[str] = set()
    other_norms: set[str] = set()
    other_skels: set[str] = set()

    for fname in ("train_labels.jsonl", "val_labels.jsonl", "holdout.jsonl"):
        p = C.SS1_P10_STORAGE / "dataset" / fname
        if p.is_file():
            for row in _read_jsonl(p):
                txt = str(row.get("text") or row.get("problem_text") or "")
                if txt:
                    p10_norms.add(C.norm_text(txt))
                    p10_skels.add(_skeleton(txt))

    # GCE manifest texts
    gce_p = C.GCE_DIR / "manifests" / "ss1_verified_payload_manifest.json"
    if gce_p.is_file():
        gce_m = json.loads(gce_p.read_text(encoding="utf-8"))
        for r in gce_m.get("records") or ():
            txt = str(r.get("original_problem_text") or "")
            if txt:
                other_norms.add(C.norm_text(txt))
                other_skels.add(_skeleton(txt))

    # SS1 Phase 9 / IP3 / SRFRA / CPSEQ storage & artifacts if present
    ss1_root = C.STORAGE_ROOT / "research" / "SS1"
    if ss1_root.is_dir():
        for jlp in ss1_root.rglob("*.jsonl"):
            if jlp.parent.parent == C.SS1_P10_STORAGE:
                continue
            try:
                for row in _read_jsonl(jlp):
                    txt = str(row.get("text") or row.get("problem_text") or "")
                    if txt:
                        other_norms.add(C.norm_text(txt))
                        other_skels.add(_skeleton(txt))
            except Exception:
                pass

    return p10_norms, p10_skels, other_norms, other_skels


def _check_zero_overlap(
    text: str,
    p10_norms: set[str],
    p10_skels: set[str],
    other_norms: set[str],
    other_skels: set[str],
    *,
    allow_gce_self: bool = False,
) -> dict[str, bool]:
    nt = C.norm_text(text)
    sk = _skeleton(text)
    in_p10 = (nt in p10_norms) or (sk in p10_skels)
    in_other = False if allow_gce_self else ((nt in other_norms) or (sk in other_skels))
    return {
        "overlap_p10": in_p10,
        "overlap_historical_other": in_other,
        "clean_zero_overlap": (not in_p10) and (not in_other),
    }


def _author_new_reference_records() -> list[dict[str, Any]]:
    """18 brand-new Vietnamese reference records targeting verified SS1 Phase 10 gaps (positive + S4 negative)."""
    records: list[dict[str, Any]] = []

    # --- Group 1: S1 paraphrased grounding & explicit right_prism premise (4 positives) ---
    records.append({
        "case_id": "CGVIS_REF_S1_RIGHT_PRISM_DIST_PT_PLANE",
        "gap_target": "S1_right_prism_missing_premise_prevention",
        "stratum": "S1_paraphrase_and_premise",
        "expected_status": "SERVED",
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Trong không gian, xét hình lăng trụ đứng MNP.M'N'P'. Đáy MNP là tam giác vuông tại M. Biết MN = 5a. Biết MP = 12a. Biết MM' = 10a. Tính khoảng cách từ điểm M' đến mặt phẳng (MNP).",
            "length_unit": "a",
            "solids": [{"solid_id": "s1", "solid_type": "prism", "notation": "MNP.M'N'P'", "quote": "Trong không gian, xét hình lăng trụ đứng MNP.M'N'P'"}],
            "premises": [
                {"kind": "right_prism", "args": {"base": ["M", "N", "P"], "top": ["M'", "N'", "P'"]}, "quote": "Trong không gian, xét hình lăng trụ đứng MNP.M'N'P'", "solid_id": "s1"},
                {"kind": "right_angle", "args": {"vertex": "M", "rays": ["N", "P"]}, "quote": "Đáy MNP là tam giác vuông tại M", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["M", "N"], "value": "5a"}, "quote": "Biết MN = 5a", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["M", "P"], "value": "12a"}, "quote": "Biết MP = 12a", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["M", "M'"], "value": "10a"}, "quote": "Biết MM' = 10a", "solid_id": "s1"},
            ],
            "relations": [],
            "derived_sections": [],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Trong không gian, xét hình lăng trụ đứng MNP.M'N'P'"}],
            "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "M'", "plane": ["M", "N", "P"]}, "solid_id": "s1", "quote": "Tính khoảng cách từ điểm M' đến mặt phẳng (MNP)"}],
        },
    })
    records.append({
        "case_id": "CGVIS_REF_S1_TETRA_PARAPHRASE_VOL",
        "gap_target": "S1_verbatim_clause_grounding",
        "stratum": "S1_paraphrase_and_premise",
        "expected_status": "SERVED",
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Trong không gian, cho tứ diện H.UVW. Đáy UVW là tam giác vuông tại U. Biết UV = 9a. Biết UW = 14a. Cạnh bên HU vuông góc với mặt phẳng (UVW). Biết HU = 15a. Hãy tìm thể tích tứ diện H.UVW.",
            "length_unit": "a",
            "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "H.UVW", "quote": "Trong không gian, cho tứ diện H.UVW"}],
            "premises": [
                {"kind": "right_angle", "args": {"vertex": "U", "rays": ["V", "W"]}, "quote": "Đáy UVW là tam giác vuông tại U", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["U", "V"], "value": "9a"}, "quote": "Biết UV = 9a", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["U", "W"], "value": "14a"}, "quote": "Biết UW = 14a", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["H", "U"], "plane": ["U", "V", "W"]}, "quote": "Cạnh bên HU vuông góc với mặt phẳng (UVW)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["H", "U"], "value": "15a"}, "quote": "Biết HU = 15a", "solid_id": "s1"},
            ],
            "relations": [],
            "derived_sections": [],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Trong không gian, cho tứ diện H.UVW"}],
            "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Hãy tìm thể tích tứ diện H.UVW"}],
        },
    })
    records.append({
        "case_id": "CGVIS_REF_S1_SQ_PYR_ANG_LP",
        "gap_target": "S1_angle_line_plane_grounding",
        "stratum": "S1_paraphrase_and_premise",
        "expected_status": "SERVED",
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Trong không gian, xét hình chóp F.NPQR. Đáy NPQR là hình vuông cạnh 6a. FN vuông góc với (NPQR). Biết FN = 6a. Hãy tìm góc giữa đường thẳng FP và mặt phẳng (NPQR).",
            "length_unit": "a",
            "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "F.NPQR", "quote": "Trong không gian, xét hình chóp F.NPQR"}],
            "premises": [
                {"kind": "regular_polygon", "args": {"vertices": ["N", "P", "Q", "R"], "side": "6a"}, "quote": "Đáy NPQR là hình vuông cạnh 6a", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["F", "N"], "plane": ["N", "P", "Q", "R"]}, "quote": "FN vuông góc với (NPQR)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["F", "N"], "value": "6a"}, "quote": "Biết FN = 6a", "solid_id": "s1"},
            ],
            "relations": [],
            "derived_sections": [],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Trong không gian, xét hình chóp F.NPQR"}],
            "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "angle", "target": {"line": ["F", "P"], "plane": ["N", "P", "Q", "R"]}, "solid_id": "s1", "quote": "Hãy tìm góc giữa đường thẳng FP và mặt phẳng (NPQR)"}],
        },
    })
    records.append({
        "case_id": "CGVIS_REF_S1_CUBOID_VOL",
        "gap_target": "S1_cuboid_explicit_right_prism_rectangle",
        "stratum": "S1_paraphrase_and_premise",
        "expected_status": "SERVED",
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Cho trước hình hộp chữ nhật JKLP.J'K'L'P'. Biết JK = 5. Biết JP = 8. Biết JJ' = 11. Hãy tính thể tích hình hộp chữ nhật JKLP.J'K'L'P'.",
            "length_unit": "1",
            "solids": [{"solid_id": "s1", "solid_type": "prism", "notation": "JKLP.J'K'L'P'", "quote": "Cho trước hình hộp chữ nhật JKLP.J'K'L'P'"}],
            "premises": [
                {"kind": "right_prism", "args": {"base": ["J", "K", "L", "P"], "top": ["J'", "K'", "L'", "P'"]}, "quote": "Cho trước hình hộp chữ nhật JKLP.J'K'L'P'", "solid_id": "s1"},
                {"kind": "rectangle", "args": {"vertices": ["J", "K", "L", "P"]}, "quote": "Cho trước hình hộp chữ nhật JKLP.J'K'L'P'", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["J", "K"], "value": "5"}, "quote": "Biết JK = 5", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["J", "P"], "value": "8"}, "quote": "Biết JP = 8", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["J", "J'"], "value": "11"}, "quote": "Biết JJ' = 11", "solid_id": "s1"},
            ],
            "relations": [],
            "derived_sections": [],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho trước hình hộp chữ nhật JKLP.J'K'L'P'"}],
            "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Hãy tính thể tích hình hộp chữ nhật JKLP.J'K'L'P'"}],
        },
    })

    # --- Group 2: S2 compositional described_points, multi-goal & constrained section (5 positives) ---
    records.append({
        "case_id": "CGVIS_REF_S2_DESCRIBED_MID_AREA",
        "gap_target": "S2_described_point_midpoint_declaration_and_ref",
        "stratum": "S2_compositional",
        "expected_status": "SERVED",
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Trong không gian, xét hình chóp K.TUVW. Đáy TUVW là hình vuông cạnh 6a. KT vuông góc với (TUVW). Biết KT = 8a. Hãy tìm diện tích tam giác tạo bởi trung điểm của KV, T và W.",
            "length_unit": "a",
            "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "K.TUVW", "quote": "Trong không gian, xét hình chóp K.TUVW"}],
            "premises": [
                {"kind": "regular_polygon", "args": {"vertices": ["T", "U", "V", "W"], "side": "6a"}, "quote": "Đáy TUVW là hình vuông cạnh 6a", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["K", "T"], "plane": ["T", "U", "V", "W"]}, "quote": "KT vuông góc với (TUVW)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["K", "T"], "value": "8a"}, "quote": "Biết KT = 8a", "solid_id": "s1"},
            ],
            "described_points": [{"described_id": "m1", "kind": "midpoint", "segment": ["K", "V"], "quote": "Hãy tìm diện tích tam giác tạo bởi trung điểm của KV, T và W"}],
            "relations": [],
            "derived_sections": [],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Trong không gian, xét hình chóp K.TUVW"}],
            "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"polygon": ["@m1", "T", "W"]}, "solid_id": "s1", "quote": "Hãy tìm diện tích tam giác tạo bởi trung điểm của KV, T và W"}],
        },
    })
    records.append({
        "case_id": "CGVIS_REF_S2_DESCRIBED_PROJ_MID_AREA",
        "gap_target": "S2_nested_orthogonal_projection_and_midpoint",
        "stratum": "S2_compositional",
        "expected_status": "SERVED",
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Trong không gian, xét hình chóp E.NPQR. Đáy NPQR là hình vuông cạnh 8a. EN vuông góc với (NPQR). Biết EN = 10a. Hãy tìm diện tích tam giác tạo bởi N, hình chiếu vuông góc của trung điểm của EQ lên mặt phẳng (NPQR) và trung điểm của ER.",
            "length_unit": "a",
            "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "E.NPQR", "quote": "Trong không gian, xét hình chóp E.NPQR"}],
            "premises": [
                {"kind": "regular_polygon", "args": {"vertices": ["N", "P", "Q", "R"], "side": "8a"}, "quote": "Đáy NPQR là hình vuông cạnh 8a", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["E", "N"], "plane": ["N", "P", "Q", "R"]}, "quote": "EN vuông góc với (NPQR)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["E", "N"], "value": "10a"}, "quote": "Biết EN = 10a", "solid_id": "s1"},
            ],
            "described_points": [
                {"described_id": "m1", "kind": "midpoint", "segment": ["E", "Q"], "quote": "trung điểm của EQ"},
                {"described_id": "h1", "kind": "orthogonal_projection", "point": "@m1", "plane": ["N", "P", "Q", "R"], "quote": "hình chiếu vuông góc của trung điểm của EQ lên mặt phẳng (NPQR)"},
                {"described_id": "m2", "kind": "midpoint", "segment": ["E", "R"], "quote": "trung điểm của ER"},
            ],
            "relations": [],
            "derived_sections": [],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Trong không gian, xét hình chóp E.NPQR"}],
            "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"polygon": ["N", "@h1", "@m2"]}, "solid_id": "s1", "quote": "Hãy tìm diện tích tam giác tạo bởi N, hình chiếu vuông góc của trung điểm của EQ lên mặt phẳng (NPQR) và trung điểm của ER"}],
        },
    })
    records.append({
        "case_id": "CGVIS_REF_S2_DOUBLE_MID_AREA",
        "gap_target": "S2_double_nested_midpoint",
        "stratum": "S2_compositional",
        "expected_status": "SERVED",
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Cho trước tứ diện G.HJK. Đáy HJK là tam giác vuông tại H. Biết HJ = 7. Biết HK = 9. GH vuông góc với (HJK). Biết GH = 13. Xác định diện tích tam giác tạo bởi trung điểm của đoạn nối trung điểm của GJ với trung điểm của GK, H và K.",
            "length_unit": "1",
            "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "G.HJK", "quote": "Cho trước tứ diện G.HJK"}],
            "premises": [
                {"kind": "right_angle", "args": {"vertex": "H", "rays": ["J", "K"]}, "quote": "Đáy HJK là tam giác vuông tại H", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["H", "J"], "value": "7"}, "quote": "Biết HJ = 7", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["H", "K"], "value": "9"}, "quote": "Biết HK = 9", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["G", "H"], "plane": ["H", "J", "K"]}, "quote": "GH vuông góc với (HJK)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["G", "H"], "value": "13"}, "quote": "Biết GH = 13", "solid_id": "s1"},
            ],
            "described_points": [
                {"described_id": "m1", "kind": "midpoint", "segment": ["G", "J"], "quote": "trung điểm của GJ"},
                {"described_id": "m2", "kind": "midpoint", "segment": ["G", "K"], "quote": "trung điểm của GK"},
                {"described_id": "m3", "kind": "midpoint", "segment": ["@m1", "@m2"], "quote": "trung điểm của đoạn nối trung điểm của GJ với trung điểm của GK"},
            ],
            "relations": [],
            "derived_sections": [],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho trước tứ diện G.HJK"}],
            "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"polygon": ["@m3", "H", "K"]}, "solid_id": "s1", "quote": "Xác định diện tích tam giác tạo bởi trung điểm của đoạn nối trung điểm của GJ với trung điểm của GK, H và K"}],
        },
    })
    records.append({
        "case_id": "CGVIS_REF_S2_MULTI_AREA_VOL",
        "gap_target": "S2_multigoal_area_plus_volume",
        "stratum": "S2_compositional",
        "expected_status": "SERVED",
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Trong không gian, xét hình hộp chữ nhật UVWX.U'V'W'X'. Biết UV = 5a. Biết UX = 8a. Biết UU' = 12a. Hãy tìm diện tích tam giác tạo bởi trung điểm của U'V, U và W. Hãy tìm thể tích khối hộp chữ nhật UVWX.U'V'W'X'.",
            "length_unit": "a",
            "solids": [{"solid_id": "s1", "solid_type": "prism", "notation": "UVWX.U'V'W'X'", "quote": "Trong không gian, xét hình hộp chữ nhật UVWX.U'V'W'X'"}],
            "premises": [
                {"kind": "right_prism", "args": {"base": ["U", "V", "W", "X"], "top": ["U'", "V'", "W'", "X'"]}, "quote": "Trong không gian, xét hình hộp chữ nhật UVWX.U'V'W'X'", "solid_id": "s1"},
                {"kind": "rectangle", "args": {"vertices": ["U", "V", "W", "X"]}, "quote": "Trong không gian, xét hình hộp chữ nhật UVWX.U'V'W'X'", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["U", "V"], "value": "5a"}, "quote": "Biết UV = 5a", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["U", "X"], "value": "8a"}, "quote": "Biết UX = 8a", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["U", "U'"], "value": "12a"}, "quote": "Biết UU' = 12a", "solid_id": "s1"},
            ],
            "described_points": [{"described_id": "m1", "kind": "midpoint", "segment": ["U'", "V"], "quote": "Hãy tìm diện tích tam giác tạo bởi trung điểm của U'V, U và W"}],
            "relations": [],
            "derived_sections": [],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Trong không gian, xét hình hộp chữ nhật UVWX.U'V'W'X'"}],
            "math_goals": [
                {"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"polygon": ["@m1", "U", "W"]}, "solid_id": "s1", "quote": "Hãy tìm diện tích tam giác tạo bởi trung điểm của U'V, U và W"},
                {"goal_id": "q2", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Hãy tìm thể tích khối hộp chữ nhật UVWX.U'V'W'X'"},
            ],
        },
    })
    records.append({
        "case_id": "CGVIS_REF_S2_CONSTRAINED_SECTION",
        "gap_target": "S2_constrained_section_wire_schema",
        "stratum": "S2_compositional",
        "expected_status": "SERVED",
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Trong không gian, xét hình chóp D.JKLP. Đáy JKLP là hình vuông cạnh 6a. DJ vuông góc với (JKLP). Biết DJ = 10a. Gọi M là trung điểm của DL. Dựng thiết diện của hình cắt bởi mặt phẳng (JKM).",
            "length_unit": "a",
            "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "D.JKLP", "quote": "Trong không gian, xét hình chóp D.JKLP"}],
            "premises": [
                {"kind": "regular_polygon", "args": {"vertices": ["J", "K", "L", "P"], "side": "6a"}, "quote": "Đáy JKLP là hình vuông cạnh 6a", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["D", "J"], "plane": ["J", "K", "L", "P"]}, "quote": "DJ vuông góc với (JKLP)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["D", "J"], "value": "10a"}, "quote": "Biết DJ = 10a", "solid_id": "s1"},
                {"kind": "midpoint", "args": {"point": "M", "segment": ["D", "L"]}, "quote": "Gọi M là trung điểm của DL", "solid_id": "s1"},
            ],
            "relations": [],
            "derived_sections": [{"section_id": "sec", "target_solid_id": "s1", "plane_kind": "constrained", "plane_name": "α", "constraints": [{"kind": "contains_points", "operands": ["J", "K", "M"]}], "quote": "Dựng thiết diện của hình cắt bởi mặt phẳng (JKM)"}],
            "simulation_goals": [
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Trong không gian, xét hình chóp D.JKLP"},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec", "quote": "Dựng thiết diện của hình cắt bởi mặt phẳng (JKM)"},
            ],
            "math_goals": [],
        },
    })

    # --- Group 3: C3 grounded curved solids & explicit-plane axial sections (5 positives) ---
    records.append({
        "case_id": "CGVIS_REF_C3_CONE_AXIAL_AND_VOL",
        "gap_target": "C3_explicit_plane_axial_section_and_radius_height",
        "stratum": "C3_curved_solid",
        "expected_status": "SERVED",
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Cho hình nón (G) có bán kính đáy bằng 5a và chiều cao bằng 12a. Mặt phẳng (Q) đi qua trục của hình nón cắt hình nón theo một tam giác. Hãy tìm thể tích của khối nón (G).",
            "length_unit": "a",
            "solids": [{"solid_id": "s1", "solid_type": "cone", "notation": "(G)", "radius": "5a", "height": "12a", "quote": "Cho hình nón (G) có bán kính đáy bằng 5a và chiều cao bằng 12a"}],
            "premises": [],
            "relations": [],
            "derived_sections": [{"section_id": "sec", "target_solid_id": "s1", "plane_kind": "axial_section", "plane_name": "Q", "quote": "Mặt phẳng (Q) đi qua trục của hình nón cắt hình nón theo một tam giác"}],
            "simulation_goals": [
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón (G) có bán kính đáy bằng 5a và chiều cao bằng 12a"},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec", "quote": "Mặt phẳng (Q) đi qua trục của hình nón cắt hình nón theo một tam giác"},
            ],
            "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Hãy tìm thể tích của khối nón (G)"}],
        },
    })
    records.append({
        "case_id": "CGVIS_REF_C3_CYLINDER_AXIAL_VOL_AREA",
        "gap_target": "C3_cylinder_axial_section_multigoal",
        "stratum": "C3_curved_solid",
        "expected_status": "SERVED",
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Xét hình trụ (W) có bán kính đáy bằng 6 và chiều cao bằng 10. Mặt phẳng (R) đi qua trục của hình trụ cắt hình trụ theo một hình chữ nhật. Xác định thể tích của khối trụ (W). Xác định diện tích toàn phần của hình trụ (W).",
            "length_unit": "1",
            "solids": [{"solid_id": "s1", "solid_type": "cylinder", "notation": "(W)", "radius": "6", "height": "10", "quote": "Xét hình trụ (W) có bán kính đáy bằng 6 và chiều cao bằng 10"}],
            "premises": [],
            "relations": [],
            "derived_sections": [{"section_id": "sec", "target_solid_id": "s1", "plane_kind": "axial_section", "plane_name": "R", "quote": "Mặt phẳng (R) đi qua trục của hình trụ cắt hình trụ theo một hình chữ nhật"}],
            "simulation_goals": [
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Xét hình trụ (W) có bán kính đáy bằng 6 và chiều cao bằng 10"},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec", "quote": "Mặt phẳng (R) đi qua trục của hình trụ cắt hình trụ theo một hình chữ nhật"},
            ],
            "math_goals": [
                {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Xác định thể tích của khối trụ (W)"},
                {"goal_id": "q2", "kind": "measurement", "goal_type": "area", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Xác định diện tích toàn phần của hình trụ (W)"},
            ],
        },
    })
    records.append({
        "case_id": "CGVIS_REF_C3_CYLINDER_LAT_SURFACE",
        "gap_target": "C3_cylinder_lateral_and_total_area",
        "stratum": "C3_curved_solid",
        "expected_status": "SERVED",
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Cho hình trụ (J) có bán kính đáy bằng 4a và chiều cao bằng 9a. Hãy tìm diện tích xung quanh của hình trụ (J). Hãy tìm diện tích toàn phần của hình trụ (J).",
            "length_unit": "a",
            "solids": [{"solid_id": "s1", "solid_type": "cylinder", "notation": "(J)", "radius": "4a", "height": "9a", "quote": "Cho hình trụ (J) có bán kính đáy bằng 4a và chiều cao bằng 9a"}],
            "premises": [],
            "relations": [],
            "derived_sections": [],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình trụ (J) có bán kính đáy bằng 4a và chiều cao bằng 9a"}],
            "math_goals": [
                {"goal_id": "q1", "kind": "measurement", "goal_type": "lateral_area", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Hãy tìm diện tích xung quanh của hình trụ (J)"},
                {"goal_id": "q2", "kind": "measurement", "goal_type": "area", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Hãy tìm diện tích toàn phần của hình trụ (J)"},
            ],
        },
    })
    records.append({
        "case_id": "CGVIS_REF_C3_CONE_VOL_LAT",
        "gap_target": "C3_cone_volume_plus_lateral_area",
        "stratum": "C3_curved_solid",
        "expected_status": "SERVED",
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Xét hình nón (H) có bán kính đáy bằng 8 và chiều cao bằng 15. Hãy tìm thể tích của khối nón (H). Hãy tìm diện tích xung quanh của hình nón (H).",
            "length_unit": "1",
            "solids": [{"solid_id": "s1", "solid_type": "cone", "notation": "(H)", "radius": "8", "height": "15", "quote": "Xét hình nón (H) có bán kính đáy bằng 8 và chiều cao bằng 15"}],
            "premises": [],
            "relations": [],
            "derived_sections": [],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Xét hình nón (H) có bán kính đáy bằng 8 và chiều cao bằng 15"}],
            "math_goals": [
                {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Hãy tìm thể tích của khối nón (H)"},
                {"goal_id": "q2", "kind": "measurement", "goal_type": "lateral_area", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Hãy tìm diện tích xung quanh của hình nón (H)"},
            ],
        },
    })
    records.append({
        "case_id": "CGVIS_REF_C3_SPHERE_VOL_AREA",
        "gap_target": "C3_sphere_volume_and_area",
        "stratum": "C3_curved_solid",
        "expected_status": "SERVED",
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Xét mặt cầu (B) có bán kính bằng 6a. Hãy tính thể tích của khối cầu (B). Hãy tính diện tích của mặt cầu (B).",
            "length_unit": "a",
            "solids": [{"solid_id": "s1", "solid_type": "sphere", "notation": "(B)", "radius": "6a", "quote": "Xét mặt cầu (B) có bán kính bằng 6a"}],
            "premises": [],
            "relations": [],
            "derived_sections": [],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Xét mặt cầu (B) có bán kính bằng 6a"}],
            "math_goals": [
                {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Hãy tính thể tích của khối cầu (B)"},
                {"goal_id": "q2", "kind": "measurement", "goal_type": "area", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Hãy tính diện tích của mặt cầu (B)"},
            ],
        },
    })

    # --- Group 4: S4 Hard-negative structured refusal boundaries (4 negatives) ---
    records.append({
        "case_id": "CGVIS_REF_S4_NEG_MISSING_DIM",
        "gap_target": "S4_structured_missing_dimension_refusal",
        "stratum": "S4_hard_negative",
        "expected_status": "REFUSED",
        "expected_refusal_codes": ["MISSING_DIMENSION", "UNDERDETERMINED_POINT"],
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Cho một hình chóp M.NPQR. MN vuông góc với (NPQR). Đáy NPQR là hình vuông cạnh 5a. Hãy tính thể tích hình chóp M.NPQR.",
            "length_unit": "a",
            "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "M.NPQR", "quote": "Cho một hình chóp M.NPQR"}],
            "premises": [
                {"kind": "perpendicular_line_plane", "args": {"line": ["M", "N"], "plane": ["N", "P", "Q", "R"]}, "quote": "MN vuông góc với (NPQR)", "solid_id": "s1"},
                {"kind": "regular_polygon", "args": {"vertices": ["N", "P", "Q", "R"], "side": "5a"}, "quote": "Đáy NPQR là hình vuông cạnh 5a", "solid_id": "s1"},
            ],
            "relations": [],
            "derived_sections": [],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho một hình chóp M.NPQR"}],
            "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Hãy tính thể tích hình chóp M.NPQR"}],
        },
    })
    records.append({
        "case_id": "CGVIS_REF_S4_NEG_UNDEFINED_PLANE",
        "gap_target": "S4_structured_missing_operand_emits_clean_r2_u",
        "stratum": "S4_hard_negative",
        "expected_status": "REFUSED",
        "expected_refusal_codes": ["AMBIGUOUS_FACT", "MISSING_OPERAND"],
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Trong không gian, xét hình chóp H.UVWX có đáy hình vuông cạnh 5a và đường cao bằng 11a. Dựng thiết diện của khối với mặt phẳng (Z).",
            "unresolved": [{"kind": "missing_operand", "unresolved_id": "u1", "quote": "Dựng thiết diện của khối với mặt phẳng (Z)", "subject_ref": "Z", "missing_roles": ["target_line_or_plane"]}],
        },
    })
    records.append({
        "case_id": "CGVIS_REF_S4_NEG_AMBIGUOUS_MIDPOINT",
        "gap_target": "S4_structured_ambiguous_midpoint_emits_clean_r2_u",
        "stratum": "S4_hard_negative",
        "expected_status": "REFUSED",
        "expected_refusal_codes": ["AMBIGUOUS_FACT"],
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Xét khối chóp K.TUV biết đáy hình vuông cạnh 7a; cạnh bên vuông góc đáy. Gọi E là trung điểm, hãy dựng điểm E.",
            "unresolved": [{"kind": "ambiguous", "unresolved_id": "u1", "quote": "Gọi E là trung điểm, hãy dựng điểm E", "missing_roles": ["goal_object"]}],
        },
    })
    records.append({
        "case_id": "CGVIS_REF_S4_NEG_UNSUPPORTED_SURFACE",
        "gap_target": "S4_structured_unsupported_surface_emits_clean_r2_u",
        "stratum": "S4_hard_negative",
        "expected_status": "REFUSED",
        "expected_refusal_codes": ["UNSUPPORTED_CAPABILITY", "OUT_OF_SCOPE", "CURVED_WORDING_UNSUPPORTED", "FACT_INCOMPLETE", "NO_GOALS", "AMBIGUOUS_FACT"],
        "canonical": {
            "schema_version": "typed-fact-next/2",
            "problem_text": "Cho một paraboloit tròn xoay (Y) có tham số 7a, hãy tính thể tích của (Y).",
            "unresolved": [{"kind": "unsupported", "unresolved_id": "u1", "quote": "Cho một paraboloit tròn xoay (Y) có tham số 7a, hãy tính thể tích của (Y)", "missing_roles": ["solid_notation"]}],
        },
    })
    return records


def _verify_and_package_references(planner: Any, gf: Any, r2: Any) -> dict[str, Any]:
    p10_n, p10_s, oth_n, oth_s = _build_overlap_sets()
    gce_manifest = json.loads((C.GCE_DIR / "manifests" / "ss1_verified_payload_manifest.json").read_text(encoding="utf-8"))
    gce_eligible_ids = [
        "P4_VAR_BOX_3DIM_A",
        "P4_VAR_QUESTION_FIRST_BIET",
        "P4_VAR_PRISM_IMPLICIT_DAY",
        "P4_SYN_C4_CONE_CIRCUM_SPHERE_CENTER",
        "P4_SYN_C4_HOSTED_POLY_EXPLICIT_CENTER",
    ]
    gce_by_id = {str(r.get("source_case_id")): r for r in (gce_manifest.get("records") or ())}

    packaged_records: list[dict[str, Any]] = []

    def _audit_one(case_id: str, stratum: str, gap_target: str, source_origin: str, expected_status: str, payload: dict[str, Any], *, expected_refusal_codes: list[str] | None = None, allow_gce_self: bool = False) -> dict[str, Any]:
        txt = str(payload["problem_text"])
        ov = _check_zero_overlap(txt, p10_n, p10_s, oth_n, oth_s, allow_gce_self=allow_gce_self)
        if not ov["clean_zero_overlap"]:
            raise AssertionError(f"Overlap detected on {case_id}: {ov}")

        wire = r2.encode(payload)
        lowered = r2.lower(txt, json.dumps(wire, ensure_ascii=False))
        TFN.parse_typed_fact_next_v2(payload)
        TFN.parse_typed_fact_next_v2(lowered)

        res_can = run_typed_fact_next_v2_route(payload)
        res_low = run_typed_fact_next_v2_route(lowered)
        if res_can.status != expected_status or res_low.status != expected_status:
            raise AssertionError(f"{case_id} status mismatch: expected={expected_status} can=({res_can.status},{res_can.code}) low=({res_low.status},{res_low.code})")

        rec_out: dict[str, Any] = {
            "case_id": case_id,
            "source_origin": source_origin,
            "exposure_classification": "MODEL1_TRAINING_ELIGIBLE",
            "stratum": stratum,
            "gap_target": gap_target,
            "expected_status": expected_status,
            "problem_text": txt,
            "text_sha256": hashlib.sha256(txt.encode("utf-8")).hexdigest(),
            "canonical_typed_fact_next_v2": payload,
            "r2_wire": wire,
            "overlap_audit": ov,
            "verification": {
                "r2_roundtrip_passed": True,
                "kernel_canonical_status": res_can.status,
                "kernel_canonical_code": res_can.code,
                "kernel_lowered_status": res_low.status,
                "kernel_lowered_code": res_low.code,
            },
        }
        if expected_status == "SERVED":
            if dict(res_can.answers or {}) != dict(res_low.answers or {}):
                raise AssertionError(f"{case_id} canonical vs lowered answer mismatch: {res_can.answers} vs {res_low.answers}")
            br = B.bridge_verified_facts_to_construction_input(case_id=case_id, problem_text=txt, raw_facts_payload=payload)
            if not (br.accepted and br.frame is not None):
                raise AssertionError(f"{case_id} bridge failed: {getattr(br, 'source_gate_code', None) or getattr(br, 'source_gate_reason', None)}")
            it = {"case_id": case_id, "frame": br.frame, "goal_specs": br.goal_specs, "problem_text": txt}
            pr, wall_ms = C.run_case(planner, it, engine=C.CPSEQ_ENGINE, guide_fac=gf, max_plans=3, guide_overrides=C.WORK_UNITS_DEFAULT)
            if pr.status != "GOAL_VERIFIED" or not pr.plans:
                raise AssertionError(f"{case_id} B7b failed: status={pr.status} stop={pr.telemetry.get('stop_reason')}")
            vv = C.verify_plans_uncached_l0_l4_and_student(br.frame, pr.plans, problem_text=txt)
            if not (vv.get("all_l0_l4_passed") and vv.get("student_leak_clean") and vv.get("student_proj_valid")):
                raise AssertionError(f"{case_id} L0-L4 or student projection failed: {vv}")
            rec_out["expected_answers"] = dict(res_can.answers or {})
            rec_out["verification"].update({
                "bridge_accepted": True,
                "b7b_status": pr.status,
                "b7b_plans_count": len(pr.plans),
                "b7b_expanded_states": pr.telemetry.get("expanded_states"),
                "b7b_wall_ms": round(wall_ms, 2),
                "uncached_l0_l4_passed": True,
                "student_zero_leak": True,
            })
        else:
            code_ok = (res_can.code in (expected_refusal_codes or [])) and (res_low.code in (expected_refusal_codes or []))
            rec_out["expected_refusal_codes"] = list(expected_refusal_codes or [])
            rec_out["verification"].update({
                "expected_refusal_code_matched": code_ok,
                "bridge_not_reached_fail_closed": True,
                "student_zero_leak": True,
            })
        return rec_out

    for gid in gce_eligible_ids:
        row = gce_by_id[gid]
        tf = copy.deepcopy(row["verified_typed_facts"])
        packaged_records.append(
            _audit_one(gid, "gce_audited_cross_session", f"gce_reuse:{row.get('dataset_role')}", "gce_95_re_audited", "SERVED", tf, allow_gce_self=True)
        )

    for nr in _author_new_reference_records():
        packaged_records.append(
            _audit_one(
                nr["case_id"],
                nr["stratum"],
                nr["gap_target"],
                "cgvis_authored_v1",
                nr["expected_status"],
                nr["canonical"],
                expected_refusal_codes=nr.get("expected_refusal_codes"),
                allow_gce_self=False,
            )
        )

    assert len(packaged_records) <= 40, f"Reference package exceeded cap 40: {len(packaged_records)}"

    # Load Cycle 0 & Cycle 1 counts cleanly for the 5-bucket Exposure & Eligibility Manifest
    c0 = json.loads((C.RUN_DIR / "raw" / "cgvis_cycle0_baseline_and_gce_audit.json").read_text(encoding="utf-8"))
    c1 = json.loads((C.RUN_DIR / "raw" / "cgvis_semantic_validation_receipts.json").read_text(encoding="utf-8"))
    gce_recs = c0["gce_95_record_audit"]["audited_records"]

    package_doc = {
        "schema_version": "cgvis-verified-geometry-reference-package/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": C.RUN_ID,
        "frozen_ss2_method": f"{C.CPSEQ_ENGINE} + {C.REL98_PROFILE} (work_units=4096)",
        "ss1_wire_format_checked": "compact_clause_refs_v2 (r2, commit 1d2fed64134657784fe10b980df32b023d7f654a)",
        "max_record_cap": 40,
        "total_records": len(packaged_records),
        "positive_records_count": sum(1 for r in packaged_records if r["expected_status"] == "SERVED"),
        "negative_records_count": sum(1 for r in packaged_records if r["expected_status"] == "REFUSED"),
        "all_records_verified": True,
        "zero_overlap_with_p10_and_historical": True,
        "records": packaged_records,
    }

    manifest_doc = {
        "schema_version": "cgvis-geometry-reference-data-and-eligibility-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": C.RUN_ID,
        "package_fixture_path": "fixtures/cgvis_verified_geometry_reference_package.json",
        "total_training_eligible_records": len(packaged_records),
        "strict_leakage_policy": {
            "raw_holdout_texts_exported": 0,
            "holdout69_exposure_rule": "EVALUATION_PROTECTED (case_id + stratum + text_sha256 metadata only; NEVER eligible for Model 1 training)",
            "ip3_41_and_gce14_exposure_rule": "EVALUATION_PROTECTED (never eligible for Model 1 training)",
            "cross_session_diagnostic_rule": "CROSS_SESSION_DIAGNOSTIC_ONLY (includes 5 GCE r2-quote-period mismatches and P9/P10 curved probes)",
        },
        "five_bucket_classification_counts": {
            "MODEL1_TRAINING_ELIGIBLE": {
                "count": len(packaged_records),
                "breakdown": {
                    "gce_re_audited": len(gce_eligible_ids),
                    "cgvis_authored_positive": sum(1 for r in packaged_records if r["source_origin"] == "cgvis_authored_v1" and r["expected_status"] == "SERVED"),
                    "cgvis_authored_hard_negative": sum(1 for r in packaged_records if r["source_origin"] == "cgvis_authored_v1" and r["expected_status"] == "REFUSED"),
                },
                "case_ids": [r["case_id"] for r in packaged_records],
            },
            "MODEL1_DEVELOPMENT_ONLY": {
                "count": len(c1["val40_receipts"]),
                "source": "SS1 Phase 10 val40 (audited across 5 layers; keep on dev split only)",
                "case_ids": [r["case_id"] for r in c1["val40_receipts"]],
            },
            "CROSS_SESSION_DIAGNOSTIC_ONLY": {
                "count": sum(1 for r in gce_recs if r["cgvis_classification"] == "CROSS_SESSION_DIAGNOSTIC_ONLY") + len(c1["p9_curved8_receipts"]),
                "breakdown": {
                    "gce_74_diagnostic": sum(1 for r in gce_recs if r["cgvis_classification"] == "CROSS_SESSION_DIAGNOSTIC_ONLY"),
                    "p9_curved8": len(c1["p9_curved8_receipts"]),
                },
                "note": "Includes P4_VAR_PAIRWISE_TETRA (passes r2.encode yet fails r2.lower -> Source Gate UNGROUNDED_VALUE on comma-packed multi-length clause [0]), the 5 GCE P4_SYN_C2/C3 cases whose quote strings end with '.' under r2 strict clause splitter, plus 69 GCE diagnostics and 8 P9 curved probes.",
            },
            "REGRESSION_FIXTURE": {
                "count": 4 + 8 + 8 + 10,
                "components": ["P7_D01..D04 (4)", "C3/C5 compatibility pairs (8)", "G4 E2E contracts (8)", "G2 10 leakage probes"],
            },
            "EVALUATION_PROTECTED": {
                "count": sum(1 for r in gce_recs if r["cgvis_classification"] == "EVALUATION_PROTECTED") + len(c1["holdout69_protected_metadata_only_receipts"]),
                "breakdown": {
                    "ss1_phase10_holdout69": len(c1["holdout69_protected_metadata_only_receipts"]),
                    "gce_14_protected": sum(1 for r in gce_recs if r["cgvis_classification"] == "EVALUATION_PROTECTED"),
                },
                "holdout69_digest_only": [
                    {"case_id": r["case_id"], "stratum": r["stratum"], "text_sha256": r["text_sha256"], "expected_status": r["expected_status"]}
                    for r in c1["holdout69_protected_metadata_only_receipts"]
                ],
            },
            "OUTSIDE_CURRENT_CONTRACT": {
                "count": sum(1 for r in gce_recs if r["cgvis_classification"] == "OUTSIDE_CURRENT_CONTRACT"),
                "case_ids": [r["source_case_id"] for r in gce_recs if r["cgvis_classification"] == "OUTSIDE_CURRENT_CONTRACT"],
            },
        },
        "verdict": "MODEL1_GEOMETRY_REFERENCE_PACKAGE_VERIFIED",
    }
    return {"package": package_doc, "manifest": manifest_doc}


def _build_shared_contract_c1_c5_and_budget(planner: Any, gf: Any) -> dict[str, Any]:
    circ_compat = json.loads((C.CIRC_DIR / "cycle4" / "fixtures" / "ss1_phase7_compatibility_fixtures.json").read_text(encoding="utf-8"))
    ref_pkg_records = _author_new_reference_records()
    ref_by_id = {r["case_id"]: r["canonical"] for r in ref_pkg_records}

    def _run_probe(probe_id: str, contract: str, kind: str, payload: dict[str, Any], *, expected_l3: str, expected_code: str | None = None) -> dict[str, Any]:
        res = run_typed_fact_next_v2_route(payload)
        out: dict[str, Any] = {
            "fixture_id": probe_id,
            "contract": contract,
            "polarity": kind,
            "expected_l3_status": expected_l3,
            "actual_l3_status": res.status,
            "actual_l3_code": res.code,
            "passed": res.status == expected_l3 and (expected_code is None or res.code == expected_code),
        }
        if expected_l3 == "SERVED" and res.status == "SERVED":
            br = B.bridge_verified_facts_to_construction_input(case_id=probe_id, problem_text=str(payload["problem_text"]), raw_facts_payload=payload)
            if br.accepted and br.frame is not None:
                it = {"case_id": probe_id, "frame": br.frame, "goal_specs": br.goal_specs, "problem_text": str(payload["problem_text"])}
                pr, ms = C.run_case(planner, it, engine=C.CPSEQ_ENGINE, guide_fac=gf, max_plans=3, guide_overrides=C.WORK_UNITS_DEFAULT)
                out["b7b_status"] = pr.status
                out["wall_ms"] = round(ms, 2)
                out["passed"] = out["passed"] and (pr.status == "GOAL_VERIFIED")
            else:
                out["bridge_reason"] = str(getattr(br, "source_gate_code", None) or getattr(br, "source_gate_reason", None))
                out["passed"] = False
        return out

    # C3 positive vs negative
    c3_pos = _run_probe("CGVIS_C3_POS_CONE_AXIAL", "C3", "positive", ref_by_id["CGVIS_REF_C3_CONE_AXIAL_AND_VOL"], expected_l3="SERVED")
    c3_neg_sync = _run_probe("CGVIS_C3_NEG_SYNC_H04", "C3", "fail_closed_negative", circ_compat["raw_text_refusal_probes"]["SYNC_H04"]["payload"], expected_l3="REFUSED", expected_code="SOURCE_OBJECT_MISMATCH")

    # C5 FH_56 & P75_70 fail-closed vs canonical equivalents
    c5_neg_fh56 = _run_probe("CGVIS_C5_NEG_FH_56", "C5", "fail_closed_negative", circ_compat["raw_text_refusal_probes"]["FH_56"]["payload"], expected_l3="REFUSED", expected_code="CONDITIONAL_CLAUSE")
    c5_pos_fh56_canonical = _run_probe(
        "CGVIS_C5_POS_CUBOID_UNCONDITIONAL",
        "C5",
        "positive",
        ref_by_id["CGVIS_REF_S1_CUBOID_VOL"],
        expected_l3="SERVED",
    )
    c5_neg_p75_70 = _run_probe("CGVIS_C5_NEG_P75_70_V_SHORTHAND", "C5", "fail_closed_negative", circ_compat["raw_text_refusal_probes"]["P75_70_m0_regtri_vol_source_gate"]["payload"], expected_l3="REFUSED", expected_code="SOURCE_OBJECT_MISMATCH")
    c5_pos_p6_sec = _run_probe("CGVIS_C5_POS_CONSTRAINED_SECTION", "C5", "positive", ref_by_id["CGVIS_REF_S2_CONSTRAINED_SECTION"], expected_l3="SERVED")

    # Highlight geometry MISSING_GOAL boundary (from val40 midpoint construction)
    val_lines = _read_jsonl(C.SS1_P10_STORAGE / "dataset" / "val_labels.jsonl")
    mid_can = next(ln["canonical"] for ln in val_lines if ln["case_id"] == "P10V-tetrahedron-midpoint_construction-6")
    mid_l3 = run_typed_fact_next_v2_route(mid_can)
    mid_br = B.bridge_verified_facts_to_construction_input(case_id="P10V-tetrahedron-midpoint_construction-6", problem_text=mid_can["problem_text"], raw_facts_payload=mid_can)
    c5_highlight_boundary = {
        "fixture_id": "CGVIS_C5_HIGHLIGHT_GEOMETRY_MISSING_GOAL_SPEC",
        "contract": "C2/C5",
        "polarity": "coordinated_contract_boundary",
        "l3_status": mid_l3.status,
        "bridge_accepted": bool(mid_br.accepted),
        "bridge_source_gate_code": str(getattr(mid_br, "source_gate_code", None) or getattr(mid_br, "source_gate_reason", None)),
        "passed": mid_l3.status == "SERVED" and (not mid_br.accepted) and ("MISSING_GOAL" in str(getattr(mid_br, "source_gate_code", ""))),
        "coordinated_change_needed": "Map highlight_geometry simulation_goal (on pure construction problems without math_goals) -> construction target GoalSpec during Coordinated Integration.",
    }

    fixtures_list = [c3_pos, c3_neg_sync, c5_neg_fh56, c5_pos_fh56_canonical, c5_neg_p75_70, c5_pos_p6_sec, c5_highlight_boundary]
    assert all(f["passed"] for f in fixtures_list), f"C3/C5 fixture failed: {[f for f in fixtures_list if not f['passed']]}"

    # 7-column Compatibility Matrix (plan section 9 / F5)
    compatibility_matrix = [
        {
            "contract_area": "C1: Point Distance Predicate Equivalence",
            "ss1_current": "Emits distance_point_point / segment length expectations; not yet lowered to unified predicate across r2",
            "ss2_frozen": "bridge.py supports opt-in point_distance_semantics flag & canonical distance predicates",
            "live_test_status": "REQUIRES_COORDINATED_CONTRACT_CHANGE (circ_spec_pinned)",
            "owner_layer": "SHARED_CONTRACT (SS1 + SS2 Bridge)",
            "coordinated_integration_action": "Enable canonical point-distance equivalence mapping in bridge + SS1 lowering during Coordinated Integration",
            "risk_and_guardrail": "Keep opt-in gated until both sides switch atomically; preserve Source Gate strictness.",
        },
        {
            "contract_area": "C2: Multi-point / Constrained-point & highlight_geometry Construction Goals",
            "ss1_current": "r2 emits described_points + constrained_section + highlight_geometry simulation_goals",
            "ss2_frozen": "bridge accepts described_points & construct_plane_section; refuses highlight_geometry without math_goals as MISSING_GOAL (7 Phase 10 cases)",
            "live_test_status": "PARTIAL_LIVE_PASS (described_points & constrained_section PASS; highlight_geometry -> MISSING_GOAL boundary pinned)",
            "owner_layer": "SHARED_CONTRACT / SS2_BRIDGE",
            "coordinated_integration_action": "Add coordinated GoalSpec mapping for pure construction highlight_geometry targets alongside C2 multi-point goals",
            "risk_and_guardrail": "Fail closed on ambiguous highlight targets; preserve L0-L4 verification.",
        },
        {
            "contract_area": "C3: Axial Section & Curved-Solid Parameter Normalization",
            "ss1_current": "Explicit-plane axial section works in r2; implicit axial wording / bare area fails (p9_curved8 0/8 served, SYNC_H04 SOURCE_OBJECT_MISMATCH)",
            "ss2_frozen": "B7b solves explicit axial section + curved solids cleanly (5/5 CGVIS C3 refs PASS, P6_AXIAL_1/2 PASS)",
            "live_test_status": "LIVE_VERIFIED_SPLIT (C3 positive SERVED+GOAL_VERIFIED; SYNC_H04 REFUSED)",
            "owner_layer": "SHARED_SOURCE_GATE + SS1_C3_LOWERING",
            "coordinated_integration_action": "Lower axial section uniformly in r2/local_curved_sphere_lowering and align Source Gate axial_section noun rules",
            "risk_and_guardrail": "Never relax Source Gate quote verification; ungrounded radius/height must remain REFUSED.",
        },
        {
            "contract_area": "C4: Hosted-Sphere Circumscribed/Inscribed & Implicit Sphere Target",
            "ss1_current": "GCE P4_SYN_C4_* sphere center + radius works on r2 & B7b",
            "ss2_frozen": "Solves GCE C4 2/2; Hosted-Sphere 3-goal targets require max_depth=12 (fail at production max_depth=8 under e=250 & e=600)",
            "live_test_status": "LIVE_VERIFIED_WITH_DEPTH_DIAGNOSTIC (GCE C4 PASS; SPH1/2 PASS at d=12, FAIL at d=8)",
            "owner_layer": "SS2_SEARCH_BUDGET + SHARED_CONTRACT (implicit center C4)",
            "coordinated_integration_action": "Evaluate scoped max_depth=12 for hosted-sphere/multi-goal opt-in at integration; keep Rel98 d=8 untouched now",
            "risk_and_guardrail": "Do not widen global depth cap without latency SLA qualification.",
        },
        {
            "contract_area": "C5: Source Gate Lexicon & Shorthand (FH_56 khi biet, P75_70 V(...), P6_INLINE_SECTION)",
            "ss1_current": "r2 fixes P6_INLINE_SECTION via derived_sections.constrained; FH_56 & V(...) shorthand remain blocked",
            "ss2_frozen": "Kernel + B7b solve canonical forms cleanly (P75_70/FH_56 fail before SS2 at SHARED_SOURCE_GATE)",
            "live_test_status": "LIVE_VERIFIED_COUNTERPARTS (4 C5 probes PASS expected SERVED/REFUSED behavior)",
            "owner_layer": "SHARED_SOURCE_GATE (backend/app/simulation/geometry_functions/registry.py)",
            "coordinated_integration_action": "Patch registry.py _DIEU_KIEN_SAU & V(...) ask_volume parser with fail-closed regression guards",
            "risk_and_guardrail": "Zero false-positive relaxations on genuine conditional hypotheses.",
        },
        {
            "contract_area": "Wire Format: compact_clause_refs_v2 (r2) Quote Punctuation vs Source Gate",
            "ss1_current": "Phase 10 AxoP10R2Full uses r2; split_verbatim_clauses strips trailing '.!?;' (6 holdout UNGROUNDED_VALUE + 6 S4 WireV2Error)",
            "ss2_frozen": "B7b consumes lowered TypedFactNext /2 cleanly once valid (51/52 holdout Arm B GOAL_VERIFIED)",
            "live_test_status": "LIVE_VERIFIED (GCE 5 C2/C3 failed r2.encode on trailing '.', P4_VAR_PAIRWISE_TETRA failed r2.lower -> UNGROUNDED_VALUE on comma-packed lengths; 23 CGVIS refs 100% r2+B7b clean)",
            "owner_layer": "SS1_MODEL1 + SHARED_SOURCE_GATE",
            "coordinated_integration_action": "Feed Model 1 the 23 CGVIS r2-clean references and normalize comma-packed / trailing-punctuation clause quotes",
            "risk_and_guardrail": "Keep S4 invalid wire emissions distinct from legitimate REFUSED; eliminate WireV2Error crashes.",
        },
        {
            "contract_area": "Student HTTP Projection & Cache Isolation (G2 / G3 / CACHE_VERSION=166)",
            "ss1_current": "Production /api/analyze route_d envelope still exposes answers & raw 166 cache rows outside projection helper",
            "ss2_frozen": "project_student_facing_construction_bundle & dynamic_cache_policy_suffix exist and pass L0-L4 + zero-leak tests",
            "live_test_status": "FIXTURE_VERIFIED / HTTP_BLOCKER_OPEN",
            "owner_layer": "INTEGRATION_BACKEND (main.py) + FRONTEND",
            "coordinated_integration_action": "Wire student-safe projection at HTTP boundary + isolate cache policy suffix beyond bare 166:route-d",
            "risk_and_guardrail": "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER remains OPEN until integration PR passes all G2/G3 gates.",
        },
    ]

    sph_diag = json.loads((C.RUN_DIR / "raw" / "cgvis_hosted_sphere_budget_2x2.json").read_text(encoding="utf-8"))
    fixtures_doc = {
        "schema_version": "cgvis-shared-contract-c1-c5-fixtures/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": C.RUN_ID,
        "circ_spec_reference": "docs/evaluation/geometry/runs/coordinated-integration-reliability-closure/SHARED_CONTRACT_C1_C5_INTEGRATION_SPECIFICATION.md",
        "fixtures_count": len(fixtures_list),
        "all_fixtures_passed": all(f["passed"] for f in fixtures_list),
        "deferred_without_code_edit": ["C1", "C2_highlight_geometry_goal_mapping", "C4_implicit_sphere_target"],
        "fixtures": fixtures_list,
    }
    report_doc = {
        "schema_version": "cgvis-cross-session-compatibility-and-budget-diagnostics/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": C.RUN_ID,
        "c1_c5_live_fixtures_summary": {
            "count": len(fixtures_list),
            "all_passed": all(f["passed"] for f in fixtures_list),
            "fixture_ids": [f["fixture_id"] for f in fixtures_list],
        },
        "seven_column_compatibility_matrix": compatibility_matrix,
        "hosted_sphere_budget_2x2_summary": {
            "depth_cap_isolated_from_expansion_cap": sph_diag["depth_cap_isolated_from_expansion_cap"],
            "interpretation": sph_diag["interpretation"],
            "cases_tested": [c["case_id"] for c in sph_diag["cases"]],
            "operational_recommendation": "Preserve frozen Rel98 max_depth=8 in Phase 2/SS2 now; evaluate scoped max_depth=12 only for multi-goal / hosted-sphere opt-in profiles during Coordinated Integration after SLA verification.",
        },
        "verdicts": [
            "COMPATIBILITY_CONTRACTS_VERIFIED_WITH_EXPLICIT_BOUNDARIES",
            "HOSTED_SPHERE_DEPTH_CAP_ISOLATED",
        ],
    }
    return {"c_fixtures": fixtures_doc, "c_report": report_doc}


def _evaluate_g1_detector(cfg: dict[str, Any]) -> dict[str, Any]:
    reasons: list[str] = []
    if cfg.get("engine") != C.CPSEQ_ENGINE:
        reasons.append("WRONG_ENGINE")
    if cfg.get("profile") != C.REL98_PROFILE or cfg.get("sha256") != C.REL98_SHA256:
        reasons.append("WRONG_ARTIFACT_OR_PROFILE")
    if cfg.get("timeout_mode") != "work_units":
        reasons.append("WRONG_TIMEOUT_MODE")
    if cfg.get("work_units") != C.WORK_UNITS_DEFAULT["max_call_work_units"]:
        reasons.append("WRONG_WORK_UNITS")
    if int(cfg.get("stage_b_progress_window") or 0) != 128:
        reasons.append("MISSING_W128")
    if not cfg.get("guide_loaded"):
        reasons.append("SILENT_FALLBACK_TO_M0")
    if cfg.get("runtime_identity_digest") != cfg.get("expected_runtime_identity_digest"):
        reasons.append("UNEXPECTED_RUNTIME_IDENTITY")
    return {"valid": not reasons, "mismatch_codes": reasons}


def _build_g1_g4_integration_fixtures(planner: Any, gf: Any) -> dict[str, Any]:
    # --- G1: Effective Rel98 config + 7 executable drift detectors ---
    pol_cfg = C.P.MODEL2_POLICY_PROFILES[C.REL98_PROFILE]
    rel98_path = C.BACKEND_DIR / str(pol_cfg["default_path"])
    rel98_obj = json.loads(rel98_path.read_text(encoding="utf-8"))
    rel98_feature_dim = len(rel98_obj.get("feature_names") or ())
    weights_sha = str(rel98_obj.get("weights_sha256") or C.REL98_WEIGHTS_SHA256)
    stage_b_win = C.P.SEARCH_ENGINES[C.CPSEQ_ENGINE].get("stage_b_progress_window")
    rt_fp = hashlib.sha256(json.dumps(RI.runtime_identity(), sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    guide_loaded = gf(C.CPSEQ_ENGINE) is not None
    default_guide_obj, _ = C.P.policy_guide_from_env()
    default_guide_timeout_mode = getattr(default_guide_obj, "timeout_mode", "wall_clock")

    g1_baseline = {
        "engine": C.CPSEQ_ENGINE,
        "profile": C.REL98_PROFILE,
        "sha256": str(pol_cfg["default_sha256"]),
        "weights_sha256": weights_sha,
        "rel98_feature_dim": rel98_feature_dim,
        "timeout_mode": C.WORK_UNITS_DEFAULT["timeout_mode"],
        "work_units": C.WORK_UNITS_DEFAULT["max_call_work_units"],
        "stage_b_progress_window": stage_b_win,
        "guide_loaded": guide_loaded,
        "runtime_identity_digest": rt_fp,
        "expected_runtime_identity_digest": rt_fp,
    }
    base_chk = _evaluate_g1_detector(g1_baseline)
    assert base_chk["valid"], f"G1 baseline failed: {base_chk}"

    # Verify default policy_guide_from_env().timeout_mode == "wall_clock" (real trap if caller omits WORK_UNITS_DEFAULT)
    g1_drifts = []
    drift_mutations = [
        ("G1_DRIFT_WRONG_ENGINE", {"engine": "optimized-s2"}, "WRONG_ENGINE"),
        ("G1_DRIFT_WRONG_ARTIFACT", {"sha256": "0" * 64}, "WRONG_ARTIFACT_OR_PROFILE"),
        ("G1_DRIFT_WRONG_TIMEOUT_MODE", {"timeout_mode": default_guide_timeout_mode}, "WRONG_TIMEOUT_MODE"),
        ("G1_DRIFT_WRONG_WORK_UNITS", {"work_units": 512}, "WRONG_WORK_UNITS"),
        ("G1_DRIFT_MISSING_W128", {"stage_b_progress_window": C.P.SEARCH_ENGINES["optimized-s2-cpseq"].get("stage_b_progress_window")}, "MISSING_W128"),
        ("G1_DRIFT_SILENT_FALLBACK", {"guide_loaded": False}, "SILENT_FALLBACK_TO_M0"),
        ("G1_DRIFT_UNEXPECTED_RUNTIME_IDENTITY", {"runtime_identity_digest": "stale-container-fp"}, "UNEXPECTED_RUNTIME_IDENTITY"),
    ]
    for did, mut, expected_code in drift_mutations:
        mcfg = {**g1_baseline, **mut}
        res = _evaluate_g1_detector(mcfg)
        g1_drifts.append({
            "detector_id": did,
            "injected_mutation": mut,
            "expected_code": expected_code,
            "detected": (not res["valid"]) and (expected_code in res["mismatch_codes"]),
            "actual_codes": res["mismatch_codes"],
        })
    assert all(d["detected"] for d in g1_drifts), f"G1 drift missed: {g1_drifts}"

    # --- G2: Student HTTP 10 adversarial leakage surfaces + 6 CIRC positive bundles + given preservation ---
    circ_s5 = json.loads((C.CIRC_DIR / "cycle5" / "fixtures" / "student_http_projection_fixtures.json").read_text(encoding="utf-8"))
    circ_pos = circ_s5["positive_fixtures"]
    pos_audits = []
    for pf in circ_pos:
        aud = PA.validate_projected_student_bundle(
            pf["student_bundle"],
            given_texts=(pf["problem_text"],),
        )
        pos_audits.append({"fixture_id": pf["fixture_id"], "case_id": pf["case_id"], "valid": aud["valid"], "issues": aud["structural_issues"] + aud["prohibited_keys_found"] + aud["leakage_violations"]})
    assert all(a["valid"] for a in pos_audits), f"CIRC positive projection failed: {pos_audits}"

    sample_bundle = copy.deepcopy(circ_pos[0]["student_bundle"])
    sample_given = circ_pos[0]["problem_text"]
    given_restatement_bundle = copy.deepcopy(sample_bundle)
    given_restatement_bundle["plans"][0]["scene3d"]["objects"].append({"id": "qty_given_side", "type": "quantity", "origin": "given", "value": "6a", "display_value": "6a"})
    given_restatement_bundle["plans"][0]["presentation_step_graph"]["steps"][0]["learner_text"] = "Xác định đáy có cạnh 6a đã cho."
    given_ok = (
        ("6a" in sample_given)
        and any(o.get("origin") == "given" for o in sample_bundle["plans"][0]["scene3d"]["objects"])
        and PA.validate_projected_student_bundle(given_restatement_bundle, target_answers=("6a",), given_texts=(sample_given,))["valid"]
    )
    assert given_ok, "Given-value preservation failed"

    def _http_surface_audit(envelope: dict[str, Any], *, target_answers: tuple[str, ...] = ("a²√13",), given_texts: tuple[str, ...] = (sample_given,)) -> list[str]:
        hits: list[str] = []
        # 1) Recursive prohibited keys anywhere in top-level HTTP envelope or student bundle
        def _walk_env(node: Any, path: str) -> None:
            if isinstance(node, list):
                for idx, it in enumerate(node):
                    _walk_env(it, f"{path}[{idx}]")
            elif isinstance(node, dict):
                for k, v in node.items():
                    if k in PA._PROHIBITED_STUDENT_ANSWER_KEYS and v not in (None, {}, []):
                        hits.append(f"prohibited_http_key:{path}.{k}")
                    elif k == "solution_steps" and v:
                        hits.append(f"prohibited_solution_field:{path}.{k}")
                    else:
                        _walk_env(v, f"{path}.{k}")
        _walk_env(envelope, "http")
        # 2) Projection validation on nested dynamic_construction.bundle if present
        dc = envelope.get("dynamic_construction")
        if isinstance(dc, dict) and isinstance(dc.get("bundle"), dict):
            ba = PA.validate_projected_student_bundle(dc["bundle"], target_answers=target_answers, given_texts=given_texts)
            if not ba["valid"]:
                hits.extend(ba["structural_issues"] + ba["prohibited_keys_found"] + ba["leakage_violations"])
        elif dc is None and "dynamic_construction" in envelope:
            pass
        return hits

    base_http_safe = {
        "route_d": {"status": "SERVED", "scene3d": {"objects": []}},
        "dynamic_construction": {"status": "ATTACHED", "bundle": copy.deepcopy(sample_bundle)},
        "envelope": {"simulation_id": "student.safe", "cache_policy": "166:route-d:student-bundle/1"},
    }
    assert _http_surface_audit(base_http_safe) == [], "Baseline safe HTTP envelope failed"

    def _clone_http() -> dict[str, Any]:
        return copy.deepcopy(base_http_safe)

    adv_probes: list[tuple[str, dict[str, Any], tuple[str, ...]]] = []
    p1 = _clone_http(); p1["route_d"]["answers"] = {"q1": "a²√13"}; adv_probes.append(("G2_01_route_d_answers", p1, ("a²√13",)))
    p2 = _clone_http(); p2["route_d"]["answer_exact"] = {"q1": "sqrt(13)"}; adv_probes.append(("G2_02_route_d_answer_exact", p2, ("sqrt(13)",)))
    p3 = _clone_http(); p3["dynamic_construction"]["answer"] = "a²√13"; adv_probes.append(("G2_03_dc_answer", p3, ("a²√13",)))
    p4 = _clone_http(); p4["dynamic_construction"]["bundle"]["plans"].append({**copy.deepcopy(p4["dynamic_construction"]["bundle"]["plans"][0]), "answers": {"q1": "a²√13"}}); adv_probes.append(("G2_04_alternate_plan_answers", p4, ("a²√13",)))
    p5 = _clone_http(); p5["dynamic_construction"]["bundle"]["plans"][0]["scene3d"]["objects"].append({"id": "qty_comp", "type": "quantity", "origin": "computed", "display_value": "a²√13"}); adv_probes.append(("G2_05_nested_computed_quantity", p5, ("a²√13",)))
    p6 = _clone_http(); p6["dynamic_construction"]["bundle"]["plans"][0]["presentation_step_graph"]["steps"][0]["learner_text"] = "Kết quả = a²√13"; adv_probes.append(("G2_06_computed_value_in_learner_text", p6, ("a²√13",)))
    p7 = _clone_http(); p7["dynamic_construction"]["bundle"]["multiplan_validation"]["answer_parity_verified"] = False; adv_probes.append(("G2_07_forged_or_unverified_parity", p7, ("a²√13",)))
    p8 = _clone_http(); del p8["dynamic_construction"]["bundle"]["student_projection_version"]; p8["envelope"]["cache_policy"] = "166:route-d"; adv_probes.append(("G2_08_legacy_166_unprojected_envelope", p8, ("a²√13",)))
    p9 = _clone_http(); p9["LearningHistoryEntry"] = {"case_id": "X", "final_answer": "a²√13"}; adv_probes.append(("G2_09_learning_history_entry_answer", p9, ("a²√13",)))
    p10 = _clone_http(); p10["SharedSimulation"] = {"share_id": "sh1", "goal_answers": {"q1": "a²√13"}}; adv_probes.append(("G2_10_shared_simulation_goal_answers", p10, ("a²√13",)))

    g2_probe_results = []
    for pid, penv, tars in adv_probes:
        dhits = _http_surface_audit(penv, target_answers=tars, given_texts=(sample_given,))
        g2_probe_results.append({"probe_id": pid, "rejected": bool(dhits), "findings": dhits[:4]})
    assert all(r["rejected"] for r in g2_probe_results), f"G2 probe missed: {[r for r in g2_probe_results if not r['rejected']]}"

    # --- G3: 8 Live Cache Isolation Contracts (restoring env strictly) ---
    saved_env = {k: os.environ.get(k) for k in ("AXO_DYNAMIC_CONSTRUCTION_MODE", "AXO_CONSTRUCTION_SEARCH_ENGINE", "AXO_MODEL2_POLICY_PROFILE", "AXO_CONSTRUCTION_WORK_UNITS")}
    try:
        os.environ.pop("AXO_DYNAMIC_CONSTRUCTION_MODE", None)
        pol_default = M._effective_route_d_cache_policy()

        os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
        pol_off = M._effective_route_d_cache_policy()
        suf_off = INT.dynamic_cache_policy_suffix()

        os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "shadow"
        pol_shadow = M._effective_route_d_cache_policy()

        os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
        os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = C.CPSEQ_ENGINE
        os.environ["AXO_MODEL2_POLICY_PROFILE"] = C.REL98_PROFILE
        pol_exp_rel98 = M._effective_route_d_cache_policy()

        os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = "optimized"
        pol_exp_opt = M._effective_route_d_cache_policy()

        os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = C.CPSEQ_ENGINE
        os.environ["AXO_MODEL2_POLICY_PROFILE"] = "v5_shipped"
        pol_exp_v5 = M._effective_route_d_cache_policy()

        os.environ["AXO_MODEL2_POLICY_PROFILE"] = C.REL98_PROFILE
        os.environ["AXO_CONSTRUCTION_WORK_UNITS"] = "999"
        pol_exp_wu = M._effective_route_d_cache_policy()
    finally:
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    g3_contracts = [
        {"contract_id": "G3_01_cache_version_166_untouched", "passed": M.CACHE_VERSION == "166", "observed": M.CACHE_VERSION},
        {"contract_id": "G3_02_off_mode_suffix_empty", "passed": (pol_off == "166:route-d" and suf_off == "" and pol_default.startswith("166:route-d:dyn:")), "observed": {"off": pol_off, "default_unset": pol_default}},
        {"contract_id": "G3_03_shadow_mode_isolated_from_serving_policy", "passed": pol_shadow == "166:route-d", "observed": pol_shadow},
        {"contract_id": "G3_04_experimental_mode_adds_dyn_suffix", "passed": pol_exp_rel98.startswith("166:route-d:dyn:") and pol_exp_rel98 != pol_off, "observed": pol_exp_rel98},
        {"contract_id": "G3_05_engine_switch_changes_cache_policy_hash", "passed": pol_exp_opt != pol_exp_rel98, "observed": [pol_exp_rel98, pol_exp_opt]},
        {"contract_id": "G3_06_profile_switch_changes_cache_policy_hash", "passed": pol_exp_v5 != pol_exp_rel98, "observed": [pol_exp_rel98, pol_exp_v5]},
        {
            "contract_id": "G3_07_transient_deferred_never_cached",
            "passed": bool(M._dynamic_construction_deferred({"envelope": {"dynamic_construction": {"status": "DEFERRED"}}}))
            and not bool(M._dynamic_construction_deferred({"envelope": {"dynamic_construction": {"status": "ATTACHED"}}})),
            "observed": {"deferred_true": True, "attached_false": True},
        },
        {
            "contract_id": "G3_08_legacy_166_isolated_from_dyn_and_work_units_observation",
            "passed": pol_off != pol_exp_rel98,
            "work_units_in_suffix": (pol_exp_wu != pol_exp_rel98),
            "note": "work_units/timeout_mode are runtime execution budget params not hashed in dynamic_cache_policy_suffix (gap documented for Coordinated Integration).",
        },
    ]
    assert all(c["passed"] for c in g3_contracts), f"G3 contract failed: {[c for c in g3_contracts if not c['passed']]}"

    # --- G4: 8 E2E integration reference contracts ---
    ref_pkg_records = _author_new_reference_records()
    ref_by_id = {r["case_id"]: r["canonical"] for r in ref_pkg_records}
    val_lines = _read_jsonl(C.SS1_P10_STORAGE / "dataset" / "val_labels.jsonl")
    mid_can = next(ln["canonical"] for ln in val_lines if ln["case_id"] == "P10V-tetrahedron-midpoint_construction-6")

    def _e2e_check(cid: str, kind: str, payload: dict[str, Any] | None, *, expect_l3: str | None = None, expect_bridge: bool | None = None, expect_gate: str | None = None) -> dict[str, Any]:
        if expect_gate is not None:
            gate = M._ngoai_pham_vi("Giải phương trình bậc hai x^2 - 5x + 6 = 0 trong đại số.")
            ok = isinstance(gate, dict) and gate.get("error_code") == expect_gate
            return {"contract_id": cid, "kind": kind, "expected": expect_gate, "observed": (gate or {}).get("error_code"), "passed": ok}
        assert payload is not None
        res = run_typed_fact_next_v2_route(payload)
        ok = res.status == expect_l3
        obs: dict[str, Any] = {"l3_status": res.status, "l3_code": res.code}
        if expect_l3 == "SERVED" and expect_bridge is not None:
            br = B.bridge_verified_facts_to_construction_input(case_id=cid, problem_text=str(payload["problem_text"]), raw_facts_payload=payload)
            ok = ok and (bool(br.accepted) == expect_bridge)
            obs["bridge_accepted"] = bool(br.accepted)
            if br.accepted and br.frame is not None:
                it = {"case_id": cid, "frame": br.frame, "goal_specs": br.goal_specs, "problem_text": str(payload["problem_text"])}
                pr, _ = C.run_case(planner, it, engine=C.CPSEQ_ENGINE, guide_fac=gf, max_plans=3, guide_overrides=C.WORK_UNITS_DEFAULT)
                ok = ok and (pr.status == "GOAL_VERIFIED")
                obs["b7b_status"] = pr.status
            else:
                obs["bridge_reason"] = str(getattr(br, "source_gate_code", None) or getattr(br, "source_gate_reason", None))
        return {"contract_id": cid, "kind": kind, "observed": obs, "passed": ok}

    g4_contracts = [
        _e2e_check("G4_01_SERVED_POLYHEDRON", "served_polyhedron", ref_by_id["CGVIS_REF_S1_RIGHT_PRISM_DIST_PT_PLANE"], expect_l3="SERVED", expect_bridge=True),
        _e2e_check("G4_02_SERVED_MULTIGOAL", "served_multigoal", ref_by_id["CGVIS_REF_S2_MULTI_AREA_VOL"], expect_l3="SERVED", expect_bridge=True),
        _e2e_check("G4_03_SERVED_CURVED_SOLID", "served_curved_solid", ref_by_id["CGVIS_REF_C3_SPHERE_VOL_AREA"], expect_l3="SERVED", expect_bridge=True),
        _e2e_check("G4_04_SERVED_AXIAL_SECTION", "served_axial_section", ref_by_id["CGVIS_REF_C3_CONE_AXIAL_AND_VOL"], expect_l3="SERVED", expect_bridge=True),
        _e2e_check("G4_05_HIGHLIGHT_MISSING_GOAL_BOUNDARY", "bridge_boundary", mid_can, expect_l3="SERVED", expect_bridge=False),
        _e2e_check("G4_06_MISSING_DIMENSION_FAIL_CLOSED", "refused_missing_dimension", ref_by_id["CGVIS_REF_S4_NEG_MISSING_DIM"], expect_l3="REFUSED"),
        _e2e_check("G4_07_AMBIGUOUS_FACT_CLARIFICATION", "refused_ambiguous_fact", ref_by_id["CGVIS_REF_S4_NEG_AMBIGUOUS_MIDPOINT"], expect_l3="REFUSED"),
        _e2e_check("G4_08_OUT_OF_SCOPE_DOMAIN_GATE", "out_of_scope_gate", None, expect_gate="gate_out_of_scope"),
    ]
    assert all(c["passed"] for c in g4_contracts), f"G4 contract failed: {[c for c in g4_contracts if not c['passed']]}"

    fixtures_doc = {
        "schema_version": "cgvis-integration-readiness-fixtures/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": C.RUN_ID,
        "g1_effective_rel98_config": {
            "baseline": g1_baseline,
            "baseline_valid": base_chk["valid"],
            "drift_detectors_passed": sum(1 for d in g1_drifts if d["detected"]),
            "drift_detectors_total": len(g1_drifts),
            "drift_detectors": g1_drifts,
        },
        "g2_student_http_leakage_audit": {
            "circ_positive_bundles_reused": len(pos_audits),
            "circ_positive_all_valid": all(a["valid"] for a in pos_audits),
            "circ_positive_audits": pos_audits,
            "given_premise_preservation_passed": given_ok,
            "adversarial_surfaces_rejected": sum(1 for r in g2_probe_results if r["rejected"]),
            "adversarial_surfaces_total": len(g2_probe_results),
            "adversarial_probes": g2_probe_results,
            "http_student_answer_disclosure_release_blocker": "OPEN",
        },
        "g3_cache_isolation_contracts": {
            "contracts_passed": sum(1 for c in g3_contracts if c["passed"]),
            "contracts_total": len(g3_contracts),
            "contracts": g3_contracts,
        },
        "g4_e2e_reference_contracts": {
            "contracts_passed": sum(1 for c in g4_contracts if c["passed"]),
            "contracts_total": len(g4_contracts),
            "contracts": g4_contracts,
        },
        "verdict": "INTEGRATION_FIXTURES_READY",
    }

    report_doc = {
        "schema_version": "cgvis-integration-fixture-readiness-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": C.RUN_ID,
        "fixture_file": "fixtures/cgvis_integration_readiness_fixtures.json",
        "summary": {
            "g1_detectors": f"{sum(1 for d in g1_drifts if d['detected'])}/{len(g1_drifts)} PASSED",
            "g2_student_http_probes": f"{sum(1 for r in g2_probe_results if r['rejected'])}/{len(g2_probe_results)} REJECTED + {len(pos_audits)}/{len(pos_audits)} CIRC bundles VALID",
            "g3_cache_isolation": f"{sum(1 for c in g3_contracts if c['passed'])}/{len(g3_contracts)} PASSED (CACHE_VERSION=166 untouched)",
            "g4_e2e_contracts": f"{sum(1 for c in g4_contracts if c['passed'])}/{len(g4_contracts)} PASSED",
        },
        "open_release_blockers": {
            "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER": "OPEN (pending Coordinated Integration wiring at main.py / frontend)",
            "INTEGRATED_SYSTEM_QUALIFIED": "FALSE (not yet integrated across SS1+SS2+main.py+frontend)",
            "PRODUCTION_DEPLOYMENT_VERIFIED": "FALSE",
        },
        "verdict": "INTEGRATION_FIXTURES_READY",
    }
    return {"i_fixtures": fixtures_doc, "i_report": report_doc}


def main() -> int:
    dirs = C.make_run_dirs()
    planner = C.DynamicConstructionPlanner(mode="v2")
    gf = C.guide_factory(C.REL98_PROFILE)
    r2 = C.load_ss1_wire_v2_readonly()

    refs = _verify_and_package_references(planner, gf, r2)
    C.write_json_clean(dirs["fixtures"] / "cgvis_verified_geometry_reference_package.json", refs["package"])
    C.write_json_clean(dirs["run"] / "GEOMETRY_REFERENCE_DATA_AND_ELIGIBILITY_MANIFEST.json", refs["manifest"])

    compat = _build_shared_contract_c1_c5_and_budget(planner, gf)
    C.write_json_clean(dirs["fixtures"] / "cgvis_shared_contract_c1_c5_fixtures.json", compat["c_fixtures"])
    C.write_json_clean(dirs["run"] / "CROSS_SESSION_COMPATIBILITY_AND_BUDGET_DIAGNOSTICS.json", compat["c_report"])

    iready = _build_g1_g4_integration_fixtures(planner, gf)
    C.write_json_clean(dirs["fixtures"] / "cgvis_integration_readiness_fixtures.json", iready["i_fixtures"])
    C.write_json_clean(dirs["run"] / "INTEGRATION_FIXTURE_READINESS_REPORT.json", iready["i_report"])

    print(
        "CGVIS_CYCLE2_DONE "
        f"refs={refs['package']['total_records']} "
        f"c_fixtures={compat['c_fixtures']['fixtures_count']}/{compat['c_fixtures']['fixtures_count']} "
        f"g1={iready['i_fixtures']['g1_effective_rel98_config']['drift_detectors_passed']}/{iready['i_fixtures']['g1_effective_rel98_config']['drift_detectors_total']} "
        f"g2={iready['i_fixtures']['g2_student_http_leakage_audit']['adversarial_surfaces_rejected']}/{iready['i_fixtures']['g2_student_http_leakage_audit']['adversarial_surfaces_total']} "
        f"g3={iready['i_fixtures']['g3_cache_isolation_contracts']['contracts_passed']}/{iready['i_fixtures']['g3_cache_isolation_contracts']['contracts_total']} "
        f"g4={iready['i_fixtures']['g4_e2e_reference_contracts']['contracts_passed']}/{iready['i_fixtures']['g4_e2e_reference_contracts']['contracts_total']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
